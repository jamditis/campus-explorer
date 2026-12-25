"""The painted title cards of the travel film: our own drawings, made of flat gouache shapes (gouache.py).
card(name)(frame) gives an rgb float picture 1440 x 1080. Movement is on every second picture, the paint edge changes every sixth frame."""

import functools
import sys

import numpy as np
from gouache import *

sys.path.append(D + "..")
import machine

C = dict(
    cream="#f1e3c2",
    sand="#e3c48f",
    ochre="#dc9a34",
    brick="#c4502c",
    red="#9e2b20",
    teal="#2f7a78",
    deep="#1d4650",
    olive="#74823a",
    moss="#4b5a2c",
    navy="#1f2b3d",
    sky="#93bdb8",
    pink="#e5a184",
    white="#f8efda",
    ink="#2a221c",
    stone="#cbb893",
    grey="#8b9593",
)
THREE = lambda f: int(f * 3 // 4) // 2 * 8 / 3  # every second picture of the 18 a second


def ease(t):
    t = min(max(t, 0), 1)
    return 1 - (1 - t) ** 3


class Card:
    """layers: list of (paint function(layer, boil), motion function(frame) -> (dx, dy) or None when unseen)."""

    def __init__(s, bg, layers, tooth=1.0):
        s.bg, s.layers, s.tooth, s.mem = bg, layers, tooth, {}

    def sheet(s, i, boil):
        if (i, boil) not in s.mem:
            L = Layer()
            s.layers[i][0](L, boil)
            ys, xs = np.nonzero(L.a > 0.004)
            if not len(xs):
                s.mem[i, boil] = None
            else:
                x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
                q = Layer(1, 1)
                q.c, q.a = (
                    L.c[y0:y1, x0:x1].astype(np.float16),
                    L.a[y0:y1, x0:x1].astype(np.float16),
                )
                s.mem[i, boil] = (q, x0, y0)
        return s.mem[i, boil]

    def __call__(s, f, paper_on=True):
        g = THREE(f)
        boil = (int(f) // 6) % 3
        im = s.bg().c.copy() if "bg" not in s.mem else s.mem["bg"].copy()
        s.mem.setdefault("bg", im.copy())
        for i, (_, mv) in enumerate(s.layers):
            d = mv(f if hasattr(mv, "exact") else g) if mv else (0, 0)
            if d is None:
                continue
            q = s.sheet(i, boil)
            if q:
                over(im, q[0], q[1] + d[0], q[2] + d[1])
        return paper(im, s.tooth) if paper_on else im


def after(n):
    return between(n, 9999)


def between(a, b):
    """There from frame a to b of the card, to the picture; movement alone goes in steps of two pictures."""

    def m(f):
        return (0, 0) if a <= f + 0.01 < b else None

    m.exact = True
    return m


def slide(x, y, a=0, n=12):
    return lambda f: None if f < a else (x * (1 - ease((f - a) / n)), y * (1 - ease((f - a) / n)))


# ---- the cast ----
def pine(L, x, base, h, col, seed, b=0, tiers=4):
    paint(
        L,
        box(x - h * 0.022, base - h * 0.2, x + h * 0.022, base),
        C["ink"],
        seed + 9,
        90,
        0.2,
        0.5,
        1,
        b,
    )
    for i in range(tiers):
        t = i / tiers
        w = h * (0.27 - 0.17 * t)
        y1 = base - h * (0.1 + 0.8 * t)
        y0 = y1 - h * (0.36 - 0.05 * i)
        paint(
            L,
            [
                (x - w, y1),
                (x - w * 0.5, y1 + h * 0.012),
                (x, y1 - h * 0.012),
                (x + w * 0.55, y1 + h * 0.015),
                (x + w, y1),
                (x + w * 0.06, y0),
                (x - w * 0.05, y0),
            ],
            col,
            seed + i,
            72,
            0.45,
            0.8,
            1,
            b,
        )


def round_tree(L, x, base, r, col, seed, b=0, trunk=1.2):
    paint(
        L,
        line([(x, base), (x + r * 0.03, base - r * trunk)], r * 0.16, r * 0.09),
        C["ink"],
        seed + 5,
        90,
        0.2,
        0.5,
        1,
        b,
    )
    paint(
        L,
        curve(
            [
                (x + r * a * np.cos(q), base - r * (trunk + 0.55) - r * a * 1.02 * np.sin(q))
                for q, a in zip(
                    np.linspace(0, 5.6, 9),
                    [1, 1.05, 0.93, 1.02, 0.96, 1.05, 0.94, 1.03, 0.97],
                    strict=False,
                )
            ],
            True,
        ),
        col,
        seed,
        35,
        0.8,
        1.2,
        1.2,
        b,
    )


def bell_tower(L, x, base, w, h, seed, b=0, wall="white", roof="brick", dark="deep", face=True):
    paint(L, box(x - w / 2, base - h, x + w / 2, base), C[wall], seed, 88, 0.3, 0.5, 1, b)
    paint(
        L,
        box(x - w * 0.37, base - h * 1.2, x + w * 0.37, base - h),
        C[wall],
        seed + 1,
        88,
        0.3,
        0.5,
        1,
        b,
    )
    paint(
        L,
        box(x - w * 0.58, base - h * 1.015, x + w * 0.58, base - h * 0.975),
        C["stone"],
        seed + 2,
        0,
        0.3,
        0.4,
        1,
        b,
    )
    for d in (-0.15, 0.15):
        paint(
            L,
            arch(x + w * (d - 0.1), x + w * (d + 0.1), base - h * 1.03, base - h * 1.15),
            C[dark],
            seed + 3,
            90,
            0.1,
            0.4,
            1,
            b,
        )
    paint(
        L,
        [
            (x - w * 0.64, base - h * 1.19),
            (x + w * 0.64, base - h * 1.19),
            (x + w * 0.2, base - h * 1.32),
            (x - w * 0.2, base - h * 1.32),
        ],
        C[roof],
        seed + 4,
        2,
        0.5,
        0.5,
        1.3,
        b,
    )
    if face:
        r = w * 0.25
        y = base - h * 0.84
        paint(L, ell(x, y, r), C["navy"], seed + 5, 20, 0.2, 0.4, 1, b)
        paint(L, ell(x, y, r * 0.8), C["cream"], seed + 6, 20, 0.15, 0.4, 1, b)
        paint(L, line([(x, y), (x, y - r * 0.65)], r * 0.12), C["navy"], 7, 90, 0, 0.2, 1, b)
        paint(
            L, line([(x, y), (x + r * 0.42, y + r * 0.22)], r * 0.15), C["navy"], 8, 0, 0, 0.2, 1, b
        )


def cupola(L, x, base, w, h, seed, b=0, dome="teal", body="red"):
    paint(L, box(x - w * 0.5, base - h * 0.5, x + w * 0.5, base), C[body], seed, 88, 0.3, 0.5, 1, b)
    for d in (-0.24, 0.24):
        paint(
            L,
            arch(x + w * (d - 0.13), x + w * (d + 0.13), base - h * 0.1, base - h * 0.36),
            C["cream"],
            seed + 1,
            90,
            0.1,
            0.4,
            1,
            b,
        )
    paint(
        L,
        box(x - w * 0.62, base - h * 0.55, x + w * 0.62, base - h * 0.48),
        C["sand"],
        seed + 2,
        0,
        0.2,
        0.4,
        1,
        b,
    )
    paint(
        L,
        np.vstack([ell(x, base - h * 0.55, w * 0.5, h * 0.3, 0, 180, 360, 30)]),
        C[dome],
        seed + 3,
        60,
        0.4,
        0.6,
        1.2,
        b,
    )
    paint(
        L,
        line([(x, base - h * 0.82), (x, base - h)], w * 0.09, w * 0.03),
        C[dome],
        seed + 4,
        90,
        0.1,
        0.3,
        1,
        b,
    )
    paint(L, ell(x, base - h * 0.9, w * 0.07), C["ochre"], seed + 5, 0, 0, 0.3, 1, b)


def hall(
    L,
    x0,
    x1,
    base,
    h,
    seed,
    b=0,
    wall="white",
    roof="brick",
    wins=5,
    dark="deep",
    arches=False,
    rh=0.36,
    sk=0.0,
):
    w = x1 - x0
    ov = h * 0.1
    paint(L, box(x0, base - h, x1, base), C[wall], seed, 88, 0.35, 0.5, 1, b)
    for i in range(wins):
        c = x0 + w * (i + 0.5) / wins
        q = w / wins * 0.22
        paint(
            L,
            arch(c - q * 1.25, c + q * 1.25, base, base - h * 0.5)
            if arches
            else arch(c - q, c + q, base - h * 0.24, base - h * 0.62),
            C[dark],
            seed + 2 + i,
            90,
            0.15,
            0.4,
            1,
            b,
        )
    paint(
        L,
        [
            (x0 - ov, base - h * 0.97),
            (x1 + ov, base - h * 0.97),
            (x1 - h * 0.3, base - h * (1 + rh)),
            (x0 + h * 0.3, base - h * (1 + rh)),
        ],
        C[roof],
        seed + 1,
        1,
        0.5,
        0.5,
        1.3,
        b,
    )


def campus(L, x, y, k, b=0, seed=100):
    """The whole place as one small paper toy, k = scale, (x, y) = foot of its middle."""
    round_tree(L, x - 205 * k, y + 4 * k, 26 * k, C["ochre"], seed + 60, b)
    round_tree(L, x + 218 * k, y + 6 * k, 30 * k, C["ochre"], seed + 61, b)
    hall(L, x - 180 * k, x - 60 * k, y, 58 * k, seed, b, wins=4)
    bell_tower(L, x - 34 * k, y, 50 * k, 128 * k, seed + 10, b)
    hall(L, x - 6 * k, x + 196 * k, y, 64 * k, seed + 20, b, wins=6, arches=True)
    for d in (40, 95, 150):
        cupola(L, x + d * k, y - 82 * k, 22 * k, 46 * k, seed + 30 + d, b)
    pine(L, x + 176 * k, y + 8 * k, 74 * k, C["moss"], seed + 70, b)
    pine(L, x - 118 * k, y + 8 * k, 66 * k, C["moss"], seed + 80, b)


def hawk(L, x, y, k, b=0, seed=200, turn=0, col="red"):
    """A red hawk that sits, seen from the side (looks left, or right with turn=1), feet at (x, y)."""
    s = -1 if turn else 1
    P = lambda q: [(x + s * a * k, y + c * k) for a, c in q]
    dark = "#6f2417"
    paint(
        L,
        P([(14, -16), (36, -4), (58, 58), (34, 66), (18, 60), (8, 2)]),
        dark,
        seed,
        64,
        0.35,
        0.8,
        1.4,
        b,
    )  # tail
    for i in (0, 1):
        paint(
            L,
            line(P([(27 + 8 * i, 34 + 14 * i), (51 + 6 * i, 28 + 14 * i)]), 5 * k),
            C["ochre"],
            seed + 30 + i,
            0,
            0.1,
            0.4,
            1,
            b,
        )
    paint(
        L,
        curve(
            P(
                [
                    (-22, -172),
                    (2, -178),
                    (30, -160),
                    (46, -122),
                    (46, -74),
                    (34, -22),
                    (8, 2),
                    (-22, -6),
                    (-44, -42),
                    (-54, -90),
                    (-50, -132),
                    (-38, -158),
                ]
            ),
            True,
        ),
        C[col],
        seed + 1,
        74,
        0.35,
        0.8,
        1.3,
        b,
    )
    paint(
        L,
        curve(
            P(
                [
                    (-34, -134),
                    (-50, -96),
                    (-44, -48),
                    (-22, -12),
                    (-10, -44),
                    (-8, -96),
                    (-18, -128),
                ]
            ),
            True,
        ),
        C["cream"],
        seed + 2,
        80,
        0.3,
        0.7,
        1,
        b,
    )
    for i in range(7):
        paint(
            L,
            line(
                P([(-40 + 6 * (i % 3), -112 + 14 * i), (-34 + 6 * (i % 3), -98 + 14 * i)]),
                7 * k,
                2 * k,
            ),
            "#8a3a22",
            seed + 20 + i,
            70,
            0,
            0.4,
            1,
            b,
        )
    paint(
        L,
        curve(
            P(
                [
                    (6, -148),
                    (34, -128),
                    (50, -82),
                    (46, -30),
                    (34, 22),
                    (20, -10),
                    (0, -62),
                    (-6, -112),
                ]
            ),
            True,
        ),
        dark,
        seed + 3,
        72,
        0.45,
        0.8,
        1.5,
        b,
    )  # wing
    for i in range(3):
        paint(
            L,
            line(
                curve(
                    P(
                        [
                            (10 + 9 * i, -84 + 12 * i),
                            (22 + 8 * i, -46 + 12 * i),
                            (30 + 3 * i, -12 + 8 * i),
                        ]
                    )
                ),
                4 * k,
                2 * k,
            ),
            C[col],
            seed + 33 + i,
            80,
            0,
            0.4,
            1,
            b,
        )
    paint(
        L,
        curve(
            P(
                [
                    (-44, -178),
                    (-36, -196),
                    (-14, -205),
                    (10, -198),
                    (24, -178),
                    (24, -154),
                    (0, -142),
                    (-26, -146),
                    (-42, -158),
                ]
            ),
            True,
        ),
        C[col],
        seed + 4,
        20,
        0.25,
        0.6,
        1,
        b,
    )
    paint(
        L,
        curve(
            P(
                [
                    (-38, -186),
                    (-56, -183),
                    (-68, -170),
                    (-69, -152),
                    (-60, -161),
                    (-46, -163),
                    (-36, -164),
                ]
            )
        ),
        C["navy"],
        seed + 5,
        10,
        0,
        0.3,
        1,
        b,
    )
    paint(
        L,
        P([(-37, -187), (-49, -185), (-48, -164), (-36, -164)]),
        C["ochre"],
        seed + 36,
        80,
        0.1,
        0.4,
        1,
        b,
    )
    paint(L, ell(x - s * 24 * k, y - 178 * k, 8.5 * k), "#f3c24e", seed + 6, 0, 0, 0.3, 1, b)
    paint(L, ell(x - s * 26 * k, y - 177 * k, 4.8 * k), C["ink"], seed + 7, 0, 0, 0.3, 1, b)
    paint(
        L, line(P([(-42, -186), (-12, -190)]), 9 * k, 5 * k), dark, seed + 8, 0, 0, 0.3, 1, b
    )  # the brow that makes it a hawk
    for d in (-18, 6):
        paint(
            L,
            P([(d, -8), (d + 11, -8), (d + 9, 6), (d + 15, 13), (d - 12, 13), (d - 1, 5)]),
            C["ochre"],
            seed + 9 + d,
            80,
            0.1,
            0.4,
            1,
            b,
        )


def train(L, x, base, k, cars, b=0, seed=300):
    """Double-deck cars from the side: silver, one dark window band above the other, a stripe."""
    for i in range(cars):
        a = x + i * 430 * k
        paint(
            L,
            np.vstack(
                [
                    ell(a + 22 * k, base - 128 * k, 22 * k, 22 * k, 0, 180, 270, 10),
                    ell(a + 398 * k, base - 128 * k, 22 * k, 22 * k, 0, 270, 360, 10),
                    [(a + 420 * k, base - 22 * k), (a, base - 22 * k)],
                ]
            ),
            "#b9c0b8",
            seed + i,
            0,
            0.4,
            0.4,
            1.2,
            b,
        )
        for r, y in enumerate((118, 72)):
            for j in range(9):
                q = a + (22 + 43 * j) * k
                paint(
                    L,
                    box(q, base - y * k, q + 32 * k, base - (y - 22) * k),
                    C["navy"] if (i * 9 + j * 5 + r) % 7 else C["ochre"],
                    seed + j,
                    0,
                    0.15,
                    0.3,
                    1,
                    b,
                )
        paint(
            L,
            box(a, base - 90 * k, a + 420 * k, base - 80 * k),
            C["brick"],
            seed + 40 + i,
            0,
            0.5,
            0.3,
            1,
            b,
        )
        for j in (60, 100, 320, 360):
            paint(
                L, ell(a + j * k, base - 14 * k, 13 * k), C["ink"], seed + 50 + j, 0, 0.1, 0.3, 1, b
            )


def lamp(L, x, base, h, lit, b=0, seed=400, pole="ink"):
    paint(
        L,
        line([(x, base), (x, base - h)], h * 0.035, h * 0.022),
        C[pole],
        seed,
        90,
        0.15,
        0.3,
        1,
        b,
    )
    paint(
        L,
        box(x - h * 0.06, base - h * 0.04, x + h * 0.06, base),
        C[pole],
        seed + 1,
        0,
        0.1,
        0.3,
        1,
        b,
    )
    if lit:
        [
            paint(L, ell(x, base - h * 1.07, h * q), c, seed + 2, 40, 0.35, 1.4, 0.8, b, al)
            for q, c, al in ((0.27, "#8a5f2c", 0.30), (0.18, "#d58f33", 0.55))
        ]
    paint(
        L,
        ell(x, base - h * 1.07, h * 0.085),
        "#fbd56a" if lit else "#5c6970",
        seed + 3,
        30,
        0.2,
        0.5,
        1,
        b,
    )
    paint(
        L,
        [(x - h * 0.07, base - h * 1.13), (x + h * 0.07, base - h * 1.13), (x, base - h * 1.2)],
        C[pole],
        seed + 4,
        0,
        0.1,
        0.3,
        1,
        b,
    )


def person(L, x, base, h, seed, b=0, lean=0, face=1, stride=0.5, col="white", coat=0):
    """One of the quiet ones: a plain white figure in mid step, arms down."""
    k = h / 100
    P = lambda q: [(x + face * (a + lean * -c / 100) * k, base + c * k) for a, c in q]
    s = stride * 9
    for q in (
        [(-6, -46), (3, -46), (1 - s * 0.4, -22), (-3 - s, -2), (-9 - s, -2), (-6 - s * 0.7, -22)],
        [(-3, -46), (7, -46), (6 + s * 0.8, -22), (7 + s, 0), (1 + s, 0), (0 + s * 0.5, -22)],
    ):
        paint(L, P(q), C[col], seed + 1, 86, 0.3, 0.5, 1.2, b)
    for d in (-1, 1):
        paint(
            L,
            P([(-6 * d - 3, -3 if d > 0 else -4), (4 + d * s, -4), (9 + d * s, 1), (-1 + d * s, 1)])
            if 0
            else P(
                [(d * s - 5 + d, -4), (d * s + 3 + d, -4), (d * s + 8 + d, 0), (d * s - 5 + d, 0)]
            ),
            C[col],
            seed + 2,
            0,
            0.1,
            0.3,
            1,
            b,
        )
    paint(
        L,
        curve(
            P(
                [
                    (-9, -80),
                    (0, -84),
                    (9, -80),
                    (10, -62),
                    (9 + 3 * coat, -44 + 14 * coat),
                    (-8 - 3 * coat, -44 + 14 * coat),
                    (-10, -62),
                ]
            ),
            True,
        ),
        C[col],
        seed + 3,
        84,
        0.4,
        0.6,
        1.4,
        b,
    )
    paint(
        L,
        curve(
            P(
                [
                    (-9, -79),
                    (-13 - s * 0.3, -62),
                    (-11 - s * 0.5, -45),
                    (-7 - s * 0.4, -45),
                    (-6, -62),
                ]
            ),
            True,
        ),
        "#e6dcc4",
        seed + 4,
        84,
        0.2,
        0.4,
        1,
        b,
    )
    paint(
        L,
        curve(
            P([(6, -79), (11 + s * 0.4, -62), (13 + s * 0.7, -47), (9 + s * 0.7, -46), (5, -62)]),
            True,
        ),
        "#ddd2b8",
        seed + 5,
        84,
        0.2,
        0.4,
        1,
        b,
    )
    paint(
        L,
        curve(P([(-5, -92), (0, -99), (6, -96), (7, -90), (4, -85), (-2, -84)]), True),
        C[col],
        seed + 6,
        40,
        0.15,
        0.4,
        1,
        b,
    )
    paint(L, P([(-3, -86), (4, -86), (4, -80), (-3, -80)]), C[col], seed + 7, 80, 0, 0.3, 1, b)


def skyline(L, x0, x1, base, h, seed, b=0, col="teal"):
    x = x0
    pts = [(x0, base)]
    w = x1 - x0
    for i, (dx, q) in enumerate(
        [
            (5, 0.2),
            (4, 0.34),
            (5, 0.28),
            (3, 0.5),
            (4, 0.38),
            (2.4, 0.46),
            (1.2, 1.0),
            (2.4, 0.5),
            (5, 0.3),
            (4, 0.44),
            (3, 0.3),
            (6, 0.24),
            (4, 0.36),
            (3, 0.56),
            (3, 0.4),
            (5, 0.3),
            (3.4, 0.62),
            (2.4, 0.84),
            (3, 0.66),
            (4, 0.4),
            (5, 0.24),
            (5, 0.15),
        ]
    ):
        q0 = x
        x += dx / 82 * w
        pts += (
            [(q0, base - h * 0.62), ((q0 + x) / 2, base - h), (x, base - h * 0.62)]
            if q == 1
            else [(q0, base - h * q), (x, base - h * q)]
        )
    paint(L, pts + [(x, base)], C[col], seed, 88, 0.25, 0.3, 1, b)


# ---- the cards ----
def leader(n):
    """Four, three, two, one: four pines, three arches, two cupolas, one hawk; each half a second."""
    bg = {4: "sky", 3: "ochre", 2: "pink", 1: "cream"}[n]

    def draw(L, b):
        paint(
            L,
            ell(720, 540, 430),
            C[{4: "cream", 3: "cream", 2: "cream", 1: "sky"}[n]],
            40 + n,
            35,
            0.5,
            1.4,
            1.2,
            b,
        )
        if n == 4:
            for i, (x, h) in enumerate([(425, 430), (620, 560), (820, 490), (1010, 390)]):
                pine(L, x, 830 + (i % 2) * 24, h, C["moss" if i % 2 else "teal"], 500 + 20 * i, b)
        if n == 3:
            paint(L, box(330, 340, 1110, 800), C["white"], 510, 88, 0.5, 0.7, 1, b)
            paint(L, box(300, 300, 1140, 352), C["brick"], 511, 0, 0.6, 0.6, 1.4, b)
            for i in range(3):
                paint(
                    L,
                    arch(392 + 240 * i, 568 + 240 * i, 800, 480),
                    C["navy"],
                    512 + i,
                    90,
                    0.3,
                    0.6,
                    1,
                    b,
                )
        if n == 2:
            for i, x in enumerate((540, 900)):
                cupola(L, x, 790 + 0 * i, 230, 520, 520 + 20 * i, b)
            paint(L, box(300, 785, 1140, 850), C["brick"], 530, 0, 0.8, 0.6, 1.4, b)
        if n == 1:
            hawk(L, 725, 820, 3.05, b)
            paint(
                L,
                line(curve([(420, 872), (720, 858), (1020, 878)]), 34, 20),
                C["ink"],
                540,
                1,
                0.5,
                0.8,
                1,
                b,
            )

    return Card(lambda: ground(C[bg], 20 + n, 8), [(draw, None)])


def main_title():
    def far(L, b):
        skyline(L, 60, 330, 742, 74, 600, b, "grey")
        paint(
            L,
            np.vstack(
                [
                    curve([(-40, 745), (240, 735), (560, 750), (800, 742)]),
                    [(800, 1120), (-40, 1120)],
                ]
            ),
            "#7fa08d",
            601,
            -4,
            0.7,
            1,
            1,
            b,
        )

    def sun(L, b):
        paint(L, ell(255, 600, 104), C["ochre"], 602, 40, 0.45, 1, 1.2, b)

    hill1 = curve(
        [(-60, 900), (220, 872), (520, 812), (760, 736), (960, 690), (1200, 672), (1520, 676)]
    )
    hill2 = curve([(-60, 975), (300, 962), (720, 905), (1100, 880), (1520, 896)])

    def back(L, b):
        paint(
            L, np.vstack([hill1, [(1520, 1130), (-60, 1130)]]), C["olive"], 603, -14, 0.8, 1, 1.2, b
        )

    def town(L, b):
        campus(L, 1060, 700, 1.42, b)

    def front(L, b):
        paint(
            L, np.vstack([hill2, [(1520, 1130), (-60, 1130)]]), C["moss"], 604, -5, 0.8, 1, 1.2, b
        )
        for i, (x, y, r) in enumerate(
            [(610, 878, 40), (700, 872, 33), (1330, 850, 46), (930, 868, 30)]
        ):
            round_tree(L, x, y, r, C[["brick", "ochre", "brick", "ochre"][i]], 610 + 8 * i, b, 0.9)
        paint(L, line([(-20, 1012), (1480, 1012)], 9), C["ink"], 640, 0, 0.4, 0.5, 1, b)

    def tr(L, b):
        train(L, 0, 1010, 0.56, 3, b)

    def words(L, b):
        text(L, "A visit to", 120, 168, 92, C["brick"], 11, boil=b)
        text(L, "Montclair State", 112, 312, 172, C["navy"], 12, boil=b)
        text(L, "University", 112, 470, 172, C["navy"], 13, boil=b)

    return Card(
        lambda: ground("#ecd9ae", 5, 5),
        [
            (far, None),
            (sun, lambda f: (0, 150 * (1 - ease(f / 30)))),
            (back, None),
            (town, slide(0, 300, 6, 15)),
            (front, None),
            (tr, lambda f: (-760 + 7.5 * f, 0)),
            (words, after(3)),
        ],
    )


def hill():
    h = lambda x: 965 - 620 / (1 + np.exp(-(x - 690) / 150))
    xs = np.linspace(-60, 1500, 80)
    path = lambda x: (h(x) - 34, np.degrees(np.arctan((h(x + 4) - h(x - 4)) / 8)))

    def ground2(L, b):
        paint(
            L,
            np.vstack([np.stack([xs, h(xs)], 1), [(1500, 1140), (-60, 1140)]]),
            C["teal"],
            701,
            -32,
            1,
            1,
            1.4,
            b,
        )
        paint(
            L,
            np.vstack(
                [
                    np.stack([xs[30:], h(xs[30:]) + 260 + 40 * np.sin(xs[30:] / 170)], 1),
                    [(1500, 1140), (560, 1140)],
                ]
            ),
            C["deep"],
            702,
            -30,
            1,
            1,
            1.4,
            b,
        )

    def top(L, b):
        campus(L, 1215, 368, 0.86, b)

    def sun(L, b):
        paint(L, ell(245, 250, 92), C["white"], 703, 40, 0.45, 1, 1.2, b)

    def w(L, b):
        text(
            L,
            "A campus on a hill.",
            88,
            0,
            128,
            C["white"] if 0 else C["navy"],
            21,
            path=path,
            boil=b,
            bounce=0.7,
        )

    return Card(
        lambda: ground(C["pink"], 6, 12), [(sun, None), (ground2, None), (top, None), (w, None)]
    )


def timetable():
    def clock(L, b):
        paint(L, line([(1030, -20), (1030, 180)], 26), C["ink"], 710, 90, 0.2, 0.4, 1, b)
        paint(L, ell(1030, 372, 236), C["ink"], 711, 30, 0.4, 0.8, 1, b)
        paint(L, ell(1030, 372, 204), C["cream"], 712, 30, 0.4, 0.8, 1, b)
        for i in range(12):
            a = np.radians(30 * i)
            u = np.array([np.sin(a), -np.cos(a)])
            paint(
                L,
                line(
                    [(1030, 372) + u * (150 if i % 3 else 138), (1030, 372) + u * 182],
                    9 if i % 3 else 17,
                ),
                C["ink"],
                713 + i,
                90,
                0,
                0.4,
                1,
                b,
            )
        a = np.radians(170.5)
        u = np.array([np.sin(a), -np.cos(a)])
        paint(
            L,
            line([(1030, 372) - u * 22, (1030, 372) + u * 104], 22, 12),
            C["ink"],
            730,
            0,
            0.1,
            0.4,
            1,
            b,
        )

    def hand(k):
        def d(L, b):
            a = np.radians(6 * (40 + k))
            u = np.array([np.sin(a), -np.cos(a)])
            paint(
                L,
                line([(1030, 372) - u * 34, (1030, 372) + u * 160], 15, 7),
                C["brick"],
                731,
                0,
                0.1,
                0.4,
                1,
                b,
            )
            paint(L, ell(1030, 372, 16), C["brick"], 732, 0, 0, 0.4, 1, b)

        return d

    def track(L, b):
        paint(L, box(-40, 906, 1480, 1120), C["deep"], 733, 1, 0.6, 0.8, 1.3, b)
        paint(L, line([(-20, 938), (1460, 938)], 10), C["ochre"], 734, 0, 0.5, 0.5, 1, b)

    def tr(L, b):
        train(L, 0, 934, 1.42, 3, b)

    def w(L, b):
        text(L, "The train", 96, 232, 132, C["white"], 31, boil=b)
        text(L, "runs to the", 96, 372, 132, C["white"], 32, boil=b)
        text(L, "timetable.", 96, 512, 132, C["white"], 33, boil=b)

    # the hand jumps to the minute on beat 3 and the train is there at that moment, not before
    return Card(
        lambda: ground(C["teal"], 7, 4),
        [
            (track, None),
            (tr, lambda f: (1500 - 1380 * ease((f - 8) / 16), 0) if f >= 8 else None),
            (clock, None),
            (hand(0), between(0, 24)),
            (hand(1), after(24)),
            (w, None),
        ],
    )


def locals_():
    who = [
        (214, 1, 0.5, 0, 0),
        (352, 1, 0.9, 3, 0),
        (520, 1, 0.35, 0, 1),
        (664, -1, 0.3, 0, 0),
        (838, 1, 0.7, 2, 0),
        (990, 1, 0.4, 0, 1),
        (1182, 1, 0.8, 3, 0),
    ]

    def st(L, b):
        paint(L, box(-40, 830, 1480, 1120), C["navy"], 740, 1, 0.7, 0.8, 1.3, b)
        for i in range(8):
            x = 60 + 190 * i
            paint(
                L,
                [(x + 60, 850), (x + 158, 850), (x + 96, 1010), (x - 26, 1010)],
                "#b5a98b",
                741 + i,
                0,
                0.8,
                0.8,
                1,
                b,
            )

    def ppl(L, b):
        for i, (x, f, s, l, c) in enumerate(who):
            person(
                L,
                x + 30,
                918 + (i % 3) * 16,
                372 + (i * 37 % 40),
                750 + 10 * i,
                b,
                l,
                f,
                s,
                "white",
                c,
            )

    def w(L, b):
        text(L, "The locals are quiet.", 720, 300, 66, C["cream"], 41, "center", boil=b)

    return Card(lambda: ground("#3f6c6b", 8, 6), [(st, None), (ppl, None), (w, after(6))])


def seats():
    """The stone rows from the stage: thick arcs, all free but one, which a hawk has taken."""

    def rows(L, b):
        paint(L, ell(720, 1330, 1180, 1010), C["moss"], 760, 0, 0.8, 1, 1.2, b)
        for i in range(8):
            q = 1100 - 118 * i
            paint(
                L,
                ell(720, 1330, q, q * 0.855),
                C["stone"] if 0 else "#dcc595",
                761 + i,
                0,
                0.5,
                1,
                1.2,
                b,
            )
            paint(
                L,
                ell(720, 1330 + 15, q - 26, (q - 26) * 0.855),
                "#9d8459",
                771 + i,
                0,
                0.4,
                0.8,
                1,
                b,
            )
            paint(
                L,
                ell(720, 1330 + 26, q - 40, (q - 40) * 0.855),
                C["olive"],
                781 + i,
                0,
                0.6,
                0.8,
                1.2,
                b,
            )
        paint(L, ell(720, 1330 + 26, 235, 230), C["cream"], 790, 0, 0.5, 1, 1, b)
        for s in (-1, 1):
            paint(
                L,
                [
                    (720 + s * 30, 1130),
                    (720 + s * 62, 1130),
                    (720 + s * 300, 372),
                    (720 + s * 262, 366),
                ],
                "#efe0ba",
                792 + s,
                72 * -s,
                0.6,
                0.7,
                1,
                b,
            )

    def bird(t):
        def d(L, b):
            hawk(L, 1140, 640, 0.66, b, 800, t)

        return d

    def w(L, b):
        text(L, "Good seats are available.", 720, 240, 128, C["navy"], 51, "center", boil=b)

    return Card(
        lambda: ground(C["sky"], 9, 5),
        [(rows, None), (bird(0), between(0, 24)), (bird(1), after(24)), (w, after(3))],
    )


def lamps():
    xs = [(110 + 174 * i, 1000 - 0 * i, 270) for i in range(8)]

    def gr(L, b):
        paint(
            L,
            np.vstack(
                [
                    curve([(-40, 960), (400, 985), (900, 968), (1480, 992)]),
                    [(1480, 1130), (-40, 1130)],
                ]
            ),
            "#121b29",
            810,
            2,
            0.7,
            1,
            1,
            b,
        )

    def stars(L, b):
        r = np.random.default_rng(8)
        for i in range(26):
            paint(
                L,
                ell(r.uniform(40, 1400), r.uniform(40, 640), r.uniform(2, 4.5)),
                C["cream"],
                811 + i,
                0,
                0,
                0.3,
                1,
                b,
            )

    def ls(L, b):
        for i, (x, y, h) in enumerate(xs[:-1]):
            lamp(L, x, y, h, True, b, 820 + 5 * i, "ink")

    def last(on):
        return lambda L, b: lamp(L, *xs[-1], on, b, 880, "ink")

    def w(L, b):
        text(L, "Stay for", 88, 300, 210, C["cream"], 61, boil=b)

    def w2(L, b):
        text(L, "the evening.", 88, 520, 210, C["ochre"], 62, boil=b)

    return Card(
        lambda: ground("#24344b", 10, 6),
        [
            (stars, None),
            (gr, None),
            (ls, None),
            (last(0), between(0, 36)),
            (last(1), after(36)),
            (w, after(3)),
            (w2, after(24)),
        ],
    )


def new_york():
    def land(L, b):
        paint(L, ell(1255, 580, 128), C["brick"], 900, 30, 0.4, 1, 1.2, b)
        skyline(L, 1070, 1420, 660, 118, 901, b, "deep")
        for i, (c, y, a) in enumerate(
            [
                ("#c98d55", 640, 10),
                ("#a8783a", 720, 22),
                (C["olive"], 812, 34),
                (C["moss"], 922, 30),
            ]
        ):
            xs = np.linspace(-40, 1480, 40)
            paint(
                L,
                np.vstack(
                    [
                        np.stack([xs, y + a * np.sin(xs / (190 + 40 * i) + i * 1.7)], 1),
                        [(1480, 1130), (-40, 1130)],
                    ]
                ),
                c,
                902 + i,
                2,
                0.8,
                1,
                1.3,
                b,
            )

    def sign(L, b):
        paint(L, line([(330, 1100), (322, 330)], 40, 34), "#5a3d25", 910, 90, 0.5, 0.6, 1.3, b)
        paint(
            L,
            [(120, 332), (1010, 300), (1120, 412), (1016, 520), (130, 536)],
            C["white"],
            911,
            1,
            0.5,
            0.8,
            1.2,
            b,
        )

    def bird(L, b):
        hawk(L, 262, 318, 0.92, b, 920, 1)

    def w(L, b):
        text(
            L,
            "New York is over there.",
            172,
            0,
            101,
            C["red"],
            71,
            path=lambda x: (456 - 0.02 * x, -1.2),
            boil=b,
        )

    return Card(
        lambda: ground("#f0cf8f", 11, 4), [(land, None), (sign, None), (bird, None), (w, None)]
    )


def no_people():
    def sc(L, b):
        paint(L, box(-40, 800, 1480, 1120), C["brick"], 930, 1, 0.7, 1, 1.4, b)
        paint(
            L,
            [(470, 1002), (1290, 1002), (1480, 1060), (660, 1060)],
            "#8e3520",
            931,
            4,
            0.8,
            0.8,
            1,
            b,
        )  # the bench's shade
        for x in (560, 1160):
            paint(L, line([(x, 1000), (x + 4, 838)], 22), C["ink"], 933 + x, 90, 0.2, 0.4, 1, b)
            paint(
                L, line([(x + 26, 846), (x + 58, 640)], 20), C["ink"], 934 + x, 90, 0.2, 0.4, 1, b
            )
        for i, y in enumerate((826, 850)):
            paint(L, box(480, y, 1250, y + 18), C["deep"], 936 + i, 0, 0.5, 0.5, 1.3, b)
        for i, y in enumerate((640, 688, 736)):
            paint(L, box(516, y, 1290, y + 34, 6), C["teal"], 939 + i, 0, 0.5, 0.5, 1.3, b)

    def lm(L, b):
        lamp(L, 300, 1000, 560, False, b, 950, "ink")

    def leaf(L, b):
        paint(
            L,
            curve([(0, 40), (22, 10), (60, 0), (52, 34), (24, 54)], True) + (900, 560),
            C["ochre"],
            960,
            30,
            0.4,
            0.6,
            1,
            b,
        )

    def w(L, b):
        text(L, "This film contains", 1330, 236, 118, C["navy"], 81, "right", boil=b)
        text(L, "no people.", 1330, 372, 118, C["navy"], 82, "right", boil=b)

    # one leaf comes down and lies on the bench
    fall = (
        lambda f: (-140 + 95 * np.sin(f / 5.2) * (1 - f / 36), -760 + 1000 * f / 36)
        if f < 36
        else (-140, 240)
    )
    return Card(lambda: ground(C["sand"], 12, 5), [(sc, None), (lm, None), (leaf, fall), (w, None)])


_crest = None


def crest(h):
    """The university's crest as it is, on a white tile with round corners; put on after every grade. h: its height."""
    global _crest
    if _crest is None:
        _crest = Image.open(machine.crest()).convert("RGBA")
    c = _crest.resize((round(_crest.width * h / _crest.height), h), Image.LANCZOS)
    p = round(h * 0.12)
    K = 4
    w1, h1 = c.width + 2 * p, h + 2 * p
    m = Image.new("L", (w1 * K, h1 * K), 0)
    ImageDraw.Draw(m).rounded_rectangle(
        (0, 0, w1 * K - 1, h1 * K - 1), radius=round(h * 0.12) * K, fill=255
    )
    t = Image.new("RGBA", (w1, h1), (255, 255, 255, 255))
    t.alpha_composite(c, (p, p))
    t.putalpha(m.resize((w1, h1), Image.LANCZOS))
    return t


CREST_AT, CREST_H = (92, 82), 232


def end():
    h1 = curve([(-60, 1000), (300, 985), (640, 900), (900, 806), (1140, 772), (1500, 768)])

    def sky2(L, b):
        paint(L, ell(1190, 480, 250), C["ochre"], 970, 38, 0.5, 1.2, 1.3, b)

    def land(L, b):
        skyline(L, 40, 300, 918, 70, 971, b, "teal")
        paint(
            L,
            np.vstack(
                [
                    curve([(-40, 918), (300, 912), (700, 925), (1500, 900)]),
                    [(1500, 1130), (-40, 1130)],
                ]
            ),
            "#4d7f78",
            972,
            2,
            0.7,
            1,
            1,
            b,
        )
        paint(L, np.vstack([h1, [(1500, 1130), (-60, 1130)]]), C["deep"], 973, -14, 0.8, 1, 1.3, b)

    def town(L, b):
        campus(L, 1130, 790, 1.05, b)

    def bird(L, b):
        hawk(L, 0, 0, 1, b)

    def fly(L, b):  # a hawk far off
        for q, c in (
            ([(470, 690), (518, 652), (560, 664), (590, 694), (560, 690), (520, 682)], "red"),
            ([(596, 694), (622, 660), (666, 640), (716, 668), (664, 672), (622, 690)], "red"),
            (
                [
                    (570, 686),
                    (612, 682),
                    (622, 700),
                    (604, 726),
                    (618, 752),
                    (578, 752),
                    (586, 724),
                    (566, 702),
                ],
                "red",
            ),
        ):
            paint(
                L, (curve(q, True) - (600, 690)) * 0.72 + (560, 830), C[c], 975, 0, 0.3, 0.8, 1, b
            )

    def w(L, b):
        text(L, "Montclair State", 424, 214, 142, C["navy"], 91, boil=b)
        text(L, "University", 424, 346, 142, C["navy"], 92, boil=b)

    def w2(L, b):
        text(L, "Open at all hours. Bring a browser.", 98, 500, 68, C["brick"], 93, boil=b)

    def w3(L, b):
        text(
            L,
            "jamditis.github.io/campus-explorer",
            98,
            594,
            60,
            C["navy"],
            94,
            boil=b,
            bounce=0.5,
            track=1,
        )

    return Card(
        lambda: ground("#efdcb0", 13, 6),
        [
            (sky2, None),
            (land, None),
            (town, None),
            (fly, lambda f: (f * 1.7, -f * 0.55 + 9 * np.sin(f / 9))),
            (w, after(3)),
            (w2, after(24)),
            (w3, after(48)),
        ],
    )


WORDS = {}  # boxes round the letters where no dust falls (cards_tall.py); this film has none
CARDS = dict(
    count4=lambda: leader(4),
    count3=lambda: leader(3),
    count2=lambda: leader(2),
    count1=lambda: leader(1),
    title=main_title,
    hill=hill,
    timetable=timetable,
    locals=locals_,
    seats=seats,
    lamps=lamps,
    new_york=new_york,
    no_people=no_people,
    end=end,
)


@functools.lru_cache(4)
def card(name):
    return CARDS[name]()


if __name__ == "__main__":
    import time

    if sys.argv[1:] == ["crest"]:
        im = card("end")(120)
        t = crest(CREST_H)
        p = Image.fromarray((im * 255).astype(np.uint8))
        p.paste(t, CREST_AT, t)
        p.save(D + "s/c_end.png")
        sys.exit()
    for a in sys.argv[1:] or list(CARDS):
        n, f = (a.split(":") + ["60"])[:2]
        t = time.time()
        im = card(n)(int(f))
        t1 = time.time()
        card(n)(int(f))
        t2 = time.time()
        save(im, D + f"s/c_{n}.png")
        print(n, f"first {t1 - t:.1f} s, again {t2 - t1:.2f} s", flush=True)
