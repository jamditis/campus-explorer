"""Christ Church (1893): a cross of fieldstone round a massive square tower with a hipped roof and
a gable in each side, lancets, a turret with louvres, a low round baptistery, a west front with a
great window over a crenellated entrance; and the parish hall beside it.

Shapes are read off two photographs (commons.wikimedia.org, "Christ Church (Episcopal),
Bloomfield-Glen Ridge, NJ jeh.jpg" and "Christ Church in Bloomfield & Glen Ridge.jpg") and the
Glen Ridge nomination, the places and heights from the 2023 scan and the 2020 aerial. The colours,
the front and the roof of the parish hall, the doors toward Park Avenue, the signs and what grows
round them are as seen by eye in October 2026. UNVERIFIED: the choir's windows, the tracery of the
west window, the back of the parish hall, every size of a sign."""

import math

import garden
import letters
from civic import laid
from facade import Wall
from forms import turned
from looks import material
from openings import Face, bar, pane, pointed, slope
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

ID = "1432281695"
LOW = 44.06
C, E, N = (-315.3, 250.9), (0.8147, -0.5799), (0.5799, 0.8147)  # noqa: E741  the tower's middle
Q, U, V = (-317.5, 225.0), (0.508, -0.8614), (0.8614, 0.508)  # the parish hall: its corner
STONE = material("fieldstone", "#857c72")
TOWER = material("fieldstone", "#a08d80")
YELLOW = material("fieldstone", "#bba683")  # the front of the parish hall
STUCCO = material("stucco", "#d3ae93")
BRICK = material("brick", "#95604e")
DRESSED = ("concrete", "trim_aaa08f", "#aaa08f")
GLASS = ("glass", "window", "#2b3640")
RED = ("wood", "door_8c2327", "#8c2327")
DARK = ("metal", "louvre", "#5b4038")
IRON = ("metal", "trim_1c1d1f", "#1c1d1f")
PIPE = ("metal", "trim_5c4238", "#5c4238")
SLATE = ("shingle", "roof_83888b", "#83888b")
PALE = ("concrete", "trim_d6cfc0", "#d6cfc0")
WHITE = ("", "trim_efece4", "#efece4")
WALK = ("concrete", "stone_c9c3b6", "#c9c3b6")
POST = ("wood", "trim_6a4a34", "#6a4a34")
MEMBRANE = ("roof", "roof_e9e8e4", "#e9e8e4")
SOLAR = ("metal", "roof_1d2430", "#1d2430")
LEAD = ("metal", "roof_a3a6a6", "#a3a6a6")
FELT = ("roof", "roof_35423f", "#35423f")
MATS = {"wall": STONE, "trim": DRESSED, "frame": DRESSED, "glass": GLASS, "red": RED, "dark": DARK,
        "iron": IRON, "pipe": PIPE, "pale": PALE, "white": WHITE}  # fmt: skip
HALF, EAVE, TIP = 4.3, 12.1, 19.3  # the tower
FOOT = -0.9
LINK = [(-322.61, 238.26), (-319.57, 236.32), (-314.75, 226.43), (-315.0, 226.0), (-302.48, 230.15),
        (-306.03, 237.33), (-306.4, 241.5), (-315, 246)]  # fmt: skip


def at(e, n):
    return (C[0] + E[0] * e + N[0] * n, C[1] + E[1] * e + N[1] * n)


def yard(s, t):
    return (Q[0] + U[0] * s + V[0] * t, Q[1] + U[1] * s + V[1] * t)


def footprint():
    """The ground under the walls."""
    box = lambda r, way=at: Polygon(  # noqa: E731
        [way(r[0], r[2]), way(r[1], r[2]), way(r[1], r[3]), way(r[0], r[3])]
    )
    church = [(-30.2, -25.5, -2.9, 2.9), (-25.5, 4.3, -5.7, 5.7), (-8.2, 3.4, -12.4, 0), (-5.6, 3.6, 0, 10.2),  # noqa: E501
              (4.2, 9, -4.2, 4.2), (3.7, 10.8, 3, 12.3)]  # fmt: skip
    hall_ = [(0, 25.8, 0, 5), (2.6, 22, 5, 18), (3.3, 21.4, 18, 24.8), (22, 28.4, 5, 28.4)]
    rounds = [((9, 0), 4.1), ((4.9, -9.6), 1.3), ((-12.6, -6.6), 2.3)]
    parts = [
        *map(box, church),
        *(box(r, yard) for r in hall_),
        *(Point(*at(*c)).buffer(r, 6) for c, r in rounds),
    ]
    return unary_union([*parts, Polygon(LINK)]).buffer(0.02)


def z(h):
    return LOW + h


def face(m, a, b, wall=STONE, way=at):
    return Face(m, way(*a), way(*b), MATS | {"wall": wall})


def segment(mid, half, foot, spring, head, n=6):
    """An opening under a low arch."""
    r = (half * half + (head - spring) ** 2) / (2 * (head - spring))
    end = math.asin(half / r)
    turns = [end - 2 * end * k / n for k in range(n + 1)]
    return [(mid - half, foot), (mid + half, foot),
            *((mid + r * math.sin(t), head - r + r * math.cos(t)) for t in turns)]  # fmt: skip


def lancet(w, s, half, foot, head, wide=0.17):
    hole = pointed(s, half, z(foot), z(head - half * 1.5), z(head), 4)
    w.surround(hole, wide, 0.05, "trim", z(head - half * 1.5 - 0.25))
    w.slab(s - half - 0.12, s + half + 0.12, z(foot - 0.15), z(foot), 0.08, "trim")
    return hole


def cope(w, line):
    w.raised(LineString(line).buffer(0.15, join_style="mitre", cap_style="flat"), "trim", 0.1, -0.3)


def plain(w, top, holes=(), glass="glass"):
    w.skin(
        [(0, z(FOOT)), (w.len, z(FOOT)), (w.len, z(top)), (0, z(top))],
        holes,
        depth=0.25,
        glass=glass,
    )


