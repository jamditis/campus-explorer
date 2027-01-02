"""The Hamilton House (1817), 971 Valley Road: a Dutch house of brown sandstone under a gambrel
roof, its kitchen wing of 1830 with a porch, and the stone spring house on the lawn before it.

Plan, bays and wall kinds: the nomination for the National Register of Historic Places (1982, form,
measured plan and photographs, NPGallery 82003300). Colours: John and Anna Vreeland House.jpg on
Wikimedia Commons (2011). Place and heights: the laser scan of 2017; the plan fits it within 0.2 m.
UNVERIFIED: the heights of sills and heads, set by the photographs, and the far side of the spring
house."""

import math

from facade import Wall
from forms import column
from houseparts import balustrade, clad, win
from looks import material, paint
from quad import Frame

ID = "1098974142"
STONE, RUBBLE = material("brownstone", "#8d6455"), material("fieldstone", "#8c6757")
WHITE, BOARDS = paint("#eceae4", "wood"), material("siding", "#eceae4")
GREEN, SLAT = paint("#4d7a56", "wood"), paint("#426b4b", "wood")
SLATE, WOOD = ("shingle", "roof_5f635e", "#5f635e"), ("shingle", "roof_66665a", "#66665a")
BRICK, STEP = material("brick", "#8a4b3b"), paint("#7d6a61")
DARK, FLOOR = paint("#26231f"), paint("#8b5f4c", "wood")
MATS = {"glass": ("glass", "window", "#2b3640"), "sash": WHITE, "case": WHITE, "shutter": GREEN,
        "slat": SLAT, "stone": STONE, "rubble": RUBBLE, "boards": BOARDS, "wall": RUBBLE,
        "white": WHITE, "dark": DARK}  # fmt: skip
# e: along the front from the end of the wing (south-east); n: from the main house's front back
AT, TURN = (544.02, 868.42), 144.5
SPLIT, END, DEEP = 6.4, 19.05, 10.06
LOW, FLOOR_Z, WING_Z = 77.3, 79.4, 78.85
GAMBREL = [(-0.08, 83.4), (3.05, 85.95), (DEEP / 2, 86.5), (DEEP - 3.05, 85.95), (10.14, 83.4)]
WING = [(2.25, 82.07), (4.75, 83.75), (8.0, 82.05), (12.63, 80.6)]


def roof(f, line, e0, e1, mat, thick=0.13):
    """The slopes over `line` [(n, z)], from e0 to e1, with a white edge."""
    for (n0, z0), (n1, z1) in zip(line, line[1:], strict=False):
        up = [(e0, n0, z0), (e1, n0, z0), (e1, n1, z1), (e0, n1, z1)]
        f.face(up, mat)
        f.face([(e, n, z - thick) for e, n, z in up], WHITE, (0, 0, -1))
        for e, way in ((e0, -1), (e1, 1)):
            f.face([(e, n0, z0 - thick), (e, n1, z1 - thick), (e, n1, z1), (e, n0, z0)], WHITE,
                   (way, 0, 0))  # fmt: skip
    for (n, z), way in ((line[0], -1), (line[-1], 1)):
        f.face([(e0, n, z - thick), (e1, n, z - thick), (e1, n, z), (e0, n, z)], WHITE, (0, way, 0))


def front(f):
    """The ashlar front: two windows, the door, two windows, and a cellar window under each."""
    at = (1.87, 4.06, 6.33, 8.62, 10.85)  # along the wall, from the wing
    sill, head = FLOOR_Z + 0.75, FLOOR_Z + 2.45
    wins = [win(s, 1.0, sill, head, (4, 6), shut="lr") for s in (*at[:2], *at[3:])]
    wins += [win(s, 0.86, 78.5, 79.02, (4, 2)) for s in (*at[:2], *at[3:])]
    w = clad(f, (SPLIT, 0), (END, 0), MATS, [(LOW, 83.3, "stone")], wins)
    for s in (*at[:2], *at[3:]):
        w.slab(s - 0.62, s + 0.62, head + 0.12, head + 0.36, 0.02, "stone")
    w.slab(0, w.len, 82.85, 83.27, 0.06, "white")  # the frieze under the gutter
    w.slab(0, w.len, 83.2, 83.34, 0.13, "white")
    stoop(f, w, at[2])


