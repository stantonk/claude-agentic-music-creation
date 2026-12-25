import array
import pathlib
import subprocess
import tempfile
import unittest
import wave

from agentic_music.engine import SCLANG
from agentic_music.tidal import REPO
from tests.test_channel_effects import RATE
from tests.test_channel_effects import loudness
from tests.test_channel_effects import strength

NOTE = 400


class TranceSawTest(unittest.TestCase):
    """Renders two-second notes to files. Nothing reaches the speakers."""

    @classmethod
    def setUpClass(cls):
        cls.rendered = render({
            "wide_open": {"spread": 1},
            "gentle": {"spread": 0.4},
            "narrow": {"spread": 0.4, "width": 0},
            "one_wave": {"sides": 0, "spread": 0, "duck": 0},
            "ducked": {"sides": 0, "duck": 0.6, "cycle": 8, "cps": 0.5},
            "ducked_from_the_middle_of_a_beat": {"sides": 0, "duck": 0.6, "cycle": 8.125, "cps": 0.5},
        })

    def test_seven_waves_sit_where_the_jp_8000_puts_them(self):
        sound = mono(self.rendered["wide_open"])
        gaps = max(strength(sound, NOTE * ratio) for ratio in (0.91, 0.96, 1.04, 1.085))
        for ratio in (0.88998, 0.93712, 0.98048, 1, 1.01991, 1.06217, 1.10745):
            with self.subTest(ratio=ratio):
                self.assertGreater(strength(sound, NOTE * ratio), 3 * gaps)

    def test_a_little_spread_stays_in_tune(self):
        sound = mono(self.rendered["gentle"])
        self.assertLess(strength(sound, NOTE * 1.03), 0.05 * loudness(sound))

    def test_width_puts_different_waves_in_each_ear(self):
        self.assertGreater(difference(self.rendered["gentle"]), 0.2)
        self.assertLess(difference(self.rendered["narrow"]), 0.01)

    def test_a_note_starts_at_once_and_holds_steady(self):
        left, _ = self.rendered["one_wave"]
        steady = loudness(between(left, 0.5, 0.6))
        for start in (0.02, 1, 1.8):
            with self.subTest(start=start):
                self.assertAlmostEqual(1, loudness(between(left, start, start + 0.1)) / steady, delta=0.15)

    def test_duck_dips_on_every_beat(self):
        left, _ = self.rendered["ducked"]
        for beat in (0.5, 1, 1.5):
            with self.subTest(beat=beat):
                dip = loudness(between(left, beat + 0.01, beat + 0.03)) / loudness(between(left, beat - 0.05, beat - 0.01))
                self.assertLess(dip, 0.6)

    def test_duck_follows_the_song_and_not_the_start_of_the_note(self):
        left, _ = self.rendered["ducked_from_the_middle_of_a_beat"]
        start = loudness(between(left, 0.01, 0.03))
        next_beat = loudness(between(left, 0.26, 0.28))
        self.assertLess(next_beat, 0.6 * start)


def render(cases):
    with tempfile.TemporaryDirectory() as folder:
        jobs = "\n".join(
            f'render.("{name}", [{", ".join(f"{chr(92)}{knob}, {value}" for knob, value in knobs.items())}]);'
            for name, knobs in cases.items()
        )
        script = pathlib.Path(folder, "render.scd")
        script.write_text("""
        var synths = "%s".load.(2), left = %d;
        var listen = SynthDef(\\listen, { Out.ar(0, In.ar(20, 2) * 0.2) });
        var render = { |name, knobs|
            var path = "%s" +/+ name;
            Score((synths ++ [listen]).collect { |each| [0.0, [\\d_recv, each.asBytes]] } ++ [
                [0.01, [\\s_new, \\trancesaw, 1001, 1, 0, \\out, 20, \\freq, %d, \\sustain, 2] ++ knobs],
                [0.01, [\\s_new, \\listen, 1002, 1, 0]],
                [2.01, [\\c_set, 0, 0]]
            ]).recordNRT(path ++ ".osc", path ++ ".wav", sampleRate: %d,
                headerFormat: "WAV", sampleFormat: "int16",
                options: ServerOptions.new.numOutputBusChannels_(2),
                action: { left = left - 1; if(left == 0) { 0.exit } });
        };
        %s
        """ % (REPO / "agentic_music/synths.scd", len(cases), folder, NOTE, RATE, jobs))
        try:
            output = subprocess.run(
                [SCLANG, "-u", "57193", script],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                timeout=30,
            ).stdout.decode()
        except subprocess.TimeoutExpired as error:
            raise AssertionError((error.stdout or b"").decode()[-3000:])
        try:
            return {name: both_ears(pathlib.Path(folder, name + ".wav")) for name in cases}
        except FileNotFoundError:
            raise AssertionError(output[-3000:])


def both_ears(path):
    with wave.open(str(path)) as recording:
        samples = array.array("h", recording.readframes(recording.getnframes()))
    start = RATE // 100  # the note starts 0.01 seconds in
    return [[sample / 32768 for sample in samples[ear::2]][start:] for ear in (0, 1)]


def mono(ears):
    return [(left + right) / 2 for left, right in zip(*ears)][RATE // 4:RATE // 4 + RATE]


def difference(ears):
    left, right = (between(ear, 0.25, 1.75) for ear in ears)
    return loudness([a - b for a, b in zip(left, right)]) / loudness(left)


def between(samples, start, end):
    return samples[int(start * RATE):int(end * RATE)]


if __name__ == "__main__":
    unittest.main()
