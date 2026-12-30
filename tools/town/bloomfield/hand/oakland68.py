"""68 Oakland Avenue (about 1900), one of the college's houses: white under a steep dark roof with
small arched dormers, bracketed eaves, and a porch on slim columns with brick steps.

Roofs and places are from the 2023 scan; the front was seen in street-level imagery, October 2026,
by eye. UNVERIFIED: the back and the sides, the sizes of windows and doors, the porch's south end.
"""

import garden
from houseparts import clad, gabled, hipped, pitch, porch, turned, win
from quad import Frame
from woodhouse import House, area, clear, door, materials, rows

ID = "1288467581"
BRICK = ("brick", "wall_brick_7d4c3d", "#7d4c3d")
MATS, PORCH = materials("#f0efe8", "#eee6d0", "#454548", "#3b2a20", base=BRICK)
PORCH["step"] = BRICK
FLOOR, EAVE = 40.95, 47.35
MAIN, WING, CROSS = (2.1, 10.9, 0.7, 8.2), (8.0, 15.7, 4.9, 11.2), (5.9, 10.9, 6.0, 11.2)
BACK, SIDE = (10.9, 16.3, 0.9, 4.9), (15.7, 17.6, 5.0, 11.0)
DOWN, UP = (41.75, 43.25), (44.75, 46.25)


def frame(m=None):
    return Frame(m, (274.48, -218.75), 172.76)


def footprint():
    porches = (0.2, 2.1, 3.3, 11.3), (2.1, 5.9, 8.2, 11.3), (-1.4, 0.2, 4.4, 6.2)
    return area(frame(), MAIN, WING, CROSS, BACK, SIDE, *porches)


def plaza():
    return area(frame(), (-7.5, -1.35, 4.55, 6.05))


def dormers(f):
    """Small dormers with arched heads: two to the street, one to the side."""
    for g, front, mid in ((f, 2.5, 2.9), (f, 2.5, 6.0), (turned(f, 1), 1.1, -6.5)):
        a, b, z0, z1 = mid - 0.55, mid + 0.55, 47.8, 49.25
        clad(g, (front, b), (front, a), MATS, [(z0, z1, "wall")],
             [win(0.55, 0.62, 48.3, 49.0, rise=0.3)])  # fmt: skip
        for p, q in (((front + 2.2, b), (front, b)), ((front, a), (front + 2.2, a))):
            clad(g, p, q, MATS, [(z0, z1, "wall")])
        arc = [(mid - 0.72, z1 - 0.06), (mid - 0.6, z1 + 0.22), (mid - 0.32, z1 + 0.42),
               (mid, z1 + 0.5), (mid + 0.32, z1 + 0.42), (mid + 0.6, z1 + 0.22),
               (mid + 0.72, z1 - 0.06)]  # fmt: skip
        e0, e1 = front - 0.18, front + 3.0
        for (n0, h0), (n1, h1) in zip(arc, arc[1:], strict=False):
            g.face([(e0, n0, h0), (e0, n1, h1), (e1, n1, h1), (e1, n0, h0)], MATS["roof"])
        g.face([(front + 0.01, n, h) for n, h in arc], MATS["case"], (-1, 0, 0))


def building(m, ground):
    f = frame(m)
    h = House(f, MATS, 39.0, 40.6, EAVE)
    wins = [win(s, 0.95, *UP) for s in (1.6, 3.8, 6.0)] + [win(s, 1.05, *DOWN) for s in (1.5, 5.7)]
    w = h.block(MAIN, {0: wins}, skip=(1, 2, 3))[0]
    door(w, 2.95, FLOOR)
    dormers(f)
    roof, trim = MATS["roof"], MATS["trim"]
    hipped(f, MAIN, 0.55, EAVE, 51.35, roof, trim, 0.2)
    for k in range(9):  # brackets under the eaves
        n = MAIN[2] + 0.15 + k * 0.9
        f.solid(MAIN[0] - 0.42, MAIN[0], n - 0.06, n + 0.06, EAVE - 0.5, EAVE - 0.2, trim, True)
    with m.inferred():
        h.block(MAIN, {1: rows((1.8, 4.4, 7.0), DOWN, UP), 2: rows((1.4,), UP)}, skip=(0, 3))
        h.boards((2.1 + 3.8, 8.2), (2.1, 8.2), rows((1.9,), DOWN, UP))
        top = {3: [(2.5, 49.9)]}
        h.block(CROSS, {0: rows((1.5,), UP), 3: rows((1.3, 3.6), DOWN, UP)}, tops=top, skip=(1, 2))
        side = {1: rows((3.6, 6.2), UP), 2: rows((1.6, 4.6), UP), 3: rows((4.6, 6.6), DOWN, UP)}
        h.block(WING, side, tops={2: [(3.15, 49.85)]}, skip=(0,))
        h.block(BACK, {2: rows((1.2, 2.8), DOWN)}, 43.85, skip=(0,))
        h.block(SIDE, {2: rows((1.6, 4.4), DOWN)}, 44.2, skip=(0,))
    gabled(f, (8.4, WING[1], *WING[2:]), 0.4, EAVE, 49.95, roof, trim, "e", 0.18, 0.35)
    gabled(f, CROSS, 0.4, EAVE, 50.0, roof, trim, "n", 0.18, 0.35)
    f.solid(BACK[0], BACK[1] + 0.2, BACK[2] - 0.2, BACK[3], 43.85, 44.05, trim, True)
    pitch(
        f, (SIDE[1] + 0.25, 44.15), (SIDE[0], 44.7), SIDE[2] - 0.2, SIDE[3] + 0.2, roof, trim, 0.15
    )
    f.solid(6.0, 6.8, 3.0, 3.7, 50.3, 53.3, BRICK)
    posts = {"columns": True}
    porch(f, (0.2, 2.1, 3.3, 11.3), FLOOR, 43.75, (3.55, 4.45, 6.15, 8.6, 11.05), PORCH, ground,
          (4.5, 6.1), 0.55, 0.35, 0.075, ends=(True, False), skirt="", **posts)  # fmt: skip
    porch(turned(f, 3), (-11.3, -8.2, 2.1, 5.9), FLOOR, 43.75, (3.4, 5.65), PORCH, ground, None,
          0.55, 0.35, 0.075, ends=(False, True), skirt="", **posts)  # fmt: skip


def build(m, p):
    building(m, p.z)
    f = frame(m)
    clear(p, footprint().buffer(0.4))
    for n, r in ((7.2, 0.6), (8.6, 0.65), (10.1, 0.6), (3.5, 0.55), (1.8, 0.7)):
        spot = f.at(-0.6 if n > 3.2 else 1.3, n)
        garden.bush(m, spot, p.z(*spot), r, r * 1.4)
