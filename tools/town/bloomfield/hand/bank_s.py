"""The brownstone bank with a broad octagonal corner in Glen Ridge: the high splayed lintels over
its first-floor windows, the porch with its steep hipped roof and the stair inside it, two stone
chimneys and the roof that runs over the corner in one, from a photograph of 1978-79 and the aerial
of 2020 (both chimneys throw their shadow on the side road). Rock-faced blocks, iron grilles, the
grey plaster block behind the house, the small porches of both long sides and the open roof over
the drive: seen in the street and from the air, October 2026. The house itself is the one of its
look (looks/-4_2.json). UNVERIFIED: the sizes of these parts, the number of the windows of the
south-west side, the window beside the door, the posts of the drive roof, the outline of the beds,
what grows in them, the places of the lamp post and the two letter boxes."""

import json
import math
from pathlib import Path

import garden
import houses
import letters
import looks
import porches
import sides
from facade import Wall
from forms import turned
from mesh import normal
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
from shapes import areas, cdt

ID = "1427130138"
PLAN = json.loads((Path(__file__).parents[1] / "plan.json").read_text())["buildings"]
ROW = next(b for b in PLAN if b["id"] == ID)
STONE = looks.paint("#98827a")
PALE = looks.paint("#dccfb4")
PLASTER, FOOT = ["stucco", "#cfcec9"], ["brownstone", "#9a7263"]
TONES = [looks.material("brownstone", c)
         for c in ("#b38a7a", "#a27a6c", "#c29a88", "#957064", "#b99182", "#d6bbaa")]  # fmt: skip
JOINT = looks.paint("#c6b6a8")
# the long stones of the flat arches: painted, or Rock would lay them in blocks
FAN = [looks.paint(looks.muted(c)) for c in ("#ab8374", "#a27a6c", "#b38a7a", "#9b7467")]
TAN = looks.paint("#c8b799", "wood")
# beds of bark, x to the front street, y to the side street: along the house, round the plane tree
BEDS = (
    (
        (26.7, 29.6, 6.5, 14.2),
        (13.6, 26.7, 10.8, 14.2),
        (23.8, 26.7, 0.0, 1.3),
        (12.0, 18.4, 0.0, 1.3),
    ),
    ((30.9, 33.4, 3.3, 6.9),),
)
SHRUBS = [
    (28.6, 8.0),
    (28.7, 9.3),
    (28.4, 10.7),
    (27.4, 12.1),
    (26.0, 12.6),
    (24.5, 12.4),
    (22.9, 12.5),
    (19.6, 12.4),
    (18.2, 12.6),
    (16.7, 12.3),
    (15.2, 12.5),
    (25.9, 0.5),
    (24.6, 0.6),
    (17.4, 0.5),
    (15.9, 0.6),
    (14.3, 0.5),
    (12.8, 0.6),
]
DARK_ROOF, TIN = "#4b4d50", looks.paint("#4a4644")
UNIT, NAVY = looks.paint("#dfe0de", "metal"), looks.paint("#1f3358", "metal")
WHITE = looks.paint("#f1f0ec")
BLOCK = (6.0, 9.5, 0.0, 13.4)  # the plaster block, as in the look
DRIVE = (0.0, 6.0, 0.0, 6.5, 4.3)  # the open roof over the lane behind it, and its height
HIGH = 0.82  # the lintels
PORCH = (1.6, 6.4, 2.7)  # from, to along the front, and how deep
FLUE = looks.paint("#2c2927")
KERB = 0.35  # the low stone wall under its posts
# its middle, its top (about a metre over the ridge), half its length and width
CHIMNEY = (21.7, 8.9, 11.4, 0.6, 0.55)
SECOND = (17.2, 8.5, 10.9, 0.42, 0.36)  # farther back: its place from its shadow of 2020
LAMP = ("glass", "window_lamp", "#d9d3bd")
UNSEEN = ("front", "left")
PLANE = (-622.1, 382.9)  # the tree of the scan at the corner
OPENINGS = ("trim", "window", "door", "garage")


