"""The quad side of Seibert Hall: the long cream porch with its shingled roof, lattice and stairs,
the glass doors on it, and the small porch at the south end.

Places along the wall are measured on the university's photograph of June 2024, taken nearly square
to it; how far the porches and the landing stand out, and their roofs' heights, are the 2023 scan's.
The red wall along the drive is in that photograph and one of October 2024, its line from the 2020
aerial. UNVERIFIED: the south porch's floor, rails and steps, which the photograph shows from its
edge.
"""

import math
from types import SimpleNamespace

import garden
from facade import Wall
from houseparts import balustrade, lattice, rod, scales, stairs, turned
from library import flat
from quad import Frame
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

CREAM, WHITE = ("wood", "trim_dcd2b2", "#dcd2b2"), ("wood", "trim_e6dfc8", "#e6dfc8")
SHINGLE, DARK = ("shingle", "roof_5f646a", "#5f646a"), ("shingle", "roof_474b50", "#474b50")
BOARDS, SHADE = ("wood", "trim_9b9484", "#9b9484"), ("wood", "trim_37332d", "#37332d")
STONE, BROWN = ("concrete", "trim_6f544b", "#6f544b"), ("wood", "trim_6a4032", "#6a4032")
IRON, UNIT = ("metal", "trim_2e3331", "#2e3331"), ("metal", "trim_d5d4cd", "#d5d4cd")
COLUMNS = [2.19, 4.8, 7.29, 9.79, 12.5, 15.2, 17.93]  # the windows' middles, from the south
DOORS = [7.29, 15.2, 17.93]
# the air units: storey, window, at its head or its foot
UNITS = [(0, 1, 1), (0, 4, 0), (1, 1, 1), (1, 3, 0), (1, 4, 1), (1, 4, 0), (1, 5, 1), (2, 1, 1),
         (2, 2, 0), (2, 5, 0)]  # fmt: skip
POSTS = [4.1, 6.4, 8.6, 10.75, 12.8, 14.7, 16.55, 18.2, 19.85]
DEEP, OUT = 1.85, 2.15  # the porch's floor, the edge of its roof
EAVE, HIGH = 45.05, 46.0
LANDING = (16.8, 18.75, 3.7)
MATS = {"rail": CREAM, "white": CREAM, "floor": BOARDS, "step": STONE}


def frame(m, a, b):
    """e into the wall from a to b, n along it back from b, as houseparts has them."""
    return Frame(m, b, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) + 90)


def slope(f, long):
    """What the scales are drawn on: the porch's roof, seen as a wall."""
    rise = math.hypot(OUT, HIGH - EAVE)

    def at(s, z, out=0.0):
        k = z / rise
        return (*f.at(-OUT * (1 - k), long - s), EAVE + (HIGH - EAVE) * k + out)

    return SimpleNamespace(m=f.m, at=at), rise


def units(w, storeys):
    """The air units in the windows."""
    for floor, k, head in UNITS:
        _, low, top = storeys[floor]
        s = COLUMNS[k] + (0.12 if k % 2 else -0.08)
        z = top - 0.45 if head else low + 0.04
        w.slab(s - 0.32, s + 0.32, z, z + 0.38, 0.22, "unit", back=0)
        w.flat(s - 0.27, s + 0.27, z + 0.06, z + 0.32, "shade", 0.225)


def doorway(w, s, floor, head):
    """A brown door with a glass upper half in a cream frame, a light over it."""
    w.flat(s - 0.55, s + 0.55, floor, head, "cream", 0.03)
    w.flat(s - 0.43, s + 0.43, head - 0.5, head - 0.1, "glass", 0.04)
    w.flat(s - 0.43, s + 0.43, floor + 0.03, head - 0.6, "brown", 0.04)
    w.flat(s - 0.31, s + 0.31, floor + 0.95, head - 0.72, "glass", 0.046)
    for k in (-0.1, 0.1):
        w.flat(s + k - 0.015, s + k + 0.015, floor + 0.95, head - 0.72, "brown", 0.05)
    for z in (floor + 1.25, floor + 1.55):
        w.flat(s - 0.31, s + 0.31, z, z + 0.03, "brown", 0.05)
    w.slab(s + 0.33, s + 0.38, floor + 0.95, floor + 1.05, 0.1, "iron", back=0.04)


