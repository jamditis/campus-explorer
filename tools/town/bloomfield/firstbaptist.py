"""First Baptist Church (1912) at the corner of Washington and Franklin Streets: two gables turned
to the two streets, the tower between them, a low bay with a red door on each side of the tower, a
porch and a stair turret at the far end of each gable, and the parish house behind.

Places, roofs and heights are from the 2023 scan and the 2020 aerial: each gable stands 20 degrees
askew to the parish house, a light well runs along the foot of the south one. Openings, stone,
colours, the board and the planting are as seen by eye from the street in October 2026; the NJDEP
survey records granite in random-course ashlar. The chimney stands where the scan has a hole and the
aerial a shadow. UNVERIFIED: the sizes of the openings, the side to the car park, the places of the
plants, how high the bays' doors stand.
"""

import math
import random

import garden
import kerbside
import letters
import strips
from forms import turned
from openings import Face, arch, bar, pane, pointed, slope
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapes import cdt

LOW = 38.68
O, E, N = (79.01, -389.77), (0.75503, -0.6557), (0.6557, 0.75503)  # noqa: E741
AXIS = 13.3  # the line on which the two halves of the church mirror each other
STONE = ("square_block", "wall_c3bbad", "#c3bbad")
GREY = ("square_block", "wall_aca8a2", "#aca8a2")  # turrets and parish house
ROUGH = {  # blocks of other tones, by wall
    "wall": ("cdc7ba", "b5ac9d", "9c958c", "bdb09a"),
    "grey": ("bbb7b0", "9a9690", "87837e", "aba08f"),
}
TRIM = ("plaster", "trim_d2c8b6", "#d2c8b6")
BUFF = ("plaster", "trim_d8c7a4", "#d8c7a4")
PLASTER = ("plaster", "wall_e4dccb", "#e4dccb")
WHITE = ("wood", "trim_eceae3", "#eceae3")
GLASS = ("glass", "window_blue", "#5c7390")
PLAIN = ("glass", "window", "#2b3640")
RED = ("wood", "door_7a2428", "#7a2428")
DULL = ("wood", "trim_84504b", "#84504b")
LOUVRE = ("metal", "louvre", "#a9aaa8")
IRON = ("metal", "trim_1c1d1f", "#1c1d1f")
BRICK = ("brick", "wall_96604e", "#96604e")
ROOF = ("shingle", "roof_7b7d80", "#7b7d80")
FLAT = ("roof", "roof_b4b2ab", "#b4b2ab")
STEP = ("concrete", "trim_c4beb2", "#c4beb2")
INK = ("plaster", "trim_ece7da", "#ece7da")
MATS = {"wall": STONE, "grey": GREY, "trim": TRIM, "buff": BUFF, "plaster": PLASTER, "frame": WHITE,
        "glass": GLASS, "plain": PLAIN, "red": RED, "dull": DULL, "louvre": LOUVRE, "iron": IRON,
        "brick": BRICK, "step": STEP, "ink": INK}  # fmt: skip
FLOOR, BASE = 1.2, -0.9  # of the porches; the foot of all walls
PEAK, HALF, TILT = (36.5, 2.8), 7.6, 0.364  # the south gable: its middle, half its width, its turn
CROSS, RIDGE, PITCH = (33.0, AXIS), 12.45, 0.6
PORCH = ((23.9, 0.7), (29.3, 0.15))
BAY = [(41.5, 5.0), (43.6, 4.6), (46.9, 7.6), (46.9, 10.6)]
TURRET, WIDE = (22.1, 2.6), 2.15
TOWER = (42.1, 49.6, 10.3, 17.7)
DECK, CROWN = 17.6, 19.3
END = (0.0, 8.0, 0.0, 26.4)  # the parish house: its end block, the long part
LONG = (8.0, 24.2, 2.4, 23.7)
SLIM = (8.0, 10.7, 1.3)  # the narrow bay beside the end block
WELL = 1.1

YELLOW = ("plaster", "trim_b9b04a", "#b9b04a")


def at(e, n):
    return (O[0] + E[0] * e + N[0] * n, O[1] + E[1] * e + N[1] * n)


def z(h):
    return LOW + h


def rect(e0, e1, n0, n1):
    return [at(e0, n0), at(e1, n0), at(e1, n1), at(e0, n1)]


def flip(q):
    return (q[0], 2 * AXIS - q[1])


def face(m, a, b, north=False):
    """A wall of the south half from a to b, or its mirror image in the north half."""
    return Face(m, at(*flip(b)), at(*flip(a)), MATS) if north else Face(m, at(*a), at(*b), MATS)


def gable_ends():
    """The two ends of the south gable's wall and the unit vector out of it."""
    u = (math.cos(TILT), math.sin(TILT))
    a, b = ((PEAK[0] + u[0] * d, PEAK[1] + u[1] * d) for d in (-HALF, HALF))
    return a, b, (u[1], -u[0])


