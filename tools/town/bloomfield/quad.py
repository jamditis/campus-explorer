"""The plans of the three halls round the lawn of Bloomfield's campus, and Talbott Hall, flat in
two levels behind a terrace; Clee Hall and Schweitzer Hall are built by halls.py.

Every place and height is from the 2023 scan and the 2020 aerial; Talbott Hall's brick is as in
looks.json. UNVERIFIED: its windows, doors and rails, which no photograph shows.
"""

import math

from collegehall import BLACK, MATS, STEP, TRIM, bar
from facade import Wall, bays_of
from library import LAWN, UNIT, flat
from looks import material
from shapely.geometry import Polygon
from shapely.ops import unary_union
from techcenter import STEEL

CLEE, TALBOTT, SCHWEITZER = "786595802", "786595801", "786595799"
IDS = {CLEE, TALBOTT, SCHWEITZER}
BRICK = material("brick", "#7d4c3d")
WHITE = ("concrete", "roof_d3d4ce", "#d3d4ce")
LOW = 38.6  # the foot of every wall


def rim(f, a, b, low, top):
    """The parapet on a wall from `a` to `b`: brick with a thin coping."""
    ring = [f.at(*a), f.at(*b)]
    bar(f.m, *ring, 0.17, low - 0.1, top - 0.12, BRICK, 0.05)
    bar(f.m, *ring, 0.23, top - 0.14, top, TRIM, 0.12)


class Frame:
    """Metres along (e) and across (n) a building from its corner `o`, turned by `turn` degrees."""

    def __init__(self, m, o, turn):
        a = math.radians(turn)
        self.m, self.o = m, o
        self.E, self.N = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))

    def at(self, e, n):
        return tuple(self.o[i] + self.E[i] * e + self.N[i] * n for i in (0, 1))

    def ring(self, pts):
        return Polygon([self.at(*p) for p in pts])

    def face(self, pts, mat, way=(0, 0, 1)):
        """A flat face, turned so that it looks along `way` (e, n, up)."""
        a, b, c = pts[:3]
        u, v = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
        look = (u[1] * v[2] - u[2] * v[1]) * way[0] + (u[2] * v[0] - u[0] * v[2]) * way[1]
        look += (u[0] * v[1] - u[1] * v[0]) * way[2]
        self.m.poly([(*self.at(e, n), z) for e, n, z in (pts if look > 0 else pts[::-1])], mat)

    def solid(self, e0, e1, n0, n1, z0, z1, mat, bottom=False):
        self.m.prism([self.at(*p) for p in flat(e0, e1, n0, n1)], z0, z1, mat, bottom)

    def walls(self, ring, levels, sills, top=None, bay=3.3, win=(1.3, 1.5), doors=(), skip=()):
        """Brick walls round `ring` (anticlockwise): a row of windows for each storey between
        `levels`, `sills` over its floor (None: no windows). `doors`: (wall, middle, half as wide,
        foot, head). `top`: the top of a parapet over the last level."""
        for i, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1], strict=True)):
            w = Wall(self.m, self.at(*a), self.at(*b), {**MATS, "wall": BRICK})
            middles = bays_of(w.len, bay)[0] if w.len > 2.4 and i not in skip else []
            with self.m.inferred():
                for z0, z1, sill in zip(levels, levels[1:], sills, strict=False):
                    here = [d for d in doors if d[0] == i and z0 <= d[3] < z1]
                    holes = []
                    if sill is not None:
                        foot = z0 + sill
                        head = min(foot + win[1], z1 - 0.3)
                        free = [
                            s
                            for s in middles
                            if all(abs(s - d[1]) > d[2] + win[0] / 2 + 0.2 for d in here)
                        ]
                        holes = [(s - win[0] / 2, s + win[0] / 2, foot, head) for s in free]
                    holes += [(s - h, s + h, foot, head) for _, s, h, foot, head in here]
                    w.row(z0, z1, sorted(holes), 2, 0.14, "sash")
            if top:
                rim(self, a, b, levels[-1], top)

    def flats(self, rects, z, mat):
        for r in rects:
            self.face([(*p, z) for p in flat(*r)], mat)


def clee(m=None):
    return Frame(m, (124.7, -155.36), -6.91)


def talbott(m=None):
    return Frame(m, (133.2, -190.9), 0.0)


def schweitzer(m=None):
    return Frame(m, (127.6, -224.4), 4.9)