def tower(m):
    k, o = HALF, HALF + 0.3
    ring = [(-k, -k), (k, -k), (k, k), (-k, k)]
    for i in range(4):
        w = face(m, ring[i], ring[(i + 1) % 4], TOWER)
        mid = w.len / 2
        holes = [lancet(w, mid + 1.42 * j, 0.3, 7.0, 9.95) for j in range(-2, 3)]
        holes += [
            lancet(w, mid + 0.85 * j, 0.21, 11.0, 12.75 + (0.15 if not j else 0), 0.12)
            for j in (-1, 0, 1)
        ]
        gable = [(mid + 1.75, z(EAVE)), (mid, z(15.6)), (mid - 1.75, z(EAVE))]
        w.skin([(0, z(FOOT)), (w.len, z(FOOT)), (w.len, z(EAVE)), *gable, (0, z(EAVE))], holes)
        cope(w, [(mid - 1.8, z(EAVE - 0.05)), (mid, z(15.65)), (mid + 1.8, z(EAVE - 0.05))])
        w.slab(0, w.len, z(10.45), z(10.63), 0.08, "trim")
        w.slab(0, w.len, z(6.65), z(6.82), 0.1, "trim")
        w.quoins(z(6.8), z(EAVE), 0.03)
        for s in (0.95, w.len - 0.95):
            w.slab(s - 0.06, s + 0.06, z(5), z(EAVE), 0.14, "pipe")
        for a, b in ((0, mid - 1.85), (mid + 1.85, w.len)):
            w.slab(a, b, z(EAVE - 0.05), z(EAVE + 0.14), 0.32, "pipe")
        run = (15.6 - EAVE) / (TIP - EAVE) * o  # where the gable's ridge meets the great roof
        for s in (-1, 1):
            q = [w.at(mid + 1.75 * s, z(EAVE + 0.03), 0.02), w.at(mid, z(15.6), 0.02),
                 w.at(mid, z(15.6), 0.3 - run)]  # fmt: skip
            m.poly(q if s < 0 else q[::-1], LEAD)
    top = [(*at(e * o / k, n * o / k), z(EAVE + 0.1)) for e, n in ring]
    for i in range(4):
        m.poly([top[i], top[(i + 1) % 4], (*at(0, 0), z(TIP))], SLATE)
    cross(m, at(0, 0), TIP)


def cross(m, c, h):
    m.box(c, E, (0.035, 0.035), z(h - 0.15), z(h + 1.25), IRON)
    m.box(c, E, (0.28, 0.035), z(h + 0.75), z(h + 0.83), IRON, bottom=True)


def pitched(m, a, b, left, right, low0, low1, top, wall=STONE):
    """The two slopes of a roof whose ridge runs from `a` to `b`: `left` and `right` are how far its
    eaves lie to both hands, `low0`, `low1` their heights."""
    d = math.dist(a, b)
    u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
    p = lambda q, side, k: at(q[0] - u[1] * side * k, q[1] + u[0] * side * k)  # noqa: E731
    slope(
        m,
        [
            (*p(a, -1, right), z(low1)),
            (*p(b, -1, right), z(low1)),
            (*at(*b), z(top)),
            (*at(*a), z(top)),
        ],
        SLATE,
    )
    slope(
        m,
        [
            (*p(b, 1, left), z(low0)),
            (*p(a, 1, left), z(low0)),
            (*at(*a), z(top)),
            (*at(*b), z(top)),
        ],
        SLATE,
    )


def buttress(w, s, top, out=0.7, half=0.3):
    w.slab(s - half, s + half, z(FOOT), z(top), out, "wall", under=False)
    p = [w.at(s - half, z(top), out + 0.04), w.at(s + half, z(top), out + 0.04),
         w.at(s + half, z(top + out), 0), w.at(s - half, z(top + out), 0)]  # fmt: skip
    m = w.m
    m.poly(p, DRESSED)
    for q, k in ((s - half, 1), (s + half, -1)):
        m.poly(
            [w.at(q, z(top), 0), w.at(q, z(top), out + 0.04), w.at(q, z(top + out), 0)][::k],
            DRESSED,
        )


