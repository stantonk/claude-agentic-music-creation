"""Find the notes in a hummed or sung melody, with YIN instead of an FFT.

The loudest frequency in a voice is often an overtone, not the note. YIN slides the
sound against itself to find how long it takes to repeat.

    python3 -m transcribe.voice humming.wav
"""
import multiprocessing
import sys

from transcribe.audio import RATE
from transcribe.audio import Note
from transcribe.audio import loudness
from transcribe.audio import read_wav
from transcribe.audio import show
from transcribe.audio import slices
from transcribe.audio import yin

WINDOW = 700  # 44 ms
HOP = 160     # 10 ms
LOW = 70      # Hz
HIGH = 1000


def voice_notes(samples):
    with multiprocessing.Pool() as pool:
        frames = pool.map(measure, slices(samples, WINDOW + RATE // LOW, HOP), 32)
    quiet = max(-60, max(level for level, _, _ in frames) - 32)

    notes = []
    singing = False
    for i, (level, pitch, roughness) in enumerate(frames):
        time = (i * HOP + WINDOW / 2) / RATE
        if level < quiet or roughness > .25:
            singing = False
            continue
        if singing:
            last = notes[-1]
            recent = last.pitches[-6:]
            same_pitch = abs(pitch - sum(recent) / len(recent)) < .7
            sung_again = level > min(f[0] for f in frames[i - 6:i]) + 7 if time - last.start > .1 else False
        if singing and same_pitch and not sung_again:
            notes[-1] = Note(last.start, time, max(last.level, level), last.pitches + [pitch])
        else:
            notes.append(Note(time, time, level, [pitch]))
        singing = True
    return [n for n in notes if n.end - n.start >= .05]


def measure(samples):
    return loudness(samples[:WINDOW]), *yin(samples, WINDOW, LOW, HIGH, .1)


if __name__ == "__main__":
    show(voice_notes(read_wav(sys.argv[1])))