def porch(m, a, b, floor, low, ground):
    f, long = frame(m, a, b), math.dist(a, b)
    n = lambda s: long - s  # noqa: E731
    first, last = POSTS[0] - 0.12, POSTS[-1] + 0.12

    def solid(s0, s1, t0, t1, z0, z1, mat, under=False):
        f.solid(-t1, -t0, n(s1), n(s0), z0, z1, mat, under)

    solid(first, last, 0, DEEP, floor - 0.08, floor, BOARDS, True)
    solid(first, last, DEEP - 0.12, DEEP, floor - 0.34, floor - 0.08, CREAM, True)
    line = -(DEEP - 0.09)
    for s in POSTS:
        solid(s - 0.07, s + 0.07, DEEP - 0.16, DEEP - 0.02, low, EAVE - 0.3, CREAM)
    # the roof, its ends a little inward at the top
    s0, s1 = first - 0.35, last + 0.35
    solid(s0, s1, 0, OUT, EAVE - 0.2, EAVE, CREAM, True)
    solid(first, last, DEEP - 0.17, DEEP, EAVE - 0.42, EAVE - 0.2, CREAM, True)
    ring = [(-OUT, n(s1), EAVE), (-OUT, n(s0), EAVE), (0, n(s0 + 0.4), HIGH),
            (0, n(s1 - 0.4), HIGH)]  # fmt: skip
    f.face(ring, DARK, (-1, 0, 1))
    for s, t, way in ((s0, s0 + 0.4, 1), (s1, s1 - 0.4, -1)):
        f.face([(-OUT, n(s), EAVE), (0, n(s), EAVE), (0, n(t), HIGH)], DARK, (0, way, 0.3))
    face, rise = slope(f, long)
    scales(SHINGLE, DARK, 0.3)(face, box(s0 + 0.42, 0.02, s1 - 0.42, rise - 0.02))
    solid(s0 + 0.35, s1 - 0.35, 0, 0.1, HIGH - 0.05, HIGH + 0.1, WHITE)
    count = 52
    for k in range(count):  # the dentils
        s = first + 0.1 + (last - first - 0.2) * k / (count - 1)
        solid(s - 0.05, s + 0.05, DEEP, DEEP + 0.1, EAVE - 0.33, EAVE - 0.2, WHITE, True)
    # rails: open at the landing and at the ends, where the stairs are
    for s, t in zip(POSTS, POSTS[1:], strict=False):
        t = min(t, LANDING[0]) if s < LANDING[0] else t
        s = max(s, LANDING[1]) if t > LANDING[1] else s
        if t - s > 0.4 and not LANDING[0] <= (s + t) / 2 <= LANDING[1]:
            balustrade(f, (line, n(t) + 0.07), (line, n(s) - 0.07), floor, floor, CREAM, CREAM,
                       0.14, 1.0)  # fmt: skip
    l0, l1, far = LANDING
    solid(l0, l1, DEEP, far, floor - 0.08, floor, BOARDS, True)
    solid(l0, l1, DEEP, far, floor - 0.34, floor - 0.08, CREAM, True)
    edge = far - 0.08
    for p, q in (((l0 + 0.07, DEEP), (l0 + 0.07, edge)), ((l0 + 0.07, edge), (l1 - 0.07, edge)),
                 ((l1 - 0.07, edge), (l1 - 0.07, DEEP))):  # fmt: skip
        balustrade(f, (-p[1], n(p[0])), (-q[1], n(q[0])), floor, floor, CREAM, CREAM, 0.14, 1.0)
    for s in (l0 + 0.07, l1 - 0.07):
        solid(s - 0.07, s + 0.07, edge - 0.07, edge + 0.07, low, floor + 1.08, CREAM)
    # below the floor: boards and lattice, a door, the way to the basement
    under, deep = floor - 0.34, DEEP - 0.1
    solid(first + 0.1, 15.0, 0.4, deep - 0.05, low, under, SHADE)
    solid(16.6, last - 0.1, 0.4, deep - 0.05, low, under, SHADE)
    solid(l0 + 0.1, l1 - 0.1, deep, far - 0.15, low, under, SHADE)
    foot = lambda s, t: ground(*f.at(-t, n(s)))  # noqa: E731
    front = Wall(m, f.at(-deep, n(0)), f.at(-deep, n(long)), {"cream": CREAM, "white": WHITE})
    fields = [(4.2, 6.35), (6.75, 7.5), (8.75, 9.1), (10.35, 10.7), (11.0, 12.7), (13.05, 14.75),
              (16.65, l0), (l1, 19.75)]  # fmt: skip
    edges = [first, *(p for q in fields for p in q), last]
    for s, t in zip(edges[::2], edges[1::2], strict=True):
        for u, v in ((s, min(t, 14.98)), (max(s, 16.55), t)):
            if v > u:
                front.flat(u, v, low, under, "cream", 0.0)
    for s, t in fields:
        z = foot((s + t) / 2, DEEP)
        lattice(f, (-deep, n(s)), (-deep, n(t)), z + 0.3, under, CREAM)
        front.flat(s, t, low, z + 0.3, "cream", 0.005)
    z = foot(9.7, DEEP)
    front.flat(9.2, 10.25, z + 0.02, under - 0.03, "white", 0.03)  # the door, its six panels
    for s in (9.32, 9.78):
        for z0, z1 in ((z + 0.12, z + 0.5), (z + 0.58, z + 1.0), (z + 1.07, under - 0.1)):
            if z1 > z0 + 0.08:
                front.flat(s, s + 0.35, z0, z1, "cream", 0.036)
    z = foot((l0 + l1) / 2, far)
    for p, q in (((l0 + 0.14, far - 0.08), (l1 - 0.14, far - 0.08)),
                 ((l0 + 0.04, DEEP), (l0 + 0.04, far - 0.14)),
                 ((l1 - 0.04, far - 0.14), (l1 - 0.04, DEEP))):  # fmt: skip
        a0, b0 = (-p[1], n(p[0])), (-q[1], n(q[0]))
        lattice(f, a0, b0, z + 0.3, under, CREAM)
        Wall(m, f.at(*a0), f.at(*b0), {"c": CREAM}).flat(0, math.dist(a0, b0), low, z + 0.3, "c")
    # the stairs along the wall
    north, south = turned(f, 1), turned(f, 3)
    for g, s in ((north, n(last)), (south, -n(first))):
        across = (0.05, DEEP) if g is north else (-DEEP, -0.05)
        stairs(g, (s, *across), floor, ground, MATS, True, 0.26)
    # an iron rail before the way to the basement
    z = foot(13.5, 4.0)
    for up in (0.45, 0.9):
        rod(f, (-4.0, n(10.8), z + up), (-4.0, n(17.0), z + up), 0.02, IRON)
    for k in range(5):
        s = 10.8 + 6.2 * k / 4
        solid(s - 0.02, s + 0.02, 3.98, 4.02, z - 0.1, z + 0.92, IRON)


