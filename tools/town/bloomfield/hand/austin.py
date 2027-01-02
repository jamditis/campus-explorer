"""Two of the college's houses on Austin Place. Number 23 is blue-grey boards under dark shingles,
with two gables to the street, a pair of arched windows and a gabled porch. Number 19 is pale green
stucco, with a bay on consoles over its side door, a wooden stoop, and an iron stair from the attic.

The outlines and roofs are the plan's (2023 scan). The west front of 23 and the south side of 19 are
measured on the university's photographs of its Bloomfield residence halls (8 November 2023), with
the scan's lengths as their scale. UNVERIFIED: the other sides, and how deep the porches are.
"""

import math

import frame
import garden
from houseparts import (
    arched,
    balustrade,
    cased,
    gable,
    gabled,
    newel,
    pierced,
    rod,
    wall,
)
from letters import write
from looks import material
from quad import Frame
from shapely.ops import unary_union
from techcenter import GLASS

BLUE, GREEN = "1288467571", "1288467573"
IDS = {BLUE, GREEN}
WHITE = ("plaster", "trim_eceae4", "#eceae4")
CREAM = ("wood", "trim_ddd6bb", "#ddd6bb")
GREY = ("concrete", "trim_a19c92", "#a19c92")
SLAB = ("concrete", "trim_b3ada1", "#b3ada1")
DARK = ("wood", "trim_4a4844", "#4a4844")
DOOR = ("wood", "trim_5b2320", "#5b2320")
INK = ("metal", "trim_2e3133", "#2e3133")
IRON = ("metal", "trim_c6cbb0", "#c6cbb0")
CHIMNEY = material("brick", "#7d4c3d")
ROOF23 = ("shingle", "roof_44464a", "#44464a")
ROOF19 = ("shingle", "roof_595b5e", "#595b5e")
MATS23 = {"wall": material("siding", "#5f7084"), "scale": ("shingle", "roof_4b5560", "#4b5560"),
          "case": WHITE, "sash": WHITE, "glass": GLASS, "trim": WHITE, "door": DOOR, "ink": INK,
          "base": GREY, "dark": DARK}  # fmt: skip
MATS19 = {"wall": material("stucco", "#bccaa9"), "case": CREAM, "sash": WHITE, "glass": GLASS,
          "trim": CREAM, "door": CREAM, "base": GREY, "dark": DARK, "ink": INK}  # fmt: skip
LOW = 38.9

# 23 Austin Place, in the metres of its frame: e from the street, n from the south
FRONT, BACK, INNER = 1.32, 15.0, 2.9  # the bay's front, the house's back, the wall in the porch
S, M, N = 2.82, 7.25, 11.4  # the south wall, where the bay ends, the north wall
FLOOR, EAVE, PEAK, BAY = 41.2, 47.75, 51.25, 49.5
POST, STEP = 0.35, (7.4, 9.2)  # the porch's posts, the steps from n to n


def frame23(m=None):
    return Frame(m, (179.23, -200.59), -5.632)


def frame19(m=None):
    return Frame(m, (187.33, -235.5), -4.4414)


def rect(f, e0, e1, n0, n1):
    return f.ring([(e0, n0), (e1, n0), (e1, n1), (e0, n1)])


def footprint():
    f, g = frame23(), frame19()
    return unary_union([
        rect(f, FRONT, BACK, S, N), rect(f, FRONT, 8.18, 0.32, S + 0.1), rect(f, 0.15, INNER, M, N),
        rect(f, -1.6, 0.25, *STEP), rect(g, W0, E1, S0, BACKS), rect(g, 3.6, 11.1, 8.9, N1),
        rect(g, 4.7, 8.1, -1.2, 0.6), rect(g, 3.2, 4.8, -1.2, 0.6),
    ]).buffer(0)  # fmt: skip


def plaza():
    """The walk to the porch of 23, and the one along the south side of 19."""
    f, g = frame23(), frame19()
    return unary_union([rect(f, -6.6, -1.55, 7.5, 9.0), rect(g, -9.0, 15.5, -2.4, -1.15),
                        rect(g, 2.0, 3.3, -1.2, 0.4)])  # fmt: skip


