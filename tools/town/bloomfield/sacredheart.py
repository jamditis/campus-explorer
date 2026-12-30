"""Sacred Heart Church, 72 Broad Street (Jeremiah O'Rourke, 1892), at the corner of Liberty Street.

The front is read off two photographs (commons.wikimedia.org: Bloomfield Historic District - Sacred
Heart Church.jpg, taken from the green nearly square to the front, which also shows gold brick
in the fields of the gable, the north tower and the belfry between red-brown frames;
Sacred Heart RCC Bloomfield
jeh.JPG): both towers, the gable, the great arch with its three lights, the doors. The scale is from
the height of the gable in the 2023 scan; place and roofs are from the scan and the 2020 aerial.
So are the eaves and tips of both towers. UNVERIFIED: the side and rear windows, the depth of the
forecourt, the statue's place.
"""

import math

from forms import turned
from looks import material
from openings import Face, arch, circle, pane, ring_of, slope
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

ID = "1238417689"
LOW = 40.96
O, E, N = (-71.98, -84.72), (0.98644, -0.16412), (0.16412, 0.98644)  # noqa: E741
FRONT, MID = 56.2, 12.6  # the front wall, the ridge
RIDGE, PITCH = 17.9, 0.97
TALL = (FRONT - 1.35, 5.9, 2.7)  # the great tower: middle (e, n), half its width
SMALL = (FRONT - 2.4, 19.55, 2.4)
FLOOR = 1.6  # the doors, over the pavement
SOUTH, NORTH = 3.4, 21.8  # the nave's walls
BRICK = material("brick", "#99694f")
TAN = material("brick", "#b98f57")
RED = material("brick", "#854a3b")
STONE = ("square_block", "wall_limestone_a08f84", "#a08f84")
TRIM = ("concrete", "trim_a89a8c", "#a89a8c")
SLATE = ("shingle", "roof_66706f", "#66706f")
COPPER = ("metal", "trim_7f9a8c", "#7f9a8c")
GLASS = ("glass", "window", "#2b3640")
LEAF = ("wood", "door_54231f", "#54231f")
DARK = ("metal", "louvre", "#3b3f40")
FRAME = ("metal", "trim_2d3032", "#2d3032")
FLAT = ("roof", "roof_4a4b4c", "#4a4b4c")
STEP = ("concrete", "trim_a9a297", "#a9a297")
MATS = {"wall": BRICK, "tan": TAN, "red": RED, "trim": TRIM, "stone": STONE, "glass": GLASS,
        "door": LEAF, "dark": DARK, "frame": FRAME, "copper": COPPER}  # fmt: skip


def at(e, n):
    return (O[0] + E[0] * e + N[0] * n, O[1] + E[1] * e + N[1] * n)


def z(h):
    return LOW + h


def rect(e0, e1, n0, n1):
    return [at(e0, n0), at(e1, n0), at(e1, n1), at(e0, n1)]


def face(m, a, b):
    return Face(m, at(*a), at(*b), MATS)


SHAPES = {"nave": (5.0, FRONT, SOUTH, NORTH), "tall": (50.0, FRONT + 1.35, 3.2, 8.6),
          "south": (14.0, 33.0, 0.4, SOUTH),
          "north": (3.5, 39.0, NORTH, 40.5), "cross": (24.0, 34.6, 0.4, 25.6),
          "porch": (51.6, 56.0, NORTH, 26.4), "court": (FRONT, FRONT + 6.4, 3.0, 22.4)}  # fmt: skip


def footprint():
    return unary_union([Polygon(rect(*r)) for r in SHAPES.values()]).buffer(0.02)