def footprint():
    a, b, out = gable_ends()
    half = [a, b, (47.5, 9.0), CROSS, (24.0, AXIS), (24.0, 3.0)]
    well = [a, *((q[0] + out[0] * WELL, q[1] + out[1] * WELL) for q in (a, (41.3, 4.7))),
            (41.3, 4.7)]  # fmt: skip
    porch = [*PORCH, (29.3, 6.5), (23.9, 6.5)]
    bay = [*BAY, (41.5, 10.6)]
    parts = [Polygon([at(*q) for q in well])]
    for north in (False, True):
        parts += [Polygon([at(*(flip(q) if north else q)) for q in ring])
                  for ring in (half, porch, bay)]  # fmt: skip
        c = flip(TURRET) if north else TURRET
        parts.append(Point(at(*c)).buffer(WIDE, 8))
    e0, e1, n0, n1 = TOWER
    parts += [Polygon(rect(*r)) for r in (TOWER, END, LONG, (*SLIM[:2], SLIM[2], 3.0),
                                          (e0 - 1, e0 + 1, n0, n1))]  # fmt: skip
    return unary_union([q.buffer(0) for q in parts]).buffer(0.02)


def blocks(w, outline, holes, mat="wall", share=0.4):
    """Large rough stones of other greys and buff in the courses of a wall."""
    row, dice = 0.2032, random.Random(round((w.a[0] - w.a[1]) * 10))
    area = Polygon(outline).difference(unary_union([Polygon(h) for h in holes])).buffer(-0.04)
    if area.is_empty:
        return
    x0, low, x1, high = area.bounds
    tones = [("concrete", f"trim_{c}", "#" + c) for c in ROUGH[mat]]
    for _ in range(round(area.area * share)):
        wide, tall = dice.choice(((0.5, 2), (0.7, 2), (0.95, 2), (0.6, 1), (0.85, 3), (0.55, 3)))
        if wide > x1 - x0:
            continue
        s = dice.uniform(x0, x1 - wide)
        foot = 0.095 + row * math.ceil(dice.uniform(low, high) / row)
        q = pane(s + wide / 2, wide / 2, foot, foot + row * tall - 0.012)
        if area.contains(Polygon(q)):
            w.m.poly([w.at(x, h, 0.015) for x, h in q], dice.choice(tones))


def wall(w, top, holes=(), mat="wall", depth=0.3, share=0.4, glass="glass", low=BASE):
    """A wall up to `top`: a height or the points of its upper edge from right to left."""
    edge = [(w.len, z(top)), (0, z(top))] if isinstance(top, int | float) else top
    outline = [(0, z(low)), (w.len, z(low)), *edge]
    w.skin(outline, holes, mat, depth, glass)
    if share and mat in ROUGH:
        blocks(w, outline, holes, mat, share)


def teeth(w, h, count, high=0.75, share=0.5, mat="wall", back=0.35):
    """Battlements on a wall."""
    one = w.len / count
    for k in range(count):
        s = one * (k + 0.5)
        a, b = s - one * share / 2, s + one * share / 2
        w.slab(a, b, z(h), z(h + high), 0.0, mat, back=-back, under=False)
        w.flat(a, b, z(h), z(h + high), mat, 0.0)
        w.m.poly([w.at(b, z(h), -back), w.at(a, z(h), -back), w.at(a, z(h + high), -back),
                  w.at(b, z(h + high), -back)], w.mats[mat])  # fmt: skip


def rim(m, ring, h, deck, mat):
    """The back of a parapet, its flat top and the roof behind it; `ring` in plan metres."""
    outer = Polygon(ring)
    inner = outer.buffer(-0.35, join_style="mitre")
    for t in cdt(outer.difference(inner)):
        m.poly([(*q, z(h)) for q in t], TRIM)
    for t in cdt(inner):
        m.poly([(*q, z(deck)) for q in t], FLAT)
    q = list(inner.exterior.coords)
    q = q if inner.exterior.is_ccw else q[::-1]
    for a, b in zip(q, q[1:], strict=False):
        m.poly([(*b, z(deck)), (*a, z(deck)), (*a, z(h)), (*b, z(h))], MATS[mat])


def slim(w, s, half, foot, head):
    """A slim window with a round head and pale frames."""
    hole = arch(s, half, z(foot), z(head), 6)
    rows = [[(s - half, z(foot + 0.6 * k)), (s + half, z(foot + 0.6 * k))]
            for k in range(1, round((head - foot) / 0.6))]  # fmt: skip
    w.bars(hole, rows, 0.035, "frame", 0.25, 0.07)
    w.surround(hole, 0.16, 0.04, "trim", z(foot))
    w.slab(s - half - 0.18, s + half + 0.18, z(foot - 0.18), z(foot), 0.09, "trim")
    return hole


def great(w, s):
    """Five tall lights with small pointed heads, one cross bar low down, under a low point."""
    half, foot, spring, top = 2.35, z(1.95), z(5.35), z(7.95)
    hole = pointed(s, half, foot, spring, top, 8)
    one = 2 * half / 5
    posts = [[(s - half + one * k, foot), (s - half + one * k, top)] for k in range(1, 5)]
    posts.append([(s - half, z(3.1)), (s + half, z(3.1))])
    heads = []
    for k in range(5):
        c, h = s - half + one * (k + 0.5), z((5.2, 6.15, 6.6, 6.15, 5.2)[k])
        heads.append([(c - one / 2, h), (c - one * 0.3, h + 0.36), (c, h + 0.62),
                      (c + one * 0.3, h + 0.36), (c + one / 2, h)])  # fmt: skip
    w.bars(hole, posts, 0.15, "trim", 0.32, 0.12)
    w.bars(hole, heads, 0.09, "trim", 0.32, 0.0)
    lead = [[(s - half, z(2.5 + 0.55 * k)), (s + half, z(2.5 + 0.55 * k))] for k in range(10)]
    w.bars(hole, lead, 0.025, "iron", 0.34, 0.0)
    w.surround(hole, 0.42, 0.06, "trim", foot)
    w.slab(s - half - 0.45, s + half + 0.45, foot - 0.25, foot, 0.12, "trim")
    return hole


