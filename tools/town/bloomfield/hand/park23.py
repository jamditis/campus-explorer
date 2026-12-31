"""23 Park Place, the college's largest house: two old houses of grey stone with a long link of navy
boards between them, a stone wing behind, and the court of 2021 with its lift of glass.

The outlines and roofs are the plan's (2023 scan). The side to the street and the court are measured
on the photographs of the architects (Ives Architecture Studio) and of the university's residence
halls (8 November 2023), with the scan's lengths as their scale. The tan boards beside the stone of
the north house were seen in the street in October 2026; that they are on its north side is a guess.
UNVERIFIED: the south, north and
back sides, and what stands behind the north house.
"""

import math
import random

import firstbaptist
import garden
from houseparts import cased, gabled, rod, wall
from letters import write
from quad import Frame
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
from shapes import cdt
from techcenter import GLASS

ID = "1288467568"
WHITE = ("plaster", "trim_eeede8", "#eeede8")
BLACK = ("metal", "trim_24272a", "#24272a")
STEEL = ("metal", "trim_a9adb0", "#a9adb0")
DOOR = ("wood", "trim_7a2723", "#7a2723")
SLAB = ("concrete", "trim_b9b1a2", "#b9b1a2")
ROOF = ("shingle", "roof_55565a", "#55565a")
FLAT = ("concrete", "roof_8f9092", "#8f9092")
CHIMNEY = ("brick", "wall_brick_7d4c3d", "#7d4c3d")
PANEL = ("plaster", "wall_panel_69717a", "#69717a")
STONES = [("stone", f"wall_fieldstone_{c}", f"#{c}") for c in ("7f7d7c", "979390", "b0aba4")]
MATS = {"wall": PANEL, "case": WHITE, "sash": WHITE, "glass": GLASS, "trim": WHITE, "door": DOOR,
        "grey": ("plaster", "wall_stucco_a2afb9", "#a2afb9"), "ink": BLACK,
        "white": ("plaster", "wall_stucco_d9d6d0", "#d9d6d0"),
        "pale": ("siding", "wall_siding_e4e3df", "#e4e3df"),
        "tan": ("siding", "wall_siding_b8a483", "#b8a483"),
        "shingle": ("shingle", "roof_44454a", "#44454a"),
        "mortar": ("stone", "wall_fieldstone_c6c1b8", "#c6c1b8")}  # fmt: skip
LOW, BAND, EAVE, FLOOR = 39.3, 44.1, 47.65, 41.55
BAY = [(11.2, 9.8), (12.2, 10.55), (12.2, 12.35), (11.2, 13.1)]
LANDING = (11.1, 12.9, 16.9, 23.7)
STEPS, RAMP = (17.0, 21.7), (12.85, 24.0, 21.95, 23.6)


def frame(m=None):
    return Frame(m, (85.4, -49.54), -4.6995)


def rect(f, e0, e1, n0, n1):
    return f.ring([(e0, n0), (e1, n0), (e1, n1), (e0, n1)])


def footprint():
    f = frame()
    parts = [(0.3, 12.7, 0.3, 9.2), (12.6, 18.7, 2.8, 9.7), (12.6, 17.5, 0.3, 2.9),
             (0.8, 11.2, 9.1, 28.0), (0.3, 14.9, 27.8, 37.0), (0.3, 10.6, 36.9, 39.5),
             (10.5, 19.5, 34.9, 40.0), (14.8, 24.7, 25.3, 35.1), (19.4, 24.7, 35.0, 37.4),
             (11.1, 12.7, 23.5, 25.8), (12.7, 14.9, 25.6, 30.3),
             LANDING, RAMP, (12.8, 14.6, *STEPS), (-1.5, 0.4, 33.4, 39.5),
             (-2.3, 0.4, 31.5, 33.3)]  # fmt: skip
    return unary_union([f.ring(BAY), *(rect(f, *q) for q in parts)]).buffer(0)


def plaza():
    """The court of concrete, and the walk from the street."""
    f = frame()
    return unary_union([rect(f, 12.0, 25.6, 16.0, 23.6), rect(f, -8.5, -2.25, 31.6, 33.2)])


