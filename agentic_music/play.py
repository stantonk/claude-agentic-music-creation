"""Plays a song, showing where you are in it. The engine must be running.
Without a song, it controls whatever is playing.

Space pauses and plays, the left and right arrows go back and forward 5 seconds, q quits.
It pauses while an app is using the microphone, such as for dictation.
Claude can control it too, with remote.py."""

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

from agentic_music import microphone
from agentic_music.engine import SOCKET
from agentic_music.engine import listen
from agentic_music.engine import stop
from agentic_music.send import send

DELAY = 0.1  # seconds between Tidal accepting a song and the first sound
STEP = 5  # seconds the arrow keys move
PLAYER_SOCKET = SOCKET.with_name(".player.sock")

# For music that didn't come from an open song. Only Tidal knows where that is.
PAUSE = ("paused <- getnow", "mapM_ mute [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]")
RESUME = "do { setCycle paused; unmuteAll }"
MOVE = "do {{ now <- getnow; cps <- getcps; setCycle (max 0 (now + ({}) * cps)) }}"
MOVE_PAUSED = "paused <- fmap (\\cps -> max 0 (paused + ({}) * cps)) getcps"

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
        self.path = path
        self._send = send
        self._clock = clock
        self._position = 0  # where it was at _started, or where it is paused
        self._started = None if path else clock()  # without a song, music may be playing already
        self._interruption = False  # someone is talking, or the engine is off
        self._interrupted = False  # paused by that, so it plays on after
        self.song = read_song(path.read_text()) if path else None

    @property
    def playing(self):
        return self._started is not None

    @property
    def muted(self):
        return not self.song and not self.playing

    def position(self):
        if not self.playing or not self.song:
            return self._position
        return self._inside(self._position + max(0, self._clock() - self._started))

    def play(self, start=None, path=None):
        if not (path or self.path):
            return self._resume(start)
        if start is None:
            start = 0 if path else self.position()
        path = path or self.path
        song = read_song(path.read_text())  # it may have been changed since
        if song.length and start >= song.length:
            start = 0
        self._send(song.code_from(start))
        self._interrupted = False
        if self.muted:
            self._send("unmuteAll")
        # Only now, as the old song plays on if this one has a mistake.
        self.path = path
        self.song = song
        self._position = start
        self._started = self._clock() + DELAY

    def _resume(self, start):
        if start is not None:
            raise SongError("No song is open. Name one too, such as: play solos/belief.tidal 0:33")
        self._send(RESUME)
        self._interrupted = False
        self._started = self._clock()

    def pause(self):
        if not self.song:
            if self.playing:
                for code in PAUSE:
                    self._send(code)
            self._started = None
            self._interrupted = False
            return
        self._position = self.position()
        self._started = None
        self._interrupted = False
        self._send("hush")

    def move(self, seconds):
        if not self.song:
            self._send((MOVE if self.playing else MOVE_PAUSED).format(seconds))
            return
        position = self._inside(self.position() + seconds)
        if self.playing:
            self.play(position)
        else:
            self._position = position

    def interrupt(self, interruption):
        started = interruption and not self._interruption
        self._interruption = interruption
        if started and self.playing:
            try:
                self.pause()
            finally:
                self._interrupted = not self.playing
        elif self._interrupted and not interruption:
            self._interrupted = False
            self.play()

    def engine_stopped(self):
        """Forgets music that didn't come from a song, as only the engine had it."""
        if not self.song:
            self._started = self._clock()
            self._interrupted = False

    def stop_at_end(self):
        if self.song and self.playing and self.position() == self.song.length:
            self.pause()

    def _inside(self, seconds):
        return max(0, min(seconds, self.song.length or seconds))


def status(player, columns):
    position = player.position()
    song = player.song
    symbol = "▶" if player.playing else "⏸"
    if not song:
        return f"{symbol} no song open"[: columns - 1]
    line = f"{symbol} {minutes(position)}"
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
    try:
        accepted, message = send(code, path)
    except (FileNotFoundError, ConnectionRefusedError):
        raise SongError("The engine isn't running. Start it with: python3 -m agentic_music.engine") from None
    except TimeoutError:
        raise SongError("The engine did not answer in time.") from None
    if not accepted:
        raise SongError(message)
    if message:
        print(f"\r\x1b[KWARNING: {message}")


def obey(player, request):
    """Does what remote.py asks, and answers in the same form as the engine."""
    command = re.fullmatch(r"where|pause|play(?: (.+\.tidal))?(?: (?:(\d+):)?(\d+(?:\.\d+)?))?", request)
    if not command:
        return "error\nUse where, pause, play, or play with a song, a time such as 0:33, or both."
    path = pathlib.Path(command[1]) if command[1] else None
    start = int(command[2] or 0) * 60 + float(command[3]) if command[3] else None
    try:
        if request == "pause":
            player.pause()
        elif path or start is not None or (request == "play" and not player.playing):
            player.play(start, path)
    except SongError as error:
        return f"error\n{error}"
    except FileNotFoundError:
        return f"error\nThere is no {path or player.path}"
    if not player.song:
        return f"ok\n{status(player, 80)}"
    cycle = round(player.position() * player.song.cps, 2)
    return f"ok\n{player.path}, cycle {cycle}\n{status(player, 80)}"


def answer_remote(player, server):
    client, _ = server.accept()
    with client, contextlib.suppress(OSError):
        client.settimeout(5)
        with client.makefile("r", encoding="utf-8") as request:
            command = request.read()
        client.sendall(obey(player, command).encode())


def press(player, pressed):
    if pressed.count("space") % 2:
        player.pause() if player.playing else player.play()
    steps = pressed.count("right") - pressed.count("left")
    if steps:
        player.move(steps * STEP)


def run(player, server, engine):
    if player.song:
        player.play()
    while True:
        player.stop_at_end()
        if not engine.exists():
            player.engine_stopped()
        try:
            player.interrupt(microphone.in_use() or not engine.exists())
        except SongError as error:
            print(f"\r\x1b[K{error}")
        print(f"\r\x1b[K{status(player, shutil.get_terminal_size().columns)}", end="", flush=True)
        ready = select.select([sys.stdin, server], [], [], 0.1)[0]
        if server in ready:
            answer_remote(player, server)
        if sys.stdin not in ready:
            continue
        typed = os.read(sys.stdin.fileno(), 64)
        pressed = keys(typed)
        if not typed or "q" in pressed:
            return
        try:
            press(player, pressed)
        except SongError as error:
            print(f"\r\x1b[K{error}")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--socket", type=pathlib.Path, default=SOCKET)
    parser.add_argument("song", type=pathlib.Path, nargs="?", help="for example: solos/belief.tidal")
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
        if message := microphone.spare_headphones():
            print(message)
        print("space: pause or play   ← →: back or forward 5 seconds   q: quit")
        with listen(args.socket.with_name(PLAYER_SOCKET.name)) as server, single_keys():
            try:
                run(player, server, args.socket)
            except KeyboardInterrupt:
                pass
            finally:
                with contextlib.suppress(OSError):
                    send("hush", args.socket)
                    if player.muted:
                        send("unmuteAll", args.socket)  # or the next music would be silent
    except FileNotFoundError as error:
        sys.exit(f"There is no {error.filename}")
    except SongError as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
