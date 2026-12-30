"""Bloomfield Center's own street furniture, from photographs of 2018 to 2025 (tools/kit/CREDITS.md
names them): the black gooseneck lamps with a clear teardrop glass, with and without a banner, the
slatted bins with a coloured band, the black benches, the tree pits in the brick strip. All sizes
are read against people, cars and doors in those photographs: UNVERIFIED."""

import math

from shape import prop, shade

BLACK, SOFT = "#1b1d1f", "#2a2d30"
STEEL, BRICK, SOIL = "#8d9194", "#8a5a4d", "#3d3027"


def sides(lod, a, b=6, c=4):
    return (a, b, c)[lod]


def teardrop(s, lod, x, top):
    """The lamp's head: a fluted black hood that carries a clear glass drop, its point down."""
    n = sides(lod, 14, 8, 5)
    if lod < 2:
        s.lathe([(0.035, top), (0.05, top - 0.02)][::-1], "paint", BLACK, n, (x, 0))
        s.lathe([(0.17, top - 0.44), (0.18, top - 0.4), (0.13, top - 0.3), (0.115, top - 0.18),
                 (0.145, top - 0.16), (0.145, top - 0.12), (0.06, top - 0.06), (0.05, top)],
                "paint", BLACK, n, (x, 0))  # fmt: skip
        s.lathe([(0, top - 0.86), (0.075, top - 0.83), (0.135, top - 0.72), (0.162, top - 0.58),
                 (0.165, top - 0.43)], "globe", "#eef0ea", n, (x, 0))  # fmt: skip
    else:
        s.lathe([(0.17, top - 0.42), (0.05, top)], "paint", BLACK, n, (x, 0))
        s.lathe([(0, top - 0.86), (0.165, top - 0.42)], "globe", "#eef0ea", n, (x, 0))


def gooseneck(s, lod):
    n = sides(lod, 14, 7, 4)
    if lod == 0:
        s.box((0, 0, 0.29), (0.36, 0.36, 0.58), "paint", BLACK, 0.03)
        s.box((0, 0, 0.62), (0.29, 0.29, 0.1), "paint", SOFT, 0.03)
        s.lathe([(0.115, 0.64), (0.1, 0.74), (0.088, 0.8), (0.066, 5.3)], "paint", BLACK, n)
        for z in (2.9, 4.25):
            s.lathe(
                [(0.075, z - 0.04), (0.1, z - 0.02), (0.1, z + 0.02), (0.075, z + 0.04)],
                "paint",
                SOFT,
                n,
            )
        s.lathe(
            [(0.07, 5.28), (0.085, 5.32), (0.05, 5.4), (0.035, 5.43), (0, 5.47)], "paint", BLACK, n
        )
    else:
        s.lathe([(0.2, 0), (0.2, 0.6), (0.09, 0.72), (0.066, 5.4)], "paint", BLACK, n)
    # the hoop: up from the shaft, over and down to the head
    steps, r, zc = sides(lod, 14, 7, 3), 0.42, 5.42
    hoop = [(0.16, 0, 4.75)] + [
        (0.16 + r - r * math.cos(math.pi * i / steps), 0, zc + r * math.sin(math.pi * i / steps))
        for i in range(steps + 1)
    ]
    s.tube(hoop, 0.028 if lod < 2 else 0.035, "paint", BLACK, sides(lod, 8, 5, 3), caps=False)
    if lod < 2:
        for z in (4.8, 5.25):
            s.tube([(0.05, 0, z), (0.17, 0, z)], 0.02, "paint", BLACK, 4)
    teardrop(s, lod, 0.16 + 2 * r, zc)


@prop(
    "lamp_goose",
    most=(1100, 330, 70),
    solid=(-0.18, -0.18, 0.18, 0.18, 3.0),
    reach=380,
    unverified=False,
)
def lamp_goose(s, lod):
    """The gooseneck lamp of Bloomfield Center; its arm reaches along x, over the road."""
    gooseneck(s, lod)


