"""Finds a song's key, the chord in each bar, and the note the bass plays under it."""
import numpy

from agentic_music.listen.stems import RATE

NOTES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
STEPS = ["I", "bII", "II", "bIII", "III", "IV", "bV", "V", "bVI", "VI", "bVII", "VII"]
SILENT = -30   # dB below the loudest bar: a part this quiet has no notes worth naming
CLEAR = 0.5    # a chord's three notes must hold this share of what sounds in the bar
NEAR = 0.35    # of a semitone: further than this from a note belongs to no note
# How much each note of the scale is used in a major and a minor key (Krumhansl and Kessler)
MAJOR = [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]
MINOR = [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]
MAJOR_CHORDS = ("I", "ii", "iii", "IV", "V", "vi")
MINOR_CHORDS = ("i", "bIII", "iv", "v", "bVI", "bVII")
CHORDS = {f"{NOTES[root]}{suffix}": [root, (root + third) % 12, (root + 7) % 12]
          for root in range(12) for suffix, third in (("", 4), ("m", 3))}


def pitch_classes(samples, edges, low, high):
    """How strong each of the 12 notes is in each bar, between low and high Hz. Column 0 is C.
    edges are where the bars start and end, in samples. Assumes normal tuning, A at 440 Hz."""
    bars = numpy.zeros((len(edges) - 1, 12))
    for bar, (start, end) in enumerate(zip(edges[:-1], edges[1:])):
        sound = samples[start:end]
        if len(sound) < 2:
            continue
        strength = numpy.abs(numpy.fft.rfft(sound * numpy.hanning(len(sound)))) ** 2
        pitch = numpy.fft.rfftfreq(len(sound), 1 / RATE)
        kept = (pitch >= low) & (pitch <= high)
        note = 69 + 12 * numpy.log2(pitch[kept] / 440)
        kept[kept] = numpy.abs(note - numpy.round(note)) < NEAR
        note = numpy.round(69 + 12 * numpy.log2(pitch[kept] / 440)).astype(int)
        bars[bar] = numpy.bincount(note % 12, strength[kept], 12)
    return bars


def find_chords(song):
    """One chord a bar, such as "Em" or "C", from the synths, pads and guitars. None where they
    are silent or no chord fits."""
    chords = []
    for level, notes in zip(song.bars["rest"], song.notes["rest"]):
        share = notes / (notes.sum() + 1e-12)
        best = max(CHORDS, key=lambda name: share[CHORDS[name]].sum())
        chords.append(best if level > SILENT and share[CHORDS[best]].sum() > CLEAR else None)
    return chords


def find_bass_notes(song):
    """One note a bar, such as "E", from the bass line. None where it is silent."""
    return [NOTES[int(notes.argmax())] if level > SILENT else None
            for level, notes in zip(song.bars["bassline"], song.notes["bassline"])]


def find_key(song):
    """The key most of the chords belong to, and whose home chord is played most: "E minor".
    When two keys tie, the one whose usual mix of notes is closer to the song's. None without chords."""
    chords = [chord for chord in find_chords(song) if chord]
    if not chords:
        return None
    used = numpy.zeros(12)
    for part in ("rest", "bassline"):
        for level, notes in zip(song.bars[part], song.notes[part]):
            if level > SILENT:
                used += notes / (notes.sum() + 1e-12)
    def fit(key):
        minor = key.endswith("minor")
        home = NOTES[tonic(key)] + ("m" if minor else "")
        belonging = sum(numeral(chord, key) in (MINOR_CHORDS if minor else MAJOR_CHORDS) for chord in chords)
        usual = numpy.corrcoef(used, numpy.roll(MINOR if minor else MAJOR, tonic(key)))[0, 1]
        return belonging + chords.count(home) + usual / 2
    return max((f"{note} {kind}" for note in NOTES for kind in ("major", "minor")), key=fit)


def numeral(chord, key):
    """Where a chord sits in a key: "C" in "E minor" is "bVI". Minor chords are in small letters."""
    minor = chord.endswith("m")
    step = STEPS[(NOTES.index(chord.removesuffix("m")) - tonic(key)) % 12]
    return step.replace("I", "i").replace("V", "v") if minor else step


def tonic(key):
    return NOTES.index(key.split()[0])
