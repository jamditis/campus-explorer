"""Park United Methodist Church, 120 Broad Street (1928), with its wing of the 1960s behind.

The front is read off a photograph of 17 March 2010 (commons.wikimedia.org, Park UMC Bloomfield
jeh.JPG): the great window, the gable, the turret and every stage of the tower. Heights and roofs
are from the 2023 scan, the solar panels from the 2020 aerial. The stone, the doors, the signs, the
two steps of the long sides, the glass of the wing on Park Street, its brick to the yard, the pale
south wing and the chimney are as seen by eye from the street in October 2026 (Park Street: 2017).
UNVERIFIED: the sizes of the side windows, the wing's west side, the outside stair's place, the
letters on the tower and on the wing, the chimney's exact place, the plants, the words on the
white field of the second sign (what the church's page on Kids Corner says of it, January 2027).
"""

import math
import random

import garden
import kerbside
import letters
from forms import turned
from openings import Face, bar, circle, pane, pointed, ring_of, slope
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapes import cdt

ID = "1289161184"
LOW = 41.42
O, E, N = (-44.04, 105.88), (0.99922, -0.03954), (0.03954, 0.99922)  # noqa: E741
FRONT = 54.6  # the front wall, metres from the west end
SOUTH, MID, HALF, TOP = 4.9, 10.5, 5.6, LOW + 15.75  # the gable: its south end, ridge, half, height
PITCH = 1.03
CORNER = (FRONT - 0.75, SOUTH - 1.3)  # the turret
TOWER, CORE = (52.9, 17.75), 2.6  # its middle and half its width between the buttresses
CROWN = LOW + 23.4  # the parapet
GRANITE = ("square_block", "wall_b9b4b2", "#b9b4b2")
STONES = [("concrete", f"trim_{c}", "#" + c) for c in ("aba7a9", "b7aca1", "a59b99", "c2bcb8")]
PALE = ("square_block", "wall_cfc9bd", "#cfc9bd")  # the south wing
BRICK = ("brick", "wall_8f6c60", "#8f6c60")
DRESSED = ("plaster", "trim_c1bcb5", "#c1bcb5")
GLASS = ("glass", "window", "#2b3640")
MIST = ("glass", "window_pale", "#b9aa98")  # sheets that protect the great window
RED = ("wood", "door_6d1f22", "#6d1f22")
DARK = ("metal", "louvre", "#3b3f40")
COPPER = ("shingle", "roof_7b8c80", "#7b8c80")
SLATE = ("shingle", "roof_7d858a", "#7d858a")
FLAT = ("roof", "roof_9a9a96", "#9a9a96")
LEAD = ("roof", "roof_c4c8c0", "#c4c8c0")
PANEL = ("metal", "roof_1d2634", "#1d2634")
IRON = ("metal", "trim_1c1d1f", "#1c1d1f")
ALU = ("metal", "trim_dfe2e2", "#dfe2e2")
TEAL = ("metal", "trim_2f5560", "#2f5560")
WHITE = ("plaster", "trim_f1efe6", "#f1efe6")
GOLD = ("metal", "trim_c9a545", "#c9a545")
FLAME = ("plaster", "trim_b3202c", "#b3202c")
PAVER = ("brick", "trim_a7a29c", "#a7a29c")
STEP = ("concrete", "trim_cbc5b8", "#cbc5b8")
MATS = {"wall": GRANITE, "trim": DRESSED, "frame": DRESSED, "glass": GLASS, "red": RED,
        "dark": DARK, "iron": IRON, "pale": PALE, "brick": BRICK, "alu": ALU, "teal": TEAL,
        "white": WHITE, "gold": GOLD, "flame": FLAME, "mist": MIST, "step": STEP}  # fmt: skip
PORCH = (49.4, 54.2, 0.2, 3.9)  # west, east, south, north
HOUSE = (0.0, 17.6, 2.0, 21.2)  # the wing behind
HALL = (17.6, 23.2, 2.0, 19.3)  # between it and the church
ARM = (23.2, 31.1, 15.7, 22.2)  # the cross arm on Park Street
SOUTHWING = [(21.2, 2.0), (21.2, 0.0), (29.4, 0.0), (30.6, 1.2), (30.6, 5.4), (29.8, 6.9)]
ANNEX = (30.6, 34.0, 0.0, 5.0)
WEST, EAVE, STEEP = 22.75, 5.6, 1.03  # the nave's west end, half its width, its roof
AISLE = (31.1, 50.3)  # the low sides: from the cross arm to the tower
STAIR = (34.0, 37.4, 1.4, 2.8)


def at(e, n):
    return (O[0] + E[0] * e + N[0] * n, O[1] + E[1] * e + N[1] * n)


def rect(e0, e1, n0, n1):
    return [at(e0, n0), at(e1, n0), at(e1, n1), at(e0, n1)]


def mid(e):
    """Where the ridge runs: the nave stands a little askew to the front and the wing."""
    return MID + 0.054 * (FRONT - e)


def footprint():
    c, k = TOWER, CORE
    nave_ = [at(WEST, mid(WEST) - EAVE), at(FRONT, MID - EAVE), at(FRONT, MID + EAVE),
             at(WEST, mid(WEST) + EAVE)]  # fmt: skip
    sides = [at(e, mid(e) + d) for e, d in ((AISLE[0], -7.5), (AISLE[1], -7.5), (AISLE[1], 7.9),
                                            (AISLE[0], 7.9))]  # fmt: skip
    south = [at(*q) for q in [*SOUTHWING, (WEST, 7.0), (WEST, 2.0)]]
    parts = [(c[0] - k, c[0] + k, c[1] - k, c[1] + k), PORCH, HOUSE, HALL, ARM, ANNEX, STAIR,
             (PORCH[1], FRONT, 3.9, 9.0)]  # fmt: skip
    turret_ = Point(*at(*CORNER)).buffer(1.25, 8)
    return unary_union([turret_, *(Polygon(q) for q in (nave_, sides, south)),
                        *(Polygon(rect(*r)) for r in parts)]).buffer(0.02)  # fmt: skip


def face(m, a, b):
    return Face(m, at(*a), at(*b), MATS)


def z(h):
    return LOW + h