class Rock:
    """A mesh that lays every upright face of brownstone in rock-faced blocks of many tones before
    pale joints, in one pattern round the whole house."""

    def __init__(self, m):
        self.mesh = m

    def __getattr__(self, name):
        return getattr(self.mesh, name)

    def box(self, c, ux, half, z0, z1, mat, bottom=False, top=True):
        v = (-ux[1], ux[0])
        ring = [tuple(c[i] + ux[i] * half[0] * s + v[i] * half[1] * t for i in (0, 1))
                for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]  # fmt: skip
        self.prism(ring, z0, z1, mat, bottom, top)

    def prism(self, ring, z0, z1, mat, bottom=False, top=True):
        if not Polygon(ring).exterior.is_ccw:
            ring = ring[::-1]
        for a, b in zip(ring, [*ring[1:], ring[0]], strict=True):
            self.poly([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], mat)
        if top:
            self.poly([(*q, z1) for q in ring], mat)
        if bottom:
            self.poly([(*q, z0) for q in ring[::-1]], mat)

    def poly(self, pts, mat):
        n = normal(pts) if "wall_brownstone" in mat[1] else None
        if n is None or abs(n[2]) > 0.1:
            self.mesh.poly(pts, mat)
            return
        self.mesh.poly(pts, JOINT)
        k = math.hypot(n[0], n[1])
        n = (n[0] / k, n[1] / k)
        u = (-n[1], n[0])
        d = pts[0][0] * n[0] + pts[0][1] * n[1]
        shape = Polygon([(x * u[0] + y * u[1], z) for x, y, z in pts]).buffer(0)
        x0, z0, x1, z1 = shape.bounds
        for c in range(math.floor(z0 / COURSE), math.ceil(z1 / COURSE)):
            for j in range(math.floor(x0 / 6.5) - 1, math.ceil(x1 / 6.5) + 1):
                x = 6.5 * j + 0.83 * (c * 7 % 5)
                for i, wide in enumerate(LONG):
                    one = box(x + 0.012, c * COURSE + 0.012, x + wide - 0.012,
                              (c + 1) * COURSE - 0.012) & shape  # fmt: skip
                    x += wide
                    if one.area > 0.004:
                        self.stone(one, u, n, d, (i * 5 + c * 3 + j * 7 + c * i) % 23)

    def stone(self, one, u, n, d, k):
        """One block: its face and its four edges."""
        out = d + (0.012, 0.024, 0.018)[k % 3]
        mat = TONES[(0, 1, 2, 4, 0, 3, 1, 4, 2, 0, 1, 5, 4, 0, 3, 2, 1, 0, 4, 1, 2, 0, 3)[k]]
        at = lambda s, z, o: (u[0] * s + n[0] * o, u[1] * s + n[1] * o, z)  # noqa: E731
        for g in getattr(one, "geoms", [one]):
            if g.geom_type != "Polygon":
                continue
            ring = list(g.exterior.coords)[:-1]
            ring = ring if g.exterior.is_ccw else ring[::-1]
            self.mesh.poly([at(*q, out) for q in ring], mat)
            for a, b in zip(ring, [*ring[1:], ring[0]], strict=True):
                self.mesh.poly([at(*a, d), at(*b, d), at(*b, out), at(*a, out)], mat)


COURSE, LONG = 0.36, (0.95, 0.6, 1.25, 0.75, 1.1, 0.5, 0.85, 0.5)  # 6.5 m in all


def footprint():
    """The house, the corner and the plaster block; the drive under the open roof is ground."""
    x, y, r = 25.3, 1 + 10.1 * 0.679, 2.72
    turn = [math.tau * (k + 0.5) / 8 for k in range(8)]
    corner = [(x + r * math.cos(t), y + r * math.sin(t)) for t in turn]
    a, b, c, d = BLOCK
    return (
        unary_union(
            [
                Polygon([spot(*q) for q in g])
                for g in (
                    ((9.4, 1), (27, 1), (27, 11.1), (9.4, 11.1)),
                    ((a, c), (b, c), (b, d), (a, d)),
                    corner,
                )
            ]
        ).buffer(-0.25)
        | bark()
    )


def bark():
    return unary_union([Polygon(area(*q)) for q in (*BEDS[0], *BEDS[1])])


def area(x0, x1, y0, y1):
    return [spot(*q) for q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]


def plaza():
    """The pavement, concrete up to the kerb (the roadway keeps its own), and the way to the small
    porch at the side."""
    return unary_union([Polygon(area(*q)) for q in (
        (29.6, 37.0, -20.0, 15.0), (6.0, 30.0, 14.2, 15.0), (9.2, 13.6, 11.1, 14.4))])  # fmt: skip


