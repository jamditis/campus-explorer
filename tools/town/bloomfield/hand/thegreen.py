"""The Green at Bloomfield, 56 Broad Street: five floors of flats over shops round a yard. Broad
Street follows a photograph of March 2024 (Wikimedia Commons, CR 509 northbound at Broad Street)
and, further south, the architects' picture (renj.com), whose scheme the photograph confirms. Where
the forward bays stand and how high is the laser scan's. The north side is known from the drawing
alone and the yard from nothing: UNVERIFIED."""

import letters
import looks
from hand.royal import GLASS, Face, cap, footprint_of, grid, volume

IDS = {"786595788"}
LOW = 39.6
START, SOUTH = (-12.22, -212.31), (0.05454, 0.99851)  # Broad Street from its south end
FLOORS = [5.7, 9.2, 12.7, 16.1]
TOP = 20.4
MATS = {
    "wall": looks.material("brick", "#c99467"),
    "red": looks.material("brick", "#8e5646"),
    "stone": looks.material("concrete", "#d6d1c5"),
    "panel": looks.paint("#dfe0dc", "metal"),
    "white": looks.paint("#e6e6e2", "metal"),
    "band": looks.paint("#d9d5ca"),
    "cap": looks.paint("#d5d3cc"),
    "edge": looks.paint("#4a4d50", "metal"),
    "frame": looks.paint("#eceae5"),
    "black": looks.paint("#232527", "metal"),
    "dark": looks.paint("#1f2022"),
    "ink": looks.paint("#2a2c2e", "metal"),
    "grille": looks.paint("#b9bcbb", "metal"),
    "yard": looks.material("siding", "#cfc6b4"),
    "handle": looks.paint("#b9bcbe", "metal"),
    "glass": GLASS,
}
ROOF = ("plaster", "roof_c4c4c0", "#c4c4c0")


def spot(s, d):
    return (START[0] + SOUTH[0] * s - SOUTH[1] * d, START[1] + SOUTH[1] * s + SOUTH[0] * d)


def shops(w, a, b, wall, panes, doors=(), z0=-0.8):
    """The shop floor from a to b: black windows with bars, in brick or pale stone; `doors`: the
    panes that hold a door (which ones is UNVERIFIED)."""
    w.flat(a, b, z0, 5.35, wall)
    for p, q in panes:
        w.win(p, q, 0.35, 3.75, max(2, round((q - p) / 0.9)), (0.28, 0.72), frame="black")
    for k in doors:
        p, q = panes[k]
        w.enter((p + q) / 2, w.ground, min(1.9, q - p - 0.3) if q - p > 2 else 1.05)


def stack(w, s, wide, cols, top="wall"):
    """One window column of the brick parts: a white panel with a grille under each window, the
    upper two joined by one."""
    a, b = s - wide / 2, s + wide / 2
    for k, z in enumerate(FLOORS):
        low = FLOORS[2] + 2.7 if k == 3 else z + 0.3
        w.flat(a, b, low, z + 0.95, "white", 0.02)
        w.flat(s - 0.42, s + 0.42, z + 0.42, z + 0.72, "grille", 0.035)
        w.win(a, b, z + 0.95, z + 2.7, cols, 0.45)
        w.flat(a - 0.08, b + 0.08, z + 2.7, z + 2.85, "band", 0.03)


