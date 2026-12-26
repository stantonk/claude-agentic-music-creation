"""Split a song into drums, bass line, voice and the rest, once, and keep the result beside it.

Splitting takes minutes, so the parts are saved as SONG.stems.npz next to the recording.
"""
import pathlib

import numpy

from agentic_music.listen.song import listen
from agentic_music.listen.song import load
from agentic_music.listen.stems import separate

PARTS = ("drums", "bassline", "vocals", "rest", "mix")


def stems(path):
    """Returns (part name -> left and right columns at 44100, beats a minute, where bar 0 starts in seconds)."""
    cache = pathlib.Path(str(path) + ".stems.npz")
    if not cache.exists():
        audio = load(path)
        parts = separate(audio)
        song = listen(path)
        numpy.savez(cache, bpm=song.bpm, start=song.start, mix=audio.astype("float16"),
                    **{name: part.astype("float16") for name, part in parts.items()})
    saved = numpy.load(cache)
    return {name: saved[name].astype("float32") for name in PARTS}, float(saved["bpm"]), float(saved["start"])