def spot(x, y):
    (ax, ay), (ux, uy) = ROW["at"], ROW["turn"]
    return ax + ux * x - uy * y, ay + uy * x + ux * y


def splayed(w, s, z, wide):
    """A flat arch of smooth stone over an opening: narrower below than above."""
    a, b = wide / 2 + 0.06, wide / 2 + 0.34
    low = [w.at(s - a, z, 0.05), w.at(s + a, z, 0.05)]
    top = [w.at(s + b, z + HIGH, 0.05), w.at(s - b, z + HIGH, 0.05)]
    w.m.poly([*low, *top], JOINT)
    n = 7 if wide > 1.6 else 5
    for k in range(n):  # long stones, spread like a fan, between pale joints
        p, q = (k / n + 0.006 / a, (k + 1) / n - 0.006 / a)
        low = [w.at(s - a + 2 * a * t, z + 0.012, 0.064) for t in (p, q)]
        top = [w.at(s - b + 2 * b * t, z + HIGH - 0.012, 0.064) for t in (q, p)]
        w.m.poly([*low, *top], FAN[(k * 3 + n) % 4])
    w.m.poly([w.at(s - b, z + HIGH, 0.05), w.at(s + b, z + HIGH, 0.05), w.at(s + b, z + HIGH, 0),
              w.at(s - b, z + HIGH, 0)], STONE)  # fmt: skip


def corners(h, q):
    """The faces of the look's corner tower, as houses.py lays them out."""
    s = h.side_named(q["side"])
    (lo, hi), sign = h.extent[s], h.sign(s)
    t, way = lo + (hi - lo) * q["at"], sum(porches.OUT[s])
    d = h.wall_line(h.owner(s, min(max(t, lo), hi), 1), s) + way * q["out"]
    x, y = (sign * t, d) if s in "sn" else (d, sign * t)
    r = q["wide"] / 2 / math.cos(math.pi / 8)
    turn = [math.tau * (j + 0.5) / 8 for j in range(8)]
    return (x, y), [(x + r * math.cos(k), y + r * math.sin(k)) for k in turn]


def tower(h, q):
    """The corner: a window on each of its faces on both floors, the band, the lintels, its roof
    and the ridge from there to the house's."""
    (x, y), pts = corners(h, q)
    foot = min(h.ground(*h.xy(*k)) for k in pts) - 0.4
    z, floor, top = h.low + h.base, h.low + h.base + (q["high"] - h.base) / 2, h.low + q["high"]
    look = h.look | {"heads": "none"}
    lower = {"w": 1.25, "h": 1.75, "sill": 0.6}
    upper = {"w": 1.25, "h": 1.5, "sill": 0.85, "panes": [1, 1, 1, 1]}
    for a, b in zip(pts, [*pts[1:], pts[0]], strict=True):
        w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats | {"stone": STONE})
        w.flat(0, w.len, foot, z, "base")
        sides.strip(w, z, floor, [(w.len / 2, "sash", lower)], look, 2)
        sides.strip(w, floor, top, [(w.len / 2, "sash", upper)], look, 2)
        splayed(w, w.len / 2, z + lower["sill"] + lower["h"], lower["w"] - 0.15)
        grille(w, w.len / 2, z + lower["sill"], lower["w"], lower["h"])
    out = [(x + (a - x) * 1.14, y + (b - y) * 1.14, q["high"]) for a, b in pts]
    h.m.prism([h.xy(*k[:2]) for k in out], top - 0.2, top, h.mats["trim"], bottom=True)
    p, peak = h.main, (x, y, q["high"] + q["peak"])
    for a, b in zip(out, [*out[1:], out[0]], strict=True):
        h.face([a, b, peak], "roof")
    half = (p.y1 - p.y0) / 2
    end = (p.x1 - half, p.y0 + half, p.top())
    h.face([(p.x1, y - 2.2, p.low), peak, end], "roof")
    h.face([peak, (x - 2.2, p.y1, p.low), end], "roof")


def lintels(h):
    for name, rows in h.look["windows"].items():
        s = h.side_named(name)
        lo, hi = h.extent[s]
        for at, kind, more in sides.items(rows["1"]):
            if kind in sides.DOORS:
                continue
            t = lo + (hi - lo) * at
            p = h.owner(s, t, 1)
            if p.kind == "flat" or (name == "left" and kind == "glass"):
                continue
            a, b = p.side(s)
            w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
            wide, tall, sill, _ = sides.size(kind, more)
            with h.m.inferred(lambda _, name=name: name in UNSEEN):
                splayed(w, t - h.line(p, s)[0], h.low + h.base + sill + tall, wide)
                if name == "right":
                    grille(w, t - h.line(p, s)[0], h.low + h.base + sill, wide, tall)


