"""Sacred Heart Church, 72 Broad Street (Jeremiah O'Rourke, 1892), at the corner of Liberty Street.

The front is read off two photographs (commons.wikimedia.org: Bloomfield Historic District - Sacred
Heart Church.jpg, taken from the green nearly square to the front, which also shows gold brick
in the fields of the gable, the north tower and the belfry between red-brown frames;
Sacred Heart RCC Bloomfield
jeh.JPG): both towers, the gable, the great arch with its three lights, the doors. The scale is from
the height of the gable in the 2023 scan; place and roofs are from the scan and the 2020 aerial.
So are the eaves and tips of both towers, the round end, the aisles, the sacristy and the wing
north of the nave. The sides, the colours and the planting are as seen by eye in October 2026.
UNVERIFIED: the sizes of the side windows, the wing's windows, the walls between nave and wing, the
gabled porch beside the south aisle, the places of the plants, the benches and the cross.
"""

import math

import civic
import garden
from forms import turned
from letters import write
from looks import material
from openings import Face, arch, bar, pane, ring_of, slope
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapes import cdt

ID = "1238417689"
LOW = 40.96
O, E, N = (-71.98, -84.72), (0.98644, -0.16412), (0.16412, 0.98644)  # noqa: E741
FRONT, MID = 56.2, 13.0  # the front wall, the ridge
RIDGE, PITCH = 18.1, 1.03
TALL = (FRONT - 1.35, 5.9, 2.7)  # the great tower: middle (e, n), half its width
SMALL = (FRONT - 2.4, 19.55, 2.4)
FLOOR = 0.8  # the terrace before the doors
SOUTH, NORTH = 4.0, 22.2  # the nave's walls
HALF, WEST, BREAK = 5.0, 5.2, 11.0  # the choir: half its width, the round end's middle, the nave
RED_END = 34.5  # west of the first bays the brick is tan
ARMS = (24.0, 34.2, 3.7, 22.6)  # the cross arms
BRICK = material("brick", "#8f6350")
TAN = material("brick", "#b9965f")
RED = material("brick", "#7c4738")
STONE = ("square_block", "wall_limestone_a08f84", "#a08f84")
TRIM = ("concrete", "trim_a89a8c", "#a89a8c")
ROUGH = ("square_block", "wall_a38778", "#a38778")  # the pink-brown stones of the base
SILL = ("concrete", "trim_6f5044", "#6f5044")
CREAM = ("plaster", "trim_efe6cf", "#efe6cf")
WHITE = ("roof", "roof_dcdcd6", "#dcdcd6")
WOOD = ("wood", "trim_7a5a3c", "#7a5a3c")
POSTER = ("plaster", "trim_9c2230", "#9c2230")
LEAVES = ("foliage", "leaf_silver", "#9aa690")
GUTTER = ("metal", "trim_6f7a72", "#6f7a72")
PALE = ("concrete", "trim_e4e0d6", "#e4e0d6")
SLATE = ("shingle", "roof_66706f", "#66706f")
SEAMED = ("metal", "roof_45484b", "#45484b")  # the great spire, photograph of October 2024
COPPER = ("metal", "trim_7f9a8c", "#7f9a8c")
GLASS = ("glass", "window", "#2b3640")
LEAF = ("wood", "door_5b3038", "#5b3038")
DARK = ("metal", "louvre", "#3b3f40")
FRAME = ("metal", "trim_2d3032", "#2d3032")
FLAT = ("roof", "roof_4a4b4c", "#4a4b4c")
STEP = ("concrete", "trim_a9a297", "#a9a297")
MATS = {"wall": BRICK, "tan": TAN, "red": RED, "trim": TRIM, "stone": STONE, "glass": GLASS,
        "door": LEAF, "dark": DARK, "frame": FRAME, "copper": COPPER,
        "rough": ROUGH, "sill": SILL, "cream": CREAM, "gutter": GUTTER,
        "poster": POSTER}  # fmt: skip


def at(e, n):
    return (O[0] + E[0] * e + N[0] * n, O[1] + E[1] * e + N[1] * n)


def z(h):
    return LOW + h


def rect(e0, e1, n0, n1):
    return [at(e0, n0), at(e1, n0), at(e1, n1), at(e0, n1)]


def face(m, a, b):
    return Face(m, at(*a), at(*b), MATS)


SHAPES = {"nave": (BREAK, FRONT, SOUTH, NORTH), "tall": (50.0, FRONT + 1.35, 3.2, 8.6),
          "choir": (WEST, BREAK, MID - HALF, MID + HALF), "arms": ARMS,
          "south aisle": (15.0, 34.0, -0.4, SOUTH), "north aisle": (15.0, 34.0, NORTH, 27.2),
          "sacristy": (5.0, 15.0, 1.9, 8.0), "its south end": (8.6, 15.0, -0.8, 1.9),
          "vestry": (5.0, 15.0, 18.0, 24.9), "its north end": (8.8, 15.0, 24.9, 28.0),
          "wing": (3.2, 38.0, 30.4, 40.5), "wing west": (3.2, 15.8, 27.9, 30.4),
          "wing east": (31.0, 38.0, 27.2, 30.4), "canopy": (34.0, 38.2, NORTH, 27.2),
          "side door": (34.0, 37.6, 0.5, SOUTH), "west porch": (0.8, 3.2, 33.8, 36.2),
          "porch": (51.8, 56.0, NORTH, 27.2), "court": (FRONT, 64.4, 2.9, 24.7)}  # fmt: skip


def footprint():
    apse = Point(at(WEST, MID)).buffer(HALF, 12)
    return unary_union([apse, *(Polygon(rect(*r)) for r in SHAPES.values())]).buffer(0.02)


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


