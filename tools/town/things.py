"""Things that somebody left on a bench: each drawn in a frame (shaped.Shaped) whose 0 lies under
it, z up. And what rooms.py asks of a bench or a ledge outdoors (`open`)."""

import math

import looks
from shaped import Shaped

PAPER, INK = looks.paint("#dcd8cc"), looks.paint("#6f6d68")
KRAFT, SLEEVE = looks.paint("#b08a5c"), looks.paint("#8a6a45")
CUP, LID = looks.paint("#eceae2"), looks.paint("#3b3a38")
WOOD = looks.paint("#7a5a3a", "wood")
TIN = ("metal", "trim_tin", "#a9adae")


def bench(key, at, look, ground, top, draw, card, stand=0.9, half=(0.9, 0.3)):
    """What rooms.py asks of a room, for a bench: `at` its middle, `look` where a sitter looks
    (radians), `ground` the height of its foot and `top` of its seat. `draw(q)` lays things on it
    and `card(q)` says where a card lies: `q` has x along the bench, to the right for who stands
    before it, y to its back and 0 on the seat. `half`: half its length and depth, `stand`: how far
    from its middle one stands. A step or a ledge goes the same way."""
    c, s = math.cos(look), math.sin(look)

    def frame(m):
        return Shaped(m, (*at, top), (-s, c, 0), (-c, -s, 0))

    q = frame(None)
    return {
        "door": (*at, ground),
        "floor": top,
        "ceiling": top + 1,
        "ring": [
            q.at(half[0] * x, half[1] * y, 0)[:2] for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))
        ],
        "open": True,
        "stand": q.at(0, -stand, 0)[:2],
        "card": card(q),
        "draw": lambda m: draw(frame(m)),
    }


def steel_bench(key, x, z, look, foot, draw, card):
    """A black steel bench of the campus: its middle in the viewer's metres, `look` where a sitter
    looks (degrees in the plan), `foot` the lowest point of its legs."""
    look = math.radians(look)
    at = (x + 0.12 * math.cos(look), -z + 0.12 * math.sin(look))
    return bench(key, at, look, foot, foot + 0.465, draw, card)


def cup(q, sleeve=SLEEVE):
    """A paper cup with a lid and a sleeve."""
    q.turned((0, 0, 0), (0, 0, 0.105), [(0, 0), (0, 0.029), (0.105, 0.04)], CUP, 24)
    q.turned((0, 0, 0), (0, 0, 0.1), [(0.03, 0.0335), (0.03, 0.035), (0.082, 0.0405)], sleeve, 24)
    lid = [(0, 0.0425), (0.006, 0.0425), (0.008, 0.039), (0.018, 0.037), (0.018, 0.033), (0.014, 0)]
    q.turned((0, 0, 0.103), (0, 0, 0.13), lid, LID, 24)


def newspaper(q):
    """A newspaper, folded twice: grey columns, a picture and a heavy line."""
    for k, (turn, z) in enumerate(((0, 0), (0.8, 0.005), (-0.5, 0.01))):
        o = q.inner((0.002 * k, 0, z), turn=turn)
        o.box((-0.15, 0.15), (-0.11, 0.11), (0, 0.0045), PAPER)
    z = 0.0146
    flat = lambda x0, x1, y0, y1, mat: q.face(  # noqa: E731
        mat, (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)
    )
    flat(-0.135, 0.135, 0.07, 0.092, INK)
    flat(-0.135, -0.01, -0.03, 0.055, INK)
    for c in range(4):
        x = -0.135 + 0.07 * c
        for k in range(14):
            y = 0.052 - 0.0115 * k
            if c < 2 and y > -0.04:
                continue
            flat(x, x + (0.06 if k % 5 else 0.04), y - 0.004, y, INK)


def crossword(q):
    """A newspaper folded to its puzzle, half of it solved: a small grid of our own, the clues as
    grey lines."""
    for k, (turn, z) in enumerate(((0, 0), (0.8, 0.005), (-0.5, 0.01))):
        q.inner((0.002 * k, 0, z), turn=turn).box((-0.11, 0.11), (-0.15, 0.15), (0, 0.0045), PAPER)
    z, s, x0, y0 = 0.0146, 0.0141, -0.0775, 0.105  # the side of a square, the upper left corner

    def flat(a, b, c, d, mat, up=0.0):
        q.face(mat, (a, c, z + up), (b, c, z + up), (b, d, z + up), (a, d, z + up))

    flat(-0.095, 0.03, 0.118, 0.134, INK)
    n = len(GRID)
    flat(x0 - 0.002, x0 + n * s + 0.002, y0 - n * s - 0.002, y0 + 0.002, LID)
    for j, row in enumerate(GRID):
        for i, sign in enumerate(row):
            x, y = x0 + i * s, y0 - j * s
            if sign != "#":
                flat(x + 0.0006, x + s - 0.0006, y - s + 0.0006, y - 0.0006, PAPER, 0.0002)
            if sign == "x":  # a letter in pencil
                flat(x + 0.005, x + 0.0105, y - 0.0115, y - 0.004, INK, 0.0004)
    for c in range(3):
        for k in range(7):
            x, y = -0.095 + 0.066 * c, -0.066 - 0.011 * k
            flat(x, x + (0.056 if k % 3 else 0.038), y - 0.004, y, INK)


