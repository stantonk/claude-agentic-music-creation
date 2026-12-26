import array
import math
import pathlib
import tempfile
import unittest
import wave

from transcribe.audio import RATE
from transcribe.audio import name
from transcribe.audio import read_wav
from transcribe.guitar import plucks
from transcribe.solo import solo_notes
from transcribe.voice import voice_notes
from transcribe.whistle import whistle_notes


class TranscribeTest(unittest.TestCase):

    def test_whistle(self):
        samples = silence(.2) + tone(90, .5) + silence(.1) + tone(85, .3) + silence(.2)
        self.assert_notes([(.2, .7, 90), (.8, 1.1, 85)], whistle_notes(samples))

    def test_whistle_that_is_out_of_tune_is_corrected(self):
        samples = silence(.2) + tone(90.4, .5) + tone(88.4, .5) + silence(.2)
        self.assert_notes([(.2, .7, 90), (.7, 1.2, 88)], whistle_notes(samples))

    def test_voice_with_an_overtone_louder_than_the_note(self):
        voice = [.27, 1, .1]
        samples = silence(.2) + tone(57, .5, voice) + silence(.1) + tone(52, .4, voice) + silence(.2)
        self.assert_notes([(.2, .7, 57), (.8, 1.2, 52)], voice_notes(samples))

    def test_guitar_finds_repeated_plucks_and_their_overtones(self):
        string = [1, .5, .3]
        samples = silence(.2) + tone(43, .5, string, 6) + tone(43, .5, string, 6) + tone(50, .5, string, 6)
        found = plucks(samples)
        self.assertEqual([43, 43, 50], [round(p.pitch) for p in found])
        for expected, pluck in zip([.2, .7, 1.2], found):
            self.assertAlmostEqual(expected, pluck.start, delta=.03)
        self.assertEqual([43, 55, 62], [round(pitch) for pitch, _ in found[0].overtones[:3]])

    def test_guitar_note_is_read_after_the_thump_of_the_pick(self):
        thump = tone(50, .1, [1.5], 15) + silence(.4)
        string = tone(69, .5, [1, .4], 2)
        samples = silence(.2) + [a + b for a, b in zip(string, thump)] + silence(.2)
        self.assertEqual([69], [round(p.pitch) for p in plucks(samples)])

    def test_guitar_note_over_a_low_string_still_ringing(self):
        low = tone(50, .5, [.27])
        samples = silence(.2) + [a + b for a, b in zip(tone(69, .5, [1, .4], 2), low)] + silence(.2)
        self.assertEqual([69], [round(p.pitch) for p in plucks(samples)])

    def test_solo_follows_a_bend_as_one_note(self):
        samples = silence(.2) + tone(67, .8, bend=2) + silence(.2)
        notes = solo_notes(samples)
        self.assertEqual(1, len(notes))
        self.assertAlmostEqual(67, notes[0].pitches[0], delta=.3)
        self.assertAlmostEqual(69, notes[0].pitches[-1], delta=.3)

    def test_silence_has_no_notes(self):
        for find in (whistle_notes, voice_notes, plucks, solo_notes):
            with self.subTest(find.__name__):
                self.assertEqual([], find(silence(1)))

    def test_names(self):
        self.assertEqual(["C4", "F#6", "A3"], [name(60), name(90), name(56.8)])

    def test_reads_a_converted_recording(self):
        self.assertEqual([0, .5, -.5], read_wav(self.wav(RATE, [0, 16384, -16384])))

    def test_unconverted_recording_says_how_to_convert_it(self):
        with self.assertRaisesRegex(SystemExit, "afconvert"):
            read_wav(self.wav(44100, [0, 16384, -16384]))

    def assert_notes(self, expected, notes):
        self.assertEqual([pitch for _, _, pitch in expected], [round(n.pitch) for n in notes])
        for (start, end, _), note in zip(expected, notes):
            self.assertAlmostEqual(start, note.start, delta=.04)
            self.assertAlmostEqual(end, note.end, delta=.04)

    def wav(self, rate, samples):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = pathlib.Path(folder.name) / "humming.wav"
        with wave.open(str(path), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(array.array("h", samples).tobytes())
        return str(path)


def silence(seconds):
    return [0.0] * round(seconds * RATE)


def tone(midi, seconds, overtones=(1,), decay=0, bend=0):
    """A note with the given overtone levels, fading like a string if decay is set."""
    count = round(seconds * RATE)
    fade = round(.005 * RATE)
    out = []
    phase = 0
    for i in range(count):
        phase += 2 * math.pi * 440 * 2 ** ((midi + bend * i / count - 69) / 12) / RATE
        level = .2 * math.exp(-decay * i / RATE) * min(1, i / fade, (count - i) / fade)
        out.append(level * sum(a * math.sin(k * phase) for k, a in enumerate(overtones, 1)))
    return out
