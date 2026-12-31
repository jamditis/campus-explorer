"""Three old houses on the edge of the Town Green: 112 Broad Street (Madame Cooke's school, 1836),
53 Park Place (about 1839) and 57 Park Place (about 1937).

Outlines, eaves, ridges and chimneys are the plan's (2023 scan). The fronts are measured on the
photographs of the district's National Register nomination (1977), which show how many windows
there are, the porticoes, the brackets and the gables; the front's width in the scan fixes their
scale. The grey boards of the school were seen in the street in October 2026.
UNVERIFIED: today's other paint, the sides, backs and rear wings, and the plants.
"""

import math

import garden
from greenkit import (
    BLACK,
    BRICK,
    FLAT,
    GLASS,
    IRON,
    SLAT,
    STEP,
    STONE,
    WHITE,
    boards,
    chimney,
    rows,
    steps,
)
from houseparts import (
    balustrade,
    cased,
    gable,
    gabled,
    newel,
    pierced,
    pillar,
    rod,
    shutters,
    wall,
)
from looks import material
from quad import Frame
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from shapes import cdt

COOKE, GREEK, BRICKS = "1289161183", "1289161161", "1289161162"
IDS = {COOKE, GREEK, BRICKS}
BOARDS = material("siding", "#ebe8de")
DOOR = ("wood", "door_33302e", "#33302e")
DARK = ("shingle", "roof_55565a", "#55565a")
SLATE = ("shingle", "roof_5c5b60", "#5c5b60")
SHADE = ("wood", "trim_c9c6bb", "#c9c6bb")
MATS = {"wall": BOARDS, "case": WHITE, "sash": WHITE, "glass": GLASS, "shutter": BLACK,
        "slat": SLAT, "door": DOOR, "stone": STONE, "roof": DARK, "iron": IRON}  # fmt: skip
GREY = {**MATS, "wall": material("siding", "#b3b5b3")}
RED = {**MATS, "wall": BRICK, "shutter": WHITE, "slat": ("wood", "trim_d9d6cc", "#d9d6cc")}

# e runs along the front from the visitor's left, n goes into the house, heights over LOW
HOUSES = {COOKE: ((0.977, 87.019), 85.248, 41.44), GREEK: ((108.12, 126.51), -95.298, 41.23),
          BRICKS: ((107.39, 153.99), -95.066, 41.42)}  # fmt: skip
SIZE = {COOKE: (12.56, 10.6), GREEK: (14.35, 11.0), BRICKS: (19.5, 9.0)}
WINGS = {GREEK: [(6.0, 14.3, 11.0, 20.1, 6.5), (0.6, 6.0, 11.0, 18.6, 4.2)],
         BRICKS: [(0.1, 8.0, 9.0, 21.0, 3.0)]}  # fmt: skip
PORCH = {COOKE: (2.75, 9.8, 2.75), GREEK: (5.4, 8.95, 1.9), BRICKS: (8.7, 10.9, 1.1)}


def frame(key, m=None):
    o, turn, _ = HOUSES[key]
    return Frame(m, o, turn)


def footprint():
    rings = []
    for key, (wide, deep) in SIZE.items():
        f, (a, b, out) = frame(key), PORCH[key]
        rects = [(0, wide, 0, deep), (a, b, -out, 0.1)]
        rects += [(r[0], r[1], r[2] - 0.1, r[3]) for r in WINGS.get(key, ())]
        rings += [f.ring([(p, r), (q, r), (q, s), (p, s)]) for p, q, r, s in rects]
    return unary_union(rings).buffer(0)


def plaza():
    """The walks from the steps to the sidewalk."""
    walks = []
    for key, half, a, b in ((COOKE, 0.9, -4.0, -11.0), (GREEK, 0.8, -3.2, -18.0),
                            (BRICKS, 0.8, -1.6, -13.0)):  # fmt: skip
        f, mid = frame(key), sum(PORCH[key][:2]) / 2
        walks.append(f.ring([(mid - half, b), (mid + half, b), (mid + half, a), (mid - half, a)]))
    return unary_union(walks)


