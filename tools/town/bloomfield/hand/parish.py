"""The two old schools of Sacred Heart parish, from photographs on Wikimedia Commons: the stone
one of 1882, now Nardiello Hall, on State Street (Bloomfield Historic District - Nardiello
Hall.jpg), and the brick one on Bloomfield Avenue (Essex Jr Academy Bloomfield jeh.JPG, March
2010); the school's north-west side with its round-headed windows, the belvederes and the wing
behind from street photographs of August 2018 (Mapillary), the chimney from the 2020 aerial. Places
are from the plan, heights from the 2023 scan. UNVERIFIED: the sides and backs that no picture
shows."""

import math

import garden
import letters
import windows
from civic import Site, laid
from forms import column, turned
from looks import material
from openings import Face, arch, bar, circle, pane, ring_of, slope
from shapely.geometry import LineString, Polygon, box
from shapes import cdt

TEETH = 0.5, 0.38, 0.24  # the corners of painted brick: long, short, high
LINE = 4.72  # a course of brick between the storeys of the hall
HALL, SCHOOL = "1202455718", "1202455719"
IDS = {HALL, SCHOOL}
WIDE = (29.6, 34.6)  # the piers of the wide gate, metres along the school's front
RUBBLE = material("fieldstone", "#9c8076")
EDGE = material("brick", "#b04a30")
BRICK = material("brick", "#75574a")
AMBER = ("plaster", "trim_b58a3e", "#b58a3e")
STONE = ("", "stone_d0c9b8", "#d0c9b8")
WHITE = ("", "trim_f0ede4", "#f0ede4")
GLASS = ("glass", "window", "#2b3640")
SLATE = ("shingle", "roof_4d565c", "#4d565c")
TILE = ("rooftile", "roof_a8543c", "#a8543c")
CAP = ("plaster", "trim_a94f35", "#a94f35")  # the tiles over the hips
FLAT = ("roof", "roof_4a4c4d", "#4a4c4d")
RED = ("wood", "door_93262a", "#93262a")
RUST = ("metal", "trim_8a3f2c", "#8a3f2c")
TAN = ("concrete", "trim_c0ae8e", "#c0ae8e")  # the stone with the school's name
CUT = ("concrete", "trim_887a62", "#887a62")
BRONZE = ("metal", "trim_4a3e34", "#4a3e34")
TURF = ("turf", "yard_turf_457a3c", "#457a3c")
COVER = ("metal", "trim_b9c9bd", "#b9c9bd")
VERDIGRIS = ("metal", "trim_93b5a2", "#93b5a2")
BROWN = ("metal", "trim_6a5a4e", "#6a5a4e")
MAUVE = ("plaster", "trim_b78a7e", "#b78a7e")  # a smooth panel of pink copper
IRON = ("metal", "trim_1c1d1f", "#1c1d1f")
STEP = ("concrete", "trim_9d9a8e", "#9d9a8e")
MATS = {"wall": RUBBLE, "edge": EDGE, "trim": STONE, "frame": WHITE, "glass": GLASS, "red": RED,
        "brown": BROWN, "mauve": MAUVE, "iron": IRON, "step": STEP}  # fmt: skip