def side(m, a, b, floor, low, ground):
    """The small porch at the south end, over the side door; a and b are its wall's ends."""
    f = frame(m, a, b)
    n0, n1 = 4.0, 9.6  # the scan's, from the quad's corner
    f.solid(-1.7, 0, n0, n1, floor - 0.2, floor, BOARDS, True)
    f.solid(-1.6, -1.5, n0, n1, floor - 0.45, floor - 0.2, CREAM, True)
    f.solid(-1.95, 0, n0 - 0.3, n1 + 0.3, EAVE - 0.25, EAVE, CREAM, True)
    f.face([(-1.95, n0 - 0.3, EAVE), (-1.95, n1 + 0.3, EAVE), (0, n1 + 0.1, 45.6),
            (0, n0 - 0.1, 45.6)], DARK, (-1, 0, 1))  # fmt: skip
    f.face([(-1.95, n0 - 0.3, EAVE), (0, n0 - 0.3, EAVE), (0, n0 - 0.1, 45.6)], DARK, (0, -1, 0.3))
    f.face([(-1.95, n1 + 0.3, EAVE), (0, n1 + 0.3, EAVE), (0, n1 + 0.1, 45.6)], DARK, (0, 1, 0.3))
    posts = (n0 + 0.2, (n0 + n1) / 2, n1 - 0.2)
    for n in posts:
        f.solid(-1.65, -1.35, n - 0.15, n + 0.15, low, floor - 0.2, STONE)
        f.solid(-1.64, -1.36, n - 0.14, n + 0.14, floor, EAVE - 0.25, CREAM)
        f.solid(-1.69, -1.31, n - 0.19, n + 0.19, EAVE - 0.42, EAVE - 0.25, CREAM, True)
    for p, q in zip(posts, posts[1:], strict=False):
        balustrade(f, (-1.5, p + 0.14), (-1.5, q - 0.14), floor, floor, CREAM, CREAM, 0.14)
        lattice(f, (-1.55, q - 0.15), (-1.55, p + 0.15), low + 0.9, floor - 0.45, CREAM)
    balustrade(f, (-1.36, n0 + 0.2), (0, n0 + 0.2), floor, floor, CREAM, CREAM, 0.14)
    stairs(turned(f, 3), (-n1, -1.6, -0.1), floor, ground, MATS, True, 0.27)