def stones(w, outline, holes, seed, share=0.16):
    """Long and short stones of other greys, brown and lilac, laid in the courses of a wall."""
    row = 0.2032
    wall = Polygon(outline).difference(unary_union([Polygon(h) for h in holes])).buffer(-0.05)
    x0, low, x1, high = wall.bounds
    dice = random.Random(seed)
    for _ in range(round(wall.area * share)):
        wide, tall = dice.choice(((0.45, 1), (0.6, 1), (0.8, 1), (0.42, 2), (0.65, 2), (0.9, 2)))
        s = dice.uniform(x0, x1 - wide)
        foot = 0.095 + row * math.ceil(dice.uniform(low, high) / row)
        q = pane(s + wide / 2, wide / 2, foot, foot + row * tall - 0.012)
        if wall.contains(Polygon(q)):
            w.m.poly([w.at(a, h, 0.015) for a, h in q], dice.choice(STONES))


def lancet(w, s, half, foot, spring, head, cross=2):
    """A pointed window with a mullion, small arches in its head and dressed stones round it."""
    hole = pointed(s, half, foot, spring, head)
    r = half / 2
    heads = [[(s + k * r + r * math.cos(t), spring + r * 1.3 * math.sin(t))
              for t in (math.pi * i / 6 for i in range(7))] for k in (-1, 1)]  # fmt: skip
    rows = [[(s - half, foot + (spring - foot) * k / cross),
             (s + half, foot + (spring - foot) * k / cross)] for k in range(1, cross)]  # fmt: skip
    w.bars(hole, [[(s, foot), (s, spring + r)], *heads, *rows], 0.08, "trim", 0.3, 0.07)
    w.surround(hole, 0.2, 0.05, "trim", foot)
    w.slab(s - half - 0.22, s + half + 0.22, foot - 0.18, foot, 0.1, "trim")
    return hole


def buttress(w, s, half, steps, mat="wall"):
    """A stepped pier on a wall: `steps` = (foot, top, how far it stands out); dressed slopes."""
    for i, (z0, z1, out) in enumerate(steps):
        last = steps[i + 1][2] if i + 1 < len(steps) else 0.0
        w.slab(s - half, s + half, z0, z1, out, mat, under=False)
        up = z1 + (out - last) * 1.5
        p = [w.at(s - half, z1, out + 0.05), w.at(s + half, z1, out + 0.05),
             w.at(s + half, up, last), w.at(s - half, up, last)]  # fmt: skip
        w.m.poly(p, w.mats["trim"])
        for a, k in ((s - half, 1), (s + half, -1)):
            tri = [w.at(a, z1, last), w.at(a, z1, out + 0.05), w.at(a, up, last)]
            w.m.poly(tri[::k], w.mats["trim"])


def head(c, half, foot, rise):
    """The small pointed arch over one light."""
    return [(c - half, foot), (c - half * 0.6, foot + rise * 0.62), (c, foot + rise),
            (c + half * 0.6, foot + rise * 0.62), (c + half, foot)]  # fmt: skip


def great_window(w, mid):
    """Five lights under a dense stone tracery, the middle three taller and split in two above."""
    half, foot, spring, top = 2.7, z(5.0), z(9.0), z(12.6)
    hole = pointed(mid, half, foot, spring, top, 10)
    one = 2 * half / 5
    thick = [[(mid - half + one * k, foot), (mid - half + one * k, top)] for k in range(1, 5)]
    thin = [[(mid - half, z(h)), (mid + half, z(h))] for h in (5.75, 7.0, 7.9, 9.35)]
    for k in range(5):
        c = mid - half + one * (k + 0.5)
        thin.append(head(c, one / 2, z(8.6), 0.6))
        if k in (0, 4):  # two leaves of stone, one over the other
            for h, r in ((9.4, 0.27), (10.35, 0.2)):
                thin.append([(c, z(h)), (c - r, z(h + 0.42)), (c, z(h + 0.9)), (c + r, z(h + 0.42)),
                             (c, z(h))])  # fmt: skip
        else:
            thin.append([(c, z(9.0)), (c, top)])
            for q in (c - one / 4, c + one / 4):
                thin += [head(q, one / 4, z(h), 0.32) for h in (10.3, 11.35)]
    thin.append([(mid - one * 1.5, z(10.8)), (mid + one * 1.5, z(10.8))])
    w.bars(hole, thick, 0.14, "step", 0.3, 0.12)
    w.bars(hole, thin, 0.075, "step", 0.32, 0.0)
    for wide, out in ((0.3, 0.02), (0.5, 0.1)):  # a stepped moulding
        w.surround(hole, wide, out, "trim", foot)
    w.slab(mid - half - 0.5, mid + half + 0.5, foot - 0.32, foot, 0.14, "trim")
    return hole


def gable(m):
    """The front: the great window, three small ones, a coped gable and the turret at its corner."""
    n0, n1 = SOUTH - 1.6, TOWER[1] - CORE
    w = face(m, (FRONT, n0), (FRONT, n1))
    mid = MID - n0
    low = z(-0.8)
    holes = [great_window(w, mid)]
    for d in (-2.5, 0.0, 2.5):
        h = pointed(mid + d, 0.27, z(1.55), z(2.75), z(3.05), 4)
        w.surround(h, 0.16, 0.04, "trim")
        w.bars(h, [[(mid + d, z(1)), (mid + d, z(3.2))]], 0.02, "iron", 0.25, 0.04)
        holes.append(h)
    roof = lambda s: TOP + 0.35 - abs(s - mid) * PITCH  # noqa: E731
    outline = [(0, low), (w.len, low), (w.len, roof(w.len)), (mid, roof(mid)), (0, roof(0))]
    w.skin(outline, holes, depth=0.45, glass="mist")
    stones(w, outline, holes, 1, 0.5)
    cope = LineString([(0, roof(0)), (mid, roof(mid)), (w.len, roof(w.len))])
    w.raised(cope.buffer(0.17, join_style="mitre", cap_style="flat"), "trim", 0.16, -0.45)
    back = [(s, h + 0.12) for s, h in outline[2:]]  # its back, over the roof
    m.poly([w.at(s, h, -0.52) for s, h in [*back, (w.len, z(9.5))][::-1]], GRANITE)
    w.slab(0, w.len, z(1.0), z(1.2), 0.12, "trim")
    for a, b in ((1.4, mid - 3.2), (mid + 3.2, w.len)):
        w.slab(a, b, z(8.85), z(9.02), 0.1, "trim")
    w.slab(mid - 0.17, mid + 0.17, z(13.3), z(15.1), 0.12, "trim")  # the slender niche
    w.flat(mid - 0.07, mid + 0.07, z(13.7), z(14.8), "dark", 0.13)
    turret(m, CORNER)


