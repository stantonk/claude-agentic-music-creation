import array
import math
import pathlib
import subprocess
import tempfile
import unittest
import wave

from agentic_music.engine import SCLANG
from agentic_music.tidal import REPO
from tests.test_channel_effects import strength

RATE = 44100
CEILING = 0.9
BUS = 7


class FinishTest(unittest.TestCase):
    """Renders a chord with a kick on every beat to files. Nothing reaches the speakers."""

    @classmethod
    def setUpClass(cls):
        cls.rendered = render({
            "off": {"finish": 0, "level": 0.3},
            "off_tone": {"finish": 0, "level": 0.95, "kick": 0},
            "on": {"finish": 1, "level": 0.3},
            "half": {"finish": 0.5, "level": 0.3},
            "faint": {"finish": 1, "level": 0.03},
            "too_loud": {"finish": 1, "level": 3},
            "bass": {"finish": 0.72, "level": 0.7, "kick": 0, "note": 55},
            "wide_low": {"finish": 1, "level": 0.1, "kick": 0, "note": 50, "wide": 1},
            "wide_high": {"finish": 1, "level": 0.1, "kick": 0, "note": 1000, "wide": 1},
            "rumble": {"finish": 1, "level": 0.1, "kick": 0, "note": 12},
        })

    def test_changes_nothing_at_0(self):
        left, right = self.rendered["off_tone"]
        self.assertAlmostEqual(0.95, max(map(abs, left)), delta=0.001)  # over the ceiling
        self.assertAlmostEqual(0.95 / math.sqrt(2), loudness(left), delta=0.001)
        self.assertEqual(left, right)

    def test_the_music_is_fuller_at_the_same_peak(self):
        self.assertGreater(density(self.rendered["on"]), 1.3 * density(self.rendered["off"]))

    def test_the_knob_works_gradually(self):
        off, half, on = (loudness(self.rendered[name][0]) for name in ("off", "half", "on"))
        self.assertLess(off, half)
        self.assertLess(half, on)

    def test_never_goes_over_the_ceiling(self):
        for name in ("on", "too_loud"):
            with self.subTest(name=name):
                peak = max(abs(sample) for side in self.rendered[name] for sample in side)
                self.assertLessEqual(peak, CEILING + 0.001)

    def test_does_not_crackle_when_the_bass_is_loud(self):
        # Crackle is new sound above the note: here, everything but the 55 Hz bass.
        left = self.rendered["bass"][0]
        dirt = [strength(left, 55 * times) for times in range(2, 40)]
        self.assertLess(math.hypot(*dirt), 0.02 * strength(left, 55))

    def test_brings_up_quiet_music_more_than_loud(self):
        ratio = loudness(self.rendered["on"][0]) / loudness(self.rendered["faint"][0])
        self.assertLess(ratio, 7)  # it went in 10 times louder
        self.assertGreater(ratio, 2)  # and a breakdown should still be quieter than a drop

    def test_the_low_end_moves_to_the_middle_and_the_rest_stays_wide(self):
        self.assertLess(width(self.rendered["wide_low"]), 0.35 * width(self.rendered["wide_high"]))

    def test_takes_out_rumble_too_low_to_hear(self):
        self.assertLess(loudness(self.rendered["rumble"][0]), 0.35 * loudness(self.rendered["wide_high"][0]))


def render(cases):
    with tempfile.TemporaryDirectory() as folder:
        jobs = "\n".join(
            f'render.("{name}", {settings.pop("finish")}, [{", ".join(f"{chr(92)}{key}, {value}" for key, value in settings.items())}]);'
            for name, settings in cases.items()
        )
        script = pathlib.Path(folder, "render.scd")
        script.write_text("""
        var finish = "%s".load.(2, %d), left = %d;
        var music = SynthDef(\\music, { |level = 0.1, kick = 1, note = 220, wide = 0|
            var beat = EnvGen.ar(Env.perc(0.001, 0.15), Impulse.ar(2));
            var chord = SinOsc.ar(note * [1, 1]) * [1, 1 - (wide * 2)] * (1 - (kick * 0.7));
            Out.ar(20, (chord + (SinOsc.ar(55) * beat * kick * 1.7)).clip2(2) * level)
        });
        var listen = SynthDef(\\listen, { Out.ar(0, In.ar(20, 2)) });
        var render = { |name, amount, settings|
            var path = "%s" +/+ name;
            Score((finish ++ [music, listen]).collect { |each|
                [0.0, [\\d_recv, each.asBytes]]
            } ++ [
                [0.01, [\\s_new, \\music, 1001, 1, 0] ++ settings],
                [0.01, [\\s_new, \\dirt_finish2, 1002, 1, 0, \\dryBus, 20, \\effectBus, 30, \\finish, amount]],
                [0.01, [\\s_new, \\listen, 1003, 1, 0]],
                [0.01, [\\s_new, \\finish, 1004, 1, 0]],
                [2.5, [\\c_set, 0, 0]]
            ]).recordNRT(path ++ ".osc", path ++ ".wav", sampleRate: %d,
                headerFormat: "WAV", sampleFormat: "int16",
                options: ServerOptions.new.numOutputBusChannels_(2),
                action: { left = left - 1; if(left == 0) { 0.exit } });
        };
        %s
        """ % (REPO / "agentic_music/finish.scd", BUS, len(cases), folder, RATE, jobs))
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
            return {name: both_sides(pathlib.Path(folder, name + ".wav")) for name in cases}
        except FileNotFoundError:
            raise AssertionError(output[-3000:])


def both_sides(path):
    """The last two seconds, once everything has settled."""
    with wave.open(str(path)) as recording:
        samples = array.array("h", recording.readframes(recording.getnframes()))
    return tuple([sample / 32768 for sample in samples[side::2]][RATE // 2:RATE * 5 // 2] for side in (0, 1))


def loudness(samples):
    return math.sqrt(sum(s * s for s in samples) / len(samples))


def density(sides):
    return loudness(sides[0]) / max(map(abs, sides[0]))


def width(sides):
    return loudness([(left - right) / 2 for left, right in zip(*sides)])


if __name__ == "__main__":
    unittest.main()