def light(w, s, half, foot, head, hood=0.3, glass=None, rows=0.55, mat="red"):
    """A round-headed window with a hood of red brick and a stone sill."""
    hole = arch(s, half, z(foot), z(head), 8)
    n = max(1, round((head - half - foot) / rows))
    lines = [[(s - half, z(foot + (head - half - foot) * k / n)),
              (s + half, z(foot + (head - half - foot) * k / n))]
             for k in range(1, n + 1)]  # fmt: skip
    if half > 0.35:
        lines.append([(s, z(foot)), (s, z(head))])
    w.bars(hole, lines, 0.04, "frame", 0.28, 0.05)
    if hood:
        band = ring_of(s, z(head - half), half, half + hood)
        cut = box(s - 9, z(head - half) - 0.02, s + 9, z(head + 9))
        w.raised(band.intersection(cut), mat, 0.05)
    w.slab(s - half - 0.12, s + half + 0.12, z(foot - 0.16), z(foot), 0.08, "trim")
    return hole


def door(w, s, half, head, hoods):
    """A pair of panelled doors under a light, in stepped round arches of red brick."""
    hole = arch(s, half, z(FLOOR), z(head), 10)
    top = head - half
    w.sheet(Polygon(pane(s, half, z(FLOOR), z(top))), "door", -0.34)
    w.flat(s - 0.02, s + 0.02, z(FLOOR), z(top), "frame", -0.33)
    for k in (-0.5, 0.5):
        for j in range(3):
            c, h = s + k * half, FLOOR + 0.35 + (top - FLOOR) * 0.31 * j
            w.sheet(LineString(pane(c, half * 0.3, z(h), z(h + 0.6)) + [(c - half * 0.3, z(h))])
                    .buffer(0.02), "frame", -0.32)  # fmt: skip
    w.slab(s - half, s + half, z(top), z(top + 0.14), -0.24, "trim", back=-0.4)
    for i, wide in enumerate(hoods):
        r0 = half + sum(hoods[:i])
        ring = ring_of(s, z(top), r0, r0 + wide)
        w.raised(ring.intersection(box(s - 9, z(top), s + 9, z(99))), "red" if i % 2 else "trim",
                 0.05 + 0.05 * i)  # fmt: skip
    return hole


def spire(m, c, half, z0, z1, dormers, cross):
    """A slate pyramid with a flared foot, a louvred dormer in each side, a cross on top."""
    turn, q = math.pi / 4 + math.atan2(E[1], E[0]), math.sqrt(2)
    p = at(*c)
    turned(m, p, [((half - 0.1) * q, z(z0) - 0.12), ((half + 0.22) * q, z(z0)),
                  ((half - 0.02) * q, z(z0 + 0.6)), (0.07, z(z1))], SLATE, 4, turn)  # fmt: skip
    if dormers:
        for i in range(4):
            a = math.atan2(E[1], E[0]) + math.pi / 2 * i
            f = (math.cos(a), math.sin(a))
            u = (-f[1], f[0])
            h, r = z0 + 1.7, half * (1 - 1.75 / (z1 - z0)) + 0.12
            pt = lambda s, o, y, f=f, u=u: (p[0] + f[0] * o + u[0] * s,  # noqa: E731
                                            p[1] + f[1] * o + u[1] * s, z(y))  # fmt: skip
            w, tip, back = 0.36, h + 1.55, r - 1.0
            m.poly([pt(-w, r, h), pt(w, r, h), pt(w, r, h + 0.8), pt(0, r, tip),
                    pt(-w, r, h + 0.8)], DARK)  # fmt: skip
            for k in (-1, 1):
                side = [pt(k * w, r, h), pt(k * w, back, h), pt(k * w, back, h + 0.8),
                        pt(k * w, r, h + 0.8)]  # fmt: skip
                roof = [pt(k * (w + 0.12), r + 0.12, h + 0.68), pt(k * (w + 0.12), back, h + 0.68),
                        pt(0, back, tip + 0.08), pt(0, r + 0.12, tip + 0.08)]  # fmt: skip
                m.poly(side if k > 0 else side[::-1], SLATE)
                m.poly(roof if k > 0 else roof[::-1], COPPER)
                m.poly(roof[::-1] if k > 0 else roof, COPPER)
    turned(m, p, [(0.0, z(z1 - 0.15)), (0.16, z(z1)), (0.0, z(z1 + 0.2))], COPPER, 8)
    m.box(p, N, (0.06, 0.05), z(z1), z(z1 + cross), COPPER)
    m.box(p, N, (cross * 0.33, 0.05), z(z1 + cross * 0.58), z(z1 + cross * 0.66), COPPER, True)


