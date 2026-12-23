import socket
import struct
import threading
import unittest

from agentic_music.engine import audio_problem


class AudioProblemTest(unittest.TestCase):
    def test_matching_rates(self):
        self.assertIsNone(audio_problem(self.fake_scsynth(48000.0, 47998.7)))

    def test_headphones_in_call_mode(self):
        problem = audio_problem(self.fake_scsynth(48000.0, 24000.0))
        self.assertIn("48000", problem)
        self.assertIn("24000", problem)
        self.assertIn("Restart the engine", problem)

    def test_stalled_audio(self):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as silent:
            silent.bind(("127.0.0.1", 0))
            self.assertIn("has stopped", audio_problem(silent.getsockname()[1]))

    def fake_scsynth(self, nominal, actual):
        server = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.addCleanup(server.close)
        server.bind(("127.0.0.1", 0))

        def answer():
            _, client = server.recvfrom(1024)
            status = struct.pack(">iiiiiffdd", 1, 2928, 60, 13, 900, 0.5, 2.0, nominal, actual)
            server.sendto(b"/status.reply\0\0\0,iiiiiffdd\0\0" + status, client)

        threading.Thread(target=answer, daemon=True).start()
        return server.getsockname()[1]


if __name__ == "__main__":
    unittest.main()