def long_wing(m=None):
    return Frame(m, (120.4, -244.7), 24.5)


C_RING = [(-0.2, 10.4), (15.3, 10.4), (15.3, 0.1), (27.6, 0.1), (27.6, 22.1), (-0.2, 22.1)]
C_AREA = (20.6, 27.6, -1.6, 0.15)  # the sunken area before the south wall
T_RING = [(0, 0), (7.8, 0.2), (7.8, 1.3), (18.7, 1.2), (18.5, 24.3), (-0.6, 24.7), (-0.5, 17.6),
          (-2.2, 17.6), (-2.5, 6.7), (-0.1, 6.7)]  # fmt: skip
T_STEP = 8.8  # where the higher roof begins
T_TERRACE = (-6.4, -2.2, 7.0, 17.3)
# the planted banks beside the terrace: columns (e), then rows of n and the heights from the scan
T_BANKS = [
    ((-8, -5.8, -5, -4, -3, -0.5), [
        (17.3, 40.7, 41.1, 41.45, 41.8, 41.9, 41.95), (20, 40.68, 40.72, 41.15, 41.6, 41.9, 41.95),
        (22, 40.65, 40.72, 41.2, 41.5, 41.75, 41.92), (23.2, 40.65, 40.74, 41.15, 41.5, 41.5, 41.6),
        (24, 40.7, 41.0, 41.2, 41.25, 41.3, 41.15),
        (26, 40.6, 40.8, 40.8, 40.9, 40.8, 40.7)]),
    ((-8, -7, -6, -5, -3.5, -2), [
        (-1, 40.8, 40.8, 40.9, 40.9, 40.9, 40.7), (0, 40.8, 40.98, 41.12, 41.25, 41.3, 41.0),
        (2, 40.8, 41.02, 41.4, 41.62, 41.75, 41.75), (5, 40.8, 41.0, 41.48, 41.72, 41.85, 41.9),
        (7, 40.72, 40.95, 41.3, 41.68, 41.9, 41.98)]),
]  # fmt: skip
T_TREES = [(131.3, -172.1, 8.1, 3.3, 2, 41.9), (129.0, -185.3, 7.2, 3.3, 3, 41.7)]  # on the banks
T_RAMP = (11.0, 23.5, -0.4, 1.25)  # down to the basement, along the south wall
S_RING = [(0, 0), (28.4, 0), (28.4, 23.9), (15.5, 23.9), (15.5, 11.9), (0, 11.9)]
S_LINK = [(-5.2, 0.2), (0.05, 0.0), (0.05, 11.7), (-8.4, 13.0), (-9.0, 6.2), (-5.2, 5.9)]
S_STAIR = (-5.9, -2.3, -0.1, 3.8)
L_RING = [(0.1, 0.1), (10.9, 0.3), (10.9, 6.8), (9.1, 6.8), (9.1, 28.8), (0.1, 28.8)]
L_ANNEX = (-3.9, 0.15, 19.8, 28.6)


def ground_of(bank):
    across, rows = bank
    return flat(across[0], across[-1], rows[0][0], rows[-1][0])


def footprint():
    c, t, s, w = clee(), talbott(), schweitzer(), long_wing()
    parts = [c.ring(C_RING), c.ring(flat(*C_AREA)), t.ring(T_RING), t.ring(flat(*T_TERRACE)),
             t.ring(flat(T_TERRACE[0] - 1.68, T_TERRACE[0] + 0.05, *T_TERRACE[2:])),
             t.ring(flat(*T_RAMP)), s.ring(S_RING), s.ring(S_LINK), s.ring(flat(*S_STAIR)),
             w.ring(L_RING), w.ring(flat(*L_ANNEX))]  # fmt: skip
    return unary_union([*parts, *(t.ring(ground_of(b)).buffer(-0.25) for b in T_BANKS)]).buffer(0)


def well(f, area, z, slope=0.0):
    """A sunken floor beside a wall, with walls up to the ground on its other sides."""
    e0, e1, n0, n1 = area
    f.face([(e0, n0, z), (e1, n0, z + slope), (e1, n1, z + slope), (e0, n1, z)], STEP)
    return [((e0, n1), (e0, n0), (1, 0, 0), z, z), ((e0, n0), (e1, n0), (0, 1, 0), z, z + slope),
            ((e1, n0), (e1, n1), (-1, 0, 0), z + slope, z + slope)]  # fmt: skip


