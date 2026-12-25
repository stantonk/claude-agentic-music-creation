import contextlib
import io
import itertools
import pathlib
import tempfile
import unittest
from unittest import mock

from agentic_music import engine


class RestartTest(unittest.TestCase):
    """When the engine starts its sound again, without starting any."""

    def setUp(self):
        self.enterContext(mock.patch.object(engine, "SETTLE", 0.05))
        self.enterContext(mock.patch.object(engine.microphone, "spare_headphones", lambda: None))
        self.printed = self.enterContext(contextlib.redirect_stdout(io.StringIO()))

    def test_restarts_once_the_headphones_are_free_again(self):
        checks = self.headphones(False, True, True, False)
        self.serve(spoiled=False)
        self.assertGreater(len(checks), 4)

    def test_restarts_if_the_headphones_were_in_use_while_starting(self):
        self.headphones(False)
        self.serve(spoiled=True)

    def test_keeps_going_while_the_headphones_microphone_is_unused(self):
        self.headphones(False)
        with self.assertRaisesRegex(engine.EngineError, "SuperCollider has stopped"):
            self.serve(spoiled=False)

    def test_waits_while_the_headphones_microphone_is_used(self):
        self.headphones(True)
        with self.assertRaisesRegex(engine.EngineError, "SuperCollider has stopped"):
            self.serve(spoiled=False)

    def test_says_once_that_it_changed_the_microphone(self):
        self.headphones(False)
        with mock.patch.object(engine.microphone, "spare_headphones", lambda: "WARNING: distorted"):
            with self.assertRaises(engine.EngineError):
                self.serve(spoiled=False)
        self.assertEqual(1, self.printed.getvalue().count("WARNING: distorted"))

    def test_starts_everything_again(self):
        self.headphones(True, False)
        with (
            tempfile.TemporaryDirectory() as folder,
            mock.patch.object(engine, "superdirt", contextlib.nullcontext) as superdirt,
            mock.patch.object(engine, "TidalSession"),
            mock.patch.object(engine, "serve", side_effect=[None, KeyboardInterrupt]) as serve,
            self.assertRaises(KeyboardInterrupt),
        ):
            engine.run(pathlib.Path(folder) / "engine.sock")
        self.assertEqual([True, False], [call.args[-1] for call in serve.call_args_list])
        self.assertEqual(2, self.printed.getvalue().count("Ready."))

    def headphones(self, *in_use):
        """What each check finds. The last answer repeats."""
        checks = []
        answers = itertools.chain(in_use, itertools.repeat(in_use[-1]))

        def check():
            checks.append(next(answers))
            return checks[-1]

        self.enterContext(mock.patch.object(engine.microphone, "headphones_in_use", check))
        return checks

    def serve(self, spoiled):
        """SuperCollider stops after 50 checks, so this always ends."""
        supercollider = mock.Mock()
        supercollider.poll.side_effect = [None] * 50 + [1]
        with tempfile.TemporaryDirectory() as folder:
            with engine.listen(pathlib.Path(folder) / "engine.sock") as server:
                server.settimeout(0.01)
                engine.serve(server, mock.Mock(), supercollider, spoiled)


if __name__ == "__main__":
    unittest.main()
