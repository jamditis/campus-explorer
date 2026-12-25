"""Lamps and downpipes on the walls of the Feliciano School of Business: upright half-round lamps in
black frames, flat bars of light, and square pipes from the gutters. Pure; the numbers are in
fittings.json."""

import math

from facade import blocks, lowroof, unseen
from facade.lines import Line
from facade.masonry import block


def parts(plan):
    return unseen.apart(whole(plan), plan["unseen"])


def whole(plan):
    """The parts before what no photograph shows is taken out of them."""
    frames, glass = [], []
    for row in plan["lamps"]:
        line = Line(*row["line"])
        for a in row["at"]:
            black, lens = lamp(line, a, row["z"], plan["lamp"])
            frames += black
            glass += lens
    n, bars = plan["bar"], []
    for row in plan["bars"]:
        line = Line(*row["line"])
        for a in row["at"]:
            half, (z0, z1) = n["long"] / 2, n["z"]
            bars += block(line, (a - half, a + half), (-n["out"], 0.02), (z0, z1))
    pipes = [f for p in plan["pipes"] for f in pipe(plan["pipe"], p)]
    return [
        ("_lamps", [("black", frames), ("lamp_glass", glass)], []),
        ("_light_bars", [("black", bars)], []),
        ("_pipes", [("red", pipes)], []),
    ]


def lamp(line, a, z, n):
    """A half-round glass on a black plate, with a band at its top, foot and middle."""

    def half_round(r, z0, z1, d):
        turn = [math.pi * i / n["parts"] for i in range(n["parts"] + 1)]
        ring = [line.at(a - r * math.cos(t), d - r * math.sin(t)) for t in turn]
        low, high = ([(*p, v) for p in ring] for v in (z0, z1))
        k = len(ring)
        sides = [[low[i - 1], low[i], high[i], high[i - 1]] for i in range(k)]
        return [low[::-1], high, *sides]

    r, band, mid = n["r"], n["band"] / 2, sum(z) / 2
    black = block(line, (a - r - 0.012, a + r + 0.012), (-0.03, 0.02), z)
    for v in (z[0] + band, mid, z[1] - band):
        black += half_round(r + 0.015, v - band, v + band, -0.025)
    return black, half_round(r, z[0] + band, z[1] - band, -0.02)


def pipe(n, p):
    """A square pipe with its shoe or its head where the plan has one."""
    points = [tuple(q) for q in p["points"]]
    out = lowroof.square_pipe(points, n["wide"], p.get("across", (1.0, 0.0)))
    if "head" in p:
        (s, u, z), (w, h) = points[0], n["head"]
        out += blocks.box((s - w, s + w), (u - w, u + w), (z - 0.02, z + h))
    return out
