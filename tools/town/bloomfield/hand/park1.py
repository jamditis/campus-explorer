"""1 Park Place, the admissions office of Bloomfield's campus: a wooden house in pale yellow boards
with a hipped roof, two hipped dormers, black shutters and a porch on round columns along its whole
front; before it on the corner the college's sign beside a brownstone pier.

The outline and the heights of the roofs are the plan's (2023 scan). The west and south sides, the
porch and the sign are measured on "Bloomfield Historic District - Bloomfield College 1 Park Place
01.jpg" of Wikimedia Commons, its perspective fixed by the scan's length of the front.
UNVERIFIED: the north and east sides, how deep the porches are, and the plants' exact places.
"""

import math

import garden
from facade import Wall
from houseparts import balustrade, cased, dormer, hipped, newel, pierced, pillar, shutters, wall
from letters import write
from looks import material
from quad import Frame
from shapely.geometry import Polygon
from shapely.ops import unary_union
from techcenter import GLASS

ID = "786603380"
BOARDS = material("siding", "#e5d8aa")
CREAM = ("wood", "trim_ebe7d5", "#ebe7d5")
WHITE = ("plaster", "trim_f1efe6", "#f1efe6")
BLACK = ("wood", "trim_24272b", "#24272b")
SLAT = ("wood", "trim_363a3f", "#363a3f")
ROOF = ("shingle", "roof_6a6d66", "#6a6d66")
FLAT = ("roof", "roof_7b7b78", "#7b7b78")
RED = ("wood", "trim_9c2a35", "#9c2a35")
FLOOR = ("wood", "trim_9a9791", "#9a9791")
DARK = ("wood", "trim_4a4844", "#4a4844")  # behind the lattice
GOLD = ("metal", "trim_c9a545", "#c9a545")
STONE = ("concrete", "trim_7d625a", "#7d625a")  # brownstone
ROUGH = ("concrete", "trim_6c534c", "#6c534c")
BENCH = ("metal", "trim_2e3133", "#2e3133")
BLADE = ("wood", "trim_74804a", "#74804a")
PLUME = ("wood", "trim_c4b588", "#c4b588")
BLOOM = [("plaster", f"trim_{c}", f"#{c}") for c in ("f0ece8", "b8344c", "d98aa0")]
MATS = {"wall": BOARDS, "case": CREAM, "sash": WHITE, "glass": GLASS, "shutter": BLACK,
        "slat": SLAT, "trim": CREAM, "roof": ROOF, "red": RED, "dark": DARK, "gold": GOLD,
        "white": WHITE, "stone": STONE}  # fmt: skip
LOW, DECK, EAVE, RIDGE = 39.4, 41.4, 47.65, 51.7  # the walls' foot, the porch's floor, the roof
E0, E1, N0, N1 = 0.32, 11.7, 0.32, 15.18  # the main block
OUT = 1.15  # how far the eaves stand out
PORCH, BEAM, CORNICE = E0 - 2.8, 44.25, 44.75
COLUMNS = (0.77, 5.42, 10.08, 14.72)
STEPS, HALF = 7.82, 1.6  # the steps' middle and half their width
COUNT, TREAD = 6, 0.29
SIDE = (4.2, 8.5, 2.2)  # the small porch on the south side: from, to, how deep
SIGN = (76.0, -104.5)  # the middle of the sign's board, which looks west
UP, DOWN = (45.6, 47.15), (42.35, 44.05)  # the windows, foot and head


def frame(m=None):
    return Frame(m, (82.92, -100.58), -4.613)


def footprint():
    f = frame()
    foot = PORCH - COUNT * TREAD
    rects = [(E0, E1, N0, N1), (E1 - 0.1, 16.2, 1.8, N1), (16.1, 18.7, 2.3, 6.2),
             (PORCH, E0 + 0.1, 0.2, 15.3), (foot, PORCH + 0.1, STEPS - HALF, STEPS + HALF),
             (E0 + SIDE[0], E0 + SIDE[1], N0 - SIDE[2], N0 + 0.1)]  # fmt: skip
    rings = [f.ring([(a, c), (b, c), (b, d), (a, d)]) for a, b, c, d in rects]
    return unary_union(rings).buffer(0)


