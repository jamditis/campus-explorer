"""The engine house behind the stone front of hand/parkhouse_3.py: the drum that winds the rope of
the inclined plane and the wheel that a man steered it by, in a room that people work and rest in:
a table on a rug, a set of shelves with what they put down there, a desk, a stove, a coat. An
invention: no plan of the engine house of plane 11 east was found. The hand wheel, the gear frame,
the desk with the lamp and the chair follow photographs of plane houses in the Historic American
Engineering Record, HAER NJ-29 (numbers 167 and 168)."""

import math

import doorway
import hand_parkhouse_3 as outside
import looks
from canalboat import DARK, IRON, OAK, OAK2, ROPE, WORN, ring
from facade import Wall
from shaped import cross, sub, unit

KEY = outside.KEY
E0, E1, N0, N1, HIGH = 0.34, 20.9, 0.34, 9.4, 4.0  # the inside: along the front, into the house, up
PIT = (14.75, 18.3, 1.9, 5.1, -0.75)  # from and to both ways, its floor
DRUM = (
    15.05,
    17.45,
    3.5,
    1.18,
    1.15,
)  # from, to; its axle into the house and over the floor; radius
TEETH, SMALL = 60, 12  # of the big gear and of the small one
TABLE = (3.25, 3.15, 0)  # left of the door
SHELF = (7.55, 5.3, 0)  # its back, in the middle of the room, facing the door
PLANK = 1.2  # its top board over the floor
RUG = 0.036  # the top of a rug over the floor, the planks' being 0.023
SECONDS, REST = 16, 4  # of the drum's way round, and at each end

STONE, LIME = looks.material("fieldstone", "#b3ab9a"), looks.material("stucco", "#d2cab9")
WAIST = 1.0  # metres of bare stone under the limewash
BOARDS = [looks.paint(c, "wood") for c in ("#7d6c56", "#75644f", "#85745d", "#6f5f4b")]
CEILING = [looks.paint(c, "wood") for c in ("#8f7f68", "#877761")]
BRASS, PAPER = looks.paint("#a88647", "metal"), looks.paint("#e3dcc8")
RED, GREEN = looks.paint("#7e3527", "metal"), looks.paint("#39523f", "metal")
HILL, WATER = looks.paint("#5c6b41", "grass"), looks.paint("#4d6a70")
INK, LINE = looks.paint("#2c3a33"), looks.paint("#8c3a2a")
HATCH = looks.paint("#b8ad92")
ENAMEL, RIM = looks.paint("#d9dad2"), looks.paint("#2f4a6b")
RUGS = [looks.paint(c) for c in ("#8b655c", "#b6ab93", "#69747d", "#7f7c65")]
FRINGE, LINING = looks.paint("#c2b594"), looks.paint("#3a3f39")
CLOTH, HIDE = looks.paint("#4a4f47"), looks.paint("#94713f")
COVERS = [looks.paint(c) for c in ("#6b3328", "#2f4a42", "#7a6236", "#39415a")]
BOOKS = (
    (0.032, 0.21, 0.145),
    (0.024, 0.19, 0.13),
    (0.04, 0.225, 0.15),
    (0.028, 0.2, 0.14),
    (0.03, 0.185, 0.13),
)  # thick, high, deep
GLOW = looks.paint("#f3dfa8")
MATS = {"wall": LIME, "stone": STONE, "ink": INK, "paper": PAPER, "timber": DARK}


def room(p):
    b = next(b for b in p.d["buildings"] if b["id"] == outside.ID)
    low = b["low"]
    s = outside.local(None, low)
    flat = lambda x, y: s.at(x, y, 0)[:2]  # noqa: E731
    return {
        "door": s.at(sum(outside.DOOR) / 2, 0, 0),
        "floor": low,
        "ceiling": low + HIGH,
        "ring": [flat(x, y) for x, y in ((E0, N0), (E1, N0), (E1, N1), (E0, N1))],
        "card": card(s.inner(SHELF)),
        "draw": lambda m: draw(outside.local(m, low), p.d["origin"]),
    }


def draw(s, origin):
    walls(s)
    floor(s)
    beams(s)
    pit(s)
    drum(s, origin)
    steering(s)
    desk(s.inner((2.95, N1 - 0.02, 0)))
    chair(s.inner((3.1, N1 - 1.25, 0), turn=-160))
    stove(s, 1.05, 5.6)
    table(s.inner(TABLE, turn=6))
    shelf(s.inner(SHELF))
    coat(s.inner((9.0, 5.5, 0)))
    pegs(s.inner((7.1, N1, 0)))
    braided(s.inner(TABLE, turn=10), 1.5, 1.12)
    woven(s.inner((7.5, 4.35, 0), turn=-5), 1.9, 1.05)
    woven(s.inner((6.95, 1.0, 0), turn=4), 1.1, 0.62, 3)
    stores(s)
    lamps(s)


def walls(s):
    """Bare stone up to the waist, a rail of timber, limewash over it."""
    low, top = s.o[2], s.o[2] + HIGH
    at = lambda x, y: s.at(x, y, 0)[:2]  # noqa: E731
    d0, d1 = outside.DOOR
    holes = [
        (d0, d1, 0.0, outside.HEAD),
        *((*q, outside.SILL, outside.LINTEL) for q in outside.PANES),
    ]
    holes = sorted((E1 - b, E1 - a, z0, z1) for a, b, z0, z1 in holes)
    for a, b, gaps in (
        ((E1, N1), (E1, N0), ()),
        ((E0, N0), (E0, N1), ()),
        ((E0, N1), (E1, N1), ()),
        ((E1, N0), (E0, N0), holes),
    ):
        w = Wall(s.m, at(*a), at(*b), MATS)
        done = 0.0
        for c, d, z0, z1 in (*gaps, (w.len, w.len, 0, 0)):
            w.flat(done, c, low, low + WAIST, "stone")
            w.flat(done, c, low + WAIST, top, "wall")
            if c > done:
                rail = d if z0 else c  # the door cuts it, a window stands on it
                doorway.lump(
                    w, (done, rail), (low + WAIST - 0.09, low + WAIST), (0, 0.03), "timber"
                )
            done = d
            if c == d:
                continue
            w.flat(c, d, low, low + z0, "stone")
            w.flat(c, d, low + z1, top, "wall")
            if z0:  # the reveal reaches to the window's frame
                doorway.sides(w, (c, d), (low + z0, low + z1), back=N0 - outside.REVEAL)
            doorway.lump(w, (c - 0.2, d + 0.2), (low + z1, low + z1 + 0.2), (-0.02, 0.03), "timber")