def bands(w, *rows):
    for z0, z1, out in rows:
        w.slab(-out, w.len + out, z0, z1, out, "case", ends=False)


def posts(w, wide=0.17, top=EAVE):
    for a, b in ((-0.02, wide), (w.len - wide, w.len + 0.02)):
        w.flat(a, b, 40.75, top - 0.2, "case", 0.025)


def boards(f, a, b, low, high, cut=EAVE):
    """A wall of 23: the base, boards with their windows, a white line, dark shingles, a frieze.
    `low`, `high`: the windows [(middle, width, foot, head, pair)] of the two storeys."""
    w = wall(f, a, b, MATS23)
    w.flat(0, w.len, LOW, 40.55, "base")
    w.slab(0, w.len, 40.55, 40.78, 0.03, "case")
    span = lambda q: (q[0] - q[1] / 2, q[0] + q[1] / 2, q[2], q[3])  # noqa: E731
    pierced(w, 40.78, 44.3, [span(q) for q in low])
    if cut > 45:
        pierced(w, 44.3, 46.75, [span(q) for q in high])
        w.flat(0, w.len, 46.75, cut, "scale")
        bands(w, (46.7, 46.84, 0.03), (cut - 0.36, cut - 0.1, 0.08))
    for q in [*low, *high]:
        if len(q) == 6:
            arched(w, *q)
        else:
            cased(w, span(q), (1, 2) if not q[4] else (2, 2), q[4])
    posts(w, top=cut)
    return w


def house23(m, ground):
    f = frame23(m)
    w = boards(f, (FRONT, M), (FRONT, S), [(1.42, 0.85, 41.4, 43.45, 0.42, (2, 2)),
                                          (3.2, 0.85, 41.4, 43.45, 0.42, (2, 2))],
               [(2.2, 1.65, 45.05, 46.6, True)])  # fmt: skip
    plate(w, 4.08, 42.45, "23 Austin", "Place")
    w = boards(f, (INNER, N), (INNER, M), [(1.2, 0.95, 41.75, 43.55, False), DOORWAY],
               [(1.9, 0.95, 45.05, 46.6, False)])  # fmt: skip
    door(w, DOORWAY)
    boards(f, (INNER, M), (FRONT, M), [], [])
    w = boards(f, (FRONT, S), (FRONT, 0.32), [(1.2, 1.35, 42.3, 43.3, True)], [], 44.1)
    bands(w, (43.75, 44.1, 0.06))
    with m.inferred():
        two = [(s, 0.9, 41.9, 43.4, False) for s in (1.8, 4.9)]
        boards(f, (FRONT, 0.32), (8.18, 0.32), two, [], 44.1)
        boards(f, (8.18, 0.32), (8.18, S), [], [], 44.1)
        four = [(s, 0.9, 45.05, 46.6, False) for s in (2.0, 4.8, 8.0, 11.6)]
        south = wall(f, (FRONT, S), (BACK, S), MATS23)
        south.flat(0, 6.86, LOW, 44.3, "wall")
        boards(f, (FRONT, S), (BACK, S), [(8.4, 0.9, 41.9, 43.5, False),
                                         (11.6, 0.9, 41.9, 43.5, False)], four)  # fmt: skip
        both = [(2.4, 0.9, 41.9, 43.5, False), (6.2, 0.9, 41.9, 43.5, False)]
        boards(f, (BACK, S), (BACK, N), both, [(s, 0.9, 45.05, 46.6, False) for s in (2.4, 6.2)])
        boards(f, (BACK, N), (INNER, N), [(s, 0.9, 41.9, 43.5, False) for s in (2.2, 5.5, 9.4)],
               [(s, 0.9, 45.05, 46.6, False) for s in (2.2, 5.5, 9.4)])  # fmt: skip
    roofs23(f)
    porch23(f, ground)


DOORWAY = (3.05, 1.0, FLOOR, 43.35, False)