def grille(w, s, z, wide, tall):
    """A bowed grille of black iron before a window."""
    n = max(4, round(wide / 0.16))
    for k in range(n + 1):
        x = s - wide / 2 + wide * k / n
        o = 0.08 + 0.17 * math.sin(math.pi * k / n)
        w.slab(x - 0.011, x + 0.011, z - 0.04, z + tall * 0.8, o + 0.02, "iron", back=o)
    for up in (0.0, tall * 0.4, tall * 0.8):
        ring = [(s - wide / 2 + wide * k / n, 0.09 + 0.17 * math.sin(math.pi * k / n))
                for k in range(n + 1)]  # fmt: skip
        for (a, o), (b, q) in zip(ring, ring[1:], strict=False):
            f = [w.at(a, z + up - 0.03, o), w.at(b, z + up - 0.03, q), w.at(b, z + up + 0.01, q),
                 w.at(a, z + up + 0.01, o)]  # fmt: skip
            w.m.poly(f, w.mats["iron"])
            w.m.poly(f[::-1], w.mats["iron"])


def laid(m, shape, z, lift, mat):
    """A paving or a bed on the ground z(x, y), in pieces of a metre that follow it, its edge
    carried down into the ground. The plan's own ground is left out under it (`footprint`)."""
    x0, y0, x1, y1 = (math.floor(k) for k in shape.bounds)
    rim = shape.boundary
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for g in areas(box(x, y, x + 1, y + 1) & shape):
                for t in cdt(g):
                    m.poly([(*q, z(*q) + lift) for q in t], mat)
                    for a, b in zip(t, [*t[1:], t[0]], strict=True):
                        if rim.distance(Point((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)) < 1e-6:
                            m.poly([(*a, z(*a) - 0.6), (*b, z(*b) - 0.6), (*b, z(*b) + lift),
                                    (*a, z(*a) + lift)], mat)  # fmt: skip


def door_frame(h):
    """The tan frame round the glazed double door."""
    s = h.side_named("front")
    lo, hi = h.extent[s]
    at, kind, more = next(
        q for q in sides.items(h.look["windows"]["front"]["1"]) if q[1] == "double"
    )
    p = h.owner(s, lo + (hi - lo) * at, 1)
    a, b = p.side(s)
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats | {"tan": TAN})
    c, z = lo + (hi - lo) * at - h.line(p, s)[0], h.low + h.base
    wide, tall, _, _ = sides.size(kind, more)
    half = wide / 2
    for r in ((c - half - 0.13, c - half + 0.07, z, z + tall + 0.13),
              (c + half - 0.07, c + half + 0.13, z, z + tall + 0.13),
              (c - half + 0.07, c + half - 0.07, z + tall - 0.07, z + tall + 0.13)):  # fmt: skip
        w.slab(*r, 0.07, "tan", back=-0.16)


def letter_box(m, c, u, z, colour):
    """A letter box on four legs with a round top, `u` the unit vector to the street."""
    side, mat, dark = (-u[1], u[0]), looks.paint(colour, "metal"), looks.paint("#16233c", "metal")
    at = lambda s, t, h: (c[0] + side[0] * s + u[0] * t, c[1] + side[1] * s + u[1] * t, h)  # noqa: E731
    for s in (-0.22, 0.22):
        for t in (-0.2, 0.2):
            m.box(at(s, t, 0)[:2], u, (0.03, 0.03), z - 0.1, z + 0.2, mat)
    arc = [(0.27 * math.cos(math.pi * k / 8), 1.0 + 0.27 * math.sin(math.pi * k / 8))
           for k in range(9)]  # fmt: skip
    ring = [(-0.27, 0.18), (0.27, 0.18), *arc]  # t, height
    m.poly([at(0.28, t, z + h) for t, h in ring[::-1]], mat)
    m.poly([at(-0.28, t, z + h) for t, h in ring], mat)
    for (a, b), (d, e) in zip(ring, [*ring[1:], ring[0]], strict=True):
        m.poly([at(0.28, a, z + b), at(0.28, d, z + e), at(-0.28, d, z + e), at(-0.28, a, z + b)],
               mat)  # fmt: skip
    m.box(at(0, 0.27, 0)[:2], side, (0.19, 0.012), z + 0.86, z + 0.98, dark, bottom=True)