@prop(
    "lamp_goose_banner",
    most=(1200, 370, 80),
    solid=(-0.18, -0.18, 0.18, 0.18, 3.0),
    reach=380,
    unverified=False,
)
def lamp_goose_banner(s, lod):
    """The same with a banner over the walk: red, gold and blue fields, no words."""
    gooseneck(s, lod)
    x0, x1, z0, z1 = -0.74, -0.1, 3.05, 4.4
    for side in (1, -1):
        y = 0.004 * side

        def face(*q, c, y=y, side=side):
            s.poly([(a, y, b) for a, b in (q if side < 0 else q[::-1])], "paint", c)

        w = x0 + 0.14
        face((w, z0), (x1, z0), (x1, z0 + 0.72), (w, z0 + 0.36), c="#8c2230")
        face((w, z0 + 0.36), (x1, z0 + 0.72), (x1, z0 + 0.92), (w, z0 + 0.43), c="#d39a35")
        face((w, z0 + 0.43), (x1, z0 + 0.92), (x1, z1), (w, z1), c="#5b86ad")
        face((x0, z0), (w, z0), (w, z1), (x0, z1), c="#c9572f")
    if lod < 2:
        for z in (z0, z1):
            s.tube([(-0.05, 0, z), (x0, 0, z)], 0.013, "paint", BLACK, 4)


@prop(
    "lamp_goose_basket",
    most=(1900, 520, 95),
    solid=(-0.18, -0.18, 0.18, 0.18, 2.2),
    reach=380,
    unverified=False,
)
def lamp_goose_basket(s, lod):
    """The same with a hanging basket of petunias over the walk's edge, as in summer."""
    gooseneck(s, lod)
    y = 0.62
    s.tube([(0, 0.05, 3.45), (0, y, 3.62)], 0.02, "paint", BLACK, 4 if lod < 2 else 3)
    if lod < 2:
        for a in (0.5, 2.6, 4.7) if lod == 0 else ():
            s.tube(
                [(0, y, 3.6), (0.2 * math.cos(a), y + 0.2 * math.sin(a), 3.05)],
                0.006,
                "paint",
                BLACK,
                3,
            )
        s.lathe([(0.1, 2.72), (0.2, 2.86), (0.22, 3.02)], "paint", BLACK, sides(lod, 10, 6), (0, y))
    s.ball(
        (0, y, 2.96),
        (0.36, 0.36, 0.3),
        "paint",
        "#3f5c2b" if lod < 2 else "#9b4a78",
        (10, 6, 4)[lod],
        (5, 3, 2)[lod],
    )
    n, k = (60, 12, 0)[lod], (0.085, 0.16, 0)[lod]
    for i in range(n):  # the flowers hang over the rim on all sides
        a, f = 2.4 * i, (i + 0.5) / n
        r = 0.42 * math.sin(math.pi * (0.12 + 0.62 * f))
        z = 3.2 - 0.62 * f + 0.03 * math.sin(i * 5.1)
        c = "#4c6a33" if i % 5 == 1 else ("#c2458f", "#d565a6", "#b13a80")[i % 3]
        s.ball(
            (r * math.cos(a), y + r * math.sin(a), z),
            (k, k, k * 0.8),
            "paint",
            c,
            5 if lod < 2 else 4,
            2,
        )