BRICKS = {**MATS, "wall": BRICK, "amber": AMBER, "tan": TAN, "cut": CUT, "bronze": BRONZE}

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
    if len(hole) == 4:
        windows.frame(w, x0, x1, z0, z1, 0.05 - depth, 0.07, xs, zs, "frame", wide)
        return hole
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
    grid(w, pane(c, 1.15, z(6.3), z(9.45)), 3, 4, 0.07, 0.3)
    w.slab(c - 1.35, c + 1.35, z(6.12), z(6.3), 0.1, "edge")
    for q in range(4):  # the slats
        w.flat(c - 0.36, c + 0.36, z(12.05 + 0.17 * q), z(12.13 + 0.17 * q), "mauve", -0.2)
    for hole, foot in ((door, z(0.55)), (light, z(6.3))):
        w.surround(hole, 0.36, 0.05, "edge", foot)
    w.raised(ring_of(c, z(12.35), 0.42, 0.72), "edge", 0.05)
    w.quoins(z(0.6), z(10.1), 0.05, "edge", *TEETH)
    w.slab(0.4, c - 1.5, z(LINE), z(LINE + 0.12), 0.05, "edge")
    w.slab(c + 1.5, w.len - 0.4, z(LINE), z(LINE + 0.12), 0.05, "edge")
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
    tablet = Polygon([(c - 0.62, z(5.45)), (c - 0.5, z(5.33)), (c + 0.5, z(5.33)),
                      (c + 0.62, z(5.45)), (c + 0.62, z(5.85)), (c + 0.5, z(5.97)),
                      (c - 0.5, z(5.97)), (c - 0.62, z(5.85))])  # fmt: skip
    w.raised(tablet, "frame", 0.05)
    w.sheet(tablet.buffer(-0.05).difference(tablet.buffer(-0.08)), "trim", 0.055)
    for k in range(2):
        site.block(mid - 1.35, mid + 1.35, -0.55 * (k + 1), -0.55 * k + 0.02, -0.5, 0.5 - 0.24 * k,
                   STEP)  # fmt: skip
    for s in (mid - 1.25, mid + 1.25):
        p, q = (*site.at(s, -0.1), z(1.45)), (*site.at(s, -1.1), z(1.05))
        bar(m, p, q, 0.018, RUST)
        for r in (p, q):
            m.box(r[:2], site.u, (0.018, 0.018), r[2] - 1.0, r[2], RUST)
    # the walls beside and behind the bay
    for a, b in (((b0, back), (b0, 0)), ((b1, 0), (b1, back))):
        side = site.face(a, b, MATS)
        s = 0.62 if a[0] == b0 else side.len - 0.62
        slits = [arch(s, 0.24, z(h), z(h + 2.0)) for h in (2.0, 6.2)]
        for slit in slits:
            side.surround(slit, 0.14, 0.04, "edge")
        side.skin(pane(side.len / 2, side.len / 2, z(-0.8), z(10.3)),
                  [grid(side, slit, 1, 4) for slit in slits], "wall", 0.2)  # fmt: skip
        side.quoins(z(0.6), z(10.1), 0.05, "edge", 0.3, 0.24, 0.24,
                    (1,) if a[0] == b0 else (0,))  # fmt: skip
    for a, b, k in (((0, back), (b0, back), 0), ((b1, back), (f, back), 1)):
        side = site.face(a, b, MATS)
        high = [z(eave), z(eave + b0)]
        line = [(0, z(-0.8)), (b0, z(-0.8)), (b0, high[1 - k]), (0, high[k])]
        lights = [arch(b0 / 2 + 0.1 - 0.2 * k, 0.46, z(h), z(h + 2.5)) for h in (1.6, 5.4)]
        if k:  # the upper one of the right shoulder has a flat head
            lights[1] = pane(b0 / 2 - 0.1, 0.46, z(5.4), z(7.9))
        for light_ in lights:
            side.surround(light_, 0.22, 0.04, "edge")
        side.skin(line, [grid(side, q, 1, 5) for q in lights], "wall", 0.2)
        side.slab(0, b0, z(LINE), z(LINE + 0.12), 0.05, "edge")
        side.slab(0, b0, z(0.45), z(0.6), 0.08, "edge")
    with m.inferred():
        for a, b in (((0, deep), (0, back)), ((f, back), (f, deep))):
            side = site.face(a, b, MATS)
            holes = []
            for k in range(10):
                s = side.len * (k + 0.5) / 10
                if k == 5:  # a door between the windows
                    hole = arch(s, 0.6, z(0.35), z(3.6))
                    side.sheet(Polygon(pane(s, 0.6, z(0.35), z(2.5))), "red", -0.12)
                    d0, way = (0, -1) if a[0] == 0 else (f, 1)
                    d = deep - s if a[0] == 0 else back + s
                    for i in range(2):
                        e = sorted((d0 + way * 0.4 * i, d0 + way * 0.4 * (i + 1.05)))
                        site.block(*e, d - 0.8, d + 0.8, -0.6, 0.33 - 0.2 * i, STEP)
                    for t in (-0.75, 0.75):
                        p, q = ((*site.at(d0 + way * o, d + t), z(h))
                                for o, h in ((0.05, 1.25), (0.8, 0.95)))  # fmt: skip
                        bar(m, p, q, 0.018, RUST)
                        m.box(q[:2], site.u, (0.018, 0.018), z(-0.3), q[2], RUST)
                else:
                    hole = grid(side, arch(s, 0.55, z(1.2), z(3.5)), 2, 3)
                side.surround(hole, 0.2, 0.04, "edge", z(0.35 if k == 5 else 1.2))
                holes.append(hole)
                high_ = grid(side, pane(s, 0.55, z(5.3), z(8.0)), 2, 4)
                ring = pane(s, 0.69, z(5.3), z(8.1))
                side.sheet(Polygon(ring).difference(Polygon(high_)), "edge", 0.03)
                side.slab(s - 0.7, s + 0.7, z(5.14), z(5.3), 0.07, "edge")
                holes.append(high_)
            side.skin(pane(side.len / 2, side.len / 2, z(-0.8), z(eave)), holes, "wall", 0.2)
            side.slab(0, side.len, z(LINE), z(LINE + 0.12), 0.045, "edge")
            at_door = side.len * 0.55
            for q in ((0, at_door - 0.8), (at_door + 0.8, side.len)):
                side.slab(*q, z(0.05), z(0.2), 0.08, "edge")
            side.quoins(z(0.2), z(eave - 0.1), 0.05, "edge", *TEETH)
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
            slope(m, q if k == 0 else q[::-1], SLATE, 0.38, WHITE)
    site.block(mid - 0.42, mid + 0.42, deep - 1.6, deep - 1.0, 13.5, 16.1, EDGE)  # the chimney
    site.block(mid - 0.5, mid + 0.5, deep - 1.68, deep - 0.92, 16.1, 16.25, STEP, True)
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
    c = site.at(mid, 0.5)
    m.box(c, site.u, (0.09, 0.08), z(15.6), z(17.45), VERDIGRIS)
    m.box(c, site.u, (0.58, 0.08), z(16.7), z(16.88), VERDIGRIS, True)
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
            head = 11.95 if i in (0, 1, 2, 3, 4) else top
            rows = ((0.7, 2.1), (4.2, 6.4), (8.0, 10.1))
            if i == 1:  # nearly blank toward State Street
                holes = [lift(w, z, w.len / 2 + d, 0.32, *q, (1, 2))
                         for d in (-0.45, 0.45) for q in rows[1:]]  # fmt: skip
            elif w.len < 9:
                holes = []
            elif i == 8:  # the end of the wing behind: two windows on each floor
                holes = [lift(w, z, s, 0.55, *q) for s in (w.len - 9.1, w.len - 3.0) for q in rows]
            else:
                holes = groups(w, z, rows, i, max(1, round(w.len / 6.2)))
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
    m.box((-183.4, 52.0), site.u, (0.85, 0.85), z(11.0), z(14.9), BRICK)
    for k in range(3):
        m.box((-183.4, 52.0), site.u, (0.93 + 0.08 * k,) * 2, z(14.9 + 0.16 * k),
              z(15.06 + 0.16 * k), BRICK if k < 2 else STONE, True)  # fmt: skip
    for c, half in (((-174.5, 35.9), 0.6), ((-176.7, 39.9), 0.45)):
        m.box(c, site.u, (half, 0.4), z(11.5), z(13.4), BRICK)
        m.box(c, site.u, (half + 0.06, 0.46), z(13.4), z(13.52), STONE, True)
    u, c = (0.87906, 0.47671), (-157.1, 37.1)  # the sloped head of the stair to the flat roof
    v = (-u[1], u[0])
    ring_ = [(c[0] + u[0] * a + v[0] * b, c[1] + u[1] * a + v[1] * b)
             for a, b in ((-2.2, -1.2), (2.2, -1.2), (2.2, 1.2), (-2.2, 1.2))]  # fmt: skip
    tops = [z(12.0), z(14.0), z(14.0), z(12.0)]
    m.poly([(*p, h) for p, h in zip(ring_, tops, strict=True)], COVER)
    for k in range(4):
        j = (k + 1) % 4
        m.poly([(*ring_[k], z(11.5)), (*ring_[j], z(11.5)), (*ring_[j], tops[j]),
                (*ring_[k], tops[k])], COVER)  # fmt: skip
    steps(site, mid)
    yard(site, mid)


