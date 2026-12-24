"""Plays a song, showing where you are in it. The engine must be running.

Space pauses and plays, the left and right arrows go back and forward 5 seconds, q quits."""

import argparse
import contextlib
import os
import pathlib
import re
import select
import shutil
import signal
import sys
import termios
import time
import tty

from agentic_music.engine import SOCKET
from agentic_music.engine import stop
from agentic_music.send import send

DELAY = 0.1  # seconds between Tidal accepting a song and the first sound
STEP = 5  # seconds the arrow keys move

TEMPO = re.compile(r"^\s*setcps\s+\(?([\d./* ]+)", re.MULTILINE)
SECTIONS = re.compile(r"-- bars:((?:.*,\n\s*--)*.*)")  # goes on while lines end in a comma
START = re.compile(r"^( *)(?:resetCycles|setCycle .*)$", re.MULTILINE)
KEYS = {
    b"\x1b[D": "left",
    b"\x1bOD": "left",
    b"\x1b[C": "right",
    b"\x1bOC": "right",
    b" ": "space",
    b"q": "q",
}


class SongError(Exception):
    pass


class Song:
    def __init__(self, code, cps, sections):
        self.code = code
        self.cps = cps
        self.sections = sections  # (start in seconds, name)
        # The last section is "end", the bar where the final notes ring.
        self.length = sections[-1][0] + 1 / cps if sections else None

    def code_from(self, seconds):
        return START.sub(rf"\g<1>setCycle {round(seconds * self.cps, 4)}", self.code)


def read_song(code):
    tempo = TEMPO.search(code)
    if not tempo:
        raise SongError("The song needs a tempo, such as: setcps (120/60/4)")
    if not START.search(code):
        raise SongError("The song needs a line that says resetCycles.")
    cps = eval(tempo[1])  # only digits and . / * get this far
    comment = SECTIONS.search(code)
    sections = re.findall(r"(\d+) ([^,\n]+)", comment[1]) if comment else []
    return Song(code, cps, [(int(bar) / cps, name.strip()) for bar, name in sections])


class Player:
    def __init__(self, path, send, clock=time.monotonic):
        self._path = path
        self._send = send
        self._clock = clock
        self._position = 0  # where it was at _started, or where it is paused
        self._started = None
        self.song = read_song(path.read_text())

    @property
    def playing(self):
        return self._started is not None

    def position(self):
        if not self.playing:
            return self._position
        return self._inside(self._position + max(0, self._clock() - self._started))

    def play(self):
        self.song = read_song(self._path.read_text())  # it may have been changed since
        if self._position == self.song.length:
            self._position = 0
        self._send(self.song.code_from(self._position))
        self._started = self._clock() + DELAY

    def pause(self):
        self._position = self.position()
        self._started = None
        self._send("hush")

    def move(self, seconds):
        self._position = self._inside(self.position() + seconds)
        if self.playing:
            self.play()

    def stop_at_end(self):
        if self.playing and self.position() == self.song.length:
            self.pause()

    def _inside(self, seconds):
        return max(0, min(seconds, self.song.length or seconds))


def status(player, columns):
    position = player.position()
    song = player.song
    line = f"{'▶' if player.playing else '⏸'} {minutes(position)}"
    if song.length:
        name = [name for start, name in song.sections if start <= position][-1]
        line += f" / {minutes(song.length)} "
        width = min(50, columns - len(line) - len(name) - 4)
        if width > 0:
            done = int(width * position / song.length)
            line += f"[{'█' * done}{'░' * (width - done)}] "
        line += name
    return line[: columns - 1]


def minutes(seconds):
    return f"{int(seconds) // 60}:{int(seconds) % 60:02}"


def keys(typed):
    return [KEYS[key] for key in re.findall(rb"\x1b[\[O].|.", typed, re.DOTALL) if key in KEYS]


@contextlib.contextmanager
def single_keys():
    """Passes on each key at once, without showing it."""
    before = termios.tcgetattr(sys.stdin)
    tty.setcbreak(sys.stdin)
    try:
        yield
    finally:
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, before)
        print()


def send_to_engine(code, path):
    accepted, message = send(code, path)
    if not accepted:
        raise SongError(message)
    if message:
        print(f"\r\x1b[KWARNING: {message}")


def run(player):
    player.play()
    while True:
        player.stop_at_end()
        print(f"\r\x1b[K{status(player, shutil.get_terminal_size().columns)}", end="", flush=True)
        if not select.select([sys.stdin], [], [], 0.1)[0]:
            continue
        typed = os.read(sys.stdin.fileno(), 64)
        pressed = keys(typed)
        if not typed or "q" in pressed:
            return
        if pressed.count("space") % 2:
            player.pause() if player.playing else player.play()
        steps = pressed.count("right") - pressed.count("left")
        if steps:
            player.move(steps * STEP)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--socket", type=pathlib.Path, default=SOCKET)
    parser.add_argument("song", type=pathlib.Path, help="for example: solos/belief.tidal")
    args = parser.parse_args()
    if not sys.stdin.isatty():
        sys.exit("Run this in a terminal, so it can read the keys you press.")
    # Closing the window should stop the sound like Ctrl-C does.
    # SIGINT is set too because background jobs start with it ignored.
    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGHUP, stop)
    try:
        player = Player(args.song, lambda code: send_to_engine(code, args.socket))
        print("space: pause or play   ← →: back or forward 5 seconds   q: quit")
        with single_keys():
            try:
                run(player)
            except KeyboardInterrupt:
                pass
            finally:
                with contextlib.suppress(OSError):
                    send("hush", args.socket)
    except (FileNotFoundError, ConnectionRefusedError) as error:
        if error.filename:  # the song, as sockets don't name a file
            sys.exit(f"There is no {error.filename}")
        sys.exit("The engine isn't running. Start it with: python3 -m agentic_music.engine")
    except TimeoutError:
        sys.exit("The engine did not answer in time.")
    except SongError as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