def corbels(w, h, s0, s1, mat="red"):
    """A row of small brick corbels under a band."""
    n = round((s1 - s0) / 0.42)
    for k in range(n):
        s = s0 + (s1 - s0) * (k + 0.5) / n
        w.slab(s - 0.09, s + 0.09, z(h), z(h + 0.45), 0.13, mat)
    w.slab(s0, s1, z(h + 0.45), z(h + 0.62), 0.15, mat)


def tall(m):
    """The great tower, 34 m of brick: door, a pair of lights, two slits, the belfry, the spire."""
    ce, cn, h = TALL
    ring = [(ce - h, cn - h), (ce + h, cn - h), (ce + h, cn + h), (ce - h, cn + h)]
    # drawn to 32.2 m from the photographs; the scan has the eaves at 34.3 m and the tip at 45
    v = lambda h: h if h <= FLOOR else FLOOR + (h - FLOOR) * 1.069  # noqa: E731
    y = lambda h: z(v(h))  # noqa: E731
    top = 32.2
    for i in range(4):
        w = face(m, ring[i], ring[(i + 1) % 4])
        mid, street = w.len / 2, i in (0, 1)
        holes = [arch(mid, 1.04, y(24.1), y(28.6), 10)]
        rows = [[(mid - 2, y(24.2 + 0.24 * k)), (mid + 2, y(24.2 + 0.24 * k))] for k in range(19)]
        w.bars(holes[0], [*rows, [(mid, y(24)), (mid, y(29))]], 0.12, "dark", 0.4, 0.09)
        ring_ = ring_of(mid, y(28.6) - 1.04, 1.04, 1.6)
        ring_ = ring_.intersection(box(-9, y(28.6) - 1.1, 99, y(99)))
        w.raised(ring_, "red", 0.06)
        if street:
            holes += [light(w, mid, 0.4, v(16.4), v(21.2)), light(w, mid, 0.4, v(12.3), v(14.5))]
            holes += [light(w, mid + d, 0.4, v(6.5), v(9.4)) for d in (-0.72, 0.72)]
        else:
            holes += [light(w, mid, 0.4, v(19.0), v(21.2))]
        if i == 1:
            holes.append(door(w, mid, 1.0, 4.5, (0.18, 0.32, 0.12)))
        w.skin([(0, y(-0.8)), (w.len, y(-0.8)), (w.len, y(top)), (0, y(top))], holes, depth=0.4)
        for s in (0.0, w.len - 0.72):  # the belfry's corner strips
            w.slab(s, s + 0.72, y(23.6), y(30.2), 0.1, "wall")
        panel = Polygon([(0.72, y(23.7)), (w.len - 0.72, y(23.7)), (w.len - 0.72, y(30.0)),
                         (0.72, y(30.0))])  # fmt: skip
        w.sheet(panel.difference(Polygon(holes[0]).buffer(0.02)), "tan", 0.02)
        w.slab(0, 0.95, y(27.45), y(27.62), 0.12, "red")
        w.slab(w.len - 0.95, w.len, y(27.45), y(27.62), 0.12, "red")
        corbels(w, v(29.6), 0.72, w.len - 0.72)
        for h0, h1, out, mat in ((-0.8, 1.5, 0.2, "stone"), (22.6, 22.85, 0.12, "red"),
                                 (23.4, 23.7, 0.18, "red"), (30.9, 31.2, 0.16, "red"),
                                 (31.7, 32.2, 0.24, "wall")):  # fmt: skip
            if i == 1 and h0 < 0:
                w.slab(0, mid - 1.65, y(h0), y(h1), out, mat)
                w.slab(mid + 1.65, w.len, y(h0), y(h1), out, mat)
            else:
                w.slab(0, w.len, y(h0), y(h1), out, mat)
        for s, k in ((0.0, 1), (w.len, -1)):  # the wider foot, stepped off in brick
            a, b = sorted((s, s + k * 0.75))
            w.slab(a, b, y(1.5), y(11.6), 0.24, "wall", under=False)
            for j in range(4):
                w.slab(a, b, y(11.6 + 0.35 * j), y(11.95 + 0.35 * j), 0.22 - 0.05 * j, "wall")
    spire(m, (ce, cn), h, v(top), 45.0, True, 1.9)


