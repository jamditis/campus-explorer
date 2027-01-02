"""110 Washington Street (2023): two buildings of four floors on a garage, each bent round a yard.
Outline and heights are the laser scan's. The two sides of the southern building to its yard follow
the photograph (renj.com, renj_110-washington.jpg), whose parapets the scan has in the same places;
all other sides, and the northern building, repeat that scheme: UNVERIFIED. The same photograph
shows black lamp posts in the court; where each of them stands is UNVERIFIED."""

import math

import looks
from hand.royal import GLASS, Face, footprint_of, volume
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient
from shapes import cdt

IDS = {"1238387571", "1238387572"}
LOW = 38.7
FLOORS = [4.3, 7.65, 10.95, 14.25]
TOP, BAY = 18.4, 19.3
MATS = {
    "wall": looks.material("stucco", "#dcdddc"),
    "brick": looks.material("brick", "#b87052"),
    "stone": looks.paint("#cfc6b6"),
    "cap": looks.paint("#8b8783", "metal"),
    "pale": looks.paint("#e6e6e3"),
    "frame": looks.paint("#4d5254", "metal"),
    "iron": looks.paint("#2e3133", "metal"),
    "grey": looks.paint("#b6b9b9", "metal"),
    "door": looks.paint("#dadbd8"),
    "glass": GLASS,
}
ROOF = ("plaster", "roof_d3d3cf", "#d3d3cf")
FLOOR = ("concrete", "roof_bdb9b0", "#bdb9b0")


def windows(w, cols, floors=FLOORS):
    """Columns of windows [(middle, lights)], each with a pale sill, a grille beside some."""
    for s, n in cols:
        h = {1: 0.42, 2: 0.8, 3: 1.2}[n]
        for z in floors:
            w.win(s - h, s + h, z + 0.85, z + 2.55, n, 0.45)
            w.flat(s - h - 0.05, s + h + 0.05, z + 0.73, z + 0.85, "pale", 0.03)
            if n == 2:
                w.flat(s + h + 0.3, s + h + 0.85, z + 0.95, z + 1.5, "grey", 0.02)


def skin(w, brick, top):
    n = w.len
    w.flat(0, n, 3.9, brick, "brick")
    w.flat(0, n, brick, top, "wall")
    w.slab(0, n, brick - 0.06, brick + 0.12, 0.06, "stone")
    w.flat(0, n, 17.35, 17.43, "grey", 0.015)
    w.slab(0, n, top - 0.12, top + 0.03, 0.1, "cap", back=-0.3)


def bay(m, w, a, b, cols):
    """A forward part: brick for two floors, a higher parapet."""
    f = w.part(a, b, 0.6)
    skin(f, FLOORS[2], BAY)
    windows(f, cols)
    for s, turn in ((0, -1), (f.len, 1)):
        for z0, z1, mat in ((3.9, FLOORS[2], "brick"), (FLOORS[2], BAY, "wall")):
            face = [f.at(s, z0), f.at(s, z0, -0.6), f.at(s, z1, -0.6), f.at(s, z1)]
            m.poly(face[::turn], MATS[mat])
    v = Face(m, f.at(f.len, 0, -0.9)[:2], f.at(0, 0, -0.9)[:2], LOW, MATS)
    v.flat(0, v.len, TOP - 0.6, BAY, "wall")


def side(m, bays, cols):
    """A side with its forward parts [(from, to, columns)] and the columns between them."""

    def draw(w):
        skin(w, FLOORS[1], TOP)
        windows(w, cols)
        for a, b, own in bays:
            bay(m, w, a, b, own)

    return draw


def entrance(m, w, a, b):
    """The white tower over the door: a deep field with two columns of windows between its piers."""
    f = w.part(a, b, 0.9)
    n = f.len
    for p, q in ((0, 1.6), (n - 1.6, n)):
        f.flat(p, q, 3.0, 19.0, "wall")
        f.flat(p, q, -1.0, 3.0, "brick")
    f.flat(0, n, 17.4, 20.3, "wall")
    f.slab(0, n, 20.2, 20.4, 0.12, "cap", back=-3.0)
    g = w.part(a + 1.6, b - 1.6, 0.35)
    g.flat(0, g.len, -1.0, 17.4, "wall")
    for s in (g.len * 0.25, g.len * 0.75):
        for z in FLOORS[1:]:
            g.win(s - 0.8, s + 0.8, z + 0.85, z + 2.55, 2, 0.45)
    g.win(0.5, g.len - 0.5, 4.7, 6.7, 6, 0)
    g.win(0.5, g.len - 0.5, -0.1, 3.0, 5, 0.75, frame="iron")
    g.slab(-0.6, g.len + 0.6, 3.25, 3.5, 2.4, "iron")
    for s, turn in ((1.6, 1), (n - 1.6, -1)):
        face = [f.at(s, -1), f.at(s, -1, -0.55), f.at(s, 17.4, -0.55), f.at(s, 17.4)]
        m.poly(face[::turn], MATS["wall"])
    for s, turn in ((0, -1), (n, 1)):
        face = [f.at(s, -1), f.at(s, -1, -0.9), f.at(s, 20.3, -0.9), f.at(s, 20.3)]
        m.poly(face[::turn], MATS["wall"])
        up = [f.at(s, TOP - 1, -0.9), f.at(s, TOP - 1, -3), f.at(s, 20.3, -3), f.at(s, 20.3, -0.9)]
        m.poly(up[::turn], MATS["wall"])
    v = Face(m, f.at(n, 0, -3)[:2], f.at(0, 0, -3)[:2], LOW, MATS)
    v.flat(0, v.len, TOP - 1, 20.3, "wall")