def gable(m, north):
    """A gable wall that stands over the roof as a parapet, with a flat cap; on Washington Street
    the light well at its foot, its four windows and a rail."""
    a, b, _ = gable_ends()
    w = face(m, a, b, north)
    s = w.len / 2
    holes = [great(w, s), *(slim(w, s + d, 0.42, 2.6, 6.0) for d in (-4.1, 4.1))]
    cellar = [pane(s + d, 0.42, z(-0.05), z(0.72)) for d in (-4.6, -1.6, 1.6, 4.6)]
    for h in cellar:
        c, _ = h[0]
        w.bars(h, [[(c + 0.14 * k, z(-1)), (c + 0.14 * k, z(1))] for k in range(1, 6)], 0.03,
               "iron", 0.12, 0.04)  # fmt: skip
    up = lambda x: RIDGE + 0.55 - abs(x - s) * PITCH  # noqa: E731
    edge = [(w.len, z(up(w.len))), (s, z(up(s))), (0, z(up(0)))]
    wall(w, edge, [*holes, *cellar], low=-1.5 if not north else BASE)
    w.raised(LineString(edge).buffer(0.13, join_style="mitre", cap_style="flat"), "trim", 0.12,
             -0.45)  # fmt: skip
    m.poly([w.at(x, h, -0.44) for x, h in [(w.len, z(6.5)), *edge, (0, z(6.5))][::-1]], STONE)
    w.slab(0, w.len, z(1.0), z(1.14), 0.14, "trim")
    m.poly([w.at(0, z(1.14), 0.14), w.at(w.len, z(1.14), 0.14), w.at(w.len, z(1.32)),
            w.at(0, z(1.32))], TRIM)  # fmt: skip
    u = (math.cos(TILT) * HALF, math.sin(TILT) * HALF)  # the walls at its two sides
    eave = z(RIDGE - HALF * PITCH)
    c, d = (CROSS[0] - u[0], CROSS[1] - u[1]), (CROSS[0] + u[0], CROSS[1] + u[1])
    for side in (face(m, c, a, north), face(m, b, d, north)):
        side.flat(0, side.len, z(BASE), eave, "wall")
    if north:
        return
    end = w.len - 2.4  # the well stops before the bay with the red door
    floor = [w.at(0, z(-1.4)), w.at(0, z(-1.4), WELL), w.at(end, z(-1.4), WELL), w.at(end, z(-1.4))]
    m.poly(floor, STEP)
    outer = [w.at(end, 0, WELL)[:2], w.at(0, 0, WELL)[:2]]
    Face(m, *outer, MATS).flat(0, end, z(-1.4), z(-0.18), "step")
    for x, way in ((0, 1), (end, -1)):
        q = [w.at(x, z(-1.4), WELL), w.at(x, z(-1.4)), w.at(x, z(-0.18)), w.at(x, z(-0.18), WELL)]
        m.poly(q[::-way], STEP)
    n = 7
    for k in range(n + 1):
        c = w.at(end * k / n, 0, WELL + 0.06)[:2]
        m.box(c, w.u, (0.025, 0.025), z(-0.6), z(0.72), IRON)
    for h in (0.3, 0.7):
        bar(m, w.at(0, z(h), WELL + 0.06), w.at(end, z(h), WELL + 0.06), 0.025, IRON)


def roofs(m):
    """Gabled roofs that cross: over each gable, and from the parish house to the tower."""
    c = CROSS
    for north in (False, True):
        u, out = (math.cos(TILT), math.sin(TILT)), gable_ends()[2]
        for k in (-1, 1):
            far = lambda q, k=k, u=u: (q[0] + u[0] * k * HALF, q[1] + u[1] * k * HALF)  # noqa: E731
            top = (PEAK[0] - out[0] * 0.4, PEAK[1] - out[1] * 0.4)
            q = [(top, RIDGE), (c, RIDGE), (far(c), RIDGE - HALF * PITCH),
                 (far(top), RIDGE - HALF * PITCH)]  # fmt: skip
            q = [(*at(*(flip(p) if north else p)), z(h)) for p, h in q]
            slope(m, q if (k > 0) == north else q[::-1], ROOF)
        k = 1 if north else -1
        q = [(24.0, AXIS, RIDGE), (24.0, AXIS + 7.4 * k, RIDGE - 7.4 * PITCH),
             (42.3, AXIS + 7.4 * k, RIDGE - 7.4 * PITCH), (42.3, AXIS, RIDGE)]  # fmt: skip
        q = [(*at(e, n), z(h)) for e, n, h in q]
        slope(m, q if k < 0 else q[::-1], ROOF)
    w = face(m, (24.1, AXIS + 7.3), (24.1, AXIS - 7.3))
    w.sheet(Polygon([(0, z(6.5)), (w.len, z(6.5)), (w.len, z(RIDGE - 7.3 * PITCH)),
                     (w.len / 2, z(RIDGE)), (0, z(RIDGE - 7.3 * PITCH))]), "wall")  # fmt: skip


def lantern(w, s, h, out=0.25):
    c = w.at(s, 0, out)[:2]
    turned(w.m, c, [(0.05, z(h)), (0.12, z(h + 0.08)), (0.14, z(h + 0.42)), (0.0, z(h + 0.62))],
           IRON, 6)  # fmt: skip
    w.slab(s - 0.02, s + 0.02, z(h + 0.55), z(h + 0.6), out, "iron")


