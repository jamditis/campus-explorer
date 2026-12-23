"""What is fixed to the south arcade: the rails in its arches, the ceiling's beams and lights, the
lamps on the piers. Pure, like gallery.py."""

import math

from facade import masonry
from facade.lines import Line, heading
from kasseraccess import terrace

from .porch import IN


def bar(p, q, thick, way):
    """A closed square bar from `p` to `q`; the rail it belongs to runs level in the direction
    `way`."""
    d = [b - a for a, b in zip(p, q, strict=True)]
    n, side = math.hypot(*d), (way[1], -way[0], 0.0)
    x, y, z = (c / n for c in d)
    up = (-side[1] * z, side[0] * z, side[1] * x - side[0] * y)
    h = thick / 2
    ring = [(-h, -h), (h, -h), (h, h), (-h, h)]
    low, high = (
        [tuple(e[k] + i * side[k] + j * up[k] for k in range(3)) for i, j in ring] for e in (p, q)
    )
    sides = [[low[k], low[(k + 1) % 4], high[(k + 1) % 4], high[k]] for k in range(4)]
    return [*sides, low[::-1], high]


def rail(start, end, bays, top, foot):
    """A rail like the terrace's from `start` to `end` on a sill at `foot`: faces."""
    lo, hi = ([min(a, b) - 0.1, max(a, b) + 0.1] for a, b in zip(start, end, strict=True))
    lo, hi = zip(lo, hi, strict=True)
    plan = {
        "walls": [{"s": [lo[0], hi[0]], "u": [lo[1], hi[1]], "top": foot}],
        "rails": [{"name": "", "from": start, "to": end, "bays": bays, "top": top}],
    }
    n = math.dist(start, end)
    way = [(b - a) / n for a, b in zip(start, end, strict=True)]
    return [f for p, q, thick in terrace.rails(plan)[0]["bars"] for f in bar(p, q, thick, way)]


def rails(g):
    """The maroon rail in every arch, each in its bays. The terrace's rail comes on to the corner
    pier over the low wall."""
    r, sill, out = g.plan["rail"], g.plan["arches"]["sill"], []
    for m in g.middles:
        ends = (g.outer.at(m + e * (g.half - r["off"]), r["behind"]) for e in (-1, 1))
        out += rail(*ends, r["bays"], r["top"], sill)
    return [("maroon", out)]


def disc(s, u, r, z0, z1):
    """A flat round body."""
    return masonry.prism(
        [(s + r * x, u + r * y) for x, y in map(heading, range(0, 360, 30))], z0, z1
    )


def fittings(g):
    """The beams and the lights under the ceiling, the lamps on the piers' inner faces, and the
    small boxes on the wall behind and on the corner pier."""
    p, t, back = g.plan, g.thick, g.plan["back"]
    beam, top, (z0, z1) = p["beam"], p["ceiling"], p["sconces"]
    white, bronze, lens, dark = [], [], [], []
    inside = Line(g.inner.at(0), p["outer"]["heading"] + 180)  # the piers from the way: `a` is -a
    for a in g.piers:
        if a + beam["wide"] < g.corner:
            ends = (a - beam["wide"] / 2, a + beam["wide"] / 2)
            white += masonry.block(g.outer, ends, (t - IN, back + IN), (beam["under"], top + 0.03))
        bronze += masonry.block(
            inside, (-a - 0.04, -a + 0.04), (-0.03, 0.02), (z0 + 0.06, z1 - 0.06)
        )
        bronze += disc(*inside.at(-a, -0.09), 0.065, z0, z1)
        lens += disc(*inside.at(-a, -0.09), 0.05, z0 - 0.006, z0 + 0.01)
    for m in g.middles:
        s, u = g.outer.at(m, (t + back) / 2)
        bronze += disc(s, u, 0.1, top - 0.012, top + 0.01)
        lens += disc(s, u, 0.075, top - 0.027, top + 0.01)
    for a, z, wide, high in p["boxes"]:
        ends = (a - wide / 2, a + wide / 2), (-0.06, 0.02), (z - high / 2, z + high / 2)
        dark += masonry.block(g.back, *ends)
    leg = Line(g.end.at(p["end"]["open"][0]), p["end"]["heading"] + 90)  # its north side
    for z, wide, high in p["leg_boxes"]:
        ends = (t / 2 - wide / 2, t / 2 + wide / 2), (-0.05, 0.02), (z - high / 2, z + high / 2)
        dark += masonry.block(leg, *ends)
    return [("wall", white), ("bronze", bronze), ("lens", lens), ("bronze", dark)]
