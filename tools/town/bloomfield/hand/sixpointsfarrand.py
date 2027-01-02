"""Six Points at Bloomfield Station, 26-34 Farrand Street (2021): four floors of flats round two
courts on a base of two floors. Outline, courts and heights are the laser scan's (the plan's outline
is a few metres off; its small body at the south-west corner, s-235_-306, is the end of this
building). The middle of the Farrand Street side follows the photograph of 2021 (renj.com), measured
on it with a camera fitted to the scan. The south-east end (the corner with its steel trellis, the
terrace over the drive, the pier, the flats over them, the south side to the stair tower) follows
the developer's picture from the air (chapartners.com, 2021 to 2023), its places by eye; the south
side west of that tower a photograph from the street (montclair.edu). Seen in the street, October
2026: star and name at the south-west corner, the entrance block and the shop windows at the north
end of Farrand Street, the wings' plain ends to the railway (places and sizes by eye). The narrow
north-west end and the base along the railway are in no source: UNVERIFIED."""

import math

import garden
import letters
import looks
from hand.royal import GLASS, Face, cap, footprint_of, grid, volume
from shapely.geometry import Point, Polygon
from shapes import cdt

IDS = {"535108975", "s-235_-306"}
LOW = 37.8
START, U = (-232.9, -188.7), (0.43396, -0.90093)
FLOORS = [7.8, 11.1, 14.4, 17.65]
TOP = 21.5
MATS = {
    "wall": looks.material("siding", "#d5d7d9"),
    "boards": looks.material("siding", "#adadb5"),
    "white": looks.paint("#d3d3d8", "metal"),
    "slate": looks.paint("#6b7a87", "metal"),
    "deep": looks.paint("#596874", "metal"),
    "stone": looks.material("limestone", "#efe2c9"),
    "rough": looks.material("limestone", "#f4f1ea"),
    "pale": looks.paint("#eceded", "metal"),
    "sill": looks.paint("#d9d2c2"),
    "wood": looks.paint("#b5835f"),
    "cap": looks.paint("#575359", "metal"),
    "frame": looks.paint("#eceeee", "metal"),
    "rail": looks.paint("#e8eaea", "metal"),
    "grey": looks.paint("#9aa2ab", "metal"),
    "iron": looks.paint("#4d545b", "metal"),
    "yellow": looks.paint("#d9b23a", "metal"),
    "dark": looks.paint("#1e2022"),
    "ink": looks.paint("#34383d", "metal"),
    "handle": looks.paint("#b9bcbe", "metal"),
    "step": looks.paint("#a9a79f"),
    "mulch": garden.MULCH,
    "glass": GLASS,
}
ROOF = ("plaster", "roof_dcdcd9", "#dcdcd9")
FLOOR = ("concrete", "roof_bdb9b0", "#bdb9b0")


def spot(s, d=0.0):
    """`s` metres down Farrand Street from the north corner, `d` metres into the block."""
    return START[0] + U[0] * s + U[1] * d, START[1] + U[1] * s - U[0] * d


def slats(w, a, b, z0, z1):
    """A band of wooden boards along the wall."""
    n = max(2, round((z1 - z0) / 0.24))
    w.flat(a, b, z0, z1, "iron", 0.02)
    for k in range(n):
        z = z0 + (z1 - z0) * k / n
        w.slab(a, b, z + 0.03, z + 0.2, 0.1, "wood", back=0.02, ends=False)


def lounge(w):
    """Left of the entrance tower: wide windows under a sunshade, small ones under the boards."""
    n = w.len
    w.flat(0, n, -1.2, 8.9, "stone")
    w.slab(0, n, 8.75, 8.95, 0.1, "sill")
    slats(w, 0, n, 3.35, 4.35)
    k = max(1, round(n / 8.4))
    for i in range(k):
        s = n - (n / k) * i
        for a, b in ((s - 3.7, s - 0.5), (s - 7.7, s - 4.4)):
            w.win(a, b, 4.85, 7.35, 2, 0)
            mid = (a + b) / 2
            for p in (mid - 1.2, mid + 0.3):
                w.win(p, p + 0.95, 1.35, 2.9, 1, 0)
                w.flat(p, p + 0.95, 0.35, 1.35, "grey", 0.03)
                w.slab(p - 0.05, p + 1.0, 0.22, 0.35, 0.08, "sill")
    a = 0.3  # the sunshade of steel and boards, on ties
    w.slab(a, n - 0.1, 7.75, 7.87, 1.75, "iron", back=1.62)
    w.slab(a, n - 0.1, 7.75, 7.87, 0.1, "iron")
    for i in range(23):
        s = a + (n - 0.25 - a) * i / 22
        w.slab(s, s + 0.13, 7.77, 7.87, 1.65, "wood", ends=True)


