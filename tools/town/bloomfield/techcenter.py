"""The Center for Technology and Creativity on Liberty Street, part by part.

Where each part stands and how high it goes is from the 2023 scan, the ring of the duct from the
2020 aerial. The forms and the windows of the street side are from the photographs that looks.json
names; the bay's cone, the dormers, the bricks, the glass link, the south side and the trees are as
seen by eye in October 2026. UNVERIFIED: the windows of the west side, the exact places of the
windows on the south side, what stands under the porch behind its glass, and which brick is tan."""

import math
import random

import firstbaptist
import garden
import letters
from facade import Wall
from forms import ring, skin, turned
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
from shapes import cdt

ID = "786603392"
PLACE, TURN = (222.0, -183.0), math.radians(4.76)
E, N = (math.cos(TURN), -math.sin(TURN)), (math.sin(TURN), math.cos(TURN))
FLOOR, STREET, ROOF = 40.62, 39.6, 49.0

RED, BRICK = ("brick", "wall_a5584a", "#a5584a"), ("brick", "wall_a87a62", "#a87a62")
SIDING, STEEL = ("siding", "wall_3c3f46", "#3c3f46"), ("metal", "trim_2e3338", "#2e3338")
SLATE = ("shingle", "roof_79838d", "#79838d")  # blue-grey, on the mansion and the lean-to
SHINGLE = ("shingle", "roof_5b5f65", "#5b5f65")  # darker, on the brick wing
WOOD = ("plaster", "trim_ead7b2", "#ead7b2")  # the mansion's cornice
HOOD, BASE = ("limestone", "stone_a39c90", "#a39c90"), ("brick", "wall_944c40", "#944c40")
TERRACE = ("concrete", "walk_d2b990", "#d2b990")
LIGHT, SILVER = ("metal", "trim_cdd2d1", "#cdd2d1"), ("metal", "screen_b7bdbf", "#b7bdbf")
PANE = ("glass", "window_4d6a60", "#4d6a60")
HOOD_ROOF = ("plaster", "roof_8f979e", "#8f979e")
DOORS = ("plaster", "trim_dcdcd6", "#dcdcd6")
TONES = [("brick", "wall_" + c, "#" + c) for c in ("c09a78", "8a5a48", "b06a54")]  # single bricks
CREAM, STONE = ("plaster", "trim_efe6d3", "#efe6d3"), ("limestone", "stone_cfc6b2", "#cfc6b2")
CONCRETE, WHITE = ("concrete", "walk_c9c5bb", "#c9c5bb"), ("", "trim_f0efe9", "#f0efe9")
GLASS, GREEN = ("glass", "window", "#2b3640"), ("metal", "trim_35504b", "#35504b")
DARK, PALE = ("roof", "roof_4a5057", "#4a5057"), ("roof", "roof_dedcd5", "#dedcd5")


def at(e, n):
    """A plan point from the building's own axes: metres along the street and away from it."""
    return PLACE[0] + E[0] * e + N[0] * n, PLACE[1] + E[1] * e + N[1] * n


def dress(wall, frame=STEEL, trim=CREAM):
    return {"wall": wall, "trim": trim, "glass": GLASS, "frame": frame, "band": STONE,
            "steel": STEEL, "white": WHITE, "hood": HOOD, "base": BASE, "door": DOORS,
            "tone0": TONES[0], "tone1": TONES[1], "tone2": TONES[2]}  # fmt: skip


class Site:
    def __init__(self, m):
        self.m = m

    def box(self, e0, e1, n0, n1, z0, z1, mat, bottom=False):
        self.m.box(at((e0 + e1) / 2, (n0 + n1) / 2), E, ((e1 - e0) / 2, (n1 - n0) / 2), z0, z1,
                   mat, bottom)  # fmt: skip

    def wall(self, a, b, mats):
        """The wall from `a` to `b`, the outside on the right hand."""
        return Wall(self.m, at(*a), at(*b), mats)

    def face(self, pts, mat):
        self.m.poly([(*at(e, n), z) for e, n, z in pts], mat)

    def windows(self, wall, z0, z1, strips, detail=2):
        """Strips of a wall from z0 to z1, each (top, foot, head, middles, wide, arch)."""
        z = z0
        for top, foot, head, middles, wide, arch in strips:
            holes = [(s - wide / 2, s + wide / 2, foot, head) for s in sorted(middles)]
            wall.row(z, top, holes, detail, 0.16, "sash", arch)
            for s0, s1, *_ in holes:
                wall.slab(s0 - 0.12, s1 + 0.12, foot - 0.14, foot, 0.08, "band")
                if arch:
                    hood(wall, (s0 + s1) / 2, wide / 2, head - wide / 2)
                else:
                    wall.slab(s0 - 0.12, s1 + 0.12, head, head + 0.22, 0.05, "band")
            z = top
        wall.flat(0, wall.len, z, z1, "wall")

    def dormer(self, c, out, wide, z0, z1, deep, panes=2):
        """A white dormer with its middle at `c`, facing `out` (axes of the building)."""
        u = (-out[1], out[0])
        a = [(c[0] + u[0] * s, c[1] + u[1] * s) for s in (-wide / 2, wide / 2)]
        back = [(p[0] - out[0] * deep, p[1] - out[1] * deep) for p in a]
        self.m.prism([at(*p) for p in (back[0], a[0], a[1], back[1])], z0, z1, WHITE)
        w = self.wall(a[0], a[1], dress(WHITE))
        for k in range(panes):
            s0 = 0.18 + (wide - 0.36) * k / panes
            s1 = s0 + (wide - 0.36) / panes
            w.flat(s0 + 0.05, s1 - 0.05, z0 + 0.2, z1 - 0.2, "glass", 0.03)
            w.slab(s0, s1, (z0 + z1) / 2, (z0 + z1) / 2 + 0.07, 0.07, "steel", ends=False)

    def cornice(self, pts, z0, z1, out, mat=CREAM):
        """A band that stands `out` from the walls along `pts`, its corners closed."""
        for a, b in zip(pts, pts[1:], strict=False):
            w = self.wall(a, b, {"m": mat})
            w.slab(-out, w.len + out, z0, z1, out, "m")


