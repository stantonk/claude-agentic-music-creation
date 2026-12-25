"""Prints what a recording of a song is made of: uv run python -m agentic_music.listen song.m4a"""
import sys

import numpy

from agentic_music.listen.song import listen
from agentic_music.listen.structure import MEASURES
from agentic_music.listen.structure import find_drops
from agentic_music.listen.structure import find_sections

RATIOS = ("kick", "clap", "width")


def clock(seconds):
    return f"{int(seconds // 60)}:{seconds % 60:04.1f}"


def cell(name, value):
    return f"{value:9.2f}" if name in RATIOS else f"{value:9.1f}"


def report(path):
    song = listen(path)
    sections = find_sections(song)
    print(f"{path}\n{round(song.bpm, 1):g} beats a minute, {len(song.bars['level'])} bars, music starts at {clock(song.start)}")
    print("\nSections, by their typical bar. Levels are dB below the loudest bar. Kick and clap run 0 to 1.")
    print("Width is the sides against the middle. Voice is the share of bars with singing.")
    print(f"{'bar':>5} {'time':>7} {'bars':>4}  {'':10}{'voice':>6}" + "".join(f"{name:>9}" for name in MEASURES))
    for s in sections:
        span = slice(s.bar, s.bar + s.bars)
        voice = float((song.bars["vocals"][span] > -20).mean())
        print(f"{s.bar:5d} {clock(song.seconds(s.bar)):>7} {s.bars:4d}  {s.kind:10}{voice:6.0%}"
              + "".join(cell(name, float(numpy.median(song.bars[name][span]))) for name in MEASURES))
    for drop in find_drops(song, sections):
        print(f"\nDrop at bar {drop.bar}, {clock(drop.seconds)}. Near silence before it: {drop.quiet_beats} beats.")
        print("  bars before:  " + "".join(f"{n:>9}" for n in range(1 - len(drop.run_up["kick"]), 0)) + "     drop   change")
        for name in MEASURES:
            print(f"  {name:13} " + "".join(cell(name, v) for v in drop.run_up[name]) + cell(name, drop.change[name]))


if __name__ == "__main__":
    for path in sys.argv[1:]:
        report(path)
