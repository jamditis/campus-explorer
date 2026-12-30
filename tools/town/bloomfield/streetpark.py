"""What stands at two corners of Bloomfield Avenue: the small park at State Street with its three
flagpoles, its welcome sign and the bus shelter with a red hip roof, the tall sign of the shops at
the six corners and the low curved wall beside it.

From street-level photographs of 6 August 2018 and 26 July 2018 (tools/kit/CREDITS.md): places by
the crossing of two sight lines, within 5 m. UNVERIFIED: all sizes, the two flags beside the one of
the United States, and the words on the panels, which stay blank.
"""

import math

import civic
from facade import Wall
from letters import write
from looks import material
from shapely.geometry import Point

WHITE = ("metal", "trim_e9e9e4", "#e9e9e4")
BLACK = ("metal", "station_fence", "#232527")
CREAM = ("wood", "trim_ebe7d5", "#ebe7d5")
GREEN = ("wood", "trim_2f5a41", "#2f5a41")
RED = ("roof", "roof_8e3a36", "#8e3a36")
BRICK = material("brick", "#8a5a48")
SLAB = material("concrete", "#a9a59b")
COPING = ("stone", "trim_c9c3b4", "#c9c3b4")
GLASS = ("glass", "window", "#2b3640")
POLES = [((-130.5, -93.5), 9.0, "#e9e6da"), ((-133.4, -97.2), 11.0, None),
         ((-136.9, -101.2), 9.0, "#d8c480")]  # fmt: skip
WELCOME, SHELTER = (-140.5, -99.0), (-131.2, -118.6)
ALONG = (0.48, -0.877)  # the avenue's way to the south-east
SHOPS = (-21.5, -383.5)  # the sight line passes 10 m from here, inside a building of the plan
CORNER, LOOK = (-28.4, -375.2), (0.3, 0.954)  # the low wall at Glenwood Avenue, the way it faces
TREES = [(-128, -104), (-134, -107), (-124, -106), (-122, -101), (-128.5, -109.5),
         (-133, -112.5), (-126, -115)]  # fmt: skip
PANELS = [("#c23b36", 0.62), ("#f0eee6", 0.62), ("#2f5f93", 0.45), ("#f0eee6", 0.45),
          ("#4d7d4a", 0.45), ("#f0eee6", 0.45), ("#b9812f", 0.45)]  # fmt: skip


def spots():
    """(x, y, radius) of what the props keep away from."""
    shelter = [(SHELTER[0] + ALONG[0] * s, SHELTER[1] + ALONG[1] * s, 1.9) for s in (-1.5, 1.5)]
    return [(*q, 0.5) for q, *_ in POLES] + [(*WELCOME, 0.9), (*SHOPS, 1.9), *shelter,
                                             (*CORNER, 2.6)]  # fmt: skip


def pole(m, z0, q, high, cloth):
    r = 0.07
    for a in range(8):
        t0, t1 = math.tau * a / 8, math.tau * (a + 1) / 8
        foot = [(q[0] + r * math.cos(t), q[1] + r * math.sin(t)) for t in (t0, t1)]
        head = [(q[0] + r * 0.6 * math.cos(t), q[1] + r * 0.6 * math.sin(t)) for t in (t0, t1)]
        m.poly([(*foot[0], z0 - 0.1), (*foot[1], z0 - 0.1), (*head[1], z0 + high),
                (*head[0], z0 + high)], WHITE)  # fmt: skip
    m.box(q, (1, 0), (0.09, 0.09), z0 + high, z0 + high + 0.16, ("metal", "trim_c79a3a", "#c79a3a"))
    if not cloth:
        civic.flag(m, q, z0 + high - 0.25, math.radians(20), 2.2)
        return
    mat, u = ("", "flag_" + cloth[1:], cloth), (0.94, 0.34)
    for k in range(6):
        row = []
        for s in (1.7 * k / 6, 1.7 * (k + 1) / 6):
            w = 0.12 * math.sin(3 * s) * min(1, s)
            row.append((q[0] + u[0] * (s + 0.05) - u[1] * w, q[1] + u[1] * (s + 0.05) + u[0] * w))
        top = z0 + high - 0.25
        four = [(*row[0], top - 1.1), (*row[1], top - 1.1), (*row[1], top), (*row[0], top)]
        m.poly(four, mat)
        m.poly(four[::-1], mat)


