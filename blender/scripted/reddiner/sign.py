"""The round sign over the entrance, with the letters RED HAWK round a hawk that carries a plate,
and the word DINER on its box below.

Pure: a face is a ring of (s, u, z) that looks out. The drawing's points are (s, z) as measured in
the photograph.
"""

import math

from facade import plainletters, words
from facade.lines import Line
from facade.patchwork import around
from kassertheater.letters import plate

from . import shapes

K = [
    (0, 0),
    (0.2, 0),
    (0.2, 0.33),
    (0.31, 0.46),
    (0.58, 0),
    (0.83, 0),
    (0.45, 0.61),
    (0.8, 1),
    (0.54, 1),
    (0.2, 0.61),
    (0.2, 1),
    (0, 1),
]
U = [
    (0.0, 1),
    (0.0, 0.25),
    (0.25, 0),
    (0.55, 0),
    (0.8, 0.25),
    (0.8, 1),
    (0.6, 1),
    (0.6, 0.3),
    (0.48, 0.18),
    (0.32, 0.18),
    (0.2, 0.3),
    (0.2, 1),
]
SHAPES = plainletters.SHAPES | {"K": (K,), "U": (U,)}


def parts(p):
    line = Line((0, p["u"]), 0)
    return [("", _disc(line, p["disc"]) + _hawk(line, p["hawk"]) + _diner(p["diner"]), [])]


def _disc(line, d):
    at, out = d["centre"], []
    for key, profile in d["hoops"].items():
        out.append((key, hoop(line, at, profile)))
    out.append(("cream", shapes.disc(line, at, d["field"][0], (-d["depth"], d["field"][1]))))
    letters = []
    for c, degrees in d["letters"]:
        letters += _turned(line, at, d["ring"], degrees, c, d["high"], d["field"][1])
    return [*out, ("sky", letters)]


def hoop(line, centre, profile, parts=48):
    """A closed ring round `centre` (a, z) with the cross-section `profile`, points (radius, o)
    anticlockwise as (outward, forward)."""
    out, n = [], len(profile)
    turn = [2 * math.pi * i / parts for i in range(parts)]

    def at(t, v):
        return (*line.at(centre[0] + v[0] * math.cos(t), -v[1]), centre[1] + v[0] * math.sin(t))

    for i, t in enumerate(turn):
        t1 = turn[(i + 1) % parts]
        for k in range(n):
            v, w = profile[k], profile[(k + 1) % n]
            out.append([at(t, v), at(t1, v), at(t1, w), at(t, w)])
    return out


def _turned(line, centre, r, degrees, c, high, o):
    """A letter whose foot points at the centre of the disc, `degrees` clockwise from the top."""
    t, (outline, *holes) = -math.radians(degrees), SHAPES[c]
    wide = max(x for x, _ in outline)

    def place(ring):
        out = []
        for x, y in ring:
            a, b = (x - wide / 2) * high, r + (y - 0.5) * high
            out.append((a * math.cos(t) - b * math.sin(t), a * math.sin(t) + b * math.cos(t)))
        return out

    rings = around(place(outline), [place(h) for h in holes if h])
    left = min(x for ring in rings for x, _ in ring)
    return plate(line, centre[0] + left, (centre[1], centre[1] + 1), rings, (o - 0.01, o + 0.017))


def _hawk(line, h):
    out = []
    for key, layer, points in h["shapes"]:
        ring = [(h["at"][0] + x / h["scale"], h["at"][1] - y / h["scale"]) for x, y in points]
        o = h["o"] + 0.017 * layer
        out.append((key, shapes.plate(line, ring, (h["o"] - 0.01, o))))
    (a0, a1), z = h["word"]["a"], h["word"]["z"]
    o = h["o"] + 0.017 * 2 - 0.002
    out.append(("white", words.word(SHAPES, line, (a0, a1), z, (o, o + 0.018), "MSU", 0.12)))
    return out


def _diner(d):
    """A silver box with blue letters on silver ones, and three orange bars at each
    end."""
    line, (a0, a1), z = Line((0, d["u"]), 0), d["s"], d["z"]
    out = [("white", shapes.box(line, (a0, a1), z, (-d["deep"], 0.0)))]
    for c, a in d["letters"]:
        for key, o in (("chrome", (-0.01, 0.045)), ("word", (0.045, 0.065))):
            out.append((key, words.word(SHAPES, line, a, d["type"], o, c, 0)))
    bars = [
        f
        for z0 in d["bars"]["z"]
        for a in d["bars"]["s"]
        for f in shapes.box(line, a, (z0, z0 + d["bars"]["high"]), (0.02, 0.05))
    ]
    pins = [
        f
        for z0 in d["bars"]["z"]
        for a in d["bars"]["s"]
        for f in shapes.box(
            line, (sum(a) / 2 - 0.01, sum(a) / 2 + 0.01), (z0 - 0.016, z0 + 0.044), (-0.02, 0.03)
        )
    ]
    return [*out, ("orange", bars), ("chrome", pins)]
