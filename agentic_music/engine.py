"""Starts SuperCollider and Tidal, then plays the patterns that send.py sends."""

import argparse
import contextlib
import os
import pathlib
import signal
import socket
import struct
import subprocess
import sys
import time

from agentic_music import microphone
from agentic_music.tidal import REPO
from agentic_music.tidal import TidalError
from agentic_music.tidal import TidalSession

SCLANG = pathlib.Path("/Applications/SuperCollider.app/Contents/MacOS/sclang")
SUPERDIRT_PORT = 57120
SCSYNTH_PORT = 57110
SOCKET = REPO / ".engine.sock"
LOG = REPO / ".superdirt.log"
SETTLE = 3  # seconds for headphones to go back to playing music


class EngineError(Exception):
    pass


@contextlib.contextmanager
def superdirt():
    """Runs SuperCollider with SuperDirt, writing its output to LOG."""
    if not SCLANG.exists():
        raise EngineError("SuperCollider isn't installed. Run scripts/install.sh first.")
    check_port_is_free()
    with LOG.open("w") as log:
        process = subprocess.Popen(
            [SCLANG, pathlib.Path(__file__).with_name("superdirt.scd")],
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,  # its own group, so scsynth can be stopped with it
        )
    try:
        wait_for_superdirt(process)
        yield process
    finally:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(5)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()


def check_port_is_free():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.bind(("127.0.0.1", SUPERDIRT_PORT))
        except OSError:
            raise EngineError(
                f"Port {SUPERDIRT_PORT} is already in use. "
                "Is the engine or SuperCollider already running?"
            ) from None


def wait_for_superdirt(process, timeout=60):
    # SuperCollider waits instead of quitting after an error, hence the time limit.
    deadline = time.monotonic() + timeout
    while f"SuperDirt: listening on port {SUPERDIRT_PORT}" not in read_log():
        if process.poll() is not None or time.monotonic() > deadline:
            last_lines = "\n".join(read_log().splitlines()[-20:])
            raise EngineError(f"SuperDirt did not start. Last output:\n{last_lines}")
        time.sleep(0.1)


def audio_problem(port=SCSYNTH_PORT):
    """Asks SuperCollider how fast its audio is running. Returns a warning, or None."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as client:
        client.settimeout(1)
        client.sendto(b"/status\0,\0\0\0", ("127.0.0.1", port))
        try:
            answer = client.recv(1024)
        except OSError:
            return "Sound has stopped. Restart the engine."
    expected, actual = struct.unpack(">dd", answer[-16:])  # the last two values
    if abs(actual - expected) > expected * 0.02:
        return (
            f"Sound will be distorted: it is made for {expected:.0f} Hz but playing at "
            f"{actual:.0f} Hz. Bluetooth headphones do this while their microphone is in "
            "use. Restart the engine once it isn't."
        )
    return None


def read_log():
    return LOG.read_text(errors="replace")


@contextlib.contextmanager
def listen(path):
    """A socket that only this user can open."""
    path.unlink(missing_ok=True)  # left behind if the engine was killed
    with socket.socket(socket.AF_UNIX) as server:
        old_mask = os.umask(0o177)
        try:
            server.bind(str(path))
        finally:
            os.umask(old_mask)
        server.listen()
        server.settimeout(1)
        try:
            yield server
        finally:
            path.unlink(missing_ok=True)


def serve(server, tidal, supercollider, spoiled):
    """Plays what it is sent. Returns when the sound needs to be started again: headphones
    leave it distorted once their microphone has been used."""
    last_used = time.monotonic()
    said = None
    while True:
        if microphone.headphones_in_use():
            spoiled = True
            last_used = time.monotonic()
        elif spoiled and time.monotonic() - last_used > SETTLE:
            return
        message = microphone.spare_headphones()
        if message and message != said:
            print(message, flush=True)
            said = message
        if supercollider.poll() is not None:
            raise EngineError(f"SuperCollider has stopped. See {LOG}")
        if not tidal.is_running():
            raise EngineError("Tidal has stopped.")
        try:
            client, _ = server.accept()
        except TimeoutError:
            continue
        with client:
            client.settimeout(5)
            try:
                reply(client, tidal)
            except OSError as error:
                print(f"Lost a sender: {error}", file=sys.stderr)


def reply(client, tidal):
    with client.makefile("r", encoding="utf-8") as request:
        code = request.read()
    print(code, flush=True)
    try:
        tidal.send(code)
        problem = audio_problem()
        answer = f"ok\n{problem}" if problem else "ok"
    except TidalError as error:
        print(error, file=sys.stderr, flush=True)
        answer = f"error\n{error}"
    client.sendall(answer.encode())


def run(path):
    while True:
        if message := microphone.spare_headphones():
            print(message, flush=True)
        spoiled = microphone.headphones_in_use()
        print("Starting SuperCollider and Tidal...", flush=True)
        with superdirt() as supercollider:
            with contextlib.closing(TidalSession(SUPERDIRT_PORT)) as tidal:
                with listen(path) as server:
                    print("Ready. Press Ctrl-C to stop.", flush=True)
                    serve(server, tidal, supercollider, spoiled)
        print("Your headphones' microphone was used, which spoils the sound.", flush=True)


def stop(signum, frame):
    raise KeyboardInterrupt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--socket", type=pathlib.Path, default=SOCKET)
    args = parser.parse_args()
    # Closing the terminal or a plain kill should clean up like Ctrl-C does.
    # SIGINT is set too because background jobs start with it ignored.
    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGHUP, stop)
    try:
        run(args.socket)
    except KeyboardInterrupt:
        print("\nStopped.")
    except (EngineError, TidalError) as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