@prop("lamp_walk", most=(900, 260, 50), solid=(-0.15, -0.15, 0.15, 0.15, 3.0), reach=320)
def lamp_walk(s, lod):
    """A walk lamp of the green: a black fluted post with an acorn glass, 3.7 m."""
    n = sides(lod, 14, 7, 4)
    if lod == 0:
        s.lathe(
            [
                (0.2, 0),
                (0.2, 0.12),
                (0.15, 0.2),
                (0.14, 0.62),
                (0.1, 0.72),
                (0.085, 0.8),
                (0.058, 2.75),
                (0.09, 2.8),
                (0.09, 2.86),
                (0.06, 2.92),
                (0.13, 3.02),
                (0.14, 3.06),
            ],
            "paint",
            BLACK,
            n,
        )
        s.lathe(
            [(0.12, 3.06), (0.19, 3.2), (0.205, 3.34), (0.17, 3.5), (0.1, 3.58)],
            "globe",
            "#f0efe8",
            n,
        )
        s.lathe(
            [(0.105, 3.57), (0.09, 3.64), (0.03, 3.7), (0.022, 3.76), (0, 3.8)], "paint", BLACK, n
        )
    else:
        s.lathe([(0.19, 0), (0.13, 0.65), (0.058, 2.8), (0.13, 3.04)], "paint", BLACK, n)
        s.lathe([(0.12, 3.05), (0.2, 3.3), (0.1, 3.58)], "globe", "#f0efe8", n)
        s.lathe([(0.105, 3.57), (0, 3.78)], "paint", BLACK, n)


@prop(
    "bench",
    most=(900, 260, 48),
    solid=(-0.32, -0.92, 0.32, 0.92, 0.85),
    reach=200,
    unverified=False,
)
def bench(s, lod):
    """The black slatted steel bench of the town's plazas, 1.83 m, arms at both ends."""
    w, c = 1.83, BLACK
    if lod == 2:
        s.box((0.02, 0, 0.42), (0.46, w, 0.05), "paint", c)
        with s.move(x=-0.25, z=0.64, pitch=-12):
            s.box((0, 0, 0), (0.03, w, 0.4), "paint", c)
        for y in (-0.86, 0.86):
            s.box((0, y, 0.21), (0.4, 0.05, 0.42), "paint", c)
        return
    if lod == 0:
        for x in (0.22, 0.14, 0.06, -0.02, -0.1, -0.18):
            s.box((x, 0, 0.44), (0.058, w - 0.04, 0.02), "paint", c)
        with s.move(x=-0.235, z=0.48, pitch=-12):  # upright slats between two rails
            for k in range(17):
                s.box((0, -0.85 + 1.7 * k / 16, 0.2), (0.014, 0.05, 0.36), "paint", c)
            for z in (0.0, 0.41):
                s.box((0, 0, z), (0.03, w - 0.04, 0.04), "paint", c)
    else:
        s.box((0.02, 0, 0.44), (0.46, w - 0.04, 0.02), "paint", c)
        with s.move(x=-0.235, z=0.48, pitch=-12):
            for k in range(7):
                s.box((0, -0.8 + 1.6 * k / 6, 0.2), (0.014, 0.13, 0.36), "paint", c)
            s.box((0, 0, 0.41), (0.03, w - 0.04, 0.04), "paint", c)
    n = 4
    for y in (-0.88, 0.88):
        s.tube([(0.24, y, 0), (0.25, y, 0.64), (-0.3, y, 0.66)], 0.02, "paint", c, n)
        s.tube([(-0.3, y, 0), (-0.22, y, 0.43), (-0.33, y, 0.92)], 0.022, "paint", c, n)
        s.tube([(0.24, y, 0.42), (-0.22, y, 0.42)], 0.018, "paint", c, n)