def sides(f, wide, deep, cuts, floors, mats, skip=()):
    """The two sides and the back, which no photograph shows."""
    ring = (((wide, 0), (wide, deep)), ((wide, deep), (0, deep)), ((0, deep), (0, 0)))
    for i, (a, b) in enumerate(ring):
        w = wall(f, a, b, mats)
        n = 3 if w.len < 12 else 4
        at = [w.len * (k + 0.5) / n for k in range(n)]
        rows(w, cuts, [[(s, *h) for s in at] if h and i not in skip else [] for h in floors])
        boards(w, cuts[0], cuts[-1] - 0.05)


def wing(f, rect, low, high, mats, roof, base, reach=4.0):
    """A plain wing behind a house, under a flat roof or a gable that goes `reach` into its roof."""
    a, b, c, d = rect
    top = low + high
    for p, q in (((b, c), (b, d)), ((b, d), (a, d)), ((a, d), (a, c))):
        w = wall(f, p, q, mats)
        n = max(1, round(w.len / 3))
        at = [w.len * (k + 0.5) / n for k in range(n)]
        cuts, floors = [low - 0.4, top], [(0.45, low + 1.3, min(low + 2.7, top - 0.3))]
        if high > 5.5:
            cuts, floors = [low - 0.4, low + 3.6, top], [*floors, (0.45, low + 4.4, low + 5.8)]
        rows(w, cuts, [[(s, *h) for s in at] for h in floors])
    if roof == "flat":
        f.solid(a - 0.15, b + 0.15, c, d + 0.15, top, top + 0.25, WHITE, True)
        f.flats([(a - 0.1, b + 0.1, c, d + 0.1)], top + 0.26, FLAT)
    else:
        gabled(f, (a, b, c - reach, d), 0.25, top, base, SLATE, WHITE, "n", 0.18)
        gable(f, (b, d), (a, d), top, base, mats)


def cooke(m, ground):
    """112 Broad Street: five bays of white boards, knee windows between paired brackets under wide
    eaves, a gable in the front of the truncated roof, and a portico of four columns."""
    f, low = frame(COOKE, m), HOUSES[COOKE][2]
    wide, deep = SIZE[COOKE]
    z = lambda h: low + h  # noqa: E731
    mid = wide / 2
    bays = (2.0, 4.15, mid, wide - 4.15, wide - 2.0)
    w = wall(f, (0, 0), (wide, 0), GREY)
    lower = [(s, 0.44, z(1.75), z(3.45)) for s in bays if s != mid]
    door = (mid, 1.02, z(1.12), z(3.75))
    cut = [(s - h, s + h, a, b) for s, h, a, b in [*lower, door]]
    pierced(w, z(-0.4), z(4.1), cut)
    for h in lower:
        cased(w, (h[0] - h[1], h[0] + h[1], *h[2:]), (3, 4), wide=0.13)
    doorway(w, door)
    rows(w, [z(4.1), z(7.0), z(8.7)], [[(s, 0.44, z(4.9), z(6.4)) for s in bays],
                                    [(s, 0.42, z(7.42), z(8.18)) for s in bays]])  # fmt: skip
    for s in bays:  # the small entablatures over the windows of the second floor
        w.slab(s - 0.6, s + 0.6, z(6.5), z(6.68), 0.09, "case")
        w.slab(s - 0.66, s + 0.66, z(6.68), z(6.75), 0.15, "case")
    boards(w, z(-0.4), z(8.5))
    with m.inferred():
        sides(f, wide, deep, [z(-0.4), z(4.1), z(7.0), z(8.7)],
              [(0.44, z(1.75), z(3.45)), (0.44, z(4.9), z(6.4)), (0.42, z(7.42), z(8.18))],
              GREY)  # fmt: skip
    eaves(f, wide, deep, z(8.5), z(8.75), 0.9)
    spots = [0.75, *((bays[k] + bays[k + 1]) / 2 for k in range(4)), wide - 0.75]
    for s in spots:
        for t in (s - 0.17, s + 0.17):
            bracket(f, t, z(8.5))
    truncated(f, wide, deep, 0.9, z(8.75), 3.85, z(11.45))
    front_gable(f, mid, z)
    chimney(f, mid, 6.4, z(10.8), z(13.35), (0.55, 0.45))
    portico(f, z, ground)
    front_yard(f, ground)
    with m.inferred():
        for e, n, r, h in ((1.1, -1.2, 0.75, 1.9), (2.0, -2.1, 0.6, 1.3),
                           (wide - 1.1, -1.2, 0.8, 2.0),
                           (wide - 2.0, -2.2, 0.65, 1.4), (0.2, -2.4, 0.5, 0.9),
                           (wide - 0.1, -2.5, 0.5, 1.0)):  # fmt: skip
            p = f.at(e, n)
            garden.bush(m, p, ground(*p) - 0.05, r, h)