def entrance(m):
    """The slate tower of two floors with the name on its canopy; from metre 58.7 to 49.5."""
    f = Face(m, spot(58.7, -1.0), spot(49.5, -1.0), LOW, MATS)
    n = f.len
    f.pierced(-1.2, 11.1, [], "slate")
    f.flat(1.7, 7.5, -0.4, 3.35, "iron", 0.02)
    f.win(1.8, 7.4, -0.2, 3.25, 5, 0.78, frame="iron", out=0.04)
    f.win(3.5, 5.6, -0.2, 2.5, 2, 0, out=0.09)
    # the tall window: three columns, the third row of its five in grey sheets
    a, b = 1.7, 7.5
    f.flat(a, b, 4.4, 10.3, "frame", 0.03)
    cols, rows = (0, 0.42, 0.62, 1), (0, 0.33, 0.52, 0.68, 0.84, 1)
    for p, q in zip(cols, cols[1:], strict=False):
        for k, (y, z) in enumerate(zip(rows, rows[1:], strict=False)):
            f.flat(a + (b - a) * p + 0.05, a + (b - a) * q - 0.05, 4.4 + 5.9 * y + 0.05,
                   4.4 + 5.9 * z - 0.05, "grey" if k == 1 else "glass", 0.055)  # fmt: skip
    f.slab(0.5, n + 0.1, 3.55, 3.9, 1.8, "iron")
    for x, z in ((-0.035, 0.03), (0.035, -0.02)):  # the white edge of the dark letters
        letters.write(f, "SIX POINTS", 0.62, 5.6 + x, 3.96 + z, "frame", 1.7 + 0.1 * x)
    letters.write(f, "SIX POINTS", 0.62, 5.6, 3.96, "ink", 1.74)
    for s, d0 in ((0.0, 4.2), (n, 4.2)):
        p, q = f.at(s, 0)[:2], f.at(s, 0, -d0)[:2]
        r = Face(m, q, p, LOW, MATS) if s == 0 else Face(m, p, q, LOW, MATS)
        r.flat(0, d0, -1.2, 11.1, "slate")
    ring = [f.at(s, 0, o)[:2] for s, o in ((0, 0), (n, 0), (n, -4.2), (0, -4.2))]
    cap(m, ring, LOW + 10.95, LOW + 11.45, 0.65, MATS["cap"])
    m.poly([(*q, LOW + 11.4) for q in ring], ROOF)


def garage(w):
    """Right of it, metre 49.5 to 29: the open bays with their yellow bars, wooden shutters over."""
    n = w.len
    ways = [(0.3, 3.6), (4.4, 9.4), (10.2, 15.2)]
    w.pierced(-1.2, 8.9, [(a, b, -0.2, 3.1) for a, b in ways], "stone", 7.0)
    for a, b in ways:
        w.slab(a + 0.2, b - 0.2, 2.72, 2.86, -0.5, "yellow", back=-0.64)
    slats(w, 0, n, 3.35, 4.35)
    w.slab(0, n, 8.75, 8.95, 0.1, "sill")
    for s in (2.0, 5.6, 10.0, 14.4, 18.0):
        w.flat(s - 0.75, s + 0.75, 4.7, 7.1, "frame", 0.02)
        w.flat(s - 0.68, s + 0.68, 5.45, 7.03, "dark", 0.035)
        w.flat(s - 0.68, s + 0.68, 4.77, 5.4, "grey", 0.035)
        for k in range(4):
            a = s - 0.6 + 0.32 * k
            w.slab(a, a + 0.18, 5.45, 7.03, 0.1, "wood", back=0.035)
    w.win(n - 3.6, n - 2.4, 0.4, 2.9, 1, 0.5)


def base(w):
    """The base elsewhere: stone with windows of small panes, a dark slab along the top."""
    n = w.len
    w.flat(0, n, -1.6, 8.9, "stone")
    w.slab(0, n, 8.75, 8.95, 0.1, "sill")
    k = max(1, round(n / 5.0))
    for i in range(k):
        s = n * (i + 0.5) / k
        if n > 3:
            w.win(s - 1.0, s + 1.0, 4.5, 6.9, 3, (0.33, 0.66))
            w.win(s - 1.0, s + 1.0, 0.7, 2.9, 3, (0.33, 0.66))


def pavilion(m, ground):
    """The entrance block that stands forward at metre 29 to 20.5: rough white stone, tall glass
    over two floors, a flat dark top edge."""
    ring = [spot(29.0, 0.9), spot(20.5, 0.9), spot(20.5, 3.4), spot(29.0, 3.4)]
    f = Face(m, ring[0], ring[1], LOW, MATS)
    n = f.len
    f.flat(0, n, -1.6, 9.3, "rough")
    foot = ground(*f.at(n / 2, 0, 0.5)[:2]) - LOW
    f.win(1.7, n - 1.7, foot + 0.25, 7.9, 4, (0.36, 0.52, 0.76), frame="iron")
    f.enter(n / 2, ground, 1.9, "iron")
    for a, b in ((ring[1], ring[2]), (ring[3], ring[0])):
        w = Face(m, a, b, LOW, MATS)
        w.flat(0, w.len, -1.6, 9.3, "rough")
    cap(m, ring, LOW + 9.3, LOW + 9.75, 0.5, MATS["cap"])
    m.poly([(*q, LOW + 9.7) for q in ring], FLOOR)