def floor(s):
    """Planks from front to back, no two of a row ending side by side, round the pit."""
    x, k, wide = E0, 0, 0.27
    p0, p1, q0, q1, _ = PIT
    while x < E1 - 0.01:
        b = min(x + wide, E1)
        cuts = sorted({N0 + 2.9 + 1.7 * math.sin(2.4 * k), N0 + 6.4 + 1.5 * math.sin(1.7 * k + 1)})
        runs = [(N0, q0), (q1, N1)] if b > p0 and x < p1 else [(N0, N1)]
        for lo, hi in runs:
            ends = [lo, *(c for c in cuts if lo + 0.4 < c < hi - 0.4), hi]
            for j, (c, d) in enumerate(zip(ends, ends[1:], strict=False)):
                z = 0.02 + 0.003 * ((k + j) % 2)
                s.face(
                    BOARDS[(3 * k + 5 * j) % 4],
                    (x + 0.004, c + 0.003, z),
                    (b - 0.004, c + 0.003, z),
                    (b - 0.004, d - 0.003, z),
                    (x + 0.004, d - 0.003, z),
                )
            s.face(DARK, (x, lo, 0.01), (b, lo, 0.01), (b, hi, 0.01), (x, hi, 0.01))
        x, k = b, k + 1


def beams(s):
    """The boards under the roof, the beams that carry them, and posts with braces."""
    x, k = E0, 0
    while x < E1 - 0.01:
        b = min(x + 0.4, E1)
        s.face(CEILING[k % 2], (x, N1, HIGH), (b, N1, HIGH), (b, N0, HIGH), (x, N0, HIGH))
        x, k = b, k + 1
    for x in (2.0, 4.6, 9.0, 11.3, 13.6, 18.95):
        s.box((x - 0.1, x + 0.1), (N0, N1), (HIGH - 0.28, HIGH), OAK2)
    s.box((E0, E1), (5.5, 5.74), (HIGH - 0.56, HIGH - 0.28), OAK)
    for x in (4.6, 9.0, 13.6, 18.95):
        s.box((x - 0.11, x + 0.11), (5.51, 5.73), (0, HIGH - 0.56), OAK)
        s.box((x - 0.17, x + 0.17), (5.45, 5.79), (0, 0.16), OAK2)
        for way in (-1, 1):
            s.beam(
                (x + way * 0.08, 5.62, HIGH - 1.35),
                (x + way * 0.8, 5.62, HIGH - 0.52),
                0.12,
                0.14,
                OAK2,
                (0, 1, 0),
            )


def pit(s):
    x0, x1, y0, y1, z = PIT
    s.face(outside.GRAVEL, (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))
    for a, b in (
        ((x0, y0), (x0, y1)),
        ((x0, y1), (x1, y1)),
        ((x1, y1), (x1, y0)),
        ((x1, y0), (x0, y0)),
    ):
        s.face(outside.STONE, (*a, z), (*b, z), (*b, 0.02), (*a, 0.02))
    rim = 0.14
    for x in ((x0 - rim, x0), (x1, x1 + rim)):
        s.box(x, (y0 - rim, y1 + rim), (0.0, 0.1), OAK2)
    for y in ((y0 - rim, y0), (y1, y1 + rim)):
        s.box((x0, x1), y, (0.0, 0.1), OAK2)
    rail = [
        (x0 - 0.3, y0 - 0.35),
        (x1 + 0.3, y0 - 0.35),
        (x1 + 0.3, y1 + 0.4),
        (x0 - 0.3, y1 + 0.4),
    ]
    for a, b in zip(rail, [*rail[1:], rail[0]], strict=True):  # a rail of pipe round it
        n = max(2, round(math.dist(a, b) / 1.4))
        for k in range(n):
            x, y = (a[i] + (b[i] - a[i]) * k / n for i in (0, 1))
            s.rod((x, y, 0), (x, y, 1.02), 0.024, GREEN, 8)
            s.turned((x, y, 0.02), (x, y, 0.06), [(0, 0.06), (0.04, 0.06), (0.04, 0)], GREEN, 8)
        for z in (0.52, 1.02):
            s.rod((*a, z), (*b, z), 0.021, GREEN, 8)


def turning(s, name, origin, c, axis, degrees):
    """What is added next turns about the axle through `c`, there and back."""
    x, y, z = s.at(*c)
    s.m.named(
        f"MOVE_{KEY}_{name}",
        {
            "move": {
                "id": KEY,
                "building": KEY,
                "kind": "swing",
                "axis": [round(v, 6) for v in s.way(*axis)],
                "open": degrees,
                "hinge": [round(x + origin[0], 4), round(y + origin[1], 4), round(z, 4)],
                "seconds": SECONDS,
                "rest": REST,
            }
        },
    )


def teeth(s, x, c, r, n, mat, turn=0.0):
    """The teeth of a gear whose axle runs along the front."""
    step = 2 * math.pi / n
    for k in range(n):
        t = (k + turn) * step
        spot = lambda u, q: (c[0] + q * math.cos(t + u), c[1] + q * math.sin(t + u))  # noqa: E731, B023
        out = [
            spot(-0.27 * step, r - 0.01),
            spot(0.27 * step, r - 0.01),
            spot(0.14 * step, r + 0.07),
            spot(-0.14 * step, r + 0.07),
        ]
        s.bar([(x[0], *q) for q in out], [(x[1], *q) for q in out], mat)


