"""Pairs of houses that the plan holds as one building, each house with colours of its own: what the
look has for the pair (looks/*.json) holds, and `PAIRS` says where in the frame of the plan one
house ends and the other begins, and what each has for itself. The roofs' colours are from the
aerial of 2020. UNVERIFIED: the colours of walls and doors, but for the sage green house of
s-88_292 and the cream one of s-96_258, which somebody saw in the street."""

from pathlib import Path

import houses
import looks
from shapely.geometry import Point, Polygon

# id: (the axis along the row, where the second house begins, the first house, the second)
PAIRS = {
    "s-88_292": (0, 14.5,
                 {"roof": "#8a7666", "wall": ["siding", "#cfc3a6"], "door": "#2f4236"},
                 {"roof": "#62676a", "wall": ["siding", "#a5b197"], "door": "#5a2a28"}),
    "s-365_-187": (0, 10,
                   {"roof": "#7a675b", "wall": ["siding", "#dcdcd4"], "door": "#4a3a33"},
                   {"roof": "#8d9391", "wall": ["siding", "#b9c1bd"], "door": "#5a2a26",
                    "gable": ["shingles", "#a9b2ad"]}),
    "s-96_258": (1, 9,
                 {"roof": "#79827d", "wall": ["stucco", "#e6dcc2"], "door": "#33404a"},
                 {"roof": "#7b858e", "wall": ["siding", "#e3ddcb"], "door": "#54322b"}),
}  # fmt: skip
IDS = set(PAIRS)


class Pair(houses.House):
    def dress(self, k):
        """The colours of the house at the place `k` along the row."""
        _, edge, first, second = PAIRS[self.row["id"]]
        own = second if k > edge else first
        self.mats["roof"] = ("shingle", "roof_" + own["roof"][1:], own["roof"])
        self.mats["wall"] = looks.material(*own["wall"])
        self.mats["door"] = ("metal", "trim_" + own["door"][1:], own["door"])
        if "gable" in own:
            self.look = self.look | {"walls": {"gable": own["gable"]}}
        else:
            self.look = self.plain

    def of(self, box):
        k = 2 * PAIRS[self.row["id"]][0]
        self.dress((box[k] + box[k + 1]) / 2)

    def roof(self, p):
        self.of((p.x0, p.x1, p.y0, p.y1))
        super().roof(p)

    def walls(self, p, *more):
        self.of((p.x0, p.x1, p.y0, p.y1))
        super().walls(p, *more)

    def dormer(self, d, spec=None):
        self.of(d)
        super().dormer(d, spec)


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in (b for b in p.d["buildings"] if b["id"] in PAIRS):
        known = table[b["id"]]
        b = looks.shaped(b, known)
        h = Pair(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
        h.plain = h.look
        guess = looks.guessed(b, known)
        for own in PAIRS[b["id"]][2:]:
            guess |= {looks.material(*own[k]) for k in ("wall", "gable") if k in own}
            guess.add(("metal", "trim_" + own["door"][1:], own["door"]))
        with m.inferred(guess.__contains__):
            h.build(p.own.detail(Polygon(b["body"][0][0])))
        if h.doorway:
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