def shopfront(w):
    """Right of it: dark framed windows like a shop's, the band of wood, shutters on floor 2."""
    n = w.len
    w.flat(0, n, -1.6, 8.9, "stone")
    w.slab(0, n, 8.75, 8.95, 0.1, "sill")
    slats(w, 0, n, 3.35, 4.35)
    for k in range(3):
        s = n * (k + 0.5) / 3
        w.win(s - 1.8, s + 1.8, 0.55, 3.15, 3, 0.78, frame="iron")
        shuttered(w, s, 1.5, 4.85, 7.2)


def railway(w):
    """The wings' ends to the railway: plain pale grey boards, few windows, one dark blue strip."""
    n = w.len
    w.flat(0, n, 7.5, TOP, "wall")
    w.slab(0, n, TOP - 0.25, TOP + 0.03, 0.12, "pale")
    w.flat(n * 0.44, n * 0.56, 7.5, TOP - 0.25, "slate", 0.03)
    for s in (n * 0.24, n * 0.78):
        for z in FLOORS:
            w.win(s - 0.5, s + 0.5, z + 0.75, z + 2.6, 1, 0.42)


def plain(w, a, b, panes, wall="white", frames=()):
    """White sheets with windows; `frames`: fields of slate round two floors of windows."""
    w.flat(a, b, 7.5, TOP, wall)
    for p, q in frames:
        w.flat(p, q, FLOORS[0] + 0.2, FLOORS[3] - 0.15, "slate", 0.012)
    for z in FLOORS[1:]:
        w.flat(a, b, z - 0.13, z + 0.07, "pale", 0.02)
    w.slab(a, b, TOP - 0.25, TOP + 0.03, 0.12, "pale")
    for s, n in panes:
        h = 0.48 * n + 0.05
        for z in FLOORS:
            w.win(s - h, s + h, z + 0.75, z + 2.6, n, 0.42)


def bay(m, w, a, b):
    """A slate bay with a window and a balcony in its open corner, a dark roof over it."""
    f = w.part(a, b, 1.3)
    n = f.len
    c = n * 0.54
    f.flat(0, c, 7.5, 21.6, "slate")
    f.flat(c, n, 21.0, 21.6, "slate")
    for k, z in enumerate(FLOORS):
        f.slab(0, c, z - 0.13, z + 0.07, 0.05, "pale", ends=False)
        f.win(0.75, c - 0.35, z + 0.75, z + 2.6, 3, 0.42)
        if k:
            f.slab(c, n, z - 0.2, z, 0.0, "pale", back=-1.3)
            f.slab(c, n, z + 0.98, z + 1.05, 0.0, "rail", back=-0.07)
            for i in range(9):
                s = c + 0.03 + (n - c - 0.06) * i / 8
                f.flat(s - 0.03, s + 0.03, z, z + 0.98, "rail", -0.03)
    f.slab(n - 0.16, n, 7.5, 21.0, 0.0, "pale", back=-0.16)
    back = w.part(a + c, b, 0.0)
    back.flat(0, back.len, 7.5, 21.6, "deep", 0.01)
    for z in FLOORS:
        back.doors(0.5, back.len - 0.5, z)
    for s, turn in ((0, -1), (c, 1)):
        face = [f.at(s, 7.5), f.at(s, 7.5, -1.3), f.at(s, 21.6, -1.3), f.at(s, 21.6)]
        m.poly(face[::turn], MATS["slate"])
    ring = [f.at(s, 0, o)[:2] for s, o in ((0, 0), (n, 0), (n, -3.4), (0, -3.4))]
    for i, j in ((1, 2), (2, 3), (3, 0)):
        v = Face(m, ring[i], ring[j], LOW, MATS)
        v.flat(0, v.len, 21.0, 21.6, "slate")
    cap(m, ring, LOW + 21.55, LOW + 22.0, 0.55, MATS["cap"])
    m.poly([(*q, LOW + 21.95) for q in ring], ROOF)
    # the ceiling over the open corner: without it one looks up from the street into the sky
    soffit = [f.at(s, 21.0, o) for s, o in ((c, 0), (c, -1.3), (n, -1.3), (n, 0))]
    m.poly(soffit, MATS["slate"])