def doorway(w, door, light=True):
    """A dark door between narrow sidelights, a transom over all, in white boards."""
    mid, half, z0, z1 = door
    back = -0.14
    w.flat(mid - half, mid + half, z0, z1, "case", back)
    for s, turn in ((mid - half, 1), (mid + half, -1)):
        side = [w.at(s, z0), w.at(s, z0, back), w.at(s, z1, back), w.at(s, z1)]
        w.m.poly(side[::turn], WHITE)
    w.flat(mid - 0.46, mid + 0.46, z0 + 0.02, z0 + 2.1, "door", back + 0.03)
    for s in (mid - 0.22, mid + 0.22):
        for a, b in ((0.2, 0.9), (1.05, 1.95)):
            w.slab(s - 0.16, s + 0.16, z0 + a, z0 + b, back + 0.05, "door", back=back + 0.03)
    if light:
        for s in (mid - 0.76, mid + 0.76):
            w.flat(s - 0.1, s + 0.1, z0 + 0.35, z0 + 2.05, "glass", back + 0.03)
            for k in range(1, 5):
                y = z0 + 0.35 + 0.34 * k
                w.flat(s - 0.1, s + 0.1, y - 0.015, y + 0.015, "case", back + 0.04)
    w.flat(mid - half + 0.12, mid + half - 0.12, z1 - 0.38, z1 - 0.12, "glass", back + 0.03)
    for k in range(1, 6):
        s = mid - half + 0.12 + (2 * half - 0.24) * k / 6
        w.flat(s - 0.015, s + 0.015, z1 - 0.38, z1 - 0.12, "case", back + 0.04)
    for s in (mid - half - 0.09, mid + half + 0.09):
        w.slab(s - 0.09, s + 0.09, z0, z1, 0.06, "case")
    w.slab(mid - half - 0.22, mid + half + 0.22, z1, z1 + 0.16, 0.1, "case")


def eaves(f, wide, deep, z0, z1, out):
    f.solid(-out, wide + out, -out, deep + out, z0, z1, WHITE, True)


def bracket(f, e, top):
    """A scrolled bracket under the eaves, at right angles to the front."""
    shape = [(0.0, top - 0.72), (-0.12, top - 0.7), (-0.2, top - 0.42), (-0.62, top - 0.16),
             (-0.66, top), (0.0, top)]  # fmt: skip
    a, b = e - 0.06, e + 0.06
    f.face([(a, n, h) for n, h in shape], WHITE, (-1, 0, 0))
    f.face([(b, n, h) for n, h in shape], WHITE, (1, 0, 0))
    for (n0, h0), (n1, h1) in zip(shape[:-2], shape[1:-1], strict=True):
        f.face([(a, n0, h0), (b, n0, h0), (b, n1, h1), (a, n1, h1)], WHITE, (0, -1, -0.5))


