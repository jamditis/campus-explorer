"""74 Oakland Avenue (about 1915), one of the college's houses: cream stucco with green
trim, a broad steep gable to
the street, and behind and under it one long roof that comes down over a deep porch on brick piers.

Roofs and places are from the 2023 scan; the front from the college's small photograph (it shows
piers, steps, windows) and street-level imagery, October 2026, by eye. UNVERIFIED: the other sides.
"""

import garden
from houseparts import balustrade, clad, peaked, pitch, stairs, win
from looks import material
from quad import Frame
from woodhouse import House, area, clear, door, materials, rows

ID = "1288467582"
BRICK = ("brick", "wall_brick_7a3a30", "#7a3a30")
MATS, PORCH = materials("#e6dcc2", "#5e7a5f", "#857869", "#6b231d", base=BRICK)
MATS["wall"] = material("stucco", "#e6dcc2")
PORCH["floor"] = BRICK
FLOOR = 40.7
E0, E1, N0, N1 = 2.35, 14.6, 0.25, 10.8  # e from the street to the west, n to the south
RIDGE, EAVE = (7.4, 50.6), (-0.1, 43.35)
SHED = (10.3, 47.85), (E1 + 0.35, 46.65)
UP, DOWN = (45.35, 46.85), (41.6, 43.1)


def frame(m=None):
    return Frame(m, (277.29, -195.39), 174.41)


def footprint():
    return area(frame(), (0.15, E1, N0, N1), (-1.5, 0.2, 5.9, 8.3), (E1, 15.4, 1.0, 6.0))


def plaza():
    return area(frame(), (-8.0, -1.45, 6.3, 7.9))


def height(e):
    (r, z), (e0, z0) = RIDGE, EAVE
    if e <= r:
        return z0 + (z - z0) * (e - e0) / (r - e0)
    if e <= SHED[0][0]:
        return z + (SHED[0][1] - z) * (e - r) / (SHED[0][0] - r)
    return SHED[0][1] + (SHED[1][1] - SHED[0][1]) * (e - SHED[0][0]) / (SHED[1][0] - SHED[0][0])


def building(m, ground):
    f = frame(m)
    h = House(f, MATS, 38.8, 40.4, 43.3)
    s = lambda n: N1 - n  # noqa: E731
    w = h.block((E0, E1, N0, N1), {0: [win(s(n), 1.5, 41.5, 43.0, pair=True) for n in (3.2, 9.3)]},
                skip=(1, 2, 3))[0]  # fmt: skip
    door(w, s(7.05), FLOOR)
    pairs = [win(q, 1.75, 45.2, 46.75, pair=True) for q in (2.05, 5.55)]
    peaked(f, 1.2, 7.4, (2.6, 10.2), (44.4, 46.55, 50.5), MATS,
           [*pairs, win(3.8, 0.6, 48.1, 49.15)], out=0.5, over=0.55)  # fmt: skip
    roof, trim = MATS["roof"], MATS["trim"]
    for low, high in ((EAVE, RIDGE), (SHED[0], RIDGE), (SHED[1], SHED[0])):
        pitch(f, low, high, N0 - 0.45, N1 + 0.45, roof, trim)
    with m.inferred():
        sides(h)
        f.solid(E1, 15.35, 1.0, 6.0, 39.0, 43.3, MATS["wall"])
        f.solid(E1, 15.5, 0.85, 6.15, 43.3, 43.45, trim, True)
    for n, way in ((N0, -1), (N1, 1)):  # the ends of the porch under the roof
        ends = [(0.1, n, 43.3), (E0, n, 43.3), (E0, n, height(E0) - 0.1),
                (0.1, n, height(0.1) - 0.1)]  # fmt: skip
        f.face(ends, MATS["wall"], (0, way, 0))
        f.face(ends, MATS["wall"], (0, -way, 0))
    under(f, ground)


def sides(h):
    n = lambda e: height(e) - 0.15  # noqa: E731
    marks = [E0, RIDGE[0], SHED[0][0], E1]
    low = n(E0)
    base = [(h.low, h.sill, "base"), (h.sill, low, "wall")]
    wins = [*rows((3.2, 8.6), DOWN, UP), win(5.05, 0.9, 48.0, 49.3)]
    clad(h.f, (E0, N0), (E1, N0), MATS, base, wins, [(e - E0, n(e)) for e in marks[::-1]])
    wins = [*rows((3.6, 9.0), DOWN, UP), win(7.2, 0.9, 48.0, 49.3)]
    clad(h.f, (E1, N1), (E0, N1), MATS, base, wins, [(E1 - e, n(e)) for e in marks])
    h.boards((E1, N0), (E1, N1), [*rows((8.0,), DOWN), *rows((2.0, 5.2, 8.6), UP)], n(E1))


def under(f, ground):
    """The deep porch under the roof: brick piers, white rails, broad steps between brick cheeks."""
    e, white, low = 0.35, MATS["trim"], 38.9
    f.solid(0.15, E0, N0, N1, FLOOR - 0.15, FLOOR, PORCH["floor"], True)
    f.solid(0.25, E0, N0 + 0.05, N1 - 0.05, low, FLOOR - 0.15, BRICK)
    f.solid(e - 0.12, e + 0.2, N0, N1, 42.9, 43.35, white, True)
    piers = (0.55, 2.4, 5.65, 8.55, 10.5)
    for n in piers:
        f.solid(e - 0.2, e + 0.26, n - 0.25, n + 0.25, low, 42.9, BRICK)
    for a, b in zip(piers, piers[1:], strict=False):
        if a != 5.65:
            balustrade(f, (e, a + 0.25), (e, b - 0.25), FLOOR, FLOOR, white, white)
    for n in (N0 + 0.1, N1 - 0.1):
        balustrade(f, (e + 0.25, n), (E0, n), FLOOR, FLOOR, white, white)
        f.solid(e, E0, n - 0.08, n + 0.08, 42.95, 43.35, white, True)
    f.face([(e, N0, 43.34), (E0, N0, 43.34), (E0, N1, 43.34), (e, N1, 43.34)], white, (0, 0, -1))
    stairs(f, (0.15, 6.0, 8.2), FLOOR, ground, PORCH, rails=False)
    for n in (5.8, 8.4):
        f.solid(-1.35, 0.2, n - 0.2, n + 0.2, low, 40.45, BRICK)
        f.solid(-1.4, 0.2, n - 0.25, n + 0.25, 40.45, 40.55, PORCH["floor"], True)


def build(m, p):
    building(m, p.z)
    f = frame(m)
    clear(p, footprint().buffer(0.4))
    for n, r, high in ((9.7, 0.9, 1.35), (4.6, 1.0, 1.5), (2.8, 0.9, 1.2), (1.2, 0.8, 1.1)):
        spot = f.at(-0.95, n)
        garden.bush(m, spot, p.z(*spot), r, high)