def stoop(f, w, s):
    """The door under its fan, and the stoep: four columns, a small gable, five stone steps."""
    e, z = SPLIT + s, FLOOR_Z
    w.flat(s - 0.62, s + 0.62, z, z + 2.72, "white", 0.03)
    w.flat(s - 0.46, s + 0.46, z + 0.04, z + 2.1, "case", 0.05)
    for a, b in ((-0.38, -0.05), (0.05, 0.38)):  # six panels
        for c, d in ((0.2, 0.75), (0.9, 1.5), (1.63, 1.98)):
            w.flat(s + a, s + b, z + c, z + d, "boards", 0.056)
    w.flat(s - 0.46, s + 0.46, z + 2.2, z + 2.6, "glass", 0.05)
    half, deep, eave = 1.05, 1.3, z + 2.55
    f.solid(e - half - 0.1, e + half + 0.1, -deep - 0.1, 0, LOW, z - 0.14, STONE)
    f.solid(e - half - 0.14, e + half + 0.14, -deep - 0.14, 0, z - 0.14, z - 0.02, STEP, True)
    for k in range(5):
        top = z - 0.2 * (k + 1)
        f.solid(e - 0.95, e + 0.95, -deep - 0.14 - 0.3 * (k + 1), -deep - 0.1 - 0.3 * k, LOW,
                top, STEP)  # fmt: skip
    for x in (-half, half):
        for n in (-deep, -0.1):
            column(f.m, f.at(e + x, n), 0.08, z - 0.02, eave, WHITE, 10)
        balustrade(f, (e + x, -deep + 0.1), (e + x, -0.15), z, z, WHITE, WHITE)
        f.solid(*sorted((e + x - 0.07, e + x + 0.07)), -deep - 0.1, 0, eave, eave + 0.16, WHITE,
                True)  # fmt: skip
    peak, foot, out = eave + 0.85, eave + 0.16, half + 0.17
    for x in (-out, out):
        up = [(e + x, -deep - 0.22, foot), (e, -deep - 0.22, peak), (e, 0, peak), (e + x, 0, foot)]
        f.face(up, SLATE)
        f.face([(a, n, h - 0.07) for a, n, h in up], WHITE, (0, 0, -1))
        a, b = up[:2]
        edge = [a, b, (*b[:2], b[2] - 0.07), (*a[:2], a[2] - 0.07)]
        f.face(edge, WHITE, (0, -1, 0))
    # the gable's front, open in a low arch from column to column
    arc = [(0.93 * math.cos(t), eave + 0.52 * math.sin(t)) for t in
           (math.pi * k / 10 for k in range(11))]  # fmt: skip
    line = lambda x: peak - 0.07 - (peak - foot) * abs(x) / out  # noqa: E731
    for (a, za), (b, zb) in zip(arc, arc[1:], strict=False):
        for n, way in ((-deep - 0.1, -1), (-deep - 0.02, 1)):
            f.face([(e + a, n, za), (e + b, n, zb), (e + b, n, line(b)), (e + a, n, line(a))],
                   WHITE, (0, way, 0))  # fmt: skip
        f.face([(e + a, -deep - 0.1, za), (e + b, -deep - 0.1, zb), (e + b, -deep - 0.02, zb),
                (e + a, -deep - 0.02, za)], WHITE, (0, 0, -1))  # fmt: skip