def nave(m):
    w0, k, eave, top = -25.5, 5.7, 3.5, 8.8
    pitched(m, (w0 + 0.15, 0), (-HALF + 0.1, 0), k + 0.3, k + 0.3, eave - 0.2, eave - 0.2, top)
    for a, b, sure in (((w0, -k), (-7.5, -k), True), ((-HALF, k), (w0, k), False)):
        w = face(m, a, b)
        with m.inferred(lambda mat, sure=sure: not sure):
            at_ = [1.6, 3.4, 9.0, 16.2] if sure else [1.8, 5.2, 8.6, 12.0, 15.4, 18.8]
            holes = [lancet(w, s, 0.26, 1.35, 2.5, 0.22) for s in at_]
            plain(w, eave, holes)
            w.slab(0, w.len, z(0.75), z(0.92), 0.08, "trim")
            w.slab(0, w.len, z(eave - 0.35), z(eave - 0.2), 0.06, "trim")
            for s in (0.35, 5.0, w.len - 0.4):
                buttress(w, s, 1.9)
    w = face(m, (w0, k), (w0, -k))  # the west front
    mid = w.len / 2
    great = pointed(mid, 2.35, z(4.0), z(5.4), z(7.35), 10)
    lines = [[(mid + 0.94 * j, z(4)), (mid + 0.94 * j, z(7.4))] for j in (-1.5, -0.5, 0.5, 1.5)]
    lines += [[(mid - 2.4, z(h)), (mid + 2.4, z(h))] for h in (5.3, 6.3)]
    for j in range(-2, 3):
        c = mid + 0.94 * j
        lines.append(
            [
                (c + 0.47 * math.cos(t), z(5.3) + 0.45 * math.sin(t))
                for t in (math.pi * i / 6 for i in range(7))
            ]
        )
    w.bars(great, lines, 0.1, "trim", 0.35, 0.1)
    w.surround(great, 0.28, 0.08, "trim", z(4.0))
    line = [(0, z(eave)), (mid, z(top + 0.25)), (w.len, z(eave))]
    w.skin([(0, z(FOOT)), (w.len, z(FOOT)), *line[::-1]], [great], depth=0.4)
    cope(w, line)
    for s in (0.35, w.len - 0.35):
        buttress(w, s, 2.6, 0.8)
    entrance(m, w0)
    for side in (-1, 1):  # the cross gable with a window in each side of the nave
        with m.inferred(lambda mat, side=side: side > 0):
            g = (
                face(m, (-19.6, -k - 0.25), (-16.2, -k - 0.25))
                if side < 0
                else face(m, (-16.2, k + 0.25), (-19.6, k + 0.25))
            )
            hole = pane(g.len / 2, 1.1, z(1.4), z(3.6))
            if side > 0:  # the arched door toward Park Avenue, with straps of iron
                hole = pointed(g.len / 2, 0.75, z(-0.35), z(1.2), z(2.2), 6)
                g.sheet(Polygon(hole), "red", -0.2)
                for h in (0.1, 1.05):
                    for way in (-1, 1):
                        q = sorted((g.len / 2 + way * 0.7, g.len / 2 + way * 0.15))
                        g.slab(*q, z(h), z(h + 0.07), -0.16, "iron", back=-0.2)
                g.slab(g.len / 2 - 0.015, g.len / 2 + 0.015, z(-0.35), z(2.15), -0.17, "iron",
                       back=-0.2)  # fmt: skip
                g.slab(g.len / 2 - 1.2, g.len / 2 + 1.2, z(FOOT), z(-0.35), 0.7, "trim")
            else:
                mid = g.len / 2
                lines = [[(mid + d, z(1)), (mid + d, z(4))] for d in (-0.37, 0.37)]
                g.bars(hole, lines, 0.09, "trim", 0.25)
            g.surround(hole, 0.17, 0.05)
            g.skin(
                [(0, z(FOOT)), (g.len, z(FOOT)), (g.len, z(3.6)), (g.len / 2, z(5.7)), (0, z(3.6))],
                [hole],
            )
            for s in (-1, 1):
                q = [
                    g.at(g.len / 2 + 1.9 * s, z(3.35), 0.15),
                    g.at(g.len / 2, z(5.8), 0.15),
                    g.at(g.len / 2, z(5.8), -2.6),
                ]
                m.poly(q if s < 0 else q[::-1], SLATE)


def entrance(m, w0):
    """The low flat-roofed entrance before the west front, with battlements."""
    a, b, k, top = w0 - 4.7, w0, 2.9, 3.6
    walls = [((a, k), (a, -k)), ((a, -k), (b, -k)), ((b, k), (a, k))]
    for i, (p, q) in enumerate(walls):
        w = face(m, p, q)
        mid = w.len / 2
        holes = []
        if i:
            hole = pane(mid, 1.05, z(1.3), z(2.5))
            w.bars(
                hole,
                [[(mid + d, z(1)), (mid + d, z(3))] for d in (-0.35, 0.35)],
                0.09,
                "trim",
                0.25,
            )
            w.surround(hole, 0.16, 0.05)
        else:
            hole = pointed(mid, 0.95, z(FOOT), z(1.7), z(2.75), 6)
            w.sheet(Polygon(hole), "red", -0.32)
            w.surround(hole, 0.3, 0.06, "trim", z(0.2))
        holes.append(hole)
        plain(w, top, holes)
        w.slab(0, w.len, z(2.95), z(3.08), 0.08, "trim")
        n = 5
        for j in range(n):
            s = w.len * (j + 0.5) / n
            half = w.len / n * 0.3
            w.slab(s - half, s + half, z(top), z(top + 0.5), 0.02, "wall", back=-0.3)
            w.flat(s - half, s + half, z(top), z(top + 0.5), "wall", -0.3)
            w.slab(
                s - half - 0.04,
                s + half + 0.04,
                z(top + 0.5),
                z(top + 0.6),
                0.08,
                "trim",
                back=-0.36,
            )
    m.poly([(*at(*p), z(top - 0.05)) for p in ((a, -k), (b, -k), (b, k), (a, k))], LEAD)


def transepts(m):
    """The south one has its ridge off the middle: its west slope runs down over the porch."""
    west, ridge, east, end = -8.2, -1.2, 3.4, -12.4
    top, knee = 7.6, (-5.6, 3.6)
    w = face(m, (west, end), (east, end))
    r = ridge - west
    door = pointed(1.55, 0.8, z(FOOT), z(1.3), z(2.45), 6)
    w.surround(door, 0.28, 0.07, "trim", z(0.9))
    holes = [
        door,
        *(lancet(w, r + d, 0.36, 1.9, h, 0.24) for d, h in ((-1.55, 4.7), (0, 5.5), (1.55, 4.7))),
    ]
    line = [(0, z(2.6)), (knee[0] - west, z(knee[1])), (r, z(top + 0.2)), (w.len, z(3.5))]
    w.skin([(0, z(FOOT)), (w.len, z(FOOT)), *line[::-1]], holes, depth=0.3)
    cope(w, line)
    w.slab(2.9, w.len, z(1.6), z(1.76), 0.1, "trim")
    buttress(w, 2.95, 2.2, 0.6)
    buttress(w, 0.35, 1.2, 0.9)
    cross(m, at(ridge, end + 0.1), top + 0.3)
    w = face(m, (west, -5.6), (west, end))
    arches = [pointed(s, 0.75, z(0.3), z(1.0), z(1.95), 5) for s in (1.8, 4.6)]
    for h in arches:
        w.surround(h, 0.22, 0.05, "trim", z(0.8))
    plain(w, 2.5, arches)
    buttress(w, 3.2, 1.0, 0.6)
    y0, y1 = end + 0.15, -HALF + 0.1
    slope(m, [(*at(west - 0.25, y0), z(2.45)), (*at(knee[0], y0), z(knee[1])), (*at(knee[0], y1), z(knee[1])),  # noqa: E501
              (*at(west - 0.25, y1), z(2.45))], SLATE)  # fmt: skip
    slope(m, [(*at(knee[0], y0), z(knee[1])), (*at(ridge, y0), z(top)), (*at(ridge, y1), z(top)),
              (*at(knee[0], y1), z(knee[1]))], SLATE)  # fmt: skip
    slope(m, [(*at(ridge, y0), z(top)), (*at(east + 0.2, y0), z(3.3)), (*at(east + 0.2, y1), z(3.3)),  # noqa: E501
              (*at(ridge, y1), z(top))], SLATE)  # fmt: skip
    face(m, (east, end), (east, -HALF)).flat(0, -HALF - end, z(FOOT), z(3.4), "wall")
    with m.inferred():
        k, far = 4.6, 10.2
        w = face(m, (-1 + k, far), (-1 - k, far))
        line = [(0, z(3.5)), (k, z(top + 0.2)), (2 * k, z(3.5))]
        w.skin(
            [(0, z(FOOT)), (w.len, z(FOOT)), *line[::-1]],
            [lancet(w, k + d, 0.36, 1.9, h, 0.24) for d, h in ((-1.5, 4.7), (0, 5.5), (1.5, 4.7))],
            depth=0.3,
        )
        cope(w, line)
        pitched(m, (-1, HALF - 0.1), (-1, far - 0.15), k + 0.25, k + 0.25, 3.3, 3.3, top)
        plain(face(m, (-1 - k, far), (-1 - k, HALF)), 3.4)
        plain(face(m, (-1 + k, HALF), (-1 + k, far)), 3.4)


