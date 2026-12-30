"""The two old schools of Sacred Heart parish, from photographs on Wikimedia Commons: the stone
one of 1882, now Nardiello Hall, on State Street (Bloomfield Historic District - Nardiello
Hall.jpg), and the brick one on Bloomfield Avenue (Essex Jr Academy Bloomfield jeh.JPG, March
2010); the school's north-west side with its round-headed windows, the belvederes and the wing
behind from street photographs of August 2018 (Mapillary), the chimney from the 2020 aerial. Places
are from the plan, heights from the 2023 scan. UNVERIFIED: the sides and backs that no picture
shows."""

import math

import letters
from civic import Site
from forms import column
from looks import material
from openings import Face, arch, bar, circle, pane, ring_of, slope
from shapely.geometry import Polygon, box
from shapes import cdt

HALL, SCHOOL = "1202455718", "1202455719"
IDS = {HALL, SCHOOL}
RUBBLE = ("stone", "wall_stone_80655a", "#80655a")
EDGE = material("brick", "#8a4433")
BRICK = material("brick", "#75574a")
AMBER = ("metal", "trim_4d3f2d", "#4d3f2d")
STONE = ("", "stone_d0c9b8", "#d0c9b8")
WHITE = ("", "trim_e4dfcf", "#e4dfcf")
GLASS = ("glass", "window", "#2b3640")
SLATE = ("shingle", "roof_4d565c", "#4d565c")
TILE = ("shingle", "roof_6e4336", "#6e4336")
FLAT = ("roof", "roof_4a4c4d", "#4a4c4d")
RED = ("wood", "door_6d1f26", "#6d1f26")
BROWN = ("metal", "trim_6a5a4e", "#6a5a4e")
MAUVE = ("wood", "trim_6e5250", "#6e5250")
IRON = ("metal", "trim_1c1d1f", "#1c1d1f")
STEP = ("concrete", "trim_9d9a8e", "#9d9a8e")
MATS = {"wall": RUBBLE, "edge": EDGE, "trim": STONE, "frame": WHITE, "glass": GLASS, "red": RED,
        "brown": BROWN, "mauve": MAUVE, "iron": IRON, "step": STEP}  # fmt: skip
BRICKS = {**MATS, "wall": BRICK, "amber": AMBER}

NORTH, SOUTH = (-211.85, 32.34), (-202.38, 14.88)  # the school's front
SCHOOL_RING = [(-180.64, 13.59), (-147.8, 31.4), (-155.12, 44.9), (-156.44, 44.19),
               (-160.25, 51.22), (-176.95, 42.16), (-187.44, 61.5), (-189.64, 60.31),
               (-189.88, 60.75), (-202.5, 53.91), (-197.49, 44.68), (-199.69, 43.48),
               (-197.79, 39.97), NORTH, SOUTH, (-186.12, 23.7)]  # fmt: skip


def hall_site(m):
    return Site(m, (-117.43, -21.18), (-116.14, -7.88), 39.99)


def school_site(m):
    return Site(m, NORTH, SOUTH, 40.71)


def footprint():
    h, s = hall_site(None), school_site(None)
    parts = [h.rect(1.95, h.len - 1.95, 0, 1.4), h.rect(0, h.len, 1.4, 27.86), SCHOOL_RING]
    parts.append(s.rect(4.4, 15.46, -5.3, 0))
    shape = Polygon()
    for q in parts:
        shape = shape.union(Polygon(q).buffer(0.02))
    return shape


def grid(w, hole, xs, zs, wide=0.06, depth=0.2):
    x0, z0, x1, z1 = Polygon(hole).bounds
    lines = [[(x0 + (x1 - x0) * k / xs, z0), (x0 + (x1 - x0) * k / xs, z1)] for k in range(1, xs)]
    lines += [[(x0, z0 + (z1 - z0) * k / zs), (x1, z0 + (z1 - z0) * k / zs)] for k in range(1, zs)]
    w.bars(hole, lines, wide, "frame", depth, 0.07)
    return hole