def garage(ways, z1=2.55):
    """The base: brick with pale lines, the garage's long openings under a brick parapet."""

    def draw(w):
        n = w.len
        w.pierced(-3.2, 5.0, [(a, b, z, z1) for a, b, z in ways], "brick", 6.0)
        for z in (3.05, 4.25):
            w.slab(0, n, z, z + 0.12, 0.05, "stone", ends=False)
        w.slab(-0.05, n + 0.05, 4.95, 5.12, 0.1, "stone", back=-0.35)

    return draw


def inside(m, p, q, ways, z1=2.55):
    """The garage wall p to q as it is seen from inside, open where the garage is open."""
    n = math.dist(p, q)

    def part(a, b, low, top):
        (ax, ay), (bx, by) = ([p[k] + (q[k] - p[k]) * s / n for k in (0, 1)] for s in (a, b))
        low, top = LOW + low, LOW + top
        m.poly([(bx, by, low), (ax, ay, low), (ax, ay, top), (bx, by, top)], FLOOR)

    s = 0.0
    for a, b, z in ways:
        part(s, a, -0.3, 3.0)
        part(a, b, -0.3, z)
        part(a, b, z1, 3.0)
        s = b
    part(s, n, -0.3, 3.0)


def rhythm(m):
    """The scheme of the two known sides, on a wall of any length."""

    def draw(w):
        n = w.len
        if n < 9:
            side(m, [], [(n / 2, 2)] if n > 3 else [])(w)
            return
        k = max(1, round(n / 14.0))
        bays, cols, each = [], [], n / k
        for i in range(k):
            a = each * (i + 0.3)
            b = each * (i + 0.75)
            bays.append((a, b, [((b - a) * 0.27, 3), ((b - a) * 0.73, 3)]))
            cols += [(each * (i + 0.15), 2), (each * (i + 0.87), 2)]
        side(m, bays, cols)(w)

    return draw


def openings(w):
    n = w.len
    if n < 9:
        garage([])(w)
        return
    k = max(1, round(n / 11.0))
    garage([(n * i / k + 0.9, n * (i + 1) / k - 0.9, 0.9) for i in range(k)])(w)


BASE = [(-284.63, -540.14), (-279.55, -543.24), (-226.99, -476.49), (-245.39, -418.14),
        (-256.53, -421.48), (-254.9, -422.86), (-269.1, -441.14), (-257.41, -477.24),
        (-290.55, -517.5)]  # fmt: skip
UPPER = [
    (-256.3, -474.6),
    (-289.3, -517.4),
    (-284.4, -537.0),
    (-279.6, -541.6),
    (-230.8, -479.0),
    # fmt: skip
    (-231.2, -474.0),
    (-242.0, -438.2),
    (-248.5, -434.9),
    (-263.4, -436.9),
    (-266.8, -444.6),
]
BASE2 = [(-267.65, -358.12), (-270.62, -352.36), (-298.87, -366.74), (-285.25, -393.31),
         (-294.3, -404.96), (-289.83, -408.37), (-299.4, -420.36), (-298.42, -440.83),
         (-295.08, -452.67), (-283.25, -449.36), (-285.67, -440.97), (-275.18, -427.22),
         (-274.12, -428.02), (-268.69, -420.91), (-267.01, -422.18), (-263.37, -419.89),
         (-256.85, -425.34), (-254.93, -422.86), (-261.49, -417.5), (-258.0, -413.25),
         (-258.9, -410.44), (-248.47, -407.11), (-264.57, -357.15)]  # fmt: skip
UPPER2 = [(-291.2, -363.4), (-280.9, -393.4), (-281.5, -399.6), (-299.0, -421.6), (-298.3, -440.4),
          (-296.4, -446.8), (-286.6, -443.6), (-255.3, -403.6), (-254.6, -398.0), (-267.9, -358.6),
          (-271.0, -352.6)]  # fmt: skip