def plaza():
    """The walk from the steps to the sidewalk."""
    f, foot = frame(), PORCH - COUNT * TREAD
    a, b = f.at(foot + 0.05, STEPS - 0.9), f.at(foot + 0.05, STEPS + 0.9)
    return Polygon([a, b, (70.5, b[1]), (70.5, a[1])])


def green():
    """The front lawn, where the plan has worn asphalt round the old walk."""
    f = frame()
    return f.ring([(-9.6, 0.5), (PORCH, 0.5), (PORCH, 15.4), (-9.6, 15.4)]).difference(plaza())


def lattice(w, z0, z1):
    """White laths before the dark under the porch."""
    w.flat(0, w.len, LOW, z1, "dark", -0.04)
    n = max(2, round(w.len / 0.16))
    for k in range(n + 1):
        s = (w.len - 0.04) * k / n
        w.flat(s, s + 0.045, LOW, z1, "white")
    for k in range(5):
        z = z0 + (z1 - z0) * (k + 0.5) / 5
        w.flat(0, w.len, z - 0.022, z + 0.022, "white", 0.004)


def west(f):
    """The street front; `s` runs from its north end."""
    w = wall(f, (E0, N1), (E0, N0), MATS)
    at = lambda n: N1 - n  # noqa: E731
    pairs = [(at(n) - 0.72, at(n) + 0.72, *UP) for n in (12.56, 2.94)]
    sides = ((-1.3, -0.72), (-0.5, 0.5), (0.72, 1.3))
    three = [(at(7.75) + a, at(7.75) + b, *UP) for a, b in sides]
    below = [(at(n) - 0.75, at(n) + 0.75, *DOWN) for n in (12.32, 3.07)]
    door = (at(7.92) - 2.15, at(7.92) + 2.15, DECK, 44.02)
    pierced(w, LOW, 44.4, [*below, door])
    pierced(w, 44.4, EAVE, [*pairs, *three])
    for h in pairs:
        cased(w, h, (1, 2), True)
        shutters(w, h)
    for h in three:
        cased(w, h, (1, 2), wide=0.1)
    for s in (three[0][0] - 0.2, three[2][1] + 0.2):  # the slim pilasters beside the three
        w.slab(s - 0.09, s + 0.09, UP[0] - 0.1, UP[1] + 0.15, 0.09, "case")
    w.slab(at(7.75) - 1.65, at(7.75) + 1.65, UP[1] + 0.13, UP[1] + 0.25, 0.13, "case")
    for h in below:
        cased(w, h, (1, 2), True)
    entry(w, door)
    board = at(4.62)  # the board with the office's name
    pts = [(-0.62, 0), (0.62, 0), (0.62, 0.42), (0.4, 0.5), (0.22, 0.68), (0, 0.74), (-0.22, 0.68),
           (-0.4, 0.5), (-0.62, 0.42)]  # fmt: skip
    f.m.poly([w.at(board + 1.06 * s, 42.68 + 1.06 * z - 0.02, 0.05) for s, z in pts], MATS["dark"])
    f.m.poly([w.at(board + s, 42.7 + z, 0.06) for s, z in pts], WHITE)
    for z, words, size in ((43.03, "Enrollment Management", 0.07), (42.91, "& Admission", 0.07),
                           (42.79, "1 Park Place", 0.05)):  # fmt: skip
        write(w, words, size, board, z, "dark", 0.07, face="DejaVu Serif")
    w.slab(0, w.len, 47.1 + 0.2, EAVE - 0.18, 0.06, "case")
    corners(w)


def corners(w):
    for a, b in ((-0.03, 0.16), (w.len - 0.16, w.len + 0.03)):
        w.flat(a, b, LOW, EAVE - 0.2, "case", 0.03)