# --- Nardiello Hall --------------------------------------------------------------------------


def hall(m):
    site = hall_site(m)
    z, f, deep, eave, mid = site.z, site.len, 27.86, 8.4, site.len / 2
    b0, b1, back = 1.95, f - 1.95, 1.4
    w = site.face((b0, 0), (b1, 0), MATS)
    c = w.len / 2
    door = [(c - 0.95, z(0.55)), (c + 0.95, z(0.55)), *arch(c, 0.95, z(0.55), z(4.65))[2:]]
    light = arch(c, 1.15, z(6.3), z(10.6))
    vent = circle(c, z(12.35), 0.42)
    shape = Polygon([(0, z(-0.8)), (w.len, z(-0.8)), (w.len, z(10.3)), (c + 1.5, z(13.55)),
                     (c - 1.5, z(13.55)), (0, z(10.3))])  # fmt: skip
    w.skin(list(shape.exterior.coords)[:-1], [door, light, vent], "wall", 0.3)
    lead = Polygon(light).intersection(box(0, z(9.45), 99, z(99)))
    w.sheet(lead, "mauve", -0.22)
    grid(w, pane(c, 1.15, z(6.3), z(9.45)), 3, 3, 0.07, 0.3)
    w.slab(c - 1.35, c + 1.35, z(6.12), z(6.3), 0.1, "edge")
    for q in range(4):  # the slats
        w.flat(c - 0.36, c + 0.36, z(12.05 + 0.17 * q), z(12.13 + 0.17 * q), "mauve", -0.2)
    for hole, foot in ((door, z(0.55)), (light, z(6.3))):
        w.surround(hole, 0.36, 0.05, "edge", foot)
    w.raised(ring_of(c, z(12.35), 0.42, 0.72), "edge", 0.05)
    w.quoins(z(0.6), z(10.1), 0.05, "edge", 0.8, 0.5, 0.42)
    w.slab(-0.1, w.len + 0.1, z(-0.8), z(0.55), 0.1, "wall")
    w.slab(-0.12, w.len + 0.12, z(0.45), z(0.6), 0.12, "edge")
    # the doors, the stone over them and the dark board with the hall's name
    for k in (-1, 1):
        w.flat(c + k * 0.43 - 0.41, c + k * 0.43 + 0.41, z(0.6), z(3.2), "red", -0.12)
        w.flat(c + k * 0.43 - 0.39, c + k * 0.43 + 0.39, z(0.65), z(1.2), "step", -0.11)
        w.flat(c + k * 0.43 - 0.15, c + k * 0.43 + 0.15, z(2.05), z(2.85), "glass", -0.11)
        w.flat(c + k * 0.08 - 0.03, c + k * 0.08 + 0.03, z(1.55), z(2.0), "step", -0.09)
    w.slab(c - 0.95, c + 0.95, z(3.2), z(3.6), 0.02, "step", back=-0.3)
    w.sheet(Polygon(door).intersection(box(0, z(3.6), 99, z(99))), "iron", -0.1)
    letters.write(w, "NARDIELLO", 0.16, c, z(4.08), "frame", -0.08)
    letters.write(w, "HALL", 0.2, c, z(3.84), "frame", -0.08)
    letters.write(w, "12 STATE ST.", 0.11, c, z(3.67), "frame", -0.08)
    w.slab(c - 0.6, c + 0.6, z(5.35), z(5.95), 0.05, "trim")
    letters.write(w, "PAROCHIAL", 0.13, c, z(5.74), "brown", 0.06)
    letters.write(w, "SCHOOL", 0.13, c, z(5.57), "brown", 0.06)
    letters.write(w, "1882", 0.11, c, z(5.42), "brown", 0.06)
    for k in range(3):
        site.block(mid - 1.35, mid + 1.35, -0.45 * (k + 1), -0.45 * k + 0.02, -0.5, 0.55 - 0.17 * k,
                   STEP)  # fmt: skip
    for s in (mid - 1.25, mid + 1.25):
        p, q = (*site.at(s, -0.1), z(1.45)), (*site.at(s, -1.35), z(1.0))
        bar(m, p, q, 0.025, IRON)
        for r in (p, q):
            m.box(r[:2], site.u, (0.02, 0.02), r[2] - 1.0, r[2], IRON)
    # the walls beside and behind the bay
    for a, b in (((b0, back), (b0, 0)), ((b1, 0), (b1, back))):
        side = site.face(a, b, MATS)
        side.flat(0, side.len, z(-0.8), z(10.3), "wall")
        side.quoins(z(0.6), z(10.1), 0.05, "edge", 0.8, 0.5, 0.42, (1,) if a[0] == b0 else (0,))
    for a, b, k in (((0, back), (b0, back), 0), ((b1, back), (f, back), 1)):
        side = site.face(a, b, MATS)
        high = [z(eave), z(eave + b0)]
        line = [(0, z(-0.8)), (b0, z(-0.8)), (b0, high[1 - k]), (0, high[k])]
        slit = arch(b0 / 2, 0.4, z(1.8), z(4.1))
        side.surround(slit, 0.25, 0.04, "edge")
        side.skin(line, [grid(side, slit, 1, 4)], "wall", 0.2)
    with m.inferred():
        for a, b in (((0, deep), (0, back)), ((f, back), (f, deep))):
            side = site.face(a, b, MATS)
            holes = []
            for k in range(6):
                s = side.len * (k + 0.5) / 6
                for foot, head in ((1.3, 3.5), (4.9, 7.5)):
                    hole = grid(side, arch(s, 0.55, z(foot), z(head)), 2, 3)
                    side.surround(hole, 0.25, 0.04, "edge", z(foot))
                    holes.append(hole)
            side.skin(pane(side.len / 2, side.len / 2, z(-0.8), z(eave)), holes, "wall", 0.2)
        end = site.face((f, deep), (0, deep), MATS)
        line = [(0, z(-0.8)), (f, z(-0.8)), (f, z(eave)), (mid, z(eave + mid)), (0, z(eave))]
        end.skin(line, [grid(end, arch(mid, 1.1, z(5), z(9)), 3, 4)], "wall", 0.2)
    over, top = 0.55, z(eave + mid + 0.2)
    foot = z(eave - over + 0.2)
    for k in (0, 1):  # the long roof; before it the bay's own, a little higher
        for e, y, d0, d1, hi, s1 in (
            (-over, foot, 0.85, deep + 0.4, top, mid),
            (b0 - 0.5, z(9.98), -0.6, 6.0, z(13.72), mid - 1.5),
        ):
            p = [(e, d0, y), (s1, d0, hi), (s1, d1, hi), (e, d1, y)]
            q = [(*site.at(s if k == 0 else f - s, d), h) for s, d, h in p]
            slope(m, q if k == 0 else q[::-1], SLATE, 0.22, WHITE)
    turret(site, mid)