@prop(
    "bin_town", most=(1100, 300, 40), solid=(-0.3, -0.3, 0.3, 0.3, 1.0), reach=180, unverified=False
)
def bin_town(s, lod):
    """The town's bin: black upright slats that flare at the top, a teal band, a dark can inside."""
    if lod == 2:
        s.lathe([(0.27, 0), (0.27, 0.68), (0.36, 0.92)], "paint", BLACK, 6)
        s.lathe([(0.36, 0.92), (0, 0.8)], "paint", "#0f1011", 6)
        return
    n, k = (28, 5) if lod == 0 else (12, 3)
    prof = [(0.265, 0.05), (0.27, 0.4), (0.272, 0.68), (0.3, 0.8), (0.365, 0.92)]
    prof = prof if lod == 0 else [prof[0], prof[2], prof[4]]
    for i in range(n):  # each slat a face outside and one inside
        a, h = 2 * math.pi * i / n, math.pi / n * 0.62
        rows = [[(r * math.cos(a + e), r * math.sin(a + e), z) for e in (-h, h)] for r, z in prof]
        for lo, hi in zip(rows, rows[1:], strict=False):
            s.poly([lo[0], lo[1], hi[1], hi[0]], "paint", BLACK)
            if lod == 0:
                s.poly([hi[0], hi[1], lo[1], lo[0]], "paint", SOFT)
    m = sides(lod, 18, 10)
    s.lathe([(0.29, 0), (0.29, 0.06), (0.26, 0.07)], "paint", BLACK, m)
    s.lathe([(0.235, 0.05), (0.24, 0.76)], "paint", "#141516", m)
    s.lathe([(0.24, 0.76), (0, 0.6)], "paint", "#0c0d0e", m)
    s.lathe([(0.279, 0.64), (0.281, 0.71)], "paint", "#2a8fa3", m)
    s.lathe(
        [(0.365, 0.915), (0.385, 0.925), (0.375, 0.95), (0.355, 0.94), (0.35, 0.915)],
        "paint",
        BLACK,
        m,
    )


@prop("bike_rack", most=(420, 130, 24), solid=(-0.1, -0.45, 0.1, 0.45, 0.85), reach=130)
def bike_rack(s, lod):
    """An inverted U of black pipe, 0.86 m high, set across the walk's edge."""
    n = sides(lod, 8, 3, 1)
    path = [(0, -0.38, 0), (0, -0.38, 0.6)]
    path += [
        (0, -0.38 * math.cos(math.pi * i / (n + 1)), 0.6 + 0.26 * math.sin(math.pi * i / (n + 1)))
        for i in range(1, n + 1)
    ]
    s.tube(
        [*path, (0, 0.38, 0.6), (0, 0.38, 0)],
        0.026,
        "paint",
        BLACK,
        sides(lod, 8, 5, 3),
        caps=False,
    )
    if lod == 0:
        for y in (-0.38, 0.38):
            s.lathe([(0.07, 0), (0.07, 0.012), (0.03, 0.014)], "paint", SOFT, 10, (0, y))