def choir(m):
    """The choir with its round end, and the low rooms north of it."""
    k, end, eave, top = 4.2, 9.0, 4.4, 8.0
    with m.inferred():
        for a, b in (((HALF, -k), (end, -k)), ((end, k), (HALF, k))):
            w = face(m, a, b)
            plain(w, eave, [lancet(w, w.len / 2, 0.45, 1.6, 3.7)])
        pitched(m, (HALF - 0.1, 0), (end, 0), k + 0.25, k + 0.25, eave - 0.2, eave - 0.2, top)
        n = 7
        ring = [
            (end + k * math.cos(t), k * math.sin(t))
            for t in (math.pi * (j / n - 0.5) for j in range(n + 1))
        ]
        for j, (a, b) in enumerate(zip(ring, ring[1:], strict=False)):
            w = face(m, a, b)
            plain(w, eave, [lancet(w, w.len / 2, 0.36, 1.8, 3.7)] if j % 2 else [])
            out = [(end + (e - end) * 1.06, q * 1.06) for e, q in (a, b)]
            m.poly(
                [
                    (*at(*out[0]), z(eave - 0.15)),
                    (*at(*out[1]), z(eave - 0.15)),
                    (*at(end, 0), z(top)),
                ],
                SLATE,
            )
        a, b, mid, far = 3.7, 10.8, 10.0, 12.3  # a gable of two storeys, a low lean-to before it
        low, peak, c = 4.9, 8.2, (3.7 + 10.8) / 2
        w = face(m, (b, mid), (a, mid))
        pairs = [pane(w.len / 2 + d, 0.27, z(4.5), z(5.7)) for d in (-0.36, 0.36)]
        pairs += [pane(w.len / 2 + d, 0.27, z(3.3), z(4.1)) for d in (-2.3, -1.6, 1.6, 2.3)]
        for h in pairs:
            w.bars(h, [], 0.05, "frame", 0.15)
            w.surround(h, 0.1, 0.04)
        line = [(0, z(low)), (w.len / 2, z(peak + 0.2)), (w.len, z(low))]
        w.skin([(0, z(FOOT)), (w.len, z(FOOT)), *line[::-1]], pairs)
        cope(w, line)
        for p, q in (((b, k - 0.6), (b, mid)), ((a, mid), (a, k - 0.6))):
            w = face(m, p, q)
            plain(w, low, [lancet(w, w.len * t, 0.35, 1.2, 2.8) for t in (0.3, 0.7)])
        pitched(m, (c, k - 2.2), (c, mid - 0.15), b - c + 0.25, b - c + 0.25, low - 0.2, low - 0.2,
                peak)  # fmt: skip
        x0, x1 = a + 0.6, b - 0.6
        w = face(m, (x1, far), (x0, far))
        door = pane(1.5, 0.5, z(-0.6), z(1.5))
        w.sheet(Polygon(door), "red", -0.12)
        w.surround(door, 0.14, 0.05)
        plain(w, 2.0, [door, pane(4.2, 0.6, z(0.5), z(1.5))])
        for p, q in (((x1, mid), (x1, far)), ((x0, far), (x0, mid))):
            plain(face(m, p, q), 2.0)
        o, up = 0.3, 3.2
        roof = [(*at(x1 + o, far + o), z(1.9)), (*at(x0 - o, far + o), z(1.9)),
                (*at(x0 + 1.4, mid), z(up)), (*at(x1 - 1.4, mid), z(up))]  # fmt: skip
        slope(m, roof, SLATE)
        slope(m, [(*at(x1 + o, mid), z(1.9)), roof[0], roof[3]], SLATE)
        slope(m, [roof[1], (*at(x0 - o, mid), z(1.9)), roof[2]], SLATE)


