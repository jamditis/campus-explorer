"""The repair shop of the petrol station: one building of two blocks at two heights, as the lot
before it falls towards the pumps (scan of 2023). The kit's houses from one look (looks/3_0.json),
each block with its floor on the ground before its doors, so that no door hangs over the lot."""

from pathlib import Path

import houses
import looks
from shapely.geometry import Point, Polygon

ID = "1289150701"
CUT, FAR = 12.5, 28.5  # where the higher block ends, and the lower one, along y of the plan's frame
FLOORS = {"high": 0.12, "low": -0.55}


def rows(b, known):
    for name, lo, hi in (("high", 0.0, CUT), ("low", CUT, FAR)):
        inside = lambda y, lo=lo, hi=hi: lo <= y < hi  # noqa: E731
        front = [[round((hi - FAR * (1 - at)) / (hi - lo), 3), kind, *more]
                 for at, kind, *more in known["windows"]["front"]["1"]
                 if inside(FAR * (1 - at))]  # fmt: skip
        blank, sides = {"1": [], "attic": []}, known["windows"]
        said = known | {
            "parts": [r for r in known["parts"] if inside(r[2])],
            "chimneys": [r for r in known["chimneys"] if inside(r[1])],
            "base_high": FLOORS[name],
            "windows": {"front": {"1": front}, "back": sides["back"],
                        "left": sides["left"] if name == "low" else blank,
                        "right": sides["right"] if name == "high" else blank},
        }  # fmt: skip
        yield looks.shaped(b | {"parts": said["parts"]}, said, 1965), said


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    road = p.shape("road")
    near = lambda x, y: road.distance(Point(x, y))  # noqa: E731
    for row, said in rows(b, looks.table(Path(__file__).parent.parent)[ID]):
        h = houses.House(m, row, looks.home_mats(row, said), p.z, near)
        with m.inferred(looks.guessed(row, said).__contains__):
            h.build(p.own.detail(Polygon(b["body"][0][0])))
        if h.doorway:
            p.homes.append((ID, *h.doorway))
        p.fronts += h.fronts