GRID = (  # our own: # black, x with a letter, . empty
    "xxx#xxx#...",
    "xxxxxxx#...",
    "xxxxxxx#...",
    "xxxx#.....#",
    "...#......#",
    ".....#xxxxx",
    "#......#xxx",
    "#xxxxx#xxxx",
    "...#.......",
    "...#.......",
    "...#...#...",
)


def ball(q, felt, seam, r=0.033):
    """A tennis ball, or a baseball, its seam one line that turns four times."""
    round_ = [(r - r * math.cos(t), r * math.sin(t)) for t in turns(0, math.pi, 10)]
    q.turned((0, 0, 0), (0, 0, 2 * r), round_, felt, 20)

    def on(t):
        x = 0.75 * math.cos(t) + 0.25 * math.cos(3 * t)
        y = 0.75 * math.sin(t) - 0.25 * math.sin(3 * t)
        return 1.005 * r * x, 1.005 * r * y, r + 1.005 * r * 0.866 * math.sin(2 * t)

    for k in range(40):
        q.rod(on(k * math.pi / 20), on((k + 1) * math.pi / 20), 0.0011, seam, 4)


def mitt(q, leather, pocket, lace):
    """A catcher's mitt on its back: a thick pad with a thumb and a heel, a deep pocket, the web
    between thumb and fingers and the strap at the wrist."""
    n, gap = 44, 118  # degrees: where the web is

    def near(t, at, wide):
        return math.exp(-((((t - at + 180) % 360 - 180) / wide) ** 2))

    def out(t):
        """How far the pad goes at an angle: less at the web and the heel, most at the fingers."""
        less = 0.34 * near(t, gap, 17) + 0.16 * near(t, 270, 32)
        return 0.138 * (1 - less + 0.16 * near(t, 72, 30) + 0.1 * near(t, 158, 22))

    def skin(rows, mat):
        """Rows of (height, share of the way out), from the foot up and into the pocket."""
        pts, norm, faces = [], [], []
        for i, (z, share) in enumerate(rows):
            (z0, s0), (z1, s1) = rows[max(0, i - 1)], rows[min(len(rows) - 1, i + 1)]
            for k in range(n):
                t = 360 * k / n
                r, c, s = out(t), math.cos(math.radians(t)), math.sin(math.radians(t))
                low = 1 - 0.45 * near(t, gap, 20) - 0.5 * near(t, 270, 24)  # the pad sinks there
                pts.append(q.at(share * r * c, share * r * s, min(z, 0.014 + (z - 0.014) * low)))
                norm.append(q.way((z1 - z0) * c, (z1 - z0) * s, (s0 - s1) * r))
        for i in range(len(rows) - 1):
            for k in range(n):
                a, b = i * n + k, i * n + (k + 1) % n
                faces += [(a, b, b + n), (a, b + n, a + n)]
        q.m.tris(pts, faces, mat, norm)

    edge = [(0, 0.74), (0.007, 0.91), (0.023, 1), (0.042, 1), (0.057, 0.93), (0.065, 0.82)]
    skin([*edge, (0.064, 0.7), (0.054, 0.59), (0.04, 0.52)], leather)
    skin([(0.04, 0.52), (0.025, 0.41), (0.0165, 0.25), (0.014, 0.002)], pocket)
    on = lambda t: (  # noqa: E731
        *(0.84 * out(t) * f(math.radians(t)) for f in (math.cos, math.sin)),
        0.065,
    )
    for k in range(24):  # the lace round its edge
        if abs(k * 15 - gap) > 34 and abs(k * 15 - 266) > 34:
            q.rod(on(k * 15), on(k * 15 + 8), 0.0026, lace, 5)
    web = q.inner((-0.043, 0.081, 0.04), turn=gap - 90)
    low, high = ((-0.03, 0), (0.03, 0)), ((0.045, 0.072), (-0.045, 0.072))
    web.bar([(*p, 0) for p in low + high], [(*p, 0.009) for p in low + high], leather)
    for x in (-1, 0, 1):
        web.rod((0.018 * x, 0.002, 0.0105), (0.03 * x, 0.07, 0.0105), 0.0025, lace, 5)
    for y in (0.018, 0.038, 0.058):
        web.rod((-0.03 - y / 5, y, 0.0115), (0.03 + y / 5, y, 0.0115), 0.0025, lace, 5)
    strap = q.inner((0, -0.118, 0.012), turn=4)
    strap.box((-0.052, 0.052), (-0.026, 0.012), (0, 0.02), pocket)
    strap.rod((-0.046, -0.02, 0.0205), (0.046, -0.02, 0.0205), 0.0018, lace, 4)


