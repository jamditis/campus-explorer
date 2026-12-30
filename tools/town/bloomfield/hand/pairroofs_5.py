"""Two houses that the plan holds as one building, each with a roof of its own colour: the look's
`roofs`, one for each of its `parts` (looks/-1_1.json). Colours: the 2020 aerial."""

import json
from pathlib import Path

import houses
import looks
from shapely.geometry import Point, Polygon

ID = "s-88_292"
FILE = Path(__file__).parent.parent / "looks" / "-1_1.json"


class Pair(houses.House):
    def tiles(self, x):
        """The roof's colour is that of the nearest house along the row."""
        parts = self.row["parts"]
        k = min(range(len(parts)), key=lambda i: max(parts[i][0] - x, x - parts[i][1]))
        colour = self.look["roofs"][k]
        self.mats["roof"] = ("shingle", "roof_" + colour[1:], colour)

    def roof(self, p):
        self.tiles((p.x0 + p.x1) / 2)
        super().roof(p)

    def dormer(self, d, spec=None):
        self.tiles((d[0] + d[1]) / 2)
        super().dormer(d, spec)


def build(m, p):
    b = next((b for b in p.d["buildings"] if b["id"] == ID), None)
    if not b:
        return
    known, road = json.loads(FILE.read_text())[ID], p.shape("road")
    b = looks.shaped(b, known)
    h = Pair(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
    with m.inferred(looks.guessed(b, known).__contains__):
        h.build(p.own.detail(Polygon(b["body"][0][0])))
    if h.doorway:
        p.homes.append((ID, *h.doorway))
    p.fronts += h.fronts