def hood(w, mid, half, spring):
    """A hood of grey stone over an arched window, with short feet and a keystone."""
    turns = [math.pi * k / 8 for k in range(9)]
    for t0, t1 in zip(turns, turns[1:], strict=False):
        pts = [(half, t0), (half + 0.2, t0), (half + 0.2, t1), (half, t1)]
        w.m.poly([w.at(mid + r * math.cos(t), spring + r * math.sin(t), 0.03) for r, t in pts],
                 HOOD)  # fmt: skip
    for s in (mid - half - 0.13, mid + half + 0.13):
        w.slab(s - 0.13, s + 0.13, spring - 0.28, spring + 0.02, 0.1, "hood")
    w.slab(mid - 0.1, mid + 0.1, spring + half - 0.06, spring + half + 0.32, 0.14, "hood")


def mixed(w, holes, z0, z1, seed):
    """Single bricks of other tones, and grooves at every eighth course, beside the windows."""
    dice = random.Random(seed)
    free = lambda a, b, c, d: all(  # noqa: E731
        b < h[0] - 0.05 or a > h[1] + 0.05 or d < h[2] - 0.15 or c > h[3] + 0.25 for h in holes
    )
    with w.m.inferred():
        for _ in range(round(w.len * (z1 - z0) * 1.6)):
            a, z = dice.uniform(0.02, w.len - 0.45), z0 + 0.075 * dice.randrange(
                int((z1 - z0) / 0.075))  # fmt: skip
            b = a + dice.choice((0.2, 0.2, 0.41))
            if free(a, b, z, z + 0.065):
                w.flat(a, b, z, z + 0.065, f"tone{dice.randrange(3)}", 0.003)
    z = z0 + 0.45
    while z < z1:
        s = 0.0
        for a, b, c, d in sorted(holes):
            if c - 0.15 < z < d + 0.25:
                w.flat(s, a - 0.13, z, z + 0.035, "tone1", 0.004)
                s = b + 0.13
        w.flat(s, w.len, z, z + 0.035, "tone1", 0.004)
        z += 0.6


def panel(w, mid):
    """The cast stone panel under the cornice: three squares, each with a star."""
    w.slab(mid - 1.05, mid + 1.05, 44.78, 45.42, 0.05, "band")
    for k in (-1, 0, 1):
        c = (mid + k * 0.68, 45.1)
        for turn in range(4):
            t = math.pi * turn / 4
            u, v = (math.cos(t), math.sin(t)), (-math.sin(t) * 0.02, math.cos(t) * 0.02)
            r = 0.26 if turn % 2 == 0 else 0.34
            pts = [(-r, -1), (r, -1), (r, 1), (-r, 1)]
            w.m.poly([w.at(c[0] + a * u[0] + b * v[0], c[1] + a * u[1] + b * v[1], 0.058)
                      for a, b in pts], HOOD)  # fmt: skip