def kerbside(h, p):
    """The beds of bark with their low shrubs, the green lamp post and the two letter boxes."""

    def z(x, y):
        """The ground of the beds. That of the plan falls by a step across the big one, where the
        station's level begins: there it follows the pavement, which runs on evenly."""
        (ax, ay), (ux, uy) = ROW["at"], ROW["turn"]
        s, t = (x - ax) * ux + (y - ay) * uy, (y - ay) * ux - (x - ax) * uy
        if t < 6.4 or s > 29.7:
            return p.z(x, y)
        k = min(max((s - 13.6) / 16.0, 0.0), 1.0)
        return 58.45 + 0.042 * max(0.0, 20.3 - s) + (14.2 - t) * (0.048 - 0.03 * k)

    for some in BEDS:
        laid(h.m, unary_union([Polygon(area(*q)) for q in some]), z, 0.04, garden.MULCH)
    with h.m.inferred():
        for k, (x, y) in enumerate(SHRUBS):
            c = h.xy(x, y)
            garden.bush(h.m, c, z(*c), 0.42 + 0.08 * (k % 3), 0.5 + 0.09 * (k * 2 % 3))
        gas_lamp(h.m, h.xy(14.5, 16.4), p)
        c = h.xy(19.0, 16.3)
        letter_box(h.m, c, h.v, p.z(*c), "#1f3560")
        c = h.xy(33.6, 11.0)
        letter_box(h.m, c, h.u, p.z(*c), "#24508f")


def gas_lamp(m, c, p):
    """A dark green post with a silver lantern in the form of a gas lamp."""
    z, green, silver = p.z(*c), looks.paint("#24402f", "metal"), looks.paint("#b4b8ba", "metal")
    turned(m, c, [(0.17, z - 0.1), (0.17, z + 0.35), (0.1, z + 0.6), (0.055, z + 0.75),
                  (0.045, z + 2.9), (0.09, z + 2.95), (0.0, z + 2.96)], green, 10)  # fmt: skip
    turned(m, c, [(0.11, z + 2.96), (0.12, z + 3.02), (0.12, z + 3.04)], silver, 8)
    turned(m, c, [(0.11, z + 3.04), (0.18, z + 3.45)], LAMP, 8)
    turned(m, c, [(0.22, z + 3.45), (0.2, z + 3.52), (0.08, z + 3.66), (0.05, z + 3.78),
                  (0.0, z + 3.8)], silver, 8)  # fmt: skip


def slab_on(h, rect, z0, z1, mat):
    a, b, c, d = rect
    h.m.prism([h.xy(*q) for q in ((a, c), (b, c), (b, d), (a, d))], h.low + z0, h.low + z1, mat,
              bottom=True)  # fmt: skip


def down(h, x, y, way, half):
    """Steps from the floor at (x, y) down to the ground along `way`, an iron rail on both sides."""
    drop = h.base - (h.ground(*h.xy(x + way[0] * 1.5, y + way[1] * 1.5)) - h.low)
    n = max(0, math.ceil(drop / 0.18) - 1)
    for k in range(n):
        d = 0.28 * k + 0.14
        c = (x + way[0] * d, y + way[1] * d)
        size = (half, 0.14) if way[1] else (0.14, half)
        h.m.box(h.xy(*c), h.u, size, h.low + h.base - drop - 0.3,
                h.low + h.base - drop * (k + 1) / (n + 1), h.mats["floor"])  # fmt: skip
    for e in (-half + 0.05, half - 0.05):
        p = (x + abs(way[1]) * e, y + abs(way[0]) * e)
        q = (p[0] + way[0] * 0.28 * n, p[1] + way[1] * 0.28 * n)
        if n:
            rail(h, (*p, h.base), (*q, h.base - drop * n / (n + 1)))


