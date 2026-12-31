"""Houses of Oakland Avenue: the kit's houses from their looks (looks/1_-3.json), with what was seen
in the street and a look cannot say: two white dormers with round tops in the brown roof and clipped
oval bushes (SWEPT), white lattice under the porch and a low green wire fence (BLUE), round shrubs
behind white pickets (PICKETS). Views of October 2026 and of 2024. UNVERIFIED: the sizes and exact
places of all of it."""

import math
from pathlib import Path

import garden
import houses
import looks
import porches as fore
import sides
from facade import Wall
from shapely.geometry import Point

SWEPT, BLUE, PICKETS = "1289132281", "1289132298", "1289132300"
IDS = {SWEPT, BLUE, PICKETS}
BUSHES = {  # shares of the front, metres before the porch, radius, height
    SWEPT: ((0.1, 0.27, 0.44, 0.61, 0.98), 0.9, 0.5, 1.5),
    PICKETS: ((0.08, 0.27, 0.46, 0.62), 0.8, 0.55, 1.0),
}


class Home(houses.House):
    def dormer(self, d, spec=None):
        if spec and self.row["id"] == SWEPT and d[4] == self.head:
            return self.round_top(d)
        return super().dormer(d, spec)

    def round_top(self, d):
        """A dormer whose front and roof are a half round over upright cheeks."""
        x0, x1, y0, y1, s, top = d
        p, sign, way = self.main, self.sign(s), 1 if s in "sw" else -1
        a, b = sorted(sign * k for k in ((x0, x1) if s in "sn" else (y0, y1)))
        front, edge = {"s": y0, "n": y1, "w": x0, "e": x1}[s], self.face_of(p, s)
        spot = lambda t, q, z: (*((sign * t, q) if s in "sn" else (q, sign * t)), z)  # noqa: E731
        foot = p.low + p.climb(abs(front - edge)) - 0.1
        mid, half = (a + b) / 2, (b - a) / 2
        rise = half * 0.8
        spring, n = top - rise, 12
        turn = [math.pi * (1 - k / n) for k in range(n + 1)]
        arc = [(mid + half * math.cos(t), spring + rise * math.sin(t)) for t in turn]
        out = [(mid + (half + 0.12) * math.cos(t), spring + (rise + 0.12) * math.sin(t))
               for t in turn]  # fmt: skip
        back = lambda z: edge + way * p.run_to(min(z, p.top() - 0.02) - p.low)  # noqa: E731
        ring = [spot(a, front, foot), spot(b, front, foot)]
        self.face([*ring, *(spot(t, front, z) for t, z in arc[::-1])], "wall")
        for t, turned in ((a, True), (b, False)):  # the cheeks
            cheek = [spot(t, front, foot), spot(t, back(foot), foot), spot(t, back(spring), spring),
                     spot(t, front, spring)]  # fmt: skip
            self.face(cheek[::-1] if turned else cheek, "wall")
        near = front - way * 0.16
        for (t, z), (u, k), (e, g), (f, h) in zip(arc, arc[1:], out, out[1:], strict=False):
            self.face([spot(e, near, g), spot(f, near, h), spot(f, back(h), h),
                       spot(e, back(g), g)], "roof")  # fmt: skip
            self.face([spot(t, near, z), spot(u, near, k), spot(f, near, h), spot(e, near, g)],
                      "trim")  # fmt: skip
            self.face([spot(u, near, k), spot(t, near, z), spot(t, front, z), spot(u, front, k)],
                      "trim")  # fmt: skip
        w = Wall(self.m, self.xy(*spot(a, front, 0)[:2]), self.xy(*spot(b, front, 0)[:2]),
                 self.mats)  # fmt: skip
        z0 = self.low + foot + 0.35
        sides.flat_window(w, half, z0, half * 1.15, self.low + top - 0.24 - z0, self.look, "arch")


def end_posts(h, q):
    """The posts where the runs of a fence end: the kit's begin with one and end without."""
    s = h.head
    (lo, hi), away, sign = h.extent[s], fore.OUT[s], h.sign(s)
    d = h.wall_line(h.owner(s, (lo + hi) / 2, 1), s) + (away[0] + away[1]) * q["out"]
    gaps = [*q.get("gaps", []), *([[q["gate"], 1.4]] if "gate" in q else [])]
    mat = h.solid(q["color"], q["kind"])
    for at, wide in [*gaps, (q["to"], 0.0)]:
        t = lo + (hi - lo) * at - wide / 2
        c = h.xy(*((sign * t, d) if s in "sn" else (d, sign * t)))
        z = h.ground(*c)
        h.m.box(c, h.u, (0.04, 0.04), z - 0.2, z + q["high"], mat)


def build(m, p):
    from hand_stateyards_s import front, lattice

    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        me, known = b["id"], table[b["id"]]
        b = looks.shaped(b, known)
        h = Home(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
        fences = h.look.pop("fences", [])
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(p.own.detail(Point(b["at"])) if me == SWEPT else 2)  # the bars of the rails
        w, _ = front(h)
        deep = known["porches"][0]["deep"]
        with m.inferred():
            h.fine = 2  # the bars of the fences show from the walk
            for q in fences:
                fore.fence(h, q, h.side_named(q.get("side", "front")))
                end_posts(h, q)
            if me == BLUE:
                lattice(h, w, deep)
            if me in BUSHES:
                places, out, r, high = BUSHES[me]
                for at in places:
                    c = w.at(w.len * at, 0, deep + out)[:2]
                    garden.bush(m, c, p.z(*c) - 0.05, r, high)
        if h.doorway:
            p.homes.append((me, *h.doorway))
        p.fronts += h.fronts