def wing(t):
    """The brick wing in the west: a storey of brick under a slate mansard with white dormers."""
    brick = dress(BRICK, GREEN)
    west, east, south, north, link = -1.15, 7.05, 5.35, 38.4, 26.8
    row = lambda middles, wide: [(s - wide / 2, s + wide / 2, 41.3, 43.95) for s in middles]  # noqa: E731
    w = t.wall((east, north), (west, north), brick)
    t.windows(w, STREET - 0.4, 45.5, [(44.4, 41.3, 43.95, (1.9, 5.5, 6.8), 0.85, False)])
    mixed(w, row((1.9, 5.5, 6.8), 0.85), 39.8, 44.35, 1)
    panel(w, 2.65)
    w = t.wall((east, link), (east, north), brick)
    t.windows(w, STREET - 0.4, 45.5, [(44.4, 41.3, 43.95, (9.3,), 0.85, False)])
    mixed(w, row((9.3,), 0.85), 41.2, 44.35, 2)
    panel(w, 9.3)
    with t.m.inferred():
        w = t.wall((west, north), (west, south), brick)
        n = [2.2 + 4.1 * k for k in range(8)]
        t.windows(w, STREET - 0.4, 45.5, [(44.4, 41.3, 43.95, n, 0.95, False)], 2)
        mixed(w, row(n, 0.95), 39.8, 44.35, 3)
    t.wall((west, south), (16.8, south), brick).flat(0, 17.95, 43.3, 45.9, "wall")
    t.cornice([(west, south), (16.8, south)], 45.5, 45.85, 0.25)
    edge = [(east, link), (east, north), (west, north), (west, south)]
    t.cornice(edge, 44.4, 44.65, 0.05, STONE)
    t.cornice(edge, 45.5, 45.85, 0.45)
    low, high = 45.85, ROOF
    foot = {
        "sw": (west - 0.2, south - 0.2),
        "nw": (west - 0.2, north + 0.2),
        "ne": (east + 0.2, north + 0.2),
        "l": (east + 0.2, link),
        "se": (16.8, south - 0.2),
    }
    top = {"sw": (-0.35, 6.3), "nw": (-0.35, 37.5), "ne": (6.2, 37.5), "l": (6.2, link),
           "se": (16.8, 6.3)}  # fmt: skip
    for a, b in (("sw", "se"), ("l", "ne"), ("ne", "nw"), ("nw", "sw")):
        t.face([(*foot[a], low), (*foot[b], low), (*top[b], high), (*top[a], high)], SHINGLE)
    t.dormer((4.4, north + 0.05), (0, 1), 2.3, 45.9, 48.4, 1.3)
    for n, wide, panes in ((33.4, 2.2, 2), (30.5, 2.2, 2), (14.2, 4.4, 4)):
        t.dormer((west - 0.05, n), (-1, 0), wide, 45.9, 48.3, 1.3, panes)
    for e in (1.8, 5.4, 9.8, 13.4):
        t.dormer((e, south - 0.05), (0, -1), 2.2, 45.9, 48.3, 1.3)
    t.box(-0.35, 6.2, link, 37.5, ROOF - 0.2, ROOF, DARK)
    for e, n in ((0.9, 35.8), (2.9, 28.0)):  # two vent pipes with a cross-piece on top
        turned(t.m, at(e, n), [(0.11, ROOF), (0.11, ROOF + 1.5), (0.0, ROOF + 1.5)], SILVER, 10)
        t.box(e - 0.35, e + 0.35, n - 0.1, n + 0.1, ROOF + 1.4, ROOF + 1.6, SILVER, True)


def turret(t):
    """The bay of the mansion's front: eight sides under a steep cone of slate that rises
    straight from its cornice, a little hollow in outline,
    with a cream cap under a thin dark top."""
    c, r, turn = at(15.0, 37.0), 1.95, math.pi / 8 - TURN
    m = t.m
    turned(m, c, [(r + 0.05, STREET - 0.4), (r + 0.05, 40.82)], BASE, 8, turn)
    turned(m, c, [(r + 0.09, 40.8), (r + 0.09, 41.0), (r, 41.0)], HOOD, 8, turn)
    pts = ring(c, r, 8, turn)
    for i in range(8):
        a, b = pts[i], pts[(i + 1) % 8]
        mid = ((a[0] + b[0]) / 2 - c[0], (a[1] + b[1]) / 2 - c[1])
        if mid[0] * N[0] + mid[1] * N[1] < -0.1:
            continue  # inside the house
        w = Wall(m, a, b, dress(RED, WHITE))
        s = (w.len / 2,)
        t.windows(w, 41.0, 48.45, [(44.75, 41.75, 44.15, s, 0.82, True),
                                   (47.8, 45.45, 47.35, s, 0.82, False)])  # fmt: skip
        cellar(w, [w.len / 2])
        corbels(w)
    rows = [(r, 48.45), (r + 0.4, 48.55), (r + 0.4, 48.85), (r + 0.1, 49.0)]
    turned(m, c, rows, WOOD, 8, turn)
    cone = [(r + 0.3, 48.95), (1.72, 50.0), (1.28, 51.3), (0.92, 52.6), (0.72, 53.5)]
    turned(m, c, cone, SLATE, 8, turn)
    turned(m, c, [(0.72, 53.4), (1.0, 53.7), (1.0, 54.0)], CREAM, 8, turn)
    turned(m, c, [(1.04, 54.0), (1.04, 54.08), (0.0, 54.25)], DARK, 8, turn)


def cellar(w, middles):
    """Low windows of the basement in the brick at the ground."""
    for s in middles:
        w.flat(s - 0.42, s + 0.42, 40.1, 40.65, "glass", 0.06)
        for a in (s - 0.42, s - 0.02, s + 0.38):
            w.flat(a, a + 0.04, 40.1, 40.65, "white", 0.065)
        w.slab(s - 0.5, s + 0.5, 40.65, 40.8, 0.09, "hood")


