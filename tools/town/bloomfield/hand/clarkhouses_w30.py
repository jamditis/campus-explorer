"""Two houses that the kit builds from their looks (looks/-3_0.json), with what stands before them
or on their roof as it was seen in the street, 2025 and October 2026, and a look cannot say:
pointed windows in the two dormers of the first, clipped round bushes before the porches of both,
flower pots at the steps of the second. UNVERIFIED: the sizes and number of the bushes and where
each stands, the sizes and colours of the pots, the exact shape of the pointed windows."""

from pathlib import Path

import garden
import houses
import looks
import porches as fore
import sides
from facade import Wall
from shapely.geometry import Point, Polygon

DORMERS, POTS = "s-470_6", "s-467_112"
IDS = (DORMERS, POTS)
BUSHES = {  # metres from the left end of the porch, radius, height; none before the steps
    DORMERS: [(0.6, 0.5, 0.85), (1.75, 0.55, 0.95), (2.95, 0.5, 0.8), (6.9, 0.5, 0.85),
              (8.0, 0.55, 0.95)],
    POTS: [(0.5, 0.6, 1.0), (1.75, 0.55, 0.85), (2.95, 0.5, 0.8), (6.4, 0.5, 0.85),
           (7.6, 0.6, 0.95), (8.9, 0.55, 0.9)],
}  # fmt: skip
CLAY, BLOOM = looks.paint("#a65f43"), looks.paint("#c4506a")


class House(houses.House):
    def dormer(self, d, spec=None):
        if self.row["id"] != DORMERS:
            super().dormer(d, spec)
            return
        super().dormer(d, spec | {"windows": 9})  # so many find no room: the kit draws none
        x0, x1, y0, y1, s, top = d
        a, b = houses.Part([x0, x1, y0, y1, "flat", 0, 0]).side(s, inset=False)
        w = Wall(self.m, self.xy(*a), self.xy(*b), self.mats)
        p = max((q for q in self.solids if q.x0 <= (x0 + x1) / 2 <= q.x1
                 and q.y0 <= (y0 + y1) / 2 <= q.y1), key=houses.Part.top)  # fmt: skip
        foot = self.low + max(p.z(*a), p.z(*b)) + 0.2
        wide, tall = 0.72, self.low + top - 0.34 - foot
        sides.flat_window(w, w.len / 2, foot, wide, tall, self.look, "lancet")
        z = foot + (tall - wide * 0.866) * 0.62
        w.flat((w.len - wide) / 2, (w.len + wide) / 2, z - 0.03, z + 0.03, "frame", 0.035)


def before_the_porch(h):
    """A place before the porch as a point of the plan: `t` along the front, `d` out from the
    porch's edge; and the two ends of the porch along the front."""
    s, away = h.head, fore.OUT[h.head]
    porch = [q for q in h.parts if q not in h.solids]
    k = 1 if s in "sn" else 0
    edge = max(away[k] * z for q in porch for z in ((q.y0, q.y1) if k else (q.x0, q.x1)))
    ends = [h.sign(s) * z for q in porch for z in ((q.x0, q.x1) if k else (q.y0, q.y1))]

    def spot(t, d):
        u, v = h.sign(s) * t, away[k] * (edge + d)
        return h.xy(*((u, v) if k else (v, u)))

    return spot, min(ends), max(ends)


def yard(h):
    spot, lo, hi = before_the_porch(h)
    way = h.groups[0][0]  # the steps
    for t, r, high in BUSHES[h.row["id"]]:
        t += lo
        if t < hi and abs(t - way) > 1.35 + r:
            c = spot(t, r + 0.1)
            garden.bush(h.m, c, h.ground(*c) - 0.05, r, high)
    for t in (way - 1.02, way + 1.02) if h.row["id"] == POTS else ():
        c = spot(t, 0.45)
        z = h.ground(*c)
        h.m.box(c, h.u, (0.17, 0.17), z - 0.1, z + 0.32, CLAY)
        garden.bush(h.m, c, z + 0.28, 0.24, 0.36)
        for a, b in ((0.1, 0.1), (-0.12, 0.05), (0.02, -0.13)):
            h.m.box((c[0] + a, c[1] + b), h.u, (0.05, 0.05), z + 0.5, z + 0.68, BLOOM)


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        known = table[b["id"]]
        h = House(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
        detail = p.own.detail(Polygon(b["body"][0][0]))
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(detail)
        if detail:
            with m.inferred():
                yard(h)
        if h.doorway:
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
