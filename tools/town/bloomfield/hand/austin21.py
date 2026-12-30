"""21 Austin Place (about 1890), one of the college's houses: grey-violet shingles over grey boards,
a steep roof that sweeps down to the north over the ground floor, and a wide porch whose left half
is closed in with windows on red brick.

Roofs and places are from the 2023 scan. The front's north half is from the university's photograph
of the house beside it (8 November 2023); the open half with its paired columns and the blue window
frames and the tone of the shingles were seen in the street, October 2026.
UNVERIFIED: the other sides.
"""

import garden
from houseparts import clad, peaked, pillar, turned, win
from quad import Frame
from shapely.geometry import Point
from shapely.ops import unary_union
from techcenter import GLASS

ID = "1288467572"
CREAM = ("plaster", "trim_ebe4ce", "#ebe4ce")
WHITE = ("plaster", "trim_f1f0ea", "#f1f0ea")
BLUE = ("wood", "trim_33466a", "#33466a")
ROOF = ("shingle", "roof_46484d", "#46484d")
BRICK = ("brick", "wall_brick_74392f", "#74392f")
STONE = ("concrete", "trim_a19c92", "#a19c92")
MATS = {"wall": ("siding", "wall_siding_c1bdba", "#c1bdba"), "case": CREAM, "sash": WHITE,
        "scale": ("siding", "wall_siding_a19fab", "#a19fab"), "glass": GLASS, "trim": CREAM,
        "roof": ROOF, "blue": BLUE, "base": BRICK,
        "door": ("wood", "trim_4a3527", "#4a3527")}  # fmt: skip
LOW, FLOOR, RIDGE = 39.4, 40.95, 52.1
E0, E1, N0, NR, N1, NE = 2.8, 13.7, 0.45, 5.4, 13.9, 10.3  # NR the ridge; NE the higher north wall
SWEEP = 7.7  # how far to the east the roof comes down to N1
PORCH = (0.35, E0, 5.8, 13.75)
CLOSED = 9.9  # the porch is closed from here to the north
UP, DOWN = (44.75, 46.2), (41.6, 43.2)


def frame(m=None):
    return Frame(m, (182.93, -219.65), 9.8)


def rect(f, e0, e1, n0, n1):
    return f.ring([(e0, n0), (e1, n0), (e1, n1), (e0, n1)])


def footprint():
    f = frame()
    parts = [(E0, E1, N0, NE), (E0, SWEEP, NE, N1), (SWEEP, 12.0, NE, 13.6), PORCH,
             (E1, 15.4, 1.8, 7.6), (15.4, 19.2, 1.8, 7.6), (-0.95, 0.4, 6.4, 8.4)]  # fmt: skip
    return unary_union([rect(f, *q) for q in parts]).buffer(0)


def plaza():
    return rect(frame(), -8.5, -0.9, 6.6, 8.2)


def roof_at(n):
    return RIDGE - 0.93 * (NR - n) if n < NR else RIDGE - 0.965 * (n - NR)


def building(m, ground):
    f = frame(m)
    s = lambda n: N1 - n  # noqa: E731
    line = lambda n: roof_at(n) - 0.1  # noqa: E731
    wins = [win(s(n), 0.95, *UP) for n in (7.6, 3.6)] + [win(s(NR + k), 0.85, 48.3, 49.9) for k in
                                                        (-0.55, 0.55)]  # fmt: skip
    wins += [win(s(3.0), 1.1, *DOWN), win(s(8.9), 1.0, *DOWN)]
    fields = [(LOW, 40.7, "base"), (40.7, 43.85, "wall"), (43.85, line(N1) - 0.02, "scale")]
    w = clad(f, (E0, N1), (E0, N0), MATS, fields, wins, [(s(N0), line(N0)), (s(NR), line(NR))])
    for q in wins[:2]:  # the blue frames over the porch
        for a, b, c, d in ((-0.62, -0.48, -0.1, 0.1), (0.48, 0.62, -0.1, 0.1)):
            w.slab(q.s + a, q.s + b, q.z0 + c, q.z1 + d, 0.06, "blue")
        for z in (q.z0 - 0.12, q.z1):
            w.slab(q.s - 0.62, q.s + 0.62, z, z + 0.13, 0.065, "blue")
    d = s(7.4)
    w.slab(d - 0.62, d + 0.62, FLOOR, 43.2, 0.05, "case")
    w.slab(d - 0.48, d + 0.48, FLOOR, 43.05, 0.07, "door")
    roofs(f)
    look = turned(f, 3)  # the dormers to the north: (-n, e)
    peaked(look, -9.7, -NR - 0.3, (5.2, 8.0), (47.3, 49.7, 51.35), MATS,
           [win(1.4, 0.85, 47.95, 49.35)], "scale", 0.3)  # fmt: skip
    with m.inferred():
        others(f)
    front(f, ground)
    f.solid(8.4, 9.3, 5.0, 5.8, 51.5, 53.6, BRICK)