def entry(w, hole):
    """White doors and side panels with red fields between pilasters, a flat arch of glass over."""
    s0, s1, z0, z1 = hole
    mid, head, back = (s0 + s1) / 2, 43.62, -0.12
    w.flat(s0, s1, z0, z1, "white", back)
    for s, turn in ((s0, 1), (s1, -1)):
        side = [w.at(s, z0), w.at(s, z0, back), w.at(s, z1, back), w.at(s, z1)]
        w.m.poly(side[::turn], CREAM)
    w.m.poly([w.at(s0, z1, back), w.at(s1, z1, back), w.at(s1, z1), w.at(s0, z1)], CREAM)
    for c, half in ((-1.4, 0.24), (-0.47, 0.27), (0.47, 0.27), (1.4, 0.24)):
        w.flat(mid + c - half, mid + c + half, z0 + 0.32, head - 0.22, "red", back + 0.02)
    for c in (-0.95, 0.0, 0.95):  # the joints of the leaves
        w.flat(mid + c - 0.012, mid + c + 0.012, z0, head, "dark", back + 0.015)
    for c in (-0.09, 0.05):
        w.slab(mid + c, mid + c + 0.04, z0 + 0.95, z0 + 1.2, back + 0.07, "dark", back=back)
    w.slab(s0, s1, head, head + 0.1, 0.0, "case", back=back)
    for s in (s0 - 0.2, s1 + 0.2):  # pilasters
        w.slab(s - 0.2, s + 0.2, z0, 43.72, 0.1, "case")
        w.slab(s - 0.27, s + 0.27, 43.72, 43.86, 0.17, "case")
    for rise, half, mat, out in ((0.42, 2.0, "case", 0.03), (0.3, 1.75, "glass", 0.05)):
        arc = [(half * math.cos(t), rise * math.sin(t))
               for t in (math.pi * k / 12 for k in range(13))]  # fmt: skip
        foot = 43.72 if mat == "case" else 43.76
        w.m.poly([w.at(mid + s, min(foot + z, z1 - 0.01), back + out) for s, z in arc], w.mats[mat])


def south(f):
    w = wall(f, (E0, N0), (E1, N0), MATS)
    singles = [(s - 0.45, s + 0.45, *UP) for s in (2.06, 5.55, 8.85)]
    below = [(s - 0.45, s + 0.45, *DOWN) for s in (2.06, 9.9)]
    door = (5.85, 6.85, DECK, 43.55)
    pierced(w, LOW, 44.4, [*below, door])
    pierced(w, 44.4, EAVE, singles)
    for h in singles + below:
        cased(w, h, (1, 2))
        shutters(w, h, 0.4)
    cased(w, door, (1, 1), sill=False)
    w.slab(0, w.len, 47.1 + 0.2, EAVE - 0.18, 0.06, "case")
    corners(w)


def plain(f, a, b, columns, top=EAVE):
    """A side that no photograph shows."""
    w = wall(f, a, b, MATS)
    floors = ((LOW, 44.4, DOWN), (44.4, top, UP)) if top > 45 else ((LOW, top, DOWN),)
    for z0, z1, z in floors:
        holes = [(s - 0.45, s + 0.45, *z) for s in columns]
        pierced(w, z0, z1, holes)
        for h in holes:
            cased(w, h, (1, 2))
    for s, t in ((-0.03, 0.16), (w.len - 0.16, w.len + 0.03)):
        w.flat(s, t, LOW, top - 0.2, "case", 0.03)


