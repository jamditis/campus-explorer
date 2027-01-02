"""The large apartment house (786603407). The kit draws its walls and windows from its look
(looks/0_-3.json); here is what the look cannot say: the tall fields of siding in its block ground
floor (blind toward Franklin Street, round the triple windows toward Municipal Plaza), the brick bay
with its raised head, the glazed stair beside it, the blank brick end of the wing, the low block
wall at the corner and the young trees in the walks. UNVERIFIED: every size and place."""

import math
from pathlib import Path

import build as kit
import looks
import treebeds
from facade import Wall
from shapely.geometry import LineString, Polygon

ID = "786603407"
# the walls seen from outside, each from its left end
JOG = ((182.4, -494.9), (179.1, -486.4))
END = ((179.1, -486.4), (185.3, -480.8))
FRANKLIN = ((185.3, -480.8), (153.3, -445.2))
CHAMFER = ((153.3, -445.2), (137.2, -440.5))
PLAZA = ((142.7, -510.4), (182.4, -494.9))
WING = ((135.2, -491.3), (142.7, -510.4))
CORNER = ((182.6, -494.8), (188.0, -485.0), (185.6, -481.0))
MATS = {
    "field": looks.material("siding", "#b9b6a6"),
    "cream": looks.material("siding", "#d8d0bb"),
    "block": looks.material("block", "#9c9584"),
    "brick": looks.material("brick", "#8f4a3e"),
    "dark_brick": looks.material("brick", "#7a3a31"),
    "head": looks.paint("#a04a40"),
    "line": looks.paint("#8d8b80"),
    "glass": looks.paint("#3c4a52", "metal"),
    "teal": looks.paint("#8ba3a6", "metal"),
    "white": looks.paint("#e9ebe8"),
}


def field(w, s, half, z0, z1, hole=None):
    """A field of siding set in the block wall, from z0 to z1; `hole`: (half width, sill, head) of
    the window that it stands round."""
    if hole:
        wide, sill, top = hole
        w.flat(s - half, s - wide, z0, z1, "cream", 0.03)
        w.flat(s + wide, s + half, z0, z1, "cream", 0.03)
        w.flat(s - wide, s + wide, z0, sill, "cream", 0.03)
        w.flat(s - wide, s + wide, top, z1, "cream", 0.03)
    else:
        w.flat(s - half, s + half, z0, z1, "field", 0.03)
        for k in range(1, int((z1 - z0) / 0.3)):
            w.flat(s - half, s + half, z0 + 0.3 * k, z0 + 0.3 * k + 0.03, "line", 0.035)
    for a, b in ((s - half - 0.16, s - half), (s + half, s + half + 0.16)):
        w.slab(a, b, z0, z1, 0.11, "block")
    w.slab(s - half - 0.16, s + half + 0.16, z1, z1 + 0.16, 0.11, "block")


def window(w, s, half, z0, z1, out):
    """A dark window in a white frame."""
    w.flat(s - half - 0.08, s + half + 0.08, z0 - 0.08, z1 + 0.08, "white", out)
    w.flat(s - half, s + half, z0, z1, "glass", out + 0.01)
    w.flat(s - half, s + half, (z0 + z1) / 2 - 0.03, (z0 + z1) / 2 + 0.03, "white", out + 0.02)


def spot(line, way, at, ends):
    """The place along a wall of `at`, a share of the whole side from `ends[0]` to `ends[1]` as the
    look counts it; `way`: the direction of that side."""
    u = [q[0] * way[0] + q[1] * way[1] for q in line]
    goal = ends[0] + (ends[1] - ends[0]) * at
    return (goal - u[0]) / (u[1] - u[0]) * math.dist(*line)


def franklin(m, low):
    """The blind fields and slots of the front, on its three walls."""
    way, ends = (-0.7071, 0.7071), (-478.9, -408.2)
    for line, fields, slots in (
        (JOG, (0.05,), ()),
        (FRANKLIN, (0.25, 0.31, 0.375, 0.44, 0.5, 0.57, 0.69, 0.745), (0.28, 0.407, 0.535, 0.718)),
        (CHAMFER, (0.84, 0.9, 0.96), ()),
    ):
        w = Wall(m, *line, MATS)
        for at in fields:
            field(w, spot(line, way, at, ends), 1.4, low + 0.4, low + 4.4)
        for at in slots:
            s = spot(line, way, at, ends)
            window(w, s, 0.22, low + 0.9, low + 3.9, 0.04)


def south(m, low):
    """The cream fields round the ground floor's triple windows, with the small lights over them."""
    way, ends = (0.7071, 0.7071), (-260.0, -209.0)
    w = Wall(m, *PLAZA, MATS)
    for at in (0.07, 0.225, 0.375, 0.535, 0.7):
        s = spot(PLAZA, way, at, ends)
        field(w, s, 2.1, low + 0.3, low + 4.4, (1.36, low + 0.84, low + 3.56))
        w.flat(s - 1.36, s + 1.36, low + 3.56, low + 4.04, "white", 0.05)
        for k in (-1, 0, 1):
            w.flat(s + 0.87 * k - 0.38, s + 0.87 * k + 0.38, low + 3.64, low + 3.96, "glass", 0.06)


