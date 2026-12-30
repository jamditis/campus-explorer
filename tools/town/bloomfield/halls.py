"""Clee Hall and Schweitzer Hall, twins on the lawn of Bloomfield's campus: an L of brick on a
light base, a slate mansard with a dormer over every window, and red doors in brick portals in the
court of the L.

Places and heights of the walls and roofs are from the 2023 scan. The windows, dormers, portals and
colours of the two court sides of Clee Hall are measured on a photograph (its camera fitted to the
corners in the scan), and Schweitzer Hall's portals and glass porch on another; both are on
https://inside.montclair.edu/campus-life-and-recreation/residence-life/residence-halls.
UNVERIFIED: the sides to the streets, which repeat the court's windows, the ramp's length, and
Schweitzer Hall's windows but those beside its porch.
"""

import math
from contextlib import nullcontext

import garden
import successcenter
from collegehall import STEP, TRIM
from facade import Wall
from letters import write
from library import flat
from looks import material
from quad import (
    C_AREA,
    C_RING,
    LOW,
    S_RING,
    clee,
    schweitzer,
    sides,
    well,
)
from shapely.geometry import Polygon
from shapely.ops import unary_union
from signs import plate
from techcenter import GLASS, STEEL

BRICK = material("brick", "#8d6451")
STUCCO = material("stucco", "#cbbfa8")
SOLDIER = material("brick", "#7d5546")  # the courses of upright bricks
TILE = material("brick", "#5a403a")  # the dark tiles over the doors
SLATE = ("shingle", "roof_4c524d", "#4c524d")
FLAT = ("shingle", "roof_6b706c", "#6b706c")
SAGE = ("plaster", "trim_a3a88d", "#a3a88d")  # the dormers' wood
SASH = ("plaster", "trim_e9e9e4", "#e9e9e4")
RED = ("metal", "trim_b01620", "#b01620")
DARKRED = ("metal", "trim_8a1119", "#8a1119")
PIPE = ("metal", "trim_8b8a80", "#8b8a80")
GUTTER = ("metal", "trim_55584f", "#55584f")
MATS = {"wall": BRICK, "trim": TRIM, "glass": GLASS, "base": STUCCO, "soldier": SOLDIER,
        "tile": TILE, "slate": SLATE, "sage": SAGE, "sash": SASH, "red": RED, "dark": DARKRED,
        "pipe": PIPE, "gutter": GUTTER, "step": STEP}  # fmt: skip
INSET = 0.45  # how far the mansard leans back
WIDE, HIGH = 1.02, 1.2  # a window
# heights over the eave: the windows' feet, the base's top, the windows over the portals, the lintel
FIRST, SECOND, BASE, BASEMENT, STAIR, LINTEL = -4.8, -2.1, -6.25, -7.5, -3.3, -4.75


def window(w, s, z, out=0.0, wide=WIDE, high=HIGH, depth=0.1, stone=True):
    """A white sash window of two by two panes, its middle at s; the wall leaves its hole."""
    s0, s1, z1, o = s - wide / 2, s + wide / 2, z + high, out - depth
    at, put = w.at, lambda mat, *p: w.m.poly(list(p), w.mats[mat])
    put("sash", at(s0, z, out), at(s0, z, o), at(s0, z1, o), at(s0, z1, out))
    put("sash", at(s1, z, o), at(s1, z, out), at(s1, z1, out), at(s1, z1, o))
    put("sash", at(s0, z1, o), at(s1, z1, o), at(s1, z1, out), at(s0, z1, out))
    w.flat(s0, s1, z, z1, "glass", o)
    o += 0.03
    for a, b, c, d in ((s0, s0 + 0.09, z, z1), (s1 - 0.09, s1, z, z1), (s0, s1, z, z + 0.08),
                       (s0, s1, z1 - 0.08, z1), (s0, s1, z + high / 2 - 0.04, z + high / 2 + 0.04),
                       (s - 0.02, s + 0.02, z, z1)):  # fmt: skip
        w.flat(a, b, c, d, "sash", o)
    if stone:
        w.slab(s0 - 0.05, s1 + 0.05, z - 0.13, z, out + 0.05, "trim")


def pierced(w, z0, z1, holes, mat):
    """The wall from z0 to z1 round `holes` (s0, s1, foot, head)."""
    s = 0.0
    for a, b, foot, head in sorted(holes):
        w.flat(s, a, z0, z1, mat)
        w.flat(a, b, z0, foot, mat)
        w.flat(a, b, head, z1, mat)
        s = b
    w.flat(s, w.len, z0, z1, mat)


