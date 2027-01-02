"""The low bank beside the shops on Bloomfield Avenue: one broad roof of brown shingles, sloped
only at its edge, over a small house of orange-red brick, a corner entrance behind white columns
and two lanes for cars. Street photographs of August 2018 (its look names them) show the south
and east sides, the 2020 aerial the lanes that pass under it and the sign on the lawn. Brick,
white shutters, the grille, the entrance with its ramp and rails and the white sign with two grey
stripes are as seen in the street, October 2026, after the works of the photographs; the white
middle of the roof as seen from above in Google Earth, by eye, December 2026. UNVERIFIED: the
north and west sides, the window at the lanes, how the ramp runs, the sizes of the sign."""

import math

import letters
import looks
from facade import Wall
from shapely.geometry import Polygon

ID = "1432273747"
AT, U, V = (-328.51, 135.81), (0.9494, 0.3141), (-0.3141, 0.9494)  # its south-west corner
RING = [(0, 0), (12.99, 0), (12.99, 10.86), (8.05, 10.75), (8.05, 9.75), (0, 9.7)]
EAVES, TOP, STEEP, IN = 46.0, 47.17, 1.45, 0.55
HOUSE = 8.05  # where the brick house begins, metres from the west
FLOOR = 43.4
POST = (-305.8, 143.4)  # the sign on the lawn, its place from the aerial
MATS = looks.mats("brick", "#b4603f", "#e9e7e0", "#e4e3dc", "#e9e7e0") | {
    "roof": ("shingle", "roof_6e5344", "#6e5344"),
    "flat": looks.paint("#dddeda"),
    "floor": looks.paint("#c9c6bd"),
    "door": looks.paint("#3a3f42", "metal"),
    "light": looks.paint("#8b8f92", "metal"),
    "dark": looks.paint("#3a3d42", "metal"),
    "white": looks.paint("#f0f0ec", "metal"),
    "rail": looks.paint("#8a8f92", "metal"),
}


def spot(s, t):
    return AT[0] + U[0] * s + V[0] * t, AT[1] + U[1] * s + V[1] * t


def footprint():
    """The brick house and its entrance; the lanes' ground goes on under the roof."""
    return Polygon([spot(HOUSE, IN), spot(12.5, IN), spot(12.5, 10.3), spot(HOUSE, 10.3)])


def roof(m):
    ring = [spot(*q) for q in RING]
    k = STEEP
    inner = [spot(*q) for q in ((k, k), (12.99 - k, k), (12.99 - k, 10.8 - k), (8.05 + k, 10.8 - k),
                                (8.05 + k, 9.72 - k), (k, 9.72 - k))]  # fmt: skip
    for i in range(6):
        n = (i + 1) % 6
        a, b, c, d = ring[i], ring[n], inner[n], inner[i]
        m.poly([(*a, EAVES), (*b, EAVES), (*c, TOP)], MATS["roof"])
        m.poly([(*a, EAVES), (*c, TOP), (*d, TOP)], MATS["roof"])
        w = Wall(m, a, b, MATS)
        w.flat(0, w.len, EAVES - 0.24, EAVES + 0.01, "trim")
        w.flat(0, w.len, EAVES - 0.24, EAVES, "trim", 0.02)
    for q in ((0, 1, 4, 5), (1, 2, 3, 4)):
        m.poly([(*inner[i], TOP) for i in q], MATS["flat"])
    for i in range(6):
        w = Wall(m, inner[i], inner[(i + 1) % 6], MATS)
        w.slab(0, w.len, TOP, TOP + 0.07, 0.04, "trim", back=-0.1)
    for q in ((0, 1, 4, 5), (1, 2, 3, 4)):
        m.poly([(*ring[i], EAVES - 0.24) for i in q[::-1]], MATS["trim"])