def turret(m, c):
    """The eight-sided turret: granite below, panelled dressed stone and a crown above."""
    c, a = at(*c), math.pi / 8 + math.atan2(E[1], E[0])
    turned(m, c, [(1.42, z(-0.8)), (1.42, z(1.05)), (1.32, z(1.2)), (1.32, z(9.4))], GRANITE, 8, a)
    turned(m, c, [(1.32, z(9.4)), (1.42, z(9.45)), (1.42, z(9.6)), (0.98, z(10.4)),
                  (0.86, z(10.5)), (0.86, z(13.7)), (1.0, z(13.8)), (1.0, z(14.0)),
                  (0.0, z(14.0))], DRESSED, 8, a)  # fmt: skip
    ribs(m, c, 0.86, a, z(10.7), z(13.6))
    crown(m, c, 0.95, a, z(13.95), z(14.9))


def ribs(m, c, r, a, z0, z1):
    """Panels between ribs on an eight-sided shaft."""
    for k in range(8):
        t = a + math.pi * k / 4
        u = (math.cos(t), math.sin(t))
        m.box((c[0] + u[0] * r, c[1] + u[1] * r), u, (0.1, 0.09), z0, z1, DRESSED)


def crown(m, c, r, a, z0, z1):
    """Eight small merlons on a shaft."""
    for k in range(8):
        t = a + math.pi * k / 4
        u = (math.cos(t), math.sin(t))
        p = (c[0] + u[0] * (r - 0.12), c[1] + u[1] * (r - 0.12))
        m.box(p, u, (0.13, 0.15), z0, z1, DRESSED)


def tower(m):
    """Four stages between stepped buttresses: the red door, the niche, the blind panels, the
    belfry with two tall louvred lights in each side; a traceried parapet and four pinnacles."""
    c, k = TOWER, CORE
    ring = [(c[0] - k, c[1] - k), (c[0] + k, c[1] - k), (c[0] + k, c[1] + k), (c[0] - k, c[1] + k)]
    for i in range(4):
        w = face(m, ring[i], ring[(i + 1) % 4])
        side, mid = i == 1, w.len / 2
        low = z(-0.8)
        holes = []
        if side:  # to Broad Street
            holes.append(door(w, mid, z(0.75)))
            niche(w, mid)
            band(w, mid)
        elif i == 2:
            with m.inferred():
                holes.append(lancet(w, mid, 0.5, z(5.4), z(7.2), z(8.0)))
        for d in (-0.92, 0.92):
            hole = pointed(mid + d, 0.66, z(16.3), z(19.7), z(20.8), 6)
            s = mid + d
            rows = [[(s - 1, z(16.5 + 0.27 * j)), (s + 1, z(16.5 + 0.27 * j))] for j in range(12)]
            w.bars(hole, rows, 0.13, "dark", 0.42, 0.0)
            heads = [[(s + q * 0.33 + 0.33 * math.cos(t), z(19.4) + 0.42 * math.sin(t))
                      for t in (math.pi * j / 6 for j in range(7))] for q in (-1, 1)]  # fmt: skip
            eye = circle(s, z(20.12), 0.24, 10)
            w.bars(hole, [[(s, z(16.3)), (s, z(19.8))], *heads, [*eye, eye[0]]], 0.09, "trim", 0.36)
            w.surround(hole, 0.17, 0.04, "trim", z(16.3))
            w.surround(hole, 0.27, 0.12, "trim", z(19.5))
            holes.append(hole)
            if side or i == 0:
                shield(w, s)
        w.skin([(0, low), (w.len, low), (w.len, CROWN), (0, CROWN)], holes, depth=0.45,
               glass="dark")  # fmt: skip
        if i in (1, 2):
            stones(w, pane(mid, mid - 0.85, low, z(15.4)), holes, 2 + i, 0.5)
        for h, t, out in ((1.0, 0.2, 0.12), (4.95, 0.16, 0.1), (9.55, 0.18, 0.14),
                          (15.5, 0.3, 0.16), (21.6, 0.3, 0.2)):  # fmt: skip
            if side and h == 1.0:  # not across the door
                w.slab(0, mid - 1.5, z(h), z(h + t), out, "trim")
                w.slab(mid + 1.5, w.len, z(h), z(h + t), out, "trim")
            else:
                w.slab(0, w.len, z(h), z(h + t), out, "trim")
        parapet(w)
        for s in (0.42, w.len - 0.42):
            buttress(w, s, 0.44, [(low, z(5.2), 0.72), (z(5.2), z(9.0), 0.62),
                                  (z(9.0), z(15.1), 0.46), (z(15.1), z(21.0), 0.3)])  # fmt: skip
            for h, out in ((9.3, 0.62), (15.4, 0.46)):  # the gablets at the steps
                tri = Polygon([(s - 0.5, z(h - 0.3)), (s + 0.5, z(h - 0.3)), (s, z(h + 0.7))])
                w.raised(tri, "trim", out + 0.06)
    m.poly([(*at(*p), CROWN - 0.9) for p in ring], FLAT)
    inner = 0.3
    for i in range(4):  # the back of the parapet
        a, b = ring[(i + 1) % 4], ring[i]
        mv = lambda p: (c[0] + (p[0] - c[0]) * (1 - inner / k),  # noqa: E731
                        c[1] + (p[1] - c[1]) * (1 - inner / k))  # fmt: skip
        w = face(m, mv(a), mv(b))
        w.flat(0, w.len, CROWN - 0.9, CROWN, "wall")
        m.poly([(*at(*b), CROWN), (*at(*a), CROWN), (*at(*mv(a)), CROWN), (*at(*mv(b)), CROWN)],
               DRESSED)  # fmt: skip
    turn = math.pi / 8 + math.atan2(E[1], E[0])
    for p in ring:
        q = at(*p)
        turned(m, q, [(0.56, z(20.7)), (0.56, z(21.7)), (0.66, z(21.8)), (0.66, z(22.05)),
                      (0.52, z(22.2)), (0.5, z(24.8)), (0.6, z(24.9)), (0.6, z(25.1)),
                      (0.0, z(25.1))], DRESSED, 8, turn)  # fmt: skip
        ribs(m, q, 0.5, turn, z(22.3), z(24.8))
        crown(m, q, 0.58, turn, z(25.1), z(25.7))