def green():
    """The grass verge at the kerb of Park Place (UNVERIFIED: its width)."""
    a, b = (75.3, -21.0), (73.0, -46.0)
    return Polygon([a, b, (b[0] + 1.5, b[1] - 0.1), (a[0] + 1.5, a[1] - 0.1)])


def ashlar(w, shape):
    """Squared stones of three greys with pale joints, in courses that a high stone now and then
    breaks."""
    dice = random.Random(round(w.len * 100) + round(shape.area * 100))
    for t in cdt(shape):
        w.m.poly([w.at(*p) for p in t], w.mats["mortar"])
    s0, z0, s1, z1 = shape.bounds
    marks = sorted({round(z, 3) for r in (shape.exterior, *shape.interiors) for _, z in r.coords})
    levels = [z0]
    for z in [*marks[1:], z1]:  # the courses end where a window does
        while z - levels[-1] > 0.5:
            levels.append(levels[-1] + dice.uniform(0.2, 0.36))
        if z - levels[-1] > 0.05:
            levels.append(z)
    gap, long = 0.014, 1.5 if w.m.guess else 1.0  # longer where no photograph shows them
    for a, b in zip(levels, levels[1:], strict=False):
        s = s0 - dice.uniform(0, 0.4)
        while s < s1:
            wide = dice.uniform(0.28, 0.85) * long
            cut = [(a, b)]
            if b - a > 0.24 and dice.random() < 0.45 / long**3:
                mid = a + (b - a) * dice.uniform(0.4, 0.6)
                cut = [(a, mid), (mid, b)]
            for low, high in cut:
                stone = box(max(s0, s) + gap, low + gap, min(s1, s + wide) - gap, high - gap)
                mat = STONES[dice.choice((0, 0, 1, 1, 1, 2))]
                if not stone.is_valid or stone.bounds[2] - stone.bounds[0] < 0.05:
                    continue
                if not shape.contains(stone):
                    stone = stone.intersection(shape)
                for part in getattr(stone, "geoms", [stone]):
                    if part.geom_type == "Polygon" and part.area > 0.004:
                        ring = list(part.exterior.coords)[:-1]
                        flip = ring if part.exterior.is_ccw else ring[::-1]
                        w.m.poly([w.at(x, z, 0.018) for x, z in flip], mat)
            s += wide


def face(f, a, b, fields, windows=(), top=None):
    """A wall from a to b: `fields` [(z0, z1, material or "stone")], `windows` [(middle, width,
    foot, head, panes, pair)], `top`: the points of a gable over it [(s, z)]."""
    w = wall(f, a, b, MATS)
    holes = [box(s - q / 2, z0, s + q / 2, z1) for s, q, z0, z1, *_ in windows]
    for z0, z1, mat in fields:
        shape = box(0, z0, w.len, z1)
        if top and z1 == fields[-1][1]:
            shape = unary_union([shape, Polygon([(0, z1), (w.len, z1), *top])])
        shape = shape.difference(unary_union(holes)) if holes else shape
        for part in getattr(shape, "geoms", [shape]):
            if mat == "stone":
                ashlar(w, part)
            else:
                for t in cdt(part):
                    w.m.poly([w.at(*p) for p in t], w.mats[mat])
    for s, q, z0, z1, panes, pair in windows:
        cased(w, (s - q / 2, s + q / 2, z0, z1), panes, pair, 0.1)
    return w


def one(s, wide, z0, z1):
    return (s, wide, z0, z1, (1, 2), False)


def two(s, wide, z0, z1):
    return (s, wide, z0, z1, (1, 2), True)


def many(s, wide, z0, z1, lights):
    return (s, wide, z0, z1, (lights, 2), False)


def lid(f, area, z, out=0.12, thick=0.22):
    """A flat roof with a white edge."""
    e0, e1, n0, n1 = area
    f.solid(e0 - out, e1 + out, n0 - out, n1 + out, z - thick, z, WHITE, True)
    f.face([(e0, n0, z + 0.01), (e1, n0, z + 0.01), (e1, n1, z + 0.01), (e0, n1, z + 0.01)], FLAT)


def spout(f, e, n, z0, z1):
    f.solid(e - 0.05, e + 0.05, n - 0.05, n + 0.05, z0, z1, WHITE)