def drum(s, origin):
    x0, x1, y, z, r = DRUM
    whole = 540
    ratio = TEETH / SMALL
    big, small = 1.3, 1.3 / ratio
    turning(s, "drum", origin, (0, y, z), (1, 0, 0), whole)
    coils, long = 32, x1 - x0 - 0.2
    wave = [
        (0.1 + long * (k + q) / coils, r + lift)
        for k in range(coils)
        for q, lift in ((0.0, -0.05), (0.3, 0.0), (0.7, 0.0))
    ]
    s.turned(
        (x0, y, z), (x1, y, z), [(0.1, 0), *wave, (0.1 + long, r - 0.05), (0.1 + long, 0)], ROPE, 32
    )
    for x in (x0, x1 - 0.1):
        s.turned(
            (x, y, z),
            (x + 0.1, y, z),
            [(0, r - 0.2), (0, r + 0.12), (0.1, r + 0.12), (0.1, r - 0.2), (0, r - 0.2)],
            IRON,
            40,
        )
        for k in range(8):
            t = 2 * math.pi * k / 8
            v = (math.cos(t), math.sin(t))
            s.beam(
                (x + 0.05, y + 0.12 * v[0], z + 0.12 * v[1]),
                (x + 0.05, y + (r - 0.15) * v[0], z + (r - 0.15) * v[1]),
                0.12,
                0.07,
                IRON,
                (1, 0, 0),
            )
    s.rod((14.35, y, z), (18.7, y, z), 0.075, WORN, 14)
    s.wheel((17.78, y, z), (1, 0, 0), big, 0.16, RED, 0.13, 0.2, 8, 40)
    teeth(s, (17.7, 17.86), (y, z), big, TEETH, IRON)
    y2 = y + big + small + 0.065
    turning(s, "pinion", origin, (0, y2, z), (1, 0, 0), -whole * ratio)
    s.rod((17.7, y2, z), (17.86, y2, z), small, IRON, 20)
    teeth(s, (17.7, 17.86), (y2, z), small, SMALL, IRON, 0.5)
    s.rod((17.35, y2, z), (19.75, y2, z), 0.05, WORN, 12)
    s.wheel((19.35, y2, z), (1, 0, 0), 0.62, 0.2, RED, 0.08, 0.13, 6, 32)
    s.m.named(None)
    for x in (14.55, 18.5):  # the frames that carry the drum's axle
        s.box((x - 0.12, x + 0.12), (1.5, 5.35), (0, 0.22), OAK2)
        for way in (-1, 1):
            s.beam(
                (x, y + way * 1.35, 0.2), (x, y + way * 0.24, z - 0.12), 0.2, 0.22, OAK, (0, 1, 0)
            )
        s.box((x - 0.13, x + 0.13), (y - 0.42, y + 0.42), (z - 0.24, z - 0.06), OAK2)
        bearing(s, x, y, z)
    for x in (18.5, 19.68):
        s.box((x - 0.1, x + 0.1), (y2 - 0.13, y2 + 0.13), (0, z - 0.06), OAK)
        s.box((x - 0.14, x + 0.14), (y2 - 0.3, y2 + 0.3), (0, 0.12), OAK2)
        bearing(s, x, y2, z)
    for dx in outside.ROPES:  # the ropes that come down through the roof
        x = outside.TRACK + dx
        y1 = outside.SHEAVE[0] + outside.SHEAVE[2]
        s.rod((x, y1, z), (x, y1, HIGH), 0.028, ROPE, 8)
    s.box(
        (outside.TRACK - 0.5, outside.TRACK + 0.5), (2.05, 2.65), (HIGH - 0.05, HIGH - 0.01), DARK
    )


def bearing(s, x, y, z):
    s.box((x - 0.1, x + 0.1), (y - 0.2, y + 0.2), (z - 0.08, z + 0.02), IRON)
    s.turned(
        (x - 0.09, y, z),
        (x + 0.09, y, z),
        [(0, 0.05), (0, 0.13), (0.18, 0.13), (0.18, 0.05), (0, 0.05)],
        IRON,
        16,
    )
    for way in (-1, 1):
        s.rod((x, y + way * 0.165, z), (x, y + way * 0.165, z + 0.06), 0.022, WORN, 6)
    s.turned(
        (x, y, z + 0.12),
        (x, y, z + 0.22),
        [(0, 0.03), (0.05, 0.03), (0.05, 0.045), (0.1, 0.045), (0.1, 0)],
        BRASS,
        10,
    )


