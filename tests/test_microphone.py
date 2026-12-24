import unittest
from unittest import mock

from agentic_music import microphone


class MicrophoneTest(unittest.TestCase):
    def test_follows_the_input_device(self):
        for running in (0, 1):
            with self.subTest(running=running):
                self.assertEqual(bool(running), self.in_use(input_device=90, output_device=84, running=running))

    def test_cannot_tell_when_one_device_does_both(self):
        # A Focusrite counts as running whenever the music plays through it.
        self.assertFalse(self.in_use(input_device=84, output_device=84, running=1))

    def test_no_microphone(self):
        self.assertFalse(self.in_use(input_device=0, output_device=84, running=1))

    def test_asks_the_real_mac(self):
        self.assertIsInstance(microphone.in_use(), bool)
        self.assertGreater(microphone.read(microphone.SYSTEM, microphone.OUTPUT), 0)

    def in_use(self, input_device, output_device, running):
        values = {
            (microphone.SYSTEM, microphone.INPUT): input_device,
            (microphone.SYSTEM, microphone.OUTPUT): output_device,
            (input_device, microphone.RUNNING): running,
        }
        with mock.patch.object(microphone, "read", lambda thing, setting: values[thing, setting]):
            return microphone.in_use()


if __name__ == "__main__":
    unittest.main()