def building(m, ground):
    f = frame(m)
    south(f)
    link(f)
    north(f)
    wing(f)
    court(f, ground)


def build(m, p):
    building(m, p.z)
    f = frame(m)
    with m.inferred():
        firstbaptist.turf(m, p.z, green(), ("grass", "city_lawn", "#4b5d2c"))
    here = footprint().buffer(0.6)
    p.d["trees"] = [t for t in p.d["trees"] if not here.contains(Point(t[:2]))]
    p.d["trees"].append([*f.at(-5.0, 24.0), 8.5, 3.4, p.d["kinds"].index("RedMaple")])
    garden.hedge(m, f.at(-0.75, 0.2), f.at(-0.75, 9.6), p.z, 1.0, 1.05)
    for k in range(9):  # dense shrubs along the whole wing, cones between the round ones
        spot = f.at(0.0, 10.9 + 2.1 * k)
        garden.cypress(m, spot, p.z(*spot), 0.6, 2.0 + 0.3 * (k % 3), garden.BODY, 10, 9)
    for at, r, high in ((10.0, 0.8, 1.2), (12.0, 0.8, 1.15), (14.1, 0.85, 1.25), (16.2, 0.8, 1.1),
                        (18.3, 0.85, 1.35), (20.4, 0.8, 1.15), (22.5, 0.8, 1.2), (24.6, 0.8, 1.1),
                        (26.7, 0.75, 1.0), (28.6, 0.7, 0.8), (30.2, 0.6, 0.7)):  # fmt: skip
        spot = f.at(-0.35 if at > 27.5 else -0.1, at)
        garden.bush(m, spot, p.z(*spot), r, high)


def south(f):
    m = f.m
    e0, e1, n0, n1 = 0.3, 12.7, 0.3, 9.2
    up, low = (45.15, 47.1), (41.7, 43.6)
    w = face(f, (e0, n1), (e0, n0), [(LOW, BAND, "stone"), (BAND, EAVE, "stone")],
             [one(n1 - n, 1.25, *up) for n in (2.25, 4.75, 7.2)] + [one(1.0, 1.0, 42.0, 43.7)]
             + [one(n1 - n, 1.25, *low) for n in (2.25, 4.75)])  # fmt: skip
    w.slab(0, w.len, BAND - 0.08, BAND + 0.06, 0.05, "case")
    both = [(LOW, BAND, "grey"), (BAND, EAVE, "wall")]
    peak = lambda a, b: [((b - a) / 2, 52.1)]  # noqa: E731
    with m.inferred():
        rows = [one(s, 1.0, *up) for s in (1.8, 4.6, 7.8, 10.6)]
        rows += [one(s, 1.0, *low) for s in (1.8, 4.6, 7.8, 10.6)] + [two(6.2, 1.9, 48.6, 50.1)]
        face(f, (e0, n0), (e1, n0), both, rows, peak(e0, e1))
        face(f, (e1, n0), (e1, n1), both)
        # the wing to the east, and the low room in its corner
        a, b, c, d = 12.7, 18.7, 2.8, 9.7
        boards = [(LOW, 40.95, "grey"), (40.95, 46.0, "wall")]
        rows = [one(s, 0.95, z, z + 1.45) for s in (1.7, 4.3) for z in (41.8, 44.4)]
        face(f, (a, c), (b, c), boards, rows)
        face(f, (b, d), (a, d), boards, rows)
        face(f, (a, d), (a, n1), boards)
        gable = [(s, 0.95, z, z + 1.45, (1, 2), False) for s in (1.9, 5.0) for z in (41.8, 44.4)]
        face(f, (b, c), (b, d), boards, gable, [((d - c) / 2, 48.2)])
        gabled(f, (a - 0.6, b, c, d), 0.35, 46.0, 48.3, ROOF, WHITE, "e", 0.18, 0.35)
        face(f, (a, 0.3), (17.5, 0.3), [(LOW, 44.6, "wall")], [two(2.4, 1.8, 41.9, 43.4)])
        face(f, (17.5, 0.3), (17.5, 2.8), [(LOW, 44.6, "wall")])
        lid(f, (a, 17.5, 0.3, 2.8), 44.78)
    face(f, (e1, n1), (e0, n1), both, (), peak(e0, e1))
    gabled(f, (e0, e1, n0, n1), 0.5, EAVE, 52.2, ROOF, WHITE, "n", 0.2, 0.55)
    # the dormer to the street with its brackets
    a, b, front, foot, head, top = 2.2, 6.8, 1.0, 48.0, 49.75, 51.25
    face(f, (front, b), (front, a), [(foot, head, "wall")], [two(2.3, 1.75, 48.5, 49.95)],
         [(2.3, top - 0.1)])  # fmt: skip
    for q, r in (((5.4, b), (front, b)), ((front, a), (5.4, a))):
        face(f, q, r, [(foot, head, "wall")])
    gabled(f, (front, 5.4, a, b), 0.5, head, top, ROOF, WHITE, "e", 0.2, 0.6)
    for n in (a + 0.15, (a + b) / 2, b - 0.15):
        z = head + (top - head) * (1 - abs(n - (a + b) / 2) / ((b - a) / 2)) - 0.42
        f.solid(front - 0.5, front, n - 0.07, n + 0.07, z, z + 0.18, WHITE, True)
    f.solid(2.6, 3.2, 0.9, 1.5, 48.9, 50.9, CHIMNEY)
    f.solid(8.6, 9.3, -0.1, 0.6, 49.6, 52.6, CHIMNEY)
    spout(f, e0 - 0.09, n0 + 0.1, 40.3, EAVE - 0.2)
    spout(f, 0.7, n1 + 0.3, 40.3, EAVE - 0.2)