def doors(w, s, foot, head, out, transom):
    """Two red leaves with nine panes over a crossed panel each, under a row of small panes."""
    half, top = 0.95, foot + 2.12
    w.flat(s - half, s + half, foot, head, "red", out)
    pane = out + 0.02
    if transom:
        for k in range(8):
            a = s - half + 0.1 + k * 0.2175
            w.flat(a, a + 0.17, top + 0.12, head - 0.12, "glass", pane)
    for side in (-1, 1):
        mid = s + side * 0.47
        for i in (-1, 0, 1):
            for j in range(3):
                z = foot + 1.05 + j * 0.31
                w.flat(mid + i * 0.23 - 0.1, mid + i * 0.23 + 0.1, z, z + 0.27, "glass", pane)
        for turn in (-1, 1):  # the cross
            a, b, z0, z1 = mid - 0.32 * turn, mid + 0.32 * turn, foot + 0.2, foot + 0.9
            d = 0.035 * turn
            ring = [w.at(a - d, z0, pane), w.at(a + d, z0, pane), w.at(b + d, z1, pane),
                    w.at(b - d, z1, pane)]  # fmt: skip
            w.m.poly(ring if turn > 0 else ring[::-1], w.mats["dark"])
        w.slab(s + side * 0.1 - 0.02, s + side * 0.1 + 0.02, foot + 0.8, foot + 1.2, out + 0.07,
               "sash", back=out)  # fmt: skip
    w.flat(s - 0.012, s + 0.012, foot, top, "dark", pane)


def portal(w, s, half, eave, ground, tall, name=None, transom=True):
    """Brick piers and a stone lintel before the wall, dark tiles over it; `tall`: up to the
    third floor, with the window of the stair in it and the hall's name on a stone."""
    out, sill = 0.45, ground + (0.12 if transom else 0.25)
    lintel = eave + LINTEL if transom else sill + 2.16
    top = eave - 0.32 if tall else lintel + 1.05
    for a, b in ((s - half, s - 0.96), (s + 0.96, s + half)):
        w.slab(a, b, LOW, lintel, out, "wall", under=False)
    w.slab(s - half - 0.04, s + half + 0.04, lintel, lintel + 0.25, out + 0.05, "trim")
    w.slab(s - half, s + half, lintel + 0.25, lintel + 0.75, out, "tile", under=False)
    if tall:
        z = eave + STAIR
        over = Wall(w.m, w.at(s - half, 0, out)[:2], w.at(s + half, 0, out)[:2], w.mats)
        hole = (half - WIDE / 2, half + WIDE / 2, z, z + HIGH)
        pierced(over, lintel + 0.75, top, [hole], "wall")
        window(over, half, z)
        for q, r in ((s - half, -1), (s + half, 1)):
            pts = [w.at(q, lintel + 0.75), w.at(q, lintel + 0.75, out), w.at(q, top, out),
                   w.at(q, top)]  # fmt: skip
            w.m.poly(pts if r < 0 else pts[::-1], BRICK)
        w.slab(s - 1.15, s + 1.15, lintel + 0.75, z - 0.13, out + 0.12, "trim", back=out)
        if name:
            for k, line in enumerate(reversed(name)):
                write(over, line, 0.13, half, lintel + 0.83 + k * 0.21, "gutter", 0.14)
    w.slab(s - half - 0.05, s + half + 0.05, top - 0.14 if tall else top - 0.2, top, out + 0.05,
           "trim")  # fmt: skip
    if not tall:
        w.slab(s - half, s + half, lintel + 0.75, top - 0.2, out, "tile", under=False)
    doors(w, s, sill, lintel, 0.04, transom)
    w.slab(s - 1.3, s + 1.3, LOW, sill, out + 0.45, "step", under=False)