def door(w, q, mat="door"):
    """A panelled leaf in a white frame with a cap, drawn in the hole of a window."""
    s0, s1, z0, z1 = q[0] - q[1] / 2, q[0] + q[1] / 2, q[2], q[3]
    w.slab(s0, s1, z0, z1, -0.03, mat, back=-0.08, ends=False)
    for a, b in ((s0 + 0.13, s0 + 0.43), (s1 - 0.43, s1 - 0.13)):
        for c, d in ((0.2, 0.95), (1.1, 1.65), (1.75, 2.0)):
            top = min(z0 + d, z1 - 0.08)
            w.flat(a, b, z0 + c, top, "trim" if mat != "door" else "dark", -0.026)
    w.slab(s0 - 0.2, s1 + 0.2, z1 + 0.12, z1 + 0.28, 0.1, "case")


def plate(w, s, z, *words):
    pts = [(-0.36, 0), (0.36, 0), (0.36, 0.2), (0.2, 0.26), (0, 0.38), (-0.2, 0.26), (-0.36, 0.2)]
    w.m.poly([w.at(s + a, z + b, 0.05) for a, b in pts], WHITE)
    for k, word in enumerate(words):
        write(w, word, 0.06, s, z + 0.15 - 0.1 * k, "ink", 0.06, face="DejaVu Serif")


def roofs23(f):
    """The long roof, the bay's gable before it, the cross gables, the low roof on the south."""
    m = f.m
    hole = (1.95, 2.65, 47.98, 48.95)
    w = gable(f, (INNER, N), (INNER, S), EAVE, PEAK - 0.1, MATS23, "scale", hole)
    cased(w, hole, (2, 2), sill=False)
    for r, mat, out in ((1.0, WHITE, 0.04), (0.68, GLASS, 0.05)):  # the oval window
        ring = [2 * math.pi * k / 20 for k in range(20)]
        m.poly([w.at(4.4 + 0.42 * r * math.cos(t), 49.85 + 0.55 * r * math.sin(t), out)
                for t in ring], mat)  # fmt: skip
    for a, b in ((-0.02, 0.32), (0.32, 0.02)):
        w.flat(4.4 - max(a, 0.02), 4.4 + max(a, 0.02), 49.85 - b, 49.85 + b, "case", 0.06)
    hole = (1.88, 2.55, 47.98, 48.8)
    w = gable(f, (FRONT, M), (FRONT, S), EAVE, BAY - 0.1, MATS23, "scale", hole)
    cased(w, hole, (2, 2), sill=False)
    gabled(f, (INNER, BACK, S, N), 0.45, EAVE, PEAK, ROOF23, WHITE, "e", 0.24)
    gabled(f, (FRONT, 7.0, S, M), 0.4, EAVE, BAY, ROOF23, WHITE, "e", 0.24, 0.45)
    with m.inferred():
        gable(f, (BACK, S), (BACK, N), EAVE, PEAK - 0.1, MATS23, "scale")
        for a, b in (((7.3, S - 0.02), (11.3, S - 0.02)), ((11.3, N + 0.02), (7.3, N + 0.02))):
            w = gable(f, a, b, EAVE, 50.3, MATS23, "scale", (1.62, 2.38, 48.1, 49.2))
            cased(w, (1.62, 2.38, 48.1, 49.2), (1, 2), sill=False)
    gabled(f, (7.3, 11.3, S, N), 0.35, EAVE, 50.4, ROOF23, WHITE, "n", 0.2, 0.45)
    e0, e1, n0 = FRONT - 0.4, 8.5, 0.0
    f.face([(e0, n0, 44.1), (e1, n0, 44.1), (e1, S, 44.85), (e0, S, 44.85)], ROOF23)
    for a, b in (((e0, S), (e0, n0)), ((e1, n0), (e1, S))):
        w = wall(f, a, b, MATS23)
        ends = (44.85, 44.1) if a[1] > b[1] else (44.1, 44.85)
        m.poly([w.at(0, ends[0] - 0.2), w.at(w.len, ends[1] - 0.2), w.at(w.len, ends[1]),
                w.at(0, ends[0])], WHITE)  # fmt: skip
        inner = wall(f, (FRONT if a[1] > b[1] else 8.18, a[1]),
                     (FRONT if a[1] > b[1] else 8.18, b[1]), MATS23)  # fmt: skip
        m.poly([inner.at(0, 44.0), inner.at(w.len, 44.0), inner.at(w.len, ends[1] - 0.05),
                inner.at(0, ends[0] - 0.05)], WHITE)  # fmt: skip
    wall(f, (e0, n0), (e1, n0), MATS23).flat(0, e1 - e0, 43.9, 44.1, "case")
    f.face([(e0, n0, 43.9), (e1, n0, 43.9), (e1, 0.32, 43.9), (e0, 0.32, 43.9)], WHITE, (0, 0, -1))
    f.face([(e0, 0.3, 43.9), (FRONT, 0.3, 43.9), (FRONT, S, 44.65), (e0, S, 44.65)], WHITE,
           (0, 0, -1))  # fmt: skip
    f.solid(3.45, 4.05, 7.1, 7.8, 50.2, 52.2, CHIMNEY)


