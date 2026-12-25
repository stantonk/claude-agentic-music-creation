"""Asks macOS about the microphone, and picks a better one. Never listens to it."""

import ctypes

CORE_AUDIO = ctypes.CDLL("/System/Library/Frameworks/CoreAudio.framework/CoreAudio")
SYSTEM = 1  # kAudioObjectSystemObject
INPUT = b"dIn "  # kAudioHardwarePropertyDefaultInputDevice
OUTPUT = b"dOut"  # kAudioHardwarePropertyDefaultOutputDevice
RUNNING = b"gone"  # kAudioDevicePropertyDeviceIsRunningSomewhere
KIND = b"tran"  # kAudioDevicePropertyTransportType
BLUETOOTH = (int.from_bytes(b"blue", "big"), int.from_bytes(b"blea", "big"))
BUILT_IN = int.from_bytes(b"bltn", "big")


def in_use():
    device = read(SYSTEM, INPUT)
    # An audio interface that also plays the music counts as running all the time.
    if not device or device == read(SYSTEM, OUTPUT):
        return False
    return bool(read(device, RUNNING))


def spare_headphones():
    """Bluetooth headphones distort the music while their microphone is in use, so this
    switches the Mac to its own. Returns what to tell the person, or None."""
    if any(read(read(SYSTEM, setting), KIND) not in BLUETOOTH for setting in (INPUT, OUTPUT)):
        return None
    for device in microphones():
        if read(device, KIND) == BUILT_IN:
            choose(device)
            if read(SYSTEM, INPUT) == device:
                return (
                    "The Mac now uses its own microphone, because using the one in your headphones "
                    "distorts the music. To change it back: System Settings > Sound > Input."
                )
    return (
        "WARNING: The music will be distorted while your headphones' microphone is in use. "
        "Pick another one in System Settings > Sound > Input."
    )


def headphones_in_use():
    """Whether an app is using the microphone of the headphones, while music plays in them."""
    output = read(SYSTEM, OUTPUT)
    return read(output, KIND) in BLUETOOTH and any(
        read(device, KIND) in BLUETOOTH and read(device, RUNNING)
        for device in microphones()
        if device != output  # the music itself would count
    )


def microphones():
    return [device for device in numbers(SYSTEM, b"dev#") if numbers(device, b"stm#", b"inpt")]


def choose(device):
    value = ctypes.c_uint32(device)
    CORE_AUDIO.AudioObjectSetPropertyData(
        ctypes.c_uint32(SYSTEM), at(INPUT), 0, None, ctypes.c_uint32(4), ctypes.byref(value)
    )


def numbers(thing, setting, scope=b"glob"):
    """A list of numbers from CoreAudio."""
    size = ctypes.c_uint32()
    CORE_AUDIO.AudioObjectGetPropertyDataSize(
        ctypes.c_uint32(thing), at(setting, scope), 0, None, ctypes.byref(size)
    )
    values = (ctypes.c_uint32 * (size.value // 4))()
    CORE_AUDIO.AudioObjectGetPropertyData(
        ctypes.c_uint32(thing), at(setting, scope), 0, None, ctypes.byref(size), values
    )
    return list(values)


def read(thing, setting):
    """One number from CoreAudio, or 0 if it has no answer."""
    value = ctypes.c_uint32()
    size = ctypes.c_uint32(ctypes.sizeof(value))
    CORE_AUDIO.AudioObjectGetPropertyData(
        ctypes.c_uint32(thing), at(setting), 0, None, ctypes.byref(size), ctypes.byref(value)
    )
    return value.value


def at(setting, scope=b"glob"):
    return (ctypes.c_uint32 * 3)(int.from_bytes(setting, "big"), int.from_bytes(scope, "big"), 0)