def dormer(w, s, eave, top):
    """A window in sage wood on the mansard, a small moulding over it."""
    half, z0, z1 = 0.74, eave + 0.22, top - 0.06
    lean = lambda z: -INSET * (z - eave) / (top - eave)  # noqa: E731
    foot = z0 + 0.22
    high = min(1.28, z1 - 0.24 - foot)
    s0, s1 = s - WIDE / 2, s + WIDE / 2
    for a, b, c, d in ((s - half, s0, z0, z1), (s1, s + half, z0, z1), (s0, s1, z0, foot),
                       (s0, s1, foot + high, z1)):  # fmt: skip
        w.flat(a, b, c, d, "sage", 0.0)
    window(w, s, foot, high=high, depth=0.06, stone=False)
    for q, r in ((s - half, -1), (s + half, 1)):
        pts = [w.at(q, z0, lean(z0)), w.at(q, z0), w.at(q, z1), w.at(q, z1, lean(z1))]
        w.m.poly(pts if r < 0 else pts[::-1], SAGE)
    w.slab(s - half - 0.07, s + half + 0.07, z1 - 0.1, z1 + 0.02, 0.09, "sage", back=-INSET)
    w.slab(s - half - 0.03, s + half + 0.03, z0 - 0.06, z0, 0.05, "sage", back=lean(z0))


def side(f, a, b, eave, top, columns, base, portals=(), pipes=(), ends=(0.0, 0.0), gable=False,
         vents=()):  # fmt: skip
    """One wall from a to b. `columns`: the middles of its windows; `portals`: [(middle, half,
    tall, name, transom)]; `ends`: how far the mansard's upper edge is in from each end; `gable`: a
    plain brick end, up to the roof."""
    w = Wall(f.m, f.at(*a), f.at(*b), {**MATS, "base": base})
    ground = lambda s: f.z(*w.at(s, 0, 1.0)[:2])  # noqa: E731
    low = eave + BASE
    shut = lambda s, more: any(abs(s - q) < half + more for q, half, *_ in portals)  # noqa: E731
    free = [s for s in columns if not shut(s, WIDE / 2)]
    cut = lambda z, ss: [(s - WIDE / 2, s + WIDE / 2, z, z + HIGH) for s in ss]  # noqa: E731
    pierced(w, LOW, low, cut(eave + BASEMENT, free), "base")
    w.slab(0, w.len, low, low + 0.23, 0.015, "soldier", ends=False)
    over = [q for q, _, tall, *_ in portals if not tall]
    second = cut(eave + SECOND, free)
    pierced(w, low + 0.23, eave - 3.45, cut(eave + FIRST, free), "wall")
    pierced(w, eave - 3.45, eave - 0.24,
            second + cut(eave + STAIR, over), "wall")  # fmt: skip
    for z, ss in ((BASEMENT, free), (FIRST, free), (SECOND, free), (STAIR, over)):
        for s in ss:
            window(w, s, eave + z, stone=z != BASEMENT)
    w.flat(0, w.len, eave - 0.24, eave, "soldier")
    for s in vents:  # a panel of open brickwork over the stair's window
        w.flat(s - 0.47, s + 0.47, eave - 1.75, eave - 0.95, "soldier", 0.012)
    for s in pipes:
        w.slab(s - 0.055, s + 0.055, ground(s), eave - 0.05, 0.12, "pipe", under=False)
    for s, half, tall, name, transom in portals:
        portal(w, s, half, eave, ground(s), tall, name, transom)
    if gable:
        w.slab(0, w.len, eave, top, 0, "wall", back=-0.3, under=False)
        back = [
            w.at(w.len, eave, -0.3),
            w.at(0, eave, -0.3),
            w.at(0, top, -0.3),
            w.at(w.len, top, -0.3),
        ]
        f.m.poly(back, w.mats["wall"])
        w.slab(0, w.len, top - 0.02, top + 0.12, 0.05, "gutter", back=-0.3)
        return
    w.slab(-0.05, w.len + 0.05, eave - 0.03, eave + 0.12, 0.17, "gutter")
    e0, e1 = ends
    f.m.poly([w.at(0, eave + 0.1), w.at(w.len, eave + 0.1), w.at(w.len - e1, top, -INSET),
              w.at(e0, top, -INSET)], SLATE)  # fmt: skip
    for s in sorted([*columns, *(q for q, *_ in portals)]):
        if e0 + 0.5 < s < w.len - e1 - 0.5:
            dormer(w, s, eave, top)


