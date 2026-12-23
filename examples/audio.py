"""What the note finders share. Plain Python, no audio libraries."""
import array
import cmath
import functools
import math
import typing
import wave

RATE = 16000
NAMES = "C C# D D# E F F# G G# A A# B".split()


class Note(typing.NamedTuple):
    start: float     # seconds
    end: float
    level: float     # loudest point, in dB
    pitches: list    # MIDI note numbers over time, with fractions: 60 is middle C

    @property
    def pitch(self):
        return sorted(self.pitches)[len(self.pitches) // 2]


def read_wav(path):
    with wave.open(path) as w:
        if (w.getframerate(), w.getnchannels(), w.getsampwidth()) != (RATE, 1, 2):
            raise SystemExit(f"Convert it first: afconvert -f WAVE -d LEI16@{RATE} -c 1 in.m4a out.wav")
        return [v / 32768 for v in array.array("h", w.readframes(w.getnframes()))]


def midi(hz):
    return 69 + 12 * math.log2(hz / 440)


def name(pitch):
    return f"{NAMES[round(pitch) % 12]}{round(pitch) // 12 - 1}"


def show(notes):
    for n in notes:
        cents = (n.pitch - round(n.pitch)) * 100
        print(f"{n.start:6.2f}s to {n.end:6.2f}s  {n.level:4.0f} dB  {name(n.pitch):>3} {cents:+3.0f} cents"
              f"  Tidal note {round(n.pitch) - 60}")


def db(level):
    return 20 * math.log10(level + 1e-9)


def loudness(samples):
    return db(math.sqrt(sum(v * v for v in samples) / len(samples)))


def slices(samples, size, hop):
    return [samples[i:i + size] for i in range(0, len(samples) - size, hop)]


def spectrum(samples, size):
    """How loud each frequency is. Bin k is k * RATE / size Hz."""
    n = len(samples)
    faded = [v * (.5 - .5 * math.cos(2 * math.pi * i / n)) for i, v in enumerate(samples)]
    return [abs(v) * 4 / n for v in fft(faded + [0.0] * (size - n))[:size // 2]]


def fft(samples):
    """size must be a power of two."""
    n = len(samples)
    if n == 1:
        return samples
    even = fft(samples[::2])
    odd = [a * b for a, b in zip(twiddles(n), fft(samples[1::2]))]
    return [a + b for a, b in zip(even, odd)] + [a - b for a, b in zip(even, odd)]


@functools.lru_cache(maxsize=None)
def twiddles(n):
    return [cmath.exp(-2j * math.pi * k / n) for k in range(n // 2)]


def strongest(samples, low, high, size):
    """The loudest frequency between low and high Hz, as (dB, MIDI pitch)."""
    levels = spectrum(samples, size)
    k = max(range(round(low * size / RATE), round(high * size / RATE)), key=levels.__getitem__)
    peak = k + between(*(math.log(v + 1e-9) for v in levels[k - 1:k + 2]))
    return db(levels[k]), midi(peak * RATE / size)


def yin(samples, window, low, high, good):
    """How long the sound takes to repeat, as (MIDI pitch, how imperfectly it repeats).

    Finds the note even when an overtone is louder. 0 is a perfect repeat, and above
    about 0.25 there is no clear note. The first repeat below good is the note: too high a
    limit jumps up to a loud overtone, too low jumps down when something else is ringing.
    Needs window + RATE / low samples.
    """
    shortest, longest = RATE // high, RATE // low
    first = samples[:window]
    total = 0
    differences = [1.0]
    for lag in range(1, longest + 1):
        difference = sum((a - b) ** 2 for a, b in zip(first, samples[lag:lag + window]))
        total += difference
        differences.append(difference * lag / total if total else 1.0)
    lags = range(shortest, longest)
    # The first good repeat, not the best one: two or three repeats also match well.
    lag = next((i for i in lags if differences[i] < good and differences[i] <= differences[i + 1]),
               None) or min(lags, key=differences.__getitem__)
    exact = lag + between(*differences[lag - 1:lag + 2])
    return midi(RATE / exact), differences[lag]


def between(before, peak, after):
    """Where the true peak is between three points, from -0.5 to 0.5."""
    curve = before - 2 * peak + after
    return max(-.5, min(.5, (before - after) / (2 * curve))) if curve else 0
