"""The apartment house of 2014 on Park Street (looks/-2_0.json). Its street front stands two metres
before the house and is a storey lower: under each pair of its brick gables a pair of windows,
between them cream boxes, and one large gable that goes up through the fifth floor. The house
behind has a steep roof as a rim round a flat deck, with small gables on every side, open balconies
one over the other under gables on its west side and cream ones at its north-west corner.

From the street photographs of 2018 that the look names; places of the gables from the 2020 aerial,
heights from the 2023 scan. UNVERIFIED: the ground floor, the back, how deep the balconies
of the west side are, and its lower floors."""

import json
from pathlib import Path

import build as town
import garden
import houses
import looks
import sides
from facade import Wall
from shapely.geometry import LineString, Polygon

ID = "1289202474"
LOOKS = Path(__file__).parent.parent / "looks" / "-2_0.json"
# the house without its street front: south-west, south-east, north-east, north-west ...
HOUSE = [(-216.0, 87.2), (-176.2, 89.9), (-177.8, 121.4), (-225.7, 119.9), (-224.2, 110.4),
         (-219.4, 107.6)]  # fmt: skip
STRIP = [(-219.5, 119.9), (-181.7, 121.0), (-181.7, 123.3), (-219.5, 122.1)]
LOW, EAVES = 12.6, 15.4  # of the street front, of the house
FLOORS = (3.7, 6.6, 9.5, 12.4)
CREAM, SHINGLE = ("stucco", "#dccdb4"), "#4a4d52"
SMALL = (4.2, 11.4, 18.5, 33.4)  # the gables of the street front, metres from its east end
BIG = 26.7


def footprint():
    return Polygon(HOUSE).union(Polygon(STRIP)).buffer(0)


def rim(m, low, mats):
    """Roof planes that climb from the eaves to the edge of a flat deck, 4.6 m in."""
    pts, n = HOUSE, len(HOUSE)

    def offset(d):
        out = []
        for k in range(n):
            rows = []
            for q, r in ((pts[k - 1], pts[k]), (pts[k], pts[(k + 1) % n])):
                far = ((r[0] - q[0]) ** 2 + (r[1] - q[1]) ** 2) ** 0.5
                nx, ny = (r[1] - q[1]) / far, -(r[0] - q[0]) / far  # outward
                rows.append((nx, ny, nx * q[0] + ny * q[1] + d))
            (e, f, g), (h, i, j) = rows
            det = e * i - f * h
            out.append(((g * i - f * j) / det, (e * j - g * h) / det))
        return out

    o, i = offset(0.45), offset(-4.6)
    z0, z1 = low + EAVES, low + EAVES + 3.7
    for k in range(n):
        j = (k + 1) % n
        m.poly([(*o[k], z0), (*o[j], z0), (*i[j], z1), (*i[k], z1)], mats["shingle"])
        m.poly([(*o[k], z0 - 0.35), (*o[j], z0 - 0.35), (*o[j], z0), (*o[k], z0)], mats["trim"])
        m.poly([(*i[k], z1), (*i[j], z1), (*i[j], z1 - 1.2), (*i[k], z1 - 1.2)], mats["shingle"])
    m.poly([(*q, z1 - 1.2) for q in i], mats["shingle"])
    m.poly([(*q, z0 - 0.35) for q in o][::-1], mats["trim"])


def gable(w, s, half, z, rise, back, out=0.05, vent=False):
    """A gable on the wall `w` round `s`: its face, its two slopes back into the roof behind, the
    white boards along them; `vent`: a white half circle in it."""
    m, mats, over = w.m, w.mats, 0.4
    m.poly([w.at(s - half, z, out), w.at(s + half, z, out), w.at(s, z + rise, out)], mats["wall"])
    k = rise / half
    e, f = out + over, z - k * 0.12
    for d in (-1, 1):
        foot, tip = (s + d * (half + 0.12), f + 0.12), (s, z + rise + 0.12)
        q = [w.at(*foot, e), w.at(*tip, e), w.at(*tip, -back), w.at(*foot, -back)]
        m.poly(q[::-1] if d > 0 else q, mats["shingle"])
        under = [(x, y, h - 0.06) for x, y, h in q]
        m.poly(under[::-1] if d < 0 else under, mats["trim"])
        edge = [w.at(foot[0], foot[1] - 0.3, e), w.at(s, tip[1] - 0.34, e), w.at(*tip, e),
                w.at(*foot, e)]  # fmt: skip
        m.poly(edge if d < 0 else edge[::-1], mats["trim"])
    if vent:
        sides.ring(w, s, z + 0.2, 0.0, 0.8, "trim", n=8, out=out + 0.03)


