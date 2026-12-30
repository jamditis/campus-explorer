"""The school on Ridgewood Avenue, whole: the plan has only its corner, the rest lies west of the
plan's edge, where far.json has it as one plain block (outskirts.py leaves that out, since this
module covers it).

Outlines: the edges of the roofs on the aerial of 2020 and in the scan of 2023. Heights of the roofs
and of the ground at the walls: the scan. The upright fins along the street, every 1.5 m or 1.7 m:
the aerial. Brown brick, two storeys, flat roofs: the Glen Ridge nomination; the scan shows a third
storey on the south wing. UNVERIFIED: every window and door, the colours of the fins and frames, and
the slope of the ground between the walls and the far country."""

import copy
import json
import math
from pathlib import Path

import build as town
import looks
import mesh
import outskirts
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union
from shapes import cdt

ID = "s-714_338"
HERE = Path(__file__).parent.parent
# the school's frame: s metres along its street front from the corner where the north wing meets the
# middle, d metres behind the north wing's front
AT, TURN = (-734.0, 303.0), math.radians(49.5)
REACH = 14.0  # how far the bank round the walls goes
CLEAR = "#b9b4a8"


def xy(s, d):
    c, k = math.cos(TURN), math.sin(TURN)
    return (AT[0] + s * c - d * k, AT[1] + s * k + d * c)


NORTH = [(0.3, 0.4), (47.7, 0.4), (47.7, 9), (50.2, 9), (50.2, 15.4), (47.7, 15.4), (47.7, 40.8),
         (0.3, 40.8)]  # fmt: skip
MIDDLE = [(-59.7, -16), (-45, -16), (-45, -5.2), (0.3, -5.2), (0.3, 3.7), (3.6, 3.7), (3.6, 9),
          (0.3, 9), (0.3, 42), (-1.8, 42), (-1.8, 48), (-15, 48), (-15, 42.8),
          (-59.7, 42.8)]  # fmt: skip
RAISED = [(-45.4, 8.2), (-13.5, 8.2), (-13.5, 28.8), (-45.4, 28.8)]
SOUTH = [(-90, -16.4), (-69, -16.4), (-69, 23), (-60, 23), (-60, 42.8), (-91.5, 42.8),
         (-91.5, -0.5), (-90, -0.5)]  # fmt: skip
STEP = [(-90, -17.8), (-69, -17.8), (-69, -16.4), (-90, -16.4)]
GYM = [(-15.2, 48.7), (4.2, 48.7), (4.2, 57.3), (14.3, 57.3), (14.3, 87), (-15.2, 87)]
YARD = [(4.2, 48.7), (14.3, 48.7), (14.3, 57.3), (4.2, 57.3)]  # machines behind a parapet
GYM2 = [(-44.2, 54.4), (-26, 54.4), (-26, 82), (-44.2, 82)]
LINK = [(-26, 52), (-20, 52), (-20, 42.8), (-15.2, 42.8), (-15.2, 87), (-41.7, 87), (-41.7, 82),
        (-26, 82)]  # fmt: skip

# the ground at the walls: s, d, height (the scan of 2023)
GROUND = [
    (50, -2, 62.5), (35, -2.5, 63.5), (20, -2.5, 64.7), (3, -2.5, 65.6), (2, -8, 65.5),
    (-15, -8, 65.7), (-30, -8, 66.1), (-42, -8, 66.4), (-43, -18, 66.4), (-52, -19, 66.1),
    (-62, -18, 65.8), (-64, 0, 67.0), (-64, 20, 70.3), (-70, -19, 65.4), (-80, -20, 65.4),
    (-92, -19, 65.8), (-93, -5, 67.6), (-94, 10, 69.1), (-94, 25, 70.2), (-94, 40, 70.3),
    (-75, 45, 70.4), (-45, 45, 70.4), (-22, 46, 70.4), (-35, 51.5, 70.5), (-47, 65, 70.7),
    (-47, 80, 71.0), (-44, 89, 71.0), (-18, 89, 71.0), (0, 89.5, 71.4), (12, 89.5, 71.5),
    (17, 87, 71.5), (17, 70, 70.5), (17, 55, 69.5), (5, 44, 67.2), (15, 43, 68.3), (30, 43, 66.7),
    (45, 43, 65.5), (50.5, 30, 65.2), (50, 18, 62.9), (52, 12, 62.8), (50, 4, 62.6),
]  # fmt: skip