def low_roof(f, e0, e1, ei, n0, n1, ni, z, ridge):
    """The low roof inside the mansard's upper edge: the outer corner at (e1, n0), the inner one
    at (ei, ni), gables at the ends e0 and n1."""
    d = math.copysign(INSET, ni - n0)
    e1, ei, n0, ni = e1 - INSET, ei + INSET, n0 + d, ni - d
    er, nr = (e1 + ei) / 2, (n0 + ni) / 2
    r = (er, nr, ridge)
    a, b, c, g = (e0, n0, z), (e1, n0, z), (ei, ni, z), (e0, ni, z)
    for pts in (
        [a, b, r, (e0, nr, ridge)],
        [g, (e0, nr, ridge), r, c],
        [b, (e1, n1, z), (er, n1, ridge), r],
        [c, r, (er, n1, ridge), (ei, n1, z)],
    ):
        f.face(pts, FLAT)
    f.face([a, g, (e0, nr, ridge)], BRICK, (-1, 0, 0))
    f.face([(ei, n1, z), (e1, n1, z), (er, n1, ridge)], BRICK, (0, math.copysign(1, n1 - n0), 0))


def roof_dormer(f, e0, e1, n0, n1, z0, z1, front):
    """A box out of the low roof with a window in the side `front`."""
    ring = flat(e0, e1, n0, n1)
    f.face([(*p, z1) for p in ring], FLAT)
    for i, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1], strict=True)):
        w = Wall(f.m, f.at(*a), f.at(*b), {**MATS, "wall": SLATE})
        hole = (w.len / 2 - WIDE / 2, w.len / 2 + WIDE / 2, z1 - 1.05, z1 - 0.2)
        with f.m.inferred():
            pierced(w, z0, z1, [hole] if i == front else [], "wall")
            if i == front:
                window(w, w.len / 2, hole[2], high=0.85, stone=False)


def spread(length, near=2.0, step=3.2):
    """Middles of windows along a side that no photograph shows, about as far apart as in the
    court."""
    n = max(1, round((length - 2 * near) / step))
    return [near + (length - 2 * near) * k / n for k in range(n + 1)]


def around(f, ring, eave, top, base, spec, skip=()):
    """All sides of a hall. `spec`: what is known of a side by its number; `sure` says that a
    photograph shows it."""
    n = len(ring)
    gables = {i for i, s in spec.items() if s.get("gable")}
    for i, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1], strict=True)):
        if i in skip:
            continue
        about = dict(spec.get(i, {}))
        sure = about.pop("sure", False)
        columns = about.pop("columns", None) or spread(math.dist(a, b))
        # the mansard is mitred at an outer corner (in) and at the court's (out), square at a gable
        ends = []
        for corner, other in ((i, (i - 1) % n), ((i + 1) % n, (i + 1) % n)):
            p, q, r = ring[corner - 1], ring[corner], ring[(corner + 1) % n]
            turn = (q[0] - p[0]) * (r[1] - q[1]) - (q[1] - p[1]) * (r[0] - q[0])
            ends.append(0.0 if other in gables else math.copysign(INSET, turn))
        with nullcontext() if sure else f.m.inferred():
            side(f, a, b, eave, top, columns, base, ends=ends, **about)


# Clee Hall's court on the photograph: (e, n, radius, height) of its bushes, and its seats
C_BUSHES = [(0.4, 9.1, 0.95, 1.6), (2.9, 9.6, 0.36, 0.72), (3.9, 9.6, 0.36, 0.72),
            (4.9, 9.6, 0.36, 0.72), (11.7, 9.6, 0.55, 0.9), (14.4, 9.5, 0.6, 1.3),
            (14.6, 8.1, 0.65, 1.3), (14.7, 7.0, 0.55, 1.1), (14.6, 3.1, 0.45, 0.9),
            (14.4, 1.1, 0.9, 1.7)]  # fmt: skip
C_BENCHES = [((9.5, 1.5), (11.4, 1.6)), ((11.9, 1.9), (13.4, 1.8)), ((7.6, -1.6), (9.6, -2.0))]
C_BEDS = [[(-0.2, 8.0), (4.0, 7.7), (7.3, 9.0), (7.3, 10.38), (-0.2, 10.38)],
          [(13.6, 0.3), (15.28, 0.3), (15.28, 3.5), (14.2, 3.2)]]  # fmt: skip