def flight(w, s, half, top, low, count, tread, block, rails):
    """Stone steps before a wall with a massive block at each side and iron rails."""
    m, rise = w.m, (top - low) / count
    for k in range(count):
        w.slab(s - half, s + half, z(BASE), z(top - rise * k), 0.35 + tread * k, "step",
               back=0.0 if k == 0 else 0.35 + tread * (k - 1), ends=not block,
               under=False)  # fmt: skip
    end = 0.35 + tread * (count - 1)
    if block:
        for a in (s - half - block, s + half):
            w.slab(a, a + block, z(BASE), z(top + 0.15), end * 0.55, "wall", under=False)
            w.slab(a, a + block, z(BASE), z(low + 0.75), end + 0.1, "wall", back=end * 0.55,
                   under=False)  # fmt: skip
    for x in rails:
        a, b = w.at(x, z(top), 0.3), w.at(x, z(low), end + 0.05)
        for h in (0.5, 0.95):
            bar(m, (*a[:2], a[2] + h), (*b[:2], b[2] + h), 0.022, IRON)
        for t in (0.0, 0.5, 1.0):
            q = [a[i] + (b[i] - a[i]) * t for i in range(3)]
            m.box(q[:2], w.u, (0.022, 0.022), q[2] - 0.2, q[2] + 0.97, IRON)


def leaves(w, s, half, foot, head, out):
    """Two leaves of dark red boards with panels and a little glass."""
    w.slab(s - half, s + half, foot, head, out, "red", back=out - 0.06, under=False)
    w.flat(s - 0.015, s + 0.015, foot, head, "iron", out + 0.004)
    for k in (-1, 1):
        c = s + k * half / 2
        w.flat(c - 0.14, c + 0.14, foot + 1.35, foot + 1.85, "plain", out + 0.006)
        w.flat(c - half * 0.36, c + half * 0.36, foot + 0.2, foot + 0.24, "iron", out + 0.004)
        w.flat(s + k * 0.1 - 0.02, s + k * 0.1 + 0.02, foot + 0.95, foot + 1.2, "iron", out + 0.02)


def porch(m, north):
    """The main entrance: a small stone gable, one wide pointed arch before a plaster recess."""
    w = face(m, *PORCH, north)
    s, deep = w.len / 2, 1.7
    hole = pointed(s, 1.75, z(FLOOR), z(3.0), z(5.35), 8)
    edge = [(w.len, z(6.7)), (s + 1.9, z(6.7)), (s, z(8.0)), (s - 1.9, z(6.7)), (0, z(6.7))]
    w.skin([(0, z(BASE)), (w.len, z(BASE)), *edge], [hole], "wall", deep, "plaster", "plaster")
    blocks(w, [(0, z(BASE)), (w.len, z(BASE)), *edge], [hole])
    w.surround(hole, 0.36, 0.08, "trim", z(FLOOR))
    w.raised(LineString(edge).buffer(0.12, join_style="mitre", cap_style="flat"), "trim", 0.12,
             -0.35)  # fmt: skip
    m.poly([w.at(x, h, -0.34) for x, h in edge[::-1]], STONE)
    in_ = -deep
    leaves(w, s, 0.85, z(FLOOR), z(FLOOR + 2.25), in_ + 0.1)
    for k in (-1, 1):  # narrow glass at the sides, and over the doors
        c = s + k * 1.12
        w.flat(c - 0.2, c + 0.2, z(FLOOR + 0.3), z(FLOOR + 2.25), "plain", in_ + 0.05)
        for x in (c - 0.23, c + 0.23):
            w.slab(x - 0.04, x + 0.04, z(FLOOR), z(FLOOR + 2.3), in_ + 0.12, "red", back=in_)
    w.slab(s - 1.4, s + 1.4, z(FLOOR + 2.25), z(FLOOR + 2.4), in_ + 0.14, "red", back=in_)
    lantern(w, s, FLOOR + 2.65, in_ + 0.35)
    w.flat(s - 1.75, s + 1.75, z(FLOOR) - 0.01, z(FLOOR), "step", 0.0)
    flight(w, s, 1.75, FLOOR, 0.05, 7, 0.3, 0.7, (s - 0.75, s + 0.75))
    face(m, (PORCH[0][0], 6.0), PORCH[0], north).flat(0, 6.0 - PORCH[0][1], z(BASE), z(6.7), "wall")
    face(m, (23.9, 5.95), (28.5, 5.95), north).flat(0, 4.6, z(6.0), z(8.05), "wall")
    end = face(m, (24.15, 2.4), (24.15, 6.0), north)  # under the end of the parish house's roof
    high = (7.3, 8.4) if north else (8.4, 7.3)
    end.sheet(Polygon([(0, z(6.0)), (3.6, z(6.0)), (3.6, z(high[0])), (0, z(high[1]))]),
              "wall")  # fmt: skip
    q = [(23.9, 0.8), (29.4, 0.4), (29.4, 6.0), (23.9, 6.0)]
    q = [(*at(*(flip(p) if north else p)), z(6.6)) for p in q]
    m.poly(q[::-1] if north else q, FLAT)