def small(m):
    """The lower tower to the north under its own slate pyramid."""
    ce, cn, h = SMALL
    ring = [(ce - h, cn - h), (ce + h, cn - h), (ce + h, cn + h), (ce - h, cn + h)]
    for i in range(4):
        w = face(m, ring[i], ring[(i + 1) % 4])
        mid, top = w.len / 2, 15.4
        holes = [light(w, mid + d, 0.38, 10.0, 12.4) for d in (-0.62, 0.62)]
        if i in (1, 2):
            holes += [light(w, mid + d, 0.38, 6.4, 8.4) for d in (-0.62, 0.62)]
        if i == 1:
            holes.append(door(w, mid, 0.95, 4.4, (0.18, 0.3, 0.12)))
        w.skin([(0, z(-0.8)), (w.len, z(-0.8)), (w.len, z(top)), (0, z(top))], holes, "tan",
               depth=0.4, reveal="wall")  # fmt: skip
        lower = box(0, z(-0.8), w.len, z(5.6))
        w.sheet(lower.difference(unary_union([Polygon(h) for h in holes])), "wall", 0.02)
        for s in (0.0, w.len - 0.62):  # red-brown strips frame the gold fields
            w.slab(s, s + 0.62, z(5.6), z(14.4), 0.1, "wall")
        w.slab(0, w.len, z(14.6), z(15.0), 0.06, "wall")
        corbels(w, 13.5, 0.62, w.len - 0.62)
        for h0, h1, out in ((9.3, 9.5, 0.1), (14.4, 14.6, 0.12), (15.0, 15.4, 0.2)):
            w.slab(0, w.len, z(h0), z(h1), out, "red" if h1 < 16 else "wall")
    spire(m, (ce, cn), h, 15.4, 22.0, False, 1.0)


def gable(m):
    """Between the towers: three doors, four small lights, the great arch and its three windows."""
    n0, n1 = TALL[1] + TALL[2], SMALL[1] - SMALL[2]
    w = face(m, (FRONT - 0.25, n0), (FRONT - 0.25, n1))
    mid = MID - n0
    roof = lambda s: 18.6 - abs(s - mid) * 1.02  # noqa: E731
    holes = [light(w, mid + 1.5 * k, 0.45, 8.7, 11.5 if k else 12.9, 0.26) for k in (-1, 0, 1)]
    holes += [light(w, mid + d, 0.3, 6.35, 7.4, 0.18) for d in (-1.35, -0.45, 0.45, 1.35)]
    holes += [door(w, mid, 1.35, 5.1, (0.2, 0.34, 0.14)), light(w, mid, 0.33, 14.6, 15.8, 0.24)]
    outline = [(0, z(-0.8)), (w.len, z(-0.8)), (w.len, z(roof(w.len))), (mid, z(18.6)),
               (0, z(roof(0)))]  # fmt: skip
    w.skin(outline, holes, "tan", depth=0.4, reveal="wall")
    cut = unary_union([Polygon(h).buffer(0.3) for h in holes])
    lower = box(0, z(-0.8), w.len, z(6.0)).difference(unary_union([Polygon(h) for h in holes]))
    w.sheet(lower, "wall", 0.015)
    field = unary_union([ring_of(mid, z(10.9), 0.0, 3.0).intersection(box(-9, z(10.9), 99, z(99))),
                         box(mid - 3.0, z(8.4), mid + 3.0, z(10.9))])  # fmt: skip
    w.sheet(field.difference(cut), "tan", 0.02)
    for r0, r1, mat, out in ((3.0, 3.3, "red", 0.1), (3.3, 3.5, "trim", 0.06)):
        w.raised(ring_of(mid, z(10.9), r0, r1, 40).intersection(box(-9, z(10.9), 99, z(99))), mat,
                 out)  # fmt: skip
    upper = Polygon([(0.3, z(roof(0.3) - 1.0)), (mid, z(17.3)),
                     (w.len - 0.3, z(roof(w.len) - 0.7))])  # fmt: skip
    upper = upper.difference(ring_of(mid, z(10.9), 0.0, 3.5, 40).union(cut))
    w.sheet(upper, "tan", 0.02)
    rake = LineString([(0, z(roof(0))), (mid, z(18.6)), (w.len, z(roof(w.len)))])
    w.raised(rake.buffer(0.95, join_style="mitre", cap_style="flat").intersection(
        Polygon(outline).buffer(0.05)), "red", 0.14)  # fmt: skip
    w.raised(rake.buffer(0.12, join_style="mitre", cap_style="flat"), "trim", 0.24, -0.4)
    m.poly([w.at(s, h, -0.48) for s, h in outline[2:][::-1]], BRICK)  # its back, over the roof
    for h0 in (8.1, 6.0):
        w.slab(0, w.len, z(h0), z(h0 + 0.2), 0.12, "red")
    p = at(FRONT - 0.3, MID)
    m.box(p, N, (0.07, 0.06), z(18.6), z(20.3), COPPER)
    m.box(p, N, (0.48, 0.06), z(19.5), z(19.66), COPPER, True)