def ends(f):
    """The gables of the main house: field stones under white boards."""
    shape = [(n, z) for n, z in GAMBREL[1:4]]
    fields = [(LOW, 83.3, "rubble"), (83.3, 83.32, "boards")]
    # the north-west end, seen from the road: its wall runs from the front to the back
    wins = [win(n, 1.0, FLOOR_Z + 0.75, FLOOR_Z + 2.45, (4, 6), shut="lr") for n in (1.9, 8.2)]
    wins += [win(n, 0.72, 83.7, 84.8, (3, 4)) for n in (2.75, 4.27, 5.79, 7.31)]
    top = [(DEEP - 0.02, 83.32), *[(n, z - 0.05) for n, z in shape[::-1]], (0.02, 83.32)]
    w = clad(f, (END, 0), (END, DEEP), MATS, fields, wins, top)
    w.m.poly([w.at(DEEP / 2 + 0.45 * math.cos(t), 85.5 + 0.45 * math.sin(t), 0.03) for t in
              (math.pi * k / 10 for k in range(11))], DARK)  # fmt: skip
    # the south-east end, over the wing: along it the back comes first
    wins = [win(DEEP - 2.65, 0.82, 83.5, 84.85, (4, 4)), win(3.4, 0.7, 83.9, 84.6, (3, 2)),
            win(DEEP - 1.45, 0.95, FLOOR_Z + 0.75, FLOOR_Z + 2.0, (4, 4))]  # fmt: skip
    w = clad(f, (SPLIT, DEEP), (SPLIT, 0), MATS, fields, wins, top)
    w.slab(DEEP / 2 - 0.35, DEEP / 2 + 0.35, 85.45, 86.1, 0.04, "white")
    for k in range(6):
        w.flat(DEEP / 2 - 0.28, DEEP / 2 + 0.28, 85.5 + 0.1 * k, 85.55 + 0.1 * k, "dark", 0.045)


def back(f):
    """The main house from behind: two windows, and a door on a wooden landing with its steps."""
    length = END - SPLIT
    sill, head = FLOOR_Z + 0.75, FLOOR_Z + 2.45
    wins = [win(length - s, 1.0, sill, head, (4, 6), shut="lr") for s in (2.07, 10.25)]
    w = clad(f, (END, DEEP), (SPLIT, DEEP), MATS, [(LOW, 83.3, "rubble")], wins)
    w.slab(0, w.len, 83.0, 83.3, 0.08, "white")
    s, e, z = length - 5.35, SPLIT + 5.35, FLOOR_Z
    w.flat(s - 0.6, s + 0.6, z, z + 2.2, "white", 0.03)
    w.flat(s - 0.47, s + 0.47, z + 0.03, z + 2.08, "boards", 0.05)
    f.solid(e - 0.9, e + 0.9, DEEP, DEEP + 1.3, z - 0.16, z - 0.02, FLOOR, True)
    for x in (e - 0.8, e + 0.8):
        f.solid(x - 0.05, x + 0.05, DEEP + 1.15, DEEP + 1.25, LOW, z + 0.9, WHITE)
    balustrade(f, (e - 0.8, DEEP + 1.2), (e + 0.8, DEEP + 1.2), z, z, WHITE, WHITE)
    for k in range(5):  # to the north-west, beside the wall
        a = e + 0.9 + 0.28 * k
        f.solid(a, a + 0.3, DEEP + 0.15, DEEP + 1.2, LOW, z - 0.2 * (k + 1), FLOOR)


