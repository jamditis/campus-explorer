"""The entrance of a flat building whose door lies over the ground: broad steps with a rail at both
sides, and a flat stone front round the door. Pure: no shapely (tests/py/test_town_entrances.py).

`entrances` of a look, one row for each door of the ground floor that has them:
`at` (the door's share of its side, 0.5), `side` (front), `wide` (the steps; the door and half a
metre), `deep` (the landing, 1.0), `color` (the stone), `rail` (a colour, or false for none),
`urns`, `lamps`, `number` (words on a dark pane over the door) and `portal`: `{wide, high, color,
line, cornice}`. `high` counts from the ground; `line` [(share of its width, metres)] is what rises
over it, `cornice` how far under its top a moulding runs. The door's own `sill` in `windows` says
how high it lies: the steps go down from there."""

import math

import letters
from facade import Wall
from looks import paint

TREAD, RISE = 0.3, 0.165
STONE, IRON, LAMP = "#d9d2c1", "#222325", "#f3e3b4"


def colours(w, **more):
    return Wall(w.m, w.at(0, 0)[:2], w.at(w.len, 0)[:2], w.mats | more)


def bar(m, a, b, r, mat):
    """A square rod from a to b, not upright."""
    u = [b[i] - a[i] for i in range(3)]
    d = math.dist(a, b)
    flat = math.hypot(u[0], u[1])
    n = (-u[1] / flat * r, u[0] / flat * r, 0.0)
    v = (-u[0] * u[2] / flat / d * r, -u[1] * u[2] / flat / d * r, flat / d * r)
    ring = [[tuple(p[i] + j * n[i] + k * v[i] for i in range(3))
             for j, k in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for p in (a, b)]  # fmt: skip
    for k in range(4):
        i = (k + 1) % 4
        m.poly([ring[0][k], ring[0][i], ring[1][i], ring[1][k]][::-1], mat)
    m.poly(ring[0], mat)
    m.poly(ring[1][::-1], mat)


def draw(q, w, door, ground, detail):
    """One entrance on the wall `w`; `door`: (its middle, half its width, foot, head). Returns the
    ground that its steps cover, or None where the door lies at the ground."""
    s, half, foot, head = door
    v = colours(w, stone=paint(q.get("color", STONE), "stone"), iron=paint(IRON, "metal"))
    if "portal" in q:
        portal(q["portal"], v, door, ground, detail)
    if q.get("number"):
        z = head + 0.04
        v.slab(s - half, s + half, z, z + 0.46, 0.16, "iron")
        if detail:
            ink = colours(v, ink=paint("#e9e2cd"))
            letters.write(ink, q["number"], 0.24, s, z + 0.11, "ink", 0.17)
    if q.get("lamps"):
        lamps(v, s, half + 0.32, foot + 1.75)
    count = round((foot - ground) / RISE)
    if count < 1:
        return None
    return steps(q, v, s, half, foot, ground, count, detail)


def steps(q, v, s, half, foot, ground, count, detail):
    half, rise = q.get("wide", 2 * half + 0.5) / 2, (foot - ground) / count
    deep = q.get("deep", 1.0)
    out = deep + (count - 1) * TREAD
    for k in range(count):
        o = deep + k * TREAD
        v.slab(s - half, s + half, ground - 0.3, foot - k * rise, o, "stone", under=False)
    if q.get("rail", IRON):
        iron = paint(q.get("rail") or IRON, "metal")
        for side in (-1, 1):
            t = s + side * (half - 0.08)
            ends = [(deep - 0.12, foot), (out - 0.12, ground + rise)] if count > 1 else []
            posts = [(0.08, foot), *(ends or [(deep - 0.12, foot)])]
            for o, z in posts:
                v.m.box(v.at(t, 0, o)[:2], v.u, (0.016, 0.016), z - 0.02, z + 0.9, iron)
            for (a, za), (b, zb) in zip(posts, posts[1:], strict=False):
                for up in (0.9, 0.45) if detail > 1 else (0.9,):
                    bar(v.m, v.at(t, za + up, a), v.at(t, zb + up, b), 0.018, iron)
    if q.get("urns"):
        for side in (-1, 1):
            urn(v, s + side * (half + 0.34), min(out, 0.7), ground, foot)
    return [v.at(t, 0, o)[:2] for t, o in ((s - half, 0), (s + half, 0), (s + half, out),
                                           (s - half, out))]  # fmt: skip


def urn(v, s, o, ground, foot):
    """A stone vase on a block beside the steps."""
    c, high = v.at(s, 0, o)[:2], max(0.35, foot - ground)
    mat = v.mats["stone"]
    v.m.box(c, v.u, (0.27, 0.27), ground - 0.3, ground + high, mat)
    row = [(0.13, 0.0), (0.09, 0.1), (0.22, 0.28), (0.27, 0.5), (0.31, 0.56)]
    ring = lambda r, z: [(c[0] + r * math.cos(math.tau * k / 8),  # noqa: E731
                          c[1] + r * math.sin(math.tau * k / 8), ground + high + z)
                         for k in range(8)]  # fmt: skip
    rings = [ring(*e) for e in row]
    for low, up in zip(rings, rings[1:], strict=False):
        for k in range(8):
            j = (k + 1) % 8
            v.m.poly([low[k], low[j], up[j], up[k]], mat)
    v.m.poly(rings[-1], ("wood", "trim_3b3a2c", "#3b3a2c"))  # its earth


def lamps(v, s, off, z):
    """A black lantern at each side of the door."""
    glow = colours(v, glow=paint(LAMP))
    for t in (s - off, s + off):
        glow.slab(t - 0.03, t + 0.03, z + 0.36, z + 0.42, 0.24, "iron")
        glow.slab(t - 0.09, t + 0.09, z + 0.28, z + 0.36, 0.28, "iron", back=0.1)
        glow.slab(t - 0.07, t + 0.07, z, z + 0.28, 0.26, "glow", back=0.12)
        for e in (t - 0.08, t + 0.08):
            glow.slab(e - 0.01, e + 0.01, z - 0.02, z + 0.3, 0.27, "iron", back=0.11)
        glow.slab(t - 0.09, t + 0.09, z - 0.05, z, 0.28, "iron", back=0.1)


def portal(q, v, door, ground, detail):
    """The flat front round the door: two sides, what lies over the door, and the outline of its
    top, with a moulding under it."""
    s, half, _, head = door
    wide, high, o = q.get("wide", 3.5), q.get("high", 4.5), q.get("out", 0.12)
    v = colours(v, stone=paint(q.get("color", STONE), "stone"))
    a, b, top = s - wide / 2, s + wide / 2, ground + high
    for s0, s1 in ((a, s - half - 0.02), (s + half + 0.02, b)):
        v.slab(s0, s1, ground - 0.3, top, o, "stone", under=False)
    v.slab(s - half - 0.02, s + half + 0.02, head + 0.02, top, o, "stone", ends=False)
    z = top - q.get("cornice", 0.45)
    v.slab(a - 0.05, b + 0.05, z, z + 0.14, o + 0.12, "stone")
    line = [(a + wide * t, h) for t, h in q.get("line", [(0.28, 0.0), (0.28, 0.35), (0.72, 0.35),
                                                         (0.72, 0.0)])]  # fmt: skip
    for (s0, h0), (s1, h1) in zip(line, line[1:], strict=False):
        if s1 - s0 > 0.02 and max(h0, h1) > 0.01:
            at, put, mat = v.at, v.m.poly, v.mats["stone"]
            put([at(s0, top, o), at(s1, top, o), at(s1, top + h1, o), at(s0, top + h0, o)], mat)
            put([at(s0, top + h0, o), at(s1, top + h1, o), at(s1, top + h1), at(s0, top + h0)], mat)
        elif s1 - s0 <= 0.02:
            lo, hi = sorted((h0, h1))
            face = [v.at(s0, top + lo, 0), v.at(s0, top + lo, o), v.at(s0, top + hi, o),
                    v.at(s0, top + hi, 0)]  # fmt: skip
            v.m.poly(face if h1 > h0 else face[::-1], v.mats["stone"])