def door(w, s, half, head, hoods, emblem=False):
    """A pair of doors with small panes under a half-moon light, in three rings of brick."""
    hole = arch(s, half, z(FLOOR), z(head), 10)
    top = head - half
    w.sheet(Polygon(pane(s, half, z(FLOOR), z(top))), "door", -0.34)
    w.flat(s - 0.02, s + 0.02, z(FLOOR), z(top), "frame", -0.33)
    side, step = half * 0.17, (top - FLOOR - 0.5) / 5
    for k in (-0.5, 0.5):
        for d in (-0.2, 0.2):
            for j in range(5):
                c, h = s + (k + d) * half, FLOOR + 0.3 + step * (j + 0.5)
                w.flat(c - side, c + side, z(h - side), z(h + side), "glass", -0.33)
        w.flat(s + k * 0.12 - 0.02, s + k * 0.12 + 0.02, z(FLOOR + 0.9), z(FLOOR + 1.3), "frame",
               -0.31)  # fmt: skip
    w.slab(s - half, s + half, z(top), z(top + 0.14), -0.24, "door", back=-0.4)
    if emblem:
        w.sheet(ring_of(s, z(top + half * 0.5), 0.0, half * 0.34), "cream", -0.3)
        w.sheet(ring_of(s, z(top + half * 0.5), half * 0.2, half * 0.28), "door", -0.29)
    for i, wide in enumerate(hoods):
        r0 = half + sum(hoods[:i])
        ring = ring_of(s, z(top), r0, r0 + wide)
        w.raised(ring.intersection(box(s - 9, z(top), s + 9, z(99))), "red" if i % 2 else "wall",
                 0.05 + 0.05 * i)  # fmt: skip
    return hole


def moulding(w, h, gaps, out=0.12):
    """The dark red moulding where the arches start, broken at the doors."""
    s = 0.0
    for a, b in [*sorted(gaps), (w.len, w.len)]:
        if a - s > 0.02:
            w.slab(s, a, z(h - 0.12), z(h + 0.08), out, "red")
        s = b


def spire(m, c, half, z0, z1, dormers, cross, cover=SLATE):
    """A pyramid of slate or another `cover`: a flared foot, a louvred dormer in each side when
    `dormers` says so, a cross on top."""
    turn, q = math.pi / 4 + math.atan2(E[1], E[0]), math.sqrt(2)
    p = at(*c)
    turned(m, p, [((half - 0.1) * q, z(z0) - 0.12), ((half + 0.22) * q, z(z0)),
                  ((half - 0.02) * q, z(z0 + 0.6)), (0.07, z(z1))], cover, 4, turn)  # fmt: skip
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
                m.poly(side if k > 0 else side[::-1], cover)
                m.poly(roof if k > 0 else roof[::-1], cover)
                m.poly(roof[::-1] if k > 0 else roof, cover)
    turned(m, p, [(0.0, z(z1 - 0.15)), (0.16, z(z1)), (0.0, z(z1 + 0.2))], DARK, 8)
    m.box(p, N, (0.06, 0.05), z(z1), z(z1 + cross), DARK)
    m.box(p, N, (cross * 0.33, 0.05), z(z1 + cross * 0.58), z(z1 + cross * 0.66), DARK, True)


def corbels(w, h, s0, s1, mat="red"):
    """A row of small brick corbels under a band."""
    n = round((s1 - s0) / 0.42)
    for k in range(n):
        s = s0 + (s1 - s0) * (k + 0.5) / n
        w.slab(s - 0.09, s + 0.09, z(h), z(h + 0.45), 0.13, mat)
    w.slab(s0, s1, z(h + 0.45), z(h + 0.62), 0.15, mat)


def buttress(m, corner, way, top):
    """A corner pier of the great tower that steps back in five sloped courses of stone."""
    (e, n), (se, sn), deep = corner, way, 0.95

    def ring(out):
        return [at(e - se * deep, n - sn * deep), at(e + se * out, n - sn * deep),
                at(e + se * out, n + sn * out), at(e - se * deep, n + sn * out)]  # fmt: skip

    m.prism(ring(0.5), z(-0.8), z(1.25), STONE)
    m.prism(ring(0.44), z(1.25), z(top), BRICK)
    for k in range(5):
        a, b = (ring(0.5 - 0.09 * i)[:: se * sn] for i in (k, k + 1))
        z0, z1, z2 = (z(top + 0.42 * k + d) for d in (0.0, 0.12, 0.42))
        m.prism(a, z0 - 0.02, z1, TRIM, True)
        for i in range(4):
            j = (i + 1) % 4
            m.poly([(*a[i], z1), (*a[j], z1), (*b[j], z2), (*b[i], z2)], TRIM)


def tall(m):
    """The great tower, 34 m of brick: door, a pair of lights, two slits, the belfry, the spire."""
    ce, cn, h = TALL
    ring = [(ce - h, cn - h), (ce + h, cn - h), (ce + h, cn + h), (ce - h, cn + h)]
    # drawn to 32.2 m from the photographs; the scan has the eaves at 34.3 m and the tip at 45
    v = lambda h: h if h <= 1.6 else 1.6 + (h - 1.6) * 1.069  # noqa: E731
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
            moulding(w, 3.5, [(mid - 1.62, mid + 1.62)])
        w.skin([(0, y(-0.8)), (w.len, y(-0.8)), (w.len, y(top)), (0, y(top))], holes, depth=0.4)
        for s in (0.0, w.len - 0.72):  # the belfry's corner strips
            w.slab(s, s + 0.72, y(23.6), y(30.2), 0.1, "wall")
        panel = Polygon([(0.72, y(23.7)), (w.len - 0.72, y(23.7)), (w.len - 0.72, y(30.0)),
                         (0.72, y(30.0))])  # fmt: skip
        w.sheet(panel.difference(Polygon(holes[0]).buffer(0.02)), "tan", 0.02)
        w.slab(0, 0.95, y(27.45), y(27.62), 0.12, "red")
        w.slab(w.len - 0.95, w.len, y(27.45), y(27.62), 0.12, "red")
        corbels(w, v(29.6), 0.72, w.len - 0.72)
        for h0, h1, out, mat in ((-0.8, 1.15, 0.2, "stone"), (22.6, 22.85, 0.12, "red"),
                                 (23.4, 23.7, 0.18, "red"), (30.9, 31.2, 0.16, "red"),
                                 (31.7, 32.2, 0.24, "wall")):  # fmt: skip
            if i == 1 and h0 < 0:
                w.slab(0, mid - 1.65, y(h0), y(h1), out, mat)
                w.slab(mid + 1.65, w.len, y(h0), y(h1), out, mat)
            else:
                w.slab(0, w.len, y(h0), y(h1), out, mat)
    for se, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        buttress(m, (ce + se * h, cn + sn * h), (se, sn), v(11.4))
    spire(m, (ce, cn), h, v(top), 45.0, True, 1.9, SEAMED)