def bay(m, low):
    """The brick bay by the south-east end, up to the top floor, and its raised head."""
    w = Wall(m, *FRANKLIN, MATS)
    s = spot(FRANKLIN, (-0.7071, 0.7071), 0.163, (-478.9, -408.2))
    w.slab(s - 3.1, s + 3.1, low - 0.6, low + 13.85, 0.36, "brick")
    w.flat(s - 1.6, s + 1.6, low + 0.4, low + 4.4, "field", 0.37)
    for k in range(1, 13):
        w.flat(s - 1.6, s + 1.6, low + 0.4 + 0.3 * k, low + 0.44 + 0.3 * k, "line", 0.375)
    for floor in (5.0, 7.95, 10.9):
        for k in (-1, 0, 1):
            window(w, s + 1.65 * k, 0.36, low + floor + 0.75, low + floor + 2.45, 0.37)
    w.slab(s - 3.1, s + 3.1, low + 16.9, low + 18.2, 0.38, "head", back=-0.3)


def stair(m, low):
    """The glazed stair over the block, on the south-east end."""
    w = Wall(m, *END, MATS)
    a, b = 5.2, 7.5
    w.slab(a, b, low + 5.2, low + 17.0, 0.22, "white")
    n = 10
    for k in range(n):
        z0 = low + 5.3 + 11.6 * k / n
        for i in range(2):
            s = a + 0.1 + (b - a - 0.2) * i / 2
            w.flat(
                s + 0.03,
                s + (b - a - 0.2) / 2 - 0.03,
                z0 + 0.05,
                z0 + 11.6 / n - 0.05,
                "teal",
                0.23,
            )


def wing(m, low):
    """The blank brick end of the south-west wing."""
    w = Wall(m, *WING, MATS)
    w.slab(0.05, w.len - 0.05, low - 0.9, low + 15.2, 0.13, "dark_brick")
    w.slab(0.05, w.len - 0.05, low + 15.2, low + 17.8, 0.4, "head", back=-0.3)


def terrace(m, p):
    """The low block wall with white rails at the Franklin Street corner."""
    for a, b in zip(CORNER, CORNER[1:], strict=False):
        d = math.dist(a, b)
        u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
        n = max(1, round(d / 2.2))
        for k in range(n):
            x, y = (a[i] + (b[i] - a[i]) * (k + 0.5) / n for i in (0, 1))
            z = p.z(x, y)
            m.box((x, y), u, (d / n / 2, 0.16), z - 0.3, z + 0.75, MATS["block"])
            for up in (0.87, 1.02, 1.17):
                m.box(
                    (x, y), u, (d / n / 2 - 0.25, 0.04), z + up, z + up + 0.07, MATS["white"], True
                )
            for side in (-1, 1):
                at = (x + u[0] * side * (d / n / 2 - 0.14), y + u[1] * side * (d / n / 2 - 0.14))
                m.box(at, u, (0.14, 0.16), z + 0.75, z + 1.3, MATS["block"])


def young(m, p):
    """Young maples in the walks along both streets, each in a bed of soil (treebeds.py runs
    before the modules)."""
    half = treebeds.BED / 2
    if "RedMaple" not in p.d["kinds"]:
        p.d["kinds"].append("RedMaple")
    kind = p.d["kinds"].index("RedMaple")
    for line, places, out in (
        (FRANKLIN, (7, 16, 25, 34, 43), 3.6),
        (PLAZA, (5, 13, 21, 29, 37), 2.3),
    ):
        (ax, ay), (bx, by) = line
        d = math.dist(*line)
        u = ((bx - ax) / d, (by - ay) / d)
        for k, s in enumerate(places):
            x, y = ax + u[0] * s + u[1] * out, ay + u[1] * s - u[0] * out
            p.d["trees"].append([round(x, 1), round(y, 1), (5.6, 6.2)[k % 2], 1.4, kind])
            square = ((-half, -half), (half, -half), (half, half), (-half, half))
            ring = [(x + u[0] * a - u[1] * b, y + u[1] * a + u[0] * b) for a, b in square]
            m.poly([(*q, p.drawn(*q) + 0.015) for q in treebeds.up(ring)], treebeds.SOIL)


def build(m, p):
    b = next((q for q in p.d["buildings"] if q["id"] == ID), None)
    if not b:
        return
    known = looks.table(Path(__file__).parents[1])[ID]
    look, shape = looks.of(b, known), Polygon(b["body"][0][0])
    near = shape.distance(LineString(p.own.ROUTE)) < p.own.NEAR
    done = kit.block(m, p, b, known, look, [], p.shape("road"), 2 if near else 1)
    kit.units(m, shape, kit.first_roof(b, known), ID, [s for s, _ in done[1:]])
    with m.inferred():
        franklin(m, b["low"])
        south(m, b["low"])
        bay(m, b["low"])
        stair(m, b["low"])
        wing(m, b["low"])
        terrace(m, p)
        young(m, p)