def porch23(f, ground):
    """Three posts under a gable with a king post and two low arches; six steps of stone."""
    m, foot, top = f.m, 43.75, 45.7
    f.solid(0.15, INNER, M, N, LOW, FLOOR, GREY)
    f.solid(0.08, INNER, M - 0.05, N + 0.05, FLOOR - 0.12, FLOOR, SLAB, True)
    row, paint = (N - 0.12, 9.32, M + 0.12), (WHITE, WHITE, 0.13)
    for n in row:
        f.solid(POST - 0.09, POST + 0.09, n - 0.09, n + 0.09, FLOOR, 44.0, WHITE)
        f.solid(POST - 0.13, POST + 0.13, n - 0.13, n + 0.13, FLOOR, FLOOR + 0.18, WHITE)
    f.solid(INNER - 0.12, INNER, N - 0.2, N - 0.02, FLOOR, 44.0, WHITE)
    f.solid(FRONT - 0.12, FRONT + 0.04, M - 0.02, M + 0.16, FLOOR, 44.0, WHITE)
    front = wall(f, (POST - 0.1, N + 0.05), (POST - 0.1, M - 0.05), MATS23)
    back = wall(f, (POST + 0.1, M - 0.05), (POST + 0.1, N + 0.05), MATS23)
    slope = lambda s: 44.05 + (top - 0.1 - 44.05) * (1 - abs(s / front.len * 2 - 1))  # noqa: E731
    half = front.len / 2
    for k in range(24):  # the shingles over two low arches
        a, b = front.len * k / 24, front.len * (k + 1) / 24
        low = [foot + 0.35 * math.sin(math.pi * ((s % half) / half if s < front.len else 0))
               for s in (a, b)]  # fmt: skip
        if k in (11, 23):
            low[1] = foot
        m.poly([front.at(a, low[0]), front.at(b, low[1]), front.at(b, slope(b)),
                front.at(a, slope(a))], MATS23["scale"])  # fmt: skip
        c, d = front.len - b, front.len - a
        m.poly([back.at(c, low[1]), back.at(d, low[0]), back.at(d, slope(a)), back.at(c, slope(b))],
               WHITE)  # fmt: skip
        m.poly([front.at(a, low[0], -0.2), front.at(b, low[1], -0.2), front.at(b, low[1]),
                front.at(a, low[0])], WHITE)  # fmt: skip
    front.slab(half - 0.08, half + 0.08, foot, top - 0.32, 0.04, "case")
    for way in (-1, 1):
        ends = [(half + way * 0.08, 44.05), (half + way * 1.35, 44.75)]
        quad = [(ends[0][0], ends[0][1] - 0.02), (ends[1][0], ends[1][1] - 0.02),
                (ends[1][0], ends[1][1] + 0.12), (ends[0][0], ends[0][1] + 0.12)]  # fmt: skip
        m.poly([front.at(s, z, 0.03) for s, z in quad[::way]], WHITE)
    for n, turn in ((N - 0.02, 1), (M + 0.02, -1)):  # the beams along the sides
        end = INNER if turn > 0 else FRONT
        f.solid(POST, end, n - 0.08, n + 0.08, 43.7, 43.94, WHITE, True)
    f.face([(POST, M, 44.04), (INNER, M, 44.04), (INNER, N, 44.04), (POST, N, 44.04)], WHITE,
           (0, 0, -1))  # fmt: skip
    gabled(f, (POST, INNER + 0.1, M, N), 0.42, 44.05, top, ROOF23, WHITE, "e", 0.22, 0.45)
    balustrade(f, (POST, row[0] - 0.09), (POST, row[1] + 0.09), FLOOR, FLOOR, *paint)
    balustrade(f, (POST + 0.1, N - 0.12), (INNER - 0.12, N - 0.12), FLOOR, FLOOR, *paint)
    balustrade(f, (POST + 0.1, M + 0.12), (FRONT - 0.12, M + 0.12), FLOOR, FLOOR, *paint)
    low = ground(*f.at(-1.6, 8.3))
    rise = (FLOOR - low) / 6
    for k in range(1, 6):
        e = 0.12 - (k - 1) * 0.32
        f.solid(e - 0.34, e, *STEP, LOW, FLOOR - k * rise, SLAB)
    for n in (STEP[0] + 0.02, STEP[1] + 0.05):
        balustrade(f, (POST - 0.1, n), (-1.3, n), FLOOR, low + rise, WHITE, WHITE, 0.13)
        newel(f, (-1.36, n), low, 1.15, WHITE)


