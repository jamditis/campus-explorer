"""Park United Methodist Church, 120 Broad Street (1928), with its parish house of 1965 behind.

The front is read off a photograph of 17 March 2010 (commons.wikimedia.org, Park UMC Bloomfield
jeh.JPG): the great window, the gable, the turret and every stage of the tower. Heights and roofs
are from the 2023 scan, the solar panels from the 2020 aerial. UNVERIFIED: the windows of the sides,
the transepts and the parish house, the south porch's depth, and the north side of the tower.
"""

import math

import garden
import letters
from forms import turned
from looks import material
from openings import Face, bar, circle, pane, pointed, slope
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

ID = "1289161184"
LOW = 41.42
O, E, N = (-44.04, 105.88), (0.99922, -0.03954), (0.03954, 0.99922)  # noqa: E741
FRONT = 54.6  # the front wall, metres from the west end
SOUTH, MID, HALF, TOP = 4.9, 10.5, 5.6, LOW + 15.75  # the gable: its south end, ridge, half, height
PITCH = 1.03
CORNER = (FRONT - 0.75, SOUTH - 1.3)  # the turret
TOWER, CORE = (52.9, 17.75), 2.6  # its middle and half its width between the buttresses
CROWN = LOW + 23.4  # the parapet
GRANITE = material("limestone", "#b0ada5")
DRESSED = ("concrete", "trim_c0b9aa", "#c0b9aa")
GLASS = ("glass", "window", "#2b3640")
RED = ("wood", "door_6d1f22", "#6d1f22")
DARK = ("metal", "louvre", "#3b3f40")
SLATE = ("shingle", "roof_7b8c80", "#7b8c80")
FLAT = ("roof", "roof_9a9a96", "#9a9a96")
PANEL = ("metal", "roof_1d2634", "#1d2634")
IRON = ("metal", "trim_1c1d1f", "#1c1d1f")
MATS = {"wall": GRANITE, "trim": DRESSED, "frame": DRESSED, "glass": GLASS, "red": RED,
        "dark": DARK, "iron": IRON}  # fmt: skip
PORCH = (49.4, 54.2, 0.2, 3.9)  # west, east, south, north
TRANSEPT = (22.4, 30.4, 0.2, 21.4)
HOUSE = (0.0, 22.6, 2.0, 21.2)


def at(e, n):
    return (O[0] + E[0] * e + N[0] * n, O[1] + E[1] * e + N[1] * n)


def rect(e0, e1, n0, n1):
    return [at(e0, n0), at(e1, n0), at(e1, n1), at(e0, n1)]


def footprint():
    c, k = TOWER, CORE
    parts = [(30.0, FRONT, 2.6, 18.9), (c[0] - k, c[0] + k, c[1] - k, c[1] + k), PORCH, TRANSEPT,
             HOUSE]  # fmt: skip
    turret_ = Point(*at(*CORNER)).buffer(1.25, 8)
    return unary_union([turret_, *(Polygon(rect(*r)) for r in parts)]).buffer(0.02)


def face(m, a, b):
    return Face(m, at(*a), at(*b), MATS)


def z(h):
    return LOW + h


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


