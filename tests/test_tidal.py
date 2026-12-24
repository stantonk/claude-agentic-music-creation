import time
import unittest

from agentic_music.tidal import TidalError
from agentic_music.tidal import TidalSession
from tests.fake_superdirt import FakeSuperDirt


class TidalSessionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.superdirt = FakeSuperDirt()
        cls.addClassCleanup(cls.superdirt.close)
        cls.tidal = TidalSession(superdirt_port=cls.superdirt.port)
        cls.addClassCleanup(cls.tidal.close)

    def test_new_pattern_replaces_the_old_one_without_a_gap(self):
        self.tidal.send('d1 $ sound "bd*8"')
        self.superdirt.wait_for("bd")
        start = time.monotonic()
        self.tidal.send('d1 $ sound "hh*8"')
        self.superdirt.wait_for("hh")
        time.sleep(1)

        times = [at for at, _ in self.superdirt.events if at > start]
        gaps = [later - earlier for earlier, later in zip(times, times[1:])]
        self.assertLess(max(gaps), 0.6)
        self.assertEqual({"hh"}, self.superdirt.names_during(1))

    def test_broken_patterns_report_the_error_and_the_old_one_keeps_playing(self):
        self.tidal.send('d1 $ sound "cp*8"')
        self.superdirt.wait_for("cp")
        broken = {
            'd1 $ sund "bd"': "Variable not in scope: sund",
            'd1 $ sound "bd [sn"': "Syntax error in sequence",
            'd1 $ sound "bd" # n "x y"': "Syntax error in sequence",
            'd1 $ (sound "bd"': "parse error",
            'd1 $ sound "bd': "lexical error",
        }
        for code, expected in broken.items():
            with self.subTest(code):
                with self.assertRaises(TidalError) as raised:
                    self.tidal.send(code)
                self.assertIn(expected, str(raised.exception))
                self.assertNotIn("agentic-music-done", str(raised.exception))
        self.assertEqual({"cp"}, self.superdirt.names_during(1))

    def test_multi_line_pattern(self):
        self.tidal.send('d1 $ stack [\n  sound "bd*8",\n  sound "hh*8" # gain 0.8\n  ]')
        self.superdirt.wait_for("bd")
        self.superdirt.wait_for("hh")

    def test_hush_silences_everything(self):
        self.tidal.send('d1 $ sound "bd*8"')
        self.tidal.send('d2 $ sound "hh*8"')
        self.superdirt.wait_for("hh")
        self.tidal.send("hush")
        time.sleep(0.5)
        self.assertEqual(set(), self.superdirt.names_during(1))

    def test_ghci_commands_are_rejected(self):
        for code in (":!ls", "  :quit", 'd1 $ sound "bd"\n:}\n:!ls'):
            with self.subTest(code):
                with self.assertRaisesRegex(TidalError, "GHCi commands"):
                    self.tidal.send(code)

    def test_answers_while_tidal_prints_something_else(self):
        # At startup, "Connected to SuperDirt." can arrive in the middle of an answer.
        chatter = 'Prelude.mapM_ Prelude.putStrLn (Prelude.replicate 20000 "Connected to SuperDirt.")'
        self.tidal.send(f"Control.Concurrent.forkIO ({chatter})")
        for _ in range(20):
            self.tidal.send('d1 $ sound "bd"', timeout=2)

    def test_recovers_from_a_pattern_that_never_finishes(self):
        with self.assertRaisesRegex(TidalError, "took too long"):
            self.tidal.send("print (length [1 :: Integer ..])", timeout=1)
        self.tidal.send('d1 $ sound "sn*8"')
        self.superdirt.wait_for("sn")


if __name__ == "__main__":
    unittest.main()
