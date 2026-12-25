import os
import pathlib
import pty
import select
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest

from agentic_music.play import DELAY
from agentic_music.play import Player
from agentic_music.play import SongError
from agentic_music.play import keys
from agentic_music.play import obey
from agentic_music.play import read_song
from agentic_music.play import status
from agentic_music.tidal import TidalSession
from tests.fake_superdirt import FakeSuperDirt

REPO = pathlib.Path(__file__).resolve().parent.parent

# The microphone counts as in use while a file exists, so talking near the tests can't fail them.
# The tests must not change the Mac's real microphone either.
PLAY = """
import pathlib
import sys
from agentic_music import microphone
from agentic_music import play
microphone.in_use = pathlib.Path(sys.argv.pop(1)).exists
microphone.spare_headphones = lambda: "The Mac now uses its own microphone."
play.main()
"""

FUNK = """do
  hush
  setcps (96/60/4)
  -- bars: 0 fill, 1 groove, 5 tune, 13 chorus,
  -- 21 first solo, 90 end
  -- 16 steps to a bar
  d1 $ sound "rustykick*4"
  unmuteAll
  resetCycles
"""

NO_SECTIONS = """do
  hush
  setcps (122/60/16)
  d1 $ sound "rolandtr909bd*16"
  resetCycles
"""


class SongTest(unittest.TestCase):
    def test_reads_sections_that_wrap_over_two_lines(self):
        song = read_song(FUNK)
        self.assertEqual(
            [(0, "fill"), (2.5, "groove"), (12.5, "tune"), (32.5, "chorus"), (52.5, "first solo"), (225, "end")],
            song.sections,
        )
        self.assertEqual(227.5, song.length)

    def test_song_without_sections_has_no_known_length(self):
        song = read_song(NO_SECTIONS)
        self.assertEqual([], song.sections)
        self.assertIsNone(song.length)

    def test_reads_every_way_songs_write_their_tempo(self):
        for tempo, expected in {
            "(96/60/4)": 0.4,
            "(1*0.5)": 0.5,
            "(1*80/60/4)": 1 / 3,
            "0.5625": 0.5625,
        }.items():
            with self.subTest(tempo=tempo):
                self.assertAlmostEqual(expected, read_song(FUNK.replace("(96/60/4)", tempo)).cps)

    def test_starts_from_any_time(self):
        for ending in ("resetCycles", "setCycle 12"):
            with self.subTest(ending=ending):
                code = read_song(FUNK.replace("resetCycles", ending)).code_from(38)
                self.assertEqual(FUNK.replace("resetCycles", "setCycle 15.2"), code)

    def test_starts_songs_that_unmute_last(self):
        code = read_song(NO_SECTIONS + "  unmuteAll\n").code_from(0)
        self.assertTrue(code.endswith("  setCycle 0.0\n  unmuteAll\n"))

    def test_explains_what_a_song_is_missing(self):
        for missing, expected in {"setcps (96/60/4)": "setcps", "resetCycles": "resetCycles"}.items():
            with self.subTest(missing=missing):
                with self.assertRaisesRegex(SongError, expected):
                    read_song(FUNK.replace(missing, ""))


class PlayerTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = pathlib.Path(folder.name) / "miles-of-faith.tidal"
        self.path.write_text(FUNK)
        self.now = 1000.0
        self.sent = []
        self.player = Player(self.path, self.sent.append, lambda: self.now)

    def test_time_follows_the_sound(self):
        self.player.play()
        self.assertEqual(0, self.player.position())
        self.now += DELAY + 38
        self.assertAlmostEqual(38, self.player.position())

    def test_resumes_where_it_was_paused(self):
        self.play_until(38)
        self.player.pause()
        self.now += 60
        self.assertAlmostEqual(38, self.player.position())
        self.player.play()
        self.assertEqual("hush", self.sent[1])
        self.assertIn("setCycle 15.2\n", self.sent[2])

    def test_rewinds_while_playing(self):
        self.play_until(38)
        self.player.move(-5)
        self.assertAlmostEqual(33, self.player.position())
        self.assertIn("setCycle 13.2\n", self.sent[-1])

    def test_moving_while_paused_stays_silent(self):
        self.play_until(38)
        self.player.pause()
        self.player.move(-5)
        self.assertAlmostEqual(33, self.player.position())
        self.assertEqual("hush", self.sent[-1])

    def test_stays_inside_the_song(self):
        self.player.move(-5)
        self.assertEqual(0, self.player.position())
        self.player.move(1000)
        self.assertEqual(227.5, self.player.position())

    def test_stops_at_the_end_and_plays_again_from_the_top(self):
        self.play_until(228)
        self.player.stop_at_end()
        self.assertFalse(self.player.playing)
        self.assertEqual("hush", self.sent[-1])
        self.player.play()
        self.assertIn("setCycle 0.0\n", self.sent[-1])

    def test_picks_up_changes_to_the_song(self):
        self.play_until(38)
        self.path.write_text(FUNK.replace("rustykick", "rustysnare"))
        self.player.move(-5)
        self.assertIn("rustysnare", self.sent[-1])

    def test_pauses_while_someone_is_talking(self):
        self.play_until(38)
        self.player.interrupt(True)
        self.assertEqual("hush", self.sent[-1])
        self.assertFalse(self.player.playing)
        self.now += 6
        self.player.interrupt(False)
        self.assertIn("setCycle 15.2\n", self.sent[-1])
        self.assertTrue(self.player.playing)

    def test_can_play_on_while_the_microphone_stays_on(self):
        self.play_until(38)
        self.player.interrupt(True)
        self.player.play()
        self.player.interrupt(True)
        self.assertTrue(self.player.playing)

    def test_talking_while_paused_sends_nothing(self):
        self.play_until(38)
        self.player.pause()
        self.player.interrupt(True)
        self.player.interrupt(False)
        self.assertEqual(2, len(self.sent))

    def test_stays_paused_if_claude_pauses_it_while_someone_is_talking(self):
        self.play_until(38)
        self.player.interrupt(True)
        obey(self.player, "pause")
        self.player.interrupt(False)
        self.assertFalse(self.player.playing)

    def test_does_not_restart_music_that_was_played_on_while_talking(self):
        self.play_until(38)
        self.player.interrupt(True)
        self.player.play()
        self.player.interrupt(False)
        self.assertEqual(3, len(self.sent))

    def test_tries_to_play_on_only_once(self):
        self.play_until(38)
        self.player.interrupt(True)
        self.path.write_text(FUNK.replace("resetCycles", ""))
        with self.assertRaises(SongError):
            self.player.interrupt(False)
        self.player.interrupt(False)
        self.assertFalse(self.player.playing)

    def test_shows_time_and_section(self):
        self.play_until(38.5)
        line = status(self.player, 80)
        self.assertRegex(line, r"^▶ 0:38 / 3:47 \[█+░+\] chorus$")
        self.assertLess(len(line), 80)
        self.player.pause()
        self.assertTrue(status(self.player, 80).startswith("⏸ 0:38"))

    def test_shows_only_the_time_without_sections(self):
        self.path.write_text(NO_SECTIONS)
        self.play_until(68.5)
        self.player.stop_at_end()
        self.assertEqual("▶ 1:08", status(self.player, 80))

    def test_fits_a_narrow_window(self):
        self.play_until(60)
        self.assertLess(len(status(self.player, 20)), 20)

    def test_song_that_fails_leaves_the_old_one_playing(self):
        self.play_until(38)
        self.path.write_text(FUNK.replace("resetCycles", ""))
        with self.assertRaises(SongError):
            self.player.move(-5)
        self.assertTrue(self.player.playing)
        self.assertAlmostEqual(38, self.player.position())

    def test_claude_can_ask_where_it_is(self):
        self.play_until(38.5)
        answer = obey(self.player, "where")
        self.assertRegex(answer, r"^ok\n.*miles-of-faith.tidal, cycle 15.4\n▶ 0:38 / 3:47 .* chorus$")
        self.assertEqual(1, len(self.sent))

    def test_claude_can_pause_and_play_on(self):
        self.play_until(38)
        self.assertIn("⏸ 0:3", obey(self.player, "pause"))
        self.assertIn("▶ 0:3", obey(self.player, "play"))
        self.assertEqual("hush", self.sent[1])
        self.assertIn("setCycle 15.2\n", self.sent[2])

    def test_claude_can_play_from_a_time(self):
        for spot, cycle in {"0:33": 13.2, "2:55": 70.0, "12.5": 5.0}.items():
            with self.subTest(spot=spot):
                self.assertIn("▶", obey(self.player, f"play {spot}"))
                self.assertIn(f"setCycle {cycle}\n", self.sent[-1])

    def test_claude_can_switch_songs(self):
        other = self.path.with_name("late night thump.tidal")
        other.write_text(NO_SECTIONS)
        self.play_until(38)
        self.assertRegex(obey(self.player, f"play {other}"), r"^ok\n.*late night thump.tidal, cycle 0.0\n▶ 0:00$")
        self.assertIn("rolandtr909bd", self.sent[-1])
        self.assertIn("setCycle 0.0\n", self.sent[-1])
        self.assertIn("▶ 0:33 / 3:47", obey(self.player, f"play {self.path} 0:33"))
        self.assertIn("rustykick", self.sent[-1])
        self.assertIn("▶ 0:00 / 3:47", obey(self.player, f"play {self.path}"))

    def test_a_song_that_cannot_be_opened_leaves_the_old_one_playing(self):
        broken = self.path.with_name("broken.tidal")
        broken.write_text(FUNK.replace("resetCycles", ""))
        self.play_until(38)
        for path, expected in {broken: "resetCycles", self.path.with_name("missing.tidal"): "There is no .*missing.tidal"}.items():
            with self.subTest(path=path.name):
                self.assertRegex(obey(self.player, f"play {path}"), f"^error\n.*{expected}")
                self.assertRegex(obey(self.player, "where"), r"miles-of-faith.tidal, cycle 15.2\n▶ 0:3")
        self.player.move(-5)
        self.assertIn("rustykick", self.sent[-1])

    def test_claude_hears_about_mistakes(self):
        self.play_until(38)
        for request in ("play chorus", "stop", "play 1:2:3", ""):
            with self.subTest(request=request):
                self.assertRegex(obey(self.player, request), "^error\n.*where, pause, play")
        self.path.write_text(FUNK.replace("resetCycles", ""))
        self.assertRegex(obey(self.player, "play 0:33"), "^error\n.*resetCycles")
        self.assertTrue(self.player.playing)

    def play_until(self, seconds):
        self.player.play()
        self.now += DELAY + seconds