def wing(f):
    """The kitchen wing: boards behind the porch, stone at its end and behind."""
    z, ridge = WING_Z, [(n, h - 0.05) for n, h in WING]
    wins = [win(s, 0.95, z + 0.75, z + 2.1, (4, 4), shut="lr") for s in (1.47, 5.05)]
    w = clad(f, (0, 2.64), (SPLIT, 2.64), MATS, [(LOW, 82.2, "boards")], wins)
    w.flat(2.95, 4.05, z, z + 2.2, "white", 0.03)
    w.flat(3.06, 3.94, z + 0.03, z + 2.1, "boards", 0.05)
    w.slab(0, w.len, 81.78, 82.1, 0.07, "white")
    # its end: along it the back comes first, at n = 12.28
    back_ = 12.28
    wins = [win(back_ - 3.75, 1.75, z + 0.5, z + 2.2, (3, 6), pair=True),
            win(back_ - 6.35, 0.55, z + 1.1, z + 1.9, (2, 3)),
            win(back_ - 4.0, 0.62, 81.95, 82.85, (2, 3)),
            win(back_ - 5.75, 0.62, 81.95, 82.85, (2, 3))]  # fmt: skip
    line = [(back_ - n, h) for n, h in ridge if 2.64 < n < back_]
    at = lambda n: next(a[1] + (b[1] - a[1]) * (n - a[0]) / (b[0] - a[0])  # noqa: E731
                        for a, b in zip(ridge, ridge[1:], strict=False) if a[0] <= n <= b[0])
    top = [(back_ - 2.64, at(2.64)), *line, (0, at(back_))]
    low = at(back_) - 0.02
    w = clad(f, (0, back_), (0, 2.64), MATS, [(LOW, low, "rubble")], wins, top)
    w.slab(back_ - 4.8, back_ - 2.7, z + 2.34, z + 2.58, 0.03, "stone")
    w.slab(w.len - 0.16, w.len, LOW, at(2.64), 0.02, "white")
    s = back_ - 7.3  # the side door of the lean-to
    w.flat(s - 0.55, s + 0.55, z, z + 2.15, "white", 0.03)
    w.flat(s - 0.44, s + 0.44, z + 0.03, z + 2.05, "boards", 0.05)
    f.solid(-1.0, 0, 6.8, 7.8, LOW, z - 0.05, STEP)
    f.solid(-0.55, 0, 9.5, 10.9, 78.9, 80.1, RUBBLE, True)  # the bake oven stands out of the wall
    f.solid(-0.45, 0, 9.65, 10.75, 80.1, 80.3, RUBBLE)
    wins = [win(SPLIT - s, 0.85, z + 0.7, z + 1.7, (3, 4)) for s in (1.6, 5.2)]
    clad(f, (SPLIT, back_), (0, back_), MATS, [(LOW, low, "rubble")], wins)
    wall = Wall(f.m, f.at(SPLIT, DEEP), f.at(SPLIT, back_), MATS)  # the corner behind the house
    wall.m.poly([wall.at(0, LOW), wall.at(wall.len, LOW), wall.at(wall.len, low),
                 wall.at(0, at(DEEP))], RUBBLE)  # fmt: skip
    porch(f)


def porch(f):
    z, edge = WING_Z - 0.06, 0.85
    f.solid(0.02, SPLIT, edge, 2.64, z - 0.14, z, FLOOR, True)
    f.solid(0.06, SPLIT, edge + 0.04, 2.64, LOW, z - 0.14, WHITE)
    for e in (0.12, 1.57, 3.12, 4.73, SPLIT - 0.1):
        c = f.at(e, edge + 0.12)
        for half, a, b in ((0.085, z, z + 0.3), (0.06, z + 0.3, 80.95), (0.085, 80.95, 81.05)):
            f.m.box(c, f.E, (half, half), a, b, WHITE)
    f.solid(0.02, SPLIT, edge + 0.03, edge + 0.21, 81.05, 81.27, WHITE, True)
    n0, n1, z0, z1 = edge - 0.22, 2.64, 81.3, 81.8
    up = [(-0.1, n0, z0), (SPLIT, n0, z0), (SPLIT, n1, z1), (-0.1, n1, z1)]
    f.face(up, WOOD)
    f.face([(e, n, h - 0.1) for e, n, h in up], WHITE, (0, 0, -1))
    f.face([(-0.1, n0, z0 - 0.1), (SPLIT, n0, z0 - 0.1), (SPLIT, n0, z0), (-0.1, n0, z0)], WHITE,
           (0, -1, 0))  # fmt: skip
    for e, way in ((0.02, -1), (0.1, 1)):  # the boards at its open end
        f.face([(e, edge, 81.05), (e, n1, 81.05), (e, n1, z1 - 0.1), (e, edge, z0 - 0.04)], BOARDS,
               (way, 0, 0))  # fmt: skip


