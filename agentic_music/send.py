"""Sends a pattern to the running engine. Prints ok, or the error and exits 1."""

import argparse
import pathlib
import socket
import sys

from agentic_music.engine import SOCKET


def send(code, path=SOCKET):
    """Returns None if the pattern is playing, or the error text."""
    with socket.socket(socket.AF_UNIX) as client:
        client.settimeout(15)
        client.connect(str(path))
        client.sendall(code.encode())
        client.shutdown(socket.SHUT_WR)
        with client.makefile("r", encoding="utf-8") as response:
            status, _, error = response.read().partition("\n")
    if status == "ok":
        return None
    return error or "The engine stopped before it answered."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--socket", type=pathlib.Path, default=SOCKET)
    parser.add_argument("code", help="for example: d1 $ sound \"bd sn\"")
    args = parser.parse_args()
    try:
        error = send(args.code, args.socket)
    except (FileNotFoundError, ConnectionRefusedError):
        sys.exit("The engine isn't running. Start it with: python -m agentic_music.engine")
    except TimeoutError:
        sys.exit("The engine did not answer in time.")
    if error:
        sys.exit(error)
    print("ok")


if __name__ == "__main__":
    main()