def porch(f, ground):
    """The deck over its lattice, four columns, the beam and the flat roof, rails and steps."""
    n0, n1, m = 0.2, 15.3, f.m
    f.solid(PORCH, E0, n0, n1, DECK - 0.22, DECK, FLOOR, True)
    for a, b in (((PORCH + 0.06, n1), (PORCH + 0.06, n0)), ((PORCH + 0.06, n0), (E0, n0)),
                 ((E0, n1), (PORCH + 0.06, n1))):  # fmt: skip
        lattice(wall(f, a, b, MATS), 40.3, DECK - 0.22)
    row = PORCH + 0.32
    for n in COLUMNS:
        pillar(f, (row, n), 0.2, DECK, BEAM, CREAM)
    for n in (COLUMNS[0], COLUMNS[-1]):  # half pillars at the wall
        f.solid(E0 - 0.16, E0 + 0.02, n - 0.2, n + 0.2, DECK, BEAM, CREAM)
    f.solid(PORCH + 0.06, E0 + 0.01, 0.45, 15.05, BEAM, CORNICE, CREAM, True)
    f.solid(PORCH - 0.12, E0 + 0.01, 0.28, 15.22, CORNICE, CORNICE + 0.08, CREAM, True)
    f.solid(PORCH - 0.24, E0 + 0.01, 0.15, 15.35, CORNICE + 0.08, CORNICE + 0.2, CREAM, True)
    f.solid(PORCH - 0.1, E0 + 0.01, 0.3, 15.2, CORNICE + 0.2, CORNICE + 0.25, FLAT)
    w = wall(f, (PORCH + 0.06, 15.05), (PORCH + 0.06, 0.45), MATS)
    w.slab(6.2, 8.1, BEAM + 0.2, BEAM + 0.36, 0.03, "white")
    write(w, "1 PARK PL. ADMISSIONS OFFICE", 0.08, 7.15, BEAM + 0.24, "dark", 0.04)
    ends = [(row, COLUMNS[0] + 0.25), (row, COLUMNS[1] - 0.25)]
    balustrade(f, *ends, DECK, DECK, RED, CREAM)
    balustrade(f, (row, COLUMNS[1] + 0.25), (row, STEPS - HALF), DECK, DECK, RED, CREAM)
    balustrade(f, (row, STEPS + HALF), (row, COLUMNS[2] - 0.25), DECK, DECK, RED, CREAM)
    balustrade(f, (row, COLUMNS[2] + 0.25), (row, COLUMNS[3] - 0.25), DECK, DECK, RED, CREAM)
    for n in (COLUMNS[0], COLUMNS[-1]):
        balustrade(f, (row + 0.25, n), (E0 - 0.16, n), DECK, DECK, RED, CREAM)
    foot = PORCH - (COUNT - 1) * TREAD
    low = ground(*f.at(foot - TREAD, STEPS))
    rise = (DECK - low) / COUNT
    for k in range(1, COUNT):
        e = PORCH - (k - 1) * TREAD
        z = DECK - k * rise
        f.solid(e - TREAD, e + 0.02, STEPS - HALF, STEPS + HALF, LOW, z - 0.05, CREAM)
        f.solid(e - TREAD - 0.03, e + 0.02, STEPS - HALF - 0.02, STEPS + HALF + 0.02, z - 0.05, z,
                FLOOR, True)  # fmt: skip
    for n in (STEPS - HALF + 0.06, STEPS, STEPS + HALF - 0.06):
        balustrade(f, (row, n), (foot - 0.12, n), DECK, low + rise, RED, CREAM)
        newel(f, (row, n), DECK, 0.98, CREAM)
        newel(f, (foot - 0.16, n), low - 0.1, 1.2, CREAM)
    garden.bench(m, f.at(E0 - 0.45, 11.2), f.at(E0 - 0.45, 9.9 + 0.35), DECK, BENCH, -1)


def side_porch(f, ground):
    e0, e1, n = E0 + SIDE[0], E0 + SIDE[1], N0 - SIDE[2]
    f.solid(e0, e1, n, N0, LOW, DECK, FLOOR)
    for e in (e0 + 0.35, e1 - 0.35):
        pillar(f, (e, n + 0.35), 0.18, DECK, 43.75, CREAM)
        f.solid(e - 0.17, e + 0.17, N0 - 0.14, N0 + 0.02, DECK, 43.75, CREAM)
    f.solid(e0 + 0.1, e1 - 0.1, n + 0.1, N0 + 0.01, 43.75, 44.15, CREAM, True)
    f.solid(e0 - 0.15, e1 + 0.15, n - 0.15, N0 + 0.01, 44.15, 44.33, CREAM, True)
    q, up = [(e0 - 0.1, n - 0.1), (e1 + 0.1, n - 0.1), (e1 + 0.1, N0), (e0 - 0.1, N0)], 44.62
    ridge = [(e0 + 1.2, N0, up), (e1 - 1.2, N0, up)]
    f.face([(*q[0], 44.33), (*q[1], 44.33), ridge[1], ridge[0]], ROOF, (0, -1, 1))
    f.face([(*q[1], 44.33), (*q[2], 44.33), ridge[1]], ROOF, (1, 0, 1))
    f.face([(*q[3], 44.33), (*q[0], 44.33), ridge[0]], ROOF, (-1, 0, 1))


