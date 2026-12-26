"""Find each pluck on a guitar, its note, and what else is ringing.

A pluck is a jump in volume. YIN finds its note, read a few times as the thump of the
pick fades, and an FFT shows the overtones and other strings.

    python3 -m transcribe.guitar guitar.wav
"""
import sys
import typing

from transcribe.audio import RATE
from transcribe.audio import db
from transcribe.audio import loudness
from transcribe.audio import midi
from transcribe.audio import name
from transcribe.audio import read_wav
from transcribe.audio import slices
from transcribe.audio import spectrum
from transcribe.audio import yin

HOP = 160     # 10 ms
WINDOW = 640  # 40 ms
LOW = 70      # Hz
READINGS = (3, 6, 9, 13, 17)  # 30 to 170 ms after the pluck. The middle one wins
SIZE = 8192


class Pluck(typing.NamedTuple):
    start: float      # seconds
    level: float      # dB
    pitch: float      # MIDI note number
    overtones: list   # the five loudest, as (MIDI pitch, dB below the loudest)


def plucks(samples):
    levels = [loudness(s) for s in slices(samples, HOP, HOP)]
    starts = []
    for i in range(4, len(levels) - 3):
        jump = levels[i] - min(levels[max(0, i - 6):i])
        if levels[i] > -56 and jump > 9 and (not starts or i - starts[-1] > 6):
            starts.append(i)

    found = []
    for i in starts:
        readings = [yin(samples[(i + later) * HOP:], WINDOW, LOW, 1200, .25) for later in READINGS
                    if (i + later) * HOP + WINDOW + RATE // LOW < len(samples)]
        clear = sorted(pitch for pitch, roughness in readings if roughness < .25)
        if not clear:
            continue
        pitch = clear[len(clear) // 2]
        ringing = samples[(i + READINGS[0]) * HOP:][:2048]
        found.append(Pluck(i * HOP / RATE, max(levels[i:i + 8]), pitch, overtones(ringing)))
    return found


def overtones(samples):
    levels = spectrum(samples, SIZE)
    peaks = [k for k in range(LOW * SIZE // RATE, 2150 * SIZE // RATE)
             if levels[k - 1] < levels[k] >= levels[k + 1]]
    loudest = []
    for k in sorted(peaks, key=levels.__getitem__, reverse=True):
        if all(abs(k - other) > 14 for other in loudest):
            loudest.append(k)
    return [(midi(k * RATE / SIZE), db(levels[k]) - db(levels[loudest[0]])) for k in loudest[:5]]


if __name__ == "__main__":
    for p in plucks(read_wav(sys.argv[1])):
        print(f"{p.start:6.2f}s  {p.level:4.0f} dB  {name(p.pitch):>3}  Tidal note {round(p.pitch) - 60:3d}"
              "  ringing: " + ", ".join(f"{name(pitch)} {level:.0f}" for pitch, level in p.overtones))