def roofs(f):
    out, west = 0.45, E0 - 0.4
    for a, b, c, d in ((N0 - out, NR, west, E1 + 0.35), (NE + out, NR, SWEEP, E1 + 0.35),
                       (N1 + out, NR, west, SWEEP + 0.25)):  # fmt: skip
        way = 1 if a > b else -1
        up = [(c, a, roof_at(a)), (d, a, roof_at(a)), (d, b, RIDGE), (c, b, RIDGE)]
        under = [(e, n, z - 0.2) for e, n, z in up]
        f.face(up, ROOF, (0, way, 1))
        f.face(under, CREAM, (0, 0, -1))
        f.face([under[0], under[1], up[1], up[0]], CREAM, (0, way, 0))
        f.face([under[0], under[3], up[3], up[0]], CREAM, (-1, 0, 0))
        f.face([under[1], under[2], up[2], up[1]], CREAM, (1, 0, 0))


def others(f):
    line = lambda n: roof_at(n) - 0.1  # noqa: E731
    rows = lambda *q: [win(x, 0.9, *z) for x in q for z in (UP, DOWN)]  # noqa: E731
    field = lambda high: [(LOW, 40.7, "base"), (40.7, 43.85, "wall"), (43.85, high, "scale")]  # noqa: E731
    clad(f, (E0, N0), (E1, N0), MATS, field(line(N0)), rows(2.4, 5.4, 8.6))
    top = [(NR - N0, line(NR)), (0, line(N0))]
    clad(f, (E1, N0), (E1, NE), MATS, field(line(NE)), rows(8.4), top)
    clad(f, (E1, NE), (SWEEP, NE), MATS, field(line(NE)), [win(1.2, 0.9, *UP)])
    low = [(LOW, 40.7, "base"), (40.7, line(N1), "wall")]
    clad(f, (SWEEP, N1), (E0, N1), MATS, low, [win(1.4, 0.9, *DOWN), win(3.6, 0.9, *DOWN)])
    clad(f, (SWEEP, NE), (SWEEP, N1), MATS, [*low[:1], (40.7, line(N1), "wall")], [],
         [(0, line(NE))])  # fmt: skip
    # the lean-to beside it, the parts behind
    clad(f, (12.0, NE), (12.0, 13.6), MATS, [(LOW, 40.7, "base"), (40.7, 42.8, "wall")], [],
         [(0, 44.9)])  # fmt: skip
    clad(f, (12.0, 13.6), (SWEEP, 13.6), MATS, [(LOW, 40.7, "base"), (40.7, 42.8, "wall")],
         [win(2.1, 1.0, 41.4, 42.5)])  # fmt: skip
    up = [(SWEEP, 13.9, 42.7), (12.25, 13.9, 42.7), (12.25, NE, 45.0), (SWEEP, NE, 45.0)]
    f.face(up, ROOF, (0, 1, 1))
    f.face([(e, n, z - 0.15) for e, n, z in up], CREAM, (0, 0, -1))
    f.face([(*p[:2], p[2] - 0.15) for p in up[:2]] + up[1::-1], CREAM, (0, 1, 0))
    f.face([(*p[:2], p[2] - 0.15) for p in up[1:3]] + up[2:0:-1], CREAM, (1, 0, 0))
    look = turned(f, 3)
    peaked(look, -NE, -NR - 0.3, (9.4, 11.8), (46.4, 49.0, 50.55), MATS,
           [win(1.2, 0.8, 47.5, 48.8)], "scale", 0.3)  # fmt: skip
    for e0, e1, high in ((E1, 15.4, 47.55), (15.4, 19.2, 44.4)):
        q = [win(k, 0.9, *(UP if high > 46 else DOWN)) for k in (1.5, 4.2)]
        fields = [(LOW, 40.7, "base"), (40.7, high - 0.1, "wall")]
        clad(f, (e0, 1.8), (e1, 1.8), MATS, fields)
        clad(
            f,
            (e1, 1.8),
            (e1, 7.6),
            MATS,
            fields,
            q if high < 46 else [win(k, 0.9, *UP) for k in (1.5, 4.2)],
        )
        clad(f, (e1, 7.6), (e0, 7.6), MATS, fields)
        f.solid(e0, e1 + 0.25, 1.55, 7.85, high - 0.1, high + 0.12, CREAM, True)
        z = high + 0.13
        f.face([(e0, 1.55, z), (e1 + 0.25, 1.55, z), (e1 + 0.25, 7.85, z), (e0, 7.85, z)], ROOF)