def body(f):
    """The walls and roofs of the house."""
    west(f)
    south(f)
    hipped(f, (E0, E1, N0, N1), OUT, EAVE, RIDGE, ROOF, CREAM)
    dormer(f, (1.35, 7.75), 3.4, 48.6, 50.3, 51.3, 5.0, (-1, 0), MATS, 3, 50.1)
    dormer(f, (5.75, 1.45), 2.9, 48.6, 50.15, 51.1, 4.6, (0, -1), MATS, 2, 49.95)
    with f.m.inferred():
        plain(f, (E1, N1), (E0, N1), (2.2, 5.7, 9.2))
        plain(f, (E1, N0), (E1, 7.0), (3.4,))
        plain(f, (16.2, N1), (E1, N1), (2.2,))
        plain(f, (16.2, 7.0), (16.2, N1), (2.0, 6.0))
        wall(f, (E1, 7.0), (16.2, 7.0), MATS).flat(0, 4.5, 44.6, EAVE, "wall")
        hipped(f, (10.4, 16.2, 7.0, N1), 0.5, EAVE, 49.6, ROOF, CREAM)
        for a, b, c, d, top in ((E1, 16.2, 1.8, 7.0, 44.67), (16.2, 18.7, 2.3, 6.2, 44.4)):
            for p, q in (((a, c), (b, c)), ((b, c), (b, d)), ((b, d), (a, d))):
                if b > 17 or p[0] == a:
                    length = math.dist(p, q)
                    plain(f, p, q, (length / 2,) if length > 2.6 else (), top)
                elif q == (b, d):  # what the lowest part leaves free
                    w = wall(f, p, q, MATS)
                    w.flat(0, w.len, LOW, top, "wall")
            f.solid(a, b + 0.15, c - 0.15, d, top, top + 0.14, CREAM, True)
            f.face([(a, c, top + 0.15), (b, c, top + 0.15), (b, d, top + 0.15), (a, d, top + 0.15)],
                   FLAT)  # fmt: skip
        f.solid(11.95, 12.6, 3.2, 3.9, 44.6, 48.2, ROUGH)


def sign(m, ground):
    """A red board with gold letters and the round seal on a low brownstone wall, beside a pier."""
    x, y = SIGN
    low = ground(x, y)
    base, top = low + 0.62, low + 1.52
    m.box((x + 0.12, y), (0.0, 1.0), (1.55, 0.24), low - 0.4, base - 0.08, ROUGH)
    m.box((x + 0.12, y), (0.0, 1.0), (1.6, 0.3), base - 0.08, base, STONE)
    m.box((x + 0.1, y), (0.0, 1.0), (1.5, 0.09), base, top, WHITE)
    w = Wall(m, (x, y + 1.5), (x, y - 1.5), MATS)
    w.flat(0.06, 2.94, base + 0.06, top - 0.06, "red", 0.01)
    font = {"wide": 0.66, "face": "DejaVu Serif"}
    write(w, "BLOOMFIELD", 0.21, 0.95, base + 0.5, "gold", 0.03, **font)
    write(w, "COLLEGE", 0.21, 0.95, base + 0.19, "gold", 0.03, **font)
    c = (2.3, base + 0.62)
    for r, mat, out in ((0.5, WHITE, 0.03), (0.45, RED, 0.04)):
        ring = [(c[0] + r * math.cos(t), c[1] + r * math.sin(t))
                for t in (2 * math.pi * k / 24 for k in range(24))]  # fmt: skip
        m.poly([w.at(s, z, out) for s, z in ring], mat)
        m.poly([w.at(s, z, -0.02) for s, z in ring[::-1]], mat)
    shapes = [([(-0.3, -0.2), (0.3, -0.2), (0.24, -0.1), (-0.24, -0.1)], GOLD),  # the lawn
              ([(-0.1, -0.1), (0.1, -0.1), (0.1, 0.1), (-0.1, 0.1)], GOLD),  # College Hall's tower
              ([(-0.13, 0.1), (0.13, 0.1), (0, 0.38)], GOLD),
              ([(-0.46, -0.3), (-0.3, -0.38), (0.3, -0.38), (0.46, -0.3), (0.46, -0.17),
                (0.3, -0.24), (-0.3, -0.24), (-0.46, -0.17)], WHITE)]  # fmt: skip
    for pts, mat in shapes[:3]:
        m.poly([w.at(c[0] + s, c[1] + z, 0.05) for s, z in pts], mat)
    ribbon = shapes[3][0]
    for a, b, d, e in ((0, 1, 6, 7), (1, 2, 5, 6), (2, 3, 4, 5)):
        m.poly([w.at(c[0] + ribbon[k][0], c[1] + ribbon[k][1], 0.06) for k in (a, b, d, e)], WHITE)
    write(w, "1868", 0.095, c[0], c[1] - 0.36, "dark", 0.07, face="DejaVu Serif")
    pier = (x + 0.45, y - 1.95)
    for k in range(6):  # rough courses between flat joints
        z = low + 0.02 + k * 0.42
        half = (0.45 - 0.02 * (k % 2), 0.45)
        m.box(pier, (1.0, 0.0), half, z, z + 0.4, STONE if k % 2 else ROUGH)
    m.box(pier, (1.0, 0.0), (0.41, 0.41), low - 0.4, low + 2.5, ROUGH)
    m.box(pier, (1.0, 0.0), (0.48, 0.48), low + 2.54, low + 2.78, STONE, True)