def link(f):
    m = f.m
    a, b, e0, e1 = 9.2, 27.8, 0.8, 11.2
    up, low = (45.15, 46.95), (41.7, 43.4)
    s = lambda n: b - n  # noqa: E731
    w = face(f, (e0, b), (e0, a), [(LOW, BAND, "grey"), (BAND, EAVE, "wall")], [
        one(s(10.5), 1.15, *up), two(s(13.2), 1.9, *up), two(s(16.8), 1.8, *up),
        (s(20.9), 2.7, *up, (3, 1), False), (s(25.0), 2.6, *up, (3, 1), False),
        one(s(10.9), 1.3, *low), one(s(13.2), 1.25, *low), one(s(16.85), 1.1, *low),
        (s(20.9), 2.7, *low, (3, 1), False), (s(25.0), 2.6, *low, (3, 1), False),
    ])  # fmt: skip
    w.slab(0, w.len, BAND - 0.08, BAND + 0.06, 0.05, "case")
    gabled(f, (e0, e1, a, b), 0.45, EAVE, 50.4, ROOF, WHITE, "n", 0.18, 0.0)
    # the side to the court: boards with a bay, the white box, the entrance
    mid = (LOW, 41.0, "grey"), (41.0, EAVE, "wall")
    face(f, (e1, a), (e1, 16.5), mid, [one(n - a, 0.85, 45.2, 46.9) for n in (10.4, 12.2, 14.6)]
         + [one(14.6 - a, 0.9, 41.9, 43.6)])  # fmt: skip
    for q, r in zip(BAY, BAY[1:], strict=False):
        d = math.dist(q, r)
        face(f, q, r, [(LOW, 41.0, "grey"), (41.0, 44.1, "wall")],
             [one(d / 2, 0.95 if d > 1.5 else 0.8, 41.85, 43.75)])  # fmt: skip
    eave = [(e1, 9.4), (12.45, 10.35), (12.45, 12.55), (e1, 13.5)]
    for q, r in zip(eave, eave[1:], strict=False):
        way = (r[1] - q[1], q[0] - r[0], 0.8)
        f.face([(*q, 44.2), (*r, 44.2), (e1, 12.3, 45.0), (e1, 10.6, 45.0)], ROOF, way)
        f.face([(*q, 44.0), (*r, 44.0), (*r, 44.2), (*q, 44.2)], WHITE, (*way[:2], 0))
    f.face([(*q, 44.0) for q in eave], WHITE, (0, 0, -1))
    white = [(LOW, 50.7, "white")]
    face(f, (e1 + 0.02, 16.5), (e1 + 0.02, 20.0), white)
    for q, r in (((e1 - 0.1, 16.5), (e1 + 0.02, 16.5)), ((e1 + 0.02, 20.0), (e1 - 0.1, 20.0))):
        face(f, q, r, [(LOW, EAVE, "white")])  # it stands 2 cm before the walls beside it
    face(f, (e1 + 0.02, 20.0), (8.0, 20.0), [(EAVE, 50.7, "white")])
    face(f, (8.0, 20.0), (8.0, 16.5), [(EAVE, 50.7, "white")])
    face(f, (8.0, 16.5), (e1 + 0.02, 16.5), [(EAVE, 50.7, "white")])
    lid(f, (8.0, e1, 16.5, 20.0), 50.9, 0.06)
    w = face(f, (e1, 20.0), (e1, 23.6), [(LOW, EAVE, "white")], [
        two(1.5, 1.95, 45.8, 47.45), (1.6, 2.1, FLOOR + 0.02, 43.75, (2, 1), False)])  # fmt: skip
    door = 1.6
    for z0, z1, a_, b_ in ((FLOOR, 43.85, -1.16, -0.98), (FLOOR, 43.85, 0.98, 1.16),
                           (43.65, 43.85, -1.16, 1.16), (FLOOR, 43.7, -0.1, 0.1),
                           (FLOOR, FLOOR + 0.22, -1.0, 1.0)):  # fmt: skip
        w.slab(door + a_, door + b_, z0, z1, 0.09, "ink", under=False)
    # the canopy on its rods, with the number
    f.solid(e1, 12.55, 16.7, 23.6, 44.38, 44.62, BLACK, True)
    for n in (17.4, 20.4, 23.1):
        rod(f, (12.3, n, 44.6), (e1, n, 45.4), 0.02, BLACK)
    write(w, "23", 0.5, 0.95, 44.7, "ink", 0.06)
    lift(f)
    with m.inferred():
        face(f, (e1, 25.8), (e1, b), [(LOW, EAVE, "stone")])