def farrand(m):
    """The flats over Farrand Street, from metre 83 to 7: the photographs show metre 83 to
    12."""

    def side(w):
        at = lambda s: 83.0 - s  # noqa: E731
        plain(w, at(83), at(77), [(at(79.8), 2)])
        bay(m, w, at(77), at(69.5))
        plain(w, at(69.5), at(62), [(at(68.3), 2), (at(64.6), 3)],
              frames=[(at(66.6), at(62.6))])  # fmt: skip
        plain(w, at(62), at(44.5), [(at(59.5), 3), (at(55.2), 3), (at(51.4), 3), (at(46.6), 3)],
              frames=[(at(61.4), at(57.4)), (at(53.6), at(49.4))])  # fmt: skip
        bay(m, w, at(44.5), at(36.8))
        plain(w, at(36.8), at(22.4), [(at(35.4), 2), (at(31.8), 3), (at(28.0), 3), (at(24.2), 2)],
              frames=[(at(33.6), at(30.0)), (at(29.8), at(26.2))])  # fmt: skip
        bay(m, w, at(22.4), at(14.7))
        with m.inferred():
            plain(w, at(14.7), w.len, [(at(13.0), 2), (at(9.6), 3)])

    return side


def rhythm(m):
    """The same parts by turns, where no photograph shows the wall (UNVERIFIED)."""

    def side(w):
        n = w.len
        if n < 6:
            w.flat(0, n, 7.5, TOP, "slate")
            return
        k = max(1, round(n / 14.0))
        for i in range(k):
            a, b = n * i / k, n * (i + 1) / k
            c = a + (b - a) * 0.6
            plain(w, a, c, [(a + (c - a) * 0.28, 3), (a + (c - a) * 0.74, 2)])
            plain(w, c, b, [((b + c) / 2, 2)], "slate")

    return side


def court(w):
    grid(w, 7.5, TOP, FLOORS, 4.4, 1.9, "wall", 1.85, 0.75)
    n = int(w.len / 9)
    for k in range(n if w.len > 14 else 0):
        s = w.len * (k + 0.5) / n + 2.2
        for z in FLOORS[1:]:
            if s + 1.3 < w.len:
                w.balcony(s - 1.3, s + 1.3, z, 1.4, step=0.45)


WEST, CORNER = (-235.48, -309.96), (-195.8, -289.2)  # the south wall of the base, end to end
BASE = [CORNER, spot(84.0, -0.6), spot(58.7, -0.4), spot(49.5, 1.9), spot(6.5, 2.4),
        (-279.7, -216.3), (-265.2, -255.3), (-247.6, -286.4), (-240.05, -303.5), (-237.8, -308.2),
        WEST]  # fmt: skip
# the flats' south wall: its west end, where it turns, its east end; the east wall's own turn
SOUTH, EAST = [(-237.41, -307.94), (-222.9, -300.9), (-197.8, -286.6)], (-197.9, -277.5)
RECESS = 16.2  # from here north the base's east wall is open: a terrace over the drive


def beam(m, p, q, z0, z1, thick, mat):
    """A bar from p to q."""
    n = math.dist(p, q)
    m.box(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), ((q[0] - p[0]) / n, (q[1] - p[1]) / n),
          (n / 2, thick / 2), LOW + z0, LOW + z1, MATS[mat], bottom=True)  # fmt: skip


def shuttered(w, s, wide, z0, z1):
    """An opening without glass: one half dark, upright boards in the other, a grey sheet below."""
    a, b = s - wide / 2, s + wide / 2
    w.flat(a - 0.08, b + 0.08, z0 - 0.08, z1 + 0.08, "iron", 0.02)
    w.flat(a, b, z0, z1, "dark", 0.035)
    w.flat(a, b, z0, z0 + 0.7, "grey", 0.05)
    w.slab(a - 0.12, b + 0.12, z0 - 0.22, z0 - 0.08, 0.1, "sill")
    n = max(2, round(wide * 2.6))
    for k in range(n):
        q = s + (b - s) * k / n
        w.slab(q, q + (b - s) / n * 0.62, z0 + 0.74, z1, 0.12, "wood", back=0.035)


def star(w, s, z, high=0.95):
    """The sign on the corners: three crossed bars, one of them short."""
    for turn, long in ((90, high), (32, high), (-32, high * 0.8)):
        c, d = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        ring = [(c * long * i - d * 0.09 * j, d * long * i + c * 0.09 * j)
                for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]  # fmt: skip
        w.m.poly([w.at(s + x, z + y, 0.12) for x, y in ring], w.mats["ink"])


def slits(w, rows):
    """Long thin stones in the rough wall: (place, height, length)."""
    for k, (s, z, long) in enumerate(rows):
        w.flat(s, s + long, z, z + 0.16, "sill" if k % 3 else "grey", 0.03)


