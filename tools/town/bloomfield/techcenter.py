"""The Center for Technology and Creativity on Liberty Street, part by part.

Where each part stands and how high it goes is from the 2023 scan. The forms, colours and the
windows of the street side and of the south porch are from the photographs that looks.json names.
UNVERIFIED: the windows of the west side, and what stands under the porch behind its glass."""

import math

import garden
import letters
from facade import Wall
from forms import ring, skin, turned
from shapely.geometry import Polygon
from shapely.ops import unary_union

ID = "786603392"
PLACE, TURN = (222.0, -183.0), math.radians(4.76)
E, N = (math.cos(TURN), -math.sin(TURN)), (math.sin(TURN), math.cos(TURN))
FLOOR, STREET, ROOF = 40.62, 39.6, 49.0

RED, BRICK = ("brick", "wall_a5584a", "#a5584a"), ("brick", "wall_a0705c", "#a0705c")
SIDING, STEEL = ("siding", "wall_3c3f46", "#3c3f46"), ("metal", "trim_2e3338", "#2e3338")
SLATE = ("shingle", "roof_6a6e74", "#6a6e74")
CREAM, STONE = ("limestone", "trim_e6dfcf", "#e6dfcf"), ("limestone", "stone_cfc6b2", "#cfc6b2")
CONCRETE, WHITE = ("concrete", "walk_c9c5bb", "#c9c5bb"), ("", "trim_f0efe9", "#f0efe9")
GLASS, GREEN = ("glass", "window", "#2b3640"), ("metal", "trim_35504b", "#35504b")
DARK, PALE = ("roof", "roof_4a5057", "#4a5057"), ("roof", "roof_dedcd5", "#dedcd5")


def at(e, n):
    """A plan point from the building's own axes: metres along the street and away from it."""
    return PLACE[0] + E[0] * e + N[0] * n, PLACE[1] + E[1] * e + N[1] * n


def dress(wall, frame=STEEL, trim=CREAM):
    return {"wall": wall, "trim": trim, "glass": GLASS, "frame": frame, "band": STONE,
            "steel": STEEL, "white": WHITE}  # fmt: skip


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
                if not arch:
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


def wing(t):
    """The brick wing in the west: a storey of brick under a slate mansard with white dormers."""
    brick = dress(BRICK)
    west, east, south, north, link = -1.15, 7.05, 5.35, 38.4, 26.8
    w = t.wall((east, north), (west, north), brick)
    t.windows(w, STREET - 0.4, 45.5, [(44.4, 41.55, 43.85, (1.9, 5.5, 6.8), 0.85, False)])
    for s in (1.9, 6.15):
        w.slab(s - 0.65, s + 0.65, 44.85, 45.3, 0.05, "band")
    w = t.wall((east, link), (east, north), brick)
    t.windows(w, STREET - 0.4, 45.5, [(44.4, 41.55, 43.85, (9.3,), 0.85, False)])
    with t.m.inferred():
        w = t.wall((west, north), (west, south), brick)
        n = [2.2 + 4.1 * k for k in range(8)]
        t.windows(w, STREET - 0.4, 45.5, [(44.4, 41.55, 43.85, n, 0.95, False)], 1)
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
        t.face([(*foot[a], low), (*foot[b], low), (*top[b], high), (*top[a], high)], SLATE)
    t.dormer((4.4, north + 0.05), (0, 1), 2.3, 45.9, 48.4, 1.3)
    for n in (33.2, 29.7, 15.9, 13.2):
        t.dormer((west - 0.05, n), (-1, 0), 2.3, 45.9, 48.3, 1.3)
    for e in (1.8, 5.4, 9.8, 13.4):
        t.dormer((e, south - 0.05), (0, -1), 2.2, 45.9, 48.3, 1.3)
    t.box(-0.35, 6.2, link, 37.5, ROOF - 0.2, ROOF, DARK)


