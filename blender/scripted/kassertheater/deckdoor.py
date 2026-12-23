"""The far end of the south arcade: the wall with the glass door into Red Hawk Deck, the name over
it and the thin joint over that, as the owner's photograph of the passage shows them. Pure."""

import math

from facade import masonry
from facade.lines import Line
from facade.relief import Patch

from . import letters
from .street import solid

PEN = letters.PEN


def _w(w=1.12, p=1.05 * PEN):
    """A W of four even strokes that start and end level."""
    q, h, mid = w / 4, p / 2, w / 2
    low = p / (2 * q - h)  # where two strokes part over their foot
    x = q - h + low * q
    half = [(0, 1), (q - h, 0), (q + h, 0), (mid, 1 - p / (2 * q))]
    ring = [*half, (w - q - h, 0), (w - q + h, 0), (w, 1), (w - p, 1), (w - x, low)]
    return [[*ring, (mid + h, 1), (mid - h, 1), (x, low), (p, 1)]]


def _c(w=0.78, p=PEN):
    """A C: a round stroke open to the right."""
    x, turn = 0.5, [math.radians(a) for a in range(48, 313, 12)]
    outer = [(x + 0.5 * math.cos(t), 0.5 + 0.5 * math.sin(t)) for t in turn]
    inner = [(x + (0.5 - p) * math.cos(t), 0.5 + (0.5 - p) * math.sin(t)) for t in turn]
    return [[(a * w / 0.84, b) for a, b in [*outer, *inner[::-1]]]]


GLYPHS = {"W": _w(), "C": _c()}


def glyph(name):
    return GLYPHS.get(name) or letters.glyph(name)


def sign(line, text, middle, z, wide, off):
    """A line of plain letters, `wide` from end to end."""
    tall, gap, space = z[1] - z[0], 0.13, 0.42
    pens, x = [], 0.0
    for c in text:
        if c == " ":
            x += space
            continue
        rings = glyph(c)
        pens.append((x, rings))
        x += max(p[0] for r in rings for p in r) + gap
    squeeze, faces = wide / ((x - gap) * tall), []
    for at, rings in pens:
        narrow = [[(p[0] * squeeze, p[1]) for p in r] for r in rings]
        faces += letters.plate(line, middle - wide / 2 + at * squeeze * tall, z, narrow, off)
    return faces


def wall(g):
    """The end wall with the sidelight on the left and the glazed door on the right, one shell; the
    lever, the letters and the joint."""
    d, level = g.plan["deck"], g.plan["floor"]["level"]
    line = Line((d["face"], 0.0), 90)
    ends = line.cross(g.inner) - 0.1, line.cross(g.back) + 0.1
    middle = (line.cross(g.inner) + line.cross(g.back)) / 2
    a0, a1, top = middle - d["wide"] / 2, middle + d["wide"] / 2, level + d["high"]
    split = a0 + d["side"] * d["wide"]
    frame, half, pane, leaf = d["frame"], d["mullion"] / 2, 0.075, 0.03
    low, stile = level + 0.012, d["stile"]
    out = [Patch(a0, a1, level - 0.1, top, 0.04, "pale")]
    # the sidelight: a pane over a sill rail and under and over a rail in the middle
    left, right = (a0 + frame, split - half), (split + half, a1 - frame)
    out.append(Patch(*left, level + d["sill"], top - frame, pane, "glass"))
    out.append(Patch(*left, *(level + v for v in d["rail"]), 0.04, "pale"))
    # the door's leaf: a thin gap round it, stiles, a high kick rail, a middle and a top rail
    out.append(Patch(*right, level - 0.02, top - frame, 0.06, "shade"))
    out.append(Patch(right[0] + 0.006, right[1] - 0.006, low, top - frame - 0.006, leaf, "pale"))
    inner = right[0] + stile, right[1] - stile
    out.append(Patch(*inner, level + d["kick"], top - frame - d["head"], pane, "glass"))
    out.append(Patch(*inner, *(level + v for v in d["rail"]), leaf, "pale"))
    seam = top + d["joint"]
    out.append(Patch(*ends, seam - 0.006, seam + 0.006, 0.01, "shade"))
    shell = solid(line, ends, (level - 0.1, g.plan["ceiling"] + 0.02), out, d["thick"])
    z = top + d["letters"]["over"], top + d["letters"]["over"] + d["letters"]["high"]
    text = sign(
        line,
        d["letters"]["text"],
        middle + d["letters"]["right"],
        z,
        d["letters"]["wide"],
        (0.0, 0.012),
    )
    x, h = right[0] + 0.05, level + d["lever"]
    bronze = masonry.block(line, (x - 0.02, x + 0.02), (-0.05, 0.04), (h - 0.1, h + 0.08))
    bronze += masonry.block(line, (x - 0.015, x + 0.13), (-0.075, -0.05), (h - 0.012, h + 0.012))
    return [*shell.items(), ("sign", text), ("bronze", bronze)]
