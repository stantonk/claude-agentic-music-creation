"""uv run python -m measure.bass SONG FIRST_BAR LAST_BAR: what the bass line sounds like and how it moves."""
import sys
import numpy as np
import scipy.signal
from measure.stems import stems
R = 44100
path, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
parts, bpm, start = stems(path)
beat = 60 / bpm
i, j = int((start + a * 4 * beat) * R), int((start + b * 4 * beat) * R)
x = parts["bassline"][i:j]; mid, side = x.mean(axis=1), (x[:, 0] - x[:, 1]) / 2
def band(v, lo, hi): return scipy.signal.sosfiltfilt(scipy.signal.butter(4, [lo, hi], btype="band", fs=R, output="sos"), v)
db = lambda v: 20 * np.log10(np.sqrt(np.mean(np.square(v))) + 1e-9)
print(f"\n{path.split('/')[-1]} bars {a}-{b}: the bass line, {bpm:.0f} BPM")
total = db(mid)
print("tone, each band against the whole bass (dB): " + "  ".join(f"{lo}-{hi}: {db(band(mid, lo, hi)) - total:.0f}" for lo, hi in ((30, 60), (60, 120), (120, 250), (250, 500), (500, 1000), (1000, 2000), (2000, 5000))))
print(f"sides against middle: {db(side) - db(mid):.0f} dB")
env = np.abs(scipy.signal.hilbert(band(mid, 35, 2000)))
env = scipy.signal.sosfiltfilt(scipy.signal.butter(2, 40, fs=R, output="sos"), env)
step = int(beat * R / 4); n = len(env) // (step * 16) * step * 16
steps = env[:n].reshape(-1, step)
lvl = 20 * np.log10(steps.mean(axis=1).reshape(-1, 16).mean(axis=0) + 1e-9); lvl -= lvl.max()
print("level on each sixteenth of the bar (dB below loudest): " + " ".join(f"{v:.0f}" for v in lvl))
third = step // 3
rise = np.maximum(steps[:, :third].mean(axis=1) - np.roll(steps[:, -third:].mean(axis=1), 1), 0)
pat = rise.reshape(-1, 16).mean(axis=0); pat /= pat.max()
print("where notes start (0 to 9):                            " + " ".join(str(int(round(v * 9))) for v in pat))
level = 20 * np.log10(env + 1e-9); loud = np.percentile(level, 90)
print(f"sounding within 6 dB of full {np.mean(level > loud - 6) * 100:.0f}% of the time, within 20 dB {np.mean(level > loud - 20) * 100:.0f}%")
# the note on each sixteenth: strongest low peak with its harmonics
N = 16384; NAMES = "C C# D Eb E F F# G Ab A Bb B".split()
cands = np.arange(24, 60, 0.5); freqs = 440 * 2 ** ((cands - 69) / 12)
def pitch(w):
    if np.sqrt(np.mean(w * w)) < 10 ** (loud / 20) * 0.2: return None
    spec = np.abs(np.fft.rfft(w * np.hanning(len(w)), N))
    best, score = None, 0
    for m, f in zip(cands, freqs):
        s = sum(spec[int(round(f * h * N / R)) - 1:int(round(f * h * N / R)) + 2].max() / h for h in range(1, 5))
        s -= 0.5 * spec[int(round(f * 1.5 * N / R)) - 1:int(round(f * 1.5 * N / R)) + 2].max()
        if s > score: best, score = m, s
    return int(round(best))
low = scipy.signal.sosfiltfilt(scipy.signal.butter(4, 600, fs=R, output="sos"), mid)
seen = []
for bar in range(min(4, b - a)):
    row = [pitch(low[(bar * 16 + s) * step:(bar * 16 + s + 1) * step]) for s in range(16)]
    seen += [m for m in row if m is not None]
    print(f"  bar {a + bar}: " + " ".join("." if m is None else f"{NAMES[m % 12]}{m // 12 - 1}" for m in row))
if seen: print(f"lowest note {NAMES[min(seen) % 12]}{min(seen) // 12 - 1} ({440 * 2 ** ((min(seen) - 69) / 12):.0f} Hz), highest {NAMES[max(seen) % 12]}{max(seen) // 12 - 1}")
