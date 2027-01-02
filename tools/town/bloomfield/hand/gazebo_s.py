"""The white gazebo by Toney's Brook, from a photograph (Toneys_Brook_gazebo_Glen_Ridge_jeh.JPG on
Wikimedia Commons): eight posts with curved braces under a row of slats, a rail, lattice round its
foot, a grey metal roof with a small cupola. The side with the steps from the aerial of 2020."""

import math

import looks
from facade import Wall
from forms import ring, turned
from shapely.geometry import Point

ID = "s-526_382"
C, R = (-526.6, 382.1), 2.75
WHITE = looks.paint("#f4f3ee")
FLOOR = looks.paint("#b5b1a8")
ROOF = ("metal", "roof_565b5e", "#565b5e")
LATTICE, GAP = looks.paint("#e6e4dc"), looks.paint("#77746b")
EAVE, GATE = 3.05, 6  # the side with the steps
TURN = math.radians(1.5)  # the steps look a little east of south


def footprint():
    return Point(C).buffer(0.1)


def green():
    return Point(C).buffer(5.5)


def lattice(m, z0, z):
    """Crossed laths between two boards round the foot."""
    pts = ring(C, R + 0.2, 8, TURN)
    for a, b in zip(pts, [*pts[1:], pts[0]], strict=True):
        w = Wall(m, a, b, {"gap": GAP, "lath": LATTICE})
        lo, hi, n = z0 + 0.04, z - 0.12, 9
        w.flat(0.08, w.len - 0.08, lo, hi, "gap", 0.01)
        step = (w.len - 0.16) / n
        for j in range(n):
            s = 0.08 + step * j
            for e, f in ((s, s + step), (s + step, s)):
                q = [(e - 0.025, lo), (e + 0.025, lo), (f + 0.025, hi), (f - 0.025, hi)]
                m.poly([w.at(x, y, 0.02) for x, y in q], LATTICE)


def seams(m, left, right, e):
    """The raised seams of one roof face between two hips, each (its foot, its top)."""
    for j in range(6):
        t = j / 6
        a, b = ([x + (y - x) * t for x, y in zip(left[n], right[n], strict=True)] for n in (0, 1))
        for out in (1, -1):
            way = [(right[0][n] - left[0][n]) * 0.012 * out for n in (0, 1)]
            line = [(a[0] + way[0], a[1] + way[1], e + 0.12), (b[0], b[1], e + 1.75),
                    (b[0], b[1], e + 1.79), (a[0], a[1], e + 0.17)]  # fmt: skip
            m.poly(line if out > 0 else line[::-1], ROOF)


def build(m, p):
    z0 = p.z(*C)
    z = z0 + 0.5
    pts = ring(C, R, 8, TURN)
    turned(m, C, [(R + 0.2, z0 - 0.4), (R + 0.2, z)], WHITE, 8, TURN)
    m.poly([(*q, z) for q in ring(C, R + 0.2, 8, TURN)], FLOOR)
    lattice(m, z0, z)
    for k in range(8):
        a, b = pts[k], pts[(k + 1) % 8]
        d = math.dist(a, b)
        u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        m.box(a, u, (0.08, 0.08), z, z0 + EAVE, WHITE)
        m.box(mid, u, (d / 2, 0.06), z0 + EAVE - 0.36, z0 + EAVE - 0.28, WHITE, bottom=True)
        m.box(mid, u, (d / 2, 0.06), z0 + EAVE - 0.06, z0 + EAVE, WHITE, bottom=True)
        for j in range(16):
            t = d * ((j + 0.5) / 16 - 0.5)
            c = (mid[0] + u[0] * t, mid[1] + u[1] * t)
            m.box(c, u, (0.03, 0.025), z0 + EAVE - 0.28, z0 + EAVE - 0.06, WHITE, top=False)
        for e, s in ((a, 1), (b, -1)):  # the braces that make an arch between two posts
            v = (u[1], -u[0])
            top, foot = z0 + EAVE - 0.36, z0 + EAVE - 0.95
            line = [(0.0, foot), (0.12, foot + 0.35), (0.32, top - 0.12), (0.65, top)]
            for side in (0.03, -0.03):
                q = [
                    (e[0] + s * u[0] * t + v[0] * side, e[1] + s * u[1] * t + v[1] * side, h)
                    for t, h in [*line, (0.0, top)]
                ]
                for i in range(1, 4):
                    f = [q[4], q[i - 1], q[i]]
                    m.poly(f if (s > 0) == (side > 0) else f[::-1], WHITE)
        if k == GATE:
            n = (u[1], -u[0])
            m.box(
                (mid[0] + n[0] * 0.38, mid[1] + n[1] * 0.38),
                u,
                (0.8, 0.18),
                z0 - 0.3,
                z0 + 0.25,
                WHITE,
            )
            continue
        for lo, hi in ((0.12, 0.2), (0.85, 0.95)):
            m.box(mid, u, (d / 2, 0.04), z + lo, z + hi, WHITE, bottom=True)
        for j in range(1, 11):
            t = d * (j / 11 - 0.5)
            m.box(
                (mid[0] + u[0] * t, mid[1] + u[1] * t), u, (0.035, 0.035), z + 0.2, z + 0.85, WHITE
            )
    e, k = z0 + EAVE, TURN
    m.poly([(*q, e) for q in ring(C, R + 0.4, 8, k)[::-1]], WHITE)
    turned(m, C, [(R + 0.4, e), (R + 0.4, e + 0.12)], WHITE, 8, k)
    turned(m, C, [(R + 0.42, e + 0.12), (0.3, e + 1.75)], ROOF, 8, k)
    for c, d in zip(ring(C, R + 0.42, 8, k), ring(C, 0.3, 8, k), strict=True):  # raised seams
        for q, r in zip(ring(C, R + 0.42, 8, k), ring(C, 0.3, 8, k), strict=True):
            if 0.1 < math.dist(c, q) < 2.6 and (c[0] - C[0]) * (q[1] - C[1]) > (
                c[1] - C[1]
            ) * (q[0] - C[0]):
                seams(m, (c, d), (q, r), e)
    turned(m, C, [(0.27, e + 1.6), (0.27, e + 2.25), (0.4, e + 2.3)], WHITE, 8, k)
    turned(m, C, [(0.4, e + 2.3), (0.03, e + 2.75), (0, e + 3.0)], ROOF, 8, k)