def truncated(f, wide, deep, out, z0, inset, z1):
    """Four slopes up to a flat top with a small cornice."""
    low = [(-out, -out), (wide + out, -out), (wide + out, deep + out), (-out, deep + out)]
    i = inset - out
    up = [(i, i), (wide - i, i), (wide - i, deep - i), (i, deep - i)]
    for k, way in enumerate(((0, -1, 1), (1, 0, 1), (0, 1, 1), (-1, 0, 1))):
        j = (k + 1) % 4
        f.face([(*low[k], z0), (*low[j], z0), (*up[j], z1), (*up[k], z1)], DARK, way)
    f.solid(i - 0.12, wide - i + 0.12, i - 0.12, deep - i + 0.12, z1 - 0.1, z1 + 0.1, WHITE, True)
    f.flats([(i - 0.08, wide - i + 0.08, i - 0.08, deep - i + 0.08)], z1 + 0.11, FLAT)


def front_gable(f, mid, z):
    """The gable on the cornice with one window, its roof running back into the slope."""
    half, foot, peak, n = 2.55, z(8.75), z(11.4), -0.12
    hole = (half - 0.4, half + 0.4, z(8.98), z(10.3))
    w = gable(f, (mid - half, n), (mid + half, n), foot, peak, GREY, hole=hole)
    cased(w, hole, (3, 4), wide=0.12)
    over, back = 0.3, 3.4
    for way in (-1, 1):
        a = (mid + way * (half + 0.3), foot - 0.28)
        f.face([(*a[:1], n - over, a[1]), (mid, n - over, peak + 0.05), (mid, back, peak + 0.05),
                (a[0], back, a[1])], DARK, (way, 0, 1))  # fmt: skip
        f.face([(a[0], n - over, a[1] - 0.2), (mid, n - over, peak - 0.17),
                (mid, n - over, peak + 0.05), (a[0], n - over, a[1])], WHITE,
               (0, -1, 0))  # fmt: skip
        f.face([(a[0], n - over, a[1] - 0.2), (mid, n - over, peak - 0.17), (mid, n, peak - 0.17),
                (a[0], n, a[1] - 0.2)], WHITE, (-way, 0, -1))  # fmt: skip


def portico(f, z, ground):
    a, b, out = PORCH[COOKE]
    f.solid(a, b, -out, 0.02, z(-0.4), z(1.0), STEP)
    f.solid(a - 0.05, b + 0.05, -out - 0.05, 0.02, z(1.0), z(1.1), STONE, True)
    row, mid = -out + 0.35, (a + b) / 2
    spots = (a + 0.35, mid - 1.25, mid + 1.25, b - 0.35)
    for e in spots:
        pillar(f, (e, row), 0.15, z(1.1), z(4.0), WHITE)
    for e in (spots[0], spots[-1]):
        f.solid(e - 0.15, e + 0.15, -0.12, 0.02, z(1.1), z(4.0), WHITE)
    f.solid(a + 0.12, b - 0.12, -out + 0.12, 0.01, z(4.0), z(4.42), WHITE, True)
    f.solid(a - 0.1, b + 0.1, -out - 0.1, 0.01, z(4.42), z(4.55), WHITE, True)
    f.solid(a - 0.2, b + 0.2, -out - 0.2, 0.01, z(4.55), z(4.68), WHITE, True)
    f.flats([(a - 0.15, b + 0.15, -out - 0.15, 0.0)], z(4.69), FLAT)
    posts = [a + 0.2, a + 0.2 + (b - a - 0.4) / 3, b - 0.2 - (b - a - 0.4) / 3, b - 0.2]
    n = -out + 0.2
    for e in posts:
        f.solid(e - 0.1, e + 0.1, n - 0.1, n + 0.1, z(4.68), z(5.45), WHITE)
        f.solid(e - 0.14, e + 0.14, n - 0.14, n + 0.14, z(5.45), z(5.52), WHITE, True)
    for p, q in zip(posts, posts[1:], strict=False):
        balustrade(f, (p + 0.1, n), (q - 0.1, n), z(4.68), z(4.68), WHITE, WHITE, 0.16, 0.7)
    for e in (posts[0], posts[-1]):
        balustrade(f, (e, n + 0.1), (e, -0.02), z(4.68), z(4.68), WHITE, WHITE, 0.16, 0.7)
    half = 1.35
    foot, base = steps(f, mid, half, out, z(1.1), ground, 7)
    for e in (spots[0], spots[1]), (spots[2], spots[3]):
        balustrade(f, (e[0] + 0.15, row), (e[1] - 0.15, row), z(1.1), z(1.1), IRON, IRON, 0.13)
    for e in (mid - half + 0.05, mid + half - 0.05):
        rod(f, (e, -out + 0.1, z(1.98)), (e, foot + 0.2, base + 0.9), 0.02, IRON)
        for n0, h0, h1 in ((-out + 0.1, z(1.0), z(1.98)), (foot + 0.2, base - 0.1, base + 0.9)):
            f.solid(e - 0.02, e + 0.02, n0 - 0.02, n0 + 0.02, h0, h1, IRON)