def steering(s):
    """The hand wheel on its post, with a stay on three sides, and the timber frame of the gear that
    it turned."""
    x, y = 13.0, 3.3
    s.turned(
        (x, y, 0.02),
        (x, y, 1.12),
        [
            (0, 0.17),
            (0.03, 0.17),
            (0.05, 0.06),
            (0.1, 0.045),
            (0.95, 0.045),
            (0.97, 0.1),
            (1.03, 0.1),
            (1.03, 0),
        ],
        IRON,
        16,
    )
    s.turned(
        (x, y, 1.02),
        (x, y, 1.12),
        [(0, 0), (0, 0.46), (0.07, 0.46), (0.1, 0.43), (0.1, 0)],
        WORN,
        32,
    )
    for t in (0.5, 2.6, 4.7):
        s.rod(
            (x + 0.42 * math.cos(t), y + 0.42 * math.sin(t), 0.02),
            (x + 0.05 * math.cos(t), y + 0.05 * math.sin(t), 0.92),
            0.014,
            IRON,
            6,
        )
    t = 2.2
    a = (x + 0.4 * math.cos(t), y + 0.4 * math.sin(t))
    s.rod((*a, 1.1), (*a, 1.17), 0.018, IRON, 8)
    s.turned(
        (*a, 1.16),
        (*a, 1.34),
        [(0, 0), (0, 0.022), (0.08, 0.034), (0.16, 0.026), (0.18, 0)],
        OAK,
        12,
    )
    f = s.inner((13.0, 1.75, 0), turn=0)
    for e in (-0.42, 0.42):
        for way in (-1, 1):
            f.beam((e, way * 0.42, 0.06), (e, way * 0.13, 1.3), 0.11, 0.13, OAK2, (1, 0, 0))
        f.box((e - 0.07, e + 0.07), (-0.55, 0.55), (0, 0.1), OAK2)
        f.box((e - 0.07, e + 0.07), (-0.24, 0.24), (1.28, 1.42), OAK)
        f.box((e - 0.05, e + 0.05), (-0.09, 0.09), (1.42, 1.5), IRON)
    f.rod((-0.62, 0, 1.52), (0.72, 0, 1.52), 0.03, WORN, 10)
    f.wheel((0, 0, 1.52), (1, 0, 0), 0.34, 0.07, IRON, 0.05, 0.07, 5, 24)
    teeth(f, (-0.035, 0.035), (0, 1.52), 0.34, 28, IRON)
    f.beam((0.7, 0, 1.52), (0.7, 0.24, 1.78), 0.03, 0.05, IRON, (1, 0, 0))
    f.rod((0.7, 0.24, 1.78), (0.9, 0.24, 1.78), 0.025, OAK, 10)


def desk(q):
    """A clerk's desk against a wall: `q` with y into the wall."""
    q.box((-1.05, 1.05), (-0.75, 0), (0.78, 0.82), OAK)
    q.box((-1.0, 1.0), (-0.7, 0), (0.6, 0.78), OAK2)
    for x in (-0.95, 0.95):
        for y in (-0.66, -0.05):
            q.box((x - 0.04, x + 0.04), (y - 0.04, y + 0.04), (0, 0.6), OAK2)
    for x in (-0.5, 0.5):
        q.box((x - 0.4, x + 0.4), (-0.715, -0.7), (0.63, 0.75), OAK)
        q.rod((x, -0.75, 0.69), (x, -0.7, 0.69), 0.018, BRASS, 8)
    for x in (0.2, 0.54, 0.88):  # pigeonholes with letters
        q.box((x - 0.01, x + 0.01), (-0.28, 0), (0.82, 1.42), OAK2)
    for k in range(4):
        q.box((0.2, 0.88), (-0.28, 0), (0.82 + 0.193 * k, 0.835 + 0.193 * k), OAK2)
    q.box((0.2, 0.88), (-0.02, 0), (0.82, 1.42), DARK)
    for i in range(2):
        for j in range(3):
            for k in range(3 + (i + j) % 3):
                x, z = 0.24 + 0.34 * i + 0.045 * k, 0.835 + 0.193 * j
                q.box(
                    (x, x + 0.018),
                    (-0.24, -0.04),
                    (z, z + 0.12 + 0.03 * math.sin(3 * k + j)),
                    PAPER,
                )
    for x, y, turn, n in ((-0.55, -0.4, 8, 5), (-0.1, -0.5, -12, 2), (-0.62, -0.15, 30, 3)):
        o = q.inner((x, y, 0.82), turn=turn)
        o.box((-0.15, 0.15), (-0.105, 0.105), (0, 0.006 * n), PAPER)
    lamp(q, -0.22, -0.2, 0.82)
    for x in (0.02, 0.1):
        q.turned(
            (x, -0.14, 0.82),
            (x, -0.14, 0.93),
            [(0, 0), (0, 0.028), (0.06, 0.028), (0.08, 0.012), (0.11, 0.012), (0.11, 0)],
            INK,
            10,
        )


def lamp(q, x, y, z):
    """An oil lamp of brass with a round shade of glass and a chimney."""
    q.turned(
        (x, y, z),
        (x, y, z + 0.2),
        [
            (0, 0),
            (0, 0.07),
            (0.02, 0.07),
            (0.04, 0.025),
            (0.08, 0.025),
            (0.1, 0.06),
            (0.15, 0.06),
            (0.18, 0.03),
            (0.2, 0.03),
            (0.2, 0),
        ],
        BRASS,
        16,
    )
    q.turned(
        (x, y, z + 0.2),
        (x, y, z + 0.46),
        [(0, 0), (0, 0.035), (0.05, 0.06), (0.09, 0.055), (0.14, 0.026), (0.26, 0.022), (0.26, 0)],
        GLOW,
        16,
    )


def chair(q):
    q.turned(
        (0, 0, 0.42),
        (0, 0, 0.47),
        [(0, 0), (0, 0.19), (0.03, 0.22), (0.05, 0.21), (0.05, 0)],
        OAK,
        20,
    )
    for x, y in ((-0.15, -0.14), (0.15, -0.14), (-0.14, 0.14), (0.14, 0.14)):
        q.rod((x * 1.35, y * 1.35, 0), (x, y, 0.43), 0.018, OAK2, 8)
    for y in (-0.17, 0.17):
        q.rod((-0.18, y, 0.17), (0.18, y, 0.17), 0.011, OAK2, 6)
    bow = [
        (0.24 * math.cos(t), 0.22 * math.sin(t) - 0.02)
        for t in (math.pi * (1 + k / 8) for k in range(9))
    ]
    for k, (a, b) in enumerate(zip(bow, bow[1:], strict=False)):
        q.beam((*a, 0.78), (*b, 0.78), 0.05, 0.035 + 0.08 * math.sin(math.pi * (k + 0.5) / 8), OAK)
        q.rod((a[0] * 0.8, a[1] * 0.8, 0.45), (*a, 0.78), 0.009, OAK2, 6)
    q.rod((bow[-1][0] * 0.8, bow[-1][1] * 0.8, 0.45), (*bow[-1], 0.78), 0.009, OAK2, 6)