# 19 Austin Place: e along the south side from the street, n from the south
W0, E1, S0, N1 = 0.33, 15.18, 0.4, 10.1
TOP, RIDGE, BACKS = 46.1, 50.45, 9.2
LAND, STOOP = 41.15, (4.75, 8.05, -1.05)  # the stoop's floor; from, to, how far out
WINDOWS = [(2.04, 1.3, 41.75, 43.2, True), (7.45, 0.8, 41.75, 43.2, False),
           (9.65, 0.8, 41.75, 43.1, False), (12.3, 0.5, 41.8, 42.5, False)]  # fmt: skip
OVER = [(2.04, 0.85, 44.45, 45.8, False), (10.85, 0.8, 44.45, 45.8, False)]


def house19(m, ground):
    f = frame19(m)
    span = lambda q: (q[0] - q[1] / 2, q[0] + q[1] / 2, q[2], q[3])  # noqa: E731
    entry = (4.92, 0.95, LAND, 43.2, False)

    def side(a, b, low, high, top=TOP):
        w = wall(f, a, b, MATS19)
        w.flat(0, w.len, LOW, 40.25, "wall")
        pierced(w, 40.25, 43.75, [span(q) for q in low])
        pierced(w, 43.75, top, [span(q) for q in high])
        for q in [*low, *high]:
            cased(w, span(q), (1, 2), q[4], 0.1)
        return w

    w = side((W0, S0), (E1, S0), [*WINDOWS, entry], OVER)
    door(w, entry, "case")
    oriel(f, w)
    with m.inferred():
        front = side((W0, BACKS), (W0, S0), [(2.4, 1.0, 41.6, 43.2, False),
                                            (6.0, 2.0, 41.5, 43.2, True)],
                     [(s, 0.85, 44.45, 45.8, False) for s in (2.4, 6.0)])  # fmt: skip
        assert front.len > 8
        side((E1, S0), (E1, BACKS), [(2.2, 0.8, 41.75, 43.2, False)],
             [(2.2, 0.8, 44.45, 45.8, False)])  # fmt: skip
        side((E1, BACKS), (11.1, BACKS), [(2.0, 0.8, 41.75, 43.2, False)], [])
        side((3.6, BACKS), (W0, BACKS), [(1.6, 0.8, 41.75, 43.2, False)],
             [(1.6, 0.8, 44.45, 45.8, False)])  # fmt: skip
        side((11.1, N1), (3.6, N1), [(s, 0.85, 41.75, 43.2, False) for s in (1.8, 5.6)],
             [(s, 0.85, 44.45, 45.8, False) for s in (1.8, 5.6)])  # fmt: skip
        for a, b in (((11.1, BACKS), (11.1, N1)), ((3.6, N1), (3.6, BACKS))):
            side(a, b, [], [])
        w = gable(f, (W0, BACKS), (W0, S0), TOP, RIDGE - 0.1, MATS19, hole=(3.75, 4.75, 47.2, 48.6))
        cased(w, (3.75, 4.75, 47.2, 48.6), (1, 2), True)
        gable(f, (E1, S0), (E1, BACKS), TOP, RIDGE - 0.1, MATS19)
        w = gable(f, (11.1, N1), (3.6, N1), TOP, 50.1, MATS19, hole=(3.3, 4.2, 47.0, 48.4))
        cased(w, (3.3, 4.2, 47.0, 48.4), (1, 2))
    gabled(f, (W0, E1, S0, BACKS), 0.45, TOP, RIDGE, ROOF19, CREAM, "e", 0.16, 0.4)
    gabled(f, (3.6, 11.1, 5.3, N1), 0.4, TOP, 50.2, ROOF19, CREAM, "n", 0.16, 0.4)
    stoop(f, ground)
    escape(f, ground)