def turret(t):
    """The bay of the mansion's front: eight sides, and a slate spire with a flat cap."""
    c, r, turn = at(15.0, 37.0), 1.95, math.pi / 8 - TURN
    m = t.m
    turned(m, c, [(r + 0.05, STREET - 0.4), (r + 0.05, 41.0)], STONE, 8, turn)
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
        corbels(w)
    rows = [(r, 48.45), (r + 0.4, 48.55), (r + 0.4, 48.85), (r + 0.1, 49.0)]
    turned(m, c, rows, CREAM, 8, turn)
    turned(m, c, [(r + 0.1, 49.0), (0.72, 53.5)], SLATE, 8, turn)
    cap = [(0.72, 53.4), (1.0, 53.7), (1.0, 54.0), (0.85, 54.1), (0.0, 54.25)]
    turned(m, c, cap, CREAM, 8, turn)


def corbels(w):
    """The row of brick teeth under a cornice."""
    count = max(2, round(w.len / 0.42))
    for k in range(count):
        s = w.len * (k + 0.5) / count
        w.slab(s - 0.1, s + 0.1, 47.95, 48.45, 0.14, "wall")
    w.slab(0, w.len, 47.8, 47.95, 0.06, "wall")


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
            w.slab(-0.05, w.len + 0.05, STREET - 0.4, ground, 0.05, "band", ends=False)
            t.windows(w, ground, 48.45, [(*first, low, 0.95, True), (*second, high, 0.95, False)])
            corbels(w)
    door = walls[0][0]
    door.slab(0.7, 1.9, ground, 43.6, 0.04, "white")
    door.flat(0.85, 1.75, 43.0, 43.5, "glass", 0.06)
    edge = [(east, south), (east, north), (west, north), (west, south)]
    t.cornice(edge, 48.45, 48.95, 0.42)
    low, high, d, lean = 48.95, 52.1, 0.2, 0.75
    foot = [(west - d, south), (east + d, south), (east + d, north + d), (west - d, north + d)]
    top = [(west + lean, south), (east - lean, south), (east - lean, north - lean),
           (west + lean, north - lean)]  # fmt: skip
    skin(t.m, [at(*p) for p in foot], [at(*p) for p in top], low, high, SLATE)
    t.cornice([top[1], top[2], top[3], top[0]], high, 52.4, 0.18)
    t.box(west + lean, east - lean, south, north - lean, high, 52.42, PALE)
    gable(t, (east + 0.1, 30.0), (1, 0))
    gable(t, (east + 0.1, 34.4), (1, 0))
    gable(t, (18.2, north + 0.1), (0, 1))
    gable(t, (west - 0.1, 33.8), (-1, 0))
    t.box(12.9, 17.2, 21.0, 25.4, 52.4, 53.6, SIDING)  # on the roof, over the stairs
    stairs(t, 17.5, 19.3, north, ground, 6)