def small(m):
    """The lower tower to the north under its own slate pyramid."""
    ce, cn, h = SMALL
    ring = [(ce - h, cn - h), (ce + h, cn - h), (ce + h, cn + h), (ce - h, cn + h)]
    for i in range(4):
        w = face(m, ring[i], ring[(i + 1) % 4])
        mid, top = w.len / 2, 15.4
        holes = [light(w, mid + d, 0.38, 10.0, 12.4) for d in (-0.62, 0.62)]
        if i in (1, 2):
            holes.append(light(w, mid, 0.42, 5.9, 8.7))
        if i == 1:
            holes.append(door(w, mid, 0.95, 4.4, (0.18, 0.3, 0.12)))
            moulding(w, 3.45, [(mid - 1.55, mid + 1.55)])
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
    mid = w.len / 2
    roof = lambda s: 18.6 - abs(s - mid) * 1.02  # noqa: E731
    holes = [light(w, mid + 1.5 * k, 0.45, 8.7, 11.5 if k else 12.9, 0.26) for k in (-1, 0, 1)]
    holes += [light(w, mid + 0.8 * k, 0.27, 6.35, 7.4, 0.13) for k in range(-2, 3)]
    holes += [light(w, mid + d, 0.33, 2.3, 4.2, 0.2) for d in (-2.75, 2.75)]
    moulding(w, 3.75, [(mid - 3.3, mid + 3.3)])
    holes += [door(w, mid, 1.35, 5.1, (0.2, 0.34, 0.14), True)]
    holes.append(light(w, mid, 0.33, 14.6, 15.8, 0.24))
    outline = [(0, z(-0.8)), (w.len, z(-0.8)), (w.len, z(roof(w.len))), (mid, z(18.6)),
               (0, z(roof(0)))]  # fmt: skip
    w.skin(outline, holes, "tan", depth=0.4, reveal="wall")
    cut = unary_union([Polygon(h).buffer(0.3) for h in holes])
    lower = box(0, z(-0.8), w.len, z(6.0)).difference(unary_union([Polygon(h) for h in holes]))
    w.sheet(lower, "wall", 0.015)
    field = unary_union([ring_of(mid, z(10.9), 0.0, 3.0).intersection(box(-9, z(10.9), 99, z(99))),
                         box(mid - 3.0, z(8.4), mid + 3.0, z(10.9))])  # fmt: skip
    w.sheet(field.difference(cut), "tan", 0.02)
    for r0, r1, mat, out in ((3.0, 3.3, "wall", 0.1), (3.3, 3.5, "red", 0.06)):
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
    for h0, mat in ((8.1, "red"), (6.0, "sill")):
        w.slab(0, w.len, z(h0), z(h0 + 0.2), 0.12, mat)
    p = at(FRONT - 0.3, (n0 + n1) / 2)
    m.box(p, N, (0.07, 0.06), z(18.6), z(20.3), DARK)
    m.box(p, N, (0.48, 0.06), z(19.5), z(19.66), DARK, True)


def run(m, *corners):
    """Walls along the corners (e, n), their outsides on the right."""
    return [face(m, a, b) for a, b in zip(corners, corners[1:], strict=False)]


def plain(w, top, holes=(), base="rough", mat="tan", foot=-0.8, high=0.75):
    """A wall up to `top` on rough stones."""
    w.skin(pane(w.len / 2, w.len / 2, z(foot), z(top)), holes, mat, depth=0.22)
    if base:
        w.slab(0, w.len, z(-0.8), z(high), 0.1, base)


def sash(w, s, half, foot, head):
    """A white sash window with a stone sill."""
    hole = pane(s, half, z(foot), z(head))
    w.bars(hole, [[(s - half, z((foot + head) / 2)), (s + half, z((foot + head) / 2))]], 0.07,
           "cream", 0.18, 0.07)  # fmt: skip
    w.slab(s - half - 0.1, s + half + 0.1, z(foot - 0.14), z(foot), 0.08, "trim")
    return hole


def flat(m, r, h, mat, lip=0.0):
    m.poly([(*p, z(h)) for p in rect(*r)], mat)
    if lip:
        for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
            q = rect(*r)
            Face(m, q[a], q[b], MATS).slab(-0.08, 0, z(h - 0.3), z(h + lip), 0.1, "gutter")


def bays(m):
    """The nave's first bays behind the towers, of red-brown brick."""
    eave = RIDGE - (MID - SOUTH) * PITCH
    for a, b in (((RED_END - 0.3, SOUTH), (FRONT - 4.0, SOUTH)),
                 ((FRONT - 4.4, NORTH), (RED_END - 0.3, NORTH))):  # fmt: skip
        w = face(m, a, b)
        n = 4
        holes = [light(w, w.len * (k + 0.5) / n, 0.62, 3.0, 6.9) for k in range(n)]
        w.skin(pane(w.len / 2, w.len / 2, z(-0.8), z(eave)), holes, depth=0.3)
        w.slab(0, w.len, z(-0.8), z(0.75), 0.12, "rough")
        corbels(w, eave - 0.75, 0, w.len)
        for k in range(n + 1):
            s = min(max(w.len * k / n, 0.3), w.len - 0.3)
            w.slab(s - 0.3, s + 0.3, z(-0.8), z(eave - 1.0), 0.25, "wall")