def turret(site, mid):
    """The clipped top of the front gable: a slate skirt, a white cap and the cross."""
    m, z = site.m, site.z
    low = [(mid - 1.62, -0.65), (mid + 1.62, -0.65), (mid + 1.62, 3.2), (mid - 1.62, 3.2)]
    high = [(mid - 1.0, 0.15), (mid + 1.0, 0.15), (mid + 1.0, 2.4), (mid - 1.0, 2.4)]
    for i in range(4):
        j = (i + 1) % 4
        m.poly([(*site.at(*low[i]), z(13.6)), (*site.at(*low[j]), z(13.6)),
                (*site.at(*high[j]), z(15.3)), (*site.at(*high[i]), z(15.3))], SLATE)  # fmt: skip
    m.poly([(*site.at(*q), z(13.6)) for q in low][::-1], WHITE)
    site.block(mid - 1.1, mid + 1.1, 0.05, 2.5, 15.3, 15.65, WHITE, True)
    green = ("metal", "trim_2f5548", "#2f5548")
    c = site.at(mid, 0.5)
    m.box(c, site.u, (0.06, 0.06), z(15.6), z(17.0), green)
    m.box(c, site.u, (0.36, 0.06), z(16.42), z(16.55), green, True)
    for k in (-0.75, 0.75):  # the two brackets under the clipped end
        site.block(mid + k - 0.07, mid + k + 0.07, -0.55, 0.0, 12.85, 13.5, WHITE, True)