def cased(w, s, z0, wide, tall):
    """A white sash of four panes with a broad white board on each side."""
    a, b = s - wide / 2, s + wide / 2
    for q in ((a, a + 0.08, z0, z0 + tall), (b - 0.08, b, z0, z0 + tall), (a, b, z0, z0 + 0.08),
              (a, b, z0 + tall / 2 - 0.04, z0 + tall / 2 + 0.04), (a, b, z0 + tall - 0.08,
                                                                 z0 + tall)):  # fmt: skip
        w.flat(*q, "trim", -0.1)
    for k in (1, 2):  # small panes
        w.flat(a + wide * k / 3 - 0.013, a + wide * k / 3 + 0.013, z0, z0 + tall, "trim", -0.1)
    for k in (1, 3):
        w.flat(a, b, z0 + tall * k / 4 - 0.013, z0 + tall * k / 4 + 0.013, "trim", -0.1)
    for s0, s1 in ((a - 0.34, a), (b, b + 0.34)):
        w.slab(s0, s1, z0 - 0.1, z0 + tall + 0.1, 0.06, "trim")
    w.slab(a - 0.4, b + 0.4, z0 - 0.2, z0 - 0.08, 0.1, "trim")


def board(m, p):
    """The low sign near the pavement, white with two grey stripes and a neutral word."""
    x, y = POST
    foot = p.z(x, y)
    for way in (1, -1):
        ends = [(x + V[0] * s * way, y + V[1] * s * way) for s in (-1.2, 1.2)]
        w = Wall(m, *ends, MATS)
        w.slab(0, w.len, foot - 0.2, foot + 1.35, 0.12, "white")
        w.flat(0, w.len, foot + 0.2, foot + 0.36, "dark", 0.125)
        w.flat(0, w.len, foot + 0.4, foot + 0.56, "light", 0.125)
        letters.write(w, "BANK", 0.42, w.len / 2, foot + 0.72, "dark", 0.13)


def way_up(m, p):
    """The concrete ramp from the avenue's side to the entrance and the grey rails beside it and the
    steps. UNVERIFIED: how it runs, its length."""
    a, b, t0, t1 = 12.45, 17.6, -0.95, 0.35
    low = min(p.z(*spot(b, t)) for t in (t0, t1))
    ring = [spot(a, t0), spot(b, t0), spot(b, t1), spot(a, t1)]
    top = [(*q, z) for q, z in zip(ring, (FLOOR, low + 0.03, low + 0.03, FLOOR), strict=True)]
    m.poly(top, MATS["floor"])
    for i, k in ((0, 1), (2, 3), (3, 0)):
        m.poly([(*ring[i], low - 0.3), (*ring[k], low - 0.3), top[k], top[i]], MATS["floor"])
    m.prism([spot(12.0, t0), spot(a, t0), spot(a, IN), spot(12.0, IN)], low - 0.3, FLOOR,
            MATS["floor"])  # fmt: skip
    drop = FLOOR - low
    runs = [((a, t), (b, t), FLOOR, low) for t in (t0 + 0.06, t1 - 0.06)]
    runs += [((s, -0.25), (s, -0.95), FLOOR, FLOOR - min(drop, 0.4)) for s in (9.05, 11.95)]
    for c, d, z0, z1 in runs:
        n = max(1, round(math.dist(c, d) / 1.3))
        for k in range(n + 1):
            f = k / n
            q, z = spot(*(u + (v - u) * f for u, v in zip(c, d, strict=True))), z0 + (z1 - z0) * f
            m.box(q, U, (0.025, 0.025), z - 0.3, z + 0.95, MATS["rail"])
        for h in (0.5, 0.92):
            for o, s in ((0.02, 1), (-0.02, -1)):
                w = Wall(m, spot(*c), spot(*d), MATS)
                f = [w.at(0, z0 + h, o), w.at(w.len, z1 + h, o), w.at(w.len, z1 + h + 0.05, o),
                     w.at(0, z0 + h + 0.05, o)]  # fmt: skip
                m.poly(f[::s], MATS["rail"])


