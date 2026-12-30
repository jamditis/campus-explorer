"""The brick parsonage at the corner of the green (the nomination's photograph of 1977): the kit's
house from
its look (looks/1_1.json), and what the kit has no word for: the white sunroom beside it, the brick
parapets of its two gable ends, the brick walk to its door, and
the Chippendale rails on the decks of the entrance porch and of the sunroom. UNVERIFIED: their measures."""  # noqa: E501

import math
from pathlib import Path

import houses
import looks

ID = "s202_185"
SIX = {"panes": [2, 2, 2, 2], "w": 2.4, "h": 1.7}
SUNROOM = {
    "front": "s", "wall": ["siding", "#ebe8df"], "trim": "#f1efe7", "door": "#f0eee6", "roof":
    "#6d7275", "dormers": [],
    "chimneys": [], "parts": [[0.0, 9.5, 0.3, 4.36, "flat", 3.4, 0]], "porches": [{"kind": "none"}],
    "windows": {"front": {"1": [[0.5, "triple", SIX]]}, "left": [], "back": {"1": [[0.5,
    "triple", SIX]]},
                "right": {"1": [[0.2, "triple", SIX], [0.5, "french"], [0.8, "triple", SIX]]}},
    "unverified": True,
}  # fmt: skip


def rails(h, runs, z, high=0.8):
    """A white rail of crossed bars along the local points of each run, on a deck at `z`."""
    trim = h.mats["trim"]
    for run in runs:
        for a, b in zip(run, run[1:], strict=False):
            n = max(1, round(math.dist(a, b) / 0.95))
            pts = [
                (a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n + 1)
            ]
            d = math.dist(a, b)
            along = [(h.u[k] * (b[0] - a[0]) + h.v[k] * (b[1] - a[1])) / d for k in (0, 1)]
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            for r in (0.08, high - 0.07):
                h.m.box(
                    h.xy(*mid),
                    along,
                    (d / 2, 0.035),
                    h.low + z + r,
                    h.low + z + r + 0.07,
                    trim,
                    bottom=True,
                )
            for p in (pts[0], pts[-1]):
                h.m.box(h.xy(*p), along, (0.07, 0.07), h.low + z, h.low + z + high + 0.08, trim)
            for p, q in zip(pts, pts[1:], strict=False):
                for lo, hi in ((0.13, high - 0.07), (high - 0.07, 0.13)):
                    bar = [
                        (*p, z + lo - 0.03),
                        (*q, z + hi - 0.03),
                        (*q, z + hi + 0.03),
                        (*p, z + lo + 0.03),
                    ]
                    h.face(bar, "trim")
                    h.face(bar[::-1], "trim")


THICK, OVER = 0.36, houses.OVER


def inside_parapets(h, p):
    """The roof ends behind the brick parapets, its gable walls stay where they are."""
    if p is h.parts[0]:
        p.y0, p.y1 = p.y0 + p.over["s"] + THICK, p.y1 - p.over["n"] - THICK
        p.over |= {"s": -THICK, "n": -THICK}
    houses.House.roof(h, p)


def parapet(h, p, y0, y1):
    """A brick wall that stands over the slopes of a roof with its ridge along y, from y0 to
    y1, in the plane
    of the walls below; a pier on each corner."""
    a0, a1, mid, up = p.x0 + OVER, p.x1 - OVER, (p.x0 + p.x1) / 2, 0.38
    foot = p.z(a0, y0)
    line = [(a0, foot), (mid, p.top()), (a1, foot)]
    for (a, za), (b, zb) in zip(line, line[1:], strict=False):
        for y, turn in ((y0, 1), (y1, -1)):
            h.face(
                [(a, y, za - 0.3), (b, y, zb - 0.3), (b, y, zb + up), (a, y, za + up)][::turn],
                "wall",
            )
        c, d = y0 - 0.04, y1 + 0.04
        h.face([(a, c, za + up), (b, c, zb + up), (b, d, zb + up), (a, d, za + up)], "trim")
    for a in (a0 + 0.27, a1 - 0.27):
        h.m.box(
            h.xy(a, (y0 + y1) / 2),
            h.u,
            (0.28, (y1 - y0) / 2 + 0.01),
            h.low + foot - 0.3,
            h.low + foot + 1.0,
            h.mats["wall"],
            bottom=True,
        )


def fan(h, x, y, z, r):
    """The white panel in the round head of a window, on the wall at `x` that looks along -x."""
    line = [
        (x, y - r * math.cos(math.pi * k / 10), z + r * math.sin(math.pi * k / 10))
        for k in range(11)
    ]
    h.face(line, "trim")


def build(m, p):
    from hand_brickwalks_2 import walk

    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    h = houses.House(m, b, looks.home_mats(b, looks.table(Path(__file__).parent.parent)[ID]), p.z)
    main = h.parts[0]
    h.roof = lambda q: inside_parapets(h, q)
    h.build(2)
    if h.doorway:  # the walk to its door, as for the kit's houses
        p.homes.append((ID, *h.doorway))
    p.fronts += h.fronts
    with m.inferred():
        walk(m, p, h, 1.3)
    raw = {
        k: v
        for k, v in b.items()
        if k not in ("says", "usual", "given", "bay", "storeys", "chimneys")
    }
    room = looks.shaped(raw, SUNROOM, 1933)
    with m.inferred():  # how large they are
        houses.House(m, room, looks.home_mats(room, SUNROOM), p.z).build(2)
        south, north = main.y0 - THICK, main.y1 + THICK  # the planes of the two gable walls
        parapet(h, main, south - 0.01, south + THICK)
        parapet(h, main, north - THICK, north + 0.01)
        x = main.x0
        rails(h, [[(x + 0.3, 8.1), (x - 1.35, 8.1), (x - 1.35, 10.9), (x + 0.3, 10.9)]], 3.37)
        rails(h, [[(0.2, 3.9), (0.2, 0.5), (9.3, 0.5), (9.3, 3.9)]], 3.42)
        wall = main.side("w")[0][0]
        for y, z, r in ((12.7, 2.36, 0.57), (6.3, 2.36, 0.57), (9.5, 4.87, 0.52)):
            fan(h, wall - 0.05, y, z, r)