# --- Sacred Heart School ------------------------------------------------------------------------


def lift(w, z, s, half, foot, head, panes=(2, 2), sill=True):
    hole = grid(w, pane(s, half, z(foot), z(head)), *panes)
    if sill:
        w.slab(s - half - 0.12, s + half + 0.12, z(foot - 0.18), z(foot), 0.08, "trim")
    return hole


def plinth(w, z):
    w.slab(0, w.len, z(2.5), z(2.9), 0.08, "trim")
    w.slab(0, w.len, z(10.45), z(10.65), 0.08, "trim")


def school(m):
    site = school_site(m)
    z, f, mid = site.z, site.len, site.len / 2
    top, p0, p1 = 11.55, mid - 4.75, mid + 4.75
    for s0, s1, s in ((0.0, p0, mid - 7.2), (p1, f, mid + 7.2 - p1)):  # the ends of the front
        w = site.face((s0, 0), (s1, 0), BRICKS)
        holes = [lift(w, z, s, 0.5, 4.7, 6.8, (3, 4)), lift(w, z, s, 0.5, 8.6, 10.1, (3, 2), False)]
        w.surround(holes[0], 0.13, 0.03, "wall")
        w.slab(s - 0.14, s + 0.14, z(6.8), z(7.2), 0.07, "trim")
        w.skin(pane(w.len / 2, w.len / 2, z(-0.8), z(top)), holes, "wall", 0.2)
        plinth(w, z)
        w.slab(-0.1, w.len + 0.1, z(7.75), z(7.95), 0.1, "trim")
        w.slab(-0.15, w.len + 0.15, z(8.25), z(8.45), 0.2, "trim")
    front(site, mid, p0, p1, z, top)
    ring = SCHOOL_RING
    for i, a in enumerate(ring):
        b = ring[(i + 1) % len(ring)]
        if a == NORTH:
            continue
        w = Face(m, a, b, BRICKS)
        with m.inferred(lambda mat, i=i: i not in (8, 9, 12, len(ring) - 1)):  # seen: these four
            if i in (12, 14):
                flank(w, z, top, i == 12)
                continue
            n = int(w.len / 3.1)
            head = 11.95 if i in (0, 1, 2, 3, 4) else top
            rows = ((0.7, 2.1), (4.4, 6.4), (8.2, 10.1))
            if i == 8:  # the end of the wing behind: two windows on each floor
                spots = [w.len - 9.1, w.len - 3.0]
            elif i in (9, len(ring) - 1):  # to the avenue: three windows side by side
                spots = [w.len / 2 + k * 1.45 for k in (-1, 0, 1)]
            else:
                spots = [w.len * (k + 0.5) / n for k in range(n)]
            holes = [lift(w, z, s, 0.55, *r) for s in spots for r in rows]
            w.skin(pane(w.len / 2, w.len / 2, z(-0.8), z(head)), holes, "wall", 0.2)
            if i < 5:
                w.slab(0, w.len, z(head), z(head + 0.15), 0.08, "trim", back=-0.35)
    for t in cdt(Polygon([ring[0], *ring[1:6]])):
        m.poly([(*p, z(11.6)) for p in t], FLAT)
    # the hipped roofs of red tiles: over the front block, and over the long bar behind it
    hip(site, (-1.0, f + 1.0, -1.0, 22.0), 11.75, 0.45, 1)
    hip(site, (-15.5, f + 12.5, 17.6, 37.0), 11.75, 0.45, 0)
    for s0, s1 in ((f - 0.2, f + 2.9), (-2.9, 0.2)):
        tower(site, s0, s1, 15.4, 18.6, 14.4)
    m.box((-183.2, 52.2), site.u, (0.6, 0.6), z(11.0), z(14.6), BRICK)
    steps(site, mid)
    yard(site, mid)