def front(f, ground):
    """The porch: windows on brick to the left, paired columns on brick to the right, one roof."""
    e0, e1, n0, n1 = PORCH
    eave = 43.55
    f.solid(e0 + 0.1, e1, n0, CLOSED, LOW, FLOOR, STONE)
    ring = [(e1, n1), (e0, n1), (e0, CLOSED), (e1, CLOSED)]
    three = [win(n1 - CLOSED - 0.72 - 1.0 * k, 0.86, 41.75, 43.05) for k in (0, 1, 2)]
    fields = [(LOW, 41.35, "base"), (41.35, eave - 0.1, "wall")]
    clad(f, ring[0], ring[1], MATS, fields, [win(1.25, 1.15, 41.75, 43.05)])
    w = clad(f, ring[1], ring[2], MATS, fields, three)
    clad(f, ring[2], ring[3], MATS, fields, [win(1.2, 0.95, FLOOR + 0.05, 43.0)])
    w.slab(-0.05, w.len + 0.05, 41.33, 41.43, 0.07, "case")
    for n in (CLOSED - 0.3, 8.6, 6.2):
        f.solid(e0, e0 + 0.55, n - 0.36, n + 0.36, LOW, 41.65, BRICK)
        f.solid(e0 - 0.05, e0 + 0.6, n - 0.41, n + 0.41, 41.65, 41.75, STONE, True)
        for k in (-0.17, 0.17):
            pillar(f, (e0 + 0.27, n + k), 0.095, 41.75, eave - 0.3, WHITE)
    f.solid(e0 + 0.12, e0 + 0.42, n0, CLOSED, eave - 0.32, eave - 0.1, WHITE, True)
    f.solid(e0 + 0.12, e1, n0, n0 + 0.2, eave - 0.32, eave - 0.1, WHITE, True)
    a, c, d = e0 - 0.45, n0 - 0.45, n1 + 0.45
    f.solid(a, e1, c, d, eave - 0.16, eave, CREAM, True)
    t0, t1 = (e1, c + 2.4, 44.4), (e1, d - 1.6, 44.4)
    f.face([(a, c, eave), (a, d, eave), t1, t0], ROOF, (-1, 0, 1))
    f.face([(a, c, eave), (e1, c, eave), t0], ROOF, (0, -1, 1))
    f.face([(a, d, eave), (e1, d, eave), t1], ROOF, (0, 1, 1))
    foot = ground(*f.at(-1.2, 7.4))
    rise = (FLOOR - foot) / 5
    for k in range(1, 5):
        e = e0 - 0.32 * (k - 1)
        f.solid(e - 0.32, e, 6.65, 8.15, LOW, FLOOR - k * rise, STONE)


def build(m, p):
    building(m, p.z)
    f = frame(m)
    here = footprint().buffer(0.3)
    p.d["trees"] = [t for t in p.d["trees"] if not here.contains(Point(t[:2]))]
    for e, n, r, high in ((-0.5, 5.2, 1.05, 1.7), (-0.5, 9.3, 0.55, 0.8), (-0.5, 10.6, 0.6, 0.85),
                          (-0.5, 12.0, 0.6, 0.8), (-0.5, 13.3, 0.7, 0.9), (1.6, 14.9, 0.6, 0.8),
                          (3.4, 15.0, 0.65, 0.85)):  # fmt: skip
        spot = f.at(e, n)
        garden.bush(m, spot, p.z(*spot), r, high)
