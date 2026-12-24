"""Runs Tidal inside GHCi and sends it patterns."""

import os
import pathlib
import queue
import re
import signal
import subprocess
import threading
import time
import uuid

REPO = pathlib.Path(__file__).resolve().parent.parent
TIDAL_ENV = REPO / ".tidal-env"
GHC = pathlib.Path.home() / ".ghcup/bin/ghc-9.8.2"  # same version as scripts/install.sh

ERROR = re.compile(r"^<interactive>:.*error:|\*\*\* Exception", re.MULTILINE)


class TidalError(Exception):
    pass


class TidalSession:
    def __init__(self, superdirt_port=57120):
        if not (GHC.exists() and TIDAL_ENV.exists()):
            raise TidalError("Tidal isn't installed. Run scripts/install.sh first.")
        self._process = subprocess.Popen(
            [GHC, "--interactive", "-ignore-dot-ghci", "-package-env", TIDAL_ENV],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "LANG": "en_US.UTF-8"},
            start_new_session=True,  # Ctrl-C goes to the engine, which then closes this
        )
        self._lines = queue.Queue()
        threading.Thread(target=self._read_output, daemon=True).start()
        try:
            output = self._run(boot_script(superdirt_port), timeout=60)
            if ERROR.search(output):
                raise TidalError(f"Tidal did not start:\n{output}")
        except TidalError:
            self.close()
            raise

    def send(self, code, timeout=10):
        """Evaluates code. Raises TidalError if it fails; the old pattern keeps playing."""
        # Not a sandbox: patterns are Haskell, which can still do anything you can.
        if any(line.lstrip().startswith(":") for line in code.splitlines()):
            raise TidalError("GHCi commands (lines starting with ':') are not allowed.")
        output = self._run(f":{{\n{code}\n:}}", timeout)
        if ERROR.search(output):
            raise TidalError(output.strip())

    def is_running(self):
        return self._process.poll() is None

    def close(self):
        try:
            self._process.stdin.close()  # GHCi quits at the end of its input
        except BrokenPipeError:
            pass
        try:
            self._process.wait(5)
        except subprocess.TimeoutExpired:
            self._process.kill()
            self._process.wait()

    def _run(self, code, timeout):
        marker = f"agentic-music-done-{uuid.uuid4().hex}"
        try:
            self._process.stdin.write(f'{code}\nputStrLn "{marker}"\n')
            self._process.stdin.flush()
        except BrokenPipeError:
            raise TidalError("Tidal has stopped. Restart the engine.") from None

        output = []
        deadline = time.monotonic() + timeout
        while True:
            try:
                line = self._lines.get(timeout=max(0, deadline - time.monotonic()))
            except queue.Empty:
                self._process.send_signal(signal.SIGINT)  # stops the code, not Tidal
                raise TidalError(f"The pattern took too long (over {timeout}s).") from None
            if line is None:
                raise TidalError("Tidal has stopped:\n" + "".join(output))
            if marker in line:
                return "".join(output)
            output.append(line)

    def _read_output(self):
        for line in self._process.stdout:
            self._lines.put(line)
        self._lines.put(None)


def boot_script(superdirt_port):
    """Tidal's own BootTidal.hs, set to use superdirt_port and print no prompts."""
    env = TIDAL_ENV.read_text()
    package_db = pathlib.Path(re.search(r"^package-db (.+)$", env, re.MULTILINE)[1])
    package = re.search(r"^package-id ((?:tdl|tidal)-1\S+)$", env, re.MULTILINE)[1]
    boot = (package_db.parent / package / "share/BootTidal.hs").read_text()

    default = "tidalInst <- mkTidal\n"
    if default not in boot:
        raise TidalError("This version of Tidal has an unexpected BootTidal.hs.")
    # cCtrlPort 0 picks any free port; the fixed default would allow only one Tidal at a time.
    custom = (
        f"tidalInst <- mkTidalWith [(superdirtTarget {{ oPort = {superdirt_port} }}, "
        "[superdirtShape])] (defaultConfig { cCtrlPort = 0 })\n"
    )
    # Prints whole lines, so Tidal's own messages can't land in the middle of _run's marker.
    whole_lines = "System.IO.hSetBuffering System.IO.stdout System.IO.LineBuffering\n"
    return whole_lines + boot.replace(default, custom) + '\n:set prompt ""\n'