def roofs(m):
    """The slates of the nave, of the choir and of the cross arms."""
    for k in (-1, 1):
        for e0, e1, half, top in ((ARMS[0], FRONT - 0.5, MID - SOUTH + 0.4, RIDGE),
                                  (BREAK - 0.2, ARMS[0], HALF + 0.35, RIDGE),
                                  (WEST, BREAK, HALF + 0.35, 16.15)):  # fmt: skip
            far, up = MID + k * half, top - half * PITCH
            q = [(*at(e0, far), z(up)), (*at(e1, far), z(up)), (*at(e1, MID), z(top)),
                 (*at(e0, MID), z(top))]  # fmt: skip
            slope(m, q if k < 0 else q[::-1], SLATE)
        a0, a1, n0, n1 = ARMS
        mid, half = (a0 + a1) / 2, (a1 - a0) / 2 + 0.25
        q = [(*at(mid, n1 - 0.2), z(16.6)), (*at(mid, n0 + 0.2), z(16.6)),
             (*at(mid + k * half, n0 + 0.2), z(16.6 - half * 0.7)),
             (*at(mid + k * half, n1 - 0.2), z(16.6 - half * 0.7))]  # fmt: skip
        slope(m, q if k > 0 else q[::-1], SLATE)


def choir(m):
    """The round end in one line with the choir, both of tan brick, and the nave's west gable."""
    eave = 16.15 - (HALF + 0.35) * PITCH
    for w in run(m, (WEST, MID - HALF), (BREAK, MID - HALF)) + run(
            m, (BREAK, MID + HALF), (WEST, MID + HALF)):  # fmt: skip
        plain(w, eave + 0.3, [], None)
        corbels(w, eave - 0.6, 0, w.len, "tan")
    count = 16
    ring = [(WEST + HALF * math.cos(t), MID + HALF * math.sin(t))
            for t in (math.pi * (1.5 - k / count) for k in range(count + 1))]  # fmt: skip
    for k, w in enumerate(run(m, *ring[::-1])):
        holes, half = [], w.len / 2
        if k in (1, 3, count - 4, count - 2):
            holes.append(light(w, half, 0.36, 5.2, 9.0, 0.0, rows=0.7))
        if k in (5, 7, 8, 10):
            holes.append(pane(half, 0.32, z(0.02), z(0.42)))
        w.skin(pane(half, half, z(-0.8), z(eave + 0.3)), holes, "tan", depth=0.25)
        corbels(w, eave - 0.6, 0, w.len, "tan")
    c = at(WEST, MID)
    turned(m, c, [(HALF + 0.1, z(eave - 0.12)), (HALF + 0.35, z(eave - 0.12)),
                  (HALF + 0.35, z(eave)), (0.0, z(16.15))], SLATE, 40)  # fmt: skip
    w = face(m, (BREAK, MID + HALF), (BREAK, MID - HALF))
    top = RIDGE - HALF * PITCH - 0.1
    w.skin([(0, z(9)), (w.len, z(9)), (w.len, z(top)), (HALF, z(RIDGE - 0.1)), (0, z(top))], [],
           "tan")  # fmt: skip
    m.box(at(10.4, MID - HALF + 0.5), E, (0.75, 0.6), z(4), z(18.6), TAN)  # the chimney
    m.box(at(10.4, MID - HALF + 0.5), E, (0.85, 0.7), z(18.6), z(18.95), TRIM, True)
    m.box(at(10.4, MID - HALF + 0.5), E, (0.5, 0.35), z(18.95), z(19.15), DARK)


def clerestory(m):
    """Between the choir and the cross arms: a wall set back over the aisle, its flat white roof,
    and the wall of the nave behind it."""
    for k in (-1, 1):
        near, far = MID + k * HALF, SOUTH - 0.2 if k < 0 else NORTH + 0.3
        corners = [(BREAK, near), (BREAK, far), (ARMS[0], far)]
        for w in run(m, *(corners if k < 0 else corners[::-1])):
            plain(w, 9.35, [], None, foot=4.0)
            w.slab(0, w.len, z(9.1), z(9.35), 0.08, "gutter")
        flat(m, (BREAK, ARMS[0], min(near, far), max(near, far)), 9.2, WHITE)
        a, b = (BREAK, near), (ARMS[0], near)
        w = run(m, *((a, b) if k < 0 else (b, a)))[0]
        plain(w, RIDGE - HALF * PITCH, [], None, foot=9.0)
        corbels(w, 11.9, 0, w.len, "tan")


def arms(m):
    """The cross arms: a gable with straight shoulders, a cross-shaped light, three windows."""
    a0, a1, n0, n1 = ARMS
    for a, b in (((a0, n0), (a1, n0)), ((a1, n1), (a0, n1))):
        w = face(m, a, b)
        c = w.len / 2
        holes = [light(w, c + d, 0.55, 8.4, 12.2 if d == 0 else 11.2, 0.25, mat="tan")
                 for d in (-1.7, 0.0, 1.7)]  # fmt: skip
        x, y, r, t = c, z(14.35), 0.42, 0.13
        holes.append([(x - t, y - r - 0.15), (x + t, y - r - 0.15), (x + t, y - t), (x + r, y - t),
                      (x + r, y + t), (x + t, y + t), (x + t, y + r), (x - t, y + r),
                      (x - t, y + t), (x - r, y + t), (x - r, y - t), (x - t, y - t)])  # fmt: skip
        edge = [(w.len, z(13.5)), (w.len - 0.8, z(13.5)), (c, z(17.0)), (0.8, z(13.5)),
                (0, z(13.5))]  # fmt: skip
        w.skin([(0, z(-0.8)), (w.len, z(-0.8)), *edge], holes, "tan", depth=0.3)
        w.raised(LineString(edge).buffer(0.14, join_style="mitre", cap_style="flat"), "dark", 0.12,
                 -0.35)  # fmt: skip
        m.poly([w.at(s, h, -0.34) for s, h in [(w.len, z(9)), *edge, (0, z(9))][::-1]], TAN)
    for w in run(m, (a1, n0), (a1, n1)) + run(m, (a0, n1), (a0, n0)):
        plain(w, 13.05, [], None)