def oriel(f, w):
    """The shallow bay of the upper storey on its two consoles, and the attic's door over it."""
    a, b, out = 3.55, 7.0, 0.42
    n = S0 - out
    bay = wall(f, (W0 + a, n), (W0 + b, n), MATS19)
    hole = (1.05, 1.95, 44.4, 45.75)
    pierced(bay, 43.95, TOP - 0.05, [hole])
    cased(bay, hole, (1, 2), wide=0.1)
    for p, q in (((W0 + a, S0), (W0 + a, n)), ((W0 + b, n), (W0 + b, S0))):
        wall(f, p, q, MATS19).flat(0, out, 43.95, TOP - 0.05, "wall")
    f.solid(W0 + a - 0.12, W0 + b + 0.12, n - 0.12, S0, 43.72, 43.95, CREAM, True)
    f.solid(W0 + a - 0.04, W0 + b + 0.04, n - 0.05, S0, 43.6, 43.72, CREAM, True)
    for e in (W0 + a + 0.2, W0 + b - 0.2):  # the consoles
        for k, z in enumerate((43.4, 43.2, 43.02)):
            f.solid(e - 0.13, e + 0.13, S0 - 0.4 + 0.1 * k, S0, z, z + 0.2, CREAM, True)
    e0, e1, front, sill, head, peak = 4.6, 6.7, 0.75, 46.2, 48.35, 49.35
    d = wall(f, (e0, front), (e1, front), MATS19)
    leaf = (0.62, 1.48, 46.75, 48.3)
    pierced(d, sill, head, [leaf])
    cased(d, leaf, (1, 2), sill=False)
    for p, q in (((e0, 4.0), (e0, front)), ((e1, front), (e1, 4.0))):
        wall(f, p, q, MATS19).flat(0, 4.0 - front, sill, head, "wall")
    gable(f, (e0, front), (e1, front), head, peak - 0.08, MATS19)
    gabled(f, (e0, e1, front, 4.6), 0.25, head, peak, ROOF19, CREAM, "n", 0.14, 0.3)
    assert w.len > b


def stoop(f, ground):
    """A wooden landing before the door over lattice, with steps toward the street."""
    e0, e1, n = STOOP
    f.solid(e0, e1, n, S0, LAND - 0.2, LAND, CREAM, True)
    w = wall(f, (e0, n + 0.04), (e1, n + 0.04), MATS19)
    left = wall(f, (e0 + 0.04, S0), (e0 + 0.04, n), MATS19)
    right = wall(f, (e1 - 0.04, n), (e1 - 0.04, S0), MATS19)
    for q in (w, left, right):
        q.flat(0, q.len, LOW, LAND - 0.2, "dark", -0.03)
        for k in range(round(q.len / 0.13) + 1):
            s = k * (q.len - 0.03) / round(q.len / 0.13)
            q.flat(s, s + 0.045, LOW, LAND - 0.2, "case")
        for z in (40.15, 40.3, 40.45, 40.6, 40.75):
            q.flat(0, q.len, z, z + 0.045, "case", 0.004)
        for s in (0, q.len / 2 - 0.05, q.len - 0.1):
            q.slab(s, s + 0.1, LOW, LAND - 0.2, 0.02, "case")
    low = ground(*f.at(e0 - 1.4, n + 0.5))
    rise = (LAND - low) / 6
    for k in range(1, 6):
        e = e0 - (k - 1) * 0.28
        f.solid(e - 0.3, e, n + 0.05, n + 1.2, LOW, LAND - k * rise, CREAM)
    for n_ in (n + 0.08, n + 1.17):
        balustrade(f, (e0, n_), (e0 - 1.3, n_), LAND, low + rise, CREAM, CREAM, 0.13)
        newel(f, (e0 - 1.36, n_), low, 1.1, CREAM, 0.08)
    for a, b in (((e0, n + 0.08), (e1, n + 0.08)), ((e1 - 0.08, n + 0.1), (e1 - 0.08, S0))):
        balustrade(f, a, b, LAND, LAND, CREAM, CREAM, 0.13)
    for e in (e0 + 0.02, (e0 + e1) / 2, e1 - 0.08):
        newel(f, (e, n + 0.08), LAND, 0.95, CREAM, 0.08)