def flank(w, z, top, north):
    """A side of the front block: next to the avenue a stone roundel over a small window, then two
    tall round-headed windows of dark coloured glass; the front's bands run on between them."""
    at = (lambda t: w.len - t) if north else (lambda t: t)
    s, tall, half = at(2.7), sorted((at(7.9), at(12.9))), 1.25
    small = lift(w, z, s, 0.5, 4.7, 6.8, (3, 4))
    w.slab(s - 0.14, s + 0.14, z(6.8), z(7.2), 0.07, "trim")
    w.surround(small, 0.13, 0.03, "wall")
    big = [arch(q, half, z(4.9), z(9.45), 14) for q in tall]
    w.skin(pane(w.len / 2, w.len / 2, z(-0.8), z(top)), [small, *big], "wall", 0.2)
    plinth(w, z)
    for q, hole in zip(tall, big, strict=True):
        w.sheet(Polygon(hole), "amber", -0.18)
        lines = [[(q + d, z(4.9)), (q + d, z(9.4))] for d in (-0.42, 0.42)]
        lines += [[(q - half, z(h)), (q + half, z(h))] for h in (6.0, 7.1, 8.2)]
        w.bars(hole, lines, 0.07, "brown", 0.2, 0.09)
        w.raised(ring_of(q, z(8.2), half, half + 0.5).intersection(
            box(0, z(8.2), w.len, z(top))), "wall", 0.07)  # fmt: skip
        w.slab(q - 0.17, q + 0.17, z(9.45), z(10.05), 0.14, "trim")
        w.slab(q - half - 0.15, q + half + 0.15, z(4.7), z(4.9), 0.1, "trim")
    ends = [0.0, *(e for q in tall for e in (q - half - 0.5, q + half + 0.5)), w.len]
    for a, b in zip(ends[::2], ends[1::2], strict=True):
        w.slab(a, b, z(7.75), z(7.95), 0.1, "trim")
        w.slab(a, b, z(8.25), z(8.45), 0.2, "trim")
    w.sheet(Polygon(circle(s, z(9.4), 0.62, 28)), "trim", 0.06)
    w.raised(ring_of(s, z(9.4), 0.6, 0.72), "trim", 0.1)