def bay(m, north):
    """The low bay beside the tower: in its slanting face a red door under a round arch, a small
    pointed window over it."""
    ring = [at(*(flip(q) if north else q)) for q in [*BAY, (41.5, 10.6)]]
    ring = ring[::-1] if north else ring
    for a, b in zip(BAY, BAY[1:], strict=False):
        w = face(m, a, b, north)
        s, holes = w.len / 2, []
        if a == BAY[1]:
            foot = 0.55
            hole = arch(s, 0.95, z(foot), z(foot + 3.1), 10)
            top = z(foot + 2.15)
            leaves(w, s, 0.9, z(foot), top, -0.2)
            w.slab(s - 0.95, s + 0.95, top, top + 0.12, -0.16, "red", back=-0.3)
            w.surround(hole, 0.3, 0.08, "trim", z(foot))
            lantern(w, s, foot + 3.35)
            light = pointed(s, 0.5, z(5.3), z(6.2), z(6.9), 4)
            w.bars(light, [[(s, z(5)), (s, z(7))], [(s - 1, z(5.95)), (s + 1, z(5.95))]], 0.09,
                   "frame", 0.2, 0.09)  # fmt: skip
            w.surround(light, 0.18, 0.05, "trim")
            holes = [hole, light]
            flight(w, s, 1.25, foot, -0.45, 5, 0.3, 0, (s - 1.15, s + 1.15))
        wall(w, 9.0, holes)
        w.slab(0, w.len, z(8.0), z(8.2), 0.1, "trim")
        teeth(w, 9.0, max(1, round(w.len / 1.5)), 0.6)
    rim(m, ring, 9.0, 8.5, "wall")


def turret(m, north):
    """An eight-sided stair turret with a belt and battlements, small windows high up."""
    c = flip(TURRET) if north else TURRET
    r = WIDE / math.cos(math.pi / 8)
    ring = [(c[0] + r * math.cos(t), c[1] + r * math.sin(t))
            for t in (math.pi * (k + 0.5) / 4 for k in range(8))]  # fmt: skip
    for k in range(8):
        w = face(m, ring[k], ring[(k + 1) % 8])
        mid = (ring[k][1] + ring[(k + 1) % 8][1]) / 2 - c[1]
        street, holes = mid * (1 if north else -1) > 0.8, []
        if street:
            holes.append(slim(w, w.len / 2, 0.24, 8.4, 9.7))
            if k in (5, 1):
                holes.append(slim(w, w.len / 2, 0.24, 3.4, 5.0))
        wall(w, 10.9, holes, "grey", 0.25, 0.4 if street else 0)
        w.slab(-0.05, w.len + 0.05, z(10.15), z(10.4), 0.12, "trim")
        w.slab(0, w.len, z(0.9), z(1.1), 0.08, "trim")
        teeth(w, 10.9, 1, 0.75, 0.55, "grey")
    rim(m, [at(*q) for q in ring], 10.9, 10.5, "grey")


def pier(w, s0, s1, stages):
    """A buttress in stages [(its top, how far out)], each with a sloped cap of dressed stone."""
    foot = BASE
    for k, (high, out) in enumerate(stages):
        after = stages[k + 1][1] if k + 1 < len(stages) else 0.0
        rise = 1.4 * (out - after)
        w.slab(s0, s1, z(foot), z(high), out, "wall", under=False)
        w.m.poly([w.at(s0, z(high), out), w.at(s1, z(high), out), w.at(s1, z(high + rise), after),
                  w.at(s0, z(high + rise), after)], TRIM)  # fmt: skip
        for s, way in ((s0, 1), (s1, -1)):
            tri = [w.at(s, z(high), after), w.at(s, z(high), out), w.at(s, z(high + rise), after)]
            w.m.poly(tri[::way], STONE)
        foot = high


def tower(m):
    """The square tower: heavy stepped buttresses, two pointed windows in the foot to the corner of
    the streets, the name over them, a slot, pairs of louvred openings, battlements."""
    e0, e1, n0, n1 = TOWER
    ring = [(e0, n0), (e1, n0), (e1, n1), (e0, n1)]
    for i in range(4):
        w = face(m, ring[i], ring[(i + 1) % 4])
        s, corner, holes = w.len / 2, i == 1, []
        for d in (-1.05, 1.05):
            hole = pointed(s + d, 0.72, z(13.3), z(14.75), z(15.6), 5)
            slats = [[(s + d - 1, z(13.45 + 0.3 * k)), (s + d + 1, z(13.45 + 0.3 * k))]
                     for k in range(8)]  # fmt: skip
            w.bars(hole, slats, 0.2, "louvre", 0.35, 0.06)
            w.surround(hole, 0.2, 0.05, "trim", z(13.3))
            holes.append(hole)
        slot = pane(s, 0.16, z(8.6), z(10.4))
        w.surround(slot, 0.14, 0.04, "trim")
        holes.append(slot)
        if corner:
            for d in (-1.25, 1.25):
                hole = pointed(s + d, 0.85, z(1.3), z(3.2), z(4.4), 6)
                c = s + d
                heads = [[(c + k * 0.42 - 0.42, z(3.0)), (c + k * 0.42, z(3.65)),
                          (c + k * 0.42 + 0.42, z(3.0))] for k in (-1, 1)]  # fmt: skip
                w.bars(hole, [[(c, z(1)), (c, z(5))], [(c - 1, z(2.1)), (c + 1, z(2.1))], *heads],
                       0.1, "frame", 0.25, 0.1)  # fmt: skip
                w.surround(hole, 0.34, 0.09, "grey", z(1.3))
                w.slab(c - 1.05, c + 1.05, z(1.1), z(1.3), 0.12, "trim")
                holes.append(hole)
            gothic = {"face": "DejaVu Serif"}
            letters.write(w, "First Baptist Church", 0.42, s, z(6.55), "ink", 0.05, 0.72, **gothic)
            letters.write(w, "BLOOMFIELD", 0.34, s, z(5.85), "ink", 0.05, **gothic)
        wall(w, CROWN, holes)
        for h, t, out in ((0.55, 0.25, 0.1), (11.9, 0.25, 0.12), (17.0, 0.3, 0.14)):
            w.slab(1.0, w.len - 1.0, z(h), z(h + t), out, "trim")
        for a in (0.0, w.len - 1.15):
            pier(w, a, a + 1.15, ((4.6, 1.15), (8.7, 0.85), (12.4, 0.55), (15.6, 0.28)))
        teeth(w, CROWN, 5, 0.75, 0.55)
    for e, n in ring:  # the corners between two piers
        for z0, z1, out in ((BASE, 4.6, 0.75), (4.6, 8.7, 0.5)):
            c = (e + math.copysign(out / 2, e - 45), n + math.copysign(out / 2, n - 14))
            m.box(at(*c), E, (out / 2, out / 2), z(z0), z(z1), STONE)
    rim(m, [at(*q) for q in ring], CROWN, DECK, "wall")