def stove(s, x, y):
    s.box((x - 0.45, x + 0.45), (y - 0.45, y + 0.45), (0.02, 0.06), outside.SLATE)
    for t in (0.6, 2.7, 4.8):
        s.rod(
            (x + 0.22 * math.cos(t), y + 0.22 * math.sin(t), 0.06),
            (x + 0.18 * math.cos(t), y + 0.18 * math.sin(t), 0.24),
            0.02,
            IRON,
            6,
        )
    s.turned(
        (x, y, 0.22),
        (x, y, 1.12),
        [
            (0, 0),
            (0, 0.2),
            (0.06, 0.24),
            (0.16, 0.24),
            (0.18, 0.2),
            (0.34, 0.25),
            (0.52, 0.27),
            (0.68, 0.24),
            (0.72, 0.28),
            (0.76, 0.28),
            (0.8, 0.2),
            (0.86, 0.11),
            (0.9, 0.09),
            (0.9, 0),
        ],
        IRON,
        24,
    )
    s.rod((x, y, 1.1), (x, y, HIGH), 0.075, IRON, 14)
    for z in (1.9, 2.8):
        s.turned(
            (x, y, z),
            (x, y, z + 0.04),
            [(0, 0.075), (0, 0.088), (0.04, 0.088), (0.04, 0.075)],
            IRON,
            14,
        )
    s.box((x + 0.24, x + 0.28), (y - 0.1, y + 0.1), (0.62, 0.8), WORN)
    s.box((x + 0.35, x + 0.75), (y + 0.75, y + 1.05), (0.02, 0.06), IRON)


def card(q):
    """Where the card lies on the shelf, a corner of it under the mug."""
    return q.inner((-0.03, -0.235, PLANK + 0.001), turn=16)


def shelf(q):
    """A low set of shelves in the room, with what people put down there."""
    for x in (-0.87, 0.85):
        q.box((x, x + 0.03), (-0.32, 0), (0.02, PLANK - 0.035), OAK2)
    q.box((-0.9, 0.9), (-0.34, 0.01), (PLANK - 0.035, PLANK), OAK)
    for z in (0.14, 0.66):
        q.box((-0.84, 0.85), (-0.31, 0), (z - 0.03, z), OAK)
    for z in (0.3, 0.84):
        q.box((-0.84, 0.85), (-0.02, 0), (z, z + 0.12), OAK2)
    x = -0.84
    for k, (wide, high, deep) in enumerate(BOOKS):
        book(q.inner((x + wide / 2, -0.03 - deep / 2, PLANK)), wide, deep, high, COVERS[k % 4])
        x += wide + 0.003
    for k, turn in enumerate((7, -11)):  # two that lie
        o = q.inner((-0.36, -0.15, PLANK + 0.034 * k), turn=turn)
        o.box((-0.075, 0.075), (-0.105, 0.105), (0, 0.032), COVERS[(k + 1) % 4])
        o.box((-0.07, 0.078), (-0.107, 0.107), (0.004, 0.028), PAPER)
    mug(q.inner((0.035, -0.14, PLANK), turn=-35))
    tin(q.inner((0.36, -0.15, PLANK), turn=12))
    lamp(q, 0.68, -0.15, PLANK)
    q.box((-0.78, -0.3), (-0.29, -0.04), (0.66, 0.86), WORN)  # a tool box, jars, a folded blanket
    q.rod((-0.68, -0.165, 0.9), (-0.4, -0.165, 0.9), 0.011, OAK2, 8)
    for x in (-0.66, -0.42):
        q.box((x - 0.006, x + 0.006), (-0.175, -0.155), (0.86, 0.905), IRON)
    for x, high, mat in ((0.0, 0.13, GLOW), (0.11, 0.16, BRASS), (0.21, 0.12, GREEN)):
        q.turned(
            (x, -0.15, 0.66),
            (x, -0.15, 0.66 + high),
            [
                (0, 0),
                (0, 0.042),
                (high - 0.03, 0.042),
                (high - 0.02, 0.034),
                (high, 0.036),
                (high, 0),
            ],
            mat,
            14,
        )
    for k, mat in enumerate((RUGS[0], RUGS[3], RUGS[0])):
        q.box((0.38, 0.78), (-0.28, -0.03), (0.66 + 0.045 * k, 0.702 + 0.045 * k), mat)
    for k in range(4):
        ring(q, (-0.45, -0.165, 0.165 + 0.045 * k), 0.115, 0.022, ROPE, 16)
    q.box((0.1, 0.7), (-0.3, -0.03), (0.14, 0.4), BOARDS[0])
    q.box((0.3, 0.5), (-0.304, -0.3), (0.3, 0.34), DARK)


def skin(s, rings, mat):
    """A smooth closed skin round `rings`, which go upwards, each anticlockwise seen from above."""
    n, pts = len(rings[0]), [s.at(*p) for r in rings for p in r]
    faces, norm = [], [[0.0, 0.0, 0.0] for _ in pts]
    for i in range(len(rings) - 1):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            faces += [(a, b, b + n), (a, b + n, a + n)]
    for f in faces:
        w = cross(sub(pts[f[1]], pts[f[0]]), sub(pts[f[2]], pts[f[0]]))
        for c in f:
            norm[c] = [p + q for p, q in zip(norm[c], w, strict=True)]
    s.m.tris(pts, faces, mat, [unit(v) for v in norm])
    s.face(mat, *rings[-1])
    s.face(mat, *reversed(rings[0]))


def book(o, wide, deep, high, cover):
    """A book that stands, its back to the room."""
    a, b = wide / 2, deep / 2
    o.box((-a, a), (-b, -b + 0.004), (0, high), cover)
    for x in (-a, a - 0.003):
        o.box((x, x + 0.003), (-b + 0.004, b), (0, high), cover)
    o.box((-a + 0.003, a - 0.003), (-b + 0.004, b - 0.005), (0.003, high - 0.004), PAPER)


