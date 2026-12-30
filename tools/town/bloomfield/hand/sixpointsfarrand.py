"""Six Points at Bloomfield Station, 26-34 Farrand Street (2021): four floors of flats round two
courts on a base of two floors. Outline, courts and heights are the laser scan's (the plan's outline
is a few metres off). The middle of the Farrand Street side follows the photograph of 2021
(renj.com), measured on it with a camera fitted to the scan; its ends repeat that rhythm, and the
sides to the north, to the railway and to Lackawanna Place are in no photograph that says where it
stands: UNVERIFIED."""

import letters
import looks
from hand.royal import GLASS, Face, cap, footprint_of, grid, volume
from shapely.geometry import Polygon
from shapes import cdt

IDS = {"535108975"}
LOW = 37.8
START, U = (-232.9, -188.7), (0.43396, -0.90093)
FLOORS = [7.8, 11.1, 14.4, 17.65]
TOP = 21.5
MATS = {
    "wall": looks.material("siding", "#d5d7d9"),
    "white": looks.paint("#e2e4e5", "metal"),
    "slate": looks.paint("#8797a6", "metal"),
    "deep": looks.paint("#74859a", "metal"),
    "stone": looks.material("concrete", "#ddd5c4"),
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
    a = n - 8.2  # the sunshade of steel and boards, on ties
    w.slab(a, n - 0.1, 7.75, 7.87, 1.75, "iron", back=1.62)
    w.slab(a, n - 0.1, 7.75, 7.87, 0.1, "iron")
    for i in range(11):
        s = a + (n - 0.25 - a) * i / 10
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
    letters.write(f, "SIX POINTS", 0.62, 5.6, 3.95, "ink", 1.72)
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
    w.pierced(-1.2, 8.9, [(a, b, -1.2, 3.1) for a, b in ways], "stone", 7.0)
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


def pavilion(m):
    """The part that stands forward at metre 29 to 20.5, under a dark slab."""
    ring = [spot(29.0, 0.9), spot(20.5, 0.9), spot(20.5, 3.4), spot(29.0, 3.4)]
    f = Face(m, ring[0], ring[1], LOW, MATS)
    base(f)
    for a, b in ((ring[1], ring[2]), (ring[3], ring[0])):
        w = Face(m, a, b, LOW, MATS)
        w.flat(0, w.len, -1.6, 8.9, "stone")
    cap(m, ring, LOW + 8.9, LOW + 9.3, 0.5, MATS["cap"])
    m.poly([(*q, LOW + 9.25) for q in ring], FLOOR)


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


def farrand(m):
    """The flats over Farrand Street, from metre 83 to 7: the photograph shows metre 62 to 12."""

    def side(w):
        at = lambda s: 83.0 - s  # noqa: E731
        with m.inferred():
            plain(w, at(83), at(77), [(at(79.5), 3)])
            bay(m, w, at(77), at(69.5))
            # fmt: skip
            plain(
                w, at(69.5), at(62), [(at(67.6), 2), (at(64.4), 3)], frames=[(at(66.4), at(62.4))]
            )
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


BASE = [(-195.8, -289.2), spot(84.0, -0.6), spot(58.7, -0.4), spot(49.5, 1.9), spot(6.5, 2.4),
        (-279.7, -216.3), (-265.2, -255.3), (-247.6, -286.4), (-239.5, -303.8), (-234.2, -301.0),
        (-232.0, -305.4), (-230.2, -304.6), (-229.2, -306.8)]  # fmt: skip


def footprint():
    return footprint_of(BASE)


def build(m, p):
    lounge(Face(m, BASE[1], BASE[2], LOW, MATS))
    entrance(m)
    garage(Face(m, spot(49.5, 1.9), spot(29.0, 1.9), LOW, MATS))
    pavilion(m)
    with m.inferred():
        base(Face(m, spot(29.0, 2.2), spot(6.5, 2.4), LOW, MATS))
        for k in (0, *range(4, len(BASE))):
            base(Face(m, BASE[k], BASE[(k + 1) % len(BASE)], LOW, MATS))
    for t in cdt(Polygon(BASE)):  # the terraces and the courts
        m.poly([(*q, LOW + 7.7) for q in t], FLOOR)
    no, any_ = False, rhythm(m)
    ring = [
        (spot(83.0, 2.6), no), (spot(7.0, 4.2), any_),
        (spot(7.0, 13.5), None), (spot(2.4, 13.5), any_), (spot(2.4, 20.5), any_),
        (spot(8.0, 20.5), any_), ((-269.7, -216.3), None), ((-271.9, -212.4), any_),
        ((-279.2, -220.2), any_), ((-270.0, -241.9), court), ((-243.2, -229.3), court),
        ((-239.4, -237.8), court), ((-265.0, -254.6), any_), ((-254.0, -274.8), court),
        ((-226.6, -262.6), court), ((-222.0, -272.0), court), ((-247.8, -287.0), any_),
        ((-239.6, -303.9), None), ((-234.1, -300.8), None), ((-232.0, -305.2), any_),
        ((-222.9, -300.9), any_), ((-197.8, -286.6), any_),
        ((-197.9, -277.5), any_),
    ]  # fmt: skip
    farrand(m)(Face(m, spot(83.0, 2.6), spot(7.0, 4.2), LOW, MATS))
    with m.inferred():
        volume(m, LOW, ring, 7.5, TOP, MATS, ROOF, 0.5, "pale")
        for q, z in ((spot(4.6, 17.0), 23.0), (spot(59.5, 16.6), 23.0), ((-242.6, -298.2), 23.2)):
            m.box(q, U, (2.6, 1.7), LOW + 21, LOW + z, MATS["grey"])
        for k in range(12):
            m.box(spot(12 + 7.2 * k, 15.0), U, (0.8, 0.6), LOW + 21, LOW + 22.0, MATS["grey"])