def turrets(m):
    turn = math.pi / 8 + math.atan2(E[1], E[0])
    c, r = (4.9, -9.6), 1.4
    turned(m, at(*c), [(r, z(FOOT)), (r, z(7.6))], STONE, 8, turn)
    turned(
        m,
        at(*c),
        [(r, z(7.55)), (r + 0.22, z(7.62)), (r * 0.55, z(9.2)), (0, z(10.2))],
        SLATE,
        8,
        turn,
    )
    for h in (4.0, 6.75):
        turned(
            m,
            at(*c),
            [(r, z(h)), (r + 0.09, z(h)), (r + 0.09, z(h + 0.16)), (r, z(h + 0.16))],
            DRESSED,
            8,
            turn,
        )
    louvres(m, c, r, turn, 4.3, 6.5, 0.2, "dark")
    m.box(
        at(c[0] + 1.6, c[1] + 1.6), E, (0.55, 0.45), z(3.5), z(9.7), STONE
    )  # the chimney behind it
    m.box(at(c[0] + 1.6, c[1] + 1.6), E, (0.65, 0.55), z(9.7), z(9.85), DRESSED, bottom=True)
    c, r = (-12.6, -6.6), 2.35  # the round baptistery with its battlements
    turned(
        m,
        at(*c),
        [(r + 0.12, z(FOOT)), (r + 0.12, z(0.95)), (r, z(1.05)), (r, z(4.6))],
        STONE,
        8,
        turn,
    )
    for h in (0.95, 2.85, 4.0):
        turned(
            m,
            at(*c),
            [(r, z(h)), (r + 0.13, z(h)), (r + 0.1, z(h + 0.15)), (r, z(h + 0.15))],
            DRESSED,
            8,
            turn,
        )
    louvres(m, c, r, turn, 1.15, 2.6, 0.2, "glass")
    louvres(m, c, r, turn, 3.15, 3.85, 0.13, "glass", False)
    for j in range(16):
        t = turn + math.pi * j / 8 + math.pi / 16
        q = at(*c)
        u = (math.cos(t), math.sin(t))
        m.box(
            (q[0] + u[0] * (r - 0.18), q[1] + u[1] * (r - 0.18)),
            u,
            (0.13, 0.25),
            z(4.55),
            z(4.95),
            STONE,
        )
        m.box(
            (q[0] + u[0] * (r - 0.18), q[1] + u[1] * (r - 0.18)),
            u,
            (0.17, 0.28),
            z(4.95),
            z(5.03),
            DRESSED,
        )
    turned(m, at(*c), [(r - 0.3, z(4.6)), (0, z(7.3))], SLATE, 8, turn)


def louvres(m, c, r, turn, foot, head, half, mat, arch=True):
    """A narrow opening in every face of an eight-sided turret, with dressed stones over it."""
    q = at(*c)
    ring = [
        (q[0] + r * math.cos(turn + math.pi * j / 4), q[1] + r * math.sin(turn + math.pi * j / 4))
        for j in range(8)
    ]
    for j in range(8):
        w = Face(m, ring[j], ring[(j + 1) % 8], MATS)
        s = w.len / 2
        h = (
            pointed(s, half, z(foot), z(head - half * 1.6), z(head), 3)
            if arch
            else pane(s, half, z(foot), z(head))
        )
        w.sheet(Polygon(h), mat, 0.02)
        if arch:
            w.surround(h, 0.13, 0.05, "trim", z(head - half * 1.6 - 0.3))


def link(m):
    """The low flat rooms of stone between the church and the hall, with the red door."""
    ring = [(-322.61, 238.26), (-319.57, 236.32), (-314.75, 226.43)]
    out = [Face(m, a, b, MATS) for a, b in zip(ring, ring[1:], strict=False)]
    top = 3.6
    w = out[0]  # the red door right of the front gable, up two steps between blocks of stone
    red = pane(1.9, 0.55, z(0.15), z(2.4))
    w.sheet(Polygon(red), "red", -0.2)
    w.surround(red, 0.16, 0.05)
    plain(w, top, [red])
    for k in range(2):
        w.slab(1.0, 2.8, z(FOOT), z(0.13 - 0.17 * k), 0.8 + 0.35 * k, "trim")
    for q in (0.6, 2.8):
        w.slab(q, q + 0.4, z(FOOT), z(0.55), 1.2, "trim")
    w = out[1]
    holes = [lancet(w, q, 0.28, 0.9, 2.3) for q in (4.4, 8.4)]
    plain(w, top, holes)
    for f in out:
        f.slab(0, f.len, z(2.42), z(2.58), 0.08, "trim")
        f.slab(-0.05, f.len + 0.05, z(top - 0.05), z(top + 0.12), 0.12, "trim", back=-0.3)
    back = [(-302.48, 230.15), (-306.03, 237.33), (-306.4, 241.5)]
    with m.inferred():
        for a, b in zip(back, back[1:], strict=False):
            f = Face(m, a, b, MATS)
            plain(f, top, [pane(f.len / 2, 0.8, z(0.9), z(2.4))])
        for a, b in ((back[-1], LINK[-1]), (LINK[-1], LINK[0])):  # against the church
            plain(Face(m, a, b, MATS), top)
        roof = [(-314.0, 232.6), (-307.4, 235.4), (-309.4, 240.4), (-315.8, 237.6)]
        solar(m, roof, z(top - 0.06))
        m.poly([(*p, z(top - 0.03)) for p in LINK], LEAD)


def solar(m, ring, h, rows=3):
    """A field of panels, a little over a flat roof, in rows with gaps between them."""
    (a, b, c, d) = ring
    for k in range(rows):
        t0, t1 = k / rows + 0.02, (k + 1) / rows - 0.04
        mix = lambda p, q, t: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)  # noqa: E731
        q = [mix(a, d, t0), mix(b, c, t0), mix(b, c, t1), mix(a, d, t1)]
        q = q if Polygon(q).exterior.is_ccw else q[::-1]
        m.prism(q, h + 0.1, h + 0.16, SOLAR, True)
        u = ((d[0] - a[0]) / math.dist(a, d), (d[1] - a[1]) / math.dist(a, d))
        for t in (0.15, 0.5, 0.85):  # the rails that carry it on the roof
            c0, c1 = (mix(mix(a, d, e), mix(b, c, e), t) for e in (t0, t1))
            mid = ((c0[0] + c1[0]) / 2, (c0[1] + c1[1]) / 2)
            m.box(mid, u, (math.dist(c0, c1) / 2, 0.03), h - 0.2, h + 0.1, LEAD)