def orb(q, r, mat, n=36):
    """A ball of radius r on its foot, smooth all over."""
    rows, pts, norm, faces = n // 2, [], [], []
    for i in range(rows + 1):
        up, out = -math.cos(math.pi * i / rows), math.sin(math.pi * i / rows)
        for k in range(n):
            way = (out * math.cos(math.tau * k / n), out * math.sin(math.tau * k / n), up)
            pts.append(q.at(r * way[0], r * way[1], r + r * up))
            norm.append(q.way(*way))
    for i in range(rows):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            faces += [(a, b, b + n)] if i else []
            faces += [(a, b + n, a + n)] if i < rows - 1 else []
    q.m.tris(pts, faces, mat, norm)


def basketball(q, skin, line):
    """A basketball: two rings and two curves cut it in eight."""
    r, w = 0.12, 0.0024
    orb(q, r, skin)
    o = q.inner((0, 0, r), turn=20)
    at = lambda x, y, z: tuple(1.0015 * r * v for v in (x, y, z))  # noqa: E731
    for k in range(48):
        a, b = math.tau * k / 48, math.tau * (k + 1) / 48
        for on in (
            lambda t: at(math.cos(t), 0.5 * math.sin(t), 0.866 * math.sin(t)),
            lambda t: at(
                0, 0.866 * math.cos(t) - 0.5 * math.sin(t), 0.5 * math.cos(t) + 0.866 * math.sin(t)
            ),
        ):
            o.rod(on(a), on(b), w, line, 4)
    for side in (-1, 1):  # a curve on each side, round the ends of the first ring
        points = []
        for t in turns(0, math.tau, 40):
            u, v = 0.62 * math.cos(t), 0.86 * math.sin(t)
            x = side * math.sqrt(1 - u * u - v * v)
            points.append(
                tuple(1.0015 * r * k for k in (x, 0.866 * u + 0.5 * v, 0.866 * v - 0.5 * u))
            )
        for a, b in zip(points, points[1:], strict=False):
            o.rod(a, b, w, line, 4)


def football(q, skin, stripe, lace):
    """A football, lying, its laces up."""
    long, r = 0.142, 0.086
    form = lambda x: r * (1 - (abs(x) / long) ** 2.1) ** 0.82  # noqa: E731
    o = q.inner((0, 0, r))
    parts = ((-long, -0.088, skin), (-0.088, -0.068, stripe), (-0.068, 0.068, skin))
    parts = (*parts, (0.068, 0.088, stripe), (0.088, long, skin))
    for a, b, mat in parts:
        line = [(x - a, form(x) if abs(x) < long - 1e-9 else 0) for x in turns(a, b, 8)]
        o.turned((a, 0, 0), (b, 0, 0), line, mat, 28)
    o.rod((-0.05, 0, form(0.05) + 0.001), (0.05, 0, form(0.05) + 0.001), 0.0022, lace, 5)
    for k in range(7):
        x = -0.042 + 0.014 * k
        o.box((x - 0.002, x + 0.002), (-0.016, 0.016), (form(x) - 0.004, form(x) + 0.0035), lace)


def water_bowl(q, steel, water):
    """A dog's bowl, wide at its foot, with water in it."""
    form = [(0, 0), (0, 0.1), (0.004, 0.1), (0.05, 0.082), (0.053, 0.079), (0.05, 0.076)]
    q.turned((0, 0, 0), (0, 0, 0.053), [*form, (0.036, 0.072), (0.036, 0)], steel, 28)
    ring = [(0.0725 * math.cos(t), 0.0725 * math.sin(t), 0.0375) for t in turns(0, math.tau, 28)]
    q.face(water, *ring[:28])


def dog_sweater(q, wool, rib):
    """A small dog's knitted sweater, laid flat: a body, a neck, a hem and two short sleeves."""
    flat = ((-0.008, 0), (-0.001, 0.004), (0, 0.01), (-0.004, 0.016), (-0.012, 0.019))

    def piece(x, y, mat, thick=1.0):
        return [rounded(x + a, y + a, h * thick) for a, h in flat], mat

    q.loft(*piece(0.085, 0.115, wool))
    q.inner((0, 0.125, 0)).loft(*piece(0.045, 0.03, rib, 1.15))
    q.inner((0, -0.115, 0)).loft(*piece(0.087, 0.018, rib, 1.1))
    for s in (-1, 1):
        o = q.inner((s * 0.095, 0.045, 0), turn=s * 24)
        o.loft(*piece(0.04, 0.026, wool, 0.9))
        o.inner((s * 0.036, 0, 0)).loft(*piece(0.012, 0.028, rib))
    for k in range(-2, 3):  # the cables of the knit
        q.rod((0.027 * k, -0.095, 0.0175), (0.027 * k, 0.09, 0.0175), 0.0035, rib, 6)