def corbels(w):
    """The rich row of red brick under the cornice: brackets in two steps, small arches between."""
    count = max(3, round(w.len / 0.4))
    step, out = w.len / count, 0.16
    w.slab(0, w.len, 48.3, 48.45, out, "wall")
    for k in range(count):
        s = step * (k + 0.5)
        w.slab(s - 0.085, s + 0.085, 47.92, 48.3, out, "wall")
        w.slab(s - 0.05, s + 0.05, 47.76, 47.92, 0.09, "wall")
        if k < count - 1:  # the arch from this bracket to the next
            a, b, mid = s + 0.085, s + step - 0.085, s + step / 2
            for foot in (a, b):
                pts = [(foot, 48.1), (mid, 48.3), (foot, 48.3)]
                pts = pts if foot == a else pts[::-1]
                w.m.poly([w.at(q, z, out - 0.01) for q, z in pts], w.mats["wall"])
    w.slab(0, w.len, 47.62, 47.7, 0.05, "wall")


def mansion(t):
    """The red brick house of three storeys, the oldest part, with its front to the street."""
    red = dress(RED, WHITE)
    west, east, south, north = 11.6, 19.6, 20.8, 37.0
    ground, first = 41.0, (44.75, 41.75, 44.15)
    second = (47.8, 45.45, 47.35)
    walls = [
        (t.wall((east, north), (west, north), red), (), (1.3,), True),
        (t.wall((east, south), (east, north), red), (13.6,), (9.0, 13.6), True),
        (t.wall((west, north), (west, south), red), (1.6,), (1.6,), True),
    ]
    for w, low, high, sure in walls:
        with t.m.inferred(lambda mat, sure=sure: not sure):
            w.slab(-0.05, w.len + 0.05, STREET - 0.4, ground - 0.18, 0.05, "base", ends=False)
            w.slab(-0.08, w.len + 0.08, ground - 0.18, ground, 0.09, "hood", ends=False)
            cellar(w, [s for s in low if s > 3] or ([4.2] if w is walls[2][0] else []))
            t.windows(w, ground, 48.45, [(*first, low, 0.95, True), (*second, high, 0.95, False)])
            corbels(w)
    door = walls[0][0]
    door.slab(0.5, 2.0, ground, 43.9, 0.05, "hood")
    door.slab(0.4, 2.1, 43.9, 44.25, 0.14, "hood")  # a stone lintel
    door.flat(0.62, 1.88, ground, 43.8, "door", 0.06)
    for a, b in ((0.64, 1.24), (1.26, 1.86)):  # two tall leaves, each with two panels
        for z0, z1 in ((ground + 0.2, 42.0), (42.15, 43.6)):
            door.slab(a + 0.1, b - 0.1, z0, z1, 0.085, "white", back=0.06)
    door.flat(1.24, 1.26, ground, 43.8, "steel", 0.065)
    door.slab(1.28, 1.32, 41.95, 42.15, 0.12, "steel", back=0.06)
    edge = [(east, south), (east, north), (west, north), (west, south)]
    t.cornice(edge, 48.45, 48.72, 0.3, WOOD)
    t.cornice(edge, 48.72, 48.95, 0.44, WOOD)
    low, high, d, lean = 48.95, 52.1, 0.2, 0.75
    foot = [(west - d, south), (east + d, south), (east + d, north + d), (west - d, north + d)]
    top = [(west + lean, south), (east - lean, south), (east - lean, north - lean),
           (west + lean, north - lean)]  # fmt: skip
    skin(t.m, [at(*p) for p in foot], [at(*p) for p in top], low, high, SLATE)
    t.cornice([top[1], top[2], top[3], top[0]], high, 52.4, 0.18, WOOD)
    t.box(west + lean, east - lean, south, north - lean, high, 52.42, PALE)
    gable(t, (east + 0.1, 30.0), (1, 0))
    gable(t, (east + 0.1, 34.4), (1, 0))
    gable(t, (18.2, north + 0.1), (0, 1))
    for n in (24.6, 29.2, 33.8):
        gable(t, (west - 0.1, n), (-1, 0))
    t.box(12.9, 17.2, 21.0, 25.4, 52.4, 53.6, SIDING)  # on the roof, over the stairs
    stairs(t, 17.5, 19.3, north, ground, 6)