def parapet(w):
    """A dressed band with a row of small pointed panels, and low merlons."""
    w.slab(0, w.len, z(21.9), CROWN, 0.08, "trim")
    n = 8
    one = (w.len - 1.2) / n
    for k in range(n):
        s = 0.6 + one * (k + 0.5)
        p = Polygon(pointed(s, one * 0.33, z(22.15), z(22.75), z(23.1), 4))
        w.sheet(p, "wall", 0.09)
        if k % 2:
            w.slab(s - one * 0.55, s + one * 0.55, CROWN, CROWN + 0.32, 0.08, "trim", back=-0.3)
            w.flat(s - one * 0.55, s + one * 0.55, CROWN, CROWN + 0.32, "trim", -0.3)


def shield(w, s):
    """A blank panel of pale stone with stepped sides."""
    half = [(0.2, 12.85), (0.2, 13.1), (0.33, 13.1), (0.33, 13.9), (0.25, 13.9), (0.25, 14.65)]
    ring = [(s + x, z(h)) for x, h in half]
    w.raised(Polygon([*ring, *((2 * s - x, h) for x, h in ring[::-1])]), "step", 0.05)


def band(w, mid):
    """Cut letters left and right of the niche's bracket."""
    for s0, s1, text in ((0.9, mid - 0.34, "METHODIST"), (mid + 0.34, w.len - 0.9, "CHURCH")):
        w.slab(s0, s1, z(5.12), z(5.5), 0.06, "trim")
        with w.m.inferred():
            high = min(0.15, 1.25 * (s1 - s0) / len(text))
            letters.write(w, text, high, (s0 + s1) / 2, z(5.22), "dark", 0.065, 0.7)


def niche(w, mid):
    """A stone figure between a carved bracket and a pointed canopy, on a slender shaft."""
    c = lambda out: w.at(mid, 0, out)[:2]  # noqa: E731
    turn = math.pi / 8 + math.atan2(E[1], E[0])
    w.slab(mid - 0.24, mid + 0.24, z(4.75), z(5.65), 0.1, "trim")
    w.slab(mid - 0.12, mid + 0.12, z(5.65), z(6.4), 0.08, "trim")
    turned(w.m, c(0.12), [(0.06, z(6.2)), (0.3, z(6.65)), (0.34, z(6.8)), (0.0, z(6.81))], DRESSED,
           8, turn)  # fmt: skip
    w.flat(mid - 0.3, mid + 0.3, z(6.8), z(7.85), "dark", 0.02)
    robe = [(0.17, 6.8), (0.13, 7.2), (0.15, 7.45), (0.06, 7.55), (0.09, 7.65), (0.0, 7.75)]
    turned(w.m, c(0.17), [(r, z(h)) for r, h in robe], STEP, 8)
    for k in (-1, 1):
        w.slab(mid + k * 0.31 - 0.05, mid + k * 0.31 + 0.05, z(6.8), z(7.85), 0.22, "trim")
    turned(w.m, c(0.12), [(0.32, z(7.8)), (0.38, z(7.95)), (0.2, z(8.15)), (0.22, z(8.25)),
                          (0.0, z(8.85))], DRESSED, 8, turn)  # fmt: skip


def door(w, mid, foot, half=0.95, out=0.8):
    """Red doors of ribbed boards in a deep pointed arch, a lantern in it, five steps before it."""
    hole = pointed(mid, half, foot, foot + 2.1, foot + 3.35, 8)
    w.sheet(Polygon(hole), "red", -0.4)
    w.flat(mid - 0.015, mid + 0.015, foot, foot + 3.2, "iron", -0.38)
    for k in (-1, 1):
        for j in range(1, 5):
            s = mid + k * half * j / 5
            w.slab(s - 0.02, s + 0.02, foot, foot + 2.45, -0.37, "red", -0.4, under=False)
        s = mid + k * half * 0.5
        w.flat(s - 0.16, s + 0.16, foot + 1.62, foot + 1.98, "iron", -0.36)
        w.flat(s - 0.12, s + 0.12, foot + 1.66, foot + 1.94, "glass", -0.355)
        for x in (-0.04, 0.04):
            w.flat(s + x - 0.008, s + x + 0.008, foot + 1.66, foot + 1.94, "iron", -0.35)
        w.sheet(ring_of(mid + k * 0.17, foot + 1.15, 0.05, 0.085, 8), "iron", -0.355)
    c = w.at(mid, 0, -0.12)[:2]
    turned(w.m, c, [(0.05, foot + 2.3), (0.11, foot + 2.36), (0.13, foot + 2.68),
                    (0.0, foot + 2.85)], IRON, 6)  # fmt: skip
    w.m.box(c, w.u, (0.01, 0.01), foot + 2.8, foot + 3.3, IRON, top=False)
    for wide, by in ((0.2, 0.0), (0.38, 0.08), (0.55, 0.16)):
        w.surround(hole, wide, by + 0.02, "trim", foot)
    m, rows = w.m, 5
    for k in range(rows):
        w.slab(mid - half - 0.75, mid + half + 0.75, z(-0.6), foot - 0.16 * k, out + 0.32 * k,
               "step", back=0.0 if k == 0 else out + 0.32 * (k - 1), under=False)  # fmt: skip
    for s in (mid - half - 0.65, mid + half + 0.65):
        a, b = w.at(s, foot + 0.9, 0.3), w.at(s, foot + 0.2, out + 1.25)
        for low in (0.0, 0.45):
            bar(m, (*a[:2], a[2] - low), (*b[:2], b[2] - low), 0.02, IRON)
        for t in (0.0, 0.33, 0.66, 1.0):
            p = [a[i] + (b[i] - a[i]) * t for i in range(3)]
            m.box(p[:2], w.u, (0.014, 0.014), p[2] - 0.95, p[2], IRON)
    return hole


def lights(w, s, count, one, foot, spring, top):
    """Pointed lights side by side in one frame of dressed stone."""
    holes = [pointed(s + one * (k - (count - 1) / 2), one * 0.4, foot, spring, top, 3)
             for k in range(count)]  # fmt: skip
    half = one * count / 2 + 0.06
    frame = box(s - half, foot - 0.2, s + half, top + 0.18)
    w.raised(frame.difference(unary_union([Polygon(h) for h in holes])), "trim", 0.04)
    return holes