def body(m):
    """The nave, the cross gables, the round end and the low wings."""
    e1, e0 = FRONT - 0.5, 5.0
    c0, c1 = SHAPES["cross"][:2]
    eave_s, eave_n = RIDGE - (MID - SOUTH) * PITCH, RIDGE - (NORTH - MID) * PITCH
    with m.inferred():
        for a, b, eave in (((e0, SOUTH), (e1 - 3.5, SOUTH), eave_s), ((e1 - 4, NORTH), (e0, NORTH),
                                                                  eave_n)):  # fmt: skip
            w = face(m, a, b)
            n = round(w.len / 4.2)
            holes = [light(w, w.len * (k + 0.5) / n, 0.62, 4.0, 7.4) for k in range(n)]
            w.skin([(0, z(-0.8)), (w.len, z(-0.8)), (w.len, z(eave)), (0, z(eave))], holes,
                   depth=0.3)  # fmt: skip
            w.slab(0, w.len, z(-0.8), z(1.2), 0.12, "stone")
            corbels(w, eave - 0.75, 0, w.len)
            for k in range(n + 1):
                s = min(max(w.len * k / n, 0.3), w.len - 0.3)
                w.slab(s - 0.3, s + 0.3, z(-0.8), z(eave - 1.0), 0.25, "wall")
        face(m, (FRONT - 0.7, 17), (FRONT - 0.7, 9)).flat(0, 1, z(5), z(6), "wall")
        w = face(m, (e0, NORTH), (e0, SOUTH))
        w.skin([(0, z(-0.8)), (w.len, z(-0.8)), (w.len, z(eave_s)), (w.len - MID + SOUTH, z(RIDGE)),
                (0, z(eave_n))], [])  # fmt: skip
        turned(m, at(e0, MID), [(5.2, z(-0.8)), (5.2, z(9.5))], BRICK, 20)  # the round end
        turned(m, at(e0, MID), [(5.0, z(9.4)), (5.5, z(9.4)), (0.0, z(13.6))], SLATE, 20)
        for a, b in (((c0, 0.4), (c1, 0.4)), ((c1, 25.6), (c0, 25.6))):
            w = face(m, a, b)  # the cross gables
            c, eave, tip = w.len / 2, 9.2, 15.0
            holes = [light(w, c + d, 0.55, 4.2, 9.0 if d == 0 else 8.0) for d in (-1.7, 0.0, 1.7)]
            holes.append(circle(c, z(11.6), 0.75, 16))
            w.raised(ring_of(c, z(11.6), 0.75, 1.05), "red", 0.05)
            w.skin([(0, z(-0.8)), (w.len, z(-0.8)), (w.len, z(eave)), (c, z(tip)), (0, z(eave))],
                   holes, depth=0.3)  # fmt: skip
            rake = LineString([(0, z(eave)), (c, z(tip)), (w.len, z(eave))])
            w.raised(rake.buffer(0.15, join_style="mitre", cap_style="flat"), "trim", 0.16, -0.3)
        for a, b in (((c1, 0.4), (c1, 25.6)), ((c0, 25.6), (c0, 0.4))):
            w = face(m, a, b)
            w.flat(0, w.len, z(-0.8), z(9.2), "wall")
    for k in (-1, 1):
        far = SOUTH - 0.4 if k < 0 else NORTH + 0.4
        up = RIDGE - abs(MID - far) * PITCH
        q = [(*at(e0 - 0.3, far), z(up)), (*at(e1, far), z(up)), (*at(e1, MID), z(RIDGE)),
             (*at(e0 - 0.3, MID), z(RIDGE))]  # fmt: skip
        slope(m, q if k < 0 else q[::-1], SLATE)
        mid, half = (c0 + c1) / 2, (c1 - c0) / 2 + 0.3
        low = 15.05 - half * 1.095
        q = [(*at(mid, 25.5), z(15.05)), (*at(mid, 0.5), z(15.05)),
             (*at(mid + k * half, 0.5), z(low)), (*at(mid + k * half, 25.5), z(low))]  # fmt: skip
        slope(m, q if k > 0 else q[::-1], SLATE)


