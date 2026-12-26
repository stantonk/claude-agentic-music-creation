"""Reads a recording of a whole song, and lines it up in beats and bars."""
import math
import pathlib
import subprocess
import tempfile
import typing

import numpy
import scipy.signal
import soundfile

from agentic_music.listen.harmony import pitch_classes
from agentic_music.listen.stems import RATE
from agentic_music.listen.stems import separate

FRAME = 0.01  # seconds
BANDS = {"sub": (30, 120), "bass": (120, 250), "low mid": (250, 1000), "mid": (1000, 4000), "high": (4000, 9000), "air": (9000, None)}
PARTS = ["drums", "bassline", "rest", "vocals"]
FLOOR = -50  # dB below the loudest bar; quieter than this counts as silence


class Song(typing.NamedTuple):
    """Levels are in dB below the loudest bar of the whole mix. `kick` and `clap` run from 0 to 1,
    against the song's strongest. `width` is the sides against the middle, above the bass."""
    bpm: float
    start: float  # seconds, where bar 0 begins
    beats: dict   # name -> one value per beat: BANDS, PARTS, level, hats, kick, clap, width
    bars: dict    # the same, per bar
    notes: dict   # "rest" and "bassline" -> per bar, how strong each of the 12 notes is, from C

    def seconds(self, bar):
        return self.start + bar * 4 * 60 / self.bpm


def load(path):
    """Returns left and right columns at RATE."""
    if pathlib.Path(path).suffix.lower() == ".wav":
        audio, rate = soundfile.read(path, dtype="float32", always_2d=True)
    else:
        with tempfile.TemporaryDirectory() as folder:
            wav = str(pathlib.Path(folder) / "song.wav")
            subprocess.run(["afconvert", "-f", "WAVE", "-d", f"LEI16@{RATE}", path, wav], check=True)
            audio, rate = soundfile.read(wav, dtype="float32", always_2d=True)
    if rate != RATE:
        shared = math.gcd(RATE, rate)
        audio = scipy.signal.resample_poly(audio, RATE // shared, rate // shared, axis=0).astype("float32")
    return (audio if audio.shape[1] > 1 else numpy.repeat(audio, 2, axis=1))[:, :2]


def listen(path):
    audio = load(path)
    middle, side = audio.mean(axis=1), (audio[:, 0] - audio[:, 1]) / 2
    parts = {name: part.mean(axis=1) for name, part in separate(audio).items()}
    # drum hits are sudden rises: low for the kick, higher up for claps and snares
    rises = lambda low, high: numpy.maximum(numpy.diff(numpy.sqrt(power(parts["drums"], low, high)), prepend=0), 0)
    thump, snap = rises(35, 150), rises(1000, 6000)
    bpm, first = tempo(thump + snap)
    period = 60 / bpm / FRAME
    count = int((len(thump) - first) / period)
    edges = (first + numpy.arange(count + 1) * period).astype(int)
    per_beat = lambda frames: numpy.array([frames[a:b].mean() for a, b in zip(edges[:-1], edges[1:])])
    strongest = lambda hits: numpy.array([hits[max(a - 3, 0):a + 6].max() for a in edges[:-1]])
    against_most = lambda hits: numpy.minimum(hits / (numpy.percentile(hits, 90) + 1e-9), 1)
    raw = {name: per_beat(power(middle, low, high)) for name, (low, high) in BANDS.items()}
    raw["level"] = sum(raw.values())
    raw.update({name: per_beat(power(parts[name], 30, None)) for name in PARTS})
    raw["hats"] = per_beat(power(parts["drums"], 7000, None))
    beats = {"kick": against_most(strongest(thump)), "clap": against_most(strongest(snap))}
    beats["width"] = numpy.sqrt(per_beat(power(side, 250, None)) / (per_beat(power(middle, 250, None)) + 1e-12))
    # which beat starts the bar: the one the biggest changes land on
    decibels = numpy.array([to_db(raw[name]) for name in BANDS])
    decibels = numpy.maximum(decibels, decibels.max() + FLOOR)
    change = numpy.abs(numpy.diff(decibels, axis=1, prepend=decibels[:, :1])).sum(axis=0)
    offset = max(range(4), key=lambda o: numpy.sort(change[o::4])[-max(count // 32, 3):].mean())
    whole = (count - offset) // 4 * 4
    in_bars = lambda values: values[offset:offset + whole].reshape(-1, 4).mean(axis=1)
    bars = {name: in_bars(values) for name, values in {**raw, **beats}.items()}
    top = to_db(bars["level"].max())
    for name in raw:
        beats[name] = numpy.maximum(to_db(raw[name]) - top, FLOOR)
        bars[name] = numpy.maximum(to_db(bars[name]) - top, FLOOR)
    # bar 0 is the first bar with sound, however much silence the recording starts with
    sounding = numpy.flatnonzero(bars["level"] > -30)
    skip, end = sounding[0], sounding[-1] + 1
    bars = {name: values[skip:end] for name, values in bars.items()}
    beats = {name: values[offset + skip * 4:offset + end * 4] for name, values in beats.items()}
    start = (first + (offset + skip * 4) * period) * FRAME
    edges = ((start + numpy.arange(end - skip + 1) * 4 * 60 / bpm) * RATE).astype(int)
    notes = {"rest": pitch_classes(parts["rest"], edges, 100, 1000), "bassline": pitch_classes(parts["bassline"], edges, 30, 250)}
    return Song(bpm, start, beats, bars, notes)


def power(samples, low, high):
    """How strong one band is, frame by frame."""
    band = scipy.signal.butter(4, [low, high], "bandpass", fs=RATE, output="sos") if high else scipy.signal.butter(4, low, "highpass", fs=RATE, output="sos")
    filtered = scipy.signal.sosfilt(band, samples)
    size = round(RATE * FRAME)
    frames = len(filtered) // size
    return (filtered[:frames * size].reshape(frames, size) ** 2).mean(axis=1)


def tempo(hits):
    """Dance music keeps one tempo, so try each and keep the one whose beats line up best and
    whose drums repeat every four bars. Returns it with the frame of the first beat."""
    frames = numpy.arange(len(hits))
    centred = hits - hits.mean()
    def sharpness(bpm, steps=16):
        period = 60 / bpm / FRAME
        spread = numpy.bincount((frames % period / period * steps).astype(int), hits, steps)
        return spread.max() / (spread.sum() + 1e-12), spread.argmax() / steps * period
    def repeats(bpm):
        lag = round(16 * 60 / bpm / FRAME)
        if lag + 2 >= len(centred):
            return 0
        return max(float((centred[l:] * centred[:-l]).sum()) for l in range(lag - 2, lag + 3)) / float((centred ** 2).sum() + 1e-12)
    rough = max(numpy.arange(100, 180, 0.25), key=lambda bpm: sharpness(bpm)[0] * (1 + max(repeats(bpm), 0)))
    bpm = max(numpy.arange(rough - 0.3, rough + 0.3, 0.01), key=lambda bpm: sharpness(bpm, 32)[0])
    return round(float(bpm), 2), sharpness(bpm, 64)[1]


def to_db(values):
    return 10 * numpy.log10(values + 1e-12)