def nave(m):
    """The church behind the front: a high wall with groups of lights on each side, and before it a
    low aisle under slates on Park Street, a low flat roof to the south."""
    e0, low, eave = FRONT - 0.3, z(-0.8), TOP - EAVE * STEEP
    line = lambda e, d: (e, mid(e) + d)  # noqa: E731
    lift = lambda e, d, h: (*at(*line(e, d)), h)  # noqa: E731
    a0, a1 = AISLE
    for side, far, foot, top in ((-1, 7.5, 4.15, 4.95), (1, 7.9, 3.75, 5.05)):
        ends = ((WEST, -EAVE), (e0, -EAVE)) if side < 0 else ((a1 + 0.2, EAVE), (WEST, EAVE))
        w = face(m, *(line(*q) for q in ends))
        count, first, one = (6, 30.3, 3.72) if side < 0 else (5, a0 + 0.1, 3.8)
        near = lambda e, w=w, x=ends[0][0]: abs(e - x) * w.len / abs(ends[1][0] - ends[0][0])  # noqa: B023,E731
        holes = []
        with m.inferred():
            for k in range(count):
                holes += lights(w, near(first + one * (k + 0.5)), 3 if k % 2 else 4,
                                0.8 if k % 2 else 0.62, z(6.1), z(8.2), z(8.95))  # fmt: skip
            w.skin([(0, low), (w.len, low), (w.len, eave), (0, eave)], holes, depth=0.3)
        for k in range(count + (side > 0)):
            s = near(first + one * k)
            wide = 0.2 if side < 0 else 0.32
            w.slab(s - wide, s + wide, z(foot), z(8.9), 0.35, "wall", under=False)
            m.poly([w.at(s - wide, z(8.9), 0.38), w.at(s + wide, z(8.9), 0.38),
                    w.at(s + wide, z(9.5)), w.at(s - wide, z(9.5))], DRESSED)  # fmt: skip
        w.slab(0, w.len, eave - 0.15, eave + 0.05, 0.12, "trim")
        b0 = ANNEX[1] if side < 0 else a0
        q = [line(b0, side * far), line(a1, side * far)]
        w = face(m, *(q if side < 0 else q[::-1]))
        with m.inferred():
            holes = []
            for k in range(5):
                s = w.len * (k + 0.5) / 5
                if side < 0:
                    hole = pane(s, 0.45, z(1.7), z(3.0))
                else:
                    hole = pointed(s, 0.36, z(1.3), z(2.45), z(2.95), 3)
                w.surround(hole, 0.16, 0.04, "trim")
                holes.append(hole)
            w.skin([(0, low), (w.len, low), (w.len, z(foot)), (0, z(foot))], holes, depth=0.3)
            if side > 0:
                stones(w, pane(w.len / 2, w.len / 2, low, z(foot)), holes, 5, 0.4)
        w.slab(0, w.len, z(0.8), z(0.95), 0.08, "trim")
        out = far + 0.2
        q = [lift(ANNEX[0] if side < 0 else a0, side * out, z(foot)), lift(a1, side * out, z(foot)),
             lift(a1, side * EAVE, z(top)),
             lift(ANNEX[0] if side < 0 else a0, side * EAVE, z(top))]  # fmt: skip
        slope(m, q[:: side * -1], LEAD if side < 0 else SLATE)
        q = [(a1, side * far), (a1, side * EAVE)]  # its end
        w = face(m, *(line(*c) for c in (q if side < 0 else q[::-1])))
        ends = (foot, top) if side < 0 else (top, foot)
        m.poly([w.at(0, low), w.at(w.len, low), w.at(w.len, z(ends[1])), w.at(0, z(ends[0]))],
               GRANITE)  # fmt: skip
        q = [lift(WEST - 0.1, side * (EAVE + 0.2), eave - 0.2 * STEEP + 0.05),
             lift(e0, side * (EAVE + 0.2), eave - 0.2 * STEEP + 0.05), lift(e0, 0, TOP),
             lift(WEST - 0.1, 0, TOP)]  # fmt: skip
        slope(m, q[:: side * -1], COPPER)
    w = face(m, line(WEST, EAVE), line(WEST, -EAVE))
    m.poly([w.at(0, z(7.4)), w.at(w.len, z(7.4)), w.at(w.len, eave), w.at(EAVE, TOP - 0.02),
            w.at(0, eave)], GRANITE)  # fmt: skip
    # behind the turret, between the porch and the gable's corner
    s0, s1, e1 = SOUTH - 1.0, MID - EAVE + 0.1, PORCH[1] - 1.6
    face(m, (e1, s0), (FRONT, s0)).flat(0, FRONT - e1, low, z(9.9), "wall")
    face(m, (e1, s1), (e1, s0)).flat(0, s1 - s0, z(5), z(9.9), "wall")
    m.poly([(*at(e, n), z(9.9)) for e, n in ((e1, s0), (FRONT, s0), (FRONT, s1), (e1, s1))],
           DRESSED)  # fmt: skip


def porch(m):
    """The low south porch with the second red door, its gable to the south."""
    w0, e0, s0, n0 = PORCH
    low, eave, tip, c0 = z(-0.8), z(5.5), z(7.3), (w0 + e0) / 2
    w = face(m, (e0, s0), (e0, n0))
    hole = door(w, 1.7, z(0.75), 0.8, 0.5)
    w.skin([(0, low), (w.len, low), (w.len, eave), (0, eave)], [hole], depth=0.45)
    w.slab(0, w.len, eave - 0.2, eave, 0.12, "trim")
    with m.inferred():
        w = face(m, (w0, s0), (e0, s0))
        c = w.len / 2
        light = lancet(w, c, 0.75, z(1.8), z(3.4), z(4.5))
        w.skin([(0, low), (w.len, low), (w.len, eave), (c, tip), (0, eave)], [light], depth=0.35)
        cope = LineString([(0, eave), (c, tip), (w.len, eave)])
        m.poly([w.at(s, h, -0.29) for s, h in [(w.len, eave), (c, tip), (0, eave)]], GRANITE)
        w.raised(cope.buffer(0.14, join_style="mitre", cap_style="flat"), "trim", 0.14, -0.3)
        face(m, (w0, n0 + 1.4), (w0, s0)).flat(0, n0 + 1.4 - s0, low, eave, "wall")
    pitch = (tip - eave) / (c0 - w0)
    for k in (-1, 1):
        edge, up = c0 + k * (c0 - w0 + 0.25), eave - 0.25 * pitch
        q = [(*at(c0, n0 + 1.4), tip), (*at(c0, s0 + 0.1), tip), (*at(edge, s0 + 0.1), up),
             (*at(edge, n0 + 1.4), up)]  # fmt: skip
        slope(m, q if k > 0 else q[::-1], SLATE)