def barrel(t, t0=5.0, t1=18.0, eave=7.6, rise=1.9):
    """The height of the hall's low curved roof at `t` across it."""
    half = (t1 - t0) / 2
    big = (half * half + rise * rise) / (2 * rise)
    x = t - (t0 + t1) / 2
    return eave + rise - big + math.sqrt(big * big - x * x)


def hall(m):
    """The parish hall: a low curved roof with panels for the sun over walls of buff stucco with
    piers and half-round windows, flat rooms of stone to the street, wings of brick behind."""
    s0, s1, t0, t1 = 2.6, 22.0, 5.0, 18.0
    n, eave = 12, 7.6
    f = lambda a, b, wall: face(m, a, b, wall, yard)  # noqa: E731
    ts = [t0 + (t1 - t0) * k / n for k in range(n + 1)]
    for a, b in (((s0, t1), (s0, t0)), ((s1, t0), (s1, t1))):
        w = f(a, b, STUCCO)
        holes = [half_round(w, w.len * (k + 0.5) / 3) for k in range(3)]
        line = [(t - t0, z(barrel(t) + 0.12)) for t in ts]
        w.skin([(0, z(FOOT)), (w.len, z(FOOT)), *line[::-1]], holes)
        cope(w, line)
        for k in range(4):
            q = min(max(w.len * k / 3, 0.35), w.len - 0.35)
            w.slab(q - 0.35, q + 0.35, z(3.7), z(eave - 0.3), 0.14, "wall")
    for a, b in (((s0, t0), (s1, t0)), ((s1, t1), (s0, t1))):
        w = f(a, b, STUCCO)
        plain(w, eave, [half_round(w, w.len * (k + 0.5) / 5) for k in range(5)])
        for k in range(6):
            q = min(max(w.len * k / 5, 0.35), w.len - 0.35)
            w.slab(q - 0.35, q + 0.35, z(3.7), z(eave - 0.45), 0.14, "wall")
        for k in range(3):  # the stepped cornice
            w.slab(0, w.len, z(eave - 0.45 + 0.15 * k), z(eave - 0.3 + 0.15 * k), 0.1 + 0.08 * k,
                   "wall")  # fmt: skip
    p = lambda s, t, h: (*yard(s, t), z(h))  # noqa: E731
    for a, b in zip(ts, ts[1:], strict=False):
        slope(m, [p(s0 - 0.1, a, barrel(a)), p(s1 + 0.1, a, barrel(a)), p(s1 + 0.1, b, barrel(b)),
                  p(s0 - 0.1, b, barrel(b))], MEMBRANE)  # fmt: skip
    for lo, hi in ((1, 5), (7, 11)):  # two fields of panels, in strips along the curve
        for k in range(lo, hi):
            a, b = ts[k] + 0.06, ts[k + 1] - 0.06
            for j in range(4):
                e = s0 + 1.2 + 4.3 * j
                slope(m, [p(e, a, barrel(a) + 0.14), p(e + 4.15, a, barrel(a) + 0.14),
                          p(e + 4.15, b, barrel(b) + 0.14), p(e, b, barrel(b) + 0.14)],
                      SOLAR)  # fmt: skip
    front(m, 25.8, t0)
    with m.inferred():
        rooms(m, (3.3, 21.4, t1, 24.8), 4.7, BRICK, MEMBRANE, 5)
        rooms(m, (s1, 28.4, t0, 28.4), 4.9, BRICK, MEMBRANE, 6)
        for a, b, c, d, h in ((5, 20, 19, 24, 4.7), (22.8, 27.6, 14, 27, 4.9)):
            solar(m, [yard(a, c), yard(b, c), yard(b, d), yard(a, d)], z(h), 4)
        c = yard(26.6, 11.0)  # the chimney beside the drive
        m.box(c, U, (0.65, 0.65), z(FOOT), z(12.4), material("brick", "#9c4a38"))
        m.box(c, U, (0.75, 0.75), z(12.4), z(12.75), ("metal", "roof_9dbcaa", "#9dbcaa"), True)


def half_round(w, s, r=1.45, foot=4.95):
    """A half-round window in three parts with dark frames; its opening."""
    ring = [(s + r * math.cos(math.pi * k / 12), z(foot) + r * math.sin(math.pi * k / 12))
            for k in range(13)]  # fmt: skip
    w.bars(ring, [[(s + d, z(foot)), (s + d, z(foot + r))] for d in (-0.5, 0.5)], 0.1, "dark", 0.2)
    w.surround(ring, 0.2, 0.05, "wall", z(foot))
    w.slab(s - r - 0.2, s + r + 0.2, z(foot - 0.16), z(foot), 0.1, "pale")
    return ring


