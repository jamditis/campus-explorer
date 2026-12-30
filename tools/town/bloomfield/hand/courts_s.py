"""The north block of the garden apartments of 1946, whose wings stand round a court: the kit's
house from its look (looks/3_2.json), and besides the entrances in the wall of its north wing,
which the
other wings hide from the look's sides. Where they are: the paved pads at that wall in the aerial of
2020. UNVERIFIED: the form of the doors and of the hoods."""

from pathlib import Path

import houses
import looks
import porches
import sides
from shapely.geometry import Point, Polygon

# id: [(number of the wing in the look's parts, its side in the plan's frame, metres along it)]
DOORS = {
    "1285862682": [(1, "s", 16.0), (1, "s", 31.9)],
}
IDS = set(DOORS)
STOOP = {"kind": "stoop", "hood": True, "roof": "gable", "wide": 1.9, "deep": 1.2}


class Court(houses.House):
    only = None  # the wing at whose wall a stoop is being made

    def owner(self, s, t, floor):
        return self.only or super().owner(s, t, floor)

    def hidden(self, p, s, t, half):
        """Whether another wing covers the wall there."""
        d = self.wall_line(p, s) + sum(porches.OUT[s]) * 0.15
        for k in (t - half, t, t + half):
            x, y = (self.sign(s) * k, d) if s in "sn" else (d, self.sign(s) * k)
            for q in self.solids:
                (x0, y0), (x1, y1) = q.side("s")[0], q.side("n")[0]
                if q is not p and x0 < x < x1 and y0 < y < y1:
                    return True
        return False

    def row_on(self, p, s, name, floor, t0, length):
        row = super().row_on(p, s, name, floor, t0, length)
        if name != "front":
            row = [
                r for r in row if not self.hidden(p, s, t0 + r[0], sides.size(*r[1:])[0] / 2 + 0.2)
            ]
        for wing, side, at in DOORS[self.row["id"]]:
            t = self.sign(s) * at - t0
            if self.parts[wing] is p and side == s and 0 < t < length:
                row = [r for r in row if abs(r[0] - t) > 0.75 + sides.size(*r[1:])[0] / 2]
                row.append((t, "door", {"light": 0.5}) if floor == 1 else (t, "small", {}))
        return sorted(row, key=lambda r: r[0])

    def build(self, detail=2):
        super().build(detail)
        for wing, s, at in DOORS[self.row["id"]]:
            self.only = self.parts[wing]
            lo, hi = self.extent[s]
            porches.stoop(self, STOOP | {"at": (self.sign(s) * at - lo) / (hi - lo)}, s)
            self.only = None


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in (b for b in p.d["buildings"] if b["id"] in DOORS):
        known = table[b["id"]]
        b = looks.shaped(b, known)
        h = Court(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(p.own.detail(Polygon(b["body"][0][0])))
        if h.doorway:
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