def shelter(m, p):
    """Four brick piers, glass between those of the back and the ends, a hip roof."""
    z = min(p.z(*SHELTER), *(p.z(x, y) for x, y, _ in spots()[-2:]))
    u, v = ALONG, (-ALONG[1], ALONG[0])  # v: away from the avenue
    at = lambda s, t: (SHELTER[0] + u[0] * s + v[0] * t, SHELTER[1] + u[1] * s + v[1] * t)  # noqa: E731
    m.box(SHELTER, u, (2.7, 1.45), z - 0.4, z + 0.14, SLAB)
    for s in (-2.3, 2.3):
        for t in (-1.05, 1.05):
            m.box(at(s, t), u, (0.2, 0.2), z + 0.14, z + 2.45, BRICK)
        m.box(at(s, 0), u, (0.02, 0.85), z + 0.35, z + 2.2, GLASS)
    m.box(at(0, 1.05), u, (2.1, 0.02), z + 0.35, z + 2.2, GLASS)
    for s in (-0.7, 0.7):
        m.box(at(s, 1.05), u, (0.03, 0.03), z + 0.14, z + 2.45, BLACK)
    m.box(at(0, 0.7), u, (1.7, 0.2), z + 0.5, z + 0.58, ("wood", "trim_363a3f", "#363a3f"), True)
    for s in (-1.4, 1.4):
        m.box(at(s, 0.7), u, (0.04, 0.16), z + 0.14, z + 0.5, BLACK)
    m.box(at(0, 0), u, (2.5, 1.25), z + 2.45, z + 2.6, GREEN, True)
    eave, top = z + 2.6, z + 3.6
    ring = [at(*q) for q in ((-3.0, -1.75), (3.0, -1.75), (3.0, 1.75), (-3.0, 1.75))]
    ridge = [at(-1.3, 0), at(1.3, 0)]
    low, high = [(*q, eave) for q in ring], [(*q, top) for q in ridge]
    m.poly(low[::-1], GREEN)
    m.poly([low[0], low[1], high[1], high[0]], RED)
    m.poly([low[2], low[3], high[0], high[1]], RED)
    m.poly([low[1], low[2], high[1]], RED)
    m.poly([low[3], low[0], high[0]], RED)


def corner(m, p):
    """The low brick wall on a shallow curve, a stone coping that rises over its middle to a round
    plaque."""
    u, z = (LOOK[1], -LOOK[0]), p.z(*CORNER)
    half, bow, n = 2.5, 0.7, 10

    def at(k, back):
        s = half * (2 * k / n - 1)
        t = -bow * (s / half) ** 2 + back  # its ends come forward
        return (CORNER[0] + u[0] * s - LOOK[0] * t, CORNER[1] + u[1] * s - LOOK[1] * t)

    top = [z + 0.75 + 0.6 * math.exp(-((4.4 * (k / n - 0.5)) ** 2)) for k in range(n + 1)]
    for foot, high, a, b, mat in ((-0.3, 0.0, 0.0, 0.32, BRICK), (0.0, 0.1, -0.05, 0.37, COPING)):
        for k in range(n):
            q = [at(k, a), at(k + 1, a), at(k + 1, b), at(k, b)]
            low = (z + foot,) * 2 if mat is BRICK else (top[k], top[k + 1])
            up = (top[k] + high, top[k + 1] + high)
            m.poly([(*q[1], low[1]), (*q[0], low[0]), (*q[0], up[0]), (*q[1], up[1])], mat)
            m.poly([(*q[3], low[0]), (*q[2], low[1]), (*q[2], up[1]), (*q[3], up[0])], mat)
            m.poly([(*q[1], up[1]), (*q[0], up[0]), (*q[3], up[0]), (*q[2], up[1])], mat)
        for k, order in ((0, (0, 1)), (n, (1, 0))):
            ends = [at(k, a), at(k, b)]
            low = z + foot if mat is BRICK else top[k]
            e, f = (ends[i] for i in order)
            m.poly([(*e, low), (*f, low), (*f, top[k] + high), (*e, top[k] + high)], mat)
    for r, out, mat in ((0.36, 0.03, COPING), (0.29, 0.05, RED)):
        ring = []
        for k in range(16):
            t = math.tau * k / 16
            s = r * math.cos(t)
            ring.append((CORNER[0] - u[0] * s + LOOK[0] * out, CORNER[1] - u[1] * s + LOOK[1] * out,
                         z + 0.86 + r * math.sin(t)))  # fmt: skip
        m.poly(ring, mat)