def lift(f):
    """The tower of glass in a black frame, dark shingles behind it."""
    e0, e1, n0, n1, top = 11.2, 12.7, 23.6, 25.8, 51.0
    f.solid(e0, e1 - 0.03, n0 + 0.03, n1 - 0.03, LOW, top - 0.1, GLASS)
    for e, n in ((e1, n0), (e1, n1), (e0, n0)):
        f.solid(e - 0.1, e + 0.1, n - 0.1, n + 0.1, LOW, top, BLACK)
    f.solid(e0, e1 + 0.03, n0 - 0.03, n1 + 0.03, FLOOR - 0.15, FLOOR, BLACK, True)
    for z in (42.9, 43.9, 44.5, 45.9, 47.2, 48.4, 49.6):
        f.solid(e0, e1 + 0.03, n0 - 0.03, n1 + 0.03, z - 0.05, z + 0.05, BLACK, True)
    f.solid(e1 - 0.02, e1 + 0.03, 25.35, 25.45, LOW, top, BLACK)
    f.solid(8.0, e0 + 0.02, n0, n1, 47.0, top - 0.05, MATS["shingle"])
    f.solid(7.9, e1 + 0.14, n0 - 0.12, n1 + 0.12, top - 0.02, top + 0.16, BLACK, True)