def fire_hydrant(s, lod, colour):
    """A dry-barrel hydrant as American streets have: a bolted flange at the ground, a round barrel,
    a flange and a domed bonnet with the five-sided nut on it, a hose cap to each side and the
    large one toward the road (x), each on its chain. 0.78 m tall. The colours
    are from photographs of the place, the form is the common one."""
    n, dark, worn = sides(lod, 20, 10, 6), shade(colour, 0.5), shade(colour, 0.86)
    foot = [(0.145, 0), (0.145, 0.03), (0.095, 0.035)]
    barrel = [(0.088, 0.09), (0.088, 0.36), (0.108, 0.39), (0.108, 0.53)]
    rim = [(0.142, 0.535), (0.142, 0.575), (0.118, 0.58)]
    dome = [(0.114, 0.61), (0.098, 0.65), (0.07, 0.685), (0.04, 0.705), (0.032, 0.712)]
    if lod == 2:
        s.lathe([(0.14, 0), (0.088, 0.04), (0.108, 0.53)], "paint", colour, n)
        s.lathe([(0.108, 0.53), (0.142, 0.55), (0.1, 0.65), (0, 0.76)], "paint", colour, n)
    else:
        s.lathe([*foot, *barrel, *rim], "paint", colour, n)
        s.lathe([rim[-1], *(dome if lod == 0 else dome[1::2])], "paint", worn, n)
        s.lathe([dome[-1] if lod == 0 else dome[3], (0.032, 0.73), (0, 0.73)], "paint", worn, n)
        s.lathe([(0.021, 0.73), (0.017, 0.775), (0, 0.775)], "paint", dark, 5)
    if lod == 0:
        for z, r in ((0.03, 0.12), (0.575, 0.128)):
            for i in range(8):
                g = math.radians(22.5 + 45 * i)
                s.lathe([(0.011, z - 0.002), (0.011, z + 0.012), (0, z + 0.012)], "paint", dark, 6,
                        at=(r * math.cos(g), r * math.sin(g)))  # fmt: skip
    # (turn, height, radius of the pipe, how far its cap stands out)
    for turn, z, r, far in (
        (0, 0.45, 0.066, 0.19),
        (90, 0.465, 0.042, 0.17),
        (-90, 0.465, 0.042, 0.17),
    ):
        m = sides(lod, 16, 8, 4)
        with s.move(z=z, turn=turn):
            if lod == 2:
                s.tube([(0.08, 0, 0), (far, 0, 0)], r * 1.2, "paint", colour, m)
                continue
            s.tube([(0.07, 0, 0), (far - 0.055, 0, 0)], r, "paint", colour, m, caps=False)
            s.tube(
                [(far - 0.055, 0, 0), (far - 0.05, 0, 0), (far - 0.012, 0, 0), (far, 0, 0)],
                [r * 1.08, r * 1.26, r * 1.26, r * 0.9],
                "paint",
                worn,
                m,
            )
            s.tube([(far, 0, 0), (far + 0.028, 0, 0)], [0.018, 0.015], "paint", dark, 5)
            if lod == 0:
                s.tube(
                    [(far - 0.03, r * 0.9, -r * 0.95), (far - 0.05, r * 0.8, -r * 1.9 - 0.02),
                     (0.105, r * 0.5, -r * 1.9 - 0.02), (0.085, r * 0.3, -r * 1.3 - 0.01)],
                    0.0035, "paint", dark, 4,
                )  # fmt: skip


@prop(
    "hydrant",
    most=(1600, 560, 90),
    solid=(-0.2, -0.2, 0.2, 0.2, 0.8),
    reach=170,
)
def hydrant(s, lod):
    """Yellow, as on Bloomfield Avenue."""
    fire_hydrant(s, lod, "#c9a227")


@prop(
    "hydrant_cream",
    most=(1600, 560, 90),
    solid=(-0.2, -0.2, 0.2, 0.2, 0.8),
    reach=170,
)
def hydrant_cream(s, lod):
    """The same in worn cream white, as on Broad Street."""
    fire_hydrant(s, lod, "#cfc6ad")


