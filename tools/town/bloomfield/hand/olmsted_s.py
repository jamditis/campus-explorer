"""The Olmsted House of 1875 with the balcony rail on its porch roof, which the NJDEP survey saw in
2018 and a look cannot say. The house itself is the one of its look (looks/2_2.json). UNVERIFIED:
the form of the rail, its height, its posts and bars."""

import math
from pathlib import Path

import houses
import looks
from facade import Wall
from shapely.geometry import Polygon

ID = "s393_372"
HIGH, HALF = 0.92, 0.07  # the rail over the porch roof; half the width of its posts


def rail(home, roof):
    """A rail with square posts along the three open edges of the flat roof of a porch."""
    m, trim = home.m, home.mats["trim"]
    z = home.low + roof.low
    x0, x1, y0, y1 = roof.x0 + 0.2, roof.x1 - 0.2, roof.y0 + 0.2, roof.y1 - 0.2
    x0, x1, y0, y1 = {
        "s": (x0, x1, y0, roof.y1),
        "n": (x0, x1, roof.y0, y1),
        "e": (roof.x0, x1, y0, y1),
        "w": (x0, roof.x1, y0, y1),
    }[home.head]
    line = {
        "s": ((x0, y0), (x1, y0)),
        "e": ((x1, y0), (x1, y1)),
        "n": ((x1, y1), (x0, y1)),
        "w": ((x0, y1), (x0, y0)),
    }
    wall = {"s": "n", "n": "s", "e": "w", "w": "e"}[home.head]
    posts = set()
    for s in (k for k in houses.SIDES if k != wall):
        (ax, ay), (bx, by) = line[s]
        length = math.dist((ax, ay), (bx, by))
        n = max(1, round(length / 2.1))
        spots = [(ax + (bx - ax) * k / n, ay + (by - ay) * k / n) for k in range(n + 1)]
        posts |= {(round(x, 3), round(y, 3)) for x, y in spots}
        along = home.u if s in "sn" else home.v
        mid = home.xy((ax + bx) / 2, (ay + by) / 2)
        for low, high, half in ((0.1, 0.17, 0.03), (0.8, 0.88, 0.045)):
            m.box(mid, along, (length / 2, half), z + low, z + high, trim, bottom=True)
        w = Wall(m, home.xy(ax, ay), home.xy(bx, by), home.mats)
        bars = round(length / 0.18)
        for t in (length * (j + 0.5) / bars for j in range(bars)):
            for out in (0.012, -0.012):  # a flat bar seen from both sides
                r = [
                    w.at(t - 0.02, z + 0.17, out),
                    w.at(t + 0.02, z + 0.17, out),
                    w.at(t + 0.02, z + 0.8, out),
                    w.at(t - 0.02, z + 0.8, out),
                ]
                m.poly(r if out > 0 else r[::-1], trim)
    for q in posts:
        m.box(home.xy(*q), home.u, (HALF, HALF), z, z + HIGH, trim)
        m.box(
            home.xy(*q),
            home.u,
            (HALF + 0.03, HALF + 0.03),
            z + HIGH,
            z + HIGH + 0.05,
            trim,
            bottom=True,
        )


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)  # shaped by its look
    known = looks.table(Path(__file__).parents[1])[ID]
    home = houses.House(m, b, looks.home_mats(b, known), p.z)
    with m.inferred(looks.guessed(b, known).__contains__):
        home.build(p.own.detail(Polygon(b["body"][0][0])))
    with m.inferred():
        rail(home, home.parts[-1])  # the porch of the look comes last
    if home.doorway:
        p.homes.append((ID, *home.doorway))
    p.fronts += home.fronts