class NoSongTest(unittest.TestCase):
    """Controls music that was sent to a real, silent Tidal without opening a song."""

    @classmethod
    def setUpClass(cls):
        cls.superdirt = FakeSuperDirt()
        cls.addClassCleanup(cls.superdirt.close)
        cls.tidal = TidalSession(superdirt_port=cls.superdirt.port)
        cls.addClassCleanup(cls.tidal.close)

    def setUp(self):
        self.tidal.send("do { hush; unmuteAll; setcps 1 }")
        self.sent = []
        self.player = Player(None, self.send)

    def test_plays_on_from_where_it_was_paused(self):
        self.tidal.send('do { d1 $ slow 16 $ sound "a b c d e f g h i j k l m n o p"; setCycle 0 }')
        self.superdirt.wait_for("c")
        self.player.pause()
        self.assertEqual("⏸ no song open", status(self.player, 80))
        time.sleep(0.5)  # for the notes already on their way
        self.assertEqual(set(), self.superdirt.names_during(3))
        self.player.play()
        self.assertEqual("▶ no song open", status(self.player, 80))
        self.superdirt.wait_for("e")
        self.assertNotIn("h", {name for _, name in self.superdirt.events})

    def test_arrows_move_while_playing_and_while_paused(self):
        self.tidal.send('do { d1 $ slow 32 $ sound "early*20 late*12"; setCycle 0 }')
        self.superdirt.wait_for("early")
        self.player.move(22)
        self.superdirt.wait_for("late")
        self.player.pause()
        self.player.move(-1000)
        time.sleep(0.5)
        self.assertEqual(set(), self.superdirt.names_during(1))
        self.player.play()
        time.sleep(0.5)
        self.assertEqual({"early"}, self.superdirt.names_during(1.5))

    def test_opening_a_song_while_paused_is_heard(self):
        self.player.pause()
        self.assertIn("▶ 0:00 / 3:47", obey(self.player, f"play {self.song_file()}"))
        self.superdirt.wait_for("rustykick")

    def test_pausing_twice_keeps_the_spot(self):
        self.player.pause()
        sent = len(self.sent)
        obey(self.player, "pause")
        self.assertEqual(sent, len(self.sent))

    def test_claude_can_control_it(self):
        self.assertEqual("ok\n▶ no song open", obey(self.player, "where"))
        self.assertEqual("ok\n⏸ no song open", obey(self.player, "pause"))
        self.assertEqual("ok\n▶ no song open", obey(self.player, "play"))
        self.assertRegex(obey(self.player, "play 0:33"), "^error\n.*play solos/.*tidal 0:33")
        self.assertRegex(obey(self.player, "play missing.tidal"), "^error\nThere is no missing.tidal")

    def test_pauses_while_someone_is_talking(self):
        self.player.interrupt(True)
        self.assertFalse(self.player.playing)
        self.player.interrupt(False)
        self.assertTrue(self.player.playing)

    def test_an_engine_that_restarts_has_nothing_to_play_on(self):
        self.player.interrupt(True)
        sent = len(self.sent)
        self.player.engine_stopped()
        self.player.interrupt(False)
        self.assertTrue(self.player.playing)
        self.assertEqual(sent, len(self.sent))

    def send(self, code):
        self.sent.append(code)
        self.tidal.send(code)

    def song_file(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = pathlib.Path(folder.name) / "miles-of-faith.tidal"
        path.write_text(FUNK.replace("  unmuteAll\n", ""))
        return path


class TerminalTest(unittest.TestCase):
    """Runs the real command in a terminal, with a stand-in for the engine."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.song = pathlib.Path(folder.name) / "miles-of-faith.tidal"
        self.song.write_text(FUNK)
        self.socket = pathlib.Path(folder.name) / "engine.sock"
        self.talking = pathlib.Path(folder.name) / "talking"
        self.received = []

    def test_reads_keys_that_arrive_together(self):
        self.assertEqual(["left", "left", "space", "right", "q"], keys(b"\x1b[D\x1bOD \x1b[Cxq"))

    def test_plays_pauses_rewinds_and_quits(self):
        self.start_engine("ok")
        process, terminal = self.start_player()
        self.read_until(terminal, "0:01")
        os.write(terminal, b" ")
        self.read_until(terminal, "⏸ 0:01")
        os.write(terminal, b"\x1b[D")
        self.read_until(terminal, "⏸ 0:00")
        os.write(terminal, b"q")
        self.assertEqual(0, process.wait(5))
        self.assertIn("setCycle 0.0", self.received[0])
        self.assertEqual(["hush", "hush"], self.received[1:])

    def test_opens_without_a_song(self):
        self.start_engine("ok")
        process, terminal = self.start_player(song=False)
        self.read_until(terminal, "▶ no song open")
        self.assertEqual([], self.received)
        os.write(terminal, b" ")
        self.read_until(terminal, "⏸ no song open")
        os.write(terminal, b"q")
        self.assertEqual(0, process.wait(5))
        self.assertEqual(["hush", "unmuteAll"], self.received[-2:])

    def test_opens_a_song_later(self):
        self.start_engine("ok")
        _, terminal = self.start_player(song=False)
        self.read_until(terminal, "▶ no song open")
        self.remote("play", self.song, "0:33")
        self.read_until(terminal, "▶ 0:33 / 3:47")

    def test_waits_for_the_engine_without_a_song(self):
        process, terminal = self.start_player(song=False)
        self.read_until(terminal, "The engine isn't running")
        self.start_engine("ok")
        os.write(terminal, b" ")
        self.read_until(terminal, "⏸ no song open")
        self.assertIsNone(process.poll())

    def test_pauses_while_someone_is_talking(self):
        self.start_engine("ok")
        _, terminal = self.start_player()
        self.read_until(terminal, "▶ 0:01")
        self.talking.touch()
        self.read_until(terminal, "⏸ 0:01")
        self.talking.unlink()
        self.read_until(terminal, "▶ 0:02")

    def test_says_when_it_changed_the_microphone(self):
        self.start_engine("ok")
        _, terminal = self.start_player()
        self.read_until(terminal, "The Mac now uses its own microphone.")

    def test_plays_on_after_the_engine_restarts(self):
        self.start_engine("ok")
        _, terminal = self.start_player()
        self.read_until(terminal, "▶ 0:01")
        self.socket.unlink()
        self.read_until(terminal, "⏸ 0:01")
        self.start_engine("ok")
        self.read_until(terminal, "▶ 0:02")

    def test_claude_and_the_keys_control_the_same_player(self):
        self.start_engine("ok")
        _, terminal = self.start_player()
        self.read_until(terminal, "▶ 0:00")
        self.assertIn("▶ 0:33", self.remote("play", "0:33").stdout)
        self.read_until(terminal, "▶ 0:33")
        os.write(terminal, b" ")
        self.read_until(terminal, "⏸ 0:3")
        self.assertIn("⏸ 0:3", self.remote("where").stdout)

    def test_claude_can_switch_songs_from_another_folder(self):
        self.start_engine("ok")
        _, terminal = self.start_player()
        self.read_until(terminal, "▶ 0:00")
        self.song.with_name("belief.tidal").write_text(FUNK.replace("tune", "solo"))
        answer = self.remote("play", os.path.relpath(self.song.with_name("belief.tidal"), REPO), "0:15")
        self.assertIn("belief.tidal, cycle 6.0", answer.stdout)
        self.read_until(terminal, "solo")

    def test_remote_without_a_player(self):
        result = self.remote("where")
        self.assertEqual(1, result.returncode)
        self.assertIn("The player isn't open", result.stderr)

    def test_broken_change_does_not_close_the_player(self):
        self.start_engine("ok")
        process, terminal = self.start_player()
        self.read_until(terminal, "▶ 0:00")
        self.song.write_text(FUNK.replace("resetCycles", ""))
        os.write(terminal, b"\x1b[C")
        self.read_until(terminal, "resetCycles")
        self.read_until(terminal, "▶")
        self.assertIsNone(process.poll())

    def test_stays_open_while_the_engine_is_off(self):
        self.start_engine("ok")
        process, terminal = self.start_player()
        self.read_until(terminal, "▶ 0:00")
        self.socket.unlink()
        self.assertIn("The engine isn't running", self.remote("play", "0:33").stderr)
        os.write(terminal, b" ")
        self.read_until(terminal, "The engine isn't running")
        self.assertIsNone(process.poll())
        self.start_engine("ok")
        self.assertIn("▶ 0:33", self.remote("play", "0:33").stdout)

    def test_ctrl_c_stops_the_sound(self):
        self.start_engine("ok")
        process, terminal = self.start_player()
        self.read_until(terminal, "0:00")
        os.write(terminal, b"\x03")
        self.assertEqual(0, process.wait(5))
        self.assertEqual("hush", self.received[-1])

    def test_closing_the_window_stops_the_sound(self):
        self.start_engine("ok")
        process, terminal = self.start_player()
        self.read_until(terminal, "0:00")
        process.send_signal(signal.SIGHUP)
        self.assertEqual(0, process.wait(5))
        self.assertEqual("hush", self.received[-1])

    def test_shows_warnings_about_the_sound(self):
        self.start_engine("ok\nSound has stopped. Restart the engine.")
        _, terminal = self.start_player()
        self.read_until(terminal, "Sound has stopped. Restart the engine.")

    def test_shows_an_error_in_the_song(self):
        self.start_engine("error\n<interactive>:7:3: error: parse error on input")
        process, terminal = self.start_player()
        self.read_until(terminal, "parse error on input")
        self.assertEqual(1, process.wait(5))

    def test_without_an_engine(self):
        process, terminal = self.start_player()
        self.read_until(terminal, "The engine isn't running")
        self.assertEqual(1, process.wait(5))

    def start_engine(self, answer):
        server = socket.socket(socket.AF_UNIX)
        self.addCleanup(server.close)
        server.bind(str(self.socket))
        server.listen()
        threading.Thread(target=self.serve, args=(server, answer), daemon=True).start()

    def serve(self, server, answer):
        while True:
            try:
                client, _ = server.accept()
            except OSError:
                return
            with client, client.makefile("r", encoding="utf-8") as request:
                self.received.append(request.read())
                client.sendall(answer.encode())

    def start_player(self, song=True):
        terminal, inside = pty.openpty()
        self.addCleanup(os.close, terminal)
        process = subprocess.Popen(
            [sys.executable, "-c", PLAY, self.talking, "--socket", self.socket, *([self.song] if song else [])],
            cwd=REPO,
            stdin=inside,
            stdout=inside,
            stderr=inside,
            start_new_session=True,
            preexec_fn=lambda: os.close(os.open(os.ttyname(0), os.O_RDWR)),  # so Ctrl-C works
        )
        os.close(inside)
        self.addCleanup(process.wait)
        self.addCleanup(process.kill)
        return process, terminal

    def remote(self, *request):
        return subprocess.run(
            [sys.executable, "-m", "agentic_music.remote", "--socket", self.socket.with_name(".player.sock"), *request],
            cwd=REPO,
            capture_output=True,
            text=True,
            timeout=10,
        )

    def read_until(self, terminal, expected, timeout=10):
        output = b""
        deadline = time.monotonic() + timeout
        while expected not in output.decode(errors="ignore"):
            if not select.select([terminal], [], [], max(0, deadline - time.monotonic()))[0]:
                self.fail(f"no {expected!r} in {output.decode(errors='ignore')!r}")
            read = os.read(terminal, 4096)
            if not read:
                self.fail(f"the player closed without {expected!r}: {output.decode(errors='ignore')!r}")
            output += read


if __name__ == "__main__":
    unittest.main()