def sash(w, s, half, foot, head, panel=0.0, mat="plain"):
    """A white window of two sashes in pale stone; `panel`: the height of the red board on top."""
    hole = pane(s, half, z(foot), z(head))
    mid = (foot + head - panel) / 2
    w.bars(hole, [[(s - half, z(mid)), (s + half, z(mid))]], 0.07, "frame", 0.18, 0.08)
    if panel:
        w.flat(s - half + 0.08, s + half - 0.08, z(head - panel), z(head - 0.08), "dull", -0.12)
    if mat:
        w.surround(hole, 0.16, 0.04, "trim")
    return hole


def parish(m):
    """The parish house: grey stone to both streets, red brick only to the car park."""
    e0, e1, n0, n1 = END
    w = face(m, (e0, n0), (e1, n0))  # the end block to Washington Street
    s, holes = w.len / 2, []
    for d in (-0.95, 0.0, 0.95):
        for foot, head in ((1.7, 3.9), (5.1, 7.4)):
            holes.append(sash(w, s + d, 0.33, foot, head, mat=None))
    group = box(s - 1.6, z(1.35), s + 1.6, z(7.85))
    group = group.difference(unary_union([Polygon(h) for h in holes]))
    w.raised(group, "buff", 0.1)
    for d in (-0.95, 0.0, 0.95):
        w.slab(s + d - 0.33, s + d + 0.33, z(4.15), z(4.85), 0.14, "trim", back=0.1)
        w.flat(s + d - 0.2, s + d + 0.2, z(4.28), z(4.72), "buff", 0.145)
    steps = [(w.len, 9.0), (w.len - 1.3, 9.0), (w.len - 1.3, 9.5), (w.len - 2.6, 9.5)]
    steps += [
        (w.len - 2.6, 10.1),
        *(
            (w.len - x, h)
            for x, h in (
                (w.len - 2.6, 10.1),
                *[(w.len - x, h) for x, h in ((2.6, 9.5), (1.3, 9.5), (1.3, 9.0), (0, 9.0))],
            )
        ),
    ]
    edge = [(x, z(h)) for x, h in steps]
    wall(w, edge, holes, "grey", 0.25, 0.7)
    w.raised(LineString(edge).buffer(0.09, join_style="mitre", cap_style="flat"), "trim", 0.1, -0.4)
    m.poly([w.at(x, h, -0.39) for x, h in [(w.len, z(8)), *edge, (0, z(8))][::-1]], GREY)
    w.slab(0, w.len, z(0.85), z(1.05), 0.1, "trim")
    f0, f1, front = SLIM  # the narrow bay with the pointed doorway
    w = face(m, (f0, front), (f1, front))
    s = w.len / 2
    door = pointed(s, 0.62, z(0.25), z(1.75), z(2.75), 5)
    w.sheet(Polygon(door), "red", -0.22)
    w.flat(s - 0.012, s + 0.012, z(0.25), z(2.7), "iron", -0.215)
    w.flat(s - 0.14, s + 0.14, z(1.6), z(1.95), "plain", -0.21)
    w.surround(door, 0.22, 0.07, "trim", z(0.25))
    holes = [door, slim(w, s, 0.3, 4.0, 5.6)]
    w.surround(holes[1], 0.28, 0.12, "trim", z(5.2))
    holes += [pane(s + d, 0.13, z(6.7), z(7.7)) for d in (-0.5, 0.0, 0.5)]
    wall(w, 8.6, holes, "grey", 0.25, 0.7)
    w.slab(-0.05, w.len + 0.05, z(8.5), z(8.72), 0.08, "trim", back=-0.3)
    face(m, (f1, front), (f1, LONG[2])).flat(0, LONG[2] - front, z(BASE), z(8.6), "grey")
    m.poly([(*p, z(8.55)) for p in rect(f0, f1, front, 4.0)], FLAT)
    face(m, (f1, 4.0), (f0, 4.0)).flat(0, f1 - f0, z(7), z(8.6), "grey")
    w.slab(s - 0.9, s + 0.9, z(BASE), z(0.24), 0.55, "step", under=False)
    w = face(m, (f1, LONG[2]), (LONG[1], LONG[2]))  # two rows of three windows over a low base
    holes = [sash(w, x, 0.72, foot, foot + 2.3, 0.45) for x in (1.7, 4.5, 7.3)
             for foot in (1.5, 4.7)]  # fmt: skip
    wall(w, 7.4, holes, "grey", 0.25)
    w.slab(0, w.len, z(0.85), z(1.05), 0.1, "trim")
    w = face(m, (LONG[1], LONG[3]), (LONG[0], LONG[3]))  # to Franklin Street
    holes = [sash(w, w.len - x, 0.62, foot, foot + 1.9) for x in (1.8, 4.6, 7.4, 10.2)
             for foot in (1.6, 4.8)]  # fmt: skip
    wall(w, 7.4, holes, "grey", 0.25)
    w.slab(0, w.len, z(0.85), z(1.05), 0.1, "trim")
    face(m, (e1, LONG[3]), (e1, n1)).flat(0, n1 - LONG[3], z(BASE), z(9.0), "grey")
    w = face(m, (e1, n1), (e0, n1))
    holes = [sash(w, x, 0.62, foot, foot + 1.9) for x in (2.2, 5.8) for foot in (1.6, 4.8)]
    peak = [(w.len, z(8.9)), (w.len / 2, z(9.75)), (0, z(8.9))]
    wall(w, peak, holes, "grey", 0.25)
    w.raised(LineString(peak).buffer(0.1, join_style="mitre", cap_style="flat"), "trim", 0.1, -0.35)
    m.poly([w.at(x, h, -0.34) for x, h in [(w.len, z(8)), *peak, (0, z(8))][::-1]], GREY)
    w.slab(0, w.len, z(0.85), z(1.05), 0.1, "trim")
    w = face(m, (e0, n1), (e0, n0))
    with m.inferred():
        holes = [sash(w, w.len * (k + 0.5) / 7, 0.6, foot, foot + 1.5, mat=None) for k in range(7)
                 for foot in (0.6, 3.3, 6.0)]  # fmt: skip
        wall(w, 8.75, holes, "brick", 0.15)
    top, eave = 10.6, 7.3  # one low hipped roof, a lower ridge over the end block
    for k in (-1, 1):
        n = LONG[2] - 0.3 if k < 0 else LONG[3] + 0.3
        q = [(*at(7.2, AXIS - 0.2), z(top)), (*at(3.8, n), z(eave)),
             (*at(LONG[1], n), z(eave)), (*at(LONG[1], AXIS - 0.2), z(top))]  # fmt: skip
        slope(m, q if k < 0 else q[::-1], ROOF)
        q = [
            (*at(3.7, n0 + 0.2), z(9.45)),
            (*at(3.7, n1 - 0.2), z(9.45)),
            (*at(3.7 + 3.9 * k, n1 - 0.2), z(8.7)),
            (*at(3.7 + 3.9 * k, n0 + 0.2), z(8.7)),
        ]
        slope(m, q if k < 0 else q[::-1], ROOF)
    slope(m, [(*at(0.4, LONG[2] + 1.5), z(8.3)), (*at(7.2, AXIS - 0.2), z(top)),
              (*at(0.4, LONG[3] - 1.5), z(8.3))], ROOF)  # fmt: skip
    face(m, (e1, n0), (e1, front)).flat(0, front - n0, z(BASE), z(9.0), "grey")
    c = at(8.1, 18.7)
    m.box(c, E, (0.55, 0.55), z(8.4), z(12.4), BRICK)
    m.box(c, E, (0.65, 0.65), z(12.4), z(12.65), TRIM, True)
    for e, n in ((16.8, AXIS - 0.4), (13.6, 9.0), (18.0, 17.5)):
        turned(m, at(e, n), [(0.12, z(9.0)), (0.12, z(11.0)), (0.2, z(11.05)), (0.0, z(11.25))],
               LOUVRE, 6)  # fmt: skip


