"""Prints what a recording of a song is made of: uv run python -m agentic_music.listen song.m4a"""
import sys

import numpy

from agentic_music.listen.harmony import find_bass_notes
from agentic_music.listen.harmony import find_chords
from agentic_music.listen.harmony import find_key
from agentic_music.listen.harmony import numeral
from agentic_music.listen.song import listen
from agentic_music.listen.structure import MEASURES
from agentic_music.listen.structure import find_drops
from agentic_music.listen.structure import find_sections

RATIOS = ("kick", "clap", "width")


def clock(seconds):
    return f"{int(seconds // 60)}:{seconds % 60:04.1f}"


def cell(name, value):
    return f"{value:9.2f}" if name in RATIOS else f"{value:9.1f}"


def loop(names):
    """Bars as text, with a pattern that repeats written once: "Em Em C D, twice"."""
    words = [name or "-" for name in names]
    for length in (2, 4, 8, 16):
        if len(words) > length and len(words) % length == 0 and words == words[:length] * (len(words) // length):
            times = len(words) // length
            return " ".join(words[:length]) + (", twice" if times == 2 else f", {times} times")
    return " ".join(words)


def report(path):
    song = listen(path)
    sections = find_sections(song)
    print(f"{path}\n{round(song.bpm, 1):g} beats a minute, {len(song.bars['level'])} bars, music starts at {clock(song.start)}")
    key, chords, bass = find_key(song), find_chords(song), find_bass_notes(song)
    print(f"Key: {key or 'not found'}")
    print("\nSections, by their typical bar. Levels are dB below the loudest bar. Kick and clap run 0 to 1.")
    print("Width is the sides against the middle. Voice is the share of bars with singing.")
    print(f"{'bar':>5} {'time':>7} {'bars':>4}  {'':10}{'voice':>6}" + "".join(f"{name:>9}" for name in MEASURES))
    for s in sections:
        span = slice(s.bar, s.bar + s.bars)
        voice = float((song.bars["vocals"][span] > -20).mean())
        print(f"{s.bar:5d} {clock(song.seconds(s.bar)):>7} {s.bars:4d}  {s.kind:10}{voice:6.0%}"
              + "".join(cell(name, float(numpy.median(song.bars[name][span]))) for name in MEASURES))
    print("\nChords in each bar, and their place in the key. The bass notes, where they aren't the chords' own.")
    for s in sections:
        span = slice(s.bar, s.bar + s.bars)
        heard = loop(chords[span]) + "  (" + loop([chord and key and numeral(chord, key) for chord in chords[span]]).split(",")[0] + ")" if any(chords[span]) else ""
        under = "bass " + loop(bass[span]) if any(bass[span]) and bass[span] != [chord and chord.removesuffix("m") for chord in chords[span]] else ""
        print(f"{s.bar:5d}  {s.kind:10} " + "  ".join(text for text in (heard, under) if text))
    for drop in find_drops(song, sections):
        print(f"\nDrop at bar {drop.bar}, {clock(drop.seconds)}. Near silence before it: {drop.quiet_beats} beats.")
        print("  bars before:  " + "".join(f"{n:>9}" for n in range(1 - len(drop.run_up["kick"]), 0)) + "     drop   change")
        for name in MEASURES:
            print(f"  {name:13} " + "".join(cell(name, v) for v in drop.run_up[name]) + cell(name, drop.change[name]))


if __name__ == "__main__":
    for path in sys.argv[1:]:
        report(path)
