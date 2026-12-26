import contextlib
import io
import pathlib
import subprocess
import tempfile
import unittest

try:
    import numpy
    import soundfile
except ImportError:
    raise unittest.SkipTest("the listening tools are not installed: scripts/install.sh --listen")

from agentic_music.listen.__main__ import report
from agentic_music.listen.harmony import find_bass_notes
from agentic_music.listen.harmony import find_chords
from agentic_music.listen.harmony import find_key
from agentic_music.listen.harmony import numeral
from agentic_music.listen.song import Song
from agentic_music.listen.song import listen
from agentic_music.listen.structure import find_drops
from agentic_music.listen.structure import find_sections

RATE = 22050
BEAT = 0.5      # 120 beats a minute
LEAD_IN = 5.37  # recordings start with dead air, and never exactly on the beat


class ListenTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as folder:
            path = str(pathlib.Path(folder) / "dance.wav")
            soundfile.write(path, dance_track(), RATE)
            cls.song = listen(path)
            printed = io.StringIO()
            with contextlib.redirect_stdout(printed):
                report(path)
            cls.report = printed.getvalue()
        cls.sections = find_sections(cls.song)

    def test_tempo(self):
        self.assertAlmostEqual(120, self.song.bpm, delta=0.1)

    def test_report(self):
        self.assertIn("120 beats a minute, 32 bars, music starts at 0:05.4", self.report)
        self.assertRegex(self.report, r"\n   20  0:45.4    8  drop +0%")
        self.assertIn("Drop at bar 20, 0:45.4. Near silence before it: 1 beats.", self.report)

    def test_reads_other_formats_and_one_channel(self):
        with tempfile.TemporaryDirectory() as folder:
            path = str(pathlib.Path(folder) / "dance.m4a")
            wav = str(pathlib.Path(folder) / "mono.wav")
            soundfile.write(wav, dance_track()[:, 0], RATE)
            subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", wav, path], check=True)
            self.assertAlmostEqual(120, listen(path).bpm, delta=0.1)

    def test_first_bar_starts_where_the_music_does(self):
        self.assertAlmostEqual(LEAD_IN, self.song.start, delta=0.03)

    def test_silence_at_either_end_is_left_out(self):
        self.assertEqual(32, len(self.song.bars["level"]))

    def test_kick_is_found_only_where_it_plays(self):
        kick = self.song.bars["kick"]
        self.assertLess(kick[:4].max(), 0.2)
        self.assertGreater(kick[4:12].min(), 0.6)
        self.assertLess(kick[12:20].max(), 0.2)

    def test_parts_are_told_apart(self):
        self.assertLess(self.song.bars["rest"][5], -30)
        self.assertGreater(self.song.bars["rest"][13], -15)
        self.assertLess(self.song.bars["bassline"][13], -30)
        self.assertGreater(self.song.bars["bassline"][5], -15)

    def test_width_tells_the_wide_pad_from_the_middle_kick(self):
        self.assertGreater(self.song.bars["width"][13], 0.6)
        self.assertLess(self.song.bars["width"][5], 0.1)

    def test_sections(self):
        self.assertEqual(
            [(0, "intro"), (4, "groove"), (12, "breakdown"), (16, "build"), (20, "drop"), (28, "outro")],
            [(s.bar, s.kind) for s in self.sections])

    def test_key(self):
        self.assertEqual("E minor", find_key(self.song))

    def test_chords_where_the_pad_plays(self):
        chords = find_chords(self.song)
        self.assertEqual(["Em", "Em", "C", "D"], chords[0:4])
        self.assertEqual(["Em", "Em", "C", "D"], chords[20:24])
        self.assertEqual([None] * 4, chords[4:8])

    def test_bass_notes_where_the_bass_plays(self):
        notes = find_bass_notes(self.song)
        self.assertEqual(["E", "E", "C", "D"], notes[4:8])
        self.assertEqual(["E", "E", "C", "D"], notes[24:28])
        self.assertEqual([None] * 4, notes[0:4])

    def test_numerals_place_a_chord_in_its_key(self):
        self.assertEqual(["i", "bVI", "bVII"], [numeral(chord, "E minor") for chord in ("Em", "C", "D")])
        self.assertEqual(["I", "vi", "IV", "V"], [numeral(chord, "G major") for chord in ("G", "Em", "C", "D")])

    def test_report_names_the_key_and_each_sections_chords(self):
        self.assertIn("\nKey: E minor\n", self.report)
        self.assertRegex(self.report, r"\n    0  intro      Em Em C D  \(i i bVI bVII\)\n")
        self.assertRegex(self.report, r"\n    4  groove     bass E E C D, twice\n")
        self.assertRegex(self.report, r"\n   20  drop       Em Em C D, twice  \(i i bVI bVII\)\n")

    def test_a_song_of_only_drums_has_no_key(self):
        silent = {"rest": numpy.full(8, -50.0), "bassline": numpy.full(8, -50.0)}
        drums = Song(126, 0.2, {}, silent, {"rest": numpy.zeros((8, 12)), "bassline": numpy.zeros((8, 12))})
        self.assertIsNone(find_key(drums))
        self.assertEqual([None] * 8, find_chords(drums))

    def test_drop(self):
        [drop] = find_drops(self.song, self.sections)
        self.assertEqual(20, drop.bar)
        self.assertAlmostEqual(LEAD_IN + 20 * 4 * BEAT, drop.seconds, delta=0.03)
        self.assertEqual(1, drop.quiet_beats)
        self.assertGreater(drop.change["bassline"], 20)
        self.assertGreater(drop.change["kick"], 0.6)
        self.assertLess(abs(drop.change["rest"]), 3)