def sides_seen(h):
    """The small porches of the two long sides, the cellar hatch, what stands on the plaster block
    and the open roof over the lane."""
    low = min(h.ground(*h.xy(x, y)) for x in (10, 24) for y in (-1, 13)) - h.low - 0.4
    # to the car park: a landing before the door, a flat roof on square posts beside it
    y, x0, x1, x2 = 1.0, 18.7, 21.0, 23.5
    slab_on(h, (x0, x2, y - 1.4, y), low, h.base, h.mats["floor"])
    down(h, (x1 + x2) / 2, y - 1.4, (0, -1), 0.95)
    slab_on(h, (x0 - 0.15, x1 + 0.1, y - 1.55, y), h.base + 2.5, h.base + 2.75, PALE)
    for x in (x0 + 0.12, x1 - 0.12):
        h.m.box(h.xy(x, y - 1.25), h.u, (0.11, 0.11), h.low + h.base, h.low + h.base + 2.5, PALE)
    rail(h, (x0 + 0.1, y - 1.3, h.base), (x1, y - 1.3, h.base))
    # to the side street: a ribbed metal roof on one post in the corner before the plaster block
    y, x0, x1 = 11.1, 9.5, 11.7
    slab_on(h, (x0, x1, y, y + 1.9), low, h.base, h.mats["floor"])
    a, b, e = h.base + 2.45, h.base + 3.1, y + 2.1
    h.m.poly([h.pt(x0, y, b), h.pt(x1 + 0.15, y, b), h.pt(x1 + 0.15, e, a), h.pt(x0, e, a)],
             TIN)  # fmt: skip
    h.m.poly([h.pt(x0, y, b - 0.12), h.pt(x1 + 0.15, y, b - 0.12), h.pt(x1 + 0.15, e, a - 0.12),
              h.pt(x0, e, a - 0.12)][::-1], PALE)  # fmt: skip
    h.m.poly([h.pt(x0, e, a), h.pt(x1 + 0.15, e, a), h.pt(x1 + 0.15, e, a - 0.12),
              h.pt(x0, e, a - 0.12)], PALE)  # fmt: skip
    h.m.poly([h.pt(x1 + 0.15, e, a - 0.12), h.pt(x1 + 0.15, e, a), h.pt(x1 + 0.15, y, b),
              h.pt(x1 + 0.15, y, b - 0.12)], PALE)  # fmt: skip
    for k in range(7):  # its standing seams
        x = x0 + 0.05 + 0.37 * k
        h.m.poly([h.pt(x, y, b + 0.05), h.pt(x, y, b), h.pt(x, e, a), h.pt(x, e, a + 0.05)], TIN)
        h.m.poly([h.pt(x, y, b), h.pt(x, y, b + 0.05), h.pt(x, e, a + 0.05), h.pt(x, e, a)], TIN)
    h.m.box(h.xy(x1 - 0.1, e - 0.25), h.u, (0.1, 0.1), h.low + h.base, h.low + a - 0.1, PALE)
    down(h, x1, y + 0.95, (1, 0), 0.75)
    # the slanted hatch at the foot of the wall
    x0, x1, out = 20.7, 21.9, 12.1
    z = h.ground(*h.xy(21.3, out)) - h.low
    top, hatch = z + 0.75, looks.paint("#35383a", "metal")
    foot = [h.pt(x0, out, z - 0.2), h.pt(x1, out, z - 0.2)]
    lip = [h.pt(x0, out, z + 0.2), h.pt(x1, out, z + 0.2)]
    back = [h.pt(x0, y, top), h.pt(x1, y, top)]
    h.m.poly([lip[1], lip[0], back[0], back[1]][::-1][::-1], hatch)
    h.m.poly([foot[1], foot[0], lip[0], lip[1]], FOOTING)
    h.m.poly([h.pt(x0, y, z - 0.2), back[0], lip[0], foot[0]], FOOTING)
    h.m.poly([foot[1], lip[1], back[1], h.pt(x1, y, z - 0.2)], FOOTING)
    # the tan band over the plaster block's foot, the units on its roof
    a, b, c, d = BLOCK
    w = Wall(h.m, h.xy(b, d), h.xy(a, d), h.mats | {"pale": PALE})
    w.slab(0, w.len, h.low + h.base, h.low + h.base + 0.14, 0.04, "pale")
    high = next(q.low for q in h.parts if q.kind == "flat")
    for x, y in ((7.7, 3.4), (7.9, 5.0), (7.6, 6.4), (7.8, 10.2)):
        h.m.box(h.xy(x, y), h.u, (0.5, 0.45 if y < 9 else 0.95), h.low + high - 0.1,
                h.low + high + 0.8, UNIT)  # fmt: skip
    a, b, c, d, high = DRIVE
    slab_on(h, (a, b, c, d), high - 0.35, high, WHITE)
    slab_on(h, (a + 0.15, b, c + 0.15, d - 0.15), high, high + 0.02, looks.paint(DARK_ROOF))
    with h.m.inferred():
        for x, y in ((a + 0.3, c + 0.3), (a + 0.3, d - 0.3)):
            foot = h.ground(*h.xy(x, y))
            h.m.box(h.xy(x, y), h.u, (0.17, 0.17), foot - 0.3, h.low + high - 0.35, WHITE)


