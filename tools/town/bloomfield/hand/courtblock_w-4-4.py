"""A block of flats round a court that opens to the street: the kit draws its walls from its look
(looks/-4_-4.json); by hand its brick roof houses, the canopies in the court with their posts, the
fences beside its car park, and the gravel beds at the walk with their low grasses. Seen in the
street, October 2026; the canopy across the court, the car park's edges and the walk on the aerial
of 2020. UNVERIFIED: all sizes, where the beds lie, how long the canopy along the west wing is, and
the door at the end of the other one."""

import math
from pathlib import Path

import build as town
import garden
import looks
from facade import Wall
from shapely.geometry import Polygon
from shapes import cdt

ID = "1202455538"
COURT = ((-500.75, -479.0), (-501.6, -496.0))  # the west wing's wall at the court
DOOR = (-486.8, -519.0)  # the way in from the court, in the east wing's wall
FENCES = (("#f1f0ea", 1.5, (-483.0, -441.0), (-476.2, -473.0)),
          ("#a5875f", 1.7, (-517.6, -447.5), (-518.6, -474.0)))  # fmt: skip
BED = ((-498.2, -440.75), (-516.0, -444.95))  # along the walk, west of the way in
GRAVEL = ("gravel", "bed_gravel", "#a59c8e")
BLADE, TIP = (
    ("grass", "SW_foliage_low_grass", "#7c8a4e"),
    ("grass", "SW_foliage_low_tip", "#a9a56c"),
)
WHITE, GREY = looks.paint("#eeede8"), looks.paint("#8b8f90", "metal")


def canopy(m, p, a, b, deep, high, roof, both):
    """A flat roof on white posts from `a` to `b`, `deep` metres to the right of that line; posts
    along its far edge, along both where it stands free."""
    long = math.dist(a, b)
    u = ((b[0] - a[0]) / long, (b[1] - a[1]) / long)
    at = lambda s, o: (a[0] + u[0] * s + u[1] * o, a[1] + u[1] * s - u[0] * o)  # noqa: E731
    top = max(p.z(*a), p.z(*b)) + high
    m.box(at(long / 2, deep / 2), u, (long / 2, deep / 2), top, top + 0.16, roof, bottom=True)
    n = max(1, round(long / 2.8))
    for k in range(n + 1):
        for o in (0.12, deep - 0.12) if both else (deep - 0.12,):
            q = at(0.1 + (long - 0.2) * k / n, o)
            m.box(q, u, (0.06, 0.06), p.z(*q) - 0.2, top, WHITE)


def fence(m, p, colour, high, a, b):
    long, mat = math.dist(a, b), ("wood", "fence_board_" + colour[1:], colour)
    u, n = ((b[0] - a[0]) / long, (b[1] - a[1]) / long), round(long / 2.4)
    for k in range(n + 1):
        q = (a[0] + u[0] * long * k / n, a[1] + u[1] * long * k / n)
        m.box(q, u, (0.06, 0.06), p.z(*q) - 0.2, p.z(*q) + high + 0.1, mat)
        if k < n:
            c = (q[0] + u[0] * long / n / 2, q[1] + u[1] * long / n / 2)
            m.box(c, u, (long / n / 2, 0.02), p.z(*c) - 0.05, p.z(*c) + high, mat, bottom=True)


def bed(m, p, a, b, deep=1.5):
    """Gravel along the walk from `a` to `b`, `deep` metres into the car park, with round low
    clumps of grass."""
    long = math.dist(a, b)
    u = ((b[0] - a[0]) / long, (b[1] - a[1]) / long)
    at = lambda s, o: (a[0] + u[0] * s - u[1] * o, a[1] + u[1] * s + u[0] * o)  # noqa: E731
    ring = [at(0, 0), at(long, 0), at(long, deep), at(0, deep)]
    for t in cdt(Polygon(ring).segmentize(3.0)):
        m.poly([(x, y, p.z(x, y) + 0.05) for x, y in t], GRAVEL)
    n = round(long / 1.5)
    for k in range(n):
        q = at(long * (k + 0.5) / n, deep * (0.42 if k % 2 else 0.6))
        garden.grass(m, q, p.z(*q) + 0.04, 0.42, 0.5, BLADE, TIP, 40)


def build(m, p):
    b = next((q for q in p.d["buildings"] if q["id"] == ID), None)
    if b is None:
        return
    known = looks.table(Path(__file__).parent.parent)[ID]
    look, detail = looks.of(b, known), max(1, p.own.detail(Polygon(b["body"][0][0])))
    (main, top), *houses_ = b["body"]
    town.block(m, p, b | {"body": [[main, top]]}, known, look, [], p.shape("road"), detail)
    for ring, high in houses_:
        m.prism(ring[:-1], top - 0.7, high, look["mats"]["wall"])
        c = Polygon(ring).centroid
        m.prism([(c.x + (x - c.x) * 1.04, c.y + (y - c.y) * 1.04) for x, y in ring[:-1]],
                high, high + 0.12, look["mats"]["trim"], bottom=True)  # fmt: skip
    with m.inferred():
        canopy(m, p, COURT[1], COURT[0], 1.9, 2.6, WHITE, False)
        x, y = DOOR
        canopy(m, p, (x + 0.05, y - 1.3), (x - 8.5, y - 0.9), 2.6, 2.75, GREY, True)
        w = Wall(m, (x + 0.04, y + 1.25), (x - 0.08, y - 1.25), look["mats"])
        z = p.z(x - 1, y)
        w.slab(0, w.len, z - 0.3, z + 2.5, 0.1, "trim")
        for s in (0.28, 1.29):
            w.flat(s, s + 0.94, z + 0.1, z + 2.25, "glass", 0.12)
        for f in FENCES:
            fence(m, p, *f)
        bed(m, p, *BED)