def escape(f, ground):
    """The iron stair from the attic's door: two landings and three flights along the wall."""
    g = frame.Frame(f.m, f.o, f.E)
    v0, v1, thin = -1.0, -0.25, 0.018
    low = ground(*f.at(10.8, -0.6))
    flights = [((6.9, 46.75), (9.0, 44.1)), ((10.4, 44.1), (12.9, 42.1)),
               ((12.9, 42.1), (11.0, low))]  # fmt: skip
    landings = [(4.5, 6.9, 46.75, 0.7), (9.0, 10.4, 44.1, S0), (12.9, 13.8, 42.1, S0)]
    for k, ((s0, z0), (s1, z1)) in enumerate(flights):
        # the lowest flight comes back outside the others
        a, b = (v0, v1) if k < 2 else (v0 - 0.8, v0 - 0.08)
        n = round((z0 - z1) / 0.21)
        for v in (a, b):
            rod(f, (s0, v, z0 - 0.05), (s1, v, z1 - 0.05), 0.05, IRON)
            for up in (0.45, 0.95):
                rod(f, (s0, v, z0 + up), (s1, v, z1 + up), thin, IRON)
            for j in range(5):
                s, z = s0 + (s1 - s0) * j / 4, z0 + (z1 - z0) * j / 4
                g.box((s - thin, s + thin), (v - thin, v + thin), (z, z + 0.95), IRON)
        for j in range(1, n):
            s, z = s0 + (s1 - s0) * j / n, z0 + (z1 - z0) * j / n
            g.box((s - 0.11, s + 0.11), (a, b), (z - 0.03, z), IRON, True)
    for k, (s0, s1, z, back) in enumerate(landings):
        out = v0 if k < 2 else v0 - 0.8
        g.box((s0, s1), (out, back), (z - 0.06, z), IRON, True)
        for up in (0.25, 0.5, 0.75, 1.0):
            rod(f, (s0, out, z + up), (s1, out, z + up), thin, IRON)
            if k != 1:
                e = s0 if k == 0 else s1
                rod(f, (e, out, z + up), (e, back - 0.02, z + up), thin, IRON)
        for s in (s0, (s0 + s1) / 2, s1):
            g.box((s - 0.022, s + 0.022), (out - 0.022, out + 0.022), (z, z + 1.02), IRON)
        for s in (s0 + 0.15, s1 - 0.15):
            if k == 2:
                g.box((s - 0.03, s + 0.03), (out, out + 0.06), (low - 0.2, z), IRON)
            else:  # struts down to the wall
                foot = (s, S0 - (0.44 if k == 0 else 0.0), z - 1.6)
                rod(f, (s, out + 0.05, z - 0.05), foot, 0.025, IRON)


def build(m, p):
    house23(m, p.z)
    house19(m, p.z)
    f, g = frame23(), frame19()
    with m.inferred():  # the bushes of 2023
        for h, places in ((f, ((-0.9, 10.4, 0.36, 1.9), (0.6, 6.0, 0.45, 1.1), (0.6, 5.1, 0.4, 0.8),
                               (0.5, 3.9, 0.45, 0.6), (0.5, 1.8, 0.6, 0.6), (0.4, 0.5, 0.6, 0.65),
                               (0.2, -0.6, 0.6, 0.65))),
                          (g, ((-0.9, 1.6, 1.0, 2.1), (-0.8, 3.4, 0.8, 1.6)))):  # fmt: skip
            for e, n, r, high in places:
                at = h.at(e, n)
                garden.bush(m, at, p.z(*at) - 0.05, r, high)
        garden.bed(m, [f.at(*q) for q in ((-0.6, 0.2), (1.2, 0.2), (1.2, 7.2), (-0.6, 7.2))], p.z)
