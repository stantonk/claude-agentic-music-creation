"""uv run python -m measure.melody SONG FIRST_BAR LAST_BAR KEY_PC [PART]: the tune in a part, one note per sixteenth, as note names and scale steps."""
import sys
import numpy as np
from measure.stems import stems
R = 44100
path, a, b, home = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
part = sys.argv[5] if len(sys.argv) > 5 else "vocals"
parts, bpm, start = stems(path)
x = parts[part].mean(axis=1)
step = 60 / bpm / 4
N = 8192
NAMES = "C C# D Eb E F F# G Ab A Bb B".split()
cands = np.arange(45, 86, 0.25)  # midi
freqs = 440 * 2 ** ((cands - 69) / 12)
bins = np.fft.rfftfreq(N, 1 / R)
loud = np.sqrt(np.mean(np.square(x[int((start + a * 16 * step) * R):int((start + b * 16 * step) * R)])))
def pitch(t):
    i = int(t * R); w = x[i:i + int(step * R)]
    if len(w) < 512: return None
    level = np.sqrt(np.mean(w * w))
    if level < loud * 0.25: return None
    w = w * np.hanning(len(w)); spec = np.abs(np.fft.rfft(w, N))
    best, score = None, 0
    for m, f in zip(cands, freqs):
        s = 0
        for h in range(1, 7):
            k = int(round(f * h / (R / N)))
            if k + 1 < len(spec): s += spec[k - 1:k + 2].max() / h ** 0.5
        # punish candidates an octave too low: energy halfway between harmonics
        k = int(round(f * 1.5 / (R / N))); s -= spec[k - 1:k + 2].max() * 0.5
        k = int(round(f * 0.5 / (R / N))); s -= 0
        if s > score: best, score = m, s
    return int(round(best))
print(f"{path.split('/')[-1]} {part} bars {a}-{b}, key note {NAMES[home]}. Steps from the key note in brackets; . is silence")
for bar in range(a, b):
    row = [pitch(start + (bar * 16 + s) * step) for s in range(16)]
    out, last = [], object()
    for m in row:
        if m is None: out.append(" . ")
        elif m == last: out.append(" - ")
        else: out.append(f"{NAMES[m % 12]}{m // 12 - 1}".ljust(3))
        last = m
    degs = []
    last = object()
    for m in row:
        if m is not None and m != last: degs.append(str((m - home) % 12))
        last = m
    print(f"{bar:4d}  " + " ".join(out) + "   [" + " ".join(degs) + "]")