def great_window(w, mid):
    """Seven lights with cusped heads, the middle three taller, roundels beside them."""
    half, foot, spring, head = 2.7, z(5.0), z(9.0), z(12.6)
    hole = pointed(mid, half, foot, spring, head, 10)
    one = 2 * half / 7
    thin, thick = [], []
    for k in range(1, 7):
        s = mid - half + one * k
        tall = k in (2, 3, 4, 5)
        (thick if k in (2, 5) else thin).append([(s, foot), (s, z(12.6) if tall else z(9.0))])
    for k in range(7):
        c = mid - half + one * (k + 0.5)
        for spring_ in (z(8.7), z(11.0)) if k in (2, 3, 4) else (z(8.7),):
            thin.append([(c - one / 2, spring_), (c - one * 0.3, spring_ + 0.33),
                         (c, spring_ + 0.52), (c + one * 0.3, spring_ + 0.33),
                         (c + one / 2, spring_)])  # fmt: skip
    for k in (2, 3, 4):  # the small lights over the three
        c = mid - half + one * (k + 0.5)
        thin.append([(c, z(9.25)), (c, z(11.0))])
    for h in (6.1, 7.0, 7.9):
        thin.append([(mid - half, z(h)), (mid + half, z(h))])
    thin.append([(mid - one * 1.5, z(10.0)), (mid + one * 1.5, z(10.0))])
    for d, h, r in ((1.8, 9.75, 0.42), (1.6, 10.72, 0.36), (1.42, 11.5, 0.2)):
        for k in (-1, 1):
            ring = circle(mid + k * d, z(h), r, 12)
            thin.append([*ring, ring[0]])
    w.bars(hole, thick, 0.2, "trim", 0.3, 0.12)
    w.bars(hole, thin, 0.11, "trim", 0.32, 0.05)
    for wide, out in ((0.3, 0.02), (0.5, 0.1)):  # a stepped moulding
        w.surround(hole, wide, out, "trim", foot)
    sill = [(mid - half - 0.5, foot), (mid + half + 0.5, foot)]
    w.slab(sill[0][0], sill[1][0], foot - 0.32, foot, 0.14, "trim")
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
    w.skin(outline, holes, depth=0.45)
    cope = LineString([(0, roof(0)), (mid, roof(mid)), (w.len, roof(w.len))])
    w.raised(cope.buffer(0.17, join_style="mitre", cap_style="flat"), "trim", 0.16, -0.45)
    back = [(s, h + 0.23) for s, h in outline[2:]]  # its back, over the roof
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
                w.slab(s - 0.3, s + 0.3, z(12.9), z(14.6), 0.05, "trim")
        w.skin([(0, low), (w.len, low), (w.len, CROWN), (0, CROWN)], holes, depth=0.45,
               glass="dark")  # fmt: skip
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


def niche(w, mid):
    w.slab(mid - 0.12, mid + 0.12, z(5.2), z(6.6), 0.12, "trim")
    w.slab(mid - 0.3, mid + 0.3, z(6.6), z(6.85), 0.32, "trim")
    w.slab(mid - 0.2, mid + 0.2, z(6.85), z(7.7), 0.08, "trim")
    top = Polygon([(mid - 0.34, z(7.7)), (mid + 0.34, z(7.7)), (mid, z(8.7))])
    w.raised(top, "trim", 0.26)


def door(w, mid, foot, half=0.95, out=0.8):
    """Red double doors in a deep pointed arch of three mouldings, and the steps before it."""
    hole = pointed(mid, half, foot, foot + 2.1, foot + 3.35, 8)
    w.sheet(Polygon(hole), "red", -0.4)
    w.flat(mid - 0.015, mid + 0.015, foot, foot + 3.2, "iron", -0.39)
    for k in (-1, 1):
        for j in range(3):
            w.flat(mid + k * 0.45 - 0.28, mid + k * 0.45 + 0.28, foot + 0.55 + 0.75 * j,
                   foot + 0.6 + 0.75 * j, "iron", -0.39)  # fmt: skip
    for wide, by in ((0.2, 0.0), (0.38, 0.08), (0.55, 0.16)):
        w.surround(hole, wide, by + 0.02, "trim", foot)
    m, rows = w.m, 4
    for k in range(rows):  # steps of stone, with a rail on each side
        w.slab(mid - half - 0.75, mid + half + 0.75, z(-0.6), foot - 0.17 * k, out + 0.32 * k,
               "trim", back=0.0 if k == 0 else out + 0.32 * (k - 1))  # fmt: skip
    for s in (mid - half - 0.65, mid + half + 0.65):
        a, b = w.at(s, foot + 0.9, 0.3), w.at(s, foot + 0.25, out + 1.05)
        bar(m, a, b, 0.022, IRON)
        for t in (0.0, 0.25, 0.5, 0.75, 1.0):
            p = [a[i] + (b[i] - a[i]) * t for i in range(3)]
            m.box(p[:2], w.u, (0.012, 0.012), p[2] - 0.95, p[2], IRON)
    return hole


