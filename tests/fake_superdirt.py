import socket
import struct
import threading
import time


class FakeSuperDirt:
    """Receives Tidal's messages in place of SuperDirt, so tests are silent."""

    def __init__(self):
        self._socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._socket.bind(("127.0.0.1", 0))
        self.port = self._socket.getsockname()[1]
        self.events = []  # (arrival time, sample name)
        threading.Thread(target=self._receive, daemon=True).start()

    def close(self):
        self._socket.close()

    def wait_for(self, name, timeout=6):
        """Returns when a new event called name arrives."""
        start = time.monotonic()
        while time.monotonic() < start + timeout:
            if any(at > start and sound == name for at, sound in list(self.events)):
                return
            time.sleep(0.02)
        raise AssertionError(f"no {name!r} within {timeout}s; last: {self.events[-5:]}")

    def names_during(self, seconds):
        start = time.monotonic()
        time.sleep(seconds)
        return {sound for at, sound in list(self.events) if at > start}

    def _receive(self):
        while True:
            try:
                message = self._socket.recv(65535)
            except OSError:
                return
            for address, arguments in decode(message):
                if address == "/dirt/play":
                    event = dict(zip(arguments[::2], arguments[1::2]))
                    self.events.append((time.monotonic(), event["s"]))


def decode(packet):
    """Yields (address, arguments) for each message in an OSC packet."""
    if packet.startswith(b"#bundle\0"):
        position = 16  # skips the header and the time tag
        while position < len(packet):
            (size,) = struct.unpack_from(">i", packet, position)
            yield from decode(packet[position + 4 : position + 4 + size])
            position += 4 + size
        return

    address, position = read_string(packet, 0)
    types, position = read_string(packet, position)
    arguments = []
    for kind in types[1:]:
        if kind == "s":
            value, position = read_string(packet, position)
        else:
            (value,) = struct.unpack_from(f">{kind}", packet, position)
            position += 4
        arguments.append(value)
    yield address, arguments


def read_string(packet, start):
    end = packet.index(b"\0", start)
    return packet[start:end].decode(), (end // 4 + 1) * 4