# along the sides that no photograph shows: (e, n)
C_MORE = [(e, 23.0) for e in (2, 4, 9, 11, 16, 18, 23, 25)] + [(28.4, n) for n in (3, 6, 14, 17)]
S_MORE = [(29.2, n) for n in (3, 5, 11, 13, 18, 20)]
C_EAVE, C_TOP = 47.8, 50.2
C_SPEC = {
    0: {"sure": True, "columns": [2.07, 5.68, 12.2, 14.6], "pipes": (0.64,),
        "portals": [(9.17, 1.67, True, ("LESTER H. CLEE", "HALL"), True)]},
    1: {"sure": True, "columns": [0.73, 2.6, 8.4], "pipes": (9.8,), "vents": (5.15,),
        "portals": [(5.17, 1.49, False, None, True)]},
    2: {"columns": [6.4, 10.2], "gable": True},
    5: {"columns": [3.2, 8.5], "gable": True},
}  # fmt: skip
S_EAVE, S_TOP = 48.25, 50.65
S_SPEC = {
    2: {"columns": [2.9, 9.9], "gable": True},
    3: {"columns": [2.0, 5.2, 8.0, 10.65], "pipes": (0.6,)},
    4: {"columns": [1.2, 6.6, 13.4], "pipes": (15.0,), "vents": (3.5, 9.63),
        "portals": [(3.5, 1.5, False, None, False), (9.63, 1.5, False, None, False)]},
    5: {"gable": True},
}  # fmt: skip
PORCH = (10.7, 13.3, 11.9, 13.9)  # Schweitzer Hall's glass porch, on the aerial too
RAMP = (7.4, 10.7, 12.95, 14.1)  # up to it, between brick walls


def plaza():
    """The paving of the two courts: from the photograph (Clee Hall) and the aerial."""
    c = [(4.2, 6.2), (4.5, 1.5), (4.9, -1.8), (5.1, -4.4), (7.6, -4.7), (7.7, -0.4), (9.1, -0.3),
         (13.6, 0.9), (14.9, 3.7), (14.9, 6.6), (13.8, 8.8), (10.9, 9.7), (7.2, 9.7), (4.0, 7.5),
         (-1.8, 7.7), (-1.8, 6.4)]  # fmt: skip
    s = [(-3.0, 15.4), (3.5, 14.8), (3.7, 12.8), (15.0, 12.8), (15.0, 15.0), (13.4, 20.4),
         (9.4, 20.4), (8.6, 17.0), (3.6, 16.6), (-3.0, 17.0)]  # fmt: skip
    courts = [Polygon([f.at(*p) for p in q]) for f, q in ((clee(), c), (schweitzer(), s))]
    courts += [schweitzer().ring(q) for q in S_WALKS]
    return unary_union([*courts, successcenter.paving()])


def build_clee(m, ground):
    f = clee(m)
    f.z = ground
    around(f, C_RING, C_EAVE, C_TOP, STUCCO, C_SPEC)
    low_roof(f, -0.2, 27.6, 15.3, 22.1, 0.1, 10.4, C_TOP, 52.1)
    for e in (8.05, 14.9):
        roof_dormer(f, e - 0.8, e + 0.8, 17.2, 21.0, 50.0, 51.75, 2)
    for n in (9.3, 13.0):
        roof_dormer(f, 22.6, 26.3, n - 0.85, n + 0.85, 50.0, 51.7, 1)
    sides(f, well(f, C_AREA, 39.2, 0.4), ground)
    # steps up to the door in the south end
    low = ground(*f.at(17.9, -1.6))
    for k in range(4):
        f.solid(16.6, 19.2, -0.9 - 0.3 * k, 0.15 if k == 0 else -0.6 - 0.3 * k, LOW,
                41.0 - k * (41.0 - low) / 4, STEP)  # fmt: skip
    with m.inferred():
        doors(Wall(m, f.at(16.9, 0.08), f.at(18.9, 0.08), MATS), 1.0, 41.02, 43.2, 0.0, False)


def court(m, ground):
    """The bushes, benches, table and bin of Clee Hall's court."""
    f = clee(m)
    z = lambda e, n: ground(*f.at(e, n))  # noqa: E731
    for ring in C_BEDS:
        garden.bed(m, [f.at(*p) for p in ring], ground)
    for e, n, r, high in C_BUSHES:
        garden.bush(m, f.at(e, n), z(e, n), r, high)
    for a, b in C_BENCHES:
        garden.bench(m, f.at(*a), f.at(*b), z(*a), garden.RED)
    garden.bench(m, f.at(11.2, 8.7), f.at(13.0, 8.7), z(12, 8.7), garden.GREY, 1)
    garden.table(
        m, f.at(9.1, 4.0), garden.along(f.at(8.2, 4.7), f.at(9.9, 3.1)), z(9, 4), garden.BLUE
    )
    garden.bin_(m, f.at(10.5, 8.6), z(10.5, 8.6))