def front(m, long, deep):
    """The rooms toward Bloomfield Avenue: at the left an entrance that stands forward with a tall
    smooth arch, two small windows, a second door over a raised terrace, two tall windows."""
    top = 3.7
    w = face(m, (0, 0), (long, 0), YELLOW, yard)
    plan = [pane(q, 0.42, z(1.1), z(2.2)) for q in (8.4, 10.2)]
    door = pane(13.2, 0.95, z(0.1), z(2.4))
    w.sheet(Polygon(door), "red", -0.15)
    w.slab(13.19, 13.21, z(0.1), z(2.4), -0.12, "iron", back=-0.15)
    w.surround(door, 0.2, 0.05)
    tall = [pane(q, 0.6, z(0.5), z(2.7)) for q in (22.6, 24.0)]
    for h, q in zip(tall, (22.6, 24.0), strict=True):
        w.bars(h, [[(q, z(0)), (q, z(3))], [(q - 1, z(1.6)), (q + 1, z(1.6))]], 0.08, "white", 0.12)
    for h in plan:
        w.bars(h, [], 0.05, "iron", 0.15)
    plain(w, top, [*plan, door, *tall])
    w.slab(21.4, 25.2, z(2.8), z(3.1), 0.1, "pale")
    w.slab(-0.05, w.len + 0.05, z(top - 0.05), z(top + 0.14), 0.14, "pale", back=-0.3)
    ring = [(0, 0), (long, 0), (long, deep), (0, deep)]
    for i in range(1, 4):
        plain(face(m, ring[i], ring[(i + 1) % 4], YELLOW, yard), top)
    m.poly([(*yard(*q), z(top - 0.03)) for q in ring], MEMBRANE)
    solar(m, [yard(8, 0.8), yard(24, 0.8), yard(24, 4.4), yard(8, 4.4)], z(top), 2)
    # the block with the arch
    a, b, out, high = 2.2, 7.0, 1.3, 5.2
    w = face(m, (a, -out), (b, -out), YELLOW, yard)
    c = w.len / 2
    hole = arched(c, 1.15, z(-0.1), z(2.5))
    for q, e in zip(hole, hole[1:] + hole[:1], strict=True):  # its deep sides
        m.poly([w.at(*e, 0), w.at(*q, 0), w.at(*q, -1.1), w.at(*e, -1.1)][::-1], PALE)
    w.sheet(Polygon(hole), "red", -1.1)
    w.slab(c - 0.012, c + 0.012, z(-0.1), z(3.6), -1.08, "iron", back=-1.1)
    big = Polygon(arched(c, 1.75, z(FOOT), z(2.5))).difference(
        Polygon(arched(c, 1.15, z(FOOT - 1), z(2.5)))
    )
    w.raised(big, "pale", 0.12)
    outline = Polygon([(0, z(FOOT)), (w.len, z(FOOT)), (w.len, z(high)), (0, z(high))])
    w.sheet(outline.difference(Polygon(hole)), "wall", 0.0)
    for p, q in (((b, -out), (b, 0.3)), ((b, 0.3), (a, 0.3)), ((a, 0.3), (a, -out))):
        face(m, p, q, YELLOW, yard).flat(0, math.dist(p, q), z(FOOT), z(high), "wall")
    m.poly([(*yard(*q), z(high)) for q in ((a, -out), (b, -out), (b, 0.3), (a, 0.3))], MEMBRANE)
    w.slab(-0.05, w.len + 0.05, z(high - 0.05), z(high + 0.15), 0.15, "pale", back=-0.3)
    w.slab(c - 1.8, c + 1.8, z(FOOT), z(-0.1), 0.5, "pale")
    w.slab(c - 1.8, c + 1.8, z(FOOT), z(-0.3), 0.85, "pale")
    # the terrace before the second door: a low wall of stone, a railing, the ramp up to it
    w = face(m, (8.0, -2.6), (20.6, -2.6), YELLOW, yard)
    w.flat(0, w.len, z(FOOT), z(0.45), "wall")
    w.slab(-0.05, w.len + 0.05, z(0.45), z(0.56), 0.05, "trim", back=-0.35)
    face(m, (8.0, 0), (8.0, -2.6), YELLOW, yard).flat(0, 2.6, z(FOOT), z(0.45), "wall")
    face(m, (20.6, -2.6), (20.6, 0), YELLOW, yard).flat(0, 2.6, z(FOOT), z(0.1), "wall")
    p = lambda s, t, h: (*yard(s, t), z(h))  # noqa: E731
    slope(m, [p(8, -2.3, 0.1), p(15.2, -2.3, 0.1), p(15.2, 0, 0.1), p(8, 0, 0.1)], WALK)
    slope(m, [p(15.2, -2.3, 0.1), p(20.6, -2.3, -0.5), p(20.6, 0, -0.5), p(15.2, 0, 0.1)], WALK)
    for k in range(43):
        q = w.at(0.1 + 0.295 * k, 0, -0.15)[:2]
        m.box(q, U, (0.012, 0.012), z(0.56), z(1.4), IRON)
    for h in (0.66, 1.4):
        bar(m, w.at(0, z(h), -0.15), w.at(w.len, z(h), -0.15), 0.022, IRON)


def arched(s, r, foot, spring, n=12):
    """A round arch as an outline."""
    return [(s - r, foot), (s + r, foot),
            *((s + r * math.cos(math.pi * k / n), spring + r * math.sin(math.pi * k / n))
              for k in range(n + 1))]  # fmt: skip


def rooms(m, r, top, wall, roof, n, door=None):
    """A low flat-roofed wing with wide windows."""
    a, b, c, d = r
    ring = [(a, c), (b, c), (b, d), (a, d)]
    for i in range(4):
        w = face(m, ring[i], ring[(i + 1) % 4], wall, yard)
        k = max(1, round(w.len / 26 * n))
        holes = []
        for j in range(k):
            s = w.len * (j + 0.5) / k
            if door and not i and j == k // 2:
                h = pane(s, 0.95, z(0.1), z(2.4))
                w.sheet(Polygon(h), door, -0.2)
                w.bars(h, [[(s, z(0)), (s, z(3))]], 0.03, "iron", 0.2, 0.0)
                w.slab(s - 1.4, s + 1.4, z(2.6), z(2.8), 1.1, "trim")
            else:
                h = pane(s, 1.15, z(0.9), z(2.4))
                w.bars(h, [[(s, z(0)), (s, z(3))]], 0.08, "frame", 0.2)
            holes.append(h)
        plain(w, top, holes)
        w.slab(-0.05, w.len + 0.05, z(top - 0.05), z(top + 0.12), 0.12, "trim", back=-0.3)
    m.poly([(*yard(*q), z(top - 0.03)) for q in ring], roof)


WALKS = [  # width, line: from the sidewalk to the porch, to the red door, to the hall's arch
    (1.9, [(-331.2, 238.8), (-326.2, 246.0)]),
    (2.3, [(-326.6, 232.4), (-324.6, 235.0), (-322.6, 236.4), (-320.8, 236.2)]),
    (2.6, [(-320.6, 219.8), (-316.6, 219.6), (-315.4, 220.2)]),
    (1.7, [(-316.6, 270.2), (-318.8, 263.2)]),
]