def plants(m, ground):
    """Clipped bushes along the porch and round the sign, the tall grass, beds with flowers."""
    f = frame()
    x, y = SIGN
    for n0, n1 in ((0.3, STEPS - HALF - 0.1), (STEPS + HALF + 0.1, 15.2)):
        a = PORCH - 1.5
        ring = [f.at(*q) for q in ((a, n0), (PORCH, n0), (PORCH, n1), (a, n1))]
        garden.bed(m, ring, ground)
    garden.bed(m, [(x - 1.7, y - 3.8), (x + 1.6, y - 3.8), (x + 1.6, y + 3.8), (x - 1.2, y + 3.8)],
               ground)  # fmt: skip
    for e, n, r, high in ((-3.4, 1.4, 0.85, 1.65), (-3.3, 3.4, 0.45, 0.75), (-3.3, 4.8, 0.5, 0.9),
                          (-3.3, 11.0, 0.5, 0.8), (-3.3, 12.0, 0.45, 0.8),
                          (-3.3, 14.2, 0.6, 0.9)):  # fmt: skip
        p = f.at(e, n)
        garden.bush(m, p, ground(*p) - 0.05, r, high)
    for dx, dy, r, high in ((-0.4, -2.9, 0.85, 1.15), (-0.8, 0.7, 0.4, 0.6),
                          (-0.75, -0.3, 0.5, 0.7),
                            (-0.7, -1.4, 0.45, 0.7), (0.9, -3.2, 0.7, 1.1)):  # fmt: skip
        p = (x + dx, y + dy)
        garden.bush(m, p, ground(*p) - 0.05, r, high)
    p = (x - 0.1, y + 2.6)
    garden.grass(m, p, ground(*p), 1.15, 1.75, BLADE, PLUME, 190)
    wave = lambda k, t: math.sin(k * t)  # noqa: E731
    spots = [(x - 1.3 + 0.2 * wave(k, 2.1), y - 3.4 + k * 0.19) for k in range(36)]
    for n0 in (0.6, 9.8):
        spots += [f.at(PORCH - 1.2 + 0.22 * wave(k, 1.9), n0 + 0.17 * k) for k in range(31)]
    garden.flowers(m, spots, ground, BLOOM)


def building(m, ground):
    f = frame(m)
    body(f)
    porch(f, ground)
    side_porch(f, ground)


def build(m, p):
    building(m, p.z)
    sign(m, p.z)
    with m.inferred():
        plants(m, p.z)