def arm(m):
    """The cross arm on Park Street, lower than the nave: a gable with a window of three lights, and
    beside it a shoulder with a red door on two steps."""
    w0, e1, n0, n1 = ARM
    peak, foot, low = 28.3, 25.5, z(-0.8)
    w = face(m, (e1, n1), (w0, n1))
    s = lambda e: e1 - e  # noqa: E731
    side, tip = z(9.1), z(12.0)
    edge = [(w.len, z(8.95)), (s(foot), z(8.95)), (s(peak), tip), (0, side)]
    window = pane(s(peak), 1.25, z(4.3), z(6.9))
    w.bars(window, [[(s(peak) + d, z(4)), (s(peak) + d, z(7))] for d in (-0.42, 0.42)]
           + [[(0, z(6.1)), (9, z(6.1))]], 0.13, "trim", 0.3, 0.08)  # fmt: skip
    w.surround(window, 0.2, 0.05, "trim")
    c, up = s(24.35), z(0.3)
    hole = pointed(c, 0.8, up, up + 1.75, up + 2.7, 5)
    w.sheet(Polygon(hole), "red", -0.26)
    w.flat(c - 0.012, c + 0.012, up, up + 2.65, "iron", -0.25)
    w.surround(hole, 0.25, 0.05, "trim", up)
    w.skin([(0, low), (w.len, low), *edge], [window, hole], depth=0.3)
    stones(w, [(0, low), (w.len, low), *edge], [window, hole], 6, 0.4)
    for k in range(2):
        w.slab(c - 1.1, c + 1.1, low, up - 0.17 * k, 0.45 + 0.35 * k, "step", under=False)
    w.raised(LineString(edge).buffer(0.13, join_style="mitre", cap_style="flat"), "trim", 0.12,
             -0.3)  # fmt: skip
    m.poly([w.at(a, h, -0.29) for a, h in edge[1:][::-1]], GRANITE)
    w.slab(0, c - 1.05, z(0.8), z(0.95), 0.08, "trim")
    face(m, (e1, n0), (e1, n1)).flat(0, n1 - n0, low, side, "wall")
    w = face(m, (w0, n1), (w0, n0))
    lean = 0.45
    top = z(8.85) + (n1 - n0) * lean
    m.poly([w.at(0, low), w.at(w.len, low), w.at(w.len, top - 0.05), w.at(0, z(8.8))], GRANITE)
    back = n1 - 0.1
    slope(m, [(*at(w0 - 0.1, back), z(8.9)), (*at(w0 - 0.1, n0), top), (*at(peak, n0), top),
              (*at(peak, back), z(8.9))], COPPER)  # fmt: skip
    for k, e in ((1, e1 + 0.2), (-1, foot - 0.1)):
        fall = z(11.75) - abs(e - peak) * 0.95
        q = [(*at(peak, back), z(11.75)), (*at(peak, n0 - 0.4), z(11.75)),
             (*at(e, n0 - 0.4), fall), (*at(e, back), fall)]  # fmt: skip
        slope(m, q if k > 0 else q[::-1], COPPER)


def group(w, s, count, foot, top, one=0.44):
    """A row of small upright lights in one frame."""
    half = count * one / 2
    hole = pane(s, half, z(foot), z(top))
    w.bars(hole, [[(s - half + one * k, z(foot)), (s - half + one * k, z(top))]
                  for k in range(1, count)], 0.09, "trim", 0.18, 0.06)  # fmt: skip
    w.slab(s - half - 0.1, s + half + 0.1, z(foot - 0.16), z(foot), 0.07, "trim")
    return hole


def south_wing(m):
    """The pale wing to the south: two storeys on a basement, a hipped roof with cut corners, a low
    flat part with an outside stair, and the brick chimney between church and wing."""
    low, top = z(-0.8), z(7.35)
    rows = {1: ((2.1, 4), (6.0, 5)), 3: ((2.1, 5),)}
    with m.inferred():
        for i, (a, b) in enumerate(zip(SOUTHWING, SOUTHWING[1:], strict=False)):
            w = face(m, a, b)
            holes = []
            for s, count in rows.get(i, ()):
                holes.append(group(w, s, count, 5.0, 6.6))
                if i == 1:
                    holes += [group(w, s, count, 1.7, 3.3), pane(s, 0.5, z(0.05), z(0.5))]
            if i in (2, 4):
                holes.append(group(w, w.len / 2, 2, 5.0 if i == 2 else 5.4, 6.6))
            w.skin([(0, low), (w.len, low), (w.len, top), (0, top)], holes, "pale", 0.22)
            w.slab(0, w.len, z(0.8), z(0.95), 0.06, "trim")
        e0, e1, n0, n1 = ANNEX
        w = face(m, (e0, n0), (e1, n0))
        w.skin(pane(w.len / 2, w.len / 2, low, z(4.75)), [group(w, 1.7, 4, 1.7, 3.3)], "pale", 0.22)
        w = face(m, (e1, n0), (e1, n1))
        hole = pane((STAIR[2] + STAIR[3]) / 2, 0.45, z(1.5), z(3.6))
        w.sheet(Polygon(hole), "red", -0.12)
        w.skin(pane(w.len / 2, w.len / 2, low, z(4.75)), [hole], "pale", 0.2)
    m.poly([(*p, z(4.7)) for p in rect(*ANNEX)], LEAD)
    for a, b in (((e0, n0), (e1, n0)), ((e1, n0), (e1, n1))):
        w = face(m, a, b)
        w.slab(-0.05, w.len + 0.05, z(4.6), z(4.85), 0.08, "trim", back=-0.2)
    peak, t = 26.2, z(11.15)
    h = z(7.3)
    ring = [(20.9, -0.3), (29.55, -0.3), (30.9, 1.05), (30.9, 5.5), (30.0, 7.2)]
    a, b = (*at(peak, 3.4), t), (*at(peak, 7.6), t)
    p = [(*at(*q), h) for q in ring]
    west = lambda e, n: (*at(e, n), h + (e - 20.9) * (t - h) / (peak - 20.9))  # noqa: E731
    for q in ([p[0], p[1], a], [p[1], p[2], a], [p[2], p[3], b, a], [p[3], p[4], b],
              [west(20.9, 2.0), p[0], a, west(22.5, 2.0)],
              [west(22.5, 7.6), west(22.5, 2.0), a, b]):  # fmt: skip
        slope(m, q, COPPER, 0.14)
    c = at(22.15, 8.3)
    m.box(c, E, (0.6, 0.6), z(7.6), z(17.2), BRICK)
    m.box(c, E, (0.68, 0.68), z(17.2), z(17.5), DRESSED, True)
    m.box(c, E, (0.28, 0.28), z(17.5), z(17.8), DARK)
    stair(m)