def pier(m, w):
    """The white pier under a dark slab, left of the lounge: one large window over a small door."""
    n = w.len
    f = w.part(0, n, 0.5)
    f.flat(0, n, -1.2, 9.6, "rough")
    f.flat(1.4, n - 1.4, 4.75, 7.75, "iron", 0.03)
    f.win(1.55, n - 1.55, 4.9, 7.6, 4, (0.33, 0.66), frame="iron", out=0.05)
    f.flat(n * 0.38, n * 0.38 + 1.1, -0.6, 2.2, "iron", 0.03)
    ring = [f.at(s, 0, o)[:2] for s, o in ((0, 0), (n, 0), (n, -3.0), (0, -3.0))]
    for i, j in ((1, 2), (3, 0)):
        v = Face(m, ring[i], ring[j], LOW, MATS)
        v.flat(0, v.len, -1.2, 9.6, "rough")
    cap(m, ring, LOW + 9.55, LOW + 10.0, 0.4, MATS["cap"])
    m.poly([(*q, LOW + 9.95) for q in ring], FLOOR)


def east_base(m, w):
    """Toward the junction: the white corner, three shuttered openings over a trellis, and the
    terrace over the drive with its frame of steel and wood."""
    r, n = RECESS, w.len
    w.flat(0, 4.4, -1.6, 8.9, "rough")
    w.flat(4.4, r, -1.6, 8.9, "stone")
    w.slab(0, r, 8.75, 9.0, 0.08, "sill", back=-0.3)
    for s in (6.8, 10.3, 13.8):
        shuttered(w, s, 2.1, 4.6, 7.2)
    for s in (4.9, 8.4, 11.9):
        w.slab(s, s + 0.14, -0.6, 4.4, 0.4, "iron", back=0.26)
    for k in range(9):
        w.slab(4.9, 12.0, 0.5 + 0.44 * k, 0.56 + 0.44 * k, 0.36, "iron", back=0.3)
    # the drive under it and the parapet before it
    g = w.part(r, n)
    g.pierced(-1.2, 5.3, [(1.0, g.len - 1.8, -0.4, 3.3)], "stone", 6.0)
    slats(g, 0, g.len, 3.75, 4.95)
    g.slab(0, g.len, 5.3, 5.45, 0.08, "sill", back=-0.3)
    deep, ways = 2.05, ((0, 0), (g.len, 0), (g.len, -2.05), (0, -2.05))
    ring = [g.at(s, 0, o)[:2] for s, o in ways]
    inner = Face(m, g.at(g.len, 0, -0.3)[:2], g.at(0, 0, -0.3)[:2], LOW, MATS)
    inner.flat(0, inner.len, 4.1, 5.35, "stone")
    m.poly([(*q, LOW + 4.1) for q in ring], FLOOR)
    back = g.part(0, g.len, -deep)
    back.flat(0, g.len, 4.1, 7.9, "stone")
    for k in range(12):
        back.slab(0.2 + 0.26 * k, 0.36 + 0.26 * k, 4.2, 7.3, 0.08, "wood")
    back.win(4.4, g.len - 0.4, 4.2, 6.9, 4, 0, frame="iron")
    for p, q in ((ring[3], ring[0]), (ring[1], ring[2])):
        v = Face(m, q, p, LOW, MATS)
        v.flat(0, v.len, 4.1, 8.9, "stone")
    for s in (1.4, 4.6, 7.8):
        m.box(g.at(s, 0, -0.12)[:2], (1, 0), (0.08, 0.08), LOW + 5.4, LOW + 8.2, MATS["iron"])
        beam(m, g.at(s, 0, -deep)[:2], g.at(s, 0, 0.7)[:2], 8.2, 8.42, 0.12, "iron")
    for o in (-1.9, -0.12, 0.7):
        beam(m, g.at(1.0, 0, o)[:2], g.at(8.2, 0, o)[:2], 8.2, 8.42, 0.12, "iron")
    for k in range(9):
        s = 1.8 + 0.7 * k
        beam(m, g.at(s, 0, -1.85)[:2], g.at(s, 0, 0.65)[:2], 8.24, 8.38, 0.12, "wood")


def corner_trellis(m, ground):
    """The curved steel trellis round the south-east corner: bars on posts, tied to the wall."""
    x, y = CORNER

    def out(d, t):
        return x + d * math.cos(math.radians(t)), y + d * math.sin(math.radians(t))

    arc = [out(3.5, -122 + 17 * k) for k in range(11)]
    for k in (0, 3, 7, 10):
        z = ground(*arc[k]) - LOW
        m.box(arc[k], (1, 0), (0.08, 0.08), LOW + z - 0.2, LOW + 7.1, MATS["iron"])
    for k in range(17):
        for p, q in zip(arc, arc[1:], strict=False):
            beam(m, p, q, 1.5 + 0.31 * k, 1.57 + 0.31 * k, 0.05, "iron")
    for k in (0, 3, 7):
        beam(m, out(0.5, -31), arc[k], 6.9, 7.1, 0.12, "iron")