def dance_track():
    """Bars: 0 pad, 4 kick and bass, 12 pad, 16 pad and a rising hiss with a silent last beat,
    20 kick, bass, pad and hats, 28 pad. The chords go E minor, E minor, C, D."""
    rng = numpy.random.default_rng(1)
    bar = int(4 * BEAT * RATE)
    t = numpy.arange(bar) / RATE
    beat_t = t % BEAT
    kick = numpy.sin(2 * numpy.pi * 55 * beat_t) * numpy.exp(-beat_t * 14)
    fade = numpy.minimum(1, numpy.minimum(t, t[-1] - t) / 0.005)
    basses, pads = [], []
    for root, notes in ((82.41, (329.63, 392.00, 493.88)), (82.41, (329.63, 392.00, 493.88)),
                        (65.41, (329.63, 392.00, 523.25)), (73.42, (369.99, 440.00, 587.33))):
        basses.append(0.4 * numpy.sin(2 * numpy.pi * root * t) * ((t + BEAT / 2) % BEAT < BEAT / 2))
        pad = fade * sum(0.12 * numpy.sin(2 * numpy.pi * f * t) for f in notes)
        pads.append(numpy.stack([pad, numpy.roll(pad, 40) * -1], axis=1))
    hat = 0.25 * rng.standard_normal(bar) * numpy.exp(-((t + BEAT / 2) % BEAT) * 40)
    middle = lambda x: numpy.stack([x, x], axis=1)
    bars = []
    for number in range(32):
        bass, wide_pad = basses[number % 4], pads[number % 4]
        if number < 4 or 12 <= number < 16 or number >= 28:
            bars.append(wide_pad)
        elif number < 12:
            bars.append(middle(0.7 * (kick + bass)))
        elif number < 20:
            rise = 0.02 * 2 ** (number - 16 + t / t[-1]) * rng.standard_normal(bar)
            both = wide_pad + middle(rise)
            if number == 19:
                both[int(3 * BEAT * RATE):] = 0
            bars.append(both)
        else:
            bars.append(wide_pad + middle(kick + bass + hat))
    silence = [numpy.zeros((int(LEAD_IN * RATE), 2))]
    return numpy.concatenate(silence + bars + silence).astype("float32")