@prop(
    "planter_town",
    most=(3000, 520, 116),
    solid=(-0.45, -0.45, 0.45, 0.45, 0.7),
    reach=170,
    unverified=False,
)
def planter_town(s, lod):
    """A big round terracotta pot with red coleus and pink petunias round a spray of tall grass."""
    n = sides(lod, 16, 8, 5)
    s.lathe(
        [(0.3, 0), (0.33, 0.05), (0.41, 0.56), (0.45, 0.58), (0.45, 0.65), (0.4, 0.65)],
        "paint",
        "#a9512f",
        n,
    )
    s.lathe([(0.41, 0.63), (0, 0.66)], "paint", SOIL, n)
    s.ball(
        (0, 0, 0.62), (0.4, 0.4, 0.26), "paint", "#35502a", (12, 8, 5)[lod], (4, 3, 2)[lod], low=0
    )
    count = (52, 16, 3)[lod]  # tufts: three-sided points that lie over the mound
    for i in range(count):
        a, r = 2.4 * i, 0.42 * math.sqrt((i + 0.5) / count)
        z, k = 0.64 + 0.27 * math.sqrt(max(0, 1 - (r / 0.45) ** 2)), (0.075, 0.13, 0.2)[lod]
        c = ["#7c1f2c", "#5c1826", "#c04a80", "#8d2a33", "#4b6a30", "#d86a9a", "#94303c"][i % 7]
        with s.move(r * math.cos(a), r * math.sin(a), z, turn=math.degrees(a), pitch=70 * r / 0.42):
            for j in range(3 if lod == 0 else 1):
                t = 2.1 * j + i
                s.ball(
                    (0.035 * j * math.cos(t), 0.035 * j * math.sin(t), 0),
                    (k, k * 0.8, 0.045),
                    "paint",
                    c,
                    5,
                    2,
                    low=-0.3,
                )
    for i in range((14, 6, 0)[lod]):
        a, lean = 2.4 * i, 0.12 + 0.22 * ((i * 5) % 7) / 7
        x, y = lean * math.cos(a), lean * math.sin(a)
        s.tube(
            [
                (x * 0.2, y * 0.2, 0.9),
                (x * 0.7, y * 0.7, 1.25),
                (x * 1.5, y * 1.5, 1.5 + 0.1 * (i % 3)),
            ],
            [0.012, 0.009, 0.002],
            "paint",
            "#6f7c3a",
            3,
        )


@prop("shelter_bus", most=(400, 220, 72), solid=(-0.75, -1.8, -0.55, 1.8, 2.3), reach=280)
def shelter_bus(s, lod):
    """A bus shelter, 3.7 by 1.5 m: a dark frame, a flat roof, a bench. Its clear panes are
    left out, since they do not show. Open toward x."""
    c = SOFT
    for x, y in ((-0.7, -1.8), (-0.7, 1.8), (0.62, -1.8), (0.62, 1.8), (-0.7, 0)):
        s.box((x, y, 1.17), (0.07, 0.07, 2.34), "paint", c)
    s.box((0, 0, 2.4), (1.6, 3.8, 0.12), "paint", c, 0.02 if lod == 0 else 0)
    if lod < 2:
        s.box((-0.42, 0, 0.45), (0.36, 2.6, 0.04), "paint", STEEL)
        for y in (-1.1, 1.1):
            s.box((-0.42, y, 0.22), (0.06, 0.06, 0.44), "paint", c)
        for y in (-0.9, 0.9):
            for z in (0.31, 2.09):
                s.box((-0.7, y, z), (0.05, 1.72, 0.05), "paint", c)
        for y in (-1.8, 1.8):
            for z in (0.31, 2.09):
                s.box((-0.04, y, z), (1.24, 0.05, 0.05), "paint", c)


@prop("grate_tree", most=(260, 60, 24), reach=110, unverified=False)
def grate_tree(s, lod):
    """A tree pit in the walk, 1.2 by 1.2 m: a dark iron grate in a brick border, 15 mm high."""
    h = 0.015
    s.box((0, 0, h / 2), (1.5, 1.5, h), "paint", BRICK)
    s.box((0, 0, h), (1.2, 1.2, 0.014), "paint", "#2b2622")
    if lod == 0:
        for i in range(12):
            a = 2 * math.pi * i / 12
            r = 0.55
            p, q = (0.2 * math.cos(a), 0.2 * math.sin(a)), (r * math.cos(a), r * math.sin(a))
            w = (-math.sin(a) * 0.035, math.cos(a) * 0.035)
            z = h + 0.011
            s.poly(
                [
                    (p[0] - w[0], p[1] - w[1], z),
                    (q[0] - w[0], q[1] - w[1], z),
                    (q[0] + w[0], q[1] + w[1], z),
                    (p[0] + w[0], p[1] + w[1], z),
                ],
                "paint",
                shade("#2b2622", 1.8),
            )


def bar(s, lod, a, b, r, colour):
    """A thin square bar from a to b."""
    s.tube([a, b], r, "paint", colour, 3 if lod == 2 else 4, caps=lod == 0)