def front(site, mid, p0, p1, z, top):
    """The porch: four columns, the great arch, three doors, the name in the frieze."""
    m, deep, floor = site.m, 1.5, 3.0
    w = site.face((p0, 0), (p1, 0), BRICKS)
    c = w.len / 2
    big = [(c + 1.5 * math.cos(math.pi * k / 14), z(8.45) + 1.5 * math.sin(math.pi * k / 14))
           for k in range(15)]  # fmt: skip
    hole = Polygon([(0, z(-0.8)), (w.len, z(-0.8)), (w.len, z(7.5)), (c + 1.5, z(7.5)), *big,
                    (c - 1.5, z(7.5)), (0, z(7.5))])  # fmt: skip
    wall = Polygon(pane(c, c, z(-0.8), z(top)))
    w.sheet(wall.difference(hole), "wall")
    w.rim(hole.intersection(box(0.01, z(7.4), w.len - 0.01, z(99))), "trim", -deep, 0.0)
    ring = ring_of(c, z(8.45), 1.5, 1.98).intersection(box(-9, z(8.45), 99, z(99)))
    w.raised(ring, "trim", 0.1)
    w.slab(c - 0.2, c + 0.2, z(9.85), z(10.6), 0.24, "trim")
    for k in (-1, 1):
        w.sheet(Polygon(circle(c + k * 3.25, z(9.4), 0.62, 28)), "trim", 0.06)
        w.raised(ring_of(c + k * 3.25, z(9.4), 0.6, 0.72), "trim", 0.1)
        a, b = sorted((c + k * 1.5, c + k * c))
        w.slab(a, b, z(7.35), z(7.75), 0.06, "trim", back=-0.5)
        w.slab(a, b, z(7.75), z(8.1), 0.04, "trim", back=-0.5)
        w.slab(a - 0.05, b + 0.05, z(8.1), z(8.45), 0.3, "trim", back=-0.5)
        for q in (1.8, 4.42):
            column(m, site.at(mid + k * q, 0.1), 0.33, z(floor), z(7.35), STONE, 18)
            m.box(site.at(mid + k * q, 0.1), site.u, (0.42, 0.42), z(7.1), z(7.35), STONE, True)
            m.box(site.at(mid + k * q, 0.1), site.u, (0.42, 0.42), z(floor), z(floor + 0.2), STONE)
    w.slab(0.1, w.len - 0.1, z(10.65), z(top - 0.05), 0.07, "trim")
    letters.write(w, "SACRED + HEART + SCHOOL", 0.42, c, z(10.8), "brown", 0.085)
    back = site.face((p0, deep), (p1, deep), BRICKS)
    tall = pane(c, 1.05, z(floor), z(7.0))
    lines = [[(c + q, z(5.1)), (c + q, z(7))] for q in (-0.52, 0.0, 0.52)]
    lines += [[(c - 2, z(h)), (c + 2, z(h))] for h in (5.75, 6.4)]
    lines += [[(c, z(3)), (c, z(5.1))]]
    back.bars(tall, lines, 0.06, "iron", 0.2, 0.09)
    back.flat(c - 1.05, c + 1.05, z(5.0), z(5.2), "iron", -0.13)
    back.surround(tall, 0.28, 0.08, "trim", z(floor))
    holes = [tall]
    for k in (-1, 1):
        s = c + k * 3.1
        door = pane(s, 0.72, z(floor), z(5.35))
        back.surround(door, 0.22, 0.08, "trim", z(floor))
        rails = [[(s + q, z(floor)), (s + q, z(5.35))] for q in (-0.69, 0.0, 0.69)]
        rails += [[(s - 1, z(h)), (s + 1, z(h))] for h in (floor + 0.08, 4.0, 5.1, 5.31)]
        back.bars(door, rails, 0.07, "iron", 0.2, 0.09)  # dark glass, October 2026
        back.slab(s - 0.95, s + 0.95, z(5.95), z(7.0), 0.05, "trim")
        back.flat(s - 0.6, s + 0.6, z(6.15), z(6.8), "step", 0.055)
        holes.append(door)
    shell = Polygon([(0, z(-0.8)), (w.len, z(-0.8)), (w.len, z(7.5)), (c + 1.5, z(7.5)), *big,
                     (c - 1.5, z(7.5)), (0, z(7.5))])  # fmt: skip
    back.skin(list(shell.exterior.coords)[:-1], holes, "wall", 0.2)
    back.sheet(shell.intersection(box(c - 1.5, z(7.4), c + 1.5, z(99))), "trim", 0.03)
    back.slab(c - 0.55, c + 0.55, z(8.55), z(9.5), 0.16, "step")  # the carved figure
    back.slab(c - 1.15, c + 1.15, z(8.5), z(8.8), 0.12, "step")
    for a, b in (((p0, 0), (p0, deep)), ((p1, deep), (p1, 0))):
        side = site.face(a, b, BRICKS)
        side.flat(0, deep, z(-0.8), z(7.5), "wall")
    site.block(p0, p1, -0.6, deep, -0.8, floor, STEP)
    for s0, s1 in ((p0, mid - 1.5), (mid + 1.5, p1)):  # the porch's ceiling
        m.poly([(*site.at(s, d), z(7.5)) for s, d in ((s0, 0), (s0, deep), (s1, deep), (s1, 0))],
               STONE)  # fmt: skip