def aisles(m):
    """The low aisles west of the first bays, under a slate roof that leans on the nave."""
    e0, e1, n0, _ = SHAPES["south aisle"]
    w = face(m, (e0, n0), (e1, n0))
    holes = []
    for k in range(4):
        s = w.len * (k + 0.5) / 4
        for d in (-0.52, 0.52):
            hole = light(w, s + d, 0.4, 1.7, 4.1, 0.0, rows=9)
            lines = [[(s + d + i * 0.24 - 3, z(0)), (s + d + i * 0.24 + 3, z(6))]
                     for i in range(-5, 6)]  # fmt: skip
            lines += [[(2 * (s + d) - x, y) for x, y in c] for c in lines]
            w.bars(hole, lines, 0.02, "frame", 0.24, 0.0)  # leaded diamonds
            holes.append(hole)
        turned(m, w.at(s, 0, 0.02)[:2], [(0.16, z(1.7)), (0.16, z(1.85)), (0.1, z(1.95)),
                                        (0.1, z(3.3)), (0.18, z(3.5)), (0.18, z(3.62))],
               CREAM, 10)  # fmt: skip
        for d in (-0.52, 0.52):
            hood = ring_of(s + d, z(3.7), 0.4, 0.62)
            w.raised(hood.intersection(box(s + min(d, 0) * 2, z(3.7), s + max(d, 0) * 2, z(9))),
                     "tan", 0.04)  # fmt: skip
    plain(w, 5.8, holes)
    corbels(w, 4.85, 0, w.len)
    w.slab(-0.1, w.len + 0.1, z(5.62), z(5.84), 0.3, "frame")
    for s in (0.15, w.len / 2, w.len - 0.15):
        w.slab(s - 0.05, s + 0.05, z(0.7), z(5.65), 0.2, "gutter", back=0.1)
    a0, a1, _, n1 = SHAPES["north aisle"]
    with m.inferred():
        w = face(m, (a1, n1), (a0, n1))
        plain(w, 6.1, [sash(w, s, 0.45, 2.4, 4.0) for s in (4.2, 8.0, 11.8, 15.6)])
    for (p0, p1, out, low, back, high) in ((e0, e1, n0, 5.8, SOUTH, 7.7),
                                           (a0, a1, n1, 6.1, NORTH, 7.9)):  # fmt: skip
        south = out < back
        far = out - 0.25 if south else out + 0.25
        q = [(*at(p0, far), z(low)), (*at(p1, far), z(low)), (*at(p1, back), z(high)),
             (*at(p0, back), z(high))]  # fmt: skip
        slope(m, q if south else q[::-1], SLATE)
        for e in (p0, p1):
            turn = (e == p1) == south
            a, b = ((e, out), (e, back)) if turn else ((e, back), (e, out))
            w = face(m, a, b)
            ends = (low, high) if turn else (high, low)
            w.skin([(0, z(-0.8)), (w.len, z(-0.8)), (w.len, z(ends[1] - 0.05)),
                    (0, z(ends[0] - 0.05))], [], "tan")  # fmt: skip


def sacristy(m):
    """Flat blocks beside the choir. That on Liberty Street has a door up five steps."""
    e0, e1, n0, n1 = SHAPES["sacristy"]
    f0, _, s0, _ = SHAPES["its south end"]
    ring = [(e0, n1), (e0, n0), (f0, n0), (f0, s0), (e1, s0), (e1, SOUTH)]
    top = 4.6
    for k, w in enumerate(run(m, *ring)):
        holes = []
        if k == 1:
            s = 2.75
            holes.append(pane(s, 0.5, z(FLOOR), z(FLOOR + 2.15)))
            w.sheet(Polygon(pane(s, 0.5, z(FLOOR), z(FLOOR + 2.15))), "dark", -0.12)
            w.slab(s - 0.7, s + 0.7, z(FLOOR + 2.2), z(FLOOR + 2.4), 0.06, "trim")
        if k == 3:
            holes = [sash(w, s, 0.5, 1.6, 3.4) for s in (1.7, 4.3)]
        plain(w, top + 0.1, holes, high=0.6)
        w.slab(-0.1, w.len + 0.1, z(top - 0.15), z(top + 0.12), 0.16, "gutter", back=-0.2)
        if k in (1, 3):
            w.slab(0.1, 0.2, z(0.1), z(top - 0.1), 0.14, "gutter", back=0.04)
    flat(m, (e0, e1, n0, n1), top, WHITE)
    flat(m, (f0, e1, s0, n0), top, WHITE)
    m.prism(rect(6.9, f0, 0.3, n0), z(-0.8), z(FLOOR), STEP)
    for k in range(4):
        e = 6.9 - 0.28 * (k + 1)
        m.prism(rect(e, e + 0.3, 0.3, n0), z(-0.8), z(FLOOR - 0.2 * (k + 1)), STEP)
    for h in (0.5, 0.95):
        bar(m, (*at(6.9, 0.35), z(FLOOR + h)), (*at(f0, 0.35), z(FLOOR + h)), 0.02, FRAME)
        for n in (0.35, n0 - 0.1):
            bar(m, (*at(5.7, n), z(-0.15 + h)), (*at(6.9, n), z(FLOOR + h)), 0.02, FRAME)
    for e, foot in ((5.75, -0.4), (6.9, FLOOR), (7.75, FLOOR), (f0 - 0.05, FLOOR)):
        m.box(at(e, 0.35), E, (0.02, 0.02), z(foot), z(max(foot, -0.1) + 0.97), FRAME)
    e0, e1, n0, n1 = SHAPES["vestry"]
    f0, _, _, s1 = SHAPES["its north end"]
    with m.inferred():
        for w in run(m, (e1, NORTH), (e1, s1), (f0, s1), (f0, n1), (e0, n1), (e0, n0)):
            plain(w, top + 0.1, [], high=0.9)
            w.slab(-0.1, w.len + 0.1, z(top - 0.15), z(top + 0.12), 0.16, "gutter", back=-0.2)
    flat(m, (e0, e1, n0, n1), top, WHITE)
    flat(m, (f0, e1, n1, s1), top, WHITE)


