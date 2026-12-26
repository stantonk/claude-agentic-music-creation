"""Find the notes in a whistled melody, with an FFT.

A whistle is almost a pure tone, so the loudest frequency is the note.

    python3 -m transcribe.whistle whistle.wav
"""
import cmath
import math
import multiprocessing
import sys

from transcribe.audio import RATE
from transcribe.audio import Note
from transcribe.audio import read_wav
from transcribe.audio import show
from transcribe.audio import slices
from transcribe.audio import strongest

SLICE = 640   # 40 ms
HOP = 160     # 10 ms


def whistle_notes(samples):
    with multiprocessing.Pool() as pool:
        frames = pool.map(measure, slices(samples, SLICE, HOP), 32)
    quiet = max(-60, max(level for level, _ in frames) - 30)
    off = tuning([frame for frame in frames if frame[0] > quiet])

    notes = []
    previous = None
    for i, (level, pitch) in enumerate(frames):
        time = (i * HOP + SLICE / 2) / RATE
        pitch -= off
        nearest = round(pitch) if level > quiet else None
        if nearest is not None and nearest == previous:
            last = notes[-1]
            notes[-1] = Note(last.start, time, max(last.level, level), last.pitches + [pitch])
        elif nearest is not None:
            notes.append(Note(time, time, level, [pitch]))
        previous = nearest
    return [n for n in notes if n.end - n.start >= .04]


def measure(samples):
    return strongest(samples, 660, 2350, 2048)


def tuning(frames):
    """How far from standard tuning the whole whistle is, from -0.5 to 0.5 semitones."""
    return cmath.phase(sum(cmath.rect(10 ** (level / 20), 2 * math.pi * pitch)
                           for level, pitch in frames)) / (2 * math.pi)


if __name__ == "__main__":
    show(whistle_notes(read_wav(sys.argv[1])))