def gable(t, c, out):
    """A white dormer under a small slate gable."""
    t.dormer(c, out, 1.35, 49.0, 50.9, 1.2, 1)
    u = (-out[1], out[0])

    def p(s, d, z):
        return c[0] + u[0] * s + out[0] * d, c[1] + u[1] * s + out[1] * d, z

    t.face([p(-0.95, 0.2, 50.75), p(0.95, 0.2, 50.75), p(0, 0.2, 51.65)], WHITE)
    for s in (-1, 1):
        q = [p(s * 0.95, 0.3, 50.75), p(0, 0.3, 51.7), p(0, -1.3, 51.7), p(s * 0.95, -1.3, 50.75)]
        t.face(q if s < 0 else q[::-1], SLATE)
        t.face(q[::-1] if s < 0 else q, WHITE)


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
    # east link: pale below, dark above
    w = t.wall((29.3, 32.3), (19.6, 32.3), dark | {"wall": CREAM, "frame": GREEN})
    w.row(STREET - 0.4, 44.2, [(s, s + 1.7, 41.0, 43.7) for s in (0.8, 3.2, 5.6, 7.6)], 2, 0.12,
          "grid")  # fmt: skip
    w = t.wall((29.3, 32.3), (19.6, 32.3), dark)
    w.row(44.2, 48.5, [(s, s + 1.4, 45.4, 47.4) for s in (1.0, 3.9, 6.8)], 2, 0.12, "sash")
    t.box(19.6, 29.3, 26.0, 32.3, 48.3, 48.5, PALE)
    with t.m.inferred():  # the east side: no photograph shows it
        n = [2.0 + 3.7 * k for k in range(8)]
        w = t.wall((29.3, 4.2), (29.3, 32.3), dark | {"wall": CREAM, "frame": GREEN})
        w.row(STREET - 0.4, 44.2, [(s, s + 1.7, 41.0, 43.7) for s in n[:7]], 2, 0.12, "grid")
        w = t.wall((29.3, 4.2), (29.3, 32.3), dark)
        w.row(44.2, 48.4, [(s, s + 1.4, 45.4, 47.4) for s in n[:7]], 2, 0.12, "sash")
        w.flat(0, 21.8, 48.4, ROOF, "wall")
    # the back block, one flat roof with its machines
    w = t.wall((16.8, 4.2), (29.3, 4.2), dark)
    w.row(FLOOR - 0.6, 49.1, [(8.0, 9.4, 45.0, 47.2)], 2, 0.12, "sash")
    entrance(w, 0.7, 1.7, 43.0)
    t.wall((16.8, 6.3), (16.8, 4.2), dark).flat(0, 2.1, FLOOR - 0.6, 49.1, "wall")
    t.box(-0.35, 16.8, 6.3, 26.8, ROOF - 0.2, ROOF, DARK)
    t.wall((29.3, 26.0), (19.6, 26.0), dark).flat(0, 9.7, 48.3, ROOF, "wall")
    t.box(16.8, 29.3, 4.2, 26.0, ROOF - 0.2, ROOF, PALE)
    white = ("metal", "screen_dcdcd6", "#dcdcd6")
    ducts = [
        (5.7, 13.6, 9.2, 10.4, 50.2),
        (5.7, 7.4, 10.4, 17.4, 50.2),
        (7.4, 12.6, 16.0, 17.4, 50.6),
        (12.4, 13.6, 10.4, 13.6, 50.2),
        (12.6, 19.8, 13.4, 15.2, 51.1),
        (17.0, 19.8, 15.2, 18.2, 51.0),
        (19.6, 27.2, 12.0, 13.2, 50.3),
        (21.0, 22.0, 13.2, 22.0, 50.2),
        (23.8, 28.8, 18.0, 20.4, 51.0),
        (22.0, 28.0, 22.6, 24.2, 50.0),
    ]
    for e0, e1, n0, n1, z in ducts:
        t.box(e0, e1, n0, n1, ROOF, z, white)


def entrance(w, s0, s1, head):
    """A glass door in a steel frame, before the wall."""
    w.slab(s0 - 0.08, s1 + 0.08, FLOOR, head, 0.05, "steel")
    count = max(1, round((s1 - s0) / 1.0))
    for k in range(count):
        a = s0 + (s1 - s0) * k / count
        w.flat(a + 0.07, a + (s1 - s0) / count - 0.07, FLOOR + 0.12, 42.75, "glass", 0.07)


