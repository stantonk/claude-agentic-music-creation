"""Records what the engine plays to a WAV file, until Ctrl-C or for --seconds."""

import argparse
import contextlib
import os
import pathlib
import signal
import socket
import struct
import sys
import time
import wave

from agentic_music.engine import SCSYNTH_PORT
from agentic_music.engine import stop

BUFFER_FRAMES = 16384  # written to disk in halves, so up to 0.2 s can be lost at the end


class RecordError(Exception):
    pass


@contextlib.contextmanager
def recording(path, port=SCSYNTH_PORT):
    """Has SuperCollider's sound server write its output to path, an absolute path."""
    # High numbers, which SuperDirt doesn't reach. The process id lets two recordings overlap.
    buffer = 262143 - os.getpid() % 100000
    node = 2_000_000_000 + os.getpid()
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as server:
        server.settimeout(5)
        server.connect(("127.0.0.1", port))
        ask(server, "/b_alloc", buffer, BUFFER_FRAMES, 2)
        try:
            ask(server, "/b_write", buffer, str(path), "wav", "int24", 0, 0, 1)
            try:
                # Added at the end of the root group, after everything that makes sound.
                server.send(
                    message("/s_new", "system_diskout_2", node, 1, 0, "i_in", 0, "i_bufNum", buffer)
                )
                ask(server, "/sync", 1)
                yield
            finally:
                server.send(message("/n_free", node))
                ask(server, "/b_close", buffer)
        finally:
            ask(server, "/b_free", buffer)


def ask(server, address, *arguments):
    """Sends a command and waits until it is done."""
    try:
        server.send(message(address, *arguments))
        answer = server.recv(1024)
    except ConnectionRefusedError:
        raise RecordError(
            "The engine isn't running. Start it with: python -m agentic_music.engine"
        ) from None
    except TimeoutError:
        raise RecordError("SuperCollider did not answer in time.") from None
    if answer.startswith(b"/fail"):
        words = [part.decode(errors="replace") for part in answer.split(b"\0") if len(part) > 3]
        raise RecordError(f"SuperCollider could not record: {' '.join(words[2:])}")


def message(address, *arguments):
    """An OSC message with string and integer arguments."""
    types = "," + "".join("s" if isinstance(value, str) else "i" for value in arguments)
    packet = padded(address) + padded(types)
    for value in arguments:
        packet += padded(value) if isinstance(value, str) else struct.pack(">i", value)
    return packet


def padded(text):
    data = text.encode() + b"\0"
    return data + b"\0" * (-len(data) % 4)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=float, help="stop by itself after this long")
    parser.add_argument("file", type=pathlib.Path, help="for example: ~/Music/song.wav")
    args = parser.parse_args()
    path = args.file.expanduser().resolve()
    if path.suffix != ".wav":
        sys.exit("The file name must end in .wav")
    if path.exists():
        sys.exit(f"{path} already exists. Choose another name.")
    if not path.parent.is_dir():
        sys.exit(f"There is no folder {path.parent}")

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGHUP, stop)
    try:
        with recording(path):
            print(f"Recording to {path}. Press Ctrl-C to stop.", flush=True)
            if args.seconds is None:
                signal.pause()
            time.sleep(args.seconds)
    except KeyboardInterrupt:
        pass
    except RecordError as error:
        sys.exit(str(error))
    with wave.open(str(path)) as saved:
        print(f"Saved {saved.getnframes() / saved.getframerate():.1f} seconds.")


if __name__ == "__main__":
    main()
