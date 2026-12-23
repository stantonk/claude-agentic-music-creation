import pathlib
import socket
import subprocess
import sys
import tempfile
import threading
import unittest

from agentic_music.record import RecordError
from agentic_music.record import message
from agentic_music.record import recording
from tests.fake_superdirt import decode

REPO = pathlib.Path(__file__).resolve().parent.parent


class RecordTest(unittest.TestCase):
    """Uses a stand-in for SuperCollider's sound server. test_engine records with the real one."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = pathlib.Path(folder.name).resolve() / "train window rain.wav"
        self.received = []

    def test_opens_the_file_before_recording_and_closes_it_after(self):
        with recording(self.path, self.fake_scsynth()):
            self.assertEqual(["/b_alloc", "/b_write", "/s_new", "/sync"], self.addresses())
        self.assertEqual(["/n_free", "/b_close", "/b_free"], self.addresses()[4:])

        messages = dict(self.received)
        buffer = messages["/b_alloc"][0]
        self.assertEqual([buffer, str(self.path), "wav", "int24", 0, 0, 1], messages["/b_write"])
        self.assertEqual("system_diskout_2", messages["/s_new"][0])
        self.assertEqual(["i_in", 0, "i_bufNum", buffer], messages["/s_new"][4:])
        self.assertEqual([messages["/s_new"][1]], messages["/n_free"])
        self.assertEqual([buffer], messages["/b_close"])

    def test_file_is_closed_when_recording_is_interrupted(self):
        with self.assertRaises(KeyboardInterrupt):
            with recording(self.path, self.fake_scsynth()):
                raise KeyboardInterrupt
        self.assertEqual(["/n_free", "/b_close", "/b_free"], self.addresses()[4:])

    def test_file_that_cannot_be_written(self):
        port = self.fake_scsynth(failing="/b_write")
        with self.assertRaisesRegex(RecordError, "could not be opened"):
            with recording(self.path, port):
                self.fail("should not start recording")
        self.assertNotIn("/s_new", self.addresses())
        self.assertEqual("/b_free", self.addresses()[-1])

    def test_without_an_engine(self):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as unused:
            unused.bind(("127.0.0.1", 0))
            port = unused.getsockname()[1]
        with self.assertRaisesRegex(RecordError, "engine isn't running"):
            with recording(self.path, port):
                self.fail("should not start recording")

    def test_does_not_overwrite_a_recording(self):
        self.path.write_text("an earlier take")
        result = self.record(self.path)
        self.assertEqual(1, result.returncode)
        self.assertIn("already exists", result.stderr)
        self.assertEqual("an earlier take", self.path.read_text())

    def test_rejects_other_file_types_and_missing_folders(self):
        for path, expected in {
            self.path.with_suffix(".mp3"): "must end in .wav",
            self.path.parent / "missing" / "song.wav": "no folder",
        }.items():
            with self.subTest(path=path):
                result = self.record(path)
                self.assertEqual(1, result.returncode)
                self.assertIn(expected, result.stderr)

    def addresses(self):
        return [address for address, _ in self.received]

    def record(self, path):
        return subprocess.run(
            [sys.executable, "-m", "agentic_music.record", "--seconds", "0.1", str(path)],
            cwd=REPO,
            capture_output=True,
            text=True,
            timeout=10,
        )

    def fake_scsynth(self, failing=None):
        server = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.addCleanup(server.close)
        server.bind(("127.0.0.1", 0))

        def answer():
            while True:
                try:
                    packet, client = server.recvfrom(1024)
                except OSError:
                    return
                for address, arguments in decode(packet):
                    self.received.append((address, arguments))
                    if address == failing:
                        error = "File 'train window rain.wav' could not be opened: System error."
                        server.sendto(message("/fail", address, error, arguments[0]), client)
                    elif address == "/sync":
                        server.sendto(message("/synced", *arguments), client)
                    elif address.startswith("/b_"):
                        server.sendto(message("/done", address, arguments[0]), client)

        threading.Thread(target=answer, daemon=True).start()
        return server.getsockname()[1]


if __name__ == "__main__":
    unittest.main()