LAMPS = [(-281.5, -470.0), (-290.0, -466.0), (-269.0, -462.0), (-278.0, -487.0)]  # in the court


def footprint():
    return footprint_of(BASE, BASE2)


def ccw(ring):
    return list(orient(Polygon(ring)).exterior.coords)[:-1]


def build(m, p):
    # the two sides of the photograph: the long one with the entrance, and the arm left of it
    front = Face(m, UPPER[0], UPPER[1], LOW, MATS)
    side(
        m,
        [(24.0, 29.4, [(2.7, 3)]), (34.0, 44.6, [(3.0, 3), (7.6, 3)]), (48.4, 53.4, [(3.1, 2)])],
        # fmt: skip
        [(1.6, 2), (5.0, 3), (18.6, 2), (21.8, 3), (30.7, 1), (32.7, 2), (46.0, 1)],
    )(front)
    entrance(m, front, 7.2, 16.8)
    arm = Face(m, UPPER[9], UPPER[0], LOW, MATS)
    side(m, [(4.6, 13.2, [(2.6, 3), (6.4, 3)]), (18.0, 23.2, [(2.5, 3)]), (26.4, 30.6, [(2.0, 3)])],
         [(2.6, 2), (14.4, 1), (16.4, 2), (24.8, 2)])(arm)  # fmt: skip
    ring = ccw(BASE)
    edges = dict(zip(ring, [*ring[1:], ring[0]], strict=True))
    a, b, c = BASE[6], BASE[7], BASE[8]
    w = Face(m, a, b, LOW, MATS)
    ways = [(3.6, 12.0, -0.2), (13.2, 21.0, -0.2), (22.2, 29.4, -0.1), (30.4, 36.0, 0.0)]
    garage(ways)(w)
    open_ = {a: ways}
    w.flat(1.2, 2.3, -0.9, 1.4, "door", 0.03)
    w = Face(m, b, c, LOW, MATS)
    f = w.part(13.6, w.len)
    ways = [(1.2, 9.4, -0.2), (11.0, 17.6, 0.6), (18.8, 26.0, 0.8), (27.2, 34.0, 0.9)]
    garage(ways)(f)
    open_[b] = [(s + 13.6, t + 13.6, z) for s, t, z in ways]
    w.flat(0, 4.7, -1.6, 5.0, "brick")
    w.slab(0, 4.7, 4.25, 4.37, 0.05, "stone")
    with m.inferred():
        for p0, p1 in edges.items():
            if p0 not in (a, b):
                openings(Face(m, p0, p1, LOW, MATS))
        ring2 = ccw(BASE2)
        for p0, p1 in zip(ring2, [*ring2[1:], ring2[0]], strict=True):
            openings(Face(m, p0, p1, LOW, MATS))
        any_ = rhythm(m)
        head = side(m, [(15.0, 24.5, [(2.6, 3), (6.9, 3)])], [(11.4, 2), (13.6, 1), (26.3, 2)])
        volume(m, LOW, [(q, False if k in (0, 9) else any_) for k, q in enumerate(UPPER)], 3.9, TOP,
               MATS, ROOF, 0.6, "cap")  # fmt: skip
        volume(
            m,
            LOW,
            [(q, head if k == 2 else any_) for k, q in enumerate(UPPER2)],
            3.9,
            TOP,
            MATS,
            ROOF,
            0.6,
            "cap",
        )
        entrance(m, Face(m, UPPER2[2], UPPER2[3], LOW, MATS), 0.5, 9.5)
        u, v = (0.626, 0.78), (-0.78, 0.626)
        for x, y, z in ((-254.0, -486.0, 20.6), (-250.4, -482.0, 20.0), (-275.7, -406.0, 21.0)):
            m.box((x, y), v, (2.9, 1.9), LOW + 17.8, LOW + z, MATS["grey"])
        for k in range(9):
            m.box((-277 + u[0] * 5.4 * k, -526 + u[1] * 5.4 * k), u, (0.8, 0.6), LOW + 17.8,
                  LOW + 18.9, MATS["grey"])  # fmt: skip
    for r in (ccw(BASE), ccw(BASE2)):
        with m.inferred():  # the garage's walls as they are seen from inside
            for start, end in zip(r, [*r[1:], r[0]], strict=True):
                inside(m, start, end, open_.get(start, []))
        for t in cdt(Polygon(r)):
            m.poly([(*q, LOW + 4.3) for q in t], FLOOR)
            with m.inferred():  # the garage behind the openings: its floor, and the floor above it
                m.poly([(*q, LOW - 0.31) for q in t], FLOOR)
                m.poly([(*q, LOW + 3.01) for q in t[::-1]], FLOOR)
    props = getattr(p, "props", None)
    if props:
        for q in LAMPS:
            props.put("lamp_walk", *q, 0.0, always=True)
