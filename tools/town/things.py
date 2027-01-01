"""Things that somebody left on a bench: each drawn in a frame (shaped.Shaped) whose 0 lies under
it, z up. And what rooms.py asks of a bench outdoors (`open`)."""

import math

import looks
from shaped import Shaped

PAPER, INK = looks.paint("#dcd8cc"), looks.paint("#6f6d68")
KRAFT, SLEEVE = looks.paint("#b08a5c"), looks.paint("#8a6a45")
CUP, LID = looks.paint("#eceae2"), looks.paint("#3b3a38")
WOOD = looks.paint("#7a5a3a", "wood")


def bench(key, at, look, ground, top, draw, card):
    """What rooms.py asks of a room, for a bench: `at` its middle, `look` where a sitter looks
    (radians), `ground` the height of its foot and `top` of its seat. `draw(q)` lays things on it
    and `card(q)` says where a card lies: `q` has x along the bench, to the right for who stands
    before it, y to its back and 0 on the seat."""
    c, s = math.cos(look), math.sin(look)

    def frame(m):
        return Shaped(m, (*at, top), (-s, c, 0), (-c, -s, 0))

    q = frame(None)
    return {
        "door": (*at, ground),
        "floor": top,
        "ceiling": top + 1,
        "ring": [
            q.at(x, y, 0)[:2] for x, y in ((-0.9, -0.3), (0.9, -0.3), (0.9, 0.3), (-0.9, 0.3))
        ],
        "open": True,
        "stand": q.at(0, -0.9, 0)[:2],
        "card": card(q),
        "draw": lambda m: draw(frame(m)),
    }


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
