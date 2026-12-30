"""Houses that the plan holds as one building, each with colours of its own: what the look has for
all of them (looks/2_2.json) holds, and `ROWS` says where in the frame of the plan one house ends
and the next begins, and what each has for itself. The tones of the roofs are from the aerial of
2020. UNVERIFIED: the colours of walls and doors."""

from pathlib import Path

import houses
import looks
from shapely.geometry import Point, Polygon

# id: (the axis along the row, where each next house begins, the houses); `slope`: the colour of the
# front half of a roof that has two
ROWS = {
    "s417_372": (1, [9.5], [
        {"roof": "#6f6f73", "wall": "#e6e4dc", "door": "#2f4236"},
        {"roof": "#a3a49e", "wall": "#cdc6b0", "door": "#5a2a26"}]),
    "s374_469": (1, [10.75], [
        {"roof": "#4a5056", "wall": "#dfe0da", "door": "#5a2a26"},
        {"roof": "#9c9689", "wall": "#cdc5ab", "door": "#2f4236"}]),
    "s462_356": (0, [10.75, 22.3], [
        {"roof": "#8b928d", "wall": "#ddd6c2", "door": "#5a2a26"},
        {"roof": "#8c7a6a", "wall": "#e6e5de", "door": "#33404a"},
        {"roof": "#74787a", "slope": "#bdbeb8", "wall": "#bcc5c1", "door": "#2f4236"}]),
    "s333_478": (0, [11.25], [
        {"roof": "#c2c4c0", "wall": "#e4e2da", "door": "#5a2a26"},
        {"roof": "#5f6367", "wall": "#cbc8b8", "door": "#33404a"}]),
}  # fmt: skip
IDS = set(ROWS)


def dress(own):
    return {"roof": ("shingle", "roof_" + own["roof"][1:], own["roof"]),
            "wall": looks.material("siding", own["wall"]),
            "door": ("metal", "trim_" + own["door"][1:], own["door"])}  # fmt: skip


class Row(houses.House):
    def of(self, box):
        """The colours of the house in which the middle of `box` lies."""
        axis, edges, own = ROWS[self.row["id"]]
        k = (box[2 * axis] + box[2 * axis + 1]) / 2
        self.own = own[sum(k > e for e in edges)]
        self.mats = self.usual_mats | dress(self.own)

    def of_part(self, p):
        self.of((p.x0, p.x1, p.y0, p.y1))

    def roof(self, p):
        self.of_part(p)
        if "slope" in self.own and p in self.solids:
            front, back = p.planes()[::-1] if self.head == "n" else p.planes()
            pale = "roof_" + self.own["slope"][1:]
            self.mats["slope"] = ("shingle", pale, self.own["slope"])
            self.half = [(x, y, p.z(x, y)) for x, y in front]
        super().roof(p)
        self.half = None

    def face(self, pts, mat):
        super().face(pts, "slope" if mat == "roof" and pts == getattr(self, "half", None) else mat)

    def walls(self, p, *more):
        self.of_part(p)
        super().walls(p, *more)

    def row_on(self, p, *more):
        row = super().row_on(p, *more)
        self.of_part(p)  # `owner` may have dressed it as the neighbour
        return row

    def owner(self, *where):  # a stoop asks for the wall it stands at, then takes its colours
        p = super().owner(*where)
        self.of_part(p)
        return p

    def dormer(self, d, spec=None):
        self.of(d)
        super().dormer(d, spec)


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in (b for b in p.d["buildings"] if b["id"] in ROWS):
        known = table[b["id"]]
        b = looks.shaped(b, known)
        mats = looks.home_mats(b, known)
        h = Row(m, b, mats, p.z, lambda x, y: road.distance(Point(x, y)))
        h.usual_mats = mats
        guess = looks.guessed(b, known)
        for own in ROWS[b["id"]][2]:
            guess |= {v for k, v in dress(own).items() if k != "roof"}
        with m.inferred(guess.__contains__):
            h.build(p.own.detail(Polygon(b["body"][0][0])))
        if h.doorway:
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
