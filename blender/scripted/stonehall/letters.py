"""STONE HALL in the plain narrow capitals beside the entrance: the shapes of the theatre's letters
with an O of the same stroke, all drawn thinner. Pure."""

import math

from facade.blocks import drawn_in
from kassertheater.letters import PEN, glyph, plate


def _o(w=0.78, n=8):
    """An O as two halves that share their ends."""

    def arc(rx, ry, a0, a1):
        turn = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
        return [(w / 2 + rx * math.cos(t), 0.5 + ry * math.sin(t)) for t in turn]

    out, inner = (w / 2, 0.5), (w / 2 - PEN, 0.5 - PEN)
    return [[*arc(*out, a, a + 180), *arc(*inner, a + 180, a)] for a in (-90, 90)]


def _rings(c, thin):
    """A letter's outlines, every stroke `thin` narrower on both sides and the letter one unit high
    again; a side that two outlines share stays where it is."""
    made, rings = [], _o() if c == "O" else glyph(c)
    shared = {(q, p) for ring in rings for p, q in _sides(ring)}
    for ring in rings:
        inner = drawn_in(ring, [0 if side in shared else thin for side in _sides(ring)])
        made.append([(x, (y - thin) / (1 - 2 * thin)) for x, y in inner])
    return made


def _sides(ring):
    ring = [(round(x, 9), round(y, 9)) for x, y in ring]
    return list(zip(ring, [*ring[1:], ring[0]], strict=True))


def words(line, a, z, t):
    """The name between two places of a wall as thin plates: `text` with the ways between letters
    `gap` and between words `space` in letter heights, `off` the wall by two distances."""
    text, gap, space, off = (t[k] for k in ("text", "gap", "space", "off"))
    tall, broad, ways = z[1] - z[0], [], []
    letters = [c for c in text if c != " "]
    for c in letters:
        xs = [x for ring in _rings(c, t["thin"]) for x, _ in ring]
        broad.append(max(xs) - min(xs))
    for k, c in enumerate(text[:-1]):
        if c != " ":
            ways.append(space if text[k + 1] == " " else gap)
    wide = ((a[1] - a[0]) / tall - sum(ways)) / sum(broad)
    at, out = a[0], []
    for c, b, way in zip(letters, broad, [*ways, 0], strict=True):
        rings = [[(wide * x, y) for x, y in ring] for ring in _rings(c, t["thin"])]
        out += plate(line, at, z, rings, off)
        at += (wide * b + way) * tall
    return out