def shares(ring, side, places):
    """Metres along the front (or behind it) as shares of a side, from its left end outside."""
    v = [q[side in ("left", "right")] for q in ring]
    lo, hi = min(v), max(v)
    turn = side in ("back", "left")
    return [((hi - q) if turn else (q - lo)) / (hi - lo) for q in places]


def fins(ring, a, b, pitch):
    """The upright fins from a to b, and a tall window in each gap."""
    n = round((b - a) / pitch)
    line = [a + (b - a) * k / n for k in range(n + 1)]
    gaps = [(p + q) / 2 for p, q in zip(line, line[1:], strict=False)]
    pane = {"w": 1.02, "h": 2.1, "sill": 0.75, "panes": [1, 1, 1, 1]}
    row = [[at, "sash", pane] for at in shares(ring, "front", gaps)]
    fin = {"at": shares(ring, "front", line), "wide": 0.22, "out": 0.4,
           "wall": ["concrete", CLEAR]}  # fmt: skip
    return row, [fin]


def rows(ring, side, places, kind="triple"):
    return [[at, kind, {"h": 1.7}] for at in shares(ring, side, places)]


def bodies():
    """(outline, its ground floor, its top, what its look says besides)."""
    north, north_fins = fins(NORTH, 0.8, 47.3, 1.48)
    middle, middle_fins = fins(MIDDLE, -44.6, -0.1, 1.35)
    south, south_fins = fins(STEP, -89.8, -69.2, 1.72)
    leg = rows(MIDDLE, "front", (-57, -48))
    door = lambda ring, side, at: [[shares(ring, side, [at])[0], "double", {"light": 0.8}]]  # noqa: E731
    side_n = rows(NORTH, "right", (20, 27, 36))
    side_s = (-12, -5, 2, 9, 16, 23, 30, 37)
    blank = {k: [] for k in ("front", "right", "back", "left")}
    return [
        (NORTH, 63.1, 70.94, {"floors": 2, "pilasters": north_fins, "windows": {
            "front": {"1": door(NORTH, "front", 3.9) + [r for r in north if r[0] > 0.12],
                      "2": north},
            "right": {"1": door(NORTH, "right", 5), "2": rows(NORTH, "right", (4.5,)) + side_n},
            "back": {"1": [], "2": rows(NORTH, "back", (19, 26, 33, 40))}, "left": []}}),
        (MIDDLE, 66.3, 74.25, {"floors": 2, "pilasters": middle_fins, "windows": {
            "front": {"1": middle + leg + door(MIDDLE, "front", -52.4), "2": middle + leg},
            "right": {"1": [], "2": rows(MIDDLE, "right", (-11,))},
            "back": {"1": [], "2": rows(MIDDLE, "back", (-24, -30, -36, -46, -52, -57))
                     + door(MIDDLE, "back", -41)},
            "left": {"1": rows(MIDDLE, "left", (-11,)),
                     "2": rows(MIDDLE, "left", (18, 9, 0, -11))}}}),
        (RAISED, 74.0, 75.83, {"floors": 1, "windows": blank}),
        (STEP, 65.5, 74.25, {"levels": [0, 4.5], "pilasters": south_fins, "parapet": 0.1,
                             "windows": blank | {"front": south}}),
        (SOUTH, 65.5, 79.2, {"levels": [0, 4.5, 9.0], "pilasters": [
            south_fins[0] | {"from": 9.0, "at": fins(SOUTH, -89.8, -69.2, 1.72)[1][0]["at"]}],
            "windows": {
                "front": {"1": [], "2": [], "3": fins(SOUTH, -89.8, -69.2, 1.72)[0]},
                "right": {"1": rows(SOUTH, "right", (-12, -5)),
                          "+": rows(SOUTH, "right", (-12, -5, 2, 9, 16))},
                "back": {"1": [], "2": rows(SOUTH, "back", (-65, -71, -83, -88))
                         + door(SOUTH, "back", -77),
                         "3": rows(SOUTH, "back", (-65, -71, -77, -83, -88))},
                "left": {"1": rows(SOUTH, "left", (-12,)), "+": rows(SOUTH, "left", side_s)}}}),
        (GYM, 71.0, 78.63, {"floors": 1, "windows": blank}),
        (YARD, 70.0, 78.55, {"floors": 1, "parapet": 3.7, "windows": blank}),
        (LINK, 70.6, 75.46, {"floors": 1, "windows": blank
                             | {"front": door(LINK, "front", -23)}}),
        (GYM2, 70.8, 79.95, {"floors": 1, "windows": blank
                             | {"front": door(GYM2, "front", -28)}}),
    ]  # fmt: skip