def board(m, p, at, face, wide, foot, top, mats):
    """A two-sided board on two posts that looks along `face`; returns both sides as walls."""
    d = math.hypot(*face)
    u = (-face[1] / d, face[0] / d)
    z = p.z(*at)
    ends = [(at[0] + u[0] * s, at[1] + u[1] * s) for s in (-wide / 2, wide / 2)]
    for q in ends:
        m.box(q, u, (0.09, 0.09), z - 0.3, z + top + 0.05, mats["post"])
    m.box(at, u, (wide / 2, 0.06), z + foot, z + top, mats["field"], True)
    n = (face[0] / d * 0.06, face[1] / d * 0.06)
    a, b = ends
    return z, [Wall(m, (a[0] + n[0], a[1] + n[1]), (b[0] + n[0], b[1] + n[1]), mats),
               Wall(m, (b[0] - n[0], b[1] - n[1]), (a[0] - n[0], a[1] - n[1]), mats)]  # fmt: skip


def signs(m, p):
    mats = {"post": WHITE, "field": CREAM, "green": GREEN, "ink": RED}
    z, sides = board(m, p, WELCOME, (-0.6, 0.8), 1.3, 0.9, 2.3, mats)
    for w in sides:
        w.flat(0.12, 1.18, z + 1.0, z + 1.32, "green", 0.01)
        write(w, "WELCOME", 0.14, 0.65, z + 1.95, "green", 0.02)
        write(w, "TO", 0.09, 0.65, z + 1.73, "green", 0.02)
        write(w, "BLOOMFIELD", 0.13, 0.65, z + 1.47, "ink", 0.02, wide=0.8)
    mats = {"post": BLACK, "field": BLACK, "light": CREAM}
    mats |= {c: ("plaster", "sign_" + c[1:], c) for c, _ in PANELS}
    z, sides = board(m, p, SHOPS, (0.8, -0.6), 3.0, 1.6, 7.4, mats)
    for w in sides:
        write(w, "BLOOMFIELD", 0.24, 1.5, z + 6.9, "light", 0.02)
        write(w, "STATION", 0.24, 1.5, z + 6.55, "light", 0.02)
        top = z + 6.35
        for c, high in PANELS:
            w.flat(0.22, 2.78, top - high, top, c, 0.02)
            top -= high + 0.12


def build(m, p):
    with m.inferred():
        for q, high, cloth in POLES:
            pole(m, p.z(*q), q, high, cloth)
        shelter(m, p)
        signs(m, p)
        corner(m, p)


def plant(p):
    """The park's dense trees (2018), where the survey has fewer."""
    n, d = 0, p.d
    for x, y in TREES:
        if all(math.dist((x, y), t[:2]) > 3.5 for t in d["trees"]) and p.props.lawn.contains(
            Point(x, y)
        ):
            high = 8.0 + (x * 7 + y * 3) % 2
            d["trees"].append([x, y, round(high, 1), 3.2, d["kinds"].index("RedMaple")])
            p.props.hold(x, y, 0.45)
            n += 1
    return n
