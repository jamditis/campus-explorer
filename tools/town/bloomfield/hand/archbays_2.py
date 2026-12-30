"""The brick works on Bloomfield Avenue of which the Glen Ridge nomination (1978-80, entry 310) says
that the main block has recessed, segmentally arched window bays. The walls are the kit's, as the
look says them (looks/-3_0.json); here stand the piers and the band round the bays, and the low
arches of the windows. UNVERIFIED: how many bays, their width and the depth of the recess."""

import math
from pathlib import Path

import build as kit
import houses
import looks
import sides
from facade import Wall
from shapely.geometry import Point

ID = "s-395_145"
OUT, BAND, RISE = 0.2, 0.8, 0.26  # the piers before the wall, the band under the eaves, the arch


def arch(w, s, half, top):
    """The brick that closes a straight-headed hole to a low arch, and the arch's ring."""
    r = (half * half + RISE * RISE) / (2 * RISE)
    line = [(s - half + half * k / 4, top - r + math.sqrt(r * r - (half * (k / 4 - 1)) ** 2))
            for k in range(9)]  # fmt: skip
    for (a, za), (b, zb) in zip(line, line[1:], strict=False):
        w.m.poly([w.at(a, za, 0.01), w.at(b, zb, 0.01), w.at(b, top + 0.01, 0.01),
                  w.at(a, top + 0.01, 0.01)], w.mats["wall"])  # fmt: skip
        w.m.poly([w.at(a, za, 0.03), w.at(b, zb, 0.03), w.at(b, zb + 0.24, 0.03),
                  w.at(a, za + 0.24, 0.03)], w.mats["head"])  # fmt: skip


class Works(houses.House):
    def is_porch(self, p, main):
        """None here: the kit takes the low link to the annex for one, and a look without porches
        would then lose it."""
        return False

    def wall(self, p, s, ends, against, detail):
        super().wall(p, s, ends, against, detail)
        a, b = ends
        n, top = self.floors(p), p.low - 0.05
        if p.kind != "flat":
            top = min(p.z(*e) for e in ends)
        if p.top() < 7 or not n or against and against.top() > top - 1.5:
            return
        w = Wall(self.m, self.xy(*a), self.xy(*b), self.mats)
        t0 = self.line(p, s)[0] + math.dist(p.side(s)[0], a)
        foot = max(self.base, against.top() + 0.1 if against else 0.0)
        high, holes, band = (top - self.base) / n, [], BAND
        for k in range(n):
            for m, kind, more in self.row_on(p, s, self.name_of(s), k + 1, t0, w.len):
                wide, tall, sill, _ = sides.size(kind, more)
                z = self.base + high * k + sill
                if z > foot and m - wide / 2 > 0.08 and m + wide / 2 < w.len - 0.08:
                    holes.append((m, wide / 2))
                    head = min(z + tall, z - sill + high - 0.16)
                    band = min(band, max(top - head - 0.26, 0.12))
                    if kind == "tall" and detail:
                        arch(w, m, wide / 2, self.low + head)
        if w.len < 2.5 or not holes:
            return
        piers, half, mids = [], 0.32, sorted({round(h[0], 1) for h in holes})
        for c, d in zip([None, *mids], [*mids, None], strict=True):
            at = half if c is None else w.len - half if d is None else (c + d) / 2
            if all(abs(at - m) > h + half - 0.02 for m, h in holes):
                piers.append(at)
        for t in piers:
            w.slab(t - half, t + half, self.low + foot, self.low + top - band, OUT, "wall")
        w.slab(0, w.len, self.low + top - band, self.low + top, OUT, "wall")


def build(m, p):
    road = p.shape("road")
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    look = looks.table(Path(__file__).parents[1])[ID]
    bare = {k: v for k, v in b.items() if k not in ("says", "usual", "given", "dormers")}
    row = looks.shaped(bare, look, 1897)
    home = Works(m, row, looks.home_mats(row, look), p.z,
                 lambda x, y: road.distance(Point(x, y)))  # fmt: skip
    with m.inferred(looks.guessed(row, look).__contains__):
        home.build(p.own.detail(kit.Polygon(b["body"][0][0])))