def cushion(q, cloth, edge):
    """A flat seat cushion with a piped edge."""
    rings = (
        (-0.03, 0),
        (-0.006, 0.012),
        (0, 0.025),
        (-0.006, 0.038),
        (-0.03, 0.048),
        (-0.09, 0.054),
    )
    q.loft([rounded(0.19 + a, 0.19 + a, h) for a, h in rings], cloth)
    q.loft(
        [
            rounded(0.192 + a, 0.192 + a, h)
            for a, h in ((-0.004, 0.022), (0, 0.025), (-0.004, 0.028))
        ],
        edge,
    )


def opera_glasses(q, shell, brass):
    """Opera glasses, lying on their side as somebody puts them down."""
    for s in (-1, 1):
        o = q.inner((s * 0.026, 0, 0.0215))
        o.turned(
            (0, -0.03, 0),
            (0, 0.032, 0),
            [(0, 0), (0, 0.0135), (0.03, 0.0155), (0.062, 0.0205), (0.062, 0.016), (0.056, 0)],
            shell,
            20,
        )
        for y, r in ((-0.032, 0.0148), (0.028, 0.0212)):
            o.turned(
                (0, y, 0),
                (0, y + 0.005, 0),
                [(0, r - 0.003), (0, r), (0.005, r), (0.005, r - 0.003)],
                brass,
                20,
            )
    q.rod((0, -0.022, 0.0215), (0, 0.02, 0.0215), 0.0035, brass, 10)
    q.rod((0, -0.004, 0.0215), (0, 0.004, 0.0215), 0.0085, brass, 14)
    for y in (-0.018, 0.016):
        q.box((-0.02, 0.02), (y - 0.002, y + 0.002), (0.0195, 0.0235), brass)


def script(q, cover):
    """The script of a play: typed sheets in a paper cover, two brads, a label with two lines."""
    q.box((-0.108, 0.108), (-0.14, 0.14), (0, 0.011), PAPER)
    q.inner((0.001, 0, 0.011), turn=1).box((-0.11, 0.11), (-0.142, 0.142), (0, 0.0012), cover)
    flat = lambda x, y0, y1, z, mat: q.face(  # noqa: E731
        mat, (-x, y0, z), (x, y0, z), (x, y1, z), (-x, y1, z)
    )
    flat(0.055, 0.02, 0.075, 0.0125, PAPER)
    flat(0.04, 0.052, 0.06, 0.0128, INK)
    flat(0.028, 0.036, 0.041, 0.0128, INK)


def book(q, cover):
    """A book that lies open on its face, so that its reader finds the page again."""
    for way in (-1, 1):
        for r0, r1, lift, mat in ((0.0, 0.118, 0.003, PAPER), (0.0, 0.124, 0.012, cover)):
            low = [(way * r0, 0.021 + lift), (way * r1, lift), (way * r1, lift - 0.003)]
            low.append((way * r0, (0.024 if mat is cover else 0.002)))
            half = 0.092 if mat is PAPER else 0.096
            q.bar([(x, -half, z) for x, z in low], [(x, half, z) for x, z in low], mat)


def hat(q, wool, band):
    """A knitted hat with a bobble, put down flat."""
    edge = [(0, 0), (0, 0.098), (0.012, 0.106), (0.03, 0.106), (0.042, 0.098)]
    q.turned((0, 0, 0), (0, 0, 0.1), edge, band, 28)
    dome = [(0.042, 0.098), (0.06, 0.095), (0.078, 0.082), (0.091, 0.06), (0.099, 0.03), (0.1, 0)]
    q.turned((0, 0, 0), (0, 0, 0.1), dome, wool, 28)
    ball = [
        (0.032 * (1 - math.cos(t)), 0.032 * math.sin(t))
        for t in (math.pi * k / 8 for k in range(9))
    ]
    q.turned((0.012, 0, 0.092), (0.012, 0, 0.156), ball, band, 16)


def scarf(q, wool, stripe):
    """A scarf, folded, one end with its fringe over the front edge of the seat."""
    for k, (x, y) in enumerate(((0.15, 0.085), (0.145, 0.08), (0.14, 0.082))):
        o = q.inner((0.004 * k, -0.003 * k, 0.018 * k), turn=(-2, 1.5, -1)[k])
        for a, b, mat in ((-1, -0.55, wool), (-0.55, -0.35, stripe), (-0.35, 1, wool)):
            o.box((x * a, x * b), (-y, y), (0, 0.0175), mat)


def bag(q):
    """A paper bag with two handles of twine, open."""
    low = [(-0.11, -0.055, 0), (0.11, -0.055, 0), (0.11, 0.055, 0), (-0.11, 0.055, 0)]
    high = [
        (-0.112, -0.062, 0.27),
        (0.112, -0.062, 0.27),
        (0.112, 0.062, 0.27),
        (-0.112, 0.062, 0.27),
    ]
    q.bar(low, high, KRAFT)
    q.face(SLEEVE, *[(x * 0.96, y * 0.93, 0.2705) for x, y, _ in high])
    for y in (-0.06, 0.06):
        bow = [
            (0.045 * math.cos(t), 0.27 + 0.075 * math.sin(t))
            for t in (math.pi * k / 8 for k in range(9))
        ]
        for (a, c), (b, d) in zip(bow, bow[1:], strict=False):
            q.rod((a, y, c), (b, y, d), 0.0025, SLEEVE, 5)