def north(f):
    m = f.m
    e0, e1, n0, n1 = 0.3, 14.8, 27.8, 37.0
    s = lambda n: n1 - n  # noqa: E731
    w = face(f, (e0, n1), (e0, n0), [(LOW, EAVE, "stone")], [
        (s(34.45), 1.15, 44.72, 47.0, (1, 1), True), two(s(29.9), 1.5, 45.3, 46.9),
        many(s(29.8), 2.6, 41.9, 43.6, 3),
    ])  # fmt: skip
    face(f, (e0, n0), (0.8, n0), [(LOW, EAVE, "stone")])
    # the steep gable to the street
    a, b, peak = 31.9, 37.0, 52.0
    top = [((b - a) / 2, peak - 0.1)]
    face(f, (e0, b), (e0, a), [(EAVE, EAVE + 0.02, "stone")], [two(2.55, 0.95, 48.5, 49.9)], top)
    gabled(f, (e0, 6.0, a, b), 0.3, EAVE, peak, ROOF, WHITE, "e", 0.24, 0.5)
    q = [(e0 - 0.35, n0 - 0.35), (e1, n0 - 0.35), (e1, n1), (e0 - 0.35, n1)]
    r = [(3.2, 30.0), (10.0, 30.0), (10.0, 36.0), (3.2, 36.0)]
    for i in range(4):  # the steep slopes round the flat top
        c, d, u, v = q[i], q[(i + 1) % 4], r[(i + 1) % 4], r[i]
        way = (d[1] - c[1], c[0] - d[0], 3.0)
        f.face([(*c, EAVE - 0.1), (*d, EAVE - 0.1), (*u, 51.78), (*v, 51.78)], ROOF, way)
        f.face([(*c, EAVE - 0.3), (*d, EAVE - 0.3), (*d, EAVE - 0.1), (*c, EAVE - 0.1)], WHITE,
               (*way[:2], 0))  # fmt: skip
    f.face([(*c, EAVE - 0.3) for c in q], WHITE, (0, 0, -1))
    lid(f, (3.2, 10.0, 30.0, 36.0), 51.86, 0.1, 0.14)
    f.solid(7.6, 8.5, 31.4, 32.1, 51.5, 52.9, CHIMNEY)
    with m.inferred():
        rows = [one(k, 1.0, 45.3, 46.9) for k in (2.7, 5.3, 7.9)]
        face(f, (10.5, n1), (e0, n1), [(LOW, EAVE, "tan")], rows)
        face(f, (e1, n0), (e1, n1), [(LOW, EAVE - 0.3, "stone")])
        face(f, (11.2, n0), (e1, n0), [(LOW, EAVE, "stone")])
        # the block behind, and the low part under the porch's roof
        block = (10.5, 19.5, 35.0, 40.0)
        shell(f, block, 47.5, "tan")
        lid(f, block, 47.7)
        shell(f, (2.4, 10.5, 37.0, 39.4), 44.4, "stone")
    lid(f, (-1.4, 10.5, 37.0, 39.45), 44.68, 0.05, 0.26)
    lid(f, (-1.4, 0.35, 33.45, 37.05), 44.68, 0.05, 0.26)
    f.solid(-0.35, e0, n0, 31.0, 44.45, 44.62, WHITE, True)
    # the closed sun room with its long band of windows, and the door beside it
    a, b, c = -1.35, 33.5, 39.35
    face(f, (a, c), (a, b), [(LOW, 44.45, "stone")], [many((c - b) / 2, 4.9, 42.05, 43.75, 7)])
    face(f, (a, b), (e0, b), [(LOW, 44.45, "stone")], [one((e0 - a) / 2, 1.0, 42.05, 43.75)])
    face(f, (2.4, c), (a, c), [(LOW, 44.45, "stone")], [many(1.9, 2.6, 42.05, 43.75, 3)])
    n, floor = 32.4, 41.05
    door = s(n)
    w.slab(door - 0.8, door + 0.8, floor, 43.75, 0.07, "case")
    w.slab(door - 0.47, door + 0.47, floor + 0.02, 43.2, 0.1, "door")
    w.flat(door - 0.45, door + 0.45, 43.3, 43.6, "glass", 0.075)
    f.solid(-0.9, e0, 31.6, 33.2, LOW, floor, SLAB)
    for k in range(1, 5):
        f.solid(-0.9 - 0.33 * k, -0.9 - 0.33 * (k - 1), 31.6, 33.2, LOW, floor - 0.17 * k, SLAB)
    for q in (31.68, 33.12):
        for up in (0.5, 0.92):
            rod(f, (-0.85, q, floor + up), (-2.15, q, floor - 0.68 + up), 0.022, BLACK)
        for e, z in ((-0.85, floor), (-2.15, floor - 0.68)):
            f.solid(e - 0.025, e + 0.025, q - 0.025, q + 0.025, z - 0.1, z + 0.94, BLACK)
    spout(f, e0 - 0.08, 31.6, 40.3, 44.4)


def shell(f, area, top, mat, windows=((),) * 4):
    e0, e1, n0, n1 = area
    q = [(e0, n0), (e1, n0), (e1, n1), (e0, n1)]
    for i in range(4):
        face(f, q[i], q[(i + 1) % 4], [(LOW, top, mat)], windows[i])