def front_yard(f, ground):
    """A white picket fence along the sidewalk, open at the walk, and a black sign on two posts in
    the garden, both as seen in October 2026; the words on it were not read."""
    height = lambda s, n: ground(*f.at(s, n))  # noqa: E731
    a, b, _ = PORCH[COOKE]
    mid, n = (a + b) / 2, -9.6
    with f.m.inferred():
        for lo, hi in ((-2.5, mid - 1.0), (mid + 1.0, SIZE[COOKE][0] + 2.5)):
            count = round((hi - lo) / 2.0)
            for k in range(count):
                p, q = lo + (hi - lo) * k / count, lo + (hi - lo) * (k + 1) / count
                z = height((p + q) / 2, n)
                f.solid(p - 0.05, p + 0.05, n - 0.05, n + 0.05, z - 0.2, z + 1.05, WHITE)
                for low in (0.22, 0.72):
                    f.solid(p, q, n + 0.01, n + 0.05, z + low, z + low + 0.08, WHITE)
                for i in range(1, 13):
                    t = p + (q - p) * i / 13
                    f.solid(t - 0.035, t + 0.035, n - 0.02, n + 0.01, z + 0.08, z + 0.95, WHITE)
        s, n = mid - 3.2, -7.4
        z = height(s, n)
        for e in (s - 0.7, s + 0.7):
            f.solid(e - 0.05, e + 0.05, n - 0.05, n + 0.05, z - 0.2, z + 1.75, IRON)
        f.solid(s - 0.65, s + 0.65, n - 0.03, n + 0.03, z + 0.75, z + 1.6, IRON, True)