def building(m):
    for north in (False, True):
        gable(m, north)
        porch(m, north)
        bay(m, north)
        turret(m, north)
    roofs(m)
    tower(m)
    parish(m)


CURVE = [(9.35, 0.7), (9.35, -1.4), (8.4, -4.2), (8.0, -7.0), (9.2, -10.5)]
VERGE = [(121.6, -389.6), (123.9, -387.0), (130.6, -400.6), (129.0, -401.6)]
KERB = LineString([(83.7, -407.3), (95.2, -411.0), (106.8, -414.7), (126.0, -420.9)]).buffer(
    1.1, single_sided=True)  # fmt: skip
CORNER = Polygon([(124.8, -418.8), (125.6, -413.2), (130.2, -412.2), (131.6, -411.4),
                  (136.6, -420.6), (136.0, -422.6)])  # fmt: skip


def plaza():
    """The walks to the doors, round the corner's lawn, and the wide walk on Washington Street."""
    lines = [(1.7, [at(*q) for q in CURVE]), (1.6, [(105.8, -376.2), (114.5, -371.0)]),
             (2.4, [at(26.6, 29.0), (119.8, -382.0)]), (3.4, [at(26.6, -2.2), (95.5, -409.6)]),
             (2.2, [at(45.9, 20.8), (128.0, -409.3), (131.2, -409.0)]),
             (2.2, [at(47.4, 3.0), (125.5, -417.6)])]  # fmt: skip
    walks = [LineString(c).buffer(w / 2, cap_style="flat") for w, c in lines]
    return unary_union(walks).difference(CORNER)


