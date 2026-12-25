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

    def test_leaves_bluetooth_headphones_to_play_music(self):
        message, chosen = self.spare_headphones(input_kind=b"blue", output_kind=b"blue")
        self.assertEqual([77], chosen)
        self.assertIn("now uses its own microphone", message)
        self.assertIn("System Settings > Sound > Input", message)

    def test_leaves_every_other_choice_alone(self):
        for input_kind, output_kind in ((b"bltn", b"blue"), (b"blue", b"bltn"), (b"usb ", b"usb ")):
            with self.subTest(input=input_kind, output=output_kind):
                self.assertEqual((None, []), self.spare_headphones(input_kind, output_kind))

    def test_warns_when_the_mac_has_no_microphone_of_its_own(self):
        message, chosen = self.spare_headphones(b"blue", b"blue", built_in=None)
        self.assertEqual([], chosen)
        self.assertRegex(message, "^WARNING: .*distorted")

    def test_warns_when_macos_refuses_the_change(self):
        message, _ = self.spare_headphones(b"blue", b"blue", refused=True)
        self.assertRegex(message, "^WARNING: .*distorted")

    def test_choosing_the_same_microphone_again_works_on_the_real_mac(self):
        current = microphone.read(microphone.SYSTEM, microphone.INPUT)
        microphone.choose(current)
        self.assertEqual(current, microphone.read(microphone.SYSTEM, microphone.INPUT))
        self.assertIn(current, [0, *microphone.microphones()])

    def test_notices_when_the_headphones_microphone_is_used(self):
        for used, output, expected in ((90, 84, True), (77, 84, False), (None, 84, False), (90, 79, False)):
            with self.subTest(used=used, output=output):
                self.assertEqual(expected, self.headphones_in_use(used, output))

    def test_headphones_that_are_one_device_do_not_count_as_used_by_the_music(self):
        self.assertFalse(self.headphones_in_use(used=90, output=90))

    def headphones_in_use(self, used, output):
        kinds = {77: b"bltn", 79: b"bltn", 84: b"blue", 90: b"blue"}

        def read(thing, setting):
            if setting == microphone.OUTPUT:
                return output
            if setting == microphone.KIND:
                return int.from_bytes(kinds[thing], "big")
            return int(thing == used)

        with (
            mock.patch.object(microphone, "read", read),
            mock.patch.object(microphone, "microphones", lambda: [77, 90]),
        ):
            return microphone.headphones_in_use()

    def spare_headphones(self, input_kind, output_kind, built_in=77, refused=False):
        # AirPods show up as two devices: 90 is their microphone and 84 their sound.
        values = {
            (microphone.SYSTEM, microphone.INPUT): 90,
            (microphone.SYSTEM, microphone.OUTPUT): 84,
            (90, microphone.KIND): int.from_bytes(input_kind, "big"),
            (84, microphone.KIND): int.from_bytes(output_kind, "big"),
            (built_in, microphone.KIND): int.from_bytes(b"bltn", "big"),
        }
        chosen = []

        def choose(device):
            chosen.append(device)
            if not refused:
                values[microphone.SYSTEM, microphone.INPUT] = device

        with (
            mock.patch.object(microphone, "read", lambda thing, setting: values[thing, setting]),
            mock.patch.object(microphone, "microphones", lambda: [90, built_in] if built_in else [90]),
            mock.patch.object(microphone, "choose", choose),
        ):
            return microphone.spare_headphones(), chosen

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
