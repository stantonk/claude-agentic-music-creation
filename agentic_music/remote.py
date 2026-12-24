"""Controls the open player: where, pause, play, or play with a song, a time such as 0:33, or both."""

import argparse
import pathlib
import sys

from agentic_music.play import PLAYER_SOCKET
from agentic_music.send import send


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--socket", type=pathlib.Path, default=PLAYER_SOCKET)
    parser.add_argument("request", nargs="+", help="for example: play solos/belief.tidal 0:33")
    args = parser.parse_args()
    # The player may have been started in another folder.
    request = [str(pathlib.Path(word).resolve()) if word.endswith(".tidal") else word for word in args.request]
    try:
        accepted, message = send(" ".join(request), args.socket)
    except (FileNotFoundError, ConnectionRefusedError):
        sys.exit("The player isn't open. Open it with: python3 -m agentic_music.play song.tidal")
    except TimeoutError:
        sys.exit("The player did not answer in time.")
    if not accepted:
        sys.exit(message)
    print(message)


if __name__ == "__main__":
    main()
