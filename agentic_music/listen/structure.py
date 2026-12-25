"""Finds a song's sections, and what changes at each drop."""
import typing

import numpy
import scipy.ndimage

from agentic_music.listen.song import BANDS
from agentic_music.listen.song import PARTS

BEAT = -15      # dB: drums this loud, with some kick, carry a section whatever their pattern
KICK = 0.15     # of the song's strongest kicks; a roll or a riser has none
WINDOW = 2      # bars compared on each side of a possible boundary
BOUNDARY = 3.0  # dB of change, averaged over what is compared, that starts a section
MEASURES = PARTS + ["hats", "kick", "clap", "width"] + list(BANDS)


class Section(typing.NamedTuple):
    bar: int
    bars: int
    kind: str      # intro, groove, drop, breakdown, build or outro
    energy: float  # drums, bass line and the rest, averaged in dB


class Drop(typing.NamedTuple):
    bar: int
    seconds: float
    quiet_beats: int  # near silence just before it
    change: dict      # per measure: the four bars after, less the four before
    run_up: dict      # per measure: the eight bars before, and the first bar of the drop


def find_sections(song):
    # voices come and go with every phrase, so they don't mark sections
    features = numpy.array([song.bars[name] for name in ("drums", "bassline", "rest", "hats")]
                           + [song.bars["kick"] * 12, song.bars["clap"] * 12])
    # a one-bar gap is part of its section, not a new one
    features = scipy.ndimage.median_filter(features, size=(1, 3), mode="nearest")
    count = features.shape[1]
    novelty = numpy.zeros(count)
    for bar in range(2, count - 1):
        before = features[:, max(bar - WINDOW, 0):bar].mean(axis=1)
        after = features[:, bar:bar + WINDOW].mean(axis=1)
        novelty[bar] = numpy.abs(after - before).mean()
    starts = [0] + [bar for bar in range(2, count - 1)
                    if novelty[bar] >= BOUNDARY and novelty[bar] == novelty[max(bar - 2, 0):bar + 3].max()]
    spans = list(zip(starts, starts[1:] + [count]))
    typical = lambda name, a, b: float(numpy.median(song.bars[name][a:b]))
    has_kick = [typical("drums", a, b) > BEAT and typical("kick", a, b) > KICK for a, b in spans]
    energy = [sum(typical(name, a, b) for name in ("drums", "bassline", "rest")) / 3 for a, b in spans]
    top_end = [typical("high", a, b) + typical("air", a, b) for a, b in spans]
    fullest = max((e for e, k in zip(energy, has_kick) if k), default=0)
    sections = []
    for i, (a, b) in enumerate(spans):
        if has_kick[i]:
            kind = "drop" if energy[i] >= fullest - 2.5 else "groove"
        elif 0 < i < len(spans) - 1 and has_kick[i + 1] and top_end[i] > top_end[i - 1] + 6:
            kind = "build"
        else:
            kind = "intro" if i == 0 else "outro" if i == len(spans) - 1 else "breakdown"
        sections.append(Section(a, b - a, kind, energy[i]))
    return sections


def find_drops(song, sections):
    drops = []
    for before, section in zip(sections, sections[1:]):
        if section.kind != "drop" or before.kind == "drop":
            continue
        bar = section.bar
        change = {name: float(numpy.median(song.bars[name][bar:bar + 4]) - numpy.median(song.bars[name][max(bar - 4, 0):bar]))
                  for name in MEASURES}
        run_up = {name: song.bars[name][max(bar - 8, 0):bar + 1] for name in MEASURES}
        loud = float(numpy.median(song.bars["level"][bar:bar + 4]))
        quiet = 0
        while quiet < bar * 4 and song.beats["level"][bar * 4 - quiet - 1] < loud - 12:
            quiet += 1
        drops.append(Drop(bar, song.seconds(bar), quiet, change, run_up))
    return drops