def stair(m):
    """The outside stair with white rails, down to the east."""
    e0, e1, n0, n1 = STAIR
    head, count = e0 + 1.1, 7
    one, rise = (e1 - head) / count, 1.6 / (count + 1)
    m.prism(rect(e0, head, n0, n1), z(-0.4), z(1.5), STEP)
    for k in range(count):
        e = head + one * k
        m.prism(rect(e, e + one, n0, n1), z(-0.4), z(1.5 - rise * (k + 1)), STEP)
    for n in (n0 + 0.05, n1 - 0.05):
        for up in (0.5, 0.95):
            bar(m, (*at(e0, n), z(1.5 + up)), (*at(head, n), z(1.5 + up)), 0.025, WHITE)
            bar(m, (*at(head, n), z(1.5 + up)), (*at(e1, n), z(up)), 0.025, WHITE)
        for e, h in ((e0 + 0.05, 1.5), (head, 1.5), ((head + e1) / 2, 0.75), (e1, 0.0)):
            m.box(at(e, n), E, (0.025, 0.025), z(h - 0.15), z(h + 0.97), WHITE)


def window_wall(w, s0, s1, foot, top, wide, high, panels=()):
    """A wall of glass in a pale metal frame, `wide` by `high` panes; `panels` are closed."""
    hole = [(s0, foot), (s1, foot), (s1, top), (s0, top)]
    one, row = (s1 - s0) / wide, (top - foot) / high
    lines = [[(s0 + one * k, foot), (s0 + one * k, top)] for k in range(1, wide)]
    lines += [[(s0, foot + row * k), (s1, foot + row * k)] for k in range(1, high)]
    w.bars(hole, lines, 0.07, "alu", 0.2, 0.07)
    for i, j in panels:
        w.flat(s0 + one * i, s0 + one * (i + 1), foot + row * j, foot + row * (j + 1), "teal",
               -0.17)  # fmt: skip
    return hole