# Schweitzer Hall's court on the university's photograph of June 2023: beds of bark under the oaks
S_BEDS = [[(0.2, 17.3), (3.6, 17.0), (8.2, 17.6), (9.0, 20.6), (6.5, 24.6), (0.6, 25.4),
           (-2.2, 22.4), (-1.6, 18.6)],
          [(10.7, 20.8), (13.6, 20.8), (13.2, 24.4), (10.7, 24.8)]]  # fmt: skip
S_WALKS = [[(8.2, 17.0), (10.6, 18.0), (10.6, 28.0), (8.4, 28.0), (9.05, 20.6)],
           [(-3.2, 14.9), (0.2, 17.2), (-1.65, 18.6), (-2.25, 22.4), (-1.2, 28.0), (-3.2, 28.0),
            (-4.3, 22.4), (-3.6, 18.0)]]  # fmt: skip
S_BENCHES = [((8.7, 19.5), (10.2, 19.3)), ((6.9, 18.2), (8.2, 18.0)), ((3.9, 15.0), (5.2, 14.9))]
BROWN = ("wood", "trim_54392f", "#54392f")


def round_table(m, c, z, mat):
    """A round table of steel mesh with three bent seats."""
    ring = lambda r, a, b, n=20: [(c[0] + r * math.cos(a + (b - a) * k / n),  # noqa: E731
                                   c[1] + r * math.sin(a + (b - a) * k / n))
                                  for k in range(n + 1)]  # fmt: skip
    m.prism(ring(0.6, 0, 2 * math.pi)[:-1], z + 0.71, z + 0.76, mat, True)
    for k in range(3):
        t = 2 * math.pi * k / 3
        seat = ring(1.15, t - 0.5, t + 0.5, 8) + ring(0.85, t - 0.5, t + 0.5, 8)[::-1]
        m.prism(seat, z + 0.42, z + 0.46, mat, True)
        u = (math.cos(t), math.sin(t))
        for r, high in ((0.3, 0.71), (1.0, 0.42)):
            foot = (c[0] + u[0] * r, c[1] + u[1] * r)
            m.box(foot, u, (0.025, 0.025), z - 0.1, z + high, garden.IRON)
        m.box((c[0] + u[0] * 0.65, c[1] + u[1] * 0.65), u, (0.38, 0.02), z + 0.04, z + 0.08,
              garden.IRON, True)  # fmt: skip


def dining_court(m, ground):
    """The beds, tables and seats of Schweitzer Hall's court."""
    f = schweitzer(m)
    z = lambda e, n: ground(*f.at(e, n))  # noqa: E731
    for ring in S_BEDS:
        garden.bed(m, [f.at(*p) for p in ring], ground)
    round_table(m, f.at(3.0, 23.6), z(3.0, 23.6) + 0.03, garden.GREEN)
    along = garden.along(f.at(0, 0), f.at(1.0, -0.75))
    garden.table(m, f.at(5.2, 20.9), along, z(5.2, 20.9) + 0.03, garden.BLUE)
    for e, n in ((8.6, 16.4), (6.6, 15.7)):
        garden.table(m, f.at(e, n), f.E, z(e, n), BROWN)
    for a, b in S_BENCHES:
        garden.bench(m, f.at(*a), f.at(*b), z(*a), garden.RED)
    garden.bench(m, f.at(6.6, 14.2), f.at(4.9, 14.2), z(5, 14.2), garden.RED, -1)
    garden.bin_(m, f.at(4.4, 14.3), z(4.4, 14.3))
    for e, n, r, high in ((13.9, 17.4, 0.75, 1.5), (14.0, 18.9, 0.5, 0.7), (14.4, 22.8, 0.35, 0.4),
                          (2.4, 12.6, 0.35, 0.35), (0.9, 12.6, 0.35, 0.35)):  # fmt: skip
        garden.bush(m, f.at(e, n), z(e, n), r, high)


def more(f, places, ground):
    with f.m.inferred():
        for e, n in places:
            garden.bush(f.m, f.at(e, n), ground(*f.at(e, n)), 0.45, 0.85)