def brick(w, a, b, widths, shop=True):
    """Tan brick from a to b with window columns of these widths, evenly set."""
    w.flat(a, b, 5.35, TOP, "wall")
    n = len(widths)
    for k, wide in enumerate(widths):
        stack(w, a + (b - a) * (k + 0.5) / n, wide, 3 if wide > 2.1 else 2)
    w.slab(a, b, TOP - 0.3, TOP + 0.04, 0.12, "band")
    w.slab(a, b, 5.3, 5.65, 0.1, "band")
    if shop and n:
        step = (b - a) / n
        shops(w, a, b, "red", [(a + step * k + 0.45, a + step * (k + 1) - 0.45) for k in range(n)],
              [n // 2])  # fmt: skip
        for k in range(n + 1):  # long black lamps on the piers
            s = min(max(a + step * k, a + 0.2), b - 0.2)
            w.slab(s - 0.06, s + 0.06, 2.3, 3.9, 0.14, "black")


def bay(m, w, a, b, deep=0.4):
    """A forward bay: red piers with white panels between, a grey-white top floor with rails, and
    a flat roof that stands out."""
    f = w.part(a, b, deep)
    n = f.len
    f.flat(0, n, 5.35, FLOORS[3] - 0.1, "red")
    f.flat(0, n, FLOORS[3] - 0.1, 21.2, "panel")
    f.slab(0, n, FLOORS[3] - 0.25, FLOORS[3] + 0.05, 0.1, "band")
    f.slab(0, n, 5.3, 5.65, 0.1, "band")
    for s in (n * 0.29, n * 0.71):
        p, q = s - 1.25, s + 1.25
        f.flat(p, q, 5.65, FLOORS[3] - 0.25, "white", 0.02)
        for k, z in enumerate(FLOORS):
            if k < 3:
                f.flat(s - 0.42, s + 0.42, z + 0.42, z + 0.72, "grille", 0.035)
                f.win(p, q, z + 0.95, z + 2.7, 3, 0.45)
            else:
                f.win(p, q, z + 0.2, z + 3.1, 3, (0.42, 0.75))
                f.slab(p, q, z + 1.15, z + 1.22, 0.14, "black", back=0.07)
                for i in range(9):
                    t = p + 0.03 + (q - p - 0.06) * i / 8
                    f.flat(t - 0.025, t + 0.025, z + 0.25, z + 1.15, "black", 0.11)
    shops(f, 0, n, "stone", [(0.7, n / 2 - 0.4), (n / 2 + 0.4, n - 0.7)], [1])
    f.slab(0.4, n - 0.4, 3.95, 4.25, 1.2, "black")
    for s in (0, n):  # the returns
        r = Face(m, f.at(s, 0, -deep)[:2], f.at(s, 0)[:2], LOW, MATS)
        if s:
            r = Face(m, f.at(s, 0)[:2], f.at(s, 0, -deep)[:2], LOW, MATS)
        r.flat(0, deep, -0.8, 5.35, "stone")
        r.flat(0, deep, 5.35, 16, "red")
        r.flat(0, deep, 16, 21.2, "panel")
    ring = [f.at(s, 0, o)[:2] for s, o in ((0, 0), (n, 0), (n, -3.2), (0, -3.2))]
    back = Face(m, ring[2], ring[3], LOW, MATS)
    for v in (back, Face(m, ring[1], ring[2], LOW, MATS), Face(m, ring[3], ring[0], LOW, MATS)):
        v.flat(0, v.len, 19.4, 21.2, "panel")
    cap(m, ring, LOW + 21.1, LOW + 21.32, 0.7, MATS["cap"])
    cap(m, ring, LOW + 21.32, LOW + 21.5, 0.78, MATS["edge"])
    m.poly([(*q, LOW + 21.45) for q in ring], ROOF)


def named(w, a, b):
    """The part with the entrance: two floors of pale stone, two of red brick, one of tan."""
    f = w.part(a, b, 0.25)
    n = f.len
    for z0, z1, mat in ((5.35, 9.1, "stone"), (9.1, 16.0, "red"), (16.0, 20.9, "wall")):
        f.flat(0, n, z0, z1, mat)
        for s, o in ((0, 1), (n, -1)):
            face = [f.at(s, z0, -0.25), f.at(s, z0), f.at(s, z1), f.at(s, z1, -0.25)]
            f.m.poly(face if o > 0 else face[::-1], MATS[mat])
    for z in (9.1, 16.0):
        f.slab(0, n, z - 0.12, z + 0.16, 0.09, "band")
    f.slab(-0.05, n + 0.05, 20.6, 20.95, 0.16, "band", back=-0.5)
    for s in (n * 0.29, n * 0.71):
        for k, z in enumerate(FLOORS):
            if k:
                f.flat(s - 1.2, s + 1.2, z + 0.3, z + 0.95, "white", 0.02)
                f.flat(s - 0.42, s + 0.42, z + 0.42, z + 0.72, "grille", 0.035)
            f.win(s - 1.2, s + 1.2, z + 0.95, z + (3.0 if k == 3 else 2.7), 3, 0.45)
    shops(f, 0, n, "stone", [(0.7, 2.8), (3.5, n - 0.8)], [1])
    f.slab(2.9, n - 0.2, 3.95, 4.2, 1.9, "black")
    for s in (3.2, n - 0.5):  # the rods that hold the canopy
        rod = [f.at(s, 4.2, 1.7), f.at(s + 0.05, 4.2, 1.7), f.at(s + 0.05, 6.3, 0.1),
               f.at(s, 6.3, 0.1)]  # fmt: skip
        f.m.poly(rod, MATS["black"])
        f.m.poly(rod[::-1], MATS["black"])
    letters.write(f, "THE GREEN", 0.5, (2.9 + n - 0.2) / 2, 4.25, "ink", 1.8)


def corner(w, a, b):
    """One face of the corner tower."""
    s = (a + b) / 2
    w.flat(a, b, 5.35, 16.1, "red")
    w.flat(a, b, 16.1, 21.6, "panel")
    for z in (5.45, 12.6, 16.1):
        w.slab(a, b, z - 0.12, z + 0.16, 0.1, "band")
    for k, z in enumerate(FLOORS):
        if k == 3:
            w.win(s - 1.25, s + 1.25, z + 0.25, z + 3.1, 3, (0.42, 0.75))
            w.slab(s - 1.3, s + 1.3, z + 1.15, z + 1.22, 0.14, "black", back=0.07)
            for i in range(9):
                t = s - 1.25 + 2.5 * i / 8
                w.flat(t - 0.025, t + 0.025, z + 0.25, z + 1.15, "black", 0.11)
        else:
            w.flat(s - 1.25, s + 1.25, z + (0.3 if k else 0.0), z + 0.95, "white", 0.02)
            w.win(s - 1.25, s + 1.25, z + 0.95, z + 2.7, 3, 0.45)
    shops(w, a, b, "stone", [(a + 1.0, b - 1.0)], [0])
    w.slab(a + 0.4, b - 0.4, 3.95, 4.2, 1.2, "black")
    for k in range(5):  # brackets under the roof
        t = a + 0.5 + (b - a - 1.0) * k / 4
        w.slab(t - 0.09, t + 0.09, 21.0, 21.6, 0.7, "edge")


def broad(m):
    def side(w):
        brick(w, 0.0, 6.8, [1.6, 2.4])
        brick(w, 6.8, 20.6, [1.6, 2.4, 1.6, 2.4])
        bay(m, w, 20.6, 29.0)
        brick(w, 29.0, 38.6, [1.9, 2.4, 1.6])
        bay(m, w, 38.6, 47.0)
        brick(w, 47.0, 57.5, [1.9, 2.4, 1.6])
        bay(m, w, 57.5, 65.5)
        brick(w, 65.5, 75.3, [1.9, 2.4, 1.6])
        brick(w, 75.3, w.len, [])
        named(w, 75.3, 84.0)

    return side


def recess(w):
    """Two window columns between the entrance and the corner, a black awning along the shops."""
    brick(w, 0, w.len, [1.6, 1.6])
    put, n = w.m.poly, w.len
    put([w.at(0.1, 3.4, 1.7), w.at(n - 0.1, 3.4, 1.7), w.at(n - 0.1, 4.8), w.at(0.1, 4.8)],
        MATS["black"])  # fmt: skip
    put([w.at(0.1, 3.4), w.at(0.1, 4.8), w.at(n - 0.1, 4.8), w.at(n - 0.1, 3.4)], MATS["black"])
    for s, o in ((0.1, 1), (n - 0.1, -1)):
        tri = [w.at(s, 3.4), w.at(s, 3.4, 1.7), w.at(s, 4.8)]
        put(tri[::o], MATS["black"])


def north(m):
    """State Street's side, as the drawing has it: bays where the scan has them."""

    def side(w):
        n = w.len
        brick(w, 6.8, 13.0, [1.6, 2.4])
        bay(m, w, 13.0, 21.6)
        brick(w, 21.6, 35.0, [1.9, 2.4, 1.6, 2.4], False)
        shops(w, 21.6, 35.0, "red", [(28.8, 31.4), (32.2, 34.6)], [1])
        w.flat(22.4, 27.8, -0.8, 4.3, "dark", 0.03)  # the drive to the yard
        bay(m, w, 35.0, 43.8)
        brick(w, 43.8, 57.0, [1.9, 2.4, 1.6, 2.4])
        bay(m, w, 57.0, 65.3)
        brick(w, 65.3, n, [2.4, 1.6, 1.6])

    return side


def yard(w):
    if w.len < 4:
        w.flat(0, w.len, -0.8, TOP, "yard")
    else:
        grid(w, -0.8, TOP, [0.4, *FLOORS], 4.6, 1.9, "yard")


NE, NW = (-6.3, -113.6), (-80.87, -101.08)
RING = [spot(0, 0), spot(84.0, 0), spot(84.0, 2.1), spot(92.4, 2.1), spot(92.4, 0), NE, NW,
        (-85.29, -128.15), (-79.56, -129.07), (-78.76, -124.07), (-76.86, -122.46),
        (-34.69, -129.65), (-30.11, -129.35), (-27.59, -133.2), (-32.22, -204.05),
        (-33.3, -205.5), (-39.01, -205.2), (-39.22, -211.09)]  # fmt: skip


def footprint():
    return footprint_of(RING)


def build(m, p):
    Face.ground = staticmethod(p.z)
    flank = lambda w: w.flat(0, w.len, -0.8, TOP, "wall")  # noqa: E731
    draws = [broad(m), flank, recess, False, False, False, *[False] * 12]
    ring = list(zip(RING, draws, strict=True))
    volume(m, LOW, ring, -0.8, TOP, MATS, ROOF, 0.8, "band")
    with m.inferred():
        north(m)(Face(m, NE, NW, LOW, MATS))
        for a, b in zip(RING[6:], [*RING[7:], RING[0]], strict=True):
            yard(Face(m, a, b, LOW, MATS))
        # stairs and lift on the roof, from the scan
        m.box((-19.0, -127.5), SOUTH, (4.2, 2.6), LOW + 19.6, LOW + 23.0, MATS["grille"])
        m.box((-20.6, -127.0), SOUTH, (3.0, 1.3), LOW + 23.0, LOW + 25.4, MATS["grille"])
        m.box((-79.0, -113.0), SOUTH, (2.0, 3.2), LOW + 19.6, LOW + 23.0, MATS["grille"])
        m.box(spot(2.0, 11.2), SOUTH, (2.4, 1.8), LOW + 19.6, LOW + 23.0, MATS["grille"])
        for k in range(8):
            m.box(spot(10 + k * 8.6, 10.5), SOUTH, (0.9, 0.7), LOW + 19.6, LOW + 20.8,
                  MATS["grille"])  # fmt: skip
    # the corner tower stands a floor's half over the roofs
    a, e = spot(92.4, 0.0), NE
    east = Face(m, a, e, LOW, MATS)
    corner(east, 0, east.len)
    side = Face(m, spot(92.4, 2.1), a, LOW, MATS)
    for z0, z1, mat in ((-0.8, 5.35, "stone"), (5.35, 16.1, "red"), (16.1, 21.6, "panel")):
        side.flat(0, side.len, z0, z1, mat)
    top = Face(m, NE, NW, LOW, MATS)
    corner(top, 0, 6.8)
    ring = [a, e, top.at(6.8, 0)[:2], top.at(6.8, 0, -6.6)[:2]]
    for k in (2, 3):
        w = Face(m, ring[k], ring[(k + 1) % 4], LOW, MATS)
        if k == 3:
            w.flat(0, w.len, 5.35, 16.1, "red")
        w.flat(0, w.len, 16.1 if k == 3 else 19.5, 21.6, "panel")
    cap(m, ring, LOW + 21.6, LOW + 21.8, 0.9, MATS["cap"])
    cap(m, ring, LOW + 21.8, LOW + 21.98, 1.0, MATS["edge"])
    m.poly([(*q, LOW + 21.9) for q in ring], ROOF)