def groups(w, z, rows, i, n):
    """Wide openings of three sashes side by side in the two high storeys, a pair and a single
    window with bars in the basement; an air conditioner here and there."""
    holes = []
    for k in range(n):
        s = w.len * (k + 0.5) / n
        for j, (foot, head) in enumerate(rows):
            for d in (-1.35, 0.0, 1.35) if j else (-1.35, -0.35, 1.2):
                half = 0.58 if j else 0.42
                holes.append(lift(w, z, s + d, half, foot, head, sill=False))
                if not j:
                    for t in (-0.25, 0.0, 0.25):
                        w.flat(
                            s + d + t - 0.014, s + d + t + 0.014, z(foot), z(head), "iron", -0.04
                        )
                elif (3 * k + 5 * j + 7 * i + round(d)) % 5 == 0:
                    w.slab(s + d - 0.33, s + d + 0.33, z(foot + 0.02), z(foot + 0.42), 0.28,
                           "frame", back=-0.18)  # fmt: skip
            w.slab(s - 2.05, s + 2.05, z(foot - 0.18), z(foot), 0.08, "trim")
    return holes


def flank(w, z, top, north):
    """A side of the front block: next to the avenue a stone roundel over a small window, then two
    tall round-headed windows of dark coloured glass; the front's bands run on between them."""
    at = (lambda t: w.len - t) if north else (lambda t: t)
    s, tall, half = at(2.7), sorted((at(7.9), at(12.9))), 1.25
    small = []
    if north:
        small = [lift(w, z, s, 0.5, 4.7, 6.8, (3, 4))]
        w.slab(s - 0.14, s + 0.14, z(6.8), z(7.2), 0.07, "trim")
        w.surround(small[0], 0.13, 0.03, "wall")
    else:  # a blank board
        w.slab(s - 1.25, s + 1.25, z(4.6), z(6.9), 0.06, "frame")
    for q in tall:  # the basement's windows, in pairs behind bars
        for d in (-0.6, 0.6):
            small.append(lift(w, z, q + d, 0.42, 0.95, 1.9, (1, 1)))
            for t in (-0.25, 0.0, 0.25):
                w.flat(q + d + t - 0.014, q + d + t + 0.014, z(0.95), z(1.9), "iron", -0.04)
    big = [arch(q, half, z(4.9), z(9.45), 14) for q in tall]
    w.skin(pane(w.len / 2, w.len / 2, z(-0.8), z(top)), [*small, *big], "wall", 0.2)
    plinth(w, z)
    for q, hole in zip(tall, big, strict=True):
        w.sheet(Polygon(hole), "amber", -0.18)
        lines = [[(q + d, z(4.9)), (q + d, z(9.4))] for d in (-0.75, -0.25, 0.25, 0.75)]
        lines += [[(q - half, z(4.9 + 0.55 * k)), (q + half, z(4.9 + 0.55 * k))]
                  for k in range(1, 8)]  # fmt: skip
        w.bars(hole, lines, 0.045, "brown", 0.2, 0.09)
        w.raised(ring_of(q, z(8.2), half, half + 0.5).intersection(
            box(0, z(8.2), w.len, z(top))), "wall", 0.07)  # fmt: skip
        for r0, r1, out in ((half + 0.5, half + 0.68, 0.1), (half + 0.8, half + 0.92, 0.16)):
            w.raised(ring_of(q, z(8.2), r0, r1).intersection(  # the band bends over the arch
                box(q - 2.0, z(8.2), q + 2.0, z(10.44))), "trim", out)  # fmt: skip
        for d in (-1, 1):  # a sunk panel under the window
            w.slab(q + d * 1.16 - 0.06, q + d * 1.16 + 0.06, z(3.15), z(4.4), 0.05, "wall")
        for h in (3.15, 4.28):
            w.slab(q - 1.22, q + 1.22, z(h), z(h + 0.12), 0.05, "wall")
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
    w.slab(c - 0.12, c + 0.12, z(9.95), z(10.5), 0.42, "bronze", back=0.24)  # its lantern
    w.slab(c - 0.09, c + 0.09, z(10.02), z(10.4), 0.44, "frame", back=0.26)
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
    w.slab(0.1, w.len - 0.1, z(10.65), z(top - 0.05), 0.07, "tan")
    letters.write(w, "+ SACRED + HEART + SCHOOL +", 0.36, c, z(10.84), "cut", 0.074, 1.12,
                  bold=False, face="DejaVu Serif")  # fmt: skip
    back = site.face((p0, deep), (p1, deep), BRICKS)
    tall = pane(c, 1.05, z(floor), z(7.0))
    lines = [[(c + q, z(5.1)), (c + q, z(7))] for q in (-0.35, 0.35)]
    lines += [[(c - 2, z(h)), (c + 2, z(h))] for h in (6.1,)]
    back.bars(tall, lines, 0.06, "brown", 0.2, 0.09)
    back.flat(c - 1.05, c + 1.05, z(floor), z(5.2), "bronze", -0.13)
    back.flat(c - 0.015, c + 0.015, z(floor), z(5.0), "iron", -0.12)
    for k in (-1, 1):
        back.flat(c + k * 0.5 - 0.1, c + k * 0.5 + 0.1, z(3.5), z(4.75), "glass", -0.12)
        back.slab(c + k * 0.13 - 0.02, c + k * 0.13 + 0.02, z(3.8), z(4.4), -0.05, "iron", -0.12)
    back.surround(tall, 0.28, 0.08, "trim", z(floor))
    holes = [tall]
    for k in (-1, 1):
        s = c + k * 3.1
        door = pane(s, 0.72, z(floor), z(5.35))
        back.surround(door, 0.22, 0.08, "trim", z(floor))
        back.flat(s - 0.7, s + 0.7, z(floor), z(5.33), "bronze", -0.12)
        back.flat(s + 0.34, s + 0.6, z(floor + 0.15), z(5.2), "glass", -0.11)
        back.slab(s - 0.95, s + 0.95, z(5.95), z(7.0), 0.05, "trim")
        back.flat(s - 0.6, s + 0.6, z(6.15), z(6.8), "step", 0.055)
        holes.append(door)
    shell = Polygon([(0, z(-0.8)), (w.len, z(-0.8)), (w.len, z(7.5)), (c + 1.5, z(7.5)), *big,
                     (c - 1.5, z(7.5)), (0, z(7.5))])  # fmt: skip
    back.skin(list(shell.exterior.coords)[:-1], holes, "wall", 0.2)
    back.sheet(shell.intersection(box(c - 1.5, z(7.4), c + 1.5, z(99))), "trim", 0.03)
    relief(back, c, z)
    for k in range(1, 12):  # the ribs of the coffers in the vault
        t = math.pi * k / 12
        e, h = c + 1.47 * math.cos(t), z(8.45) + 1.47 * math.sin(t)
        tip = [(e, h), (c + 1.38 * math.cos(t), z(8.45) + 1.38 * math.sin(t))]
        back.raised(LineString(tip).buffer(0.05, cap_style="flat"), "trim", deep - 0.05)
    turned(m, back.at(c, 0, 0.75)[:2], [(0.0, z(8.02)), (0.14, z(8.08)), (0.17, z(8.2)),
                                       (0.1, z(8.34)), (0.015, z(8.36)),
                                       (0.015, z(9.98))], WHITE, 10)  # fmt: skip
    for a, b in (((p0, 0), (p0, deep)), ((p1, deep), (p1, 0))):
        side = site.face(a, b, BRICKS)
        side.flat(0, deep, z(-0.8), z(7.5), "wall")
    site.block(p0, p1, -0.6, deep, -0.8, floor, STEP)
    for s0, s1 in ((p0, mid - 1.5), (mid + 1.5, p1)):  # the porch's ceiling
        m.poly([(*site.at(s, d), z(7.5)) for s, d in ((s0, 0), (s0, deep), (s1, deep), (s1, 0))],
               STONE)  # fmt: skip