def steps(m, w, at, ground):
    """The flight along the south wall up to the door by the stair tower, with a rail on both sides.
    Returns the height of its upper landing. The numbers of steps are by eye."""
    foot, high, out = ground(*w.at(at(18.0), 1.0)[:2]) - LOW, 2.52, 1.75
    n, s, line = 15, at(21.3), [(at(23.7), foot + high), (at(21.3), foot + high)]
    w.slab(at(23.7), s, -1.4, foot + high, out, "step")
    for k in range(1, n):
        long, z = 1.0 if k == 8 else 0.28, foot + high * (n - k) / n
        w.slab(s, s + long, -1.4, z, out, "step")
        if k in (8, n - 1):
            line += [(s, z + (0.17 if k == 8 else 0)), (s + long, z)]
        s += long
    for o in (0.12, out - 0.08):
        for (a, za), (b, zb) in zip(line, line[1:], strict=False):
            for z in (0.5, 0.95):
                bar = [w.at(a, za + z, o), w.at(b, zb + z, o),
                       w.at(b, zb + z + 0.06, o), w.at(a, za + z + 0.06, o)]  # fmt: skip
                m.poly(bar, MATS["iron"])
                m.poly(bar[::-1], MATS["iron"])
        for a, za in line:
            m.box(w.at(a, 0, o)[:2], (1, 0), (0.03, 0.03), LOW + za - 0.1, LOW + za + 1.0,
                  MATS["iron"])  # fmt: skip
    return foot + high


def beds(m, south, east, p):
    """Raised beds with low bushes at the foot of the south wall, round the corner's trellis and
    under the one beside it; a low stone edge round them. Which plants stand where is a guess."""
    n = south.len

    def strip(w, a, b, out):
        return Polygon([w.at(s, 0, o)[:2] for s, o in ((a, -0.3), (b, -0.3), (b, out), (a, out))])

    x, y = CORNER
    round_ = [(x + 3.9 * math.cos(math.radians(t)), y + 3.9 * math.sin(math.radians(t)))
              for t in range(-140, 50, 10)]  # fmt: skip
    ground = strip(south, n - 15.8, n, 2.0) | Polygon([CORNER, *round_]) | strip(east, 0, 12.4, 1.0)
    ground = ground.difference(Polygon(BASE)).difference(p.shape("road").buffer(0.8))
    parts = [g for g in getattr(ground, "geoms", [ground]) if g.area > 2]
    for bed in parts:
        bed = bed.segmentize(2.0)
        ring = list(bed.exterior.coords)
        if not bed.exterior.is_ccw:
            ring.reverse()
        for a, b in zip(ring, ring[1:], strict=False):
            za, zb = p.z(*a), p.z(*b)
            m.poly([(*a, za - 0.2), (*b, zb - 0.2), (*b, zb + 0.45), (*a, za + 0.45)],
                   MATS["stone"])  # fmt: skip
        for t in cdt(bed.difference(bed.buffer(-0.22))):
            m.poly([(*q, p.z(*q) + 0.45) for q in t], MATS["stone"])
        for t in cdt(bed.buffer(-0.2)):
            m.poly([(*q, p.z(*q) + 0.4) for q in t], MATS["mulch"])
    inner = [g.buffer(-0.45) for g in parts]
    rows = [(south, n - 15.2 + 1.35 * k, 1.35 - 0.5 * (k % 2)) for k in range(12)]
    rows += [(east, 1.0 + 1.25 * k, 0.55 + (1.2 if k < 2 else 0)) for k in range(9)]
    with m.inferred():
        for k, (w, s, o) in enumerate(rows):
            q = w.at(s, 0, o)[:2]
            if any(g.contains(Point(q)) for g in inner):
                r = 0.3 + 0.07 * (k * 5 % 3)
                garden.bush(m, q, p.z(*q) + 0.36, r, r * 1.5)