def hip(site, plan, low, pitch, along):
    """A hipped roof over s0..s1, d0..d1 with its soffit; `along`: its ridge runs inward."""
    m, z = site.m, site.z
    s0, s1, d0, d1 = plan
    e = [(s0, d0), (s1, d0), (s1, d1), (s0, d1)]
    half = min(s1 - s0, d1 - d0) / 2
    if along:
        r = [((s0 + s1) / 2, d0 + half), ((s0 + s1) / 2, max(d1, d0 + half + 0.1))]
        faces = [(e[0], e[1], r[0]), (e[1], e[2], r[1], r[0]), (e[3], e[0], r[0], r[1])]
    else:
        r = [(s0 + half, (d0 + d1) / 2), (s1 - half, (d0 + d1) / 2)]
        faces = [(e[0], e[1], r[1], r[0]), (e[1], e[2], r[1]), (e[2], e[3], r[0], r[1]),
                 (e[3], e[0], r[0])]  # fmt: skip
    for q in faces:
        m.poly([(*site.at(*p), z(low + (pitch * half if p in r else 0.0))) for p in q], TILE)
    m.poly([(*site.at(*p), z(low - 0.22)) for p in e][::-1], BROWN)
    for i in range(4):
        w = site.face(e[i], e[(i + 1) % 4], BRICKS)
        w.flat(0, w.len, z(low - 0.22), z(low), "brown")


def tower(site, s0, s1, d0, d1, top):
    """The small open belvedere where the front block meets the bar behind."""
    m, z = site.m, site.z
    ring = [(s0, d0), (s1, d0), (s1, d1), (s0, d1)]
    for i in range(4):
        a, b = ring[i], ring[(i + 1) % 4]
        w, back = site.face(a, b, BRICKS), site.face(b, a, BRICKS)
        c = w.len / 2
        hole = Polygon(arch(c - 0.56, 0.4, z(11.95), z(13.75))).union(
            Polygon(arch(c + 0.56, 0.4, z(11.95), z(13.75))))  # fmt: skip
        wall = Polygon(pane(w.len / 2, w.len / 2, z(-0.8), z(top)))
        light = [lift(w, z, w.len / 2, 0.45, h, h + 1.6) for h in (4.4, 8.2)] if i < 2 else []
        for q in light:
            wall = wall.difference(Polygon(q))
            w.rim(Polygon(q), "wall", -0.2, 0.0)
            w.sheet(Polygon(q), "glass", -0.2)
        w.sheet(wall.difference(hole), "wall")
        w.rim(hole, "wall", -0.3, 0.0)
        back.sheet(
            Polygon(pane(w.len / 2, w.len / 2, z(11.5), z(top))).difference(hole), "wall", 0.3
        )
        w.slab(0, w.len, z(11.5), z(11.7), 0.08, "trim")
        for q, wide in ((c, 0.15), (c - 1.2, 0.2), (c + 1.2, 0.2)):  # pale stones on the piers
            w.slab(q - wide, q + wide, z(13.2), z(13.35), 0.05, "trim")
            w.flat(q - 0.09, q + 0.09, z(11.7), z(13.2), "trim", 0.03)
    m.poly([(*site.at(*q), z(11.6)) for q in ring], FLAT)
    o, c = 0.45, ((s0 + s1) / 2, (d0 + d1) / 2)
    e = [(s0 - o, d0 - o), (s1 + o, d0 - o), (s1 + o, d1 + o), (s0 - o, d1 + o)]
    for i in range(4):
        m.poly([(*site.at(*e[i]), z(top)), (*site.at(*e[(i + 1) % 4]), z(top)),
                (*site.at(*c), z(top + 0.95))], TILE)  # fmt: skip
        w = site.face(e[i], e[(i + 1) % 4], BRICKS)
        w.flat(0, w.len, z(top - 0.18), z(top), "brown")
    m.poly([(*site.at(*q), z(top - 0.18)) for q in e][::-1], BROWN)
    m.box(site.at(*c), site.u, (0.04, 0.04), z(top + 0.9), z(top + 2.2), IRON)
    m.box(site.at(*c), site.u, (0.3, 0.04), z(top + 1.65), z(top + 1.75), IRON, True)


