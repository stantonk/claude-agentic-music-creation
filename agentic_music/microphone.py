"""Asks macOS whether any app is using the microphone. Never listens to it."""

import ctypes

CORE_AUDIO = ctypes.CDLL("/System/Library/Frameworks/CoreAudio.framework/CoreAudio")
SYSTEM = 1  # kAudioObjectSystemObject
INPUT = b"dIn "  # kAudioHardwarePropertyDefaultInputDevice
OUTPUT = b"dOut"  # kAudioHardwarePropertyDefaultOutputDevice
RUNNING = b"gone"  # kAudioDevicePropertyDeviceIsRunningSomewhere


def in_use():
    device = read(SYSTEM, INPUT)
    # An audio interface that also plays the music counts as running all the time.
    if not device or device == read(SYSTEM, OUTPUT):
        return False
    return bool(read(device, RUNNING))


def read(thing, setting):
    """One number from CoreAudio, or 0 if it has no answer."""
    address = (ctypes.c_uint32 * 3)(int.from_bytes(setting, "big"), int.from_bytes(b"glob", "big"), 0)
    value = ctypes.c_uint32()
    size = ctypes.c_uint32(ctypes.sizeof(value))
    CORE_AUDIO.AudioObjectGetPropertyData(
        ctypes.c_uint32(thing), address, 0, None, ctypes.byref(size), ctypes.byref(value)
    )
    return value.value