def build(m, p):
    roof(m)
    foot, back = 42.2, 2.1  # the entrance lies `back` metres behind the front
    x1, y1 = 12.45, 10.25
    east = Wall(m, spot(x1, IN), spot(x1, y1), MATS)
    holes = [(s - 0.5, s + 0.5, FLOOR + 0.55, FLOOR + 2.2) for s in (1.45, 8.75)]
    east.row(foot, EAVES - 0.2, holes, 1, 0.12, "pane")
    for h in holes:
        cased(east, (h[0] + h[1]) / 2, h[2], 1.0, h[3] - h[2])
    for k in range(1, 7):  # the dark grille of the right one
        s = holes[1][0] + k / 7
        east.flat(s - 0.012, s + 0.012, *holes[1][2:], "door", 0.02)
    south = Wall(m, spot(HOUSE, IN + back), spot(x1, IN + back), MATS)
    group = [(0.35, 1.02, FLOOR + 0.5, FLOOR + 2.15), (1.2, 3.1, FLOOR, FLOOR + 2.15),
             (3.28, 3.95, FLOOR + 0.5, FLOOR + 2.15)]  # fmt: skip
    south.row(FLOOR, EAVES - 0.2, group, 1, 0.12, "pane")
    for a, b, z, _ in group:  # one broad white frame round the doors and the lights beside them
        for s in (a - 0.09, b - 0.09):
            south.slab(s, s + 0.18, z, FLOOR + 2.15, 0.05, "trim")
        south.slab(a, b, z - 0.1, z, 0.05, "trim")
    south.slab(0.26, 4.04, FLOOR + 2.15, FLOOR + 2.33, 0.05, "trim")
    for s in (1.2, 2.09, 2.98):
        south.flat(s, s + 0.12, FLOOR, FLOOR + 2.15, "door", -0.08)
    for z in (0.0, 2.03):
        south.flat(1.2, 3.1, FLOOR + z, FLOOR + z + 0.14, "door", -0.08)
    m.prism([spot(HOUSE, IN - 0.2), spot(x1, IN - 0.2), spot(x1, IN + back),
             spot(HOUSE, IN + back)], foot, FLOOR, MATS["floor"])  # fmt: skip
    for k in (1, 2):  # the steps to the terrace on the south side
        m.prism([spot(9.0, IN - 0.2 - 0.32 * k), spot(12.0, IN - 0.2 - 0.32 * k),
                 spot(12.0, IN - 0.2), spot(9.0, IN - 0.2)], foot, FLOOR - 0.17 * k,
                MATS["floor"])  # fmt: skip
    over = Wall(m, spot(HOUSE + 0.2, IN), spot(x1, IN), MATS)
    over.slab(1.0, 3.6, EAVES - 0.86, EAVES - 0.24, 0.0, "sign", back=-0.08)
    with m.inferred():
        way_up(m, p)
    board(m, p)
    inner = Wall(m, spot(x1 - 0.2, IN + back), spot(x1 - 0.2, IN), MATS)
    inner.flat(0, back, FLOOR, EAVES - 0.2, "wall")
    with m.inferred():
        north = Wall(m, spot(x1, y1), spot(HOUSE + 0.3, y1), MATS)
        north.row(foot, EAVES - 0.2, [(1.5, 2.5, FLOOR + 0.55, FLOOR + 2.2)], 1, 0.12, "pane")
        cased(north, 2.0, FLOOR + 0.55, 1.0, 1.65)
        west = Wall(m, spot(HOUSE + 0.3, y1), spot(HOUSE + 0.3, IN + back), MATS)
        west.row(foot, EAVES - 0.2, [(3.4, 5.4, 43.7, 45.0)], 1, 0.12, "pane")
        for s in (3.4, 4.36, 5.32):
            west.flat(s, s + 0.08, 43.7, 45.0, "trim", -0.08)
        for s in (0.5, 4.3):
            m.box(spot(s, 9.2), U, (0.15, 0.15), foot, EAVES - 0.2, MATS["trim"])
        for s in (3.9, 7.6):  # the kerbs between the lanes
            m.box(spot(s, 5.0), U, (0.35, 3.2), foot, p.z(*spot(s, 5.0)) + 0.16, MATS["floor"])
    for s in (0.5, 4.3, 8.25, 12.3):
        m.box(spot(s, 0.55), U, (0.16, 0.16), foot, EAVES - 0.2, MATS["trim"])