def south_base(m, w, ground):
    """The long rough wall to the south with thin stones in it, narrow shuttered openings, boards on
    posts before it, and a sign at each end."""
    n = w.len
    w.flat(0, n, -1.6, 8.9, "rough")
    w.slab(0, n, 8.75, 9.0, 0.08, "sill", back=-0.3)
    at = lambda s: n - s  # noqa: E731
    for s in (7.0, 12.4, 18.2):
        shuttered(w, at(s), 1.25, 4.6, 7.2)
    slits(w, [(at(s), z, d) for s, z, d in (
        (10.6, 6.5, 1.5), (10.0, 6.05, 1.3), (9.9, 7.0, 1.2), (16.4, 6.6, 1.6), (15.6, 6.2, 1.3),
        (15.2, 7.6, 1.1), (22.4, 7.0, 1.7), (21.6, 6.6, 1.3), (22.0, 8.0, 1.4))])  # fmt: skip
    slits(w, [(6.2, 8.1, 2.2), (7.4, 7.5, 1.6), (10.0, 8.2, 1.4), (11.2, 6.9, 2.4), (5.4, 6.4, 1.5),
              (9.2, 6.0, 1.8), (13.0, 7.7, 1.7)])  # fmt: skip
    star(w, at(3.2), 6.9)
    star(w, 2.8, 7.4, 0.75)
    letters.write(w, "SIX POINTS", 0.6, 2.8, 5.7, "ink", 0.1)
    w.flat(1.2, 4.4, 5.42, 5.5, "ink", 0.1)  # the thin line under the name
    for s in (4.8, 8.6, 12.4, 16.2):
        w.slab(at(s) - 0.07, at(s) + 0.07, -0.8, 4.4, 0.75, "iron", back=0.6)
    for k in range(6):
        w.slab(at(16.2), at(4.8), 2.6 + 0.28 * k, 2.8 + 0.28 * k, 0.6, "wood", back=0.52)
    z = steps(m, w, at, ground)
    w.enter(at(22.4), lambda x, y: LOW + z, 1.8, "iron")
    w.slab(at(23.8), at(21.0), z + 2.75, z + 2.95, 1.4, "iron")


def stack(w, a, b, first=0):
    """Balconies over each other between white posts, a door and a window behind each."""
    w.flat(a, b, 7.5, TOP, "white")
    for k, z in enumerate(FLOORS):
        w.win(a + 0.35, a + 1.3, z + 0.05, z + 2.4, 1, 0)
        w.win(a + 1.7, b - 0.35, z + 0.75, z + 2.6, 2, 0.42)
        if k >= first:
            w.balcony(a, b, z, 1.4, step=0.24)
    for s in (a + 0.07, b - 0.07):
        w.slab(s - 0.07, s + 0.07, FLOORS[0], FLOORS[3], 1.38, "pale", back=1.24)


def corner_bay(w, a, b, panes):
    """Slate over all four floors, pale lines at the floors, windows of (middle, lights, width)."""
    w.flat(a, b, 7.5, 21.6, "slate")
    for z in FLOORS:
        w.flat(a, b, z - 0.13, z + 0.07, "pale", 0.02)
    for s, n, wide in panes:
        for z in FLOORS:
            w.win(s - wide / 2, s + wide / 2, z + 0.5, z + 2.75, n, (0.2, 0.6))


def east_flats(m):
    """The flats' east side, from the corner to the bend of Farrand Street."""
    w = Face(m, SOUTH[2], EAST, LOW, MATS)
    corner_bay(w, 0, w.len, [(3.4, 5, 5.9)])
    w = Face(m, EAST, spot(83.0, 2.6), LOW, MATS)
    a, b = 8.2, w.len - 0.4
    plain(w, 0, a, [(2.4, 2), (5.9, 2)], frames=[(4.2, a)])
    stack(w, a, b)
    w.flat(b, w.len, 7.5, TOP, "white")


def stairs(m, w, a, b, out):
    """The stair tower of grey boards on the south side: one window (seen in October 2026)."""
    ring = [w.at(s, 0, o)[:2] for s, o in ((a, 0), (a, out), (b, out), (b, 0))]
    for k in range(3):
        f = Face(m, ring[k], ring[k + 1], LOW, MATS)
        f.flat(0, f.len, -1.6, 21.7, "boards")
        for z in (4.0, *FLOORS):
            f.flat(0, f.len, z - 0.1, z + 0.08, "pale", 0.02)
            if k == 1 and z == FLOORS[0]:
                f.win(1.3, 2.2, z + 1.2, z + 2.15, 1, 0)
    cap(m, ring, LOW + 21.6, LOW + 22.05, 0.45, MATS["cap"])
    m.poly([(*q, LOW + 22.0) for q in ring], ROOF)


def south_flats(m):
    """The flats' south side: between the stair tower and the corner two stacks of balconies; west
    of the tower one, and the corner bay under its dark roof edge (the plan's s-235_-306)."""
    w = Face(m, SOUTH[1], SOUTH[2], LOW, MATS)
    n = w.len
    at = lambda s: n - s  # noqa: E731
    corner_bay(w, at(10.3), n, [(at(1.3), 2, 1.7), (at(5.0), 2, 1.8), (at(8.5), 3, 2.7)])
    stack(w, at(14.2), at(10.3), 1)
    stack(w, at(19.4), at(15.4), 1)
    plain(w, at(15.4), at(14.2), [], "deep")
    plain(w, 0, at(19.4), [(at(21.9), 2)], frames=[(at(23.6), at(20.4))])
    stairs(m, w, 0.0, 4.9, 3.2)
    v = Face(m, SOUTH[0], SOUTH[1], LOW, MATS)
    corner_bay(v, 0, 4.2, [(1.35, 2, 2.0)])
    plain(v, 4.2, 7.7, [(6.0, 3)], "slate")
    stack(v, 7.7, 11.4, 1)
    plain(v, 11.4, 12.2, [])
    plain(v, 12.2, v.len, [(14.0, 3)], "slate")


