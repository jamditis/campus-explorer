"""The painted cards of the vertical film, 1080 x 1920: painted for the tall sheet, as posters are. The cast (pines, towers, hawk,
train, lamps) and the brush are those of cards.py and gouache.py; every drawing and all lettering here are laid out anew.
Only with CUT=tall. What matters stands between y 269 and y 1536; below y 960 words end before x 950; no letter is smaller
than 44 px."""

import functools
import os
import sys

os.environ.setdefault("CUT", "tall")
import numpy as np
from cards import (
    C,
    Card,
    after,
    between,
    campus,
    crest,
    cupola,
    ease,
    hawk,
    lamp,
    person,
    pine,
    round_tree,
    skyline,
    slide,
    train,
)
from gouache import *

assert (W, H) == (1080, 1920), "run with CUT=tall"
C["post"] = "#55636f"  # a lamp post at night
FOOT = 2000  # paint runs out under the sheet


def land(L, pts, col, seed, deg, b, dry=0.8):
    paint(L, np.vstack([pts, [(W + 80, FOOT), (-80, FOOT)]]), col, seed, deg, dry, 1, 1.3, b)


def climb(L, s, pts, size, hexc, seed=1, off=0, bounce=0.7, boil=0, dry=0.18, wob=0.45, start=0):
    """Letters that walk along a line of any steepness: spaced along the line itself, each at right angles to it, `off` px above it."""
    p = np.asarray(pts, float)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    r = np.random.default_rng(seed)
    K = 2
    f = ImageFont.truetype(FONT, int(size * K))
    m = Image.new("L", (W * K, H * K), 0)
    at = start
    for i, ch in enumerate(s):
        a = (f.getlength(s[: i + 1]) - f.getlength(s[:i])) / K
        if ch != " ":
            q = at + a / 2
            x, y = np.interp(q, d, p[:, 0]), np.interp(q, d, p[:, 1])
            u = np.array(
                [
                    np.interp(q + 30, d, p[:, 0]) - np.interp(q - 30, d, p[:, 0]),
                    np.interp(q + 30, d, p[:, 1]) - np.interp(q - 30, d, p[:, 1]),
                ]
            )
            u /= np.hypot(*u)
            o = off + r.normal(0, 0.014) * size * bounce
            x, y = x + u[1] * o, y - u[0] * o
            deg = np.degrees(np.arctan2(u[1], u[0])) + r.normal(0, 1.5) * bounce
            g = Image.new("L", (int(size * K * 2.4),) * 2, 0)
            c = g.size[0] / 2
            ImageDraw.Draw(g).text(
                (c, c),
                ch,
                font=ImageFont.truetype(FONT, int(size * K * (1 + r.normal(0, 0.02) * bounce))),
                fill=255,
                anchor="ms",
            )
            g = g.rotate(-deg, Image.BICUBIC, center=(c, c))
            m.paste(255, (int(x * K - c), int(y * K - c)), g)
        at += a + (size * 0.13 if ch == " " else 0)
    x0, y0, x1, y1 = m.getbbox()
    m = np.asarray(m.resize((W, H), Image.BOX), np.float32) / 255
    x0, y0, x1, y1 = (
        max(x0 // K - 8, 0),
        max(y0 // K - 8, 0),
        min(x1 // K + 8, W),
        min(y1 // K + 8, H),
    )
    return stamp(L, m[y0:y1, x0:x1], x0, y0, hexc, seed, 12, dry, wob, 0.8, boil)


# ---- the cards ----
def leader(n):
    bg = {4: "sky", 3: "ochre", 2: "pink", 1: "cream"}[n]

    def draw(L, b):
        if n == 4:  # up a bank, the nearest the tallest
            paint(L, ell(540, 830, 420), C["cream"], 44, 35, 0.5, 1.4, 1.2, b)
            for i, (x, y, h) in enumerate(
                [(870, 690, 270), (560, 880, 370), (212, 1150, 530), (715, 1540, 740)]
            ):
                land(
                    L,
                    curve(
                        [
                            (-80, y - 30 + 40 * (i % 2)),
                            (270, y - 26),
                            (700, y - 22),
                            (1160, y - 40 * (i % 2)),
                        ]
                    ),
                    ["#8fae9f", "#6f9a86", C["olive"], C["deep"]][i],
                    480 + i,
                    -4 + 6 * (i % 2),
                    b,
                )
                pine(
                    L, x, y, h, C["moss" if i % 2 else "teal"], 500 + 20 * i, b, 5 if i == 3 else 4
                )
        if n == 3:  # a tower of them
            paint(L, ell(540, 900, 500), C["cream"], 43, 35, 0.5, 1.4, 1.2, b)
            paint(L, box(300, 330, 780, 1560), C["white"], 510, 88, 0.5, 0.7, 1, b)
            paint(
                L,
                [(230, 340), (850, 340), (700, 190), (380, 190)],
                C["brick"],
                511,
                0,
                0.6,
                0.6,
                1.4,
                b,
            )
            for i in range(3):
                paint(
                    L,
                    arch(412, 668, 720 + 400 * i, 420 + 400 * i),
                    C["navy"],
                    512 + i,
                    90,
                    0.3,
                    0.6,
                    1,
                    b,
                )
                paint(
                    L,
                    box(280, 745 + 400 * i, 800, 775 + 400 * i),
                    C["stone"],
                    516 + i,
                    0,
                    0.3,
                    0.5,
                    1,
                    b,
                )
            land(L, curve([(-80, 1560), (500, 1548), (1160, 1566)]), C["brick"], 519, 0, b)
        if n == 2:  # the near one and the far one
            paint(L, ell(610, 800, 440), C["cream"], 42, 35, 0.5, 1.4, 1.2, b)
            cupola(L, 800, 1010, 190, 470, 520, b)
            land(L, [(-80, 1080), (560, 1000), (1160, 990)], C["brick"], 531, -4, b)
            cupola(L, 370, 1500, 400, 980, 540, b)
            land(L, [(-80, 1470), (1160, 1500)], C["red"], 530, 0, b)
        if n == 1:  # on the top of a pole
            paint(L, ell(540, 760, 430), C["sky"], 41, 35, 0.5, 1.4, 1.2, b)
            paint(L, line([(566, 2000), (560, 960)], 74, 52), C["ink"], 541, 90, 0.4, 0.8, 1, b)
            paint(
                L,
                line(curve([(330, 978), (560, 962), (800, 976)]), 44, 30),
                C["ink"],
                540,
                1,
                0.5,
                0.8,
                1,
                b,
            )
            hawk(L, 566, 926, 3.1, b)

    return Card(lambda: ground(C[bg], 20 + n, 8), [(draw, None)])


def main_title():
    ridge = curve([(-80, 1376), (180, 1340), (420, 1246), (640, 1186), (860, 1168), (1160, 1172)])
    front = curve([(-80, 1436), (300, 1424), (640, 1388), (900, 1384), (1160, 1404)])

    def far(L, b):
        skyline(L, 40, 330, 1240, 86, 600, b, "grey")
        land(
            L,
            curve([(-80, 1244), (240, 1232), (560, 1250), (1160, 1236)]),
            "#7fa08d",
            601,
            -4,
            b,
            0.7,
        )

    def sun(L, b):
        paint(L, ell(250, 1130, 122), C["ochre"], 602, 40, 0.45, 1, 1.2, b)

    def back(L, b):
        land(L, ridge, C["olive"], 603, -14, b)
        paint(
            L,
            line(
                curve(
                    [(720, 1172), (616, 1226), (690, 1280), (530, 1330), (590, 1378), (330, 1446)]
                ),
                14,
                60,
            ),
            C["sand"],
            605,
            -30,
            0.5,
            1,
            1,
            b,
        )  # the road up

    def town(L, b):
        campus(L, 772, 1190, 1.16, b)

    def low(L, b):
        land(L, front, C["moss"], 604, -5, b)
        for i, (x, y, r) in enumerate(
            [(120, 1424, 46), (224, 1428, 34), (930, 1382, 54), (1030, 1392, 40)]
        ):
            round_tree(L, x, y, r, C[["brick", "ochre", "ochre", "brick"][i]], 610 + 8 * i, b, 0.9)
        paint(L, line([(-20, 1532), (1120, 1532)], 10), C["ink"], 640, 0, 0.4, 0.5, 1, b)
        land(L, [(-80, 1546), (1160, 1546)], C["deep"], 641, 0, b, 0.6)

    def tr(L, b):
        train(L, 0, 1530, 0.78, 3, b)

    def words(L, b):
        text(L, "A visit to", 92, 366, 118, C["brick"], 11, boil=b)
        text(L, "Montclair", 84, 552, 224, C["navy"], 12, boil=b)
        text(L, "State", 84, 742, 224, C["navy"], 14, boil=b)
        text(L, "University", 84, 932, 224, C["navy"], 13, boil=b)

    return Card(
        lambda: ground("#ecd9ae", 5, 5),
        [
            (far, None),
            (sun, lambda f: (0, 190 * (1 - ease(f / 30)))),
            (back, None),
            (town, slide(0, 360, 6, 15)),
            (low, None),
            (tr, lambda f: (-1010 + 8.2 * f, 0)),
            (words, after(3)),
        ],
    )


def hill():
    """The letters climb: the slope takes the whole height of the sheet."""
    s = curve(
        [
            (-60, 1500),
            (110, 1470),
            (260, 1330),
            (420, 1080),
            (560, 830),
            (690, 660),
            (830, 588),
            (1160, 580),
        ]
    )

    def mass(L, b):
        land(L, s, C["teal"], 701, -52, b, 1)
        land(
            L,
            curve([(-80, 1720), (260, 1640), (560, 1330), (800, 1060), (1160, 960)]),
            C["deep"],
            702,
            -44,
            b,
            1,
        )
        for i, (x, y, h) in enumerate(
            [(1010, 1120, 150), (900, 1240, 190), (1020, 1440, 260), (760, 1500, 230)]
        ):
            pine(L, x, y, h, C["moss"], 704 + 10 * i, b)

    def top(L, b):
        campus(L, 856, 602, 0.92, b)

    def sun(L, b):
        paint(L, ell(262, 470, 128), C["white"], 703, 40, 0.45, 1, 1.2, b)

    def w(L, b):
        climb(L, "A campus on a hill.", s, 138, C["navy"], 21, 24, boil=b, start=204)

    return Card(
        lambda: ground(C["pink"], 6, 12), [(sun, None), (top, None), (mass, None), (w, None)]
    )


def timetable():
    X, Y0, R = 540, 566, 280

    def clock(L, b):
        paint(L, line([(X, -20), (X, 320)], 34), C["ink"], 710, 90, 0.2, 0.4, 1, b)
        paint(L, ell(X, Y0, R), C["ink"], 711, 30, 0.4, 0.8, 1, b)
        paint(L, ell(X, Y0, R * 0.87), C["cream"], 712, 30, 0.4, 0.8, 1, b)
        for i in range(12):
            a = np.radians(30 * i)
            u = np.array([np.sin(a), -np.cos(a)])
            paint(
                L,
                line(
                    [(X, Y0) + u * R * (0.64 if i % 3 else 0.59), (X, Y0) + u * R * 0.78],
                    11 if i % 3 else 21,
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
            line([(X, Y0) - u * 26, (X, Y0) + u * R * 0.45], 27, 15),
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
                line([(X, Y0) - u * 42, (X, Y0) + u * R * 0.69], 19, 9),
                C["brick"],
                731,
                0,
                0.1,
                0.4,
                1,
                b,
            )
            paint(L, ell(X, Y0, 20), C["brick"], 732, 0, 0, 0.4, 1, b)

        return d

    def track(L, b):
        land(L, [(-80, 1500), (1160, 1500)], C["deep"], 733, 1, b, 0.6)
        paint(L, line([(-20, 1536), (1120, 1536)], 12), C["ochre"], 734, 0, 0.5, 0.5, 1, b)

    def tr(L, b):
        train(L, 0, 1530, 1.36, 3, b)

    def w(L, b):
        text(L, "The train", 92, 986, 156, C["white"], 31, boil=b)
        text(L, "runs to the", 92, 1134, 156, C["white"], 32, boil=b)
        text(L, "timetable.", 92, 1282, 156, C["white"], 33, boil=b)

    return Card(
        lambda: ground(C["teal"], 7, 4),
        [
            (track, None),
            (tr, lambda f: (1180 - 1080 * ease((f - 8) / 16), 0) if f >= 8 else None),
            (clock, None),
            (hand(0), between(0, 24)),
            (hand(1), after(24)),
            (w, None),
        ],
    )


def locals_():
    """Much wall, small type: seven of them under the arch, and nobody says a word."""
    who = [
        (150, 0, 1, 0.5, 0, 0),
        (282, 26, 1, 0.9, 3, 0),
        (420, -10, 1, 0.35, 0, 1),
        (545, 34, -1, 0.3, 0, 0),
        (672, -6, 1, 0.7, 2, 0),
        (806, 22, 1, 0.4, 0, 1),
        (940, 4, 1, 0.8, 3, 0),
    ]

    def st(L, b):
        paint(L, [*arch(70, 1010, 1320, 420)], "#578a86", 738, 88, 0.7, 1, 1.2, b)
        land(L, [(-80, 1310), (1160, 1300)], C["navy"], 740, 1, b, 0.7)
        for i in range(6):
            x = -40 + 200 * i
            paint(
                L,
                [(x + 62, 1350), (x + 166, 1350), (x + 96, 1600), (x - 40, 1600)],
                "#b5a98b",
                741 + i,
                0,
                0.8,
                0.8,
                1,
                b,
            )

    def ppl(L, b):
        for i, (x, dy, f, s, l, c) in enumerate(who):
            person(L, x, 1450 + dy, 450 + (i * 37 % 44), 750 + 10 * i, b, l, f, s, "white", c)

    def w(L, b):
        text(L, "The locals are quiet.", 540, 760, 74, C["cream"], 41, "center", boil=b)

    return Card(lambda: ground("#3f6c6b", 8, 6), [(st, None), (ppl, None), (w, after(6))])


def seats():
    cx, cy = 540, 1960

    def rows(L, b):
        paint(L, ell(cx, cy, 1330, 1270), C["moss"], 760, 0, 0.8, 1, 1.2, b)
        for i in range(10):
            q = 1220 - 104 * i
            paint(L, ell(cx, cy, q, q * 0.97), "#dcc595", 761 + i, 0, 0.5, 1, 1.2, b)
            paint(
                L, ell(cx, cy + 15, q - 24, (q - 24) * 0.97), "#9d8459", 773 + i, 0, 0.4, 0.8, 1, b
            )
            paint(
                L,
                ell(cx, cy + 27, q - 38, (q - 38) * 0.97),
                C["olive"],
                785 + i,
                0,
                0.6,
                0.8,
                1.2,
                b,
            )
        paint(L, ell(cx, cy + 27, 190, 184), C["cream"], 798, 0, 0.5, 1, 1, b)
        paint(
            L,
            [(cx - 66, 1960), (cx + 66, 1960), (cx + 25, 770), (cx - 25, 770)],
            "#efe0ba",
            799,
            90,
            0.6,
            0.7,
            1,
            b,
        )  # one aisle straight up
        for i, x in enumerate((70, 190, 880, 1010)):
            round_tree(
                L,
                x,
                800 + [70, 26, 26, 74][i],
                [62, 50, 52, 66][i],
                C[["teal", "moss", "teal", "moss"][i]],
                700 + 8 * i,
                b,
                0.8,
            )

    def bird(t):
        def d(L, b):
            hawk(L, 800, 1092, 0.92, b, 800, t)

        return d

    def w(L, b):
        text(L, "Good seats", 540, 420, 186, C["navy"], 51, "center", boil=b)
        text(L, "are available.", 540, 600, 172, C["navy"], 52, "center", boil=b)

    return Card(
        lambda: ground(C["sky"], 9, 5),
        [(rows, None), (bird(0), between(0, 24)), (bird(1), after(24)), (w, after(3))],
    )


def lamps():
    """A path of lamps that comes up from far to near; the near one, the tallest, lights last."""
    far = [
        (120, 1004, 84),
        (240, 1012, 108),
        (376, 1026, 142),
        (526, 1052, 190),
        (640, 1120, 254),
        (430, 1236, 334),
        (176, 1380, 440),
    ]
    near = (850, 1500, 610)

    def gr(L, b):
        land(
            L, curve([(-80, 1000), (300, 992), (700, 1010), (1160, 984)]), "#121b29", 810, 2, b, 0.7
        )
        paint(
            L,
            line(
                curve(
                    [
                        (230, 1008),
                        (420, 1030),
                        (640, 1080),
                        (660, 1150),
                        (520, 1250),
                        (420, 1400),
                        (520, 1640),
                        (700, 2000),
                    ]
                ),
                10,
                330,
            ),
            "#2b3a4c",
            809,
            60,
            0.6,
            1,
            1,
            b,
        )

    def stars(L, b):
        r = np.random.default_rng(8)
        for i in range(34):
            paint(
                L,
                ell(r.uniform(30, 1050), r.uniform(40, 930), r.uniform(2.4, 5.2)),
                C["cream"],
                811 + i,
                0,
                0,
                0.3,
                1,
                b,
            )

    def ls(L, b):
        for i, (x, y, h) in enumerate(far):
            lamp(L, x, y, h, True, b, 850 + 5 * i, "post")

    def last(on):
        return lambda L, b: lamp(L, *near, on, b, 895, "post")

    def w(L, b):
        text(L, "Stay for", 84, 420, 214, C["cream"], 61, boil=b)

    def w2(L, b):
        text(L, "the evening.", 84, 622, 196, C["ochre"], 62, boil=b)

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
    def ground2(L, b):
        paint(L, ell(800, 1130, 170), C["brick"], 900, 30, 0.4, 1, 1.2, b)
        skyline(L, 560, 1040, 1230, 176, 901, b, "deep")
        for i, (c, y, a) in enumerate(
            [
                ("#c98d55", 1210, 12),
                ("#a8783a", 1300, 24),
                (C["olive"], 1410, 36),
                (C["moss"], 1540, 30),
            ]
        ):
            xs = np.linspace(-80, 1160, 40)
            land(
                L,
                np.stack([xs, y + a * np.sin(xs / (160 + 40 * i) + i * 1.7)], 1),
                c,
                902 + i,
                2,
                b,
            )

    def sign(L, b):
        paint(L, line([(262, 2000), (250, 560)], 58, 46), "#5a3d25", 910, 90, 0.5, 0.6, 1.3, b)
        paint(
            L,
            [(70, 640), (900, 604), (1022, 772), (906, 952), (78, 958)],
            C["white"],
            911,
            1,
            0.5,
            0.8,
            1.2,
            b,
        )

    def bird(L, b):
        hawk(L, 246, 546, 1.3, b, 920, 1)

    def w(L, b):
        text(
            L,
            "New York",
            118,
            772,
            172,
            C["red"],
            71,
            path=lambda x: (776 - 0.02 * x, -1.2),
            boil=b,
        )
        text(
            L,
            "is over there.",
            118,
            910,
            164,
            C["red"],
            72,
            path=lambda x: (916 - 0.015 * x, -0.9),
            boil=b,
        )

    return Card(
        lambda: ground("#f0cf8f", 11, 4), [(ground2, None), (sign, None), (bird, None), (w, None)]
    )


def no_people():
    def sc(L, b):
        land(L, [(-80, 1330), (1160, 1322)], C["brick"], 930, 1, b, 0.7)
        paint(
            L,
            [(210, 1500), (940, 1500), (1090, 1572), (380, 1572)],
            "#8e3520",
            931,
            4,
            0.8,
            0.8,
            1,
            b,
        )
        for x in (300, 830):
            paint(L, line([(x, 1500), (x + 4, 1330)], 26), C["ink"], 933 + x, 90, 0.2, 0.4, 1, b)
            paint(
                L, line([(x + 26, 1338), (x + 62, 1100)], 24), C["ink"], 934 + x, 90, 0.2, 0.4, 1, b
            )
        for i, y in enumerate((1316, 1344)):
            paint(L, box(210, y, 940, y + 21), C["deep"], 936 + i, 0, 0.5, 0.5, 1.3, b)
        for i, y in enumerate((1100, 1154, 1208)):
            paint(L, box(250, y, 980, y + 39, 6), C["teal"], 939 + i, 0, 0.5, 0.5, 1.3, b)

    def lm(L, b):
        lamp(L, 130, 1500, 880, False, b, 950, "ink")

    def leaf(L, b):
        paint(
            L,
            (curve([(0, 40), (22, 10), (60, 0), (52, 34), (24, 54)], True) - (30, 27)) * 1.25
            + (560, 700),
            C["ochre"],
            960,
            30,
            0.4,
            0.6,
            1,
            b,
        )

    def w(L, b):
        text(L, "This film", 980, 420, 158, C["navy"], 81, "right", boil=b)
        text(L, "contains", 980, 574, 158, C["navy"], 83, "right", boil=b)
        text(L, "no people.", 980, 728, 158, C["navy"], 82, "right", boil=b)

    fall = (
        lambda f: (30 + 150 * np.sin(f / 5.2) * (1 - f / 36), -1000 + 1604 * f / 36)
        if f < 36
        else (30, 604)
    )  # one leaf comes down the whole sheet and lies on the bench
    return Card(lambda: ground(C["sand"], 12, 5), [(sc, None), (lm, None), (w, None), (leaf, fall)])


CREST_H = 250
CREST_AT = (84, 280)


def end():
    def sky2(L, b):
        paint(L, ell(850, 1410, 214), C["ochre"], 970, 38, 0.5, 1.2, 1.3, b)

    def ld(L, b):
        skyline(L, 30, 300, 1452, 80, 971, b, "teal")
        land(
            L,
            curve([(-80, 1452), (300, 1444), (700, 1460), (1160, 1440)]),
            "#4d7f78",
            972,
            2,
            b,
            0.7,
        )
        land(
            L,
            curve([(-80, 1590), (200, 1570), (440, 1500), (700, 1462), (1160, 1456)]),
            C["deep"],
            973,
            -10,
            b,
        )
        for i, (x, y, h) in enumerate([(90, 1640, 190), (210, 1700, 240), (960, 1660, 250)]):
            pine(L, x, y, h, C["moss"], 980 + 10 * i, b)

    def town(L, b):
        campus(L, 730, 1480, 1.24, b)

    def fly(L, b):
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
            paint(L, (curve(q, True) - (600, 690)) * 0.9 + (610, 512), C[c], 975, 0, 0.3, 0.8, 1, b)

    def w(L, b):
        text(L, "Montclair State", 80, 736, 160, C["navy"], 91, boil=b)
        text(L, "University", 80, 890, 160, C["navy"], 92, boil=b)

    def w2(L, b):
        text(L, "Open at all hours.", 84, 1000, 92, C["brick"], 93, boil=b)
        text(L, "Bring a browser.", 84, 1096, 92, C["brick"], 95, boil=b)

    def w3(L, b):
        text(L, "jamditis.github.io/", 84, 1216, 84, C["navy"], 94, boil=b, bounce=0.5, track=1)
        text(L, "campus-explorer", 84, 1302, 84, C["navy"], 96, boil=b, bounce=0.5, track=1)

    return Card(
        lambda: ground("#efdcb0", 13, 6),
        [
            (sky2, None),
            (ld, None),
            (town, None),
            (fly, lambda f: (f * 1.5, -f * 0.8 + 9 * np.sin(f / 9))),
            (w, after(3)),
            (w2, after(24)),
            (w3, after(48)),
        ],
    )


# where the letters of each card stand: no dust falls there
WORDS = dict(
    title=(87, 281, 859, 987),
    hill=(83, 598, 676, 1436),
    timetable=(92, 871, 668, 1287),
    locals=(288, 702, 788, 775),
    seats=(149, 280, 926, 605),
    lamps=(85, 262, 889, 671),
    new_york=(126, 640, 844, 916),
    no_people=(439, 303, 978, 765),
    end=(80, 616, 925, 1322),
)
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


if (
    __name__ == "__main__"
):  # cards_tall.py OUT.jpg NAME[:frame] ...: a sheet of cards at half size, with the edges of the safe field
    import time

    import cv2

    q = []
    for a in sys.argv[2:] or list(CARDS):
        n, f = (a.split(":") + ["60"])[:2]
        t = time.time()
        im = (card(n)(int(f)) * 255).astype(np.uint8)
        if n == "end":
            p = Image.fromarray(im)
            k = crest(CREST_H)
            p.paste(k, CREST_AT, k)
            im = np.asarray(p)
        im = cv2.resize(im[..., ::-1], (540, 960), interpolation=cv2.INTER_AREA)
        for y in (134, 768):
            cv2.line(im, (0, y), (18, y), (0, 0, 255), 2)
        cv2.line(im, (475, 480), (475, 498), (0, 0, 255), 2)
        q.append(im)
        print(n, f"{time.time() - t:.1f} s", flush=True)
    c = 5
    q += [np.zeros_like(q[0])] * (-len(q) % c)
    cv2.imwrite(
        sys.argv[1], np.vstack([np.hstack(q[i : i + c]) for i in range(0, len(q), c)]), [1, 88]
    )