def mug(o):
    """Enamel, with a blue rim."""
    o.turned(
        (0, 0, 0),
        (0, 0, 0.085),
        [(0, 0), (0, 0.04), (0.08, 0.042), (0.08, 0.038), (0.01, 0.036), (0.01, 0)],
        ENAMEL,
        20,
    )
    o.turned(
        (0, 0, 0.079),
        (0, 0, 0.085),
        [(0, 0.038), (0, 0.0435), (0.006, 0.0435), (0.006, 0.038)],
        RIM,
        20,
    )
    bow = [
        (0.04 + 0.028 * math.sin(t), 0.043 + 0.026 * math.cos(t))
        for t in (math.pi * k / 6 for k in range(7))
    ]
    for (a, c), (b, d) in zip(bow, bow[1:], strict=False):
        o.rod((a, 0, c), (b, 0, d), 0.0045, ENAMEL, 6)


def tin(o):
    """A lunch pail with a lid and a handle of wire."""
    o.turned((0, 0, 0), (0, 0, 0.15), [(0, 0), (0, 0.075), (0.15, 0.075), (0.15, 0)], WORN, 24)
    o.turned(
        (0, 0, 0.15),
        (0, 0, 0.18),
        [(0, 0.079), (0.012, 0.079), (0.02, 0.06), (0.03, 0.012), (0.03, 0)],
        WORN,
        24,
    )
    bow = [
        (0.08 * math.cos(t), 0.12 + 0.11 * math.sin(t)) for t in (math.pi * k / 8 for k in range(9))
    ]
    for (a, c), (b, d) in zip(bow, bow[1:], strict=False):
        o.rod((a, 0, c), (b, 0, d), 0.0025, IRON, 5)


def coat(o):
    """A work coat that hangs by its collar on a hook in a post, `o` with y into the post."""
    o.rod((0, 0.01, 1.74), (0, -0.07, 1.76), 0.009, IRON, 6)
    o.rod((0, -0.07, 1.76), (0, -0.08, 1.8), 0.009, IRON, 6)
    n = 36
    rows = (
        (0.84, 0.215, 0.085),
        (0.95, 0.21, 0.085),
        (1.1, 0.195, 0.08),
        (1.25, 0.185, 0.078),
        (1.4, 0.18, 0.076),
        (1.52, 0.175, 0.072),
        (1.6, 0.155, 0.064),
        (1.665, 0.115, 0.052),
        (1.71, 0.07, 0.042),
        (1.745, 0.05, 0.036),
    )
    body = []
    for z, wide, deep in rows:
        loose = 1.0 - (z - 0.84) / 0.9  # the folds are deep at the hem and end at the collar
        body.append([])
        for k in range(n):
            t = 2 * math.pi * k / n
            fold = 0.16 * loose * math.sin(5 * t + 0.9 * z) + 0.07 * loose * math.sin(9 * t + 2 + z)
            body[-1].append(
                (wide * math.cos(t) * (1 + fold / 3), -0.1 + deep * math.sin(t) * (1 + fold), z)
            )
    skin(o, body, CLOTH)
    for way in (-1, 1):  # the sleeves, a little bent
        line = (
            (1.0, 0.25, -0.15, 0.046),
            (1.03, 0.25, -0.15, 0.05),
            (1.18, 0.245, -0.135, 0.052),
            (1.34, 0.225, -0.115, 0.056),
            (1.48, 0.19, -0.105, 0.06),
            (1.58, 0.15, -0.1, 0.055),
            (1.64, 0.11, -0.1, 0.035),
        )
        skin(
            o,
            [
                [
                    (
                        way * x + r * math.cos(t) * (1 + 0.09 * math.sin(3 * t + 21 * z)),
                        y + r * math.sin(t) * (1 + 0.09 * math.sin(3 * t + 21 * z)),
                        z,
                    )
                    for t in (2 * math.pi * k / 14 for k in range(14))
                ]
                for z, x, y, r in line
            ],
            CLOTH,
        )
    for way in (-1, 1):  # the collar, folded down
        o.beam(
            (way * 0.012, -0.146, 1.7), (way * 0.075, -0.142, 1.63), 0.01, 0.045, LINING, (1, 0, 0)
        )
    for z in (1.5, 1.36, 1.22):
        o.turned(
            (0.012, -0.17, z),
            (0.012, -0.184, z),
            [(0, 0), (0, 0.011), (0.014, 0.011), (0.014, 0)],
            DARK,
            10,
        )


def pegs(q):
    """A rail of pegs on a wall with a felt hat, a lantern and a bag: `q` with y into the wall."""
    q.box((-1.5, 1.5), (-0.025, 0), (1.86, 1.98), OAK)
    for k in range(6):
        x = -1.25 + 0.5 * k
        q.rod((x, -0.02, 1.91), (x, -0.13, 1.935), 0.012, OAK2, 8)
    brim, tip = (-0.75, -0.035, 1.87), (-0.75, -0.17, 1.84)
    q.turned(
        brim,
        tip,
        [(0, 0), (0, 0.175), (0.01, 0.178), (0.018, 0.1), (0.05, 0.097)],
        HIDE,
        28,
    )
    q.turned(brim, tip, [(0.018, 0.101), (0.05, 0.099)], DARK, 28)
    q.turned(brim, tip, [(0.05, 0.097), (0.115, 0.088), (0.135, 0.065), (0.138, 0)], HIDE, 28)
    x, y = 0.25, -0.11  # the lantern
    for way in (-1, 1):
        q.rod((x, y, 1.93), (x + way * 0.085, y, 1.8), 0.0035, IRON, 5)
        q.rod((x + way * 0.085, y, 1.8), (x + way * 0.085, y, 1.55), 0.006, IRON, 6)
    base = [(0, 0), (0, 0.085), (0.06, 0.085), (0.075, 0.05), (0.09, 0.05), (0.09, 0)]
    q.turned((x, y, 1.5), (x, y, 1.59), base, RED, 18)
    glass = [(0, 0.045), (0.06, 0.065), (0.12, 0.045)]
    q.turned((x, y, 1.59), (x, y, 1.71), glass, GLOW, 18)
    cap = [(0, 0), (0, 0.07), (0.03, 0.06), (0.05, 0.03), (0.08, 0.035), (0.09, 0)]
    q.turned((x, y, 1.71), (x, y, 1.8), cap, RED, 18)
    x = 1.25  # the bag
    for way in (-1, 1):
        q.beam((x, -0.1, 1.94), (x + way * 0.15, -0.07, 1.5), 0.03, 0.005, HIDE, (0, 1, 0))
    q.box((x - 0.19, x + 0.19), (-0.1, -0.03), (1.2, 1.5), CLOTH)
    q.box((x - 0.195, x + 0.195), (-0.108, -0.1), (1.32, 1.505), LINING)
    q.box((x - 0.02, x + 0.02), (-0.113, -0.108), (1.3, 1.36), BRASS)