def sides(f, walls, ground):
    for a, b, way, za, zb in walls:
        ta, tb = (max(ground(*f.at(*a)), za) + 0.05, max(ground(*f.at(*b)), zb) + 0.05)
        f.face([(*a, za - 0.05), (*b, zb - 0.05), (*b, tb), (*a, ta)], TRIM, way)
        with f.m.inferred():
            count = max(1, round(math.dist(a, b) / 1.5))
            for k in range(count + 1):
                e, n = (a[i] + (b[i] - a[i]) * k / count for i in (0, 1))
                foot = ta + (tb - ta) * k / count
                f.solid(e - 0.03, e + 0.03, n - 0.03, n + 0.03, foot - 0.2, foot + 1.0, STEEL)
            bar(f.m, f.at(*a), f.at(*b), 0.03, max(ta, tb) + 0.95, max(ta, tb) + 1.02, STEEL)


def bank(f, across, rows, ground):
    """A planted slope from the walk up to the wall, as measured; its outer edges meet the lawn."""
    pts = []
    for n, *heights in rows:
        level = [ground(*f.at(e, n)) - 0.02 for e in across]
        out = n in (rows[0][0], rows[-1][0]) and not 6 < n < 18  # the other ends stand at the steps
        z = level if out else [level[0], *heights[1:]]
        pts.append([(e, n, h) for e, h in zip(across, z, strict=True)])
    for low, high in zip(pts, pts[1:], strict=False):
        for a, b, c, d in zip(low, low[1:], high[1:], high, strict=False):
            f.face([a, b, c], LAWN)
            f.face([a, c, d], LAWN)


def build_talbott(m, ground):
    f = talbott(m)
    f.walls(T_RING, (LOW, 42.0, 44.9, 47.82), (None, 0.7, 0.8), 48.05, 3.0, (2.1, 1.7),
            [(7, 3.2, 1.6, 42.02, 44.4), (7, 7.8, 1.6, 42.02, 44.4)])  # fmt: skip
    f.flats([(-2.3, T_STEP, 6.7, 17.6), (-0.3, T_STEP, 17.6, 24.5), (-0.1, T_STEP, 0.1, 6.7)],
            47.82, BLACK)  # fmt: skip
    high = [(T_STEP, 1.25), (18.7, 1.2), (18.5, 24.3), (T_STEP, 24.5)]
    m.prism([f.at(*p) for p in high], 47.7, 48.76, BRICK, top=False)
    f.face([(*p, 48.76) for p in high], BLACK)
    for a, b in zip(high, high[1:] + high[:1], strict=True):
        rim(f, a, b, 48.76, 48.98)
    for e0, e1, n0, n1, top in (
        (3.1, 5.6, 3.6, 5.6, 49.7), (3.1, 5.7, 18.9, 20.9, 49.7), (10.9, 13.4, 10.4, 13.2, 50.65),
        (7.6, 10.9, 12.0, 12.8, 49.7), (13.4, 15.0, 12.2, 13.2, 49.5), (7.4, 8.1, 2.4, 6.0, 49.0),
    ):  # fmt: skip
        f.solid(e0, e1, n0, n1, 47.8, top, UNIT)
    e0, e1, n0, n1 = T_TERRACE
    f.solid(e0, e1 + 0.05, n0, n1, LOW, 41.98, STEP)
    low = ground(*f.at(e0 - 2, (n0 + n1) / 2))
    count = 8
    for k in range(1, count):
        e = e0 - (k - 1) * 0.24
        f.solid(e - 0.25, e, n0, n1, LOW, 41.98 - k * (41.98 - low) / count, STEP)
    for b in T_BANKS:
        bank(f, *b, ground)
    foot = [(-2.0, n) for n in (6.7, 5, 2, 0)]  # south of the terrace the bank ends at a wall
    with m.inferred():  # its material is a guess
        for (e, a), (_, b), za, zb in zip(foot, foot[1:], (41.98, 41.9, 41.75), (41.9, 41.75, 41.0),
                                          strict=False):  # fmt: skip
            f.face([(e, a, LOW), (e, b, LOW), (e, b, zb), (e, a, za)], STEP, (1, 0, 0))
    sides(f, well(f, T_RAMP, 38.8, 1.0)[:2], ground)


def build(m, p):
    build_talbott(m, p.z)
    p.d["trees"] += T_TREES