def wing(m):
    """The flat wing north of the nave, courts between them, and its covered entrance."""
    x0, x1, _, y1 = SHAPES["wing"]
    ring = [(x0, 27.9), (15.8, 27.9), (15.8, 30.4), (31.0, 30.4), (31.0, 27.2), (x1, 27.2),
            (x1, y1), (x0, y1), (x0, 27.9)]  # fmt: skip
    places = {2: (3.5, 11.5), 5: (3.6, 9.0), 6: (4.5, 12.0, 22.5, 30.0), 7: (9.5,)}
    with m.inferred():
        for k, w in enumerate(run(m, *ring)):
            holes = [sash(w, s, 0.75, foot, foot + 1.4) for s in places.get(k, ())
                     for foot in ((4.6,) if k == 5 else (1.5, 4.6))]  # fmt: skip
            plain(w, 7.15, holes, None)
            w.slab(-0.06, w.len + 0.06, z(7.0), z(7.2), 0.08, "trim", back=-0.3)
        for t in cdt(Polygon([at(*p) for p in ring])):
            m.poly([(*p, z(6.92)) for p in t], FLAT)
        a0, a1, b0, b1 = SHAPES["west porch"]
        for k, w in enumerate(run(m, (a1, b1), (a0, b1), (a0, b0), (a1, b0))):
            hole = pane(w.len / 2, 0.5, z(0.55), z(2.7))
            if k == 1:
                w.sheet(Polygon(hole), "dark", -0.1)
            plain(w, 3.4, [hole] if k == 1 else [], None)
        flat(m, (a0, a1, b0, b1), 3.4, FLAT)
    m.prism(rect(20.0, 25.2, 30.7, 34.2), z(6.9), z(8.9), GUTTER)  # the unit on the roof
    m.prism(rect(20.5, 24.7, 31.1, 33.8), z(8.9), z(9.4), DARK)
    for e, n in ((11.5, 37.2), (30.2, 36.0)):
        m.prism(rect(e, e + 1.4, n, n + 1.2), z(6.9), z(7.5), WHITE)
    c0, c1, _, n1 = SHAPES["canopy"]
    c0 = SHAPES["north aisle"][1]
    m.prism(rect(c0, c1, NORTH + 0.1, n1), z(3.7), z(3.95), CREAM, True)
    for e, n in ((c1 - 0.2, NORTH + 0.3), (c1 - 0.2, 24.8), (c1 - 0.2, n1 - 0.2)):
        m.box(at(e, n), E, (0.11, 0.11), z(-0.5), z(3.7), CREAM)
    w = face(m, (c0 + 0.03, NORTH + 0.6), (c0 + 0.03, n1 - 0.3))
    w.flat(0.4, w.len - 0.4, z(-0.1), z(2.9), "dark", 0.02)


def side_door(m):
    """A small gabled porch of tan brick beside the aisle."""
    e0, e1, n0, n1 = SHAPES["side door"]
    c, low, top = (e0 + e1) / 2, 4.1, 5.15
    with m.inferred():
        w = face(m, (e0, n0), (e1, n0))
        s = w.len / 2
        hole = arch(s, 0.62, z(0.1), z(3.0), 8)
        w.skin([(0, z(-0.8)), (w.len, z(-0.8)), (w.len, z(low)), (s, z(top)), (0, z(low))], [hole],
               "tan", 0.3, "door")  # fmt: skip
        m.prism(rect(c - 1.0, c + 1.0, n0 - 0.9, n0), z(-0.8), z(0.08), STEP)
        plain(face(m, (e1, n0), (e1, n1)), low, [])
    for k in (-1, 1):
        q = [(*at(c, n0 - 0.2), z(top + 0.08)), (*at(c + k * 2.0, n0 - 0.2), z(low - 0.02)),
             (*at(c + k * 2.0, n1), z(low - 0.02)), (*at(c, n1), z(top + 0.08))]  # fmt: skip
        slope(m, q if k > 0 else q[::-1], SLATE, 0.12)


def turret_house(m):
    """The low house beside the north tower: a slate roof between gables, a poster on the street."""
    e0, e1, n0, n1 = SHAPES["porch"]
    mid, low, top = (e0 + e1) / 2, 6.55, 8.0
    w = face(m, (e1, n0), (e1, n1))
    c = w.len / 2 + 0.1
    plain(w, low, [light(w, c, 0.33, 4.75, 5.95, 0.2, mat="wall")], "stone", high=0.6)
    for h in (4.5, 6.1):
        w.slab(0, w.len, z(h), z(h + 0.14), 0.04, "wall")
    w.slab(c - 0.95, c + 0.95, z(1.75), z(4.2), 0.06, "frame")
    w.flat(c - 0.88, c + 0.88, z(1.82), z(3.2), "poster", 0.065)
    for k, (line, size) in enumerate((("JUNE", 0.3), ("THE MONTH OF THE", 0.12),
                                      ("SACRED HEART", 0.17), ("OF JESUS", 0.17))):  # fmt: skip
        write(w, line, size, c, z((3.72, 3.5, 3.27, 3.0)[k]), "cream", 0.075)
    w.slab(c + 1.35, c + 1.5, z(3.9), z(4.25), 0.2, "frame")  # a lamp
    w.slab(0.12, 0.72, z(1.9), z(5.6), 0.12, "poster", back=0.08)  # the banner at the tower
    w = face(m, (e1, n1), (e0, n1))
    s = w.len / 2
    edge = [(w.len, z(low)), (s, z(top + 0.2)), (0, z(low))]
    w.skin([(0, z(-0.8)), (w.len, z(-0.8)), *edge], [], "tan")
    w.slab(0, w.len, z(-0.8), z(0.6), 0.1, "stone")
    for h in (4.5, 6.1):
        w.slab(0, w.len, z(h), z(h + 0.14), 0.04, "wall")
    w.raised(LineString(edge).buffer(0.15, join_style="mitre", cap_style="flat"), "trim", 0.12,
             -0.3)  # fmt: skip
    m.poly([w.at(a, h, -0.29) for a, h in edge[::-1]], TAN)
    tip = w.at(s, 0, -0.1)[:2]
    turned(m, tip, [(0.16, z(top + 0.3)), (0.1, z(top + 0.5)), (0.17, z(top + 0.75)),
                    (0.0, z(top + 1.15))], DARK, 8)  # fmt: skip
    with m.inferred():
        w = face(m, (e0, n1), (e0, n0))
        plain(w, low, [], "stone", high=0.6)
        w.flat(2.2, 3.2, z(1.3), z(3.4), "door", 0.03)
        m.prism(rect(e0 - 1.6, e0, 23.4, 25.4), z(-0.8), z(1.28), STEP)
        for k in range(5):
            m.prism(rect(e0 - 1.9 - 0.3 * k, e0 - 1.58 - 0.3 * k, 23.4, 25.4), z(-0.8),
                    z(1.04 - 0.24 * k), STEP)  # fmt: skip
    for k in (-1, 1):
        half = (e1 - e0) / 2 + 0.25
        q = [
            (*at(mid, n1 - 0.2), z(top)),
            (*at(mid, n0), z(top)),
            (*at(mid + k * half, n0), z(low - 0.1)),
            (*at(mid + k * half, n1 - 0.2), z(low - 0.1)),
        ]
        slope(m, q if k > 0 else q[::-1], SLATE, 0.12)