def walks():
    return unary_union([LineString(q).buffer(w / 2, cap_style="flat") for w, q in WALKS])


def signs(m, p):
    """What stands on the lawn toward Bloomfield Avenue."""
    u = (0.545, -0.838)  # along the street
    out = (-0.838, -0.545)

    def frame(c, wide, z0, z1, mat):
        a, b = ((c[0] + u[0] * k * wide / 2, c[1] + u[1] * k * wide / 2) for k in (-1, 1))
        g = p.z(*c)
        for q in (a, b):
            m.box(q, u, (0.05, 0.05), g - 0.2, g + z1 + 0.1, mat, True)
        return g, [Wall(m, *k, MATS | {"ink": INK, "red": SCARLET, "blue": BLUE, "gold": GOLD,
                                       "green": LEAF, "case": CASE})
                   for k in ((a, b), (b, a))]  # fmt: skip

    g, both = frame((-333.6, 247.0), 3.0, 0.5, 2.3, POST)
    for w in both:
        w.slab(0.08, w.len - 0.08, g + 1.15, g + 2.3, 0.02, "white")
        for k, text in enumerate(("CHRIST EPISCOPAL CHURCH", "WORSHIP WITH US", "ALL ARE WELCOME")):
            letters.write(
                w, text, 0.13, w.len / 2, g + 2.05 - 0.2 * k, "blue" if k else "ink", 0.03
            )
        for k in range(9):  # a row of coloured figures
            c, mat = 0.5 + 0.25 * k, ("red", "gold", "green", "blue")[k % 4]
            w.flat(c - 0.05, c + 0.05, g + 1.2, g + 1.42, mat, 0.03)
        w.slab(0.08, w.len - 0.08, g + 0.45, g + 1.08, 0.02, "white")
        letters.write(w, "You are welcome here", 0.13, w.len / 2, g + 0.8, "red", 0.03, bold=False)
        letters.write(w, "if you are ...", 0.13, w.len / 2, g + 0.58, "green", 0.03, bold=False)
    g, both = frame((-336.6, 251.6), 2.4, 0.6, 1.7, POST)
    for w in both:
        w.slab(0.08, w.len - 0.08, g + 0.7, g + 1.6, 0.02, "white")
        letters.write(w, "NURSERY SCHOOL", 0.17, w.len / 2, g + 1.05, "blue", 0.03)
    g, both = frame((-327.6, 235.6), 0.9, 0.9, 1.9, POST)  # a grey notice case
    for w in both:
        w.slab(0, w.len, g + 0.95, g + 1.85, 0.08, "case")
        w.flat(0.08, w.len - 0.08, g + 1.03, g + 1.77, "glass", 0.085)
    c = (-329.8, 241.6)
    g = p.z(*c)
    m.box(c, u, (0.03, 0.03), g - 0.2, g + 1.7, IRON, True)
    a, b = ((c[0] + u[0] * k * 0.3 + out[0] * 0.04, c[1] + u[1] * k * 0.3 + out[1] * 0.04)
            for k in (-1, 1))  # fmt: skip
    for q in ((a, b), (b, a)):
        Wall(m, *q, MATS | {"blue": BLUE}).slab(0, 0.6, g + 1.2, g + 1.65, 0.015, "blue")


INK, SCARLET = ("", "trim_2a2c33", "#2a2c33"), ("", "trim_c0392b", "#c0392b")
BLUE, GOLD = ("", "trim_2f5597", "#2f5597"), ("", "trim_e0a93a", "#e0a93a")
CASE = ("metal", "trim_8a8d8f", "#8a8d8f")
LEAF = ("", "trim_3f8f55", "#3f8f55")


def planted(p):
    """The trees round the church."""
    kinds = p.d["kinds"]
    if "NorwaySpruce" not in kinds:
        kinds.append("NorwaySpruce")
    near = footprint().buffer(9)
    p.d["trees"] = [t for t in p.d["trees"] if not near.contains(Point(t[0], t[1]))]
    fir, maple = kinds.index("NorwaySpruce"), kinds.index("RedMaple")
    for x, y, h, r, k in ((-333.8, 254.6, 15.0, 1.9, fir), (-322.8, 230.6, 9.5, 4.2, maple),
                          (-325.4, 227.2, 8.5, 3.6, maple), (-322.6, 222.6, 6.5, 2.6, maple),
                          (-343.0, 269.4, 5.0, 3.6, maple), (-326.0, 270.4, 17.0, 4.0, fir),
                          (-307.4, 204.0, 3.2, 1.6, maple)):  # fmt: skip
        p.d["trees"].append([x, y, h, r, k])


def yard_round(m, p):
    for w, q in WALKS:
        ring = LineString(q).buffer(w / 2, cap_style="flat").exterior.coords[:-1]
        laid(m, p, ring, WALK, 0.04)
    for side in (-1, 1):  # rails of the straight walk
        a, b = ((x + 0.82 * side * 0.95, y - 0.57 * side * 0.95) for x, y in WALKS[0][1])
        bar(m, (*a, p.z(*a) + 0.9), (*b, p.z(*b) + 0.9), 0.022, IRON)
        for k in range(6):
            q = (a[0] + (b[0] - a[0]) * k / 5, a[1] + (b[1] - a[1]) * k / 5)
            m.box(q, U, (0.02, 0.02), p.z(*q) - 0.1, p.z(*q) + 0.9, IRON)
    c = (-315.6, 266.4)
    garden.bush(m, c, p.z(*c) - 0.1, 1.7, 2.6)  # the round dark one at the door in Park Avenue
    c = (-308.6, 206.4)
    garden.bush(m, c, p.z(*c), 0.7, 0.9, ("", "leaf_c9b24a", "#c9b24a"))
    signs(m, p)


def build(m, p):
    tower(m)
    nave(m)
    transepts(m)
    choir(m)
    turrets(m)
    link(m)
    hall(m)
    with m.inferred():
        yard_round(m, p)
    planted(p)