def house(m):
    """The wing of the 1960s: rough stone with three walls of glass on Park Street, a glass hall
    between it and the church, red brick to the yard, panels on its roof."""
    w0, e0, s0, n0 = HOUSE
    low, top = z(-0.8), z(8.3)
    w = face(m, (e0, n0), (w0, n0))
    holes = [window_wall(w, c - 1.75, c + 1.75, z(0.95), z(7.5), 4, 5,
                         [(i, j) for i in range(4) for j in (0, 2) if (i + j // 2) % 4 != 1])
             for c in (2.7, 8.9, 15.0)]  # fmt: skip
    w.skin([(0, low), (w.len, low), (w.len, top), (0, top)], holes)
    stones(w, pane(w.len / 2, w.len / 2, z(0.75), top), holes, 7, 0.6)
    w.slab(0, w.len, low, z(0.75), 0.06, "step")
    for text, h in (("PARK", 6.9), ("UNITED METHODIST", 6.55), ("CHURCH", 6.2)):
        letters.write(w, text, 0.27, 5.8, z(h), "white", 0.05, 0.6 if len(text) > 9 else 1.0)
    w = face(m, (w0, n0), (w0, s0))
    with m.inferred():
        n, holes = 5, []
        for k in range(n):
            s = w.len * (k + 0.5) / n
            for foot in (1.2, 4.9):
                holes.append(group(w, s, 2, foot, foot + 1.8, 0.95))
        w.skin([(0, low), (w.len, low), (w.len, top), (0, top)], holes)
    w = face(m, (w0, s0), (SOUTHWING[0][0], s0))
    holes = [window_wall(w, c - 2.3, c + 2.3, z(5.0), z(6.7), 6, 2) for c in (3.6, 10.0, 16.4)]
    holes += [window_wall(w, c - 1.8, c + 1.8, z(1.3), z(3.0), 5, 2) for c in (3.6, 10.0)]
    w.skin([(0, low), (w.len, low), (w.len, top), (0, top)], holes, "brick")
    for s in (7.0, 13.6):  # air units
        w.slab(s - 0.4, s + 0.4, z(2.3), z(2.9), 0.4, "alu")
    with m.inferred():
        for k in range(5):
            c = w.at(14.6 + 0.95 * k, 0, 0.6)[:2]
            m.box(c, w.u, (0.32, 0.34), z(-0.15), z(0.95), TEAL if k % 2 else DARK)
    h0, h1, _, hn = HALL
    w = face(m, (h1, hn), (h0, hn))
    glass = window_wall(w, 0.1, w.len - 0.05, z(0.05), z(7.45), 5, 6)
    w.skin([(0, low), (w.len, low), (w.len, top - 0.4), (0, top - 0.4)], [glass], depth=0.2)
    door_ = w.len / 2
    for s in (door_ - 0.95, door_, door_ + 0.95):
        w.slab(s - 0.06, s + 0.06, z(0.05), z(2.4), -0.06, "alu", -0.15)
    w.slab(door_ - 1.0, door_ + 1.0, z(2.35), z(2.5), -0.06, "alu", -0.15)
    w.slab(door_ - 2.0, door_ + 2.0, z(2.7), z(2.88), 1.7, "alu")
    face(m, (h0, hn), (h0, n0)).flat(0, n0 - hn, low, top, "wall")
    m.poly([(*p, top - 0.35) for p in rect(*HOUSE)], FLAT)
    m.poly([(*p, top - 0.35) for p in rect(h0, h1, s0, hn)], FLAT)
    for a, b in (((e0, n0), (w0, n0)), ((w0, n0), (w0, s0)), ((w0, s0), (SOUTHWING[0][0], s0)),
                 ((h1, hn), (h0, hn))):  # fmt: skip
        w = face(m, a, b)
        up = top - 0.4 if a[1] == hn else top
        w.slab(-0.05, w.len + 0.05, up - 0.15, up + 0.12, 0.1, "white", back=-0.3)
    for i in range(8):
        for j in range(8):
            e, n = 1.4 + 1.9 * i, 3.6 + 2.0 * j
            p = [(*at(e, n), top - 0.2), (*at(e + 1.6, n), top - 0.2),
                 (*at(e + 1.6, n + 1.0), top + 0.1), (*at(e, n + 1.0), top + 0.1)]  # fmt: skip
            m.poly(p, PANEL)
            m.poly([p[3], p[2], (*p[2][:2], top - 0.35), (*p[3][:2], top - 0.35)], IRON)


def slanted(w, text, height, s, h, mat, out):
    """A line of letters that lean, for the name in script."""
    for t in letters.word(text, height, bold=True, face="DejaVu Serif")[0]:
        w.m.poly([w.at(s + x + 0.3 * y, h + y, out) for x, y in t], w.mats[mat])


def sign(m, a, b, g, lines):
    """A dark red board with a curved head and a gold rim between two posts with gold balls;
    `lines` writes on it. Its back is plain."""
    w = Face(m, a, b, MATS)
    c, low, high = w.len / 2, g + 0.95, g + 1.75
    head_ = [(c + (c - 0.06) * math.cos(t), high + 0.24 * math.sin(t))
             for t in (math.pi * k / 10 for k in range(11))]  # fmt: skip
    shape = Polygon([(0.06, low), (w.len - 0.06, low), *head_])
    w.raised(shape, "red", 0.04, -0.04)
    w.sheet(shape.buffer(-0.03).difference(shape.buffer(-0.06)), "gold", 0.045)
    for s in (0.0, w.len):
        p = w.at(s, 0, 0)[:2]
        m.box(p, w.u, (0.06, 0.06), g - 0.2, g + 2.05, RED)
        turned(m, p, [(0.0, g + 2.04), (0.09, g + 2.14), (0.0, g + 2.24)], GOLD, 8)
    lines(w, c, g)


def name_sign(w, c, g):
    slanted(w, "Park", 0.23, c + 0.05, g + 1.62, "gold", 0.05)
    letters.write(
        w, "UNITED METHODIST", 0.165, c, g + 1.34, "gold", 0.05, 0.84, face="DejaVu Serif"
    )
    letters.write(w, "CHURCH", 0.17, c, g + 1.08, "gold", 0.05, face="DejaVu Serif")
    b = (c - 0.95, g + 1.95)  # the badge: a cross and a flame
    w.raised(ring_of(*b, 0.0, 0.25, 16), "white", 0.07, -0.05)
    w.flat(b[0] - 0.015, b[0] + 0.015, b[1] - 0.17, b[1] + 0.17, "dark", 0.075)
    w.flat(b[0] - 0.08, b[0] + 0.1, b[1] + 0.03, b[1] + 0.06, "dark", 0.075)
    flame = [(-0.03, -0.18), (-0.02, -0.02), (-0.07, 0.17), (-0.14, 0.02), (-0.12, -0.1)]
    w.m.poly([w.at(b[0] + x, b[1] + y, 0.075) for x, y in flame], FLAME)
    w.slab(c - 0.85, c + 0.85, g + 0.62, g + 0.85, 0.03, "red", -0.03)
    letters.write(w, "Sunday Worship 10:30 AM", 0.095, c, g + 0.69, "gold", 0.035, 0.86, bold=False)


def notice(w, c, g):
    w.flat(0.2, w.len - 0.2, g + 1.03, g + 1.6, "white", 0.05)
    letters.write(w, "KIDS CORNER", 0.15, c, g + 1.69, "gold", 0.05, 0.9)
    with w.m.inferred():
        for k, text in enumerate(("BEFORE AND AFTER", "SCHOOL CHILDCARE", "GRADES K-5")):
            letters.write(w, text, 0.09, c, g + 1.43 - 0.16 * k, "red", 0.055)


def board(m, p):
    """The two signs, pavers before the doors, the lawn at the corner, and the street trees."""
    a, b = (at(FRONT + 2.3, MID + d) for d in (0.6, 3.4))
    sign(m, a, b, p.z(*a), name_sign)
    sign(m, (11.0, 126.05), (9.2, 126.75), p.z(10.1, 126.4), notice)
    for ring, mat in ((rect(56.6, 59.6, 15.9, 19.6), PAVER), (rect(55.6, 59.2, 0.4, 3.4), PAVER),
                      (rect(59.2, 60.4, 0.4, 3.4), STEP)):  # fmt: skip
        for t in cdt(Polygon(ring).segmentize(2.0)):
            m.poly([(x, y, p.z(x, y) + 0.03) for x, y in t], mat)
    dark = ("plaster", "trim_5a2f33", "#5a2f33")
    with m.inferred():
        for x, y, r, high, mat in ((8.0, 126.3, 0.7, 1.5, dark),
                                   (9.6, 125.7, 0.4, 0.6, garden.BODY),
                                   (11.9, 126.5, 0.45, 0.7, garden.BODY)):  # fmt: skip
            garden.bush(m, (x, y), p.z(x, y), r, high, mat)
        for a, b in (((32.2, 1.0), (39.4, 1.0)), ((41.0, 1.0), (48.6, 1.0))):
            a, b = (at(e, mid(e) + 7.9 + d) for e, d in (a, b))
            garden.hedge(m, a, b, p.z, 0.9, 0.75)


def trees(p):
    """Leafy trees close together along Park Street, none in the building."""
    kinds, shape = p.d["kinds"], footprint().buffer(1.0)
    oak, maple = kinds.index("PinOak"), kinds.index("RedMaple")
    out = []
    for t in p.d["trees"]:
        if shape.contains(Point(t[:2])):
            continue
        if -50 < t[0] < 12 and 126 < t[1] < 133:
            t = [*t[:4], maple if t[0] > 0 else oak]
        out.append(t)
    with_ = [(-9.5, 130.6, 13.5, 4.0), (-22.6, 130.9, 12.5, 3.8), (-34.8, 131.0, 13.0, 4.0)]
    out += [[x, y, high, r, maple] for x, y, high, r in with_]
    p.d["trees"] = out


def build(m, p):
    gable(m)
    tower(m)
    nave(m)
    porch(m)
    arm(m)
    south_wing(m)
    house(m)
    board(m, p)
    trees(p)
    with m.inferred():
        kerbside.put(p, "lamp_goose_banner", (15.0, 130.0))  # at the corner of Broad Street