def greek(m, ground):
    """53 Park Place: five bays, dark shutters, a round gable with two windows in the middle of the
    roof and a small portico under a bowed roof."""
    f, low = frame(GREEK, m), HOUSES[GREEK][2]
    wide, deep = SIZE[GREEK]
    z = lambda h: low + h  # noqa: E731
    mid = wide / 2
    bays = (1.6, 4.0, wide - 4.0, wide - 1.6)
    w = wall(f, (0, 0), (wide, 0), MATS)
    lower = [(s - 0.45, s + 0.45, z(1.25), z(3.0)) for s in bays]
    door = (mid - 0.95, mid + 0.95, z(0.75), z(3.2))
    pierced(w, z(-0.4), z(3.9), [*lower, door])
    for h in lower:
        cased(w, h, (1, 2), wide=0.1)
        shutters(w, h, 0.42, 0.1)
    doorway(w, (mid, 0.95, z(0.75), z(3.2)))
    rows(w, [z(3.9), z(7.8)], [[*((s, 0.45, z(4.65), z(6.25)) for s in bays),
                              (mid, 0.38, z(4.65), z(6.25))]], shut=True, panes=(1, 2))  # fmt: skip
    boards(w, z(-0.4), z(7.5))
    w.slab(0, wide, z(7.4), z(7.75), 0.06, "case")
    peak, slope = z(10.85), 0.5
    with m.inferred():
        sides(f, wide, deep, [z(-0.4), z(3.9), z(7.8)],
              [(0.45, z(1.25), z(3.0)), (0.45, z(4.65), z(6.25))], MATS, (1,))  # fmt: skip
        for a, b in (((wide, 0), (wide, deep)), ((0, deep), (0, 0))):
            hole = (deep / 2 - 0.4, deep / 2 + 0.4, z(8.2), z(9.6))
            cased(gable(f, a, b, z(7.8), peak - 0.1, MATS, hole=hole), hole, (1, 2), wide=0.1)
    gabled(f, (0, wide, 0, deep), 0.35, z(7.9), peak, DARK, WHITE, "e", 0.2, 0.3)
    bow(f, mid, z, slope)
    for e in (0.75, wide - 0.75):
        chimney(f, e, 3.75 if e > mid else 8.3, z(8.8), z(12.55), (0.35, 0.6))
    canopy(f, z, ground)
    with m.inferred():
        for r in WINGS[GREEK]:
            wing(f, r[:4], low, r[4], MATS, "flat", 0)
        for e, r, h in ((0.9, 0.5, 0.9), (2.6, 0.6, 1.1), (4.3, 0.5, 0.9), (10.1, 0.55, 1.0),
                        (11.9, 0.6, 1.1), (13.6, 0.5, 0.9)):  # fmt: skip
            p = f.at(e, -0.95)
            garden.bush(m, p, ground(*p) - 0.05, r, h)


def bow(f, mid, z, slope):
    """The round gable: a segment of a circle as wide as three bays, white, its barrel running back
    to the slope behind it."""
    half, rise, foot = 3.4, 2.45, z(7.95)
    r = (half * half + rise * rise) / (2 * rise)
    turn = math.asin(half / r)
    arc = [(mid + r * math.sin(turn * (2 * k / 14 - 1)),
            foot + rise - r + r * math.cos(turn * (2 * k / 14 - 1))) for k in range(15)
           ]  # fmt: skip
    n = -0.1
    w = wall(f, (mid - half, n), (mid + half, n), MATS)
    shape = Polygon([(e - mid + half, h) for e, h in arc])
    holes = [(half + s - 0.32, half + s + 0.32, z(8.35), z(9.65)) for s in (-0.62, 0.62)]
    for h in holes:
        shape = shape.difference(box(h[0], h[2], h[1], h[3]))
    for t in cdt(shape):
        f.m.poly([w.at(*p) for p in t], WHITE)
    for h in holes:
        cased(w, h, (1, 2), wide=0.09)
    back = lambda h: (h - z(7.9)) / slope + 0.35  # noqa: E731
    for (e0, h0), (e1, h1) in zip(arc, arc[1:], strict=False):
        way = ((e0 + e1) / 2 - mid, 0, 1.5)
        for lift, front, mat, turn_ in ((0.14, n - 0.3, DARK, 1), (-0.02, n - 0.3, WHITE, -1)):
            end = [max(back(h) + 0.1, 0.1) if turn_ > 0 else n + 0.01 for h in (h0, h1)]
            f.face([(e0, front, h0 + lift), (e1, front, h1 + lift), (e1, end[1], h1 + lift),
                    (e0, end[0], h0 + lift)], mat, [turn_ * c for c in way])  # fmt: skip
        f.face([(e0, n - 0.3, h0 - 0.02), (e1, n - 0.3, h1 - 0.02), (e1, n - 0.3, h1 + 0.14),
                (e0, n - 0.3, h0 + 0.14)], WHITE, (0, -1, 0))  # fmt: skip