def porch(t):
    """The porch on the south side: glass behind round columns, a white roof with the name on its
    edge, and dark steel screens."""
    t.box(-1.2, 20.2, -1.5, 5.35, STREET - 0.2, FLOOR, CONCRETE)
    grey = dress(SIDING)
    with t.m.inferred():
        w = t.wall((-1.15, 5.3), (13.2, 5.3), grey)
        holes = [(0.9 + 1.52 * k, 0.9 + 1.52 * k + 1.36, FLOOR + 0.15, 43.05) for k in range(8)]
        w.row(FLOOR - 0.6, 43.4, holes, 2, 0.1, "sash")
        t.box(-1.15, -0.45, 4.9, 5.3, FLOOR, 43.4, BRICK)
    t.box(13.2, 16.8, 1.0, 5.4, FLOOR, 43.4, BRICK)
    lamps = t.wall((16.8, 1.0), (16.8, 4.2), {"white": WHITE})
    for s in (0.6, 1.4, 2.2):
        lamps.slab(s - 0.1, s + 0.1, 42.5, 42.8, 0.1, "white")
    t.box(-1.2, 17.2, -1.7, 0.4, 43.3, 43.75, WHITE, True)
    t.box(17.2, 20.2, -1.7, -0.4, 43.3, 43.75, WHITE, True)
    t.box(-1.2, 16.8, 0.4, 5.3, 43.3, 43.5, WHITE, True)
    a, b = (0.4, 43.62), (5.35, 45.0)
    t.face([(-1.2, *a), (16.8, *a), (16.8, *b), (-1.2, *b)], ("roof", "roof_55665f", "#55665f"))
    for e, back in ((-1.2, True), (16.8, False)):
        f = [(e, 0.4, 43.4), (e, *a), (e, *b), (e, 5.35, 43.4)]
        t.face(f if back else f[::-1], WHITE)
    for e in (3.2, 7.2, 11.3):
        turned(t.m, at(e, -0.95), [(0.24, FLOOR), (0.24, 43.3)], WHITE, 16)
    screen(t, -1.0, 13.4, 43.8, 44.85, 6)
    screen(t, 13.4, 20.1, 43.8, 45.9, 4)
    screen(t, 14.7, 16.6, FLOOR, 43.3, 1)
    screen(t, 18.8, 20.1, FLOOR, 43.3, 1)
    name = t.wall((3.0, -1.7), (19.0, -1.7), {"white": ("", "letters_white", "#f2f1ec")})
    letters.write(name, "CENTER FOR TECHNOLOGY + CREATIVITY", 0.38, 8.4, 43.78, "white", 0.06)
    for tri in letters.word("CENTER FOR TECHNOLOGY + CREATIVITY", 0.38)[0]:  # their backs
        back = [name.at(8.4 + x, 43.78 + y, 0.0598) for x, y in tri]
        t.m.poly(back[::-1], name.mats["white"])
    disc = name.at(14.9, 45.0, 0.0)
    circle = [(math.cos(k * math.pi / 12), math.sin(k * math.pi / 12)) for k in range(24)]
    t.m.poly([name.at(14.9 + 0.55 * x, disc[2] + 0.55 * z, 0.05) for x, z in circle],
             name.mats["white"])  # fmt: skip
    stairs(t, 14.0, 18.6, -1.5, FLOOR, 5, 0.34, -1, 39.95)


def screen(t, e0, e1, z0, z1, count):
    """Steel posts with bars between them, through which one sees."""
    n = -1.45
    for k in range(count + 1):
        e = e0 + (e1 - e0) * k / count
        t.box(e - 0.05, e + 0.05, n - 0.05, n + 0.05, z0, z1, STEEL)
    rows = round((z1 - z0) / 0.14)
    for k in range(rows + 1):
        z = z0 + (z1 - z0) * k / rows
        half = 0.045 if k in (0, rows) else 0.018
        for out in (-1, 1):
            f = [(e0, n, z - half), (e1, n, z - half), (e1, n, z + half), (e0, n, z + half)]
            t.face(f if out < 0 else f[::-1], STEEL)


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
    """The paving between the front and the sidewalk of Liberty Street."""
    parts = [(8.4, 11.6, 37.0, 45.0), (13.0, 29.0, 40.6, 45.0), (17.4, 19.4, 38.0, 41.0)]
    return unary_union([Polygon([at(a, c), at(b, c), at(b, d), at(a, d)]) for a, b, c, d in parts])


def planting(m, ground):
    """The beds on the photographs: tall grass and shrubs before the wall with the name, a row of
    round shrubs along the porch, small plants beside its steps, pots under its roof."""
    z = ground
    blade, plume = (("leaf", f"flower_{c}", f"#{c}") for c in ("7f9a4a", "d6cba6"))
    for area in ((-0.6, 8.3, 40.42, 42.4), (-1.6, 13.6, -3.3, -1.55), (18.9, 22.6, -3.6, -1.55)):
        a, b, c, d = area
        garden.bed(m, [at(a, c), at(b, c), at(b, d), at(a, d)], z)
    for e, n in ((7.4, 41.2), (6.5, 41.6), (5.7, 41.1)):
        garden.grass(m, at(e, n), z(*at(e, n)), 0.75, 1.15, blade, plume)
    for k in range(5):
        p = at(4.6 - 1.05 * k, 41.0)
        garden.bush(m, p, z(*p) - 0.05, 0.52, 0.8)
    for k in range(7):
        p = at(4.9 - 0.8 * k, 41.95)
        garden.bush(m, p, z(*p) - 0.05, 0.38, 0.45)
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


def build(m, p):
    t = Site(m)
    for part in (wing, turret, mansion, links, porch):
        part(t)
    if p:
        planting(m, p.z)