def relief(w, c, z):
    """The stone figure in the niche: Christ from the waist up, both arms spread wide."""
    shape = lambda *q: Polygon([(c + x, z(h)) for x, h in q])  # noqa: E731
    w.raised(shape((-0.5, 8.5), (0.5, 8.5), (0.42, 9.0), (0.3, 9.25), (-0.3, 9.25), (-0.42, 9.0)),
             "tan", 0.22)  # fmt: skip
    for k in (-1, 1):
        arm = shape((k * 0.25, 9.25), (k * 0.3, 8.92), (k * 0.95, 9.0), (k * 1.2, 9.22),
                    (k * 1.12, 9.3), (k * 0.85, 9.18))  # fmt: skip
        w.raised(arm, "tan", 0.18)
        w.raised(shape((k * 0.5, 9.0), (k * 0.9, 8.99), (k * 0.72, 8.62)), "tan", 0.12)
    w.raised(ring_of(c, z(9.47), 0.0, 0.17, 16), "tan", 0.26)
    w.raised(ring_of(c, z(9.47), 0.22, 0.27, 16), "trim", 0.08)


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
    m.poly([(*site.at(*p), z(low - 0.08)) for p in e][::-1], BROWN)
    for i in range(4):
        w = site.face(e[i], e[(i + 1) % 4], BRICKS)
        w.flat(0, w.len, z(low - 0.08), z(low), "iron")
        if along and i == 2:
            continue
        w.slab(-0.08, w.len + 0.08, z(low - 0.08), z(low + 0.04), 0.1, "iron")  # the gutter
        n = round(w.len / 1.2)
        for k in range(1, n):  # the rafters' ends under the eave
            s = w.len * k / n
            if min(s, w.len - s) > 1.0:
                m.box(w.at(s, 0, -0.5)[:2], w.u, (0.045, 0.45), z(low - 0.2), z(low - 0.07), BROWN,
                      True, False)  # fmt: skip
    for p in e if not along else e[:2]:  # caps of round tiles over the hips
        o = min(r, key=lambda q, p=p: math.dist(p, q))
        bar(
            m,
            (*site.at(*p), z(low + 0.05)),
            (*site.at(*o), z(low + pitch * half + 0.05)),
            0.11,
            CAP,
        )
    bar(m, (*site.at(*r[0]), z(low + pitch * half + 0.05)),
        (*site.at(*r[1]), z(low + pitch * half + 0.05)), 0.11, CAP)  # fmt: skip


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
        light = [lift(w, z, c, 0.4, 8.0, 9.8, (1, 2))] if i < 2 else []
        for q in light:
            w.surround(q, 0.16, 0.05, "trim")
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
    w = site.face(ring[0], ring[1], BRICKS)  # a small door with a hood like a balcony
    c = w.len / 2
    w.surround(pane(c, 0.5, z(0.1), z(2.4)), 0.2, 0.06, "trim", z(0.1))
    w.flat(c - 0.5, c + 0.5, z(0.1), z(2.4), "bronze", 0.02)
    w.slab(c - 0.95, c + 0.95, z(2.75), z(2.95), 0.6, "trim")
    for q in (-0.75, 0.75):
        w.slab(c + q - 0.08, c + q + 0.08, z(2.35), z(2.75), 0.4, "trim")
    site.block((s0 + s1) / 2 - 0.8, (s0 + s1) / 2 + 0.8, d0 - 0.9, d0, -0.8, 0.09, STEP)
    m.poly([(*site.at(*q), z(11.6)) for q in ring], FLAT)
    o, c = 0.45, ((s0 + s1) / 2, (d0 + d1) / 2)
    e = [(s0 - o, d0 - o), (s1 + o, d0 - o), (s1 + o, d1 + o), (s0 - o, d1 + o)]
    for i in range(4):
        m.poly([(*site.at(*e[i]), z(top)), (*site.at(*e[(i + 1) % 4]), z(top)),
                (*site.at(*c), z(top + 0.95))], TILE)  # fmt: skip
        w = site.face(e[i], e[(i + 1) % 4], BRICKS)
        w.flat(0, w.len, z(top - 0.18), z(top), "brown")
    m.poly([(*site.at(*q), z(top - 0.18)) for q in e][::-1], BROWN)
    m.box(site.at(*c), site.u, (0.055, 0.055), z(top + 0.9), z(top + 2.5), IRON)
    m.box(site.at(*c), site.u, (0.42, 0.055), z(top + 1.85), z(top + 1.97), IRON, True)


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
    """The brick wall along the avenue, a narrow gate and a wide one between its piers."""
    m, z, f = site.m, site.z, site.len
    spans = ((-6.5, mid - 5.35), (mid + 5.35, f + 1.2), (f + 3.3, WIDE[0]), (WIDE[1], f + 17.6))
    for s0, s1 in spans:
        site.block(s0, s1, -5.2, -4.85, -0.8, 1.2, BRICK)
        site.block(s0 - 0.05, s1 + 0.05, -5.26, -4.79, 1.2, 1.3, STEP, True)
    for s in (f + 1.2, f + 3.3, *WIDE):
        site.block(s - 0.28, s + 0.28, -5.3, -4.74, -0.8, 1.55, BRICK)
        site.block(s - 0.33, s + 0.33, -5.35, -4.69, 1.55, 1.7, STEP, True)
    for s0, s1 in ((f + 1.5, f + 3.0), (WIDE[0] + 0.3, WIDE[1] - 0.3)):
        n = round((s1 - s0) / 0.16)
        for k in range(n + 1):
            m.box(
                site.at(s0 + (s1 - s0) * k / n, -5.0), site.u, (0.012, 0.012), z(0.05), z(1.5), IRON
            )
        for h in (0.2, 1.3):
            m.box(site.at((s0 + s1) / 2, -5.0), site.u, ((s1 - s0) / 2, 0.02), z(h), z(h + 0.05),
                  IRON, True)  # fmt: skip
    w = site.face((f + 4.5, -5.2), (f + 8.3, -5.2), BRICKS)  # a banner on the wall
    w.slab(0, w.len, z(0.25), z(1.1), 0.03, "frame")
    letters.write(w, "SUMMER CAMP", 0.34, w.len / 2, z(0.5), "red", 0.04)
    c = site.at(f + 5.2, -3.4)
    turned(m, c, [(0.1, z(-0.5)), (0.09, z(2.6))], RUST, 8)
    turned(m, c, [(0.085, z(2.6)), (0.05, z(11.4)), (0.09, z(11.45)), (0.0, z(11.6))], WHITE, 8)