def box(w, s, wide, z0, z1, row, look, deep=0.35):
    """A cream box on the street front with its window, a white cornice over it."""
    m, a, b = w.m, s - wide / 2, s + wide / 2
    f = Wall(m, w.at(a, 0, deep)[:2], w.at(b, 0, deep)[:2], w.mats | {"wall": w.mats["cream"]})
    f.mats.pop("shutter", None)
    sides.strip(f, z0, z1, [(wide / 2, row, {"h": 1.65})], look, 2, floor=0.15)
    for c, d in ((0, 0), (wide, 1)):
        q = [f.at(c, z0, -deep), f.at(c, z0, 0), f.at(c, z1, 0), f.at(c, z1, -deep)]
        m.poly(q[::-1] if d else q, w.mats["cream"])
    m.poly([w.at(a, z0, 0), w.at(b, z0, 0), w.at(b, z0, deep), w.at(a, z0, deep)], w.mats["cream"])
    f.slab(-0.12, wide + 0.12, z1 - 0.2, z1 + 0.05, 0.14, "trim", back=-deep)


def balcony(w, s0, s1, z, deep, solid):
    """A balcony: a cream front, or a white edge with dark rails."""
    if solid:
        w.slab(s0, s1, z - 0.25, z + 1.0, deep, "cream")
        return
    w.slab(s0, s1, z - 0.3, z, deep, "trim")
    for h in (0.1, 0.98):
        w.slab(s0, s1, z + h, z + h + 0.05, deep - 0.05, "iron", back=deep - 0.1)
    n = int((s1 - s0) / 0.16)
    for k in range(n + 1):
        s = s0 + (s1 - s0) * k / n
        w.flat(s - 0.012, s + 0.012, z, z + 1.0, "iron", deep - 0.07)


