"""Follow a lead guitar, with its slides and bends, using an FFT.

Follows the loudest frequency where the lead plays, so it works best on a clean solo.

    python3 -m examples.solo solo.wav
"""
import multiprocessing
import sys

from examples.audio import RATE
from examples.audio import Note
from examples.audio import read_wav
from examples.audio import show
from examples.audio import slices
from examples.audio import strongest

SLICE = 1024  # 64 ms
HOP = 320     # 20 ms


def solo_notes(samples):
    with multiprocessing.Pool() as pool:
        frames = pool.map(measure, slices(samples, SLICE, HOP), 32)

    notes = []
    playing = False
    for i, (level, pitch) in enumerate(frames):
        time = (i * HOP + SLICE / 2) / RATE
        if level < -38:
            playing = False
            continue
        # A small step is a bend. A big step, or getting louder again, is a new note.
        if playing and abs(pitch - notes[-1].pitches[-1]) < .6 and level < lowest + 7:
            last = notes[-1]
            notes[-1] = Note(last.start, time, max(last.level, level), last.pitches + [pitch])
            lowest = min(lowest, level) if time - last.start > .06 else level
        else:
            notes.append(Note(time, time, level, [pitch]))
            lowest = level
        playing = True
    return [n for n in notes if n.end - n.start >= .05]


def measure(samples):
    return strongest(samples, 234, 1015, 4096)


if __name__ == "__main__":
    for note in solo_notes(read_wav(sys.argv[1])):
        show([note])
        path = note.pitches[::max(1, len(note.pitches) // 8)]
        print("        path: " + " ".join(f"{pitch - 60:.1f}" for pitch in path))