def braided(q, a, b):
    """An oval rug of braids sewn round and round: `a` and `b` are half its length and width."""
    n, turns = 48, 11
    wide = b / turns
    for k in range(turns):
        mat = RUGS[(0, 1, 0, 2, 3, 2, 0, 1, 1, 3, 0)[k]]
        rims = []
        for share, z in ((0.0, RUG - 0.007), (0.3, RUG), (0.7, RUG), (1.0, RUG - 0.007)):
            r = (k + share) * wide
            rims.append(
                [
                    (
                        (a - b + r) * math.cos(t) * (1 + 0.006 * math.sin(4 * t)),
                        r * math.sin(t) * (1 + 0.008 * math.sin(3 * t + 1)),
                        z,
                    )
                    for t in (-2 * math.pi * j / n for j in range(n))
                ]
            )
        sheet(q, rims, mat)
    rim = [(x, y, 0.012) for x, y, _ in rims[-1]]
    sheet(q, [rims[-1], rim], mat)


def sheet(q, lines, mat, closed=True):
    """A smooth upper side through `lines` of points, each clockwise round the one before it."""
    n, pts, faces = len(lines[0]), [q.at(*p) for line in lines for p in line], []
    for i in range(len(lines) - 1):
        for k in range(n if closed else n - 1):
            a, b = i * n + k, i * n + (k + 1) % n
            faces += [(a, b, b + n), (a, b + n, a + n)]
    norm = [[0.0, 0.0, 0.0] for _ in pts]
    for f in faces:
        w = cross(sub(pts[f[1]], pts[f[0]]), sub(pts[f[2]], pts[f[0]]))
        for c in f:
            norm[c] = [p + v for p, v in zip(norm[c], w, strict=True)]
    q.m.tris(pts, faces, mat, [unit(v) if any(v) else (0, 0, 1) for v in norm])


def woven(q, long, wide, shift=0):
    """A flat woven rug with stripes across and a fringe at both ends."""
    a, b = long / 2, wide / 2
    bends = lambda x: 0.011 * math.sin(3.1 * x + shift) + 0.006 * math.sin(7.3 * x)  # noqa: E731
    x, k = -a, 0
    while x < a - 1e-6:
        end = min(a, x + (0.13, 0.05, 0.09, 0.05)[k % 4])
        end = a if a - end < 0.04 else end
        mat = RUGS[(0, 1, 2, 1, 3, 1, 2, 1)[(k + shift) % 8]]
        lines = []
        for u in (x, end):
            y = bends(u)
            lines.append(
                [
                    (u, y - b - 0.012, 0.012),
                    (u, y - b, RUG - 0.004),
                    (u, y - b + 0.02, RUG),
                    (u, y, RUG),
                    (u, y + b - 0.02, RUG),
                    (u, y + b, RUG - 0.004),
                    (u, y + b + 0.012, 0.012),
                ]
            )
        sheet(q, lines[::-1], mat, closed=False)
        x, k = end, k + 1
    for way in (-1, 1):
        y0 = bends(way * a)
        for j in range(round(wide / 0.035)):
            y = y0 - b + 0.02 + 0.035 * j
            lean = 0.012 * math.sin(5.3 * j + way)
            q.bar(
                [
                    (way * a, y, 0.012),
                    (way * (a + 0.06), y + lean, 0.012),
                    (way * (a + 0.06), y + lean + 0.012, 0.012),
                    (way * a, y + 0.016, 0.012),
                ],
                [
                    (way * a, y, RUG - 0.004),
                    (way * (a + 0.06), y + lean, 0.028),
                    (way * (a + 0.06), y + lean + 0.012, 0.028),
                    (way * a, y + 0.016, RUG - 0.004),
                ],
                FRINGE,
            )


def table(q):
    """A plain table with two chairs, a newspaper and gloves."""
    q.box((-0.85, 0.85), (-0.42, 0.42), (0.72, 0.76), OAK)
    q.box((-0.76, 0.76), (-0.34, 0.34), (0.62, 0.72), OAK2)
    for x in (-0.72, 0.72):
        for y in (-0.3, 0.3):
            q.box((x - 0.035, x + 0.035), (y - 0.035, y + 0.035), (0.02, 0.62), OAK2)
    o = q.inner((0.3, -0.12, 0.76), turn=-14)
    o.box((-0.19, 0.19), (-0.14, 0.14), (0, 0.006), PAPER)
    o.box((-0.19, 0.188), (-0.14, 0.136), (0.006, 0.01), HATCH)
    mug(q.inner((-0.25, 0.05, 0.76), turn=60))
    for x, y, turn in ((-0.55, -0.15, 20), (-0.5, 0.02, 65)):
        o = q.inner((x, y, 0.76), turn=turn)
        o.box((-0.045, 0.045), (-0.1, 0.03), (0, 0.022), HIDE)
        for k in range(4):
            o.box(
                (-0.044 + 0.023 * k, -0.025 + 0.023 * k),
                (0.03, 0.1 - 0.008 * abs(k - 1)),
                (0, 0.018),
                HIDE,
            )
        o.beam((0.04, -0.03, 0.01), (0.085, 0.03, 0.01), 0.02, 0.018, HIDE, (0, 0, 1))
    chair(q.inner((-0.3, -0.72, 0), turn=185))
    chair(q.inner((0.5, 0.78, 0), turn=-15))


