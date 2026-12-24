import array
import cmath
import math
import pathlib
import subprocess
import tempfile
import unittest
import wave

from agentic_music.engine import SCLANG
from agentic_music.tidal import REPO

RATE = 44100


class ChannelEffectsTest(unittest.TestCase):
    """Renders two strings, a fifth apart, to a file. Nothing reaches the speakers."""

    @classmethod
    def setUpClass(cls):
        cls.rendered = render({
            "off": ({"squash": 0, "neckpickup": 0, "screamer": 0, "klon": 0, "guitaramp": 0, "imperial": 0,
                     "lowcut": 0, "place": 0}, 0.1),
            "neckpickup": ({"neckpickup": 1}, 0.1),
            "loud": ({"guitaramp": 0.6}, 0.1),
            "quiet": ({"guitaramp": 0.6}, 0.01),
            "screamer": ({"screamer": 0.6, "guitaramp": 0.6}, 0.01),
            "klon": ({"klon": 0.6, "guitaramp": 0.6}, 0.01),
            "faint_screamer": ({"screamer": 0.5}, 0.0002),
            "faint_klon": ({"klon": 0.3}, 0.0002),
            "soft_screamer": ({"screamer": 0.5}, 0.01),
            "hard_screamer": ({"screamer": 0.5}, 0.1),
            "imperial": ({"imperial": 0.5}, 0.1),
            "quiet_imperial": ({"imperial": 0.5}, 0.01),
            "lowcut": ({"guitaramp": 0.6, "lowcut": 200}, 0.1),
            "left": ({"guitaramp": 0.6, "place": -0.5}, 0.1),
            "right": ({"guitaramp": 0.6, "place": 0.5}, 0.1),
        })

    def test_the_effects_change_nothing_at_0(self):
        self.assertAlmostEqual(0.05, strength(self.rendered["off"], 300), places=3)
        self.assertLess(strength(self.rendered["off"], 150), 0.0001)

    def test_the_neck_pickup_brings_out_low_notes(self):
        self.assertGreater(strength(self.rendered["neckpickup"], 300), 0.1)

    def test_the_strings_of_a_chord_distort_each_other(self):
        loud = self.rendered["loud"]
        self.assertGreater(strength(loud, 150), 0.1 * strength(loud, 300))

    def test_the_amp_brings_up_faint_muted_strings(self):
        ratio = loudness(self.rendered["loud"]) / loudness(self.rendered["quiet"])
        self.assertLess(ratio, 2)  # they went in 10 times quieter

    def test_the_imperial_follows_the_touch_more_than_the_marshall(self):
        marshall = loudness(self.rendered["loud"]) / loudness(self.rendered["quiet"])
        imperial = loudness(self.rendered["imperial"]) / loudness(self.rendered["quiet_imperial"])
        self.assertGreater(imperial, 1.5 * marshall)

    def test_the_pedals_boost_as_their_circuits_do(self):
        # Worked out from the part values, for sounds too faint to distort: at 300 and 450 Hz.
        for pedal, low, high in (("screamer", 12.43, 16.08), ("klon", 6.99, 8.00)):
            sound = self.rendered["faint_" + pedal]
            self.assertAlmostEqual(
                high / low, strength(sound, 450) / strength(sound, 300), delta=0.03
            )

    def test_the_screamer_squashes_but_keeps_some_touch(self):
        ratio = loudness(self.rendered["hard_screamer"]) / loudness(self.rendered["soft_screamer"])
        self.assertGreater(ratio, 1.5)  # they went in 10 times louder
        self.assertLess(ratio, 5)

    def test_each_pedal_drives_the_amp_harder(self):
        for pedal in ("screamer", "klon"):
            self.assertGreater(
                loudness(self.rendered[pedal]), 1.05 * loudness(self.rendered["quiet"])
            )

    def test_the_low_cut_thins_the_amp_only_at_the_bottom(self):
        amp, cut = self.rendered["loud"], self.rendered["lowcut"]
        self.assertLess(strength(cut, 150), 0.3 * strength(amp, 150))
        self.assertGreater(strength(cut, 450), 0.9 * strength(amp, 450))

    def test_the_amp_can_be_placed_to_one_side_without_getting_louder(self):
        # These are all the left speaker. The right one mirrors it.
        centre, left, right = (loudness(self.rendered[name]) for name in ("loud", "left", "right"))
        self.assertGreater(left, 2 * right)
        self.assertAlmostEqual(1, (left ** 2 + right ** 2) / (2 * centre ** 2), delta=0.02)


def render(cases):
    with tempfile.TemporaryDirectory() as folder:
        jobs = "\n".join(
            f'render.("{name}", [{", ".join(effect_node(*each) for each in effects.items())}], {level});'
            for name, (effects, level) in cases.items()
        )
        script = pathlib.Path(folder, "render.scd")
        script.write_text("""
        var effects = "%s".load.(2), left = %d;
        var strings = SynthDef(\\strings, { |level|
            Out.ar(20, (SinOsc.ar([300, 450]).sum * level * 0.5) ! 2)
        });
        var listen = SynthDef(\\listen, { Out.ar(0, In.ar(20, 2)) });
        var render = { |name, chain, level|
            var path = "%s" +/+ name;
            Score((effects ++ [strings, listen]).collect { |each|
                [0.0, [\\d_recv, each.asBytes]]
            } ++ [
                [0.01, [\\s_new, \\strings, 1001, 1, 0, \\level, level]],
            ] ++ chain ++ [
                [0.01, [\\s_new, \\listen, 1003, 1, 0]],
                [1.5, [\\c_set, 0, 0]]
            ]).recordNRT(path ++ ".osc", path ++ ".wav", sampleRate: %d,
                headerFormat: "WAV", sampleFormat: "int16",
                options: ServerOptions.new.numOutputBusChannels_(2),
                action: { left = left - 1; if(left == 0) { 0.exit } });
        };
        %s
        """ % (REPO / "agentic_music/channel_effects.scd", len(cases), folder, RATE, jobs))
        try:
            output = subprocess.run(
                [SCLANG, "-u", "57192", script],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                timeout=30,
            ).stdout.decode()
        except subprocess.TimeoutExpired as error:
            raise AssertionError((error.stdout or b"").decode()[-3000:])
        try:
            return {name: last_second(pathlib.Path(folder, name + ".wav")) for name in cases}
        except FileNotFoundError:
            raise AssertionError(output[-3000:])


def effect_node(effect, amount):
    return (
        f"[0.01, [\\s_new, \\dirt_{effect}2, -1, 1, 0, "
        f"\\dryBus, 20, \\effectBus, 30, \\{effect}, {amount}]]"
    )


def last_second(path):
    with wave.open(str(path)) as recording:
        samples = array.array("h", recording.readframes(recording.getnframes()))
    left = [sample / 32768 for sample in samples[::2]]
    return left[RATE // 4:RATE // 4 + RATE]


def strength(samples, frequency):
    turn = -2j * math.pi * frequency / RATE
    return 2 * abs(sum(s * cmath.exp(turn * i) for i, s in enumerate(samples))) / len(samples)


def loudness(samples):
    return math.sqrt(sum(s * s for s in samples) / len(samples))


if __name__ == "__main__":
    unittest.main()