def porch(f, ground):
    """The glass porch before the second door and the ramp up to it, between low brick walls."""
    e0, e1, n0, n1 = PORCH
    floor, top = ground(*f.at(e0, n1)) + 0.3, S_EAVE + LINTEL + 0.15
    f.solid(e0, e1, n0, n1, LOW, floor, STEP)
    f.solid(e0 - 0.06, e1 + 0.06, n0, n1 + 0.06, top - 0.42, top, SASH, True)
    for a, b, doors_ in (((e0, n1), (e0, n0), True), ((e1, n1), (e0, n1), False),
                         ((e1, n0), (e1, n1), False)):  # fmt: skip
        w = Wall(f.m, f.at(*a), f.at(*b), {**MATS, "wall": BRICK})
        w.flat(0, w.len, floor, top - 0.4, "glass", -0.05)
        cuts = [0.04, 0.98, w.len - 0.04] if doors_ else [0.04, w.len / 2, w.len - 0.04]
        for s in cuts:
            w.slab(s - 0.045, s + 0.045, floor, top - 0.4, 0.02, "sash", back=-0.06, under=False)
        w.flat(0, w.len, floor + 1.25, floor + 1.33, "sash", 0.0)
        w.slab(0.98 if doors_ else 0, w.len, floor, floor + 0.55, 0.03, "wall", under=False)
    a0, a1, b0, b1 = RAMP
    low = ground(*f.at(a0, (b0 + b1) / 2)) + 0.03
    with f.m.inferred():
        f.face([(a0, b0, low), (a1, b0, floor), (a1, b1, floor), (a0, b1, low)], STEP)
        for n in (b0, b1):
            for k in range(3):
                p, q = a0 + (a1 - a0) * k / 3, a0 + (a1 - a0) * (k + 1) / 3
                z = low + (floor - low) * (k + 1) / 3 + 0.5
                f.solid(p, q, n - 0.15, n + 0.15, LOW, z, BRICK)
                f.solid(p, q, n - 0.19, n + 0.19, z, z + 0.08, TRIM)
            f.solid(a0 - 0.3, a0 + 0.3, n - 0.3, n + 0.3, LOW, low + 1.0, BRICK)
            f.solid(a0 - 0.35, a0 + 0.35, n - 0.35, n + 0.35, low + 1.0, low + 1.12, TRIM)


def build_schweitzer(m, ground):
    f = schweitzer(m)
    f.z = ground
    around(f, S_RING, S_EAVE, S_TOP, SOLDIER, S_SPEC)
    low_roof(f, 0.0, 28.4, 15.5, 0.0, 23.9, 11.9, S_TOP, 52.33)
    porch(f, ground)
    over = Wall(m, f.at(PORCH[1], PORCH[3] + 0.06), f.at(PORCH[0], PORCH[3] + 0.06), MATS)
    write(over, "DINING HALL", 0.17, 1.3, S_EAVE + LINTEL - 0.14, "gutter", 0.02)
    plate(Wall(m, f.at(*S_RING[3]), f.at(*S_RING[4]), MATS), 1.35, 43.35, ("SCHWEITZER HALL",),
          1.35, 0.45, 0.08)  # fmt: skip
    successcenter.build(m, ground)
    # the door in the north gable, under a flat canopy
    low = ground(*f.at(22.0, 25.6))
    with m.inferred():
        f.solid(20.4, 23.5, 23.8, 25.3, 43.4, 43.65, TRIM, True)
        for e in (20.55, 23.35):
            f.solid(e - 0.06, e + 0.06, 25.1, 25.22, low - 0.3, 43.45, STEEL)
        f.solid(20.7, 23.2, 23.8, 25.0, LOW, 40.9, STEP)
        w = Wall(m, f.at(23.0, 23.94), f.at(20.9, 23.94), MATS)
        doors(w, 1.05, 40.92, 43.1, 0.0, False)
        for k in range(1, 5):
            f.solid(
                20.7, 23.2, 24.7 + 0.3 * k, 25.0 + 0.3 * k, LOW, 40.9 - k * (40.9 - low) / 5, STEP
            )


def build(m, p):
    build_clee(m, p.z)
    build_schweitzer(m, p.z)
    court(m, p.z)
    dining_court(m, p.z)
    more(clee(m), C_MORE, p.z)
    more(schweitzer(m), S_MORE, p.z)
    with m.inferred():
        successcenter.around(m, p.z)