def steps(site, mid):
    """The broad flight between its two stone cheeks, with iron rails."""
    m, z, n, floor = site.m, site.z, 16, 3.0
    run, rise = 4.6 / n, floor / n
    for k in range(n):
        site.block(mid - 4.6, mid + 4.6, -0.6 - run * (k + 1), -0.6 - run * k + 0.02, -0.8,
                   floor - rise * (k + 1) + 0.02, STEP)  # fmt: skip
    for s in (-1, 1):
        a, b = sorted((mid + s * 4.6, mid + s * 5.3))
        pts = [(-0.6, floor + 0.45), (-1.3, floor + 0.45), (-4.6, 1.05), (-5.3, 1.05)]
        for (d1, h1), (d0, h0) in zip(pts, pts[1:], strict=False):
            q = [(*site.at(a, d0), z(h0)), (*site.at(b, d0), z(h0)), (*site.at(b, d1), z(h1)),
                 (*site.at(a, d1), z(h1))]  # fmt: skip
            m.poly(q, STONE)
            for x, flip in ((a, False), (b, True)):
                side = [(*site.at(x, d1), z(-0.8)), (*site.at(x, d0), z(-0.8)),
                        (*site.at(x, d0), z(h0)), (*site.at(x, d1), z(h1))]  # fmt: skip
                m.poly(side[::-1] if flip else side, STONE)
        w = site.face((a, -5.3), (b, -5.3), BRICKS)
        w.flat(0, w.len, z(-0.8), z(1.05), "trim")
        for q in (1.75,):
            p, r = (
                (*site.at(mid + s * q, -0.6), z(floor + 0.9)),
                (*site.at(mid + s * q, -5.2), z(0.95)),
            )
            bar(m, p, r, 0.03, IRON)
            for t in (0.0, 0.33, 0.67, 1.0):
                c = [p[i] + (r[i] - p[i]) * t for i in range(3)]
                m.box(c[:2], site.u, (0.025, 0.025), c[2] - 1.0, c[2], IRON)


def yard(site, mid):
    """The low brick wall along the avenue with its capped piers and the gate."""
    m, z = site.m, site.z
    spans = ((-1.0, mid - 5.35), (mid + 5.35, site.len + 1.2), (site.len + 3.3, site.len + 11.5))
    for s0, s1 in spans:
        site.block(s0, s1, -5.2, -4.85, -0.8, 1.2, BRICK)
        site.block(s0 - 0.05, s1 + 0.05, -5.26, -4.79, 1.2, 1.3, STONE, True)
    for s in (site.len + 1.2, site.len + 3.3):
        site.block(s - 0.28, s + 0.28, -5.3, -4.74, -0.8, 1.45, BRICK)
        site.block(s - 0.33, s + 0.33, -5.35, -4.69, 1.45, 1.6, STONE, True)
    for k in range(9):
        s = site.len + 1.55 + 1.4 * k / 8
        m.box(site.at(s, -5.0), site.u, (0.015, 0.015), z(0.05), z(1.35), IRON)
    with m.inferred():  # seen right of the front, October 2026; its place and height are a guess
        at = site.at(site.len + 6.0, -3.6)
        m.box(at, site.u, (0.3, 0.3), z(-0.4), z(0.25), STEP)
        for half, z0, z1 in ((0.06, 0.25, 5.0), (0.045, 5.0, 9.4), (0.09, 9.4, 9.56)):
            m.box(at, site.u, (half, half), z(z0), z(z1), WHITE)
    for h in (0.2, 1.2):
        m.box(site.at(site.len + 2.25, -5.0), site.u, (0.75, 0.02), z(h), z(h + 0.05), IRON, True)


def build(m, _p):
    hall(m)
    school(m)