def street(m, w, low, look):
    """What stands on the street front: the cream boxes, the gables, the large one."""
    z3, z4 = low + FLOORS[2], low + LOW
    for s, wide, kind in (
        (1.15, 2.25, "sash"),
        (7.8, 3.2, "pair"),
        (14.95, 3.2, "pair"),
        (21.55, 1.9, "sash"),
        (31.0, 1.0, "sash"),
        (36.55, 2.2, "sash"),
    ):
        box(w, s, wide, z3, z4, kind, look)  # fmt: skip
    # an open entrance for cars at the left, brick planters with small trees along the front, a
    # bench before the shops without an awning (seen in the street, October 2026); how wide they are
    # and where each stands is a guess
    with m.inferred():
        w.flat(1.5, 6.1, low - 0.1, low + 2.9, "iron", 0.02)
        w.slab(1.35, 6.25, low + 2.9, low + 3.15, 0.06, "trim")
        soil = looks.paint("#4d6636")
        for a, b in ((2.4, 5.2), (6.6, 7.5), (16.9, 18.4), (25.8, 27.1), (36.2, 37.6)):
            mid = w.at((a + b) / 2, 0, 1.0)[:2]
            m.box(mid, w.u, ((b - a) / 2, 0.3), low - 0.3, low + 0.55, w.mats["wall"])
            m.box(mid, w.u, ((b - a) / 2 - 0.12, 0.2), low + 0.5, low + 0.75, soil)
            if a > 6:  # a small tree in each but the one before the cars' entrance
                m.box(mid, w.u, (0.04, 0.04), low + 0.5, low + 1.7, looks.paint("#6a5847", "wood"))
                garden.bush(m, mid, low + 1.5, 0.55, 1.3)
        garden.bench(m, w.at(28.4, 0, 0.9)[:2], w.at(30.2, 0, 0.9)[:2], low, garden.IRON, 1)
        sheets = [looks.paint(c) for c in ("#d8d2bf", "#b9c7cf", "#cf9f7a", "#c8cfae")]
        for k in range(12):  # what hangs in the three shop windows, without words
            s, z = 7.95 + 0.72 * k + 0.3 * (k // 4), low + 0.8 + 0.5 * (k * 7 % 3) / 2
            q = [w.at(s, z, -0.09), w.at(s + 0.42, z, -0.09), w.at(s + 0.42, z + 0.6, -0.09),
                 w.at(s, z + 0.6, -0.09)]  # fmt: skip
            m.poly(q, sheets[k * 3 % 4])
    # its own low roof, up to the wall of the house behind
    q = [w.at(-0.3, z4, 0.35), w.at(w.len + 0.3, z4, 0.35), w.at(w.len + 0.3, z4 + 0.9, -2.2),
         w.at(-0.3, z4 + 0.9, -2.2)]  # fmt: skip
    m.poly(q, w.mats["shingle"])
    w.slab(-0.3, w.len + 0.3, z4 - 0.22, z4, 0.35, "trim")
    for s, far in ((-0.3, 0), (w.len + 0.3, 1)):
        tri = [w.at(s, z4, -2.2), w.at(s, z4, 0.35), w.at(s, z4 + 0.9, -2.2)]
        m.poly(tri[::-1] if far else tri, w.mats["wall"])
    for s in SMALL:
        gable(w, s, 1.95, z4 - 0.15, 1.95, 2.3)
    # the large gable: the fifth floor between two short walls
    top, half = low + 15.0, 3.75
    f = Wall(m, w.at(BIG - half, 0, 0.06)[:2], w.at(BIG + half, 0, 0.06)[:2], w.mats)
    sides.strip(f, z4 - 0.2, top, [(k, "pair", {"h": 1.6}) for k in (1.6, 5.9)], look, 2)
    for c, far in ((0, 0), (f.len, 1)):
        q = [f.at(c, z4 - 0.2, -2.3), f.at(c, z4 - 0.2), f.at(c, top), f.at(c, top, -2.3)]
        m.poly(q[::-1] if far else q, w.mats["wall"])
    gable(f, half, half, top, 3.1, 5.6, 0.0)


def build(m, p):
    b = next((q for q in p.d["buildings"] if q["id"] == ID), None)
    if b is None:
        return
    known, low = json.loads(LOOKS.read_text())[ID], b["low"]
    road = p.shape("road")
    near = LineString(p.own.ROUTE).distance(Polygon(HOUSE)) < 300
    detail = 2 if near else 1
    extra = {
        "shingle": ("shingle", "roof_" + SHINGLE[1:], SHINGLE),
        "cream": looks.material(*CREAM),
        "iron": looks.paint("#26282a", "metal"),
        "tan": looks.material("stucco", "#a89a86"),
        "shutter": ("wood", "trim_" + known["shutters"][1:], known["shutters"]),
    }
    row = {k: v for k, v in b.items() if k not in ("parts", "body", "chimneys", "dormers")}
    strip = {k: v for k, v in known.items() if k not in ("shops", "windows")} | known["strip"]
    mats = None
    for pts, top, says in ((HOUSE, EAVES, known), (STRIP, LOW, strip)):
        one = row | {"body": [[[*pts, pts[0]], low + top]]}
        look = looks.of(one, says)
        look["mats"] = mats = look["mats"] | extra
        town.block(m, p, one, says, look, [], road, detail)
    rim(m, low, mats)
    street(m, houses.Wall(m, STRIP[2], STRIP[3], mats), low, strip)
    face = lambda i: houses.Wall(m, HOUSE[i], HOUSE[(i + 1) % len(HOUSE)], mats)  # noqa: E731
    east, north, south, west = face(1), face(2), face(0), (face(3), face(5))
    z = low + EAVES
    for y in (100.3, 113.0):
        gable(east, (y - HOUSE[1][1]) / east.u[1], 2.4, z - 0.3, 2.3, 3.6)
    for x in (-208.7, -202.0, -194.6, -186.9):
        gable(south, (x - HOUSE[0][0]) / south.u[0], 1.95, z - 0.3, 1.95, 3.2)
    # the cream box over the recess at the north-east corner, on the fifth floor
    box(north, 5.0, 2.0, low + 12.65, z - 0.35, "sash", known, 0.06)
    for k in FLOORS[1:]:  # the balconies at the north-west corner
        balcony(north, north.len - 5.6, north.len - 0.6, low + k, 1.9, True)
    for n, (w, y) in enumerate(((west[0], 114.6), (west[1], 103.6), (west[1], 94.0))):
        s = (y - w.a[1]) / w.u[1]
        for k in FLOORS:  # seen over the roofs before them: the two upper floors
            with m.inferred(lambda mat, k=k: k < FLOORS[2]):
                balcony(w, s - 2.1, s + 2.1, low + k, 1.6, False)
                if n == 2:  # at the south-west corner a solid tan box stands out at the right
                    w.slab(s + 0.05, s + 1.75, low + k - 0.3, low + k + 1.15, 2.35, "tan", back=1.5)
        for e in (-2.1, 1.75):  # the brick piers up to the gable
            w.slab(s + e, s + e + 0.35, low + FLOORS[0] - 0.3, z - 0.2, 1.6, "wall", back=1.25)
            w.flat(s + e, s + e + 0.35, low + FLOORS[0] - 0.3, z - 0.2, "wall", 1.25)
        w.slab(s - 2.1, s + 2.1, z - 0.5, z - 0.2, 1.6, "trim")
        gable(w, s, 2.3, z - 0.25, 2.2, 3.4, 1.6, vent=True)
