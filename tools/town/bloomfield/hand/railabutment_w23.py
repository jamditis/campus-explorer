"""No house: the end of the railway's concrete bridge over Washington Street. The pavement goes on
under it between heavy square piers with rounded heads; over them a beam with a rusty steel bracket
and a parapet with a row of small pierced diamonds. Behind the pavement a retaining wall and a
sloped wing wall of grey stone blocks with grass (seen in the street, October 2026). Outline and
height are the laser scan's. UNVERIFIED: how thick the piers and how deep the beam are, where the
bracket and the wing wall's slope begin, the size and number of the diamonds."""

import math

import looks
from facade import Wall
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from shapes import cdt

ID = "s-259_-337"
FOOT, TOP = 36.4, 43.3
A, B = (-261.3, -339.22), (-258.17, -350.14)
E, F = (-253.43, -347.22), (-256.15, -337.74)
SOFFIT, DECK, RAIL = 40.7, 42.2, 43.2  # the beam's foot, the top of the slab, the parapet's top
PIER = 1.0  # a pier's side
BACK, STONE = 5.0, 5.6  # from the kerb: the wall behind the pavement, where the stone begins
LOW = 39.6  # where the wing wall ends
MATS = {
    "wall": looks.material("concrete", "#8a857b"),
    "trim": looks.material("concrete", "#97928a"),
    "stone": looks.material("block", "#8d8c86"),
    "rust": looks.paint("#6d3f38", "metal"),
}
SOIL = ("grass", "abutment_grass", "#66794b")


def spot(s, d):
    """`s` metres along the kerb from the corner F, `d` metres back from it."""
    return Wall(None, F, A, MATS).at(s, 0, -d)[:2]


WIDE, LONG, SHORT = math.dist(F, A), math.dist(A, B), math.dist(E, F)


def piers():
    """The middles of the four piers: two at the kerb, two at the back of the pavement."""
    h = PIER / 2
    return [(s, d) for s in (h, WIDE - h) for d in (h, BACK)]


def passage():
    """The pavement's way through."""
    return Polygon([spot(*q) for q in ((0, 0), (WIDE, 0), (WIDE, BACK), (0, BACK))])


def footprint():
    h = PIER / 2
    feet = [
        Polygon([spot(s + i * h, d + j * h) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        for s, d in piers()
    ]
    bank = Polygon([spot(0, BACK), spot(WIDE, BACK), B, E])
    return unary_union([bank, *feet])


def plaza():
    return passage().difference(footprint())


def green():
    """The lawn round the wing wall's end, which the plan leaves out with the building."""
    return Polygon([spot(0, 0), A, B, (-255.9, -349.49), E]).buffer(0.5).difference(footprint())


def parapet(w):
    """A wall 0.25 m thick on the beam, with diamonds that show the sky."""
    a, b, deep = PIER, w.len - PIER, 0.25
    n = max(1, round((b - a) / 0.62))
    mid, r = (DECK + RAIL) / 2 - 0.05, 0.17
    holes = [
        [(s, mid - r), (s + r, mid), (s, mid + r), (s - r, mid)]
        for s in (a + (b - a) * (k + 0.5) / n for k in range(n))
    ]
    sheet = box(a, DECK, b, RAIL - 0.12).difference(unary_union([Polygon(q) for q in holes]))
    for t in cdt(sheet):
        w.m.poly([w.at(*q) for q in t], MATS["wall"])
        w.m.poly([w.at(*q, -deep) for q in reversed(t)], MATS["wall"])
    for q in holes:
        for c, e in zip(q, q[1:] + q[:1], strict=True):
            w.m.poly([w.at(*c), w.at(*c, -deep), w.at(*e, -deep), w.at(*e)], MATS["wall"])
    w.slab(a, b, RAIL - 0.12, RAIL, 0.06, "trim", back=-deep - 0.06)


def head(m, s, d):
    """A pier's rounded head."""
    h, rows = PIER / 2 + 0.05, []
    for k in range(6):
        t = math.pi / 2 * k / 5
        g, z = h * max(math.cos(t), 0.12), TOP + 0.15 + 0.42 * math.sin(t)
        rows.append([(*spot(s + i * g, d + j * g), z) for i, j in
                     ((-1, -1), (1, -1), (1, 1), (-1, 1))])  # fmt: skip
    for low, high in zip(rows, rows[1:], strict=False):
        for k in range(4):
            j = (k + 1) % 4
            m.poly([low[k], low[j], high[j], high[k]], MATS["trim"])
    m.poly(rows[-1], MATS["trim"])
    m.poly(rows[0][::-1], MATS["trim"])


def build(m, p):
    front = Wall(m, F, A, MATS)
    a, b = spot(WIDE, BACK), spot(0, BACK)  # the ends of the wall behind the pavement
    sides = [front, Wall(m, A, a, MATS), Wall(m, b, F, MATS)]
    k, n = spot(WIDE, STONE), spot(0, STONE)
    m.prism([a, k, n, b], FOOT, DECK, MATS["wall"])
    ring = [F, A, a, b]
    m.poly([(*q, SOFFIT) for q in reversed(ring)], MATS["wall"])
    m.poly([(*q, DECK) for q in ring], MATS["trim"])
    for w in sides:
        w.flat(0, w.len, SOFFIT, DECK, "wall")
        w.slab(0, w.len, DECK - 0.15, DECK, 0.07, "trim")
    with m.inferred():
        for w in sides:
            parapet(w)
        for s, d in piers():
            m.box(spot(s, d), front.u, (PIER / 2 + 0.03,) * 2, FOOT, TOP + 0.15, MATS["wall"])
            head(m, s, d)
        front.slab(2.3, 2.5, SOFFIT + 0.1, SOFFIT + 0.95, 0.35, "rust")
        front.slab(1.9, 2.9, SOFFIT + 0.85, SOFFIT + 1.0, 0.5, "rust")
        bank = [(k, DECK), (B, LOW), (E, LOW), (n, DECK)]
        m.poly([(*q, z) for q, z in bank], SOIL)
        for (c, zc), (e, ze) in zip(bank, bank[1:], strict=False):
            m.poly([(*c, FOOT), (*e, FOOT), (*e, ze), (*c, zc)], MATS["stone"])