def umbrella(q, cloth):
    """A closed umbrella that lies along the seat, its crook up."""
    z = 0.032
    folds = [
        (0, 0.006),
        (0.03, 0.008),
        (0.06, 0.018),
        (0.3, 0.03),
        (0.5, 0.031),
        (0.56, 0.022),
        (0.57, 0),
    ]
    q.turned((-0.38, 0, z), (0.19, 0, z), folds, cloth, 14)
    q.turned(
        (-0.38, 0, z),
        (0.19, 0, z),
        [(0.42, 0.0315), (0.42, 0.033), (0.44, 0.033), (0.44, 0.0315)],
        LID,
        14,
    )
    q.rod((-0.42, 0, z), (-0.375, 0, z), 0.004, LID, 8)
    q.rod((0.18, 0, z), (0.34, 0, z), 0.006, WOOD, 8)
    bow = [
        (0.34 + 0.035 * math.sin(t), 0.035 - 0.035 * math.cos(t))
        for t in (math.pi * k / 7 for k in range(8))
    ]
    for (a, c), (b, d) in zip(bow, bow[1:], strict=False):
        q.rod((a, c, z), (b, d, z), 0.008, WOOD, 8)


def pack(q, cloth, strap):
    """A school bag that stands, its pocket to the front and its loop up."""
    rings = []
    for z, x, y in ((0, 0.15, 0.085), (0.03, 0.16, 0.095), (0.3, 0.15, 0.09), (0.38, 0.11, 0.065)):
        rings.append(rounded(x, y, z))
    q.loft([*rings, rounded(0.05, 0.03, 0.41)], cloth)
    o = q.inner((0, -0.1, 0.03))
    o.loft([rounded(0.115, 0.03, z) for z in (0, 0.16)] + [rounded(0.1, 0.018, 0.19)], cloth)
    o.box((-0.095, 0.095), (-0.0325, -0.029), (0.143, 0.149), strap)
    bow = [(0.045 * math.cos(t), 0.4 + 0.04 * math.sin(t)) for t in turns(0, math.pi, 8)]
    for (a, c), (b, d) in zip(bow, bow[1:], strict=False):
        q.rod((a, 0.03, c), (b, 0.03, d), 0.007, strap, 6)


def turns(a, b, n):
    return [a + (b - a) * k / n for k in range(n + 1)]


def rounded(x, y, z, n=5):
    """An outline with round corners, `x` and `y` half its size."""
    r, out = min(x, y) * 0.6, []
    for k, (i, j) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for t in turns(math.pi / 2 * k, math.pi / 2 * (k + 1), n):
            out.append((i * (x - r) + r * math.cos(t), j * (y - r) + r * math.sin(t), z))
    return out


def pencil(q, colour):
    q.rod((-0.085, 0, 0.004), (0.07, 0, 0.004), 0.0038, colour, 6)
    q.turned((0.07, 0, 0.004), (0.09, 0, 0.004), [(0, 0.0038), (0.02, 0.0004)], KRAFT, 6)


def notebook(q, cover):
    """A closed notebook with its wire along one side."""
    q.box((-0.075, 0.075), (-0.105, 0.105), (0, 0.002), cover)
    q.box((-0.073, 0.073), (-0.103, 0.103), (0.002, 0.011), PAPER)
    q.box((-0.075, 0.075), (-0.105, 0.105), (0.011, 0.013), cover)
    for k in range(13):
        q.rod((-0.078, -0.09 + 0.015 * k, 0), (-0.078, -0.09 + 0.015 * k, 0.014), 0.0035, LID, 5)


def old_bottle(q, glass, paper):
    """An old glass bottle that lies on its side, without a label, a rolled note in its neck."""
    o = q.inner((0, 0, 0.0325))
    form = [(0, 0), (0, 0.03), (0.005, 0.0325), (0.135, 0.0325), (0.165, 0.021), (0.185, 0.0145)]
    neck = [(0.226, 0.0135), (0.226, 0.0165), (0.238, 0.0165), (0.238, 0.0095), (0.2, 0.0095)]
    o.turned((0, 0, 0), (0.24, 0, 0), form + neck, glass, 24)
    o.rod((0.19, 0, 0), (0.272, 0, 0), 0.0085, paper, 14)
    o.turned(
        (0.19, 0, 0), (0.274, 0, 0), [(0.082, 0.0085), (0.082, 0.006), (0.078, 0.006)], INK, 14
    )