def wing(f):
    e0, e1, n0, n1, top = 14.8, 24.7, 25.3, 35.1, 47.71
    w = face(f, (e0, n0), (e1, n0), [(LOW, top - 0.2, "stone")], [
        (1.15, 1.5, 45.6, 47.2, (1, 2), True), one(2.95, 0.5, 46.0, 47.1),
        many(6.05, 2.9, 45.6, 47.2, 4), (1.85, 1.5, 42.5, 43.7, (1, 2), True),
        one(3.6, 0.45, 42.7, 43.6), many(6.4, 2.2, 42.5, 43.7, 3),
        (5.7, 3.2, 40.9, 41.5, (6, 1), False),
    ])  # fmt: skip
    for a, b, z in ((0.3, 2.0, 45.5), (4.5, 7.6, 45.5), (1.0, 2.7, 42.4), (5.2, 7.6, 42.4)):
        w.slab(a, b, z - 0.1, z, 0.1, "grey")
    with f.m.inferred():
        rows = [one(s, 1.1, z, z + 1.5) for s in (1.8, 4.9, 8.0) for z in (42.3, 45.6)]
        face(f, (e1, n0), (e1, n1), [(LOW, top - 0.2, "stone")], rows)
        face(f, (e1, n1), (19.4, n1), [(LOW, top - 0.2, "stone")])
        low = (19.4, e1, n1, 37.4)
        shell(f, low, 43.5, "stone")
        lid(f, low, 43.7)
    lid(f, (e0, e1, n0, n1), top)
    f.solid(17.3, 18.0, 26.5, 27.2, top - 0.1, 48.7, CHIMNEY)
    spout(f, 18.7, n0 - 0.08, 41.9, top - 0.2)
    # the white passage to the lift, on the upper floor
    f.solid(12.5, e0 + 0.02, 25.6, 30.3, 44.3, 47.45, MATS["pale"], True)
    lid(f, (12.5, e0, 25.6, 30.3), 47.6, 0.05)


def court(f, ground):
    """The landing before the doors, its broad steps, and the ramp with rails of steel."""
    e0, e1, n0, n1 = LANDING
    f.solid(e0, e1, n0, n1, LOW, FLOOR, SLAB)
    low = ground(*f.at(14.6, 19.0)) + 0.03
    rise = (FLOOR - low) / 6
    for k in range(1, 6):
        e = e1 + 0.34 * (k - 1)
        f.solid(e, e + 0.34, *STEPS, LOW, FLOOR - k * rise, SLAB)
    a, b, c, d = RAMP
    foot = ground(*f.at(b, (c + d) / 2)) + 0.03
    f.face([(a, c, FLOOR), (b, c, foot), (b, d, foot), (a, d, FLOOR)], SLAB)
    f.face([(b, c, LOW), (b, d, LOW), (b, d, foot), (b, c, foot)], SLAB, (1, 0, 0))
    for n, way in ((c, -1), (d, 1)):
        f.face([(a, n, LOW), (b, n, LOW), (b, n, foot), (a, n, FLOOR)], SLAB, (0, way, 0))
        rail(f, (a, n - 0.1 * way, FLOOR), (b - 0.1, n - 0.1 * way, foot), 7)
    for n in (STEPS[0] + 0.1, STEPS[1] - 0.05):
        rail(f, (e1, n, FLOOR), (e1 + 1.75, n, low), 1)
    rail(f, (e0 + 0.3, n0 + 0.1, FLOOR), (e1, n0 + 0.1, FLOOR), 1)
    f.solid(11.7, 12.2, 19.3, 19.8, FLOOR, FLOOR + 0.95, BLACK)  # the bin


def rail(f, a, b, count):
    for up in (0.55, 0.95):
        rod(f, (*a[:2], a[2] + up), (*b[:2], b[2] + up), 0.024, STEEL)
    for k in range(count + 1):
        e, n, z = (a[i] + (b[i] - a[i]) * k / count for i in range(3))
        f.solid(e - 0.028, e + 0.028, n - 0.028, n + 0.028, z - 0.2, z + 0.96, STEEL)