def play(m, p):
    """The bright green play yard north of the front block, a black fence round it."""
    ring = [(-212.6, 33.7), (-198.8, 41.0), (-200.8, 44.6), (-204.6, 52.2), (-218.2, 45.0)]
    laid(m, p, ring, TURF, 0.05)
    fence = [ring[0], ring[4], ring[3]]
    for a, b in zip(fence, fence[1:], strict=False):
        n = round(math.dist(a, b) / 0.26)
        for k in range(n + 1):
            c = tuple(a[i] + (b[i] - a[i]) * k / n for i in (0, 1))
            thick = 0.03 if k % 9 == 0 else 0.009
            m.box(c, garden.along(a, b), (thick, thick), p.z(*c) - 0.1, p.z(*c) + 1.3, IRON)
        for h in (0.15, 1.2):
            bar(m, (*a, p.z(*a) + h), (*b, p.z(*b) + h), 0.018, IRON)


def edge(m, p):
    """South of the school's yard a thick green hedge with a fence of wire before it; south of the
    hall a low bent pipe along the sidewalk."""
    a, b = (-195.6, -2.6), (-159.5, 7.4)
    garden.hedge(m, a, b, p.z, 1.3, 2.9)
    if getattr(p, "props", None):
        u, turn = garden.along(a, b), math.atan2(b[1] - a[1], b[0] - a[0])
        for k in range(int(math.dist(a, b) // 2.4)):
            c = tuple(a[i] + u[i] * (1.2 + 2.4 * k) for i in (0, 1))
            p.props.put("fence_chain", c[0] - u[1] * 0.95, c[1] + u[0] * 0.95, turn, always=True)
        # nothing of the street's own stands before the hall's doors
        for s in (1.5, 6.7, 12.0):
            p.props.hold(*hall_site(None).at(s, -3.2), 2.2)
    site = hall_site(m)
    ends = [(-3.2, 0.2), (-13.5, 0.2)]
    q = [site.at(*e) for e in ends]
    top = [p.z(*c) + 0.55 for c in q]
    bar(m, (*q[0], top[0]), (*q[1], top[1]), 0.04, RUST)
    for k in range(5):
        c = tuple(q[0][i] + (q[1][i] - q[0][i]) * k / 4 for i in (0, 1))
        turned(m, c, [(0.04, p.z(*c) - 0.2), (0.04, p.z(*c) + 0.55)], RUST, 8)
    for s, text, size in ((-2.4, ("DO NOT", "ENTER"), 0.36), (-14.4, ("PARKING",), 0.25)):
        c = site.at(s, 0.3)
        m.box(c, site.u, (0.025, 0.025), p.z(*c) - 0.2, p.z(*c) + 2.3, STEP)
        w = site.face((s - size, 0.26), (s + size, 0.26), MATS)
        low = p.z(*c) + 2.3 - 2 * size
        w.slab(0, 2 * size, low, low + 2 * size, 0.02, "red", back=0.0)
        for k, line in enumerate(text):
            letters.write(w, line, size * 0.24, size, low + size * (1.25 - 0.6 * k), "frame", 0.026)


def build(m, p):
    hall(m)
    school(m)
    with m.inferred():
        play(m, p)
        edge(m, p)
    gone = ((-211.0, 34.0), (-203.7, 37.9))  # no tree stands at the school's north corner
    p.d["trees"] = [t for t in p.d["trees"] if min(math.dist(t[:2], g) for g in gone) > 1]
