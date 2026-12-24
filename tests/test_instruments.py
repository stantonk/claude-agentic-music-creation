import array
import json
import math
import pathlib
import struct
import subprocess
import tempfile
import unittest
import wave

from agentic_music.engine import SCLANG
from agentic_music.tidal import REPO

KICK = "karoryfer.big-rusty-drums/Samples/kick_24/kick"
BASS = "karoryfer.growlybass/sustain"
GUITAR = "karoryfer.black-and-green-guitars/Samples/green/ord"
PIANO = "SplendidGrandPiano/Samples"
MUTED = "karoryfer.shinyguitar/Samples/electric"


class InstrumentsTest(unittest.TestCase):
    """Runs the real SuperCollider language, without its sound server."""

    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as folder:
            for microphone in ("kick", "oh"):
                for hardness in (1, 2, 10):
                    for take in (1, 2, 3):
                        name = f"k_vl{hardness}_rr{take}.wav"
                        write_silence(pathlib.Path(folder, KICK, microphone, name))
            for note in ("e3", "gb3", "db4"):  # E, G flat and D flat, from the low string up
                for take in (1, 2):
                    name = f"twang_{note}_f_rr{take}.wav"
                    write_silence(pathlib.Path(folder, GUITAR, name))
            write_recording(pathlib.Path(folder, GUITAR, "twang_a4_f_rr1.wav"), 8000)
            write_recording(pathlib.Path(folder, GUITAR, "twang_a4_f_rr2.wav"), 2000)
            write_recording(pathlib.Path(folder, GUITAR, "twang_a4_f_rr3.wav"), 2000, pick=12000)
            for name in ("strings1_rr1", "strings1_rr2", "strings2_rr1", "string1_rr1"):
                write_silence(pathlib.Path(folder, MUTED, f"mute_{name}_2.wav"))
            for name in ("FF A1", "Mf A#1", "Mf D3", "Mp D3", "PP D3", "PP B-1"):
                write_silence(pathlib.Path(folder, PIANO, f"{name}.wav"))
            for loudness in ("ff", "f"):
                write_silence(pathlib.Path(folder, BASS, f"e2_{loudness}_rr1.wav"))
            write_tone(pathlib.Path(folder, "tone.wav"), 440)
            cls.picked = pick_recordings(folder)
            cls.plain = read_left(pathlib.Path(folder, "plain.wav"))
            cls.bent = read_left(pathlib.Path(folder, "bent.wav"))
            cls.vibrato = read_left(pathlib.Path(folder, "vibrato.wav"))

    def test_plays_the_hardest_hit_by_default(self):
        self.assertEqual({"vl10"}, hardnesses(self.picked["hardest"]))

    def test_a_higher_n_is_a_softer_hit(self):
        self.assertEqual({"vl2"}, hardnesses(self.picked["softer"]))

    def test_n_past_the_softest_stays_on_the_softest(self):
        self.assertEqual({"vl1"}, hardnesses(self.picked["softest"]))

    def test_varies_the_take(self):
        self.assertEqual(3, len(set(self.picked["hardest"])))

    def test_two_microphones_play_the_same_take(self):
        self.assertEqual(self.picked["hardest"], self.picked["room"])

    def test_a_note_plays_its_own_recording(self):
        self.assertEqual("e3", self.picked["low_e"][0])
        self.assertEqual("db4", self.picked["d_flat"][0])

    def test_guitar_recordings_are_bent_into_tune(self):
        self.assertAlmostEqual(-0.10, self.picked["low_e"][1], places=3)
        self.assertAlmostEqual(-0.07, self.picked["d_flat"][1], places=3)

    def test_a_note_without_a_recording_bends_the_nearest(self):
        name, note = self.picked["g"]
        self.assertEqual("gb3", name)
        self.assertAlmostEqual(0.76, note, places=3)

    def test_guitar_takes_come_out_equally_loud(self):
        gains = dict(self.picked["gains"])
        self.assertEqual({"twang_a4_f_rr1.wav", "twang_a4_f_rr2.wav"}, set(gains))
        ratio = gains["twang_a4_f_rr2.wav"] / gains["twang_a4_f_rr1.wav"]
        self.assertAlmostEqual(4, ratio ** 4, places=2)  # gain is a fourth power

    def test_guitar_takes_that_pop_are_left_out(self):
        self.assertNotIn("twang_a4_f_rr3.wav", dict(self.picked["gains"]))

    def test_a_second_call_for_the_same_note_changes_nothing(self):
        self.assertEqual(*self.picked["called_twice"])

    def test_a_plain_note_uses_superdirts_own_player(self):
        self.assertEqual("nil", self.picked["plain_player"])

    def test_a_bent_note_plays_into_its_channel(self):
        self.assertEqual(["dirt_string_1_2", 1005, 16], self.picked["string_message"])

    def test_a_bend_is_one_ringing_string(self):
        self.assertAlmostEqual(440, pitch(self.bent, 0.1, 0.4), delta=2)
        self.assertAlmostEqual(440 * 2 ** (1 / 12), pitch(self.bent, 0.53, 0.57), delta=15)
        self.assertAlmostEqual(440 * 2 ** (2 / 12), pitch(self.bent, 0.7, 1.0), delta=2)
        quietest = min(peaks(self.bent, 0.1, 1.0))
        self.assertGreater(quietest, 0.95 * max(peaks(self.bent, 0.1, 1.0)))

    def test_vibrato_waits_until_the_note_has_settled(self):
        self.assertLess(wobble(self.vibrato, 0.02, 0.2), 4)
        self.assertGreater(wobble(self.vibrato, 0.8, 1.4), 10)
        self.assertLess(wobble(self.plain, 0.8, 1.4), 4)

    def test_vibrato_only_stretches_the_string(self):
        pitches = [12 * math.log2(pitch(self.vibrato, at / 100, at / 100 + 0.02) / 440) for at in range(60, 150)]
        self.assertGreater(min(pitches), -0.03)
        self.assertAlmostEqual(0.5, max(pitches), delta=0.05)
        self.assertAlmostEqual(0.25, sum(pitches) / len(pitches), delta=0.03)

    def test_the_bass_leaves_out_the_hardest_plucks(self):
        self.assertEqual(1, self.picked["bass_recordings"])

    def test_the_sharp_low_e_of_the_bass_is_tuned_down(self):
        name, note = self.picked["bass_low_e"]
        self.assertEqual("e2", name)
        self.assertAlmostEqual(-0.3, note, places=3)

    def test_dead_strings_are_strummed_not_picked_one_at_a_time(self):
        self.assertEqual(
            {"mute_strings1_rr1_2.wav", "mute_strings1_rr2_2.wav"}, set(self.picked["dead"])
        )
        self.assertEqual({"mute_strings2_rr1_2.wav"}, set(self.picked["other_dead"]))

    def test_the_piano_has_a_name_for_each_touch(self):
        self.assertEqual(
            [["FF A1.wav", 17], ["Mf D3.wav", 0], ["Mp D3.wav", 0], ["PP D3.wav", 0]],
            self.picked["piano"],
        )

    def test_the_piano_counts_its_octaves_from_middle_c_as_c3(self):
        self.assertEqual([["Mf A#1.wav", 0], ["PP B-1.wav", -2]], self.picked["low_piano"])

    def test_leaves_other_sounds_alone(self):
        self.assertEqual(3, self.picked["other"])

    def test_reports_only_unknown_sounds(self):
        self.assertEqual(["nosuchsound"], self.picked["unknown"])

    def test_works_without_the_instruments(self):
        self.assertEqual(0, self.picked["loaded_from_nowhere"])


