"""uv run python -m measure.synths SONG FIRST_BAR LAST_BAR: what the synths (everything but drums, bass and voice) are like."""
import sys
import numpy as np
import scipy.signal
from measure.stems import stems
R = 44100
path, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
parts, bpm, start = stems(path)
beat = 60 / bpm
i, j = int((start + a * 4 * beat) * R), int((start + b * 4 * beat) * R)
x = parts["rest"][i:j]; mid, side = x.mean(axis=1), (x[:, 0] - x[:, 1]) / 2
def band(v, lo, hi): return scipy.signal.sosfiltfilt(scipy.signal.butter(4, [lo, hi], btype="band", fs=R, output="sos"), v)
db = lambda v: 20 * np.log10(np.sqrt(np.mean(np.square(v))) + 1e-9)
print(f"{path.split('/')[-1]} bars {a}-{b}: the synths")
print("band          level   sides-vs-middle")
total = db(mid)
for lo, hi in ((100, 250), (250, 500), (500, 1000), (1000, 2000), (2000, 4000), (4000, 8000), (8000, 16000)):
    print(f"{lo:5d}-{hi:<6d} {db(band(mid, lo, hi)) - total:6.1f}   {db(band(side, lo, hi)) - db(band(mid, lo, hi)):6.1f}")
env = np.abs(scipy.signal.hilbert(band(mid, 200, 8000)))
env = scipy.signal.sosfiltfilt(scipy.signal.butter(2, 40, fs=R, output="sos"), env)
n = int(beat * R); beats = env[:len(env) // n * n].reshape(-1, n).mean(axis=0)
slots = 20 * np.log10(beats[:len(beats) // 16 * 16].reshape(16, -1).mean(axis=1) + 1e-9); slots -= slots.max()
print("loudness through one beat, in 16 slots (dB below the loudest): " + " ".join(f"{v:.0f}" for v in slots))
# how steady: share of time the level is within 6 dB of its usual loud level
level = 20 * np.log10(env + 1e-9); loud = np.percentile(level, 90)
print(f"sounding within 6 dB of full: {np.mean(level > loud - 6) * 100:.0f}% of the time; within 20 dB: {np.mean(level > loud - 20) * 100:.0f}%")
# note starts per bar: sudden rises in the upper band
hi = np.abs(scipy.signal.hilbert(band(mid, 1000, 8000))); hi = scipy.signal.sosfiltfilt(scipy.signal.butter(2, 30, fs=R, output="sos"), hi)
step = int(beat * R / 4); steps = hi[:len(hi) // step * step].reshape(-1, step)
rise = np.maximum(steps[:, :step // 3].mean(axis=1) - np.roll(steps[:, -step // 3:].mean(axis=1), 1), 0)
pattern = rise[:len(rise) // 16 * 16].reshape(-1, 16).mean(axis=0); pattern /= pattern.max()
print("where notes start in the bar (16 steps, 0 to 9): " + " ".join(str(int(round(v * 9))) for v in pattern))