def canopy(f, z, ground):
    """53 Park Place's portico: two pairs of slim columns, a beam, a bowed roof."""
    a, b, out = PORCH[GREEK]
    mid, half = (a + b) / 2, (b - a) / 2
    f.solid(a, b, -out, 0.02, z(-0.4), z(0.73), STEP)
    f.solid(a - 0.04, b + 0.04, -out - 0.04, 0.02, z(0.65), z(0.74), STONE, True)
    for e in (a + 0.25, a + 0.62, b - 0.62, b - 0.25):
        pillar(f, (e, -out + 0.25), 0.1, z(0.74), z(3.3), WHITE)
    for e in (a + 0.25, b - 0.25):
        f.solid(e - 0.1, e + 0.1, -0.08, 0.02, z(0.74), z(3.3), WHITE)
        f.solid(e - 0.12, e + 0.12, -out + 0.1, 0.01, z(3.3), z(3.62), WHITE, True)
    f.solid(a + 0.08, b - 0.08, -out + 0.08, -out + 0.42, z(3.3), z(3.62), WHITE, True)
    half, rise = half + 0.12, 0.78
    r = (half * half + rise * rise) / (2 * rise)
    t = math.asin(half / r)
    arc = [(mid + r * math.sin(t * (2 * k / 10 - 1)),
            z(3.72) + rise - r + r * math.cos(t * (2 * k / 10 - 1))) for k in range(11)
           ]  # fmt: skip
    n = -out - 0.12
    f.face([(a - 0.12, n, z(3.6)), (b + 0.12, n, z(3.6)), *((e, n, h) for e, h in arc[::-1])],
           WHITE, (0, -1, 0))  # fmt: skip
    inner = [(mid + (e - mid) * 0.82, z(3.62) + (h - z(3.72)) * 0.86) for e, h in arc]
    f.solid(a - 0.12, b + 0.12, n, 0.01, z(3.6), z(3.72), WHITE, True)
    f.face([(e, n - 0.01, h + 0.06) for e, h in inner[::-1]], SHADE, (0, -1, 0))
    for (e0, h0), (e1, h1) in zip(arc, arc[1:], strict=False):
        f.face([(e0, n, h0), (e1, n, h1), (e1, 0, h1), (e0, 0, h0)], FLAT,
               ((e0 + e1) / 2 - mid, 0, 1.5))  # fmt: skip
    foot, base = steps(f, mid, 1.2, out, z(0.74), ground, 4)
    for e in (mid - 1.15, mid + 1.15):
        rod(f, (e, -out + 0.1, z(1.6)), (e, foot + 0.15, base + 0.88), 0.02, IRON)
        newel(f, (e, foot + 0.15), base - 0.1, 0.95, IRON, 0.025)