def lamp(m, c, foot, arms_):
    """A tall black post; its lanterns have clear glass under black caps."""
    turned(m, c, [(0.17, foot), (0.17, foot + 0.35), (0.07, foot + 0.6), (0.05, foot + 3.3)], FRAME,
           8)  # fmt: skip
    for s in arms_:
        g = (c[0] + N[0] * s, c[1] + N[1] * s)
        up = foot + (3.65 if s == 0 else 3.3)
        if s:
            for (a, h), (b, i) in (((0.0, 2.9), (0.6, 2.95)), ((0.6, 2.95), (1.0, 3.3))):
                p, q = ((c[0] + N[0] * s * t, c[1] + N[1] * s * t, foot + y)
                        for t, y in ((a, h), (b, i)))  # fmt: skip
                bar(m, p, q, 0.022, FRAME)
        else:
            m.box(g, E, (0.03, 0.03), foot + 3.3, up, FRAME)
        turned(m, g, [(0.1, up), (0.17, up + 0.42), (0.0, up + 0.43)],
               ("glass", "lamp_globe", "#f3eedf"), 6)  # fmt: skip
        turned(m, g, [(0.08, up - 0.05), (0.12, up + 0.02), (0.0, up + 0.03)], FRAME, 6)
        turned(m, g, [(0.21, up + 0.42), (0.1, up + 0.6), (0.0, up + 0.75)], FRAME, 6)


def court(m, p):
    """The terrace before the doors, the broad steps, four piers of rough stone, urns and lamps."""
    e0, _, n0, n1 = SHAPES["court"]
    edge, rows, tread = 62.7, 7, 0.29
    rise = (FLOOR + 0.5) / rows
    m.prism(rect(e0 - 0.6, edge, n0 + 0.5, 22.6), z(-0.9), z(FLOOR), STEP)
    for k in range(rows - 1):
        e = edge + tread * k
        m.prism(rect(e, e + tread + 0.02, n0 + 0.5, 22.4), z(-0.9), z(FLOOR - rise * (k + 1)), STEP)
    m.prism(rect(e0, 62.0, 22.6, n1), z(-0.9), z(0.45), ROUGH)
    run_ = edge + tread * (rows - 1)
    level = z(FLOOR + 1.3)
    piers = (n0, MID - 4.6, MID + 3.8, 22.2)
    reds = [("plaster", "trim_a62a34", "#a62a34")]
    for n in piers:
        back = e0 + 1.4 if n in (piers[0], piers[3]) else edge - 0.4
        m.prism(rect(back, run_ + 0.1, n, n + 0.8), z(-0.9), z(FLOOR + 0.35), STONE)
        m.prism(rect(back - 0.05, run_ + 0.16, n - 0.06, n + 0.86), z(FLOOR + 0.35),
                z(FLOOR + 0.5), TRIM, True)  # fmt: skip
        c, h = at(run_ - 0.45, n + 0.4), FLOOR + 0.5
        turned(m, c, [(0.24, z(h)), (0.24, z(h + 0.08)), (0.13, z(h + 0.16)), (0.32, z(h + 0.42)),
                      (0.38, z(h + 0.62)), (0.3, z(h + 0.64))], PALE, 12)  # fmt: skip
        garden.bush(m, c, z(h + 0.52), 0.34, 0.4, LEAVES)
        spots = [(c[0] + 0.24 * math.cos(t), c[1] + 0.24 * math.sin(t)) for t in range(6)]
        garden.flowers(m, spots, lambda *_: level, reds, 0.1)
    for n in (6.2, 11.2, 14.8, 19.5):  # dark pipe rails down the steps
        for up in (0.45, 0.9):
            bar(m, (*at(edge, n), z(FLOOR + up)), (*at(run_, n), z(-0.45 + up)), 0.022, FRAME)
        for e, h in ((edge, FLOOR), (run_, -0.5)):
            m.box(at(e, n), E, (0.022, 0.022), z(h), z(h + 0.93), FRAME)
    for n in (MID - 4.2, MID + 4.2):
        lamp(m, at(edge - 0.9, n), z(FLOOR), (-0.45, 0.0, 0.45))
    lamp(m, at(e0 + 1.0, 21.9), z(FLOOR), (0.0,))
    c = at(47.6, 0.2)  # a white figure on a tall pedestal beside the nave
    m.box(c, E, (0.5, 0.5), z(-0.6), z(0.0), PALE)
    m.box(c, E, (0.36, 0.36), z(0.0), z(1.5), PALE)
    robe = [(0.36, 1.5), (0.3, 1.7), (0.25, 2.4), (0.29, 2.82), (0.2, 3.0), (0.08, 3.06),
            (0.13, 3.18), (0.11, 3.3), (0.0, 3.36)]  # fmt: skip
    turned(m, c, [(r, z(h)) for r, h in robe], PALE, 12)