def flowers(m, a, b, ground):
    """What stands before the porch: dark bushes at its south end, the low red wall along the drive
    with two red benches on its lawn side, the flower bed at the wall's south end."""
    f, long = frame(m, a, b), math.dist(a, b)
    red = ("leaf", "flower_5b3a3c", "#5b3a3c")
    for s, t, r, high in ((2.2, 3.0, 0.75, 1.1), (3.6, 3.1, 0.8, 1.15), (5.2, 3.0, 0.8, 1.1)):
        at = f.at(-t, long - s)
        garden.bush(m, at, ground(*at) - 0.05, r, high, red)
    (x0, y0), (x1, y1) = WALL
    long, n = math.dist(*WALL), 10
    u = ((x1 - x0) / long, (y1 - y0) / long)
    for k in range(n):  # in lengths, so that it follows the ground
        c = (x0 + u[0] * long * (k + 0.5) / n, y0 + u[1] * long * (k + 0.5) / n)
        z = ground(*c)
        m.box(c, u, (long / n / 2, 0.17), z - 0.3, z + 0.34 + 0.015 * (k % 2), PAINTED)
    for s in SEATS:
        ends = [(x0 + u[0] * q - u[1] * 0.75, y0 + u[1] * q + u[0] * 0.75) for q in (s, s + 1.8)]
        garden.bench(m, *ends, ground(*ends[0]), RED, -1)
    ring = [(BED[0] + 2.3 * math.cos(t), BED[1] + 2.1 * math.sin(t))
            for t in (math.pi * k / 10 for k in range(20))]  # fmt: skip
    garden.bed(m, ring, ground)
    spots = [(BED[0] + r * math.cos(t), BED[1] + r * 0.92 * math.sin(t))
             for r in (2.05, 1.75) for t in (math.pi * k / 26 for k in range(52))]  # fmt: skip
    colours = [("leaf", f"flower_{c}", "#" + c) for c in ("c23a35", "d9713e", "e2b7c0")]
    garden.flowers(m, spots, ground, colours, 0.13)


# the wall along the drive, north end and south end (2020 aerial); the benches, from its north end;
# the middle of the bed round the tree
WALL, SEATS, BED = ((84.35, -131.0), (82.4, -156.0)), (3.2, 14.6), (85.0, -158.3)
PAINTED, RED = ("concrete", "trim_b4625d", "#b4625d"), ("metal", "trim_8f2a30", "#8f2a30")


def lawn(a, b):
    """The grass up to the wall, where the plan's asphalt goes too far."""
    (x0, y0), (x1, y1) = WALL
    return Polygon([(x0, y0), (x1, y1), (x1 + 4.0, y1), (x0 + 3.0, y0)])


def outlines(quad, end):
    """The ground that the porches stand on (under the stairs it goes on); `quad`, `end`:
    the two walls."""
    f, long = frame(None, *quad), math.dist(*quad)
    s = frame(None, *end)
    return unary_union([f.ring(flat(-DEEP, 0.01, long - POSTS[-1], long - POSTS[0])),
                        f.ring(flat(-LANDING[2], 0.01, long - LANDING[1], long - LANDING[0])),
                        s.ring(flat(-1.7, 0.01, 4.0, 12.2))])  # fmt: skip
