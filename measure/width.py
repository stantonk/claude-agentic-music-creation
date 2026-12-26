"""uv run python -m measure.width SONG FIRST_BAR LAST_BAR: which part and which band the side energy comes from."""
import sys
import numpy as np
import scipy.signal
from measure.stems import stems
R = 44100
path, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
parts, bpm, start = stems(path)
beat = 60 / bpm
i, j = int((start + a * 4 * beat) * R), int((start + b * 4 * beat) * R)
BANDS = ((40, 120), (120, 250), (250, 1000), (1000, 4000), (4000, 8000), (8000, 16000))
def band(v, lo, hi): return scipy.signal.sosfiltfilt(scipy.signal.butter(4, [lo, hi], btype="band", fs=R, output="sos"), v)
pw = lambda v: float(np.mean(np.square(v))) + 1e-14
db = lambda p: 10 * np.log10(p)
mix = parts["mix"][i:j]
total_side = pw((mix[:, 0] - mix[:, 1]) / 2); total_mid = pw(mix.mean(axis=1))
print(f"\n{path.split('/')[-1]} bars {a}-{b}. Whole mix: sides {db(total_side) - db(total_mid):.1f} dB against the middle")
print("part       share of all side energy   its own sides vs middle, by band: " + "  ".join(f"{lo}-{hi}" for lo, hi in BANDS) + "   left-right likeness")
for name in ("drums", "bassline", "vocals", "rest"):
    x = parts[name][i:j]; mid, side = x.mean(axis=1), (x[:, 0] - x[:, 1]) / 2
    row = []
    for lo, hi in BANDS:
        m, s = pw(band(mid, lo, hi)), pw(band(side, lo, hi))
        row.append(f"{db(s) - db(m):6.1f}" if db(m) > db(pw(mid)) - 45 else "     .")
    corr = float(np.corrcoef(x[:, 0], x[:, 1])[0, 1])
    print(f"{name:9s}  {pw(side) / sum(pw((parts[n][i:j][:, 0] - parts[n][i:j][:, 1]) / 2) for n in ('drums', 'bassline', 'vocals', 'rest')) * 100:5.0f}%   level {db(pw(mid) + pw(side)) - db(total_mid + total_side):6.1f}   " + " ".join(row) + f"   {corr:5.2f}")
print("whole mix, sides vs middle by band:                 " + " ".join(f"{db(pw(band((mix[:, 0] - mix[:, 1]) / 2, lo, hi))) - db(pw(band(mix.mean(axis=1), lo, hi))):6.1f}" for lo, hi in BANDS))
# is the side energy steady (pads, reverb) or in bursts (hits)?
for name in ("drums", "rest"):
    x = parts[name][i:j]; side = (x[:, 0] - x[:, 1]) / 2
    env = np.abs(scipy.signal.hilbert(side)); n = int(beat * R / 4)
    steps = env[:len(env) // (n * 4) * n * 4].reshape(-1, 4, n).mean(axis=2).mean(axis=0)
    lv = 20 * np.log10(steps + 1e-9); lv -= lv.max()
    print(f"{name} side energy through one beat, four slots (dB below loudest): " + " ".join(f"{v:.0f}" for v in lv))