def gable(t, c, out):
    """An ornate white dormer: an arched window under a pointed hood on two brackets."""
    u = (-out[1], out[0])
    low, spring, wide = 49.0, 50.65, 0.62

    def p(s, d, z):
        return c[0] + u[0] * s + out[0] * d, c[1] + u[1] * s + out[1] * d, z

    arc = [(math.cos(math.pi * k / 8), math.sin(math.pi * k / 8)) for k in range(9)]
    eave, peak = spring - 0.05, spring + 0.78
    front = [(-wide, low), (wide, low), (wide, eave), (0, peak - 0.1), (-wide, eave)]
    t.face([p(s, 0, z) for s, z in front], WHITE)
    for s, turn in ((wide, 1), (-wide, -1)):
        side = [p(s, 0, low), p(s, -1.2, low), p(s, -1.2, spring), p(s, 0, spring)]
        t.face(side[::turn], WHITE)
    glass = [(-0.34, low + 0.3), (0.34, low + 0.3)]
    glass += [(0.34 * x, spring - 0.12 + 0.34 * y) for x, y in arc]
    t.face([p(s, 0.02, z) for s, z in glass], GLASS)
    t.face([p(s, 0.035, z) for s, z in ((-0.34, 49.95), (0.34, 49.95), (0.34, 50.02),
                                        (-0.34, 50.02))], WHITE)  # fmt: skip
    for s in (-1, 1):
        foot, top = (0.92 * s, eave - 0.12), (0, peak)
        under, tip = (0.92 * s, eave - 0.28), (0, peak - 0.17)
        t.face([p(q, 0.3, z) for q, z in (under, foot, top, tip)][::s], WHITE)
        t.face([p(q, 0.0, z) for q, z in (under, tip)] + [p(q, 0.3, z) for q, z in (tip, under)],
               WHITE)  # fmt: skip
        t.face([p(q, d, z) for (q, z), d in ((foot, 0.3), (foot, -1.4), (top, -1.4), (top, 0.3))],
               HOOD_ROOF)  # fmt: skip
        t.face([p(0.92 * s, d, z) for d, z in ((0.3, eave - 0.28), (-1.4, eave - 0.28),
                                               (-1.4, eave - 0.12), (0.3, eave - 0.12))],
               WHITE)  # fmt: skip
        for q in (0.56, 0.68):  # the bracket under the foot of the hood
            t.face([p(s * q, d, z) for d, z in ((0, eave - 0.85), (0.24, eave - 0.3),
                                                (0, eave - 0.3))], WHITE)  # fmt: skip
        t.face([p(s * q, d, z) for q, d, z in ((0.56, 0, eave - 0.85), (0.68, 0, eave - 0.85),
                                               (0.68, 0.24, eave - 0.3), (0.56, 0.24, eave - 0.3))],
               WHITE)  # fmt: skip


def stairs(t, e0, e1, n, top, count, deep=0.3, north=1, foot=STREET):
    """Steps from the wall at `n` down to the ground, with a rail on both sides."""
    rise = (top - foot) / count
    land = 1.2
    t.box(e0, e1, *sorted((n, n + north * land)), foot - 0.3, top, CONCRETE)
    for k in range(1, count):
        a = n + north * (land + (k - 1) * deep)
        t.box(e0, e1, *sorted((a, a + north * deep)), foot - 0.3, top - k * rise, CONCRETE)
    end = land + (count - 1) * deep
    for e in (e0 + 0.06, e1 - 0.06):
        for d, z in ((land, top), (end - 0.1, foot + rise)):
            q = n + north * d
            t.box(e - 0.025, e + 0.025, q - 0.025, q + 0.025, z, z + 0.95, STEEL)
        a, b = (n + north * land, top + 0.95), (n + north * (end - 0.1), foot + rise + 0.95)
        for s in (-0.025, 0.025):
            f = [(e + s, a[0], a[1] - 0.05), (e + s, b[0], b[1] - 0.05), (e + s, *b), (e + s, *a)]
            t.face(f, STEEL)
            t.face(f[::-1], STEEL)