def outline():
    return unary_union([Polygon([xy(*q) for q in ring]).buffer(0.01) for ring, *_ in bodies()])


def footprint():
    return outline()


class Ground:
    """The plan with the scan's ground at the walls west of the plan's edge."""

    def __init__(self, p):
        self.p, self.points = p, [(*xy(s, d), z) for s, d, z in GROUND]

    def z(self, x, y):
        if x > self.p.x0 - 0.01:
            return self.p.z(x, y)
        near = [(1 / (math.dist((x, y), q[:2]) ** 3 + 0.01), q[2]) for q in self.points]
        return sum(w * z for w, z in near) / sum(w for w, _ in near)


def bank(m, p, ground):
    """The slope from the walls down to the far country, which lies up to 3 m under them: its net
    of heights has a point every 120 m."""
    land = outskirts.Land(p, json.loads((HERE / "far.json").read_text()))
    solid = outline()
    inner = solid.buffer(0.5)
    whole = solid.buffer(REACH, quad_segs=3)
    west = box(p.x0 - 400, p.y0, p.x0, p.y1)
    rim = whole.exterior.buffer(0.1)
    shape = whole.difference(solid.buffer(-0.3)).intersection(west)
    lawn = ("grass", "far_lawn", "#4b5d2c")

    def z(x, y):
        if x > p.x0 - 0.01:
            return p.z(x, y)
        low = land.z(x, y) - 0.8
        if rim.intersects(Polygon([(x, y), (x + 0.01, y), (x, y + 0.01)])):
            return low
        return ground.z(x, y)

    for part in (shape.difference(inner), shape.intersection(inner)):
        for g in getattr(part, "geoms", [part]):
            for t in cdt(g.segmentize(4.0)) if g.geom_type == "Polygon" else ():
                m.poly([(x, y, z(x, y)) for x, y in t], lawn)


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    b = {k: v for k, v in b.items() if k not in ("parts", "dormers", "chimneys")}
    known = looks.table(HERE)[ID]
    ground, trial = Ground(p), copy.copy(p)
    trial.z = ground.z
    own = mesh.Mesh(m.cell, m.place, m.mark)
    whole = [(Polygon([xy(*q) for q in ring]), low, top, more) for ring, low, top, more in bodies()]
    detail = 2 if footprint().distance(LineString(p.own.ROUTE)) < p.own.NEAR else 1
    for shape, low, top, more in whole:
        look = known | more
        row = b | {"low": low, "body": [[[list(q) for q in shape.exterior.coords][:-1], top]]}
        near = [(s, t) for s, _, t, _ in whole if s is not shape]
        town.block(own, trial, row, look, looks.of(row, look), near, p.shape("road"), detail)
    with own.inferred():
        bank(own, p, ground)
        for (s, d), half in (((-77.5, 14), (4.3, 3.6)), ((-73.5, -4), (2.3, 4.2))):
            own.box(xy(s, d), (math.cos(TURN), math.sin(TURN)), half, 78.6, 81.0,
                    looks.paint("#cfd0cb", "metal"))  # fmt: skip
    # all of it goes into the squares at the plan's edge: beyond it there are none
    edge = (math.floor(p.x0 / m.cell), math.floor(p.y0 / m.cell))
    for (mat, i, j, name, guess), (pos, nrm, idx) in own.parts.items():
        key = (mat, max(i, edge[0]), max(j, edge[1]), name, guess)
        to = m.parts.setdefault(key, ([], [], []))
        k = len(to[0])
        to[0].extend(pos)
        to[1].extend(nrm)
        to[2].extend(q + k for q in idx)