def wings(m):
    """The low flat buildings: the tan brick hall to the north, the lean-to on Liberty Street."""
    with m.inferred():
        e0, e1, n0, n1 = SHAPES["north"]
        face(m, (e0, n0), (5.2, n0)).flat(0, 5.2 - e0, z(-0.8), z(7.3), "tan")
        for a, b in (((e1, n0), (e1, n1)), ((e1, n1), (e0, n1)), ((e0, n1), (e0, n0))):
            w = face(m, a, b)
            n = max(2, round(w.len / 3.4))
            holes = []
            for k in range(n):
                s = w.len * (k + 0.5) / n
                for foot in (1.3, 4.3):
                    h = pane(s, 0.8, z(foot), z(foot + 1.5))
                    w.bars(h, [[(s, z(foot)), (s, z(foot + 2))]], 0.06, "frame", 0.2, 0.05)
                    w.slab(s - 0.9, s + 0.9, z(foot - 0.14), z(foot), 0.07, "trim")
                    holes.append(h)
            box_ = [(0, z(-0.8)), (w.len, z(-0.8)), (w.len, z(7.3)), (0, z(7.3))]
            w.skin(box_, holes, "tan", depth=0.2)
            w.slab(-0.06, w.len + 0.06, z(7.1), z(7.35), 0.08, "trim", back=-0.3)
        m.poly([(*p, z(6.95)) for p in rect(e0, e1, n0, n1)], FLAT)
        e0, e1, n0, n1 = SHAPES["south"]
        for a, b in (((e0, n0), (e1, n0)), ((e0, n1), (e0, n0)), ((e1, n0), (e1, n1))):
            w = face(m, a, b)
            n = round(w.len / 3.2)
            holes = [light(w, w.len * (k + 0.5) / n, 0.45, 1.6, 3.5, 0.22) for k in range(n)]
            w.skin([(0, z(-0.8)), (w.len, z(-0.8)), (w.len, z(4.6)), (0, z(4.6))], holes,
                   depth=0.25)  # fmt: skip
    slope(m, [(*at(e0 - 0.2, n0 - 0.3), z(4.5)), (*at(e1 + 0.2, n0 - 0.3), z(4.5)),
              (*at(e1 + 0.2, n1), z(6.2)), (*at(e0 - 0.2, n1), z(6.2))], SLATE)  # fmt: skip