def links(t):
    """The dark links on both sides of the mansion, the way in from the street, the back block."""
    dark = dress(SIDING)
    # west link: a glass door and a window under a white canopy
    w = t.wall((11.6, 33.0), (7.05, 33.0), dark)
    w.row(FLOOR - 0.6, 45.2, [(0.9, 1.9, FLOOR + 0.6, 43.1)], 2, 0.12, "sash")
    entrance(w, 2.3, 4.3, 43.1)
    t.box(7.05, 11.6, 33.0, 34.5, 43.4, 43.8, WHITE, True)
    t.box(7.05, 11.6, 26.8, 33.0, 45.0, 45.2, DARK)
    t.wall((11.6, 26.8), (7.05, 26.8), dark).flat(0, 4.55, 45.0, ROOF, "wall")
    stairs(t, 8.4, 11.5, 35.4, FLOOR, 5, 0.32)
    t.box(8.4, 11.5, 33.0, 35.4, STREET - 0.3, FLOOR, CONCRETE)
    # the brick bed with the name on it
    t.box(-0.4, 8.4, 38.4, 40.3, STREET - 0.4, 40.95, BRICK)
    t.box(7.05, 8.4, 33.0, 38.4, STREET - 0.4, 40.95, BRICK)
    t.box(-0.5, 8.5, 38.4, 40.4, 40.95, 41.1, CONCRETE)
    t.box(7.05, 8.5, 33.0, 38.4, 40.95, 41.1, CONCRETE)
    sign = t.wall(
        (8.3, 40.2), (-0.3, 40.2), {"steel": STEEL, "white": ("metal", "sign", "#c9ccd0")}
    )
    sign.slab(0, 8.6, 41.16, 41.62, 0.08, "white", back=0.0)
    letters.write(sign, "CENTER FOR TECHNOLOGY + CREATIVITY", 0.3, 4.3, 41.25, "steel", 0.12,
                  0.76)  # fmt: skip
    # the link to the library: glass from floor to ceiling, a dark storey set back over it
    low, back = STREET + 0.25, 31.2
    w = t.wall((29.3, 32.3), (19.6, 32.3), dress(SIDING, LIGHT) | {"light": LIGHT, "pane": PANE})
    w.flat(0, w.len, STREET - 0.4, low, "light")
    w.flat(0, w.len, 43.75, 44.25, "light")
    w.flat(0, w.len, low, 43.75, "pane", -0.08)
    bays = 8
    for k in range(bays + 1):
        s = w.len * k / bays
        w.slab(max(0.0, s - 0.06), min(w.len, s + 0.06), low, 43.75, 0.0, "light", back=-0.1)
    for z in (low, 42.35, 43.68):
        w.flat(0, w.len, z, z + 0.08, "light", -0.03)
    for k in (2, 6):  # two pairs of doors
        a, b = w.len * k / bays, w.len * (k + 1) / bays
        w.flat((a + b) / 2 - 0.05, (a + b) / 2 + 0.05, low, 42.35, "light", -0.03)
        for q in (-0.14, 0.1):
            s = (a + b) / 2 + q
            w.slab(s, s + 0.04, low + 0.8, low + 1.5, 0.04, "steel", back=-0.04)
    w = t.wall((29.3, back), (19.6, back), dark | {"frame": LIGHT})
    pairs = [(s + d, s + d + 1.05, 45.3, 47.3) for s in (0.7, 3.75, 6.8) for d in (0.0, 1.15)]
    w.row(44.2, 48.5, pairs, 2, 0.12, "sash")
    t.box(19.6, 29.3, 26.0, back, 48.3, 48.5, PALE)
    t.box(19.6, 29.3, back, 32.3, 44.05, 44.25, PALE)
    with t.m.inferred():  # the east side: no photograph shows it
        n = [2.0 + 3.7 * k for k in range(8)]
        w = t.wall((29.3, 4.2), (29.3, 32.3), dark | {"wall": CREAM, "frame": GREEN})
        w.row(STREET - 0.4, 44.2, [(s, s + 1.7, 41.0, 43.7) for s in n[:7]], 2, 0.12, "grid")
        w = t.wall((29.3, 4.2), (29.3, back), dark)
        w.row(44.2, 48.4, [(s, s + 1.4, 45.4, 47.4) for s in n[:7]], 2, 0.12, "sash")
        w.flat(0, 21.8, 48.4, ROOF, "wall")
    # the back block, one flat roof with its machines
    w = t.wall((16.8, 4.2), (29.3, 4.2), dark | {"frame": LIGHT, "glass": PANE})
    pair = lambda s, z0, z1: [(s - 1.15, s - 0.06, z0, z1), (s + 0.06, s + 1.15, z0, z1)]  # noqa: E731
    lower = [h for s in (4.0, 7.4, 10.8) for h in pair(s, 41.35, 43.2)]
    w.row(FLOOR - 0.6, 44.4, lower, 2, 0.12, "sash")
    w.row(44.4, 49.1, [h for s in (4.0, 9.3) for h in pair(s, 45.5, 47.5)], 2, 0.12, "sash")
    for a, b, z0, z1 in [*lower, *(h for s in (4.0, 9.3) for h in pair(s, 45.5, 47.5))]:
        w.slab(a, b, z0 - 0.07, z0, 0.05, "frame")
        w.slab(a, b, z1, z1 + 0.07, 0.05, "frame")
    entrance(w, 0.7, 1.7, 43.0)
    t.wall((16.8, 6.3), (16.8, 4.2), dark).flat(0, 2.1, FLOOR - 0.6, 49.1, "wall")
    t.box(-0.35, 16.8, 6.3, 26.8, ROOF - 0.2, ROOF, DARK)
    t.wall((29.3, 26.0), (19.6, 26.0), dark).flat(0, 9.7, 48.3, ROOF, "wall")
    t.box(16.8, 29.3, 4.2, 26.0, ROOF - 0.2, ROOF, PALE)
    duct_ring(t)
    ducts = [
        (12.8, 19.8, 13.4, 15.2, 50.5),
        (17.0, 19.8, 15.2, 18.2, 51.0),
        (19.6, 27.2, 12.0, 13.2, 50.3),
        (21.0, 22.0, 13.2, 22.0, 50.2),
        (23.8, 28.8, 18.0, 20.4, 51.0),
        (22.0, 28.0, 22.6, 24.2, 50.0),
    ]
    for e0, e1, n0, n1, z in ducts:
        t.box(e0, e1, n0, n1, ROOF, z, SILVER)


