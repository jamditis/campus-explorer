"""Two houses in one outline whose flat roofs have not the same colour (aerial of 2020), nor their
doors (seen in the street, view of 2024): the kit's houses from their look (looks/-4_-4.json),
which has one colour for all."""

from pathlib import Path

import houses
import looks
from shapely.geometry import Polygon

ID = "s-549_-553"
EDGE = 7.8  # where the second house begins, along y of the plan's frame
SECOND = {"roof": ("shingle", "roof_d9d9d2", "#d9d9d2"),
          "door": ("metal", "trim_f1f0ea", "#f1f0ea")}  # fmt: skip


class Two(houses.House):
    def dress(self, y):
        self.mats = self.usual_mats | (SECOND if y > EDGE else {})

    def roof(self, p):
        self.dress((p.y0 + p.y1) / 2)
        super().roof(p)

    def walls(self, p, *more):
        self.dress((p.y0 + p.y1) / 2)
        super().walls(p, *more)

    def tower(self, q):
        lo, hi = self.extent[self.head]  # the front looks along x: t is y or -y
        self.dress(self.sign(self.head) * (lo + (hi - lo) * q["at"]))
        self.mats = looks.recolored(self.mats, q.get("colors", {}))  # the roofs of both are grey
        super().tower(q)


def build(m, p):
    b = next((b for b in p.d["buildings"] if b["id"] == ID), None)
    if not b:
        return
    known = looks.table(Path(__file__).parent.parent)[ID]
    h = Two(m, b, looks.home_mats(b, known), p.z)
    h.usual_mats = h.mats
    guess = looks.guessed(b, known)
    with m.inferred(guess.__contains__):
        h.build(p.own.detail(Polygon(b["body"][0][0])))
    if h.doorway:  # the walk to its door, as for the kit's houses
        p.homes.append((ID, *h.doorway))
    p.fronts += h.fronts
