"""59 Fremont Street (about 1895), one of the college's houses: two and a half floors of pale
grey boards, one broad steep gable to the street, gables on both sides, and a porch on white
posts across the front.

Roofs and places are from the 2023 scan; the front and its porch are from the college's small
photograph and street-level imagery, October 2026, by eye. UNVERIFIED: the back, the sizes of
windows and doors.
"""

import math

import garden
from houseparts import gabled, pitch, porch, turned, win
from quad import Frame
from woodhouse import House, area, clear, door, materials, rows

ID = "1288467576"
MATS, PORCH = materials("#dddfdd", "#f3f2ea", "#5f6062", "#3a2c24")
FLOOR, EAVE, RIDGE = 41.0, 47.35, 53.05
MAIN = (1.75, 13.7, 0.1, 10.6)
WEST, EAST = (5.9, 9.4, 10.6, 11.2), (6.2, 9.9, -0.35, 0.1)
UP, DOWN = (44.75, 46.35), (41.85, 43.35)


def frame(m=None):
    return Frame(m, (221.457, -273.824), 96.02)


def footprint():
    return area(frame(), MAIN, WEST, EAST, (-0.4, 1.75, 0.3, 11.2), (13.7, 15.4, 5.0, 8.2),
                (-2.0, -0.4, 3.5, 5.1))  # fmt: skip


def plaza():
    return area(frame(), (-8.0, -1.95, 3.65, 4.95))


def building(m, ground):
    f = frame(m)
    h = House(f, MATS, 38.9, 40.7, EAVE)
    mid = (MAIN[3] - MAIN[2]) / 2
    peak = [(mid, RIDGE - 0.15)]
    wins = [win(s, 0.95, *UP) for s in (1.4, 4.0, 6.5, 9.1)]
    wins += [win(mid + k, 0.8, 48.5, 49.9) for k in (-0.52, 0.52)]
    wins += [win(s, 1.0, *DOWN) for s in (1.8, 4.3, 8.9)]
    w = h.block(MAIN, {0: wins}, tops={0: peak}, skip=(1, 2, 3))[0]
    door(w, 6.4, FLOOR)
    for s in (mid - 2.3, mid + 2.3):  # a small oval window at either side of the attic pair
        for a, b, out, mat in ((0.33, 0.47, 0.05, "case"), (0.23, 0.37, 0.055, "glass")):
            turns = [math.pi * k / 8 for k in range(16)]
            ring = [w.at(s + a * math.cos(t), 48.95 + b * math.sin(t), out) for t in turns]
            m.poly(ring, w.mats[mat])
    # the cornice at the foot of the gable, with a strip of roof on it
    f.solid(MAIN[0] - 0.5, MAIN[0], MAIN[2] - 0.45, MAIN[3] + 0.45, 47.1, 47.4, MATS["trim"], True)
    pitch(f, (MAIN[0] - 0.55, 47.4), (MAIN[0], 47.75), MAIN[2] - 0.4, MAIN[3] + 0.4, MATS["roof"],
          MATS["trim"], 0.05)  # fmt: skip
    with m.inferred():
        for wall, places in ((1, (2.2, 10.2)), (3, (1.8, 9.8)), (2, (1.8, 5.2, 8.6))):
            top = {2: peak} if wall == 2 else {}
            h.block(MAIN, {wall: rows(places, DOWN, UP)}, tops=top,
                    skip=[k for k in range(4) if k != wall])  # fmt: skip
        gables(f, h)
        h.block((13.7, 15.4, 5.0, 8.2), {2: rows((1.6,), DOWN)}, 43.7, skip=(0,))
        f.solid(13.7, 15.6, 4.8, 8.4, 43.7, 43.87, MATS["trim"], True)
    gabled(f, MAIN, 0.5, EAVE, RIDGE, MATS["roof"], MATS["trim"], "e", 0.2, 0.55)
    f.solid(8.6, 9.3, 6.3, 7.0, 51.0, 54.1, ("brick", "wall_brick_7d4c3d", "#7d4c3d"))
    posts = (0.55, 3.4, 5.2, 8.1, 10.95)
    porch(f, (-0.4, 1.75, 0.3, 11.2), FLOOR, 43.55, posts, PORCH, ground,
          (3.5, 5.1), 0.5, 0.35, 0.09)  # fmt: skip
    for a, b in zip(posts, posts[1:], strict=False):
        arch(f, a + 0.09, b - 0.09, 43.24, PORCH["white"])


def arch(f, a, b, top, mat, high=0.6, count=10):
    """A flat arch between two posts of the porch, under the beam at `top`."""
    e, mid, half = -0.27, (a + b) / 2, (b - a) / 2
    under = lambda n: top - high * (1 - math.sqrt(max(0, 1 - ((n - mid) / half) ** 2)))  # noqa: E731
    marks = [a + (b - a) * k / count for k in range(count + 1)]
    for p, q in zip(marks, marks[1:], strict=False):
        for x, way in ((e - 0.04, -1), (e + 0.04, 1)):
            f.face([(x, p, top), (x, q, top), (x, q, under(q)), (x, p, under(p))], mat,
                   (way, 0, 0))  # fmt: skip
        f.face([(e - 0.04, p, under(p)), (e - 0.04, q, under(q)), (e + 0.04, q, under(q)),
                (e + 0.04, p, under(p))], mat, (0, 0, -1))  # fmt: skip


def gables(f, h):
    """The gables on both sides, a window in each."""
    roof, trim = MATS["roof"], MATS["trim"]
    side = {0: [*rows((1.75,), UP), win(1.75, 0.8, 48.6, 49.9)]}
    # seen from the side: e runs inward from the wall
    g = turned(f, 1)  # (n, -e)
    rect = (EAST[2], 3.4, -EAST[1], -EAST[0])
    wide = EAST[1] - EAST[0]
    h.f = g
    h.block(rect, {0: [win(q.s + 0.1, q.wide, q.z0, q.z1) for q in side[0]]},
            tops={0: [(wide / 2, 51.35)]}, skip=(2,))  # fmt: skip
    gabled(g, rect, 0.4, EAVE + 1.4, 51.5, roof, trim, "e", 0.18, 0.4)
    g = turned(f, 3)  # (-n, e)
    rect = (-WEST[3], -7.4, WEST[0], WEST[1])
    h.f = g
    wide = WEST[1] - WEST[0]
    h.block(rect, side, tops={0: [(wide / 2, 51.05)]}, skip=(2,))
    gabled(g, rect, 0.4, EAVE + 1.4, 51.2, roof, trim, "e", 0.18, 0.4)
    h.f = f


def build(m, p):
    building(m, p.z)
    f = frame(m)
    clear(p, footprint().buffer(0.4))
    for n, r, high in ((10.3, 1.0, 1.9), (8.4, 0.8, 1.1), (6.6, 0.75, 1.0), (1.4, 0.8, 1.1)):
        spot = f.at(-1.3, n)
        garden.bush(m, spot, p.z(*spot), r, high)
