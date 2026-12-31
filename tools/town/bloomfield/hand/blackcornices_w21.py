"""The four-storey brick building of 2020 on Bloomfield Avenue, seen by eye in October 2026: five
upright bays, the outer ones and the middle one under black cornices that lean outwards on
brackets, the two between them set back and of darker brick. The kit's block as its look says it
(looks/-2_-1.json), the wall of those two bays in the darker brick; here also the planters before
the two blank bays.
UNVERIFIED: how high and deep the cornices are, the size of the planters."""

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


def leaning(w, z0, z1):
    """A cornice whose face leans outwards, on brackets."""
    a, c, black = -0.2, w.len + 0.2, w.mats["black"]
    line = [(-0.4, z0 + 0.25), (0.12, z0 + 0.25), (0.8, z1), (-0.4, z1)]
    for (o0, h0), (o1, h1) in zip(line, line[1:] + line[:1], strict=True):
        w.m.poly([w.at(a, h0, o0), w.at(c, h0, o0), w.at(c, h1, o1), w.at(a, h1, o1)], black)
    w.m.poly([w.at(a, h, o) for o, h in line], black)
    w.m.poly([w.at(c, h, o) for o, h in line[::-1]], black)
    n = max(2, round(w.len / 1.1))
    for k in range(n + 1):
        s = 0.1 + (w.len - 0.2) * k / n
        w.slab(s - 0.07, s + 0.07, z0, z0 + 0.45, 0.32, "black")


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
    mats = {"black": looks.paint("#1f2123", "metal"),
            "green": ("grass", "SW_foliage_hedge_4d6b3c", "#4d6b3c")}  # fmt: skip
    ring, top = b["body"][0]
    ring = list(Polygon(ring).buffer(0).exterior.coords)
    if not Polygon(ring).exterior.is_ccw:
        ring = ring[::-1]
    bays = Bays(m, ring, b["low"], top, known, {}, fronts.sides.compass(known["front"]))
    row = [q for q in bays.walls if q[2] == "front" and math.dist(q[0], q[1]) > 3.0]
    row = sorted((q for q in row if not bays.back(q)), key=lambda q: q[3])
    for a, c, *_ in row:
        w = Wall(m, a, c, mats)
        leaning(w, top - 0.7, top + 0.35)
    for q in [q for q in bays.walls if q[2] == "front" and bays.back(q)]:
        w = Wall(m, q[0], q[1], mats)
        if w.len > 3:
            w.slab(0.5, w.len - 0.5, b["low"] - 0.3, b["low"] + 0.5, 0.8, "black", back=0.25)
            w.slab(0.6, w.len - 0.6, b["low"] + 0.5, b["low"] + 0.8, 0.72, "green", back=0.33)