def plaza():
    """Pale paving from the curb to the first step, the walks to the wing and round the choir."""
    apse = Point(at(WEST, MID))
    round_ = apse.buffer(HALF + 1.5, 16).difference(Polygon(rect(5.0, 20, 0, 30)))
    paths = [(1.7, [(-69.7, -66.8), (-66.0, -64.0), (-65.0, -52.0), (-63.5, -45.8)]),
             (1.6, [(-75.0, -57.3), (-61.8, -59.6)]),
             (2.6, [(-70.0, -78.5), (-68.8, -84.0), (-68.2, -91.0)])]  # fmt: skip
    lines = [LineString(c).buffer(w / 2, cap_style="flat") for w, c in paths]
    return unary_union([Polygon(rect(64.0, 70.0, 1.8, 24.8)), Polygon(rect(38.0, 66.0, 27.7, 29.4)),
                        round_, *lines])  # fmt: skip


def yard(m, p):
    """What grows and stands on the lawns."""
    hedge = lambda a, b, wide=0.7, high=0.8: garden.hedge(m, at(*a), at(*b), p.z, wide, high)  # noqa: E731
    silver, red = ("plaster", "trim_c9cdbf", "#c9cdbf"), ("plaster", "trim_b3202c", "#b3202c")
    white = ("plaster", "trim_efeee9", "#efeee9")
    # north of the stair
    garden.bed(m, rect(60.6, 62.9, 30.4, 40.5), p.z)
    for e, mat in ((62.4, silver), (61.8, red)):
        garden.flowers(m, [at(e + 0.12 * (k % 2), 30.7 + 0.3 * k) for k in range(32)], p.z, [mat],
                       0.16)  # fmt: skip
    hedge((60.7, 30.5), (60.7, 40.4))
    hedge((40.0, 30.0), (59.8, 30.0), 0.6)
    hedge((40.0, 27.2), (51.0, 27.2), 0.6)
    if getattr(p, "props", None):
        for n in (32.0, 33.4, 34.8):
            p.props.put("hydrangea", *at(59.4, n), n, 0.4, 1.4, always=True)
    c = at(52.5, 33.0)  # a plain cross of wood between two benches of stone
    m.box(c, N, (0.09, 0.07), p.z(*c) - 0.2, p.z(*c) + 2.0, WOOD)
    m.box(c, N, (0.5, 0.07), p.z(*c) + 1.35, p.z(*c) + 1.52, WOOD, True)
    for k in (-1, 1):
        q = at(54.0, 33.0 + 1.7 * k)
        m.box(q, N, (0.7, 0.2), p.z(*q) + 0.34, p.z(*q) + 0.46, PALE, True)
        for d in (-0.45, 0.45):
            m.box((q[0] + N[0] * d, q[1] + N[1] * d), N, (0.1, 0.16), p.z(*q) - 0.1,
                  p.z(*q) + 0.34, PALE)  # fmt: skip
    pole = at(57.0, 37.0)
    foot = p.z(*pole)
    turned(m, pole, [(0.16, foot - 0.1), (0.07, foot + 0.3), (0.04, foot + 9.0), (0.1, foot + 9.05),
                     (0.0, foot + 9.2)], ("metal", "trim_eef0f1", "#eef0f1"), 8)  # fmt: skip
    civic.flag(m, pole, foot + 8.8, -0.6)
    # along Liberty Street
    hedge((15.4, -1.5), (33.6, -1.5), 0.7, 0.7)
    garden.bed(m, rect(50.8, 58.6, 0.4, 2.0), p.z)
    hedge((50.8, 1.8), (58.4, 1.8), 0.6, 0.7)
    garden.flowers(m, [at(51.0 + 0.36 * k, 0.75 + 0.35 * (k % 2)) for k in range(21)], p.z,
                   [red, white], 0.15)  # fmt: skip
    a, b = (-94.0, -85.0), (-71.0, -88.8)
    iron_fence(m, p, a, b)


def iron_fence(m, p, a, b):
    """Black iron about a metre high: pointed bars, posts with balls."""
    long = math.dist(a, b)
    u = ((b[0] - a[0]) / long, (b[1] - a[1]) / long)
    spot = lambda s: (a[0] + u[0] * s, a[1] + u[1] * s)  # noqa: E731
    posts, was = round(long / 2.4), None
    for k in range(posts + 1):
        c = spot(long * k / posts)
        g = p.z(*c)
        m.box(c, u, (0.035, 0.035), g - 0.1, g + 1.08, FRAME)
        turned(m, c, [(0.0, g + 1.07), (0.06, g + 1.13), (0.0, g + 1.2)], FRAME, 6)
        if was:
            for h in (0.15, 0.85):
                bar(m, (*was[0], was[1] + h), (*c, g + h), 0.016, FRAME)
        was = (c, g)
    for k in range(1, round(long / 0.14)):
        c = spot(k * 0.14)
        g = p.z(*c)
        m.box(c, u, (0.008, 0.008), g + 0.08, g + 0.98, FRAME, top=False)


def trees(p):
    """No tree in the building; the big oak at the lawn's north edge, two small maples."""
    kinds, out = p.d["kinds"], []
    shape = footprint().buffer(1.2)
    for t in p.d["trees"]:
        if shape.contains(Point(t[:2])):
            continue
        if math.dist(t[:2], (-31.2, -46.3)) < 1:
            t = [*t[:4], kinds.index("PinOak")]
        out.append(t)
    maple = kinds.index("RedMaple")
    p.d["trees"] = [*out, [*at(48.5, 35.5), 7.5, 2.6, maple], [*at(58.0, 41.5), 4.6, 1.6, maple]]


def building(m, p=None):
    tall(m)
    small(m)
    gable(m)
    bays(m)
    roofs(m)
    choir(m)
    clerestory(m)
    arms(m)
    aisles(m)
    sacristy(m)
    wing(m)
    side_door(m)
    turret_house(m)
    court(m, p)


def build(m, p):
    building(m, p)
    with m.inferred():
        yard(m, p)
    trees(p)