FOOTING = looks.paint("#a39c93")


def lantern(h, c, z):
    """A small black lantern with a peaked top on the face of a post."""
    iron, turn = h.mats["iron"], math.atan2(h.u[1], h.u[0]) + math.pi / 4
    turned(h.m, c, [(0.0, z - 0.1), (0.06, z), (0.07, z + 0.03)], iron, 4, turn)
    turned(h.m, c, [(0.07, z + 0.03), (0.11, z + 0.27)], LAMP, 4, turn)
    turned(h.m, c, [(0.14, z + 0.27), (0.05, z + 0.38), (0.0, z + 0.46)], iron, 4, turn)


def rail(h, a, b):
    """An iron handrail with its bars from a to b, (x, y, z) at its foot in the house's frame."""
    iron = h.mats["iron"]
    for up in (0.12, 0.88):
        line = [h.pt(*a[:2], a[2] + up), h.pt(*b[:2], b[2] + up), h.pt(*b[:2], b[2] + up + 0.05),
                h.pt(*a[:2], a[2] + up + 0.05)]  # fmt: skip
        h.m.poly(line, iron)
        h.m.poly(line[::-1], iron)
    n = max(1, round(math.dist(a, b) / 0.14))
    for k in range(n + 1):
        x, y, z = (p + (q - p) * k / n for p, q in zip(a, b, strict=True))
        thick = 0.022 if k in (0, n) else 0.009
        h.m.box(h.xy(x, y), h.u, (thick, thick), h.low + z, h.low + z + 0.92, iron)


def stair(h, x, mid, floor):
    """From the porch's floor to the door, under the roof: a landing, steps, an iron rail on each
    side."""
    n, half, land = max(1, math.ceil((h.base - floor) / 0.18) - 1), 0.95, 1.0
    rise = (h.base - floor) / (n + 1)
    for k in range(n + 1):  # the landing, then the steps before it
        at, deep = (x + land / 2, land / 2) if k == 0 else (x + land + 0.28 * k - 0.14, 0.14)
        h.m.box(h.xy(at, mid), h.u, (deep, half), h.low + floor - 0.1, h.low + h.base - rise * k,
                h.mats["floor"])  # fmt: skip
    for y in (mid - half + 0.05, mid + half - 0.05):
        rail(h, (x + 0.05, y, h.base), (x + land, y, h.base))
        rail(h, (x + land, y, h.base), (x + land + 0.28 * n, y, h.base - rise * n))