def write_silence(path):
    write_recording(path, 0, frames=1500)


def write_recording(path, level, frames=22050, pick=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as recording:
        recording.setnchannels(1)
        recording.setsampwidth(2)
        recording.setframerate(44100)
        # Like the real ones, the pick comes 22 ms in and lasts about 10 ms.
        for count, loudness in ((970, level), (440, pick or level), (frames - 1410, level)):
            recording.writeframes(struct.pack("<2h", loudness, -loudness) * (count // 2))


def write_tone(path, frequency):
    with wave.open(str(path), "wb") as recording:
        recording.setnchannels(1)
        recording.setsampwidth(2)
        recording.setframerate(44100)
        turn = 2 * math.pi * frequency / 44100
        recording.writeframes(
            array.array("h", (int(16000 * math.sin(turn * i)) for i in range(88200))).tobytes()
        )


def read_left(path):
    with wave.open(str(path)) as recording:
        return array.array("h", recording.readframes(recording.getnframes()))[::2]


def pitch(samples, start, end):
    """Hz, from the times the wave crosses zero going up."""
    crossings = [
        i + samples[i] / (samples[i] - samples[i + 1])
        for i in range(int(start * 44100), int(end * 44100))
        if samples[i] < 0 <= samples[i + 1]
    ]
    return 44100 * (len(crossings) - 1) / (crossings[-1] - crossings[0])


def wobble(samples, start, end):
    pitches = [pitch(samples, at / 100, at / 100 + 0.03) for at in range(int(start * 100), int(end * 100))]
    return max(pitches) - min(pitches)


def peaks(samples, start, end):
    step = 441
    return [max(samples[i:i + step]) for i in range(int(start * 44100), int(end * 44100), step)]


def pick_recordings(folder):
    script = """
    var load = "%s".load, unknown = [];
    var server = Server(\\pretend, NetAddr("127.0.0.1", 57191));
    var newLibrary = {
        DirtSoundLibrary(server, 2).doNotReadYet_(true)
            .fileExtensions_(["wav"])
    };
    var library = newLibrary.value, empty = newLibrary.value;
    var pickTake = {
        // SuperDirt only reads files for a running server.
        server.statusWatcher.instVarPut(\\hasBooted, true).instVarPut(\\notified, true);
        load.(library, "%s")
    }.value;
    var play = { |s, n, cycle|
        (s: s, n: n, cycle: cycle, notFound: { unknown = unknown.add(~s) }).use {
            pickTake.value;
            ~n
        }
    };
    var hits = { |s, n|
        (0..15).collect { |i|
            library.buffers[s][play.(s, n, i / 8)].path.basename.quote
        }
    };
    var note = { |number, s = \\greenguitar|
        (s: s, n: \\none, note: number, cycle: 0).use {
            pickTake.value;
            [library.buffers[~s][~n].path.basename.findRegexp("[a-g]b?[0-9]")[0][1].quote, ~note]
        }
    };
    var piano = { |name, number|
        (s: name, n: \\none, note: number, cycle: 0).use {
            pickTake.value;
            [library.buffers[~s][~n].path.basename.quote, ~note]
        }
    };
    var gains = (0..5).collect { |i|
        (s: \\greenguitar, n: \\none, note: -3, gain: 1, cycle: i / 8).use {
            pickTake.value;
            [library.buffers[~s][~n].path.basename.quote, ~gain]
        }
    };
    var bend = { |settings|
        (s: \\greenguitar, n: \\none, note: 0, cycle: 0).putAll(settings).use {
            pickTake.value;
            [~instrument, ~path, ~vibrato, ~settled]
        }
    };
    var render = { |name, settings, action|
        var played = bend.(settings);
        var path = "%s" +/+ name, player = \\dirt_string_1_2;
        Score([
            [0.0, [\\d_recv, SynthDescLib.at(player).def.asBytes]],
            [0.0, [\\b_allocRead, 0, "%s" +/+ "tone.wav"]],
            [0.01, [\\s_new, player, 1001, 0, 0, \\out, 0, \\bufnum, 0, \\sustain, 1.8, \\pan, 0]
                ++ if(played[1].notNil) { [\\path, $[] ++ played[1] ++ [$]] }
                ++ [\\vibrato, played[2] ? 0, \\settled, played[3] ? 0]],
            [1.6, [\\c_set, 0, 0]]
        ]).recordNRT(path ++ ".osc", path ++ ".wav", sampleRate: 44100,
            headerFormat: "WAV", sampleFormat: "int16",
            options: ServerOptions.new.numOutputBusChannels_(2), action: action);
    };
    var twice = (s: \\greenguitar, n: \\none, note: -3, gain: 1, cycle: 0).use {
        // SuperDirt calls it again once it has looked up the recording.
        [0, 1].collect { pickTake.value; ~buffer = 1; ~gain }
    };
    var message = (s: \\greenguitar, n: \\none, note: 0, cycle: 0, bend: '0 0 0.5 2').use {
        pickTake.value;
        // What SuperDirt fills in before the second call. It gives the output as a Bus.
        ~buffer = 1; ~server = server; ~out = Bus(\\audio, 16, 2, server);
        ~synthGroup = 1005; ~sustain = 1; ~begin = 0; ~speed = 1; ~freq = 440; ~pan = 0;
        server.makeBundle(false, { pickTake.value })[0]
    };
    var other;
    library.addSynth(\\other);
    other = play.(\\other, 3, 0);
    play.(\\nosuchsound, \\none, 0);
    load.(empty, "/nowhere");
    ("RESULT {\\"hardest\\": %%, \\"softer\\": %%, \\"softest\\": %%, \\"room\\": %%, "
        ++ "\\"dead\\": %%, \\"other_dead\\": %%, "
        ++ "\\"piano\\": %%, \\"low_piano\\": %%, "
        ++ "\\"low_e\\": %%, \\"d_flat\\": %%, \\"g\\": %%, "
        ++ "\\"bass_low_e\\": %%, \\"bass_recordings\\": %%, "
        ++ "\\"gains\\": %%, \\"other\\": %%, \\"unknown\\": %%, \\"loaded_from_nowhere\\": %%, \\"plain_player\\": %%, \\"called_twice\\": %%, \\"string_message\\": [%%, %%, %%]}\\n").postf(
        hits.(\\rustykick, \\none), hits.(\\rustykick, 1), hits.(\\rustykick, 99),
        hits.(\\rustykickroom, \\none),
        hits.(\\deadstrings, \\none), hits.(\\deadstrings, 1),
        [\\grandpianoloud, \\grandpiano, \\grandpianosoft, \\grandpianosoftest].collect { |name| piano.(name, 2) },
        [piano.(\\grandpiano, -14), piano.(\\grandpianosoftest, -39)],
        note.(-20), note.(-11), note.(-17),
        note.(-32, \\growlybass), library.buffers[\\growlybass].size, gains, other,
        unknown.collect { |name| name.asString.quote }, empty.buffers.size,
        bend.(()).first.asString.quote, twice,
        message[1].asString.quote, message[4], message[message.indexOf(\\out) + 1]
    );
    render.("plain", (vibrato: 0), {
        render.("bent", (bend: "0 0 0.5 0 0.6 2"), {
            render.("vibrato", (vibrato: 0.5), { 0.exit })
        })
    });
    """ % (REPO / "agentic_music/instruments.scd", folder, folder, folder)
    path = pathlib.Path(folder, "pick.scd")
    path.write_text(script)
    # Its own port, so an engine started meanwhile still gets SuperDirt's.
    # After an error SuperCollider waits instead of quitting, hence the time limit.
    try:
        output = subprocess.run(
            [SCLANG, "-u", "57190", path],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            timeout=20,
        ).stdout.decode()
    except subprocess.TimeoutExpired as error:
        output = (error.stdout or b"").decode()
    results = [line for line in output.splitlines() if line.startswith("RESULT ")]
    if not results:
        raise AssertionError(output[-3000:])
    return json.loads(results[0].removeprefix("RESULT "))


def hardnesses(names):
    return {name.split("_")[1] for name in names}


if __name__ == "__main__":
    unittest.main()