def nave(m):
    """The church behind the front: a steep roof, an aisle to the south, buttressed walls."""
    w0, e0 = TRANSEPT[1] - 0.2, FRONT - 0.3
    north, aisle, wall = 18.6, 5.3, 2.7
    low, eave = z(-0.8), z(7.95)
    with m.inferred():
        for a, b, top, inner in (((w0, wall), (PORCH[0], wall), z(6.2), False),
                                 ((TOWER[0] - CORE, north), (w0, north), eave, True)):  # fmt: skip
            w = face(m, a, b)
            n = 4
            holes = []
            for k in range(n):
                s = w.len * (k + 0.5) / n
                holes.append(lancet(w, s, 0.85, z(2.2), z(4.0 if not inner else 5.2),
                                    z(5.2 if not inner else 6.7)))  # fmt: skip
            w.skin([(0, low), (w.len, low), (w.len, top), (0, top)], holes, depth=0.35)
            w.slab(0, w.len, z(1.0), z(1.2), 0.1, "trim")
            w.slab(0, w.len, top - 0.2, top + 0.05, 0.14, "trim")
            for k in range(n + 1):
                buttress(w, min(max(w.len * k / n, 0.35), w.len - 0.35), 0.35,
                         [(low, z(3.4), 0.75), (z(3.4), top - 1.0, 0.45)])  # fmt: skip
        clear = face(m, (w0, aisle), (FRONT - 0.3, aisle))
        clear.flat(0, clear.len, z(7.1), z(9.7), "wall")
    slope(m, [(*at(w0, wall - 0.25), z(6.25)), (*at(PORCH[0], wall - 0.25), z(6.25)),
              (*at(PORCH[0], aisle), z(7.4)), (*at(w0, aisle), z(7.4))], SLATE)  # fmt: skip
    s0, n1 = aisle - 0.3, north + 0.3
    slope(m, [(*at(w0, s0), TOP - (MID - s0) * 1.13), (*at(e0, s0), TOP - (MID - s0) * 1.13),
              (*at(e0, MID), TOP), (*at(w0, MID), TOP)], SLATE)  # fmt: skip
    drop = (TOP - eave - 0.05) / (n1 - MID)
    slope(m, [(*at(w0, MID), TOP), (*at(e0, MID), TOP), (*at(e0, n1), TOP - (n1 - MID) * drop),
              (*at(w0, n1), TOP - (n1 - MID) * drop)], SLATE)  # fmt: skip
    w = face(m, (w0 + 0.1, n1), (w0 + 0.1, s0))  # its end over the cross gables
    m.poly([w.at(0, z(7.9)), w.at(w.len, z(7.9)), w.at(w.len, TOP - (MID - s0) * 1.13 - 0.02),
            w.at(n1 - MID, TOP - 0.02)], GRANITE)  # fmt: skip
    # the south side of the front block, between the porch and the gable's corner
    w = face(m, (PORCH[0], SOUTH - 1.0), (FRONT, SOUTH - 1.0))
    w.flat(0, w.len, low, z(9.9), "wall")
    w = face(m, (PORCH[0], aisle), (PORCH[0], SOUTH - 1.0))
    w.flat(0, w.len, z(6), z(9.9), "wall")
    m.poly([(*at(PORCH[0], SOUTH - 1.0), z(9.9)), (*at(FRONT, SOUTH - 1.0), z(9.9)),
            (*at(FRONT, aisle), z(9.9)), (*at(PORCH[0], aisle), z(9.9))], SLATE)  # fmt: skip


def porch(m):
    """The low south porch with the second red door, its gable to the south."""
    w0, e0, s0, n0 = PORCH
    low, eave, tip, mid = z(-0.8), z(5.4), z(7.7), (w0 + e0) / 2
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
        w.raised(cope.buffer(0.14, join_style="mitre", cap_style="flat"), "trim", 0.14, -0.3)
        face(m, (w0, n0 + 1.4), (w0, s0)).flat(0, n0 + 1.4 - s0, low, eave, "wall")
    pitch = (tip - eave) / (mid - w0)
    for k in (-1, 1):
        edge, up = mid + k * (mid - w0 + 0.25), eave - 0.25 * pitch
        q = [(*at(mid, n0 + 1.4), tip), (*at(mid, s0 + 0.1), tip), (*at(edge, s0 + 0.1), up),
             (*at(edge, n0 + 1.4), up)]  # fmt: skip
        slope(m, q if k > 0 else q[::-1], SLATE)


def transept(m):
    w0, e0, s0, n0 = TRANSEPT
    low, eave, mid = z(-0.8), z(8.2), (w0 + e0) / 2
    tip = z(12.6)
    with m.inferred():
        for a, b in (((w0, s0), (e0, s0)), ((e0, n0), (w0, n0))):
            w = face(m, a, b)
            c = w.len / 2
            holes = [lancet(w, c, 1.3, z(2.6), z(6.0), z(8.4), 3)]
            w.skin([(0, low), (w.len, low), (w.len, eave), (c, tip), (0, eave)], holes, depth=0.4)
            cope = LineString([(0, eave), (c, tip), (w.len, eave)])
            w.raised(cope.buffer(0.16, join_style="mitre", cap_style="flat"), "trim", 0.14, -0.3)
            w.slab(0, w.len, z(1.0), z(1.2), 0.1, "trim")
            for s in (0.4, w.len - 0.4):
                buttress(w, s, 0.4, [(low, z(3.6), 0.8), (z(3.6), z(6.6), 0.5)])
        for a, b in (((e0, s0), (e0, n0)), ((w0, n0), (w0, s0))):
            w = face(m, a, b)
            w.flat(0, w.len, low, eave, "wall")
    pitch = (tip - eave) / (e0 - mid)
    for k in (-1, 1):
        edge, up = mid + k * (e0 - mid + 0.25), tip - (e0 - mid + 0.25) * pitch
        q = [(*at(mid, n0 - 0.1), tip), (*at(mid, s0 + 0.1), tip), (*at(edge, s0 + 0.1), up),
             (*at(edge, n0 - 0.1), up)]  # fmt: skip
        slope(m, q if k > 0 else q[::-1], SLATE)


