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


class RiserTest(unittest.TestCase):
    """Renders a two-second rise to a file. Nothing reaches the speakers."""

    @classmethod
    def setUpClass(cls):
        cls.rendered = render({
            "rise": {},
            "dull": {"riseto": 1500},
            "sooner": {"late": 2},
            "held": {"risefrom": 2000, "riseto": 2000},
            "held_plain": {"risefrom": 2000, "riseto": 2000, "jet": 0},
            "cleared": {"clearlows": 600},
        }, synth="riser")

    def test_it_gets_brighter_all_the_way_up(self):
        left, _ = self.rendered["rise"]
        steps = [brightness(between(left, start, start + 0.3)) for start in (0.1, 0.6, 1.1, 1.6)]
        self.assertEqual(sorted(steps), steps)
        self.assertGreater(steps[-1], 4 * steps[0])

    def test_it_comes_out_of_nothing_and_rushes_in_at_the_end(self):
        left, _ = self.rendered["rise"]
        early, middle, late = (loudness(between(left, start, start + 0.2)) for start in (0.4, 0.9, 1.75))
        self.assertLess(early, 0.05 * late)
        self.assertLess(middle, 0.15 * late)
        self.assertGreater(middle, 2 * early)

    def test_late_sets_how_long_it_waits(self):
        usual, _ = self.rendered["rise"]
        sooner, _ = self.rendered["sooner"]
        self.assertGreater(loudness(between(sooner, 0.9, 1.1)), 2 * loudness(between(usual, 0.9, 1.1)))
        self.assertAlmostEqual(1, loudness(between(sooner, 1.6, 1.95)) / loudness(between(usual, 1.6, 1.95)), delta=0.6)

    def test_jet_rings_like_a_plane_going_over(self):
        for name, wanted in (("held", self.assertGreater), ("held_plain", self.assertLess)):
            with self.subTest(name=name):
                left, _ = self.rendered[name]
                sound = between(left, 1.4, 1.9)
                ringing = sum(strength(sound, note + shift) for note in (500, 1000, 1500) for shift in range(-12, 13, 4))
                between_them = sum(strength(sound, note + shift) for note in (750, 1250, 1750) for shift in range(-12, 13, 4))
                wanted(ringing, 2 * between_them)

    def test_it_fades_in_and_stops_dead(self):
        left, _ = self.rendered["rise"]
        late = loudness(between(left, 1.75, 1.95))
        self.assertLess(loudness(between(left, 0, 0.02)), 0.02 * late)
        self.assertLess(loudness(between(left, 2.0, 2.05)), 0.02 * late)

    def test_it_rumbles_underneath(self):
        left, _ = self.rendered["rise"]
        sound = between(left, 1.2, 1.95)
        rumble = sum(strength(sound, low) for low in range(60, 160, 5))
        higher = sum(strength(sound, high) for high in range(400, 500, 5))
        self.assertGreater(rumble, 2 * higher)

    def test_clearlows_empties_the_rumble_only_at_the_very_end(self):
        usual, _ = self.rendered["rise"]
        cleared, _ = self.rendered["cleared"]
        rumble = lambda sound: sum(strength(sound, low) for low in range(60, 125, 5))
        self.assertLess(rumble(between(cleared, 1.8, 1.98)), 0.5 * rumble(between(usual, 1.8, 1.98)))
        self.assertAlmostEqual(1, rumble(between(cleared, 1.0, 1.5)) / rumble(between(usual, 1.0, 1.5)), delta=0.5)

    def test_each_ear_hears_its_own_noise(self):
        self.assertGreater(difference(self.rendered["rise"]), 1)

    def test_riseto_sets_how_bright_it_ends(self):
        bright, _ = self.rendered["rise"]
        dull, _ = self.rendered["dull"]
        self.assertGreater(brightness(between(bright, 1.6, 1.9)), 2 * brightness(between(dull, 1.6, 1.9)))


def render(cases, synth="trancesaw"):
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
                [0.01, [\\s_new, \\%s, 1001, 1, 0, \\out, 20, \\freq, %d, \\sustain, 2] ++ knobs],
                [0.01, [\\s_new, \\listen, 1002, 1, 0]],
                [2.11, [\\c_set, 0, 0]]
            ]).recordNRT(path ++ ".osc", path ++ ".wav", sampleRate: %d,
                headerFormat: "WAV", sampleFormat: "int16",
                options: ServerOptions.new.numOutputBusChannels_(2),
                action: { left = left - 1; if(left == 0) { 0.exit } });
        };
        %s
        """ % (REPO / "agentic_music/synths.scd", len(cases), folder, synth, NOTE, RATE, jobs))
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


def brightness(samples):
    """How fast the sound wiggles: the size of its sample-to-sample steps, next to its size."""
    return loudness([b - a for a, b in zip(samples, samples[1:])]) / loudness(samples)


def between(samples, start, end):
    return samples[int(start * RATE):int(end * RATE)]


if __name__ == "__main__":
    unittest.main()