def lunch_tin(q, tin, catch):
    """A workman's lunch box of sheet metal: straight sides, a round lid, a handle, two catches."""
    x, y, h = 0.14, 0.08, 0.1
    q.box((-x, x), (-y, y), (0, h), tin)
    arc = [(y * math.cos(t), h + 0.062 * math.sin(t)) for t in turns(0, math.pi, 12)]
    q.loft([[(s * x, b, c) for b, c in arc] for s in (-1, 1)], tin)
    q.box((-x - 0.002, x + 0.002), (-y - 0.002, y + 0.002), (h - 0.003, h + 0.003), catch)
    for s in (-1, 1):
        q.box((s * 0.08 - 0.011, s * 0.08 + 0.011), (-y - 0.006, -y), (h - 0.022, h + 0.018), catch)
        q.rod((s * 0.05, 0, h + 0.058), (s * 0.05, 0, h + 0.084), 0.0035, catch, 8)
    q.rod((-0.05, 0, h + 0.084), (0.05, 0, h + 0.084), 0.0055, catch, 10)


def slide_rule(q):
    """A slide rule: a body with a tongue, its marks as thin lines, and a glass runner."""
    ivory, glass = looks.paint("#e9e4d2"), ("glass", "trim_runner", "#9fb2b8")
    for y0, y1, x in ((-0.02, -0.0085, 0), (-0.0075, 0.0075, 0.028), (0.0085, 0.02, 0)):
        q.box((x - 0.14, x + 0.14), (y0, y1), (0, 0.006), ivory)
    for k in range(41):
        u = -0.13 + 0.26 * math.log10(1 + 9 * k / 40)
        long = 0.0055 if k % 5 == 0 else 0.003
        for y, x in ((0.0087, 0), (-0.0087 - long, 0), (-0.0072, 0.028)):
            q.box((x + u - 0.0003, x + u + 0.0003), (y, y + long), (0.006, 0.0063), LID)
    for s in (-1, 1):
        q.box(
            (0.035, 0.063),
            (s * 0.021 - 0.002, s * 0.021 + 0.002),
            (0, 0.0095),
            TIN,
        )
    q.box((0.035, 0.063), (-0.019, 0.019), (0.0072, 0.0092), glass)


def dish_sketch(q, cover):
    """A notebook, open, with a pencil drawing of a great dish in a valley under three masts."""
    for s in (-1, 1):
        o = q.inner((s * 0.077, 0, 0))
        o.box((-0.077, 0.077), (-0.108, 0.108), (0, 0.002), cover)
        o.box((-0.075, 0.075), (-0.105, 0.105), (0.002, 0.009), PAPER)
    z = 0.0092

    def line(points, wide=0.0016):
        for (x0, y0), (x1, y1) in zip(points, points[1:], strict=False):
            long = math.hypot(x1 - x0, y1 - y0)
            a, b = -(y1 - y0) / long * wide / 2, (x1 - x0) / long * wide / 2
            q.face(
                LID,
                (x0 - a, y0 - b, z),
                (x1 - a, y1 - b, z),
                (x1 + a, y1 + b, z),
                (x0 + a, y0 + b, z),
            )

    c, r = 0.077, 0.056
    line(
        [(c + r * math.cos(t), 0.004 + 0.014 * math.sin(t)) for t in turns(0, math.tau, 28)], 0.0015
    )
    for deep in (0.03, 0.05):
        line([(c + r * math.cos(t), 0.004 + deep * math.sin(t)) for t in turns(-math.pi, 0, 16)])
    masts = [(c - 0.06, 0.07), (c + 0.006, 0.084), (c + 0.06, 0.068)]
    for (x, y), foot in zip(masts, (0.004, 0.02, 0.002), strict=True):
        line([(x - 0.002, foot), (x, y), (x + 0.002, foot)], 0.0018)
        line([(x, y), (c, 0.047)])
    line(
        [
            (c - 0.009, 0.047),
            (c + 0.009, 0.047),
            (c + 0.005, 0.036),
            (c - 0.005, 0.036),
            (c - 0.009, 0.047),
        ]
    )
    for k in range(9):
        y = 0.08 - 0.018 * k
        line([(-0.135, y), (-0.03 - 0.014 * (k % 3), y)], 0.002)


def flask(q, steel, cap):
    """A steel flask that stands, its cap a cup."""
    body = [(0, 0), (0, 0.036), (0.19, 0.036), (0.205, 0.03), (0.21, 0.03)]
    q.turned((0, 0, 0), (0, 0, 0.21), body, steel, 24)
    lid = [(0, 0.033), (0.055, 0.031), (0.062, 0.027), (0.062, 0)]
    q.turned((0, 0, 0.208), (0, 0, 0.27), lid, cap, 24)


