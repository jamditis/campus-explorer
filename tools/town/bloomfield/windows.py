"""Windows and glass doors with light frames, sills and lintels for the halls of Bloomfield's campus
that no photograph shows: College Hall, the library, Talbott Hall and the gymnasium.

UNVERIFIED, all of it. The kind (light metal frames in rows of panes, stone sills) is that of the
college's brick halls on the university's photographs. The caller marks it with `m.inferred()`.
"""

import doorway
from facade import Wall
from techcenter import GLASS

LIGHT = ("plaster", "trim_e9e9e4", "#e9e9e4")
DOOR = ("metal", "trim_dfe1de", "#dfe1de")
DARK = ("metal", "trim_3b3f42", "#3b3f42")
MATS = {"glass": GLASS, "sash": LIGHT, "leaf": DOOR, "grip": DARK}


def frame(w, s0, s1, z0, z1, out, wide, cols, rows, mat, bar=0.045):
    """A border `wide` across, and bars between `cols` by `rows` panes, on the glass."""
    for a, b, c, d in ((s0, s0 + wide, z0, z1), (s1 - wide, s1, z0, z1),
                       (s0, s1, z0, z0 + wide), (s0, s1, z1 - wide, z1)):  # fmt: skip
        w.flat(a, b, c, d, mat, out)
    for k in range(1, cols):
        s = s0 + (s1 - s0) * k / cols
        w.flat(s - bar / 2, s + bar / 2, z0, z1, mat, out)
    for k in range(1, rows):
        z = z0 + (z1 - z0) * k / rows
        w.flat(s0, s1, z - bar / 2, z + bar / 2, mat, out)


def reveal(w, s0, s1, z0, z1, depth, sill):
    """The sides of a hole in the wall, and its foot."""
    at, put = w.at, lambda mat, *p: w.m.poly(list(p), w.mats[mat])
    put("wall", at(s0, z0), at(s0, z0, -depth), at(s0, z1, -depth), at(s0, z1))
    put("wall", at(s1, z0, -depth), at(s1, z0), at(s1, z1), at(s1, z1, -depth))
    put("wall", at(s0, z1, -depth), at(s1, z1, -depth), at(s1, z1), at(s0, z1))
    put(sill, at(s0, z0), at(s1, z0), at(s1, z0, -depth), at(s0, z0, -depth))


def window(w, hole, cols, rows, lintel, depth=0.14):
    s0, s1, z0, z1 = hole
    reveal(w, s0, s1, z0, z1, depth, "trim")
    w.flat(s0, s1, z0, z1, "glass", -depth)
    frame(w, s0, s1, z0, z1, 0.03 - depth, 0.08, cols, rows, "sash")
    w.slab(s0 - 0.08, s1 + 0.08, z0 - 0.14, z0, 0.06, "trim")
    if lintel:
        w.flat(s0 - 0.12, s1 + 0.12, z1, z1 + 0.24, "trim", 0.015)


def entry(w, hole, depth=0.2, way=None):
    """A glass front with a pair of doors in the middle, or two pairs in a wide one, panes beside
    them and a row of panes over them. `way`: (name, origin) of a door that opens into a room
    (doorway.py), of one pair."""
    s0, s1, z0, z1 = hole
    reveal(w, s0, s1, z0, z1, depth, "trim")
    pairs = 2 if s1 - s0 > 4.4 else 1
    leaf, head = min(0.95, (s1 - s0) / 2 / pairs - 0.02), min(z0 + 2.15, z1 - 0.2)
    first = (s0 + s1) / 2 - leaf * pairs
    out = 0.03 - depth
    if way:
        last = first + 2 * leaf
        for a, b, c, d in ((s0, first, z0, z1), (last, s1, z0, z1), (first, last, head, z1)):
            w.flat(a, b, c, d, "glass", -depth)
        for a, b in ((s0, first - 0.05), (last + 0.05, s1)):
            frame(w, a, b, z0, z1, out, 0.09, 1, 1, "leaf")
        w.flat(first, last, z1 - 0.09, z1, "leaf", out)
        for a in (first - 0.05, last):  # posts with a depth, for who walks through
            doorway.lump(w, (a, a + 0.05), (z0, z1), (-depth - 0.06, out + 0.014), "leaf")
        doorway.lump(w, (first, last), (head, head + 0.1), (-depth - 0.06, out), "leaf")
        doorway.glazed(w, way[0], (first, last), (z0, head), way[1], out + 0.01)
        return
    w.flat(s0, s1, z0, z1, "glass", -depth)
    frame(w, s0, s1, z0, z1, out, 0.09, 1, 1, "leaf")
    w.flat(s0, s1, head, head + 0.1, "leaf", out)
    for k in range(2 * pairs):
        a, b = first + k * leaf, first + (k + 1) * leaf
        frame(w, a, b, z0, head, out + 0.01, 0.1, 1, 1, "leaf")
        w.flat(a, b, z0, z0 + 0.25, "leaf", out + 0.012)
        grip = b - 0.14 if k % 2 == 0 else a + 0.1
        w.slab(grip, grip + 0.04, z0 + 0.85, z0 + 1.3, out + 0.08, "grip", back=out)
    for s in (first + k * leaf * 2 for k in range(pairs + 1)):
        if s0 + 0.2 < s < s1 - 0.2:
            w.flat(s - 0.05, s + 0.05, z0, z1, "leaf", out + 0.014)


def row(w, z0, z1, windows, doors=(), panes=(2, 2), lintel=False, wall="wall",
        way=None):  # fmt: skip
    """The wall from z0 to z1 with its windows and glass doors, all as (s0, s1, foot, head); `way`:
    of a door that opens (entry)."""
    assert isinstance(w, Wall)
    w.mats = {**MATS, **w.mats}
    s = 0.0
    for a, b, foot, head in sorted([*windows, *doors]):
        w.flat(s, a, z0, z1, wall)
        w.flat(a, b, z0, foot, wall)
        w.flat(a, b, head, z1, wall)
        s = b
    w.flat(s, w.len, z0, z1, wall)
    for h in windows:
        window(w, h, *panes, lintel)
    for h in doors:
        entry(w, h, way=way)