def duct_ring(t):
    """The big silver duct on the dark roof: a ring with round corners, on short feet."""
    c, z0, z1 = (8.9, 12.8), ROOF + 0.3, ROOF + 1.35
    whole = box(c[0] - 2.6, c[1] - 2.9, c[0] + 2.6, c[1] + 2.9).buffer(1.5, 5)
    hole = box(c[0] - 2.1, c[1] - 2.4, c[0] + 2.1, c[1] + 2.4).buffer(0.75, 4)
    for tri in cdt(whole.difference(hole)):
        t.face([(*q, z1) for q in tri], SILVER)
        t.face([(*q, z0) for q in tri[::-1]], SILVER)
    for shape, turn in ((whole, 1), (hole, -1)):
        pts = list(shape.exterior.coords)[:-1]
        if not shape.exterior.is_ccw:
            pts = pts[::-1]
        for a, b in zip(pts, pts[1:] + pts[:1], strict=True):
            t.face([(*a, z0), (*b, z0), (*b, z1), (*a, z1)][::turn], SILVER)
    for e in (-3.4, 0.0, 3.4):
        for n in (-3.7, 3.7):
            t.box(
                c[0] + e - 0.08, c[0] + e + 0.08, c[1] + n - 0.08, c[1] + n + 0.08, ROOF, z0, STEEL
            )


def entrance(w, s0, s1, head):
    """A glass door in a steel frame, before the wall."""
    w.slab(s0 - 0.08, s1 + 0.08, FLOOR, head, 0.05, "steel")
    count = max(1, round((s1 - s0) / 1.0))
    for k in range(count):
        a = s0 + (s1 - s0) * k / count
        w.flat(a + 0.07, a + (s1 - s0) / count - 0.07, FLOOR + 0.12, 42.75, "glass", 0.07)


def porch(t):
    """The porch on the south side: tall openings of glass behind round columns, a lean-to roof of
    blue-grey slate, and on its edge a white board with the name in dark letters."""
    t.box(-1.2, 20.2, -1.5, 5.35, STREET - 0.2, FLOOR, TERRACE)
    grey = dress(SIDING)
    with t.m.inferred():
        w = t.wall((-1.15, 5.3), (13.2, 5.3), grey)
        holes = [(0.9 + 1.52 * k, 0.9 + 1.52 * k + 1.36, FLOOR + 0.15, 43.05) for k in range(8)]
        w.row(FLOOR - 0.6, 43.4, holes, 2, 0.1, "sash")
        t.box(-1.15, -0.45, 4.9, 5.36, FLOOR, 43.4, BRICK)
    t.box(13.2, 16.8, 1.0, 5.4, FLOOR, 43.4, BRICK)
    lamps = t.wall((16.8, 1.0), (16.8, 4.2), {"white": WHITE})
    for s in (0.6, 1.4, 2.2):
        lamps.slab(s - 0.1, s + 0.1, 42.5, 42.8, 0.1, "white")
    front, eave = -1.7, 44.05
    t.box(-1.2, 16.8, front + 0.12, 5.3, 43.3, 43.4, WHITE, True)
    t.box(16.8, 20.2, front + 0.12, -0.4, 43.3, 43.5, WHITE, True)
    t.box(-1.25, 20.2, front, front + 0.12, 43.3, eave, WHITE, True)
    a, b = (front + 0.1, eave - 0.02), (5.35, 45.4)
    t.face([(-1.2, *a), (16.8, *a), (16.8, *b), (-1.2, *b)], SLATE)
    for e, back in ((-1.2, True), (16.8, False)):
        f = [(e, a[0], 43.4), (e, *a), (e, *b), (e, 5.35, 43.4)]
        t.face(f if back else f[::-1], WHITE)
    for e in (3.2, 7.2, 11.3):
        turned(t.m, at(e, -0.95), [(0.24, FLOOR), (0.24, 43.3)], WHITE, 16)
    for e in (16.9, 20.0):
        t.box(e - 0.06, e + 0.06, -1.55, -1.43, FLOOR, 43.3, STEEL)
    name = t.wall((-1.25, front), (20.2, front), {"ink": WHITE})
    letters.write(name, "CENTER FOR TECHNOLOGY + CREATIVITY", 0.42, name.len / 2, 43.46, "ink",
                  0.012)  # fmt: skip
    stairs(t, 14.0, 18.6, -1.5, FLOOR, 5, 0.34, -1, 39.95)


def footprint():
    """The ground that the building and its porch cover whole."""
    ring_ = [
        (-1.15, -1.45),
        (20.15, -1.45),
        (20.15, 4.3),
        (29.2, 4.3),
        (29.2, 32.2),
        (19.5, 32.2),
        (19.5, 36.9),
        (11.7, 36.9),
        (11.7, 32.9),
        (7.0, 32.9),
        (7.0, 38.3),
        (-1.1, 38.3),
    ]
    return Polygon([at(*p) for p in ring_])  # fmt: skip