def slats(s, lod, a, b, wide, thick, count, colour):
    """Boards across (y) from a to b, points of the x-z plane: `count` near, one board far off."""
    long, turn = math.dist(a, b), math.degrees(math.atan2(a[1] - b[1], b[0] - a[0]))
    k, gap = (count, 0.012) if lod == 0 else (1, 0)
    with s.move(a[0], 0, a[1], pitch=turn):
        for i in range(k):
            s.box((long * (i + 0.5) / k, 0, 0), (long / k - gap, wide, thick), "paint", colour)


@prop("cafe_set", most=(700, 190, 140), solid=(-0.7, -0.35, 0.7, 0.35, 0.75), reach=130)
def cafe_set(s, lod):
    """A square table with a folding chair on each side along the street (x): wooden slats on a
    dark steel frame."""
    wood, steel = "#9a6236", "#33373a"
    slats(s, lod, (-0.33, 0.73), (0.33, 0.73), 0.66, 0.024, 8, wood)
    for y in (-0.27, 0.27):
        for k in (-1, 1):
            bar(s, lod, (0.29 * k, y, 0), (-0.27 * k, y, 0.72), 0.013, steel)
    if lod == 0:
        for x, z in ((-0.225, 0.08), (0.225, 0.08), (-0.27, 0.71), (0.27, 0.71)):
            bar(s, lod, (x, -0.27, z), (x, 0.27, z), 0.011, steel)
    for turn in (0, 180):
        with s.move(x=-0.62 if turn == 0 else 0.62, turn=turn):
            for y in (-0.2, 0.2):  # one bar from the front foot to the top of the back, one across
                bar(s, lod, (0.2, y, 0), (-0.22, y, 0.86), 0.012, steel)
                bar(s, lod, (-0.22, y, 0), (0.19, y, 0.45), 0.012, steel)
            slats(s, lod, (-0.18, 0.445), (0.2, 0.465), 0.38, 0.018, 6, wood)
            slats(s, lod, (-0.115, 0.6), (-0.225, 0.83), 0.4, 0.016, 4, wood)
            if lod == 0:
                bar(s, lod, (0.15, -0.2, 0.1), (0.15, 0.2, 0.1), 0.01, steel)
                bar(s, lod, (-0.16, -0.2, 0.07), (-0.16, 0.2, 0.07), 0.01, steel)


@prop("cabinet_utility", most=(320, 60, 30), solid=(-0.24, -0.48, 0.24, 0.48, 1.1), reach=170)
def cabinet_utility(s, lod):
    """A steel service cabinet at the back of a walk, on a concrete foot: two doors with louvres
    toward the walk (x), under a lid that sheds the rain."""
    paint = "#66755a"
    dark, lid = shade(paint, 0.45), shade(paint, 1.12)
    if lod < 2:
        s.box((0, 0, 0.06), (0.36, 0.86, 0.12), "paint", "#9a968d")
    foot = 0.12 if lod < 2 else 0
    s.box((0, 0, (foot + 1) / 2), (0.4, 0.9, 1 - foot), "paint", paint, 0.012 if lod == 0 else 0)
    x, y = 0.235, 0.485
    s.loft(
        [
            [(-x, k, 0.995), (x, k, 0.995), (x, k, 1.03), (0, k, 1.1), (-x, k, 1.03)][::-1]
            for k in (-y, y)
        ],
        "paint",
        lid,
    )
    if lod == 0:
        s.box((0.2, 0, 0.56), (0.006, 0.012, 0.82), "paint", dark)
        s.box((0.205, 0.045, 0.6), (0.03, 0.022, 0.13), "paint", "#2b2e30", 0.006)
        for side in (-1, 1):
            for z in (0.24, 0.27, 0.3, 0.82, 0.85, 0.88):
                s.box((0.2, side * 0.225, z), (0.008, 0.26, 0.012), "paint", dark)