def stores(s):
    """What lies about in such a house."""
    for x, y in ((1.0, 1.2), (1.72, 0.95)):
        staves(s, x, y)
    for k in range(5):  # a coil of rope on the floor
        ring(s, (13.0, 8.5, 0.05 + 0.055 * k), 0.42 - 0.012 * (k % 2), 0.03, ROPE, 20)
        ring(s, (13.0, 8.5, 0.05 + 0.055 * k), 0.35, 0.03, ROPE, 18)
    s.box((E1 - 0.05, E1), (6.3, 9.0), (1.55, 1.67), OAK2)  # poles and tools on the east wall
    for k, (y, long, mat) in enumerate(
        ((6.5, 2.7, OAK), (6.85, 2.9, OAK2), (7.3, 1.5, OAK), (7.75, 1.55, OAK2), (8.3, 1.3, OAK))
    ):
        x = E1 - 0.2
        s.rod((x - 0.22, y, 0.03), (E1 - 0.075, y + 0.03 * k, long * 0.985), 0.017, mat, 8)
        if k < 2:  # boat hooks
            s.rod(
                (E1 - 0.075, y + 0.03 * k, long * 0.98),
                (E1 - 0.06, y + 0.03 * k, long + 0.14),
                0.012,
                IRON,
                6,
            )
            s.rod(
                (E1 - 0.065, y + 0.03 * k, long + 0.02),
                (E1 - 0.12, y + 0.03 * k + 0.05, long + 0.08),
                0.01,
                IRON,
                6,
            )
        elif k < 4:  # shovels
            s.beam((x - 0.22, y, 0.02), (x - 0.17, y, 0.34), 0.22, 0.012, IRON, (1, 0, 0))
        else:
            s.box((x - 0.27, x - 0.17), (y - 0.2, y + 0.2), (0.02, 0.09), IRON)
    q = s.inner((16.2, 8.75, 0))  # a work bench with a vice
    q.box((-1.3, 1.3), (-0.35, 0.6), (0.82, 0.89), OAK)
    for x in (-1.15, 1.15):
        for y in (-0.27, 0.5):
            q.box((x - 0.05, x + 0.05), (y - 0.05, y + 0.05), (0, 0.82), OAK2)
    q.box((-1.15, 1.15), (-0.27, 0.5), (0.2, 0.24), OAK2)
    q.box((0.7, 0.86), (-0.42, -0.1), (0.89, 0.97), IRON)
    q.box((0.68, 0.88), (-0.42, -0.36), (0.93, 1.09), IRON)
    q.box((0.68, 0.88), (-0.31, -0.25), (0.93, 1.09), IRON)
    q.rod((0.78, -0.62, 0.99), (0.78, -0.3, 0.99), 0.016, WORN, 8)
    q.rod((0.68, -0.6, 0.99), (0.88, -0.6, 0.99), 0.008, WORN, 6)
    q.box((-0.9, -0.35), (0.05, 0.35), (0.89, 1.1), GREEN)
    for x, y in ((-0.1, 0.1), (0.05, 0.25), (0.2, 0.12)):
        q.turned(
            (x, y, 0.89),
            (x, y, 1.07),
            [(0, 0), (0, 0.05), (0.13, 0.05), (0.18, 0.012), (0.18, 0)],
            BRASS,
            12,
        )
    s.box((0.36, 0.78), (2.4, 4.3), (0.42, 0.47), OAK)  # a bench along the west wall
    for y in (2.55, 4.1):
        s.box((0.4, 0.74), (y, y + 0.05), (0, 0.42), OAK2)


def staves(s, x, y):
    prof = [
        (0, 0),
        (0, 0.24),
        (0.2, 0.285),
        (0.42, 0.3),
        (0.64, 0.285),
        (0.84, 0.24),
        (0.84, 0.215),
        (0.8, 0.215),
        (0.8, 0),
    ]
    s.turned((x, y, 0.02), (x, y, 0.86), prof, OAK2, 20)
    for z, r in ((0.08, 0.262), (0.26, 0.297), (0.6, 0.297), (0.78, 0.262)):
        s.turned(
            (x, y, 0.02 + z - 0.02),
            (x, y, 0.02 + z + 0.02),
            [(0, r - 0.02), (0, r), (0.04, r), (0.04, r - 0.02)],
            IRON,
            20,
        )


def lamps(s):
    """Lanterns on hooks under the beams."""
    for x, y in ((6.9, 4.6), (11.7, 4.6), (16.2, 7.2), (2.9, 6.9)):
        z = 2.75
        s.rod((x, y, z + 0.34), (x, y, HIGH), 0.008, IRON, 6)
        s.turned(
            (x, y, z),
            (x, y, z + 0.36),
            [(0, 0), (0, 0.1), (0.05, 0.1), (0.07, 0.06), (0.07, 0)],
            IRON,
            14,
        )
        s.turned(
            (x, y, z + 0.07),
            (x, y, z + 0.25),
            [(0, 0), (0, 0.055), (0.07, 0.08), (0.13, 0.07), (0.18, 0.05), (0.18, 0)],
            GLOW,
            14,
        )
        s.turned(
            (x, y, z + 0.25),
            (x, y, z + 0.36),
            [(0, 0), (0, 0.12), (0.02, 0.12), (0.06, 0.05), (0.11, 0.03), (0.11, 0)],
            IRON,
            14,
        )
        for t in (0.4, 2.5, 4.6):
            s.rod(
                (x + 0.09 * math.cos(t), y + 0.09 * math.sin(t), z + 0.04),
                (x + 0.1 * math.cos(t), y + 0.1 * math.sin(t), z + 0.26),
                0.006,
                IRON,
                5,
            )