def house(m):
    """The parish house of 1965: flat, of the same granite, with panels on its roof."""
    w0, e0, s0, n0 = HOUSE
    low, top = z(-0.8), z(8.3)
    for a, b in (((w0, s0), (e0, s0)), ((e0, n0), (w0, n0)), ((w0, n0), (w0, s0))):
        w = face(m, a, b)
        n = round(w.len / 3.6)
        holes = []
        with m.inferred():
            for k in range(n):
                s = w.len * (k + 0.5) / n
                for foot in (1.2, 4.9):
                    h = pane(s, 0.95, z(foot), z(foot + 1.8))
                    w.bars(h, [[(s, z(foot)), (s, z(foot + 2))]], 0.06, "trim", 0.25, 0.06)
                    w.slab(s - 1.05, s + 1.05, z(foot - 0.15), z(foot), 0.08, "trim")
                    holes.append(h)
            w.skin([(0, low), (w.len, low), (w.len, top), (0, top)], holes, depth=0.25)
        w.slab(-0.1, w.len + 0.1, top - 0.1, top + 0.1, 0.1, "trim", back=-0.3)
    m.poly([(*p, top - 0.35) for p in rect(*HOUSE)], FLAT)
    for i in range(8):
        for j in range(8):
            e, n = 2.2 + 1.98 * i, 3.6 + 2.0 * j
            p = [(*at(e, n), top - 0.2), (*at(e + 1.65, n), top - 0.2),
                 (*at(e + 1.65, n + 1.0), top + 0.1), (*at(e, n + 1.0), top + 0.1)]  # fmt: skip
            m.poly(p, PANEL)
            m.poly([p[3], p[2], (*p[2][:2], top - 0.35), (*p[3][:2], top - 0.35)], IRON)


def board(m, p):
    """The church's sign on the bed before the front, small evergreens along the wall."""
    w = face(m, (FRONT + 2.3, MID + 0.1), (FRONT + 2.3, MID + 2.9))
    g = p.z(*at(FRONT + 2.3, MID + 1.5))
    back = Face(m, w.at(w.len, 0, 0)[:2], w.at(0, 0, 0)[:2], MATS)
    for f in (w, back):
        f.slab(0.0, w.len, g + 0.85, g + 2.05, 0.05, "red")
        for h in (g + 0.92, g + 1.95):
            f.flat(0.08, w.len - 0.08, h, h + 0.03, "trim", 0.055)
        letters.write(f, "PARK", 0.24, w.len / 2, g + 1.65, "trim", 0.056)
        letters.write(f, "UNITED METHODIST", 0.155, w.len / 2, g + 1.34, "trim", 0.056)
        letters.write(f, "CHURCH", 0.2, w.len / 2, g + 1.04, "trim", 0.056)
    for s in (-0.06, w.len + 0.06):
        m.box(w.at(s, 0, 0)[:2], w.u, (0.06, 0.06), g - 0.2, g + 2.2, RED)
    with m.inferred():
        garden.bed(m, rect(FRONT + 0.35, FRONT + 2.9, SOUTH + 0.3, TOWER[1] - CORE - 0.4), p.z)
        for n, r, high in ((5.9, 0.75, 1.7), (7.3, 0.55, 0.8), (8.7, 0.5, 0.75), (10.0, 0.5, 0.7),
                           (13.4, 0.5, 0.8), (14.5, 0.55, 1.9)):  # fmt: skip
            c = at(FRONT + 1.15, n)
            garden.bush(m, c, p.z(*c), r, high)


def build(m, p):
    gable(m)
    tower(m)
    nave(m)
    porch(m)
    transept(m)
    house(m)
    board(m, p)
