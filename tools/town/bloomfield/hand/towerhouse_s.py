"""The High Victorian house with a square tower at the corner of the school's street: its look
(looks/-5_1.json) draws it; here what the kit cannot say: the small white gables with a half-round
window on the roofs of the house and of its tower (photograph of 1978-79; seen in the street and
from the air in October 2026), a porch that keeps the
line of the front past the tower, and brown lattice between the piers under the porches.
UNVERIFIED: the sizes of the lattice and the small gables, and their places on the left side."""

import math
from pathlib import Path

import houses
import looks
import porches as fore
from facade import Wall
from shapely.geometry import Point, Polygon

ID = "s-711_209"
# part of the look, side of the house's frame, middle along it, metres in from the eaves
SMALL = [(0, "e", 11.3, 1.0), (0, "e", 2.3, 1.0), (0, "n", 15.4, 1.0), (0, "s", 15.4, 1.0),
         (0, "s", 10.6, 1.0), (2, "e", 6.75, 0.55), (2, "n", 16.55, 0.55),
         (2, "s", 16.55, 0.55)]  # fmt: skip


class Home(houses.House):
    laid = False  # whether the porch has its place
    decks = ()

    def owner(self, s, t, floor):
        """The tower stands a little before the front: the porch begins at the front itself."""
        behind = s == "w" or (s in "sn" and abs(t) < self.main.x0)  # of the low rear porches
        if not self.laid and not behind:
            return self.main
        return super().owner(s, t, floor)

    def set_doors(self, porches):
        self.laid = True
        super().set_doors(porches)

    def bay(self, spec):
        """The outlines that stand before the first bay are those of the porches."""
        self.decks = self.decks or list(self.fronts)
        super().bay(spec)


def lattice(h):
    """Crossed laths before the dark under the porches, on their free sides, and piers."""
    lath, pier = looks.paint("#6f5743", "wood"), looks.paint("#4b3a2e", "wood")
    rooms = [Polygon([h.xy(*q) for q in ((p.x0, p.y0), (p.x1, p.y0), (p.x1, p.y1), (p.x0, p.y1))])
             for p in h.solids]  # fmt: skip
    top = h.low + h.base - 0.12
    for ring in h.decks:
        others = [Polygon(r) for r in h.decks if r is not ring] + rooms
        ring = ring if Polygon(ring).exterior.is_ccw else ring[::-1]
        for a, b in zip(ring, [*ring[1:], ring[0]], strict=True):
            w = Wall(h.m, a, b, {"lath": lath, "pier": pier})
            if any(q.buffer(0.05).contains(Point(w.at(w.len / 2, 0, 0.1)[:2])) for q in others):
                continue
            foot = min(h.ground(*a), h.ground(*b)) - 0.1
            n = max(1, round(w.len / 2.4))
            for k in range(n + 1):
                s = min(max(w.len * k / n, 0.1), w.len - 0.1)
                w.slab(s - 0.1, s + 0.1, foot - 0.2, top, 0.05, "pier")
            w.slab(0, w.len, top - 0.1, top, 0.045, "pier")
            high, n = top - 0.1 - foot, max(1, round(w.len / 0.2))
            step = w.len / n
            lean = max(1, round(high / step))  # so many steps along on the way up: about 45 degrees
            for k in range(-lean, n):
                for way, out in ((1, 0.015), (-1, 0.03)):
                    s0, s1 = max(k, 0), min(k + lean, n)
                    z0, z1 = ((s - k) / lean * high + foot for s in (s0, s1))
                    e0, e1 = (s * step if way > 0 else w.len - s * step for s in (s0, s1))
                    d = 0.028
                    pts = [(e0 - d, z0), (e0 + d, z0), (e1 + d, z1), (e1 - d, z1)]
                    h.m.poly([w.at(*q, out) for q in pts], lath)


def gablet(h, p, s, x, back, half=0.68, high=0.95):
    """A white gable with a half-round window on the slope of `p` over its side `s`."""
    edge, way, sign = h.face_of(p, s), 1 if s in "sw" else -1, h.sign(s)
    foot = p.low + p.climb(back) - 0.04

    def at(t, deep, z):  # t: to the right, seen from outside; deep: in from the eaves
        along, across = x + sign * t, edge + way * deep
        return (along, across, z) if s in "sn" else (across, along, z)

    out = at(0, -1, 0), at(0, 0, 0)
    out = tuple(a - b for a, b in zip(*out, strict=True))
    face = lambda ring, mat, look: h.face(fore.outward(ring, look), mat)  # noqa: E731
    face([at(-half, back, foot), at(half, back, foot), at(0, back, foot + high)], "trim", out)
    r = 0.52 * half
    arc = [(r * math.cos(math.pi * k / 8), r * math.sin(math.pi * k / 8)) for k in range(9)]
    face([at(t, back - 0.02, foot + 0.12 + z) for t, z in arc], "glass", out)
    top = foot + high + 0.08
    tip, end = at(0, back - 0.14, top), at(0, back + (top - foot) / p.rise, top)
    for e in (-1, 1):
        low = at(e * (half + 0.14), back - 0.14, foot - 0.02)
        h.face(fore.outward([low, tip, end], (0, 0, 1)), "roof")
        under = [(*q[:2], q[2] - 0.09) for q in (low, tip)]
        face([low, tip, *under[::-1]], "trim", out)


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    known, road = looks.table(Path(__file__).parent.parent)[ID], p.shape("road")
    b = looks.shaped(b, known, known.get("year"))
    mats = looks.home_mats(b, known) | {"chimney": looks.material("brick", "#84493a")}
    h = Home(m, b, mats, p.z, lambda x, y: road.distance(Point(x, y)))
    roofs = [h.parts[0], h.parts[2]]
    with m.inferred(looks.guessed(b, known).__contains__):
        h.build(2)
    with m.inferred():
        lattice(h)
        for part, s, x, back in SMALL:
            size = (0.68, 0.95) if part == 0 else (0.55, 0.85)
            gablet(h, roofs[part // 2], s, x, back, *size)
    if h.doorway:
        p.homes.append((b["id"], *h.doorway))
    p.fronts += h.fronts
