"""The four-storey brick building of 2020 on Bloomfield Avenue, seen by eye in October 2026: five
upright bays, the outer ones and the middle one under deep black box cornices, the two between them
set back and of darker brick. The kit's block as its look says it (looks/-2_-1.json), the wall of
those two bays in the darker brick; here also the long planter before the middle. UNVERIFIED: how
high and deep the cornices are, the planter's place and size."""

import math
from pathlib import Path

import build as kit
import fronts
import looks
from facade import Wall
from shapely.geometry import Polygon

ID = "1238417711"
DARK = ("brick", "#54362d")


class Bays(fronts.Block):
    """A block whose front stands back between its bays."""

    def back(self, wall):
        most = max(w[5] for w in self.walls if w[2] == "front")
        return wall[2] == "front" and wall[5] < most - 0.4

    def piece(self, w, wall, *rest):
        mats = self.mats
        if self.back(wall):
            self.mats = w.mats = mats | {"wall": looks.material(*DARK)}
        super().piece(w, wall, *rest)
        self.mats = mats


def build(m, p):
    all_ = {b["id"]: b for b in p.d["buildings"]}
    b, known = all_[ID], looks.table(Path(__file__).parents[1])[ID]
    b = b | {"look": looks.of(b, known)}
    ground = Polygon(b["body"][0][0]).buffer(0)
    near = [(Polygon(q["body"][0][0]).buffer(0), q["body"][0][1])
            for k, q in all_.items() if k != ID]  # fmt: skip
    near = [q for q in near if q[0].distance(ground) < 2]
    plain, fronts.Block = fronts.Block, Bays
    try:
        kit.block(m, p, b, known, b["look"], near, p.shape("road"), 2)
    finally:
        fronts.Block = plain
    mats = {"black": looks.paint("#1f2123", "metal"), "green": ("grass", "hedge_4d6b3c", "#4d6b3c")}
    ring, top = b["body"][0]
    ring = list(Polygon(ring).buffer(0).exterior.coords)
    if not Polygon(ring).exterior.is_ccw:
        ring = ring[::-1]
    bays = Bays(m, ring, b["low"], top, known, {}, fronts.sides.compass(known["front"]))
    row = [q for q in bays.walls if q[2] == "front" and math.dist(q[0], q[1]) > 3.0]
    row = sorted((q for q in row if not bays.back(q)), key=lambda q: q[3])
    for a, c, *_ in row:
        w = Wall(m, a, c, mats)
        w.slab(-0.25, w.len + 0.25, top - 0.55, top + 0.35, 0.75, "black", back=-0.5)
    a, c, *_ = row[len(row) // 2]
    w = Wall(m, a, c, mats)
    w.slab(0.5, w.len - 0.5, b["low"] - 0.3, b["low"] + 0.5, 1.0, "black", back=0.45)
    w.slab(0.6, w.len - 0.6, b["low"] + 0.5, b["low"] + 0.8, 0.92, "green", back=0.53)