def chimney(f, e, n, wide, deep, foot, top):
    """A brick chimney whose head is closed by an arch, open to the front and to the back."""
    r = wide / 2
    arch = [(e + r * math.cos(t), top - r + r * math.sin(t)) for t in
            (math.pi * k / 8 for k in range(9))]  # fmt: skip
    ring = [(e - r, foot), (e + r, foot), *arch]
    for side, way in ((n - deep / 2, -1), (n + deep / 2, 1)):
        f.face([(x, side, z) for x, z in ring], BRICK, (0, way, 0))
        q = [(e - r * 0.45, top - r * 1.5), (e + r * 0.45, top - r * 1.5),
             *[(e + r * 0.45 * math.cos(math.pi * k / 6), top - r * 0.95
                + r * 0.45 * math.sin(math.pi * k / 6)) for k in range(7)]]  # fmt: skip
        f.face([(x, side + way * 0.012, z) for x, z in q], DARK, (0, way, 0))
    shell = [(e + r, foot), *arch, (e - r, foot)]
    for (a, za), (b, zb) in zip(shell, shell[1:], strict=False):
        mid = ((a + b) / 2 - e, 0, max(0.0, (za + zb) / 2 - (top - r)))
        f.face([(a, n - deep / 2, za), (b, n - deep / 2, zb), (b, n + deep / 2, zb),
                (a, n + deep / 2, za)], BRICK, mid)  # fmt: skip


def springhouse(m):
    """Half in the ground: roughly squared stones under a flat roof, a canopy over its stairs."""
    f = Frame(m, (549.9, 884.4), -39.7)
    f.solid(-1.25, 3.65, -1.35, 1.35, 77.0, 78.72, RUBBLE)
    f.solid(-1.35, 3.75, -1.45, 1.45, 78.72, 78.96, WHITE, True)
    f.solid(-1.3, 3.7, -1.4, 1.4, 78.96, 78.98, DARK)
    for n, turn in ((-1.35, 1), (1.35, -1)):
        a, b = ((0.9, n), (2.1, n))[::turn]
        w = Wall(m, f.at(*a), f.at(*b), MATS)
        w.slab(0, w.len, 78.05, 78.55, 0.04, "white")
        for k in range(8):
            w.flat(0.08, w.len - 0.08, 78.1 + 0.052 * k, 78.125 + 0.052 * k, "dark", 0.045)
    for n in (-1.3, 1.3):  # the low walls of the stairs, and the posts on them
        f.solid(-2.75, -1.25, n - 0.14, n + 0.14, 77.0, 78.0, RUBBLE)
        f.solid(-2.7, -2.56, n - 0.07, n + 0.07, 78.0, 79.3, WHITE)
        f.solid(-1.4, -1.25, n - 0.07, n + 0.07, 78.0, 79.3, WHITE)
    f.solid(-2.85, -1.2, -1.5, 1.5, 79.3, 79.5, WHITE, True)
    f.solid(-2.8, -1.2, -1.45, 1.45, 79.5, 79.53, DARK)
    w = Wall(m, f.at(-1.25, 1.35), f.at(-1.25, -1.35), MATS)
    w.flat(0, w.len, 78.7, 79.3, "boards")
    w.flat(w.len / 2 - 0.5, w.len / 2 + 0.5, 77.6, 79.2, "white", 0.03)
    w.flat(w.len / 2 - 0.4, w.len / 2 + 0.4, 77.6, 79.1, "boards", 0.05)


def build(m, p):
    f = Frame(m, AT, TURN)
    front(f)
    ends(f)
    back(f)
    wing(f)
    roof(f, GAMBREL, SPLIT - 0.1, END + 0.1, SLATE)
    roof(f, WING, -0.1, SPLIT, WOOD)
    for e in (SPLIT + 0.55, END - 0.55):
        chimney(f, e, DEEP / 2 + 0.1, 0.62, 0.95, 86.0, 87.9)
    chimney(f, 0.5, 5.2, 0.62, 0.95, 83.2, 85.1)
    chimney(f, 0.45, 9.9, 0.62, 1.2, 81.0, 84.9)
    with m.inferred():
        springhouse(m)