def porch(h):
    """A floor one step over the walk, two posts at each corner on a low stone kerb, a pale beam,
    and a steep roof with hips."""
    a, b, deep = PORCH
    x = h.wall_line(h.main, "e")
    out, mid = x + deep, (a + b) / 2
    ring = [h.xy(*q) for q in ((x, a), (out, a), (out, b), (x, b))]
    h.fronts.append(ring)
    floor = h.ground(*h.xy(out + 0.2, mid)) - h.low + 0.16
    foot = min(h.ground(*q) for q in ring) - 0.3
    h.m.prism(ring, foot, h.low + floor, h.mats["floor"])
    kerb = floor + KERB
    for r in ((x, out, a, a + 0.32), (x, out, b - 0.32, b),
              (out - 0.32, out, a + 0.32, a + 1.2),
              (out - 0.32, out, b - 1.2, b - 0.32)):  # fmt: skip
        h.m.prism([h.xy(*q) for q in ((r[0], r[2]), (r[1], r[2]), (r[1], r[3]), (r[0], r[3]))],
                  foot, h.low + kerb, h.mats["base"])  # fmt: skip
    head, high = h.base + 2.3, h.base + 2.65
    for r in ((out - 0.3, out, a, b), (x, out, a, a + 0.3), (x, out, b - 0.3, b)):
        box = [h.xy(*q) for q in ((r[0], r[2]), (r[1], r[2]), (r[1], r[3]), (r[0], r[3]))]
        h.m.prism(box, h.low + head, h.low + high, PALE, bottom=True)
    e, up = 0.35, h.main.low - 0.55  # the roof meets the wall under the second-floor eaves
    p, q, r, s = (x, a - e, high), (out + e, a - e, high), (out + e, b + e, high), (x, b + e, high)
    c, d = (x, a + 1.55, up), (x, b - 1.55, up)
    for f in ([q, r, d, c], [p, q, c], [r, s, d]):
        h.face(f, "roof")
    for k, j in ((p, q), (q, r), (r, s)):
        h.face([(*k[:2], high - 0.16), (*j[:2], high - 0.16), j, k], "trim")
    h.m.poly([h.pt(k[0], k[1], high - 0.16) for k in (s, r, q, p)], PALE)
    w = Wall(h.m, h.xy(out, a), h.xy(out, b), h.mats | {"navy": NAVY, "white": WHITE})
    z = h.low + head - 0.26
    w.slab(w.len / 2 - 0.85, w.len / 2 + 0.85, z, z + 0.42, 0.05, "navy", back=-0.02)
    letters.write(w, "BANK", 0.24, w.len / 2, z + 0.09, "white", 0.06)
    with h.m.inferred():
        for y in (a + 0.16, a + 1.04, b - 1.04, b - 0.16):
            h.m.box(h.xy(out - 0.16, y), h.u, (0.12, 0.12), h.low + kerb, h.low + head, PALE)
        for y in (a + 0.16, b - 0.16):
            h.m.box(h.xy(x + 0.12, y), h.u, (0.1, 0.12), h.low + kerb, h.low + head, PALE)
            rail(h, (x + 0.25, y, kerb), (out - 0.3, y, kerb))
        stair(h, x, mid, floor)
        for y in (a + 1.04, b - 1.04):
            lantern(h, h.xy(out + 0.08, y), h.low + head - 0.75)


def chimney(h):
    """The big stone chimney on the north-east slope, just behind the corner, and the second one
    farther back."""
    for x, y, top, long, wide in (CHIMNEY, SECOND):
        foot = h.low + h.main.z(x, y) - 0.9
        h.m.box(h.xy(x, y), h.u, (long, wide), foot, h.low + top, h.mats["wall"])
        h.m.box(h.xy(x, y), h.u, (long - 0.2, wide - 0.2), h.low + top, h.low + top + 0.02, FLUE)


def build(m, p):
    # the big plane at the corner; the ground's builder takes out what stands in a footprint
    p.d["trees"] = [t for t in p.d["trees"] if math.dist(t[:2], PLANE) >= 1]
    p.d["trees"].append([*PLANE, 18.0, 5.5, p.d["kinds"].index("LondonPlane")])
    m = Rock(m)
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    known = looks.table(Path(__file__).parents[1])[ID]
    says = {k: v for k, v in b["says"].items() if k != "towers"}  # tower() draws it
    mats = looks.home_mats(b, known)
    h = houses.House(m, b | {"says": says, "chimneys": []}, mats, p.z)
    guess, walls, roof = looks.guessed(b, known), h.walls, h.roof

    def low(q, *more):  # the block behind it is of grey plaster on a foot of stone
        with h.painted({"colors": {"wall": PLASTER, "base": FOOT}} if q.kind == "flat" else {}):
            walls(q, *more)

    def dark(q):
        with h.painted({"colors": {"roof": DARK_ROOF}} if q.kind == "flat" else {}):
            roof(q)

    h.walls, h.roof = low, dark
    h.sill_steps = lambda _: None  # stair() draws them
    wall = h.wall

    def side(part, s, *more):  # which openings no source shows
        some = h.name_of(s) in UNSEEN
        with m.inferred(lambda mat: some and mat[1].startswith(OPENINGS)):
            wall(part, s, *more)

    h.wall = side
    with m.inferred(guess.__contains__):
        h.build(2)
        for q in known["towers"]:
            tower(h, q)
        lintels(h)
        porch(h)
        door_frame(h)
        chimney(h)
        sides_seen(h)
    kerbside(h, p)
    if h.doorway:
        p.homes.append((ID, *h.doorway))
    p.fronts += h.fronts