def bricks(m, ground):
    """57 Park Place: a long house of brick and slate, white shutters, the door in the middle under
    a small pediment, a lower window at the south end."""
    f, low = frame(BRICKS, m), HOUSES[BRICKS][2]
    wide, deep = SIZE[BRICKS]
    z = lambda h: low + h  # noqa: E731
    mid = sum(PORCH[BRICKS][:2]) / 2
    w = wall(f, (0, 0), (wide, 0), RED)
    upper = (2.6, 4.9, 7.3, mid, 12.4, 14.8, 17.1)
    lower = [(s - 0.5, s + 0.5, z(0.95), z(2.45)) for s in (4.9, 7.3, 12.4, 14.8)]
    small = [(s - 0.36, s + 0.36, z(2.2), z(3.25)) for s in (1.2, wide - 1.2)]
    door = (mid - 0.55, mid + 0.55, z(0.32), z(2.55))
    pierced(w, z(-0.4), z(3.5), [*lower, *small, door])
    for h in [*lower, *small]:
        cased(w, h, (4, 4) if h in lower else (3, 4), wide=0.07)
        shutters(w, h, 0.4, 0.08)
    rows(w, [z(3.5), z(5.35)], [[(s, 0.42, z(3.75), z(5.05)) for s in upper]],
         shut=True, panes=(3, 4))  # fmt: skip
    entrance(w, mid, z)
    w.slab(0, wide, z(-0.4), z(0.3), 0.05, "stone")
    w.slab(0, wide, z(5.2), z(5.4), 0.1, "case")
    for s in (15.95, 6.1):
        w.slab(s - 0.05, s + 0.05, z(0.2), z(5.3), 0.1, "case")
    peak = z(5.45 + 0.71 * deep / 2)
    with m.inferred():
        sides(f, wide, deep, [z(-0.4), z(2.6), z(5.35)],
              [(0.45, z(0.95), z(2.4)), (0.42, z(3.75), z(5.05))], RED)  # fmt: skip
        for a, b in (((wide, 0), (wide, deep)), ((0, deep), (0, 0))):
            hole = (deep / 2 - 0.35, deep / 2 + 0.35, z(6.0), z(7.1))
            cased(gable(f, a, b, z(5.35), peak - 0.1, RED, hole=hole), hole, (2, 2), wide=0.08)
        r = WINGS[BRICKS][0]
        wing(f, r[:4], low, r[4], RED, "gable", low + 5.7, 0.0)
    gabled(f, (0, wide, 0, deep), 0.3, z(5.45), peak, SLATE, WHITE, "e", 0.18, 0.2)
    for e in (0.8, wide - 0.8):
        chimney(f, e, deep / 2, peak - 0.8, z(9.7), (0.35, 0.55))
    a, b, out = PORCH[BRICKS]
    f.solid(a, b, -out, 0.02, z(-0.4), z(0.3), STONE)
    steps(f, mid, (b - a) / 2, out, z(0.3), ground, 2, mat=STONE)
    with m.inferred():
        for e, r, h in ((1.0, 0.8, 1.6), (2.7, 0.7, 1.2), (6.0, 0.55, 1.0), (13.7, 0.6, 1.0),
                        (16.4, 0.9, 1.5), (18.3, 1.0, 1.9)):  # fmt: skip
            p = f.at(e, -1.15)
            garden.bush(m, p, ground(*p) - 0.05, r, h)


def entrance(w, mid, z):
    """A panelled door between pilasters under a pediment."""
    foot, head, back = z(0.32), z(2.55), -0.16
    w.flat(mid - 0.55, mid + 0.55, foot, head, "door", back)
    for s in (mid - 0.25, mid + 0.25):
        for a, b in ((0.2, 0.9), (1.05, 1.75), (1.85, 2.1)):
            w.slab(s - 0.17, s + 0.17, foot + a, foot + b, back + 0.03, "door", back=back)
    for s, turn in ((mid - 0.55, 1), (mid + 0.55, -1)):
        side = [w.at(s, foot), w.at(s, foot, back), w.at(s, head, back), w.at(s, head)]
        w.m.poly(side[::turn], WHITE)
    w.m.poly([w.at(mid - 0.55, head, back), w.at(mid + 0.55, head, back), w.at(mid + 0.55, head),
              w.at(mid - 0.55, head)], WHITE)  # fmt: skip
    for s in (mid - 0.7, mid + 0.7):
        w.slab(s - 0.13, s + 0.13, foot, head, 0.12, "case")
    w.slab(mid - 0.9, mid + 0.9, head, head + 0.25, 0.14, "case")
    w.slab(mid - 1.0, mid + 1.0, head + 0.25, head + 0.33, 0.24, "case")
    a, b, c = (mid - 1.0, head + 0.33), (mid + 1.0, head + 0.33), (mid, head + 0.92)
    w.m.poly([w.at(*p, 0.2) for p in (a, b, c)], WHITE)
    for p, q in ((b, c), (c, a)):
        w.m.poly([w.at(*p, 0.24), w.at(*p, 0.0), w.at(*q, 0.0), w.at(*q, 0.24)], WHITE)


def build(m, p):
    cooke(m, p.z)
    greek(m, p.z)
    bricks(m, p.z)
