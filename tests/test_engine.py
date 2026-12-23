import pathlib
import signal
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import wave

from agentic_music.engine import LOG

REPO = pathlib.Path(__file__).resolve().parent.parent


class EngineTest(unittest.TestCase):
    """Runs the real engine with SuperCollider. Patterns use gain 0, so it is silent."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory(dir="/tmp")
        self.addCleanup(folder.cleanup)
        self.socket_path = f"{folder.name}/engine.sock"

    def test_send_without_an_engine(self):
        result = self.send("hush")
        self.assertEqual(1, result.returncode)
        self.assertIn("engine isn't running", result.stderr)

    def test_refuses_to_start_when_superdirt_port_is_taken(self):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as taken:
            taken.bind(("127.0.0.1", 57120))
            result = subprocess.run(
                self.command("engine"), cwd=REPO, capture_output=True, text=True, timeout=10
            )
        self.assertEqual(1, result.returncode)
        self.assertIn("57120 is already in use", result.stderr)

    def test_plays_reports_errors_and_stops_cleanly(self):
        pathlib.Path(self.socket_path).touch()  # left behind by an engine that was killed
        engine = self.start_engine()
        self.assertEqual(0o600, pathlib.Path(self.socket_path).stat().st_mode & 0o777)

        assertions = subprocess.run(["pmset", "-g", "assertions"], capture_output=True, text=True)
        self.assertIn("audio-out", assertions.stdout)
        self.assertNotIn("audio-in", assertions.stdout)

        good = self.send('d1 $ sound "bd*4" # gain 0')
        self.assertEqual((0, "ok\n", ""), (good.returncode, good.stdout, good.stderr))

        self.send('d2 $ sound "rolandtr909bd*4" # gain 0')
        time.sleep(1)
        self.assertNotIn("no synth or sample named", LOG.read_text())

        recording = f"{pathlib.Path(self.socket_path).parent}/song.wav"
        subprocess.run(
            [sys.executable, "-m", "agentic_music.record", "--seconds", "1", recording],
            cwd=REPO, check=True, capture_output=True, timeout=20,
        )
        with wave.open(recording) as saved:
            self.assertEqual(2, saved.getnchannels())
            self.assertAlmostEqual(1, saved.getnframes() / saved.getframerate(), delta=0.5)

        bad = self.send('d1 $ sund "bd"')
        self.assertEqual(1, bad.returncode)
        self.assertIn("Variable not in scope: sund", bad.stderr)

        children = self.descendants(engine.pid)
        self.assertTrue(any("scsynth" in command for command in children.values()), children)
        self.assertTrue(any("ghc" in command for command in children.values()), children)
        engine.send_signal(signal.SIGINT)
        self.assertEqual(0, engine.wait(15))
        self.assertEqual({}, self.still_running(children))
        self.assertFalse(pathlib.Path(self.socket_path).exists())

    def command(self, module, *args):
        return [sys.executable, "-m", f"agentic_music.{module}", "--socket", self.socket_path, *args]

    def send(self, code):
        return subprocess.run(
            self.command("send", code), cwd=REPO, capture_output=True, text=True, timeout=20
        )

    def start_engine(self):
        engine = subprocess.Popen(
            self.command("engine"), cwd=REPO, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
        )
        self.addCleanup(engine.stdout.close)
        self.addCleanup(self.stop, engine)
        output = ""
        for line in engine.stdout:
            output += line
            if line.startswith("Ready"):
                return engine
        self.fail(f"engine did not start:\n{output}")

    def stop(self, engine):
        if engine.poll() is None:
            engine.send_signal(signal.SIGINT)
            engine.wait(15)

    def processes(self):
        listing = subprocess.run(["ps", "-axo", "pid=,ppid=,command="], capture_output=True, text=True)
        rows = (line.split(None, 2) for line in listing.stdout.splitlines())
        return {int(pid): (int(parent), command) for pid, parent, command in rows}

    def descendants(self, root):
        processes = self.processes()
        found = {}
        pending = [root]
        while pending:
            parent = pending.pop()
            for pid, (its_parent, command) in processes.items():
                if its_parent == parent and not command.startswith("ps "):
                    found[pid] = command
                    pending.append(pid)
        return found

    def still_running(self, children):
        deadline = time.monotonic() + 5
        while True:
            running = self.processes()
            left = {pid: command for pid, command in children.items() if pid in running}
            if not left or time.monotonic() > deadline:
                return left
            time.sleep(0.1)


if __name__ == "__main__":
    unittest.main()
