"""Sends a pattern to the running engine. Prints ok, or the error and exits 1."""

import argparse
import pathlib
import socket
import sys

from agentic_music.engine import SOCKET


def send(code, path=SOCKET):
    """Returns whether Tidal accepted the pattern, and an error or a warning about the sound."""
    with socket.socket(socket.AF_UNIX) as client:
        client.settimeout(15)
        client.connect(str(path))
        client.sendall(code.encode())
        client.shutdown(socket.SHUT_WR)
        with client.makefile("r", encoding="utf-8") as response:
            status, _, message = response.read().partition("\n")
    if not status:
        message = "The engine stopped before it answered."
    return status == "ok", message


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--socket", type=pathlib.Path, default=SOCKET)
    parser.add_argument("code", help="for example: d1 $ sound \"bd sn\"")
    args = parser.parse_args()
    try:
        accepted, message = send(args.code, args.socket)
    except (FileNotFoundError, ConnectionRefusedError):
        sys.exit("The engine isn't running. Start it with: python -m agentic_music.engine")
    except TimeoutError:
        sys.exit("The engine did not answer in time.")
    if not accepted:
        sys.exit(message)
    print("ok")
    if message:
        print(f"WARNING: {message}", file=sys.stderr)


if __name__ == "__main__":
    main()