def dark_edges(m):
    """The flat dark roof edges that stand out over the two corners."""
    a, b = Face(m, SOUTH[1], SOUTH[2], LOW, MATS), Face(m, SOUTH[2], EAST, LOW, MATS)
    ring = [a.at(a.len - 14.4, 0)[:2], SOUTH[2], b.at(b.len, 0)[:2], b.at(b.len, 0, -4.0)[:2],
            a.at(a.len - 4.2, 0, -4.0)[:2], a.at(a.len - 14.4, 0, -4.0)[:2]]  # fmt: skip
    v = Face(m, SOUTH[0], SOUTH[1], LOW, MATS)
    west = [v.at(s, 0, o)[:2] for s, o in ((0, 0), (4.4, 0), (4.4, -4.4), (0, -4.4))]
    for r in (ring, west):
        cap(m, r, LOW + 21.5, LOW + 22.0, 0.6, MATS["cap"])


def footprint():
    return footprint_of(BASE)


def build(m, p):
    south_base(m, Face(m, WEST, CORNER, LOW, MATS), p.z)
    east = Face(m, CORNER, BASE[1], LOW, MATS)
    east_base(m, east)
    corner_trellis(m, p.z)
    beds(m, Face(m, WEST, CORNER, LOW, MATS), east, p)
    front = Face(m, BASE[1], BASE[2], LOW, MATS)
    pier(m, front.part(0, 6.8))
    lounge(front.part(6.8, front.len))
    entrance(m)
    garage(Face(m, spot(49.5, 1.9), spot(29.0, 1.9), LOW, MATS))
    pavilion(m, p.z)
    Face(m, spot(29.0, 2.2), spot(20.5, 2.3), LOW, MATS).flat(0, 8.5, 7.5, 8.9, "stone")
    shopfront(Face(m, spot(20.5, 2.3), spot(6.5, 2.4), LOW, MATS))
    with m.inferred():
        for k in range(4, len(BASE) - 1):
            base(Face(m, BASE[k], BASE[k + 1], LOW, MATS))
    r, n = RECESS, east.len
    way = ((r, 0.3), (n, 0.3), (n, -2.05), (r, -2.05))  # the terrace over the drive lies lower
    notch = Polygon([east.at(s, 0, o)[:2] for s, o in way])
    for t in cdt(Polygon(BASE).difference(notch)):  # the terraces and the courts
        m.poly([(*q, LOW + 7.7) for q in t], FLOOR)
    no, any_ = False, rhythm(m)

    def end(w):  # the corner bay's side to the railway
        corner_bay(w, 0, w.len, [(w.len / 2, 2, 2.0)])

    ring = [
        (spot(83.0, 2.6), no), (spot(7.0, 4.2), any_),
        (spot(7.0, 13.5), None), (spot(2.4, 13.5), any_), (spot(2.4, 20.5), any_),
        (spot(8.0, 20.5), any_), ((-269.7, -216.3), None), ((-271.9, -212.4), any_),
        ((-279.2, -220.2), railway), ((-270.0, -241.9), court), ((-243.2, -229.3), court),
        ((-239.4, -237.8), court), ((-265.0, -254.6), railway), ((-254.0, -274.8), court),
        ((-226.6, -262.6), court), ((-222.0, -272.0), court), ((-247.8, -287.0), railway),
        ((-239.64, -303.46), end),
        (SOUTH[0], no), (SOUTH[1], no), (SOUTH[2], no), (EAST, no),
    ]  # fmt: skip
    south_flats(m)
    east_flats(m)
    dark_edges(m)
    farrand(m)(Face(m, spot(83.0, 2.6), spot(7.0, 4.2), LOW, MATS))
    with m.inferred():
        volume(m, LOW, ring, 7.5, TOP, MATS, ROOF, 0.5, "pale")
        for q, z in ((spot(4.6, 17.0), 23.0), (spot(59.5, 16.6), 23.0), ((-238.8, -296.5), 23.2)):
            m.box(q, U, (2.6, 1.7), LOW + 21, LOW + z, MATS["grey"])
        for k in range(44):  # the rows of small dark cooling units, in groups
            for d in () if k % 11 > 8 else (13.6, 15.0):
                m.box(spot(10 + 1.62 * k, d), U, (0.42, 0.42), LOW + 21, LOW + 22.0, MATS["ink"])