def gloves(q, wool, edge):
    """A pair of knitted mittens beside each other, their thumbs to the middle."""
    for way, turn in ((1, 7), (-1, -10)):
        o = q.inner((way * 0.066, 0.008 * way, 0), turn=turn)
        layers = ((0.9, 0), (1, 0.005), (1, 0.014), (0.88, 0.021))
        o.loft([[(x, y, z) for x, y in mitten(k, way)] for k, z in layers], wool)
        o.inner((0, -0.084, 0)).loft([rounded(0.04, 0.026, z) for z in (0, 0.018)], edge)


def mitten(k, way):
    """The outline of a hand without its cuff, the thumb toward the other one."""
    hand = [(0.046 * math.cos(t), 0.05 + 0.05 * math.sin(t)) for t in turns(0, math.pi, 8)]
    thumb = [(-0.047, 0.012), (-0.062, 0.03), (-0.072, 0.028), (-0.074, 0.014), (-0.046, -0.035)]
    ring = [*hand, *thumb, (-0.036, -0.068), (0.036, -0.068)]
    return [(way * x * k, y * k) for x, y in (ring if way > 0 else ring[::-1])]


def lunchbox(q, colour, lid):
    """A plastic box for food, closed, with a clip at each end."""
    q.loft([rounded(x, y, z) for x, y, z in ((0.085, 0.06, 0), (0.095, 0.068, 0.055))], colour)
    q.loft([rounded(0.099, 0.072, z) for z in (0.055, 0.066)], lid)
    for s in (-1, 1):
        q.box((s * 0.099, s * 0.104), (-0.022, 0.022), (0.03, 0.066), lid)


def apple(q, skin):
    """An apple with its stem."""
    form = [(0.0, 0), (0.0, 0.014), (0.008, 0.026), (0.025, 0.036), (0.042, 0.038), (0.058, 0.03)]
    q.turned((0, 0, 0), (0, 0, 0.07), [*form, (0.066, 0.016), (0.061, 0)], skin, 20)
    q.rod((0, 0, 0.06), (0.006, 0, 0.082), 0.0017, WOOD, 5)


def cap(q, cloth, peak):
    """A cloth cap with a peak to the front, put down on its rim."""
    dome = [(0, 0.088), (0.03, 0.088), (0.06, 0.076), (0.085, 0.052), (0.1, 0.02), (0.102, 0)]
    q.turned((0, 0, 0), (0, 0, 0.1), dome, cloth, 28)
    q.turned((0, 0, 0.1), (0, 0, 0.108), [(0, 0.009), (0.007, 0.007), (0.008, 0)], peak, 10)
    rim = [
        (0.082 * math.cos(t), 0.082 * math.sin(t))
        for t in turns(math.pi * 1.12, math.pi * 1.88, 10)
    ]
    far = [
        (0.078 * math.cos(t), -0.085 + 0.075 * math.sin(t)) for t in turns(math.pi, 2 * math.pi, 10)
    ]
    for (a, b), (c, d) in zip(
        zip(rim, far, strict=True), zip(rim[1:], far[1:], strict=True), strict=False
    ):
        low = [(*a, 0.008), (*b, 0.001), (*d, 0.001), (*c, 0.008)]
        q.bar(low, [(x, y, z + 0.004) for x, y, z in low], peak)


def keys(q):
    """Three keys on a ring."""
    steel = looks.paint("#8d8f91", "metal")
    ring = [(0.014 * math.cos(t), 0.014 * math.sin(t)) for t in turns(0, 2 * math.pi, 12)]
    for (a, b), (c, d) in zip(ring, ring[1:], strict=False):
        q.rod((a, b, 0.004), (c, d, 0.004), 0.0012, steel, 5)
    for k, turn in enumerate((-35, 5, 48)):
        o = q.inner((0, 0, 0.0015 * k), turn=turn - 90)
        o.rod((0.024, 0, 0), (0.024, 0, 0.002), 0.011, steel, 12)
        o.box((0.033, 0.062), (-0.0035, 0.0035), (0, 0.002), steel)


def bottle(q, body, top):
    """A bottle for water, standing."""
    form = [(0, 0), (0, 0.034), (0.07, 0.034), (0.08, 0.031), (0.1, 0.031), (0.11, 0.034)]
    q.turned((0, 0, 0), (0, 0, 0.2), [*form, (0.17, 0.034), (0.19, 0.022), (0.19, 0)], body, 24)
    q.turned(
        (0, 0, 0.19),
        (0, 0, 0.23),
        [(0, 0.024), (0.024, 0.024), (0.026, 0.01), (0.04, 0.01), (0.04, 0)],
        top,
        20,
    )


def disc(q, colour):
    """A flying disc, face up."""
    form = [(0, 0.125), (0.008, 0.131), (0.018, 0.126), (0.025, 0.108), (0.028, 0.06), (0.028, 0)]
    q.turned((0, 0, 0), (0, 0, 0.028), form, colour, 32)