def side_porch(m):
    """The low hipped porch at the north tower's side."""
    e0, e1, n0, n1 = SHAPES["porch"]
    with m.inferred():
        for a, b in (((e1, n0), (e1, n1)), ((e1, n1), (e0, n1)), ((e0, n1), (e0, n0))):
            w = face(m, a, b)
            holes = [light(w, w.len / 2 + d, 0.4, 2.4, 4.6, 0.25) for d in (-0.7, 0.7)]
            w.skin([(0, z(-0.8)), (w.len, z(-0.8)), (w.len, z(6.0)), (0, z(6.0))], holes, depth=0.3)
            w.slab(-0.1, w.len + 0.1, z(5.8), z(6.05), 0.14, "red")
    lift = lambda e, n, h: (*at(e, n), z(h))  # noqa: E731
    o, mid = 0.25, (e0 + e1) / 2
    a, b, c, d = (lift(e0 - o, n0, 5.9), lift(e1 + o, n0, 5.9), lift(e1 + o, n1 + o, 5.9),
                  lift(e0 - o, n1 + o, 5.9))  # fmt: skip
    top, end = lift(mid, n0, 8.0), lift(mid, n1 - 1.8, 8.0)
    for q in ([b, c, end, top], [c, d, end], [d, a, top, end]):
        slope(m, q, SLATE, 0.1)


def court(m):
    """The landing before the doors, broad steps, the walls of rough stone and the lamps."""
    e0, _, n0, n1 = SHAPES["court"]
    land, rows, tread = 2.6, 9, 0.34
    rise = (FLOOR + 0.02) / rows
    with m.inferred():
        m.prism(rect(e0 - 0.6, e0 + land, n0 + 0.4, n1 - 0.4), z(-0.8), z(FLOOR), STEP)
        for k in range(rows - 1):
            e = e0 + land + tread * k
            m.prism(rect(e, e + tread + 0.02, n0 + 1.0, n1 - 1.0), z(-0.8),
                    z(FLOOR - rise * (k + 1)), STEP)  # fmt: skip
        run = land + tread * (rows - 1)
        for n in (n0, MID - 4.6, MID + 3.8, n1 - 0.8):
            back = e0 + (0.2 if n in (n0, n1 - 0.8) else land)
            m.prism(rect(back, e0 + run, n, n + 0.8), z(-0.8), z(FLOOR + 0.55), STONE)
            m.prism(rect(back - 0.05, e0 + run + 0.06, n - 0.06, n + 0.86), z(FLOOR + 0.55),
                    z(FLOOR + 0.72), TRIM, True)  # fmt: skip
        for n in (MID - 4.2, MID + 4.2):  # lamps on the walls
            c = at(e0 + run - 0.5, n)
            m.box(c, E, (0.05, 0.05), z(FLOOR + 0.7), z(FLOOR + 3.5), FRAME)
            for s in (-0.4, 0.0, 0.4):
                g = (c[0] + N[0] * s, c[1] + N[1] * s)
                up = [(r, z(FLOOR + h)) for r, h in ((0.05, 3.45), (0.16, 3.6), (0.16, 3.75),
                                                    (0.0, 3.92))]  # fmt: skip
                turned(m, g, up, ("glass", "lamp_globe", "#f3eedf"), 8)
            m.box(c, N, (0.42, 0.03), z(FLOOR + 3.38), z(FLOOR + 3.45), FRAME, True)
        c = at(47.6, 0.2)  # Father Nardiello
        m.box(c, E, (0.5, 0.5), z(-0.4), z(1.3), STONE)
        robe = [(0.36, 1.3), (0.3, 1.5), (0.25, 2.2), (0.29, 2.62), (0.2, 2.8), (0.08, 2.86),
                (0.13, 2.98), (0.11, 3.1), (0.0, 3.16)]  # fmt: skip
        turned(m, c, [(r, z(h)) for r, h in robe], COPPER, 12)


def build(m, _p):
    tall(m)
    small(m)
    gable(m)
    body(m)
    wings(m)
    side_porch(m)
    court(m)