def plaza():
    """The paving between the front and the sidewalk of Liberty Street, with the forecourt of the
    glass link, and the terrace on the south side."""
    parts = [
        (8.4, 11.6, 37.0, 45.0),
        (13.0, 29.0, 40.6, 45.0),
        (17.4, 19.4, 38.0, 41.0),
        (19.7, 29.2, 32.4, 40.7),
        (18.7, 27.5, -9.0, 4.1),
    ]
    return unary_union([Polygon([at(a, c), at(b, c), at(b, d), at(a, d)]) for a, b, c, d in parts])


def planting(m, ground):
    """The beds on the photographs: tall grass and shrubs before the wall with the name, a row of
    round shrubs along the porch, small plants beside its steps, pots under its roof."""
    z = ground
    blade, plume = (("leaf", f"flower_{c}", f"#{c}") for c in ("7f9a4a", "d6cba6"))
    for area in ((-0.6, 8.3, 40.42, 42.4), (-1.6, 13.6, -3.3, -1.55), (18.9, 22.6, -3.6, -1.55)):
        a, b, c, d = area
        garden.bed(m, [at(a, c), at(b, c), at(b, d), at(a, d)], z)
    for e, n, r, high in ((-0.6, 41.2, 1.1, 1.75), (0.7, 41.5, 0.9, 1.45), (-0.9, 40.0, 0.8, 1.3)):
        garden.grass(m, at(e, n), z(*at(e, n)), r, high, blade, plume)
    for k in range(11):  # low shrubs of uneven size
        p = at(7.7 - 0.6 * k, 41.05 + 0.75 * (k % 2))
        garden.bush(m, p, z(*p) - 0.08, 0.34 + 0.1 * (k * 3 % 4) / 2, 0.45 + 0.13 * (k * 2 % 5))
    for k in range(8):
        p = at(12.8 - 1.35 * k, -2.35)
        garden.bush(m, p, z(*p) - 0.05, 0.42, 0.75)
    for e in (1.0, 0.0, -0.9):
        garden.grass(m, at(e, -2.5), z(*at(e, -2.5)), 0.6, 0.9, blade, plume)
    for k in range(6):
        p = at(19.5 + 0.55 * k, -2.2 - 0.75 * (k % 2))
        garden.bush(m, p, z(*p) - 0.05, 0.26, 0.35)
    for k in range(6):
        c = at(4.4 + 0.55 * k, -0.7)
        turned(m, c, [(0.14, FLOOR), (0.2, FLOOR + 0.4), (0.0, FLOOR + 0.4)], DARK, 8)


def forecourt(m, ground):
    """Before the glass link: rails of metal beside its doors, and two benches."""
    for e in (20.3, 24.4, 28.6):
        a, b = at(e, 32.6), at(e, 35.6)
        for k in range(4):
            q = (a[0] + (b[0] - a[0]) * k / 3, a[1] + (b[1] - a[1]) * k / 3)
            m.box(q, N, (0.025, 0.025), ground(*q) - 0.2, ground(*q) + 0.95, LIGHT)
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        for up in (0.5, 0.92):
            top = ground(*mid) + up
            m.box(mid, N, (1.5, 0.025), top, top + 0.05, LIGHT, True)
    for e in (22.4, 26.5):
        c = at(e, 37.6)
        garden.bench(m, at(e - 0.95, 37.6), at(e + 0.95, 37.6), ground(*c), garden.GREY, -1)


def verge(m, p):
    """The grass between the sidewalk and the kerb of Liberty Street, broken by the paved drive
    before the glass link. UNVERIFIED: its width and where the drive's edges lie."""
    lawn = ("grass", "city_lawn", "#4b5d2c")
    kerb = lambda x, o: (x - 0.096 * o, -136.05 - 0.096 * (x - 236.0) - o)  # noqa: E731
    for a, b in ((233.0, 245.4), (255.2, 261.0)):
        ring_ = [kerb(b, 0.0), kerb(a, 0.0), kerb(a, 1.25), kerb(b, 1.25)]
        firstbaptist.turf(m, p.z, Polygon(ring_), lawn)


def trees(p):
    """One very big broad tree at the kerb before the sign and one small tree before the link."""
    kinds, mine = p.d["kinds"], Polygon([at(*q) for q in ((-2, 36), (31, 36), (31, 48), (-2, 48))])
    link = Polygon([at(*q) for q in ((19.6, 32), (31, 32), (31, 37), (19.6, 37))])
    out = [t for t in p.d["trees"] if not (mine | link).contains(Point(t[:2]))]
    out.append([*at(6.2, 45.4), 17.5, 6.8, kinds.index("LondonPlane")])
    out.append([*at(21.6, 39.6), 5.5, 1.9, kinds.index("RedMaple")])
    p.d["trees"] = out


def build(m, p):
    t = Site(m)
    for part in (wing, turret, mansion, links, porch):
        part(t)
    if p:
        planting(m, p.z)
        forecourt(m, p.z)
        trees(p)
        with m.inferred():
            verge(m, p)