def closed_book(q, cover, size=(0.07, 0.105), thick=0.026):
    """A closed book, its back to the left."""
    x, y = size
    q.box((-x, x), (-y, y), (0, 0.003), cover)
    q.box((-x + 0.002, x - 0.004), (-y + 0.004, y - 0.004), (0.003, thick - 0.003), PAPER)
    q.box((-x, x), (-y, y), (thick - 0.003, thick), cover)
    q.box((-x - 0.003, -x + 0.002), (-y, y), (0, thick), cover)


def glasses(q):
    """Reading glasses, folded."""
    for s in (-1, 1):
        ring = [
            (s * 0.033 + 0.024 * math.cos(t), 0.0, 0.021 + 0.019 * math.sin(t))
            for t in turns(0, 2 * math.pi, 14)
        ]
        for a, b in zip(ring, ring[1:], strict=False):
            q.rod(a, b, 0.0016, LID, 5)
        q.rod((s * 0.058, 0.001, 0.028), (-s * 0.05, 0.008 + 0.004 * s, 0.022), 0.0017, LID, 5)
    q.rod((-0.01, 0, 0.025), (0.01, 0, 0.025), 0.0016, LID, 5)


def holdall(q, cloth, strap):
    """A bag for sports clothes that lies along the seat, with two handles."""
    form = [(0, 0), (0, 0.07), (0.012, 0.09), (0.428, 0.09), (0.44, 0.07), (0.44, 0)]
    q.turned((-0.22, 0, 0.09), (0.22, 0, 0.09), form, cloth, 20)
    for x in (-0.11, 0.11):
        hoop = [
            (0.0915 * math.cos(t), 0.09 + 0.0915 * math.sin(t))
            for t in turns(-0.9, math.pi + 0.9, 18)
        ]
        for (a, c), (b, d) in zip(hoop, hoop[1:], strict=False):
            q.beam(
                (x, a, c), (x, b, d), 0.028, 0.004, strap, up=(0, -(a + b) / 2, 0.09 - (c + d) / 2)
            )


def towel(q, cloth, stripe):
    """A towel, folded in three."""
    for k in range(3):
        o = q.inner((0.002 * k, 0.002 * k, 0.014 * k), turn=1.2 * k)
        o.loft(
            [rounded(x, 0.088, z) for x, z in ((0.135, 0), (0.14, 0.007), (0.135, 0.0135))], cloth
        )
    q.inner((0.004, 0.004, 0.0417), turn=2.4).box(
        (0.085, 0.1), (-0.085, 0.085), (0, 0.0006), stripe
    )


def magazine(q, cover, block):
    """A magazine, its cover up: a picture, a name and no letter that one can read."""
    q.box((-0.105, 0.105), (-0.137, 0.137), (0, 0.004), cover)
    flat = lambda x0, x1, y0, y1, mat: q.face(  # noqa: E731
        mat, (x0, y0, 0.0045), (x1, y0, 0.0045), (x1, y1, 0.0045), (x0, y1, 0.0045)
    )
    flat(-0.09, 0.09, 0.085, 0.12, PAPER)
    flat(-0.09, 0.04, -0.075, 0.07, block)
    for k in range(3):
        flat(-0.09, 0.02 - 0.02 * k, -0.095 - 0.013 * k, -0.088 - 0.013 * k, PAPER)


def headphones(q, shell, pad):
    """Headphones that lie on their side."""
    for s in (-1, 1):
        o = q.inner((s * 0.072, 0, 0.0), turn=s * 8)
        o.turned(
            (0, 0, 0), (0, 0, 0.04), [(0, 0), (0, 0.03), (0.016, 0.036), (0.018, 0.036)], shell, 20
        )
        o.turned(
            (0, 0, 0.018),
            (0, 0, 0.036),
            [(0, 0.036), (0.012, 0.035), (0.018, 0.027), (0.012, 0.018), (0.012, 0)],
            pad,
            20,
        )
    bow = [(0.078 * math.cos(t), 0.025 + 0.11 * math.sin(t)) for t in turns(0, math.pi, 16)]
    for (a, c), (b, d) in zip(bow, bow[1:], strict=False):
        q.beam((a, c, 0.014), (b, d, 0.014), 0.006, 0.02, shell)


def cardigan(q, wool, band):
    """A knitted jacket, folded: three soft layers, and the band of its front on top."""
    for k, (x, y, z) in enumerate(((0.16, 0.12, 0), (0.158, 0.118, 0.02), (0.15, 0.116, 0.04))):
        o = q.inner((0.003 * k, 0, z), turn=(-1, 1.5, 0)[k])
        rings = ((-0.014, 0), (-0.003, 0.004), (0, 0.01), (-0.003, 0.016), (-0.014, 0.0195))
        o.loft([rounded(x + a, y + a, h) for a, h in rings], wool)
    q.inner((0.075, 0, 0.0593)).loft([rounded(0.014, 0.1, z) for z in (0, 0.003)], band)
    for k in range(4):
        y = -0.072 + 0.048 * k
        q.rod((0.081, y, 0.062), (0.081, y, 0.0642), 0.0055, band, 12)