def green():
    """The lawns before the parish house, on both streets."""
    south = Polygon([at(0.0, -0.1), at(24.0, -0.1), at(22.5, -4.0), (87.5, -406.5), (72.0, -401.8),
                     (75.6, -391.0)])  # fmt: skip
    north = Polygon([at(0.0, 26.5), at(45.0, 23.5), (127.5, -396.0), (121.0, -384.0),
                     (113.0, -368.5), (105.5, -356.5), (88.5, -362.6)])  # fmt: skip
    return unary_union([south, north]).difference(plaza())


def turf(m, z_, ring, mat, lift=0.02):
    """Grass or paving over the survey's concrete, in pieces so small that it follows the ground."""
    shape = ring if isinstance(ring, Polygon) else Polygon(ring)
    for t in (t for q in strips.tiles(shape, 1.5) for t in cdt(q)):
        m.poly([(x, y, z_(x, y) + lift) for x, y in t], mat)


def yard(m, p):
    """The notice board, the round bed at the tower, evergreens, the hedge, the dark red tree."""
    white, lawn = ("plaster", "trim_f1efe6", "#f1efe6"), ("grass", "city_lawn", "#4b5d2c")
    turf(m, p.z, CORNER, lawn)
    turf(m, p.z, VERGE, lawn)
    turf(m, p.z, KERB, ("brick", "wall_8f6352", "#8f6352"))
    if getattr(p, "props", None):  # parking meters, two on each street
        for x, y, way in ((125.1, -388.6, 0.5), (128.7, -396.6, 0.5), (105.2, -413.6, -1.9),
                          (112.6, -416.0, -1.9)):  # fmt: skip
            p.props.put("meter_station", x, y, way, 0.3)
    with m.inferred():  # a lamp with a banner on Washington Street, no pole before the turret
        kerbside.keep_off(p, (135.8, -412.2, 3.0))
        kerbside.put(p, "lamp_goose_banner", (119.5, -412.5))
    c, u = (112.4, -365.6), (-0.42, 0.907)  # beside the walk, square to Franklin Street
    g = p.z(*c)
    m.box(c, u, (1.25, 0.32), g - 0.3, g + 0.55, white)
    for way in (1, -1):
        a, b = ((c[0] - u[0] * 1.1 * k, c[1] - u[1] * 1.1 * k) for k in (way, -way))
        w = Face(m, a, b, MATS)
        w.slab(0, 2.2, g + 0.55, g + 1.95, 0.08, "frame", 0.0)
        w.flat(0.1, 2.1, g + 0.65, g + 1.85, "iron", 0.085)
        letters.write(w, "First Baptist Church", 0.15, 1.1, g + 1.58, "ink", 0.09, 0.85,
                      face="DejaVu Serif")  # fmt: skip
        with m.inferred():
            for k, half in enumerate((0.75, 0.6, 0.8)):
                w.flat(1.1 - half, 1.1 + half, g + 0.85 + 0.2 * k, g + 0.91 + 0.2 * k, "ink", 0.09)
    with m.inferred():
        c = (127.6, -414.4)
        garden.bed(m, [(c[0] + 1.5 * math.cos(t), c[1] + 1.5 * math.sin(t))
                       for t in (math.pi * k / 6 for k in range(12))], p.z)  # fmt: skip
        purple, yellow = ("", "BF_shrub_mass_purple", "#5d3a55"), YELLOW
        for dx, dy, wide, high in ((0, 0, 0.6, 1.9), (0.45, 0.2, 0.5, 1.4), (-0.3, 0.45, 0.5, 1.55),
                                   (-0.25, -0.45, 0.5, 1.3)):  # fmt: skip
            garden.bush(m, (c[0] + dx, c[1] + dy), p.z(*c), wide, high, purple)
        garden.flowers(m, [(c[0] + 1.05 * math.cos(t), c[1] + 1.05 * math.sin(t))
                           for t in (0.2, 1.6, 3.0, 4.4)], p.z, [yellow], 0.25)  # fmt: skip
        cone = ("grass", "SW_foliage_hedge_bf", "#2f4a2a")
        for e, n, r, high in ((12.0, 1.2, 0.6, 2.6), (19.0, 1.0, 0.6, 2.8)):
            q = at(e, n)
            garden.cypress(m, q, p.z(*q), r, high, cone, 8, 7)
        for e, n in ((14.4, 1.2), (16.8, 1.1)):
            q = at(e, n)
            garden.bush(m, q, p.z(*q), 0.6, 1.0)
        garden.hedge(m, at(0.4, -1.0), at(7.2, -1.0), p.z, 0.8, 0.7)
        if getattr(p, "props", None):
            p.props.put("hydrangea", c[0] - 0.9, c[1] + 0.7, 1.0, 0.4, 1.2, always=True)


def trees(p):
    """No tree in the building; the low wide one with dark red leaves on the lawn."""
    kinds, shape = p.d["kinds"], footprint().buffer(1.0)
    red = kinds.index("Cherry" if "Cherry" in kinds else "RedMaple")
    spot = at(5.0, -6.6)
    out = [t for t in p.d["trees"]
           if not shape.contains(Point(t[:2])) and math.dist(t[:2], spot) > 4]  # fmt: skip
    leafy = kinds.index("PinOak")  # two on the verge of Franklin Street
    p.d["trees"] = [*out, [*spot, 4.8, 2.9, red], [125.0, -390.6, 8.5, 2.6, leafy],
                    [129.0, -398.6, 8.0, 2.5, leafy]]  # fmt: skip


def build(m, p):
    building(m)
    yard(m, p)
    trees(p)
