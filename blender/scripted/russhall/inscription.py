"""The letters on Russ Hall and its annex as plates that stand a little off the wall. Pure; their
outlines are in letters.json."""

import json
from functools import cache
from pathlib import Path

from facade.patchwork import around
from kassertheater.letters import plate


@cache
def _drawn():
    return json.loads(Path(__file__).with_name("letters.json").read_text())


@cache
def glyph(name):
    """A letter one unit high as outlines that share whole edges, so that it can have its hole."""
    g = _drawn()["glyphs"][name]
    outline, *holes = ([tuple(p) for p in r] for r in (g["outline"], *g["holes"]))
    return around(outline, holes)


def width(name):
    return max(x for x, _ in _drawn()["glyphs"][name]["outline"])


def name(line, a, z, off):
    """The hall's name between two places on a wall, each letter where the photograph has it."""
    (a0, a1), out = a, []
    for letter, share in _drawn()["name"]:
        out += plate(line, a0 + share * (a1 - a0), z, glyph(letter), off)
    return out


def sign(line, a, z, figure, off):
    """A single letter or figure with its left edge at `a`."""
    return plate(line, a, z, glyph(figure), off)


def words(line, a, z, off, text, space=0.75):
    """A text between two places on a wall with even gaps between its letters."""
    (a0, a1), tall = a, z[1] - z[0]
    broad = [space * tall if c == " " else width(c) * tall for c in text]
    gap = (a1 - a0 - sum(broad)) / (len(text) - 1)
    out = []
    for c, w in zip(text, broad, strict=True):
        if c != " ":
            out += plate(line, a0, z, glyph(c), off)
        a0 += w + gap
    return out
