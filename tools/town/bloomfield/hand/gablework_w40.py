"""Houses that the kit builds from their looks (looks/-4_0.json), each with the one thing that a
look cannot say: a lattice of boards in a front gable (its boards on a photograph of 1978-79, white
in October 2026), a small balcony behind two round arches in another (seen in the street, October
2026), and the finials on two towers (photographs of 1978-79). UNVERIFIED: all sizes, and the
number of the lattice's boards."""

import math
from pathlib import Path

import houses
import looks
from facade import Wall
from shapely.geometry import Point, Polygon

LATTICE, BALCONY = "s-509_59", "s-602_45"
FINIALS = {"s-576_90": "point", "s-494_16": "ball"}
IDS = (LATTICE, BALCONY, *FINIALS)
DARK = looks.paint("#4a4d50")


class House(houses.House):
    """A house of the kit with the work in its front gable."""

    def attic(self, w, name, t0, z, eaves, peak, s):
        super().attic(w, name, t0, z, eaves, peak, s)
        if name != "front" or peak - eaves < 3:
            return
        if self.row["id"] == LATTICE:
            lattice(w, z + eaves, peak - eaves)
        elif self.row["id"] == BALCONY:
            balcony(w, z + eaves)

    def tower(self, q):
        super().tower(q)
        if self.row["id"] in FINIALS:
            finial(self, q)


def board(w, a, b, half=0.05, out=0.06):
    """A flat board on the wall from `a` to `b` [(metres along it, height)]."""
    (s0, z0), (s1, z1) = a, b
    k = half / math.dist(a, b)
    ds, dz = -(z1 - z0) * k, (s1 - s0) * k
    ring = [(s0 - ds, z0 - dz), (s1 - ds, z1 - dz), (s1 + ds, z1 + dz), (s0 + ds, z0 + dz)]
    w.m.poly([w.at(s, z, out) for s, z in ring], w.mats["trim"])


def lattice(w, z, high):
    """White boards over the windows: a tie, a post up to the ridge and crossed boards."""
    mid, half = w.len / 2, w.len / 2
    tie = z + 2.25
    top = lambda s: z + high * (1 - abs(s - mid) / half) - 0.12  # noqa: E731
    wide = half * (1 - 2.25 / high) - 0.1
    board(w, (mid - wide, tie), (mid + wide, tie), 0.08)
    board(w, (mid, tie), (mid, top(mid)), 0.07, 0.07)
    step = 0.42
    for way in (1, -1):
        for k in range(-8, 9):
            a = mid + k * step
            line = [(a + way * t * 0.1, tie + t * 0.1) for t in range(40)]
            line = [q for q in line if abs(q[0] - mid) < half and q[1] < top(q[0])]
            if len(line) > 2:
                board(w, line[0], line[-1], 0.03, 0.05)


def balcony(w, z, wide=3.0, deep=0.8):
    """A floor on brackets, a closed parapet, and two round arches between three posts."""
    m, mats, mid = w.m, w.mats, w.len / 2
    a, b, foot, spring = mid - wide / 2, mid + wide / 2, z + 0.05, z + 1.6
    dark = [(a, foot), (b, foot), (b, spring + 0.7), (a, spring + 0.7)]
    m.poly([w.at(s, h, 0.02) for s, h in dark], DARK)
    w.slab(a - 0.1, b + 0.1, foot - 0.16, foot, deep, "trim", under=True)
    for s, e, side in ((a, b, "front"), (a, a, "left"), (b, b, "right")):
        ends = {"front": ((s, deep), (e, deep)), "left": ((s, 0), (s, deep)),
                "right": ((s, deep), (s, 0))}[side]  # fmt: skip
        f = Wall(m, *(w.at(t, 0, o)[:2] for t, o in ends), mats)
        back = Wall(m, *(w.at(t, 0, o)[:2] for t, o in ends[::-1]), mats)
        for g in (f, back):
            g.flat(0, g.len, foot, foot + 0.75, "wall", 0.0)
        f.slab(0, f.len, foot + 0.75, foot + 0.83, 0.05, "trim", under=True)
        arches(f, foot + 0.83, spring, 2 if side == "front" else 1)
    lid = [w.at(a - 0.1, spring + 0.8, deep + 0.1), w.at(b + 0.1, spring + 0.8, deep + 0.1),
           w.at(b + 0.1, spring + 1.1, 0), w.at(a - 0.1, spring + 1.1, 0)]  # fmt: skip
    m.poly(lid, mats["roof"])
    m.poly(lid[::-1], mats["trim"])


def arches(f, foot, spring, n):
    """`n` round arches between posts, seen from both sides, up to 0.8 m over their spring."""
    post, steps = 0.07, 12
    line = [(0.0, spring)]
    for k in range(n):
        c, r = f.len * (k + 0.5) / n, f.len / n / 2 - post
        high = min(r, 0.65)
        turn = [math.pi * j / steps for j in range(steps + 1)]
        line += [(c - r * math.cos(t), spring + high * math.sin(t)) for t in turn]
    line.append((f.len, spring))
    for (s, zs), (t, zt) in zip(line, line[1:], strict=False):
        if t - s > 1e-3:
            ring = [(s, zs), (t, zt), (t, spring + 0.8), (s, spring + 0.8)]
            for out, face in ((0.0, ring), (-0.02, ring[::-1])):
                f.m.poly([f.at(q, h, out) for q, h in face], f.mats["trim"])
    for k in range(n + 1):
        t = min(max(f.len * k / n, post), f.len - post)
        for out, way in ((0.0, 1), (-0.02, -1)):
            ring = [(t - post, foot), (t + post, foot), (t + post, spring), (t - post, spring)]
            f.m.poly([f.at(q, h, out) for q, h in ring[::way]], f.mats["trim"])


def finial(h, q):
    """A thin mast on the peak of the tower `q`, with a ball or a small cross piece."""
    s = h.side_named(q.get("side", "front"))
    (lo, hi), way = h.extent[s], houses.fore.OUT[s]
    t = lo + (hi - lo) * q["at"]
    d = h.wall_line(h.owner(s, t, 1), s) + sum(way) * q.get("out", 0.0)
    x, y = (h.sign(s) * t, d) if s in "sn" else (d, h.sign(s) * t)
    c, z = h.xy(x, y), h.low + q["high"] + q["peak"]
    high = 0.75 if FINIALS[h.row["id"]] == "point" else 0.45
    h.m.box(c, h.u, (0.035, 0.035), z - 0.2, z + high, DARK)
    size, at = (0.13, 0.35) if high > 0.5 else (0.09, 0.2)
    ring = [(c[0] + size * math.cos(math.tau * k / 8), c[1] + size * math.sin(math.tau * k / 8))
            for k in range(8)]  # fmt: skip
    h.m.prism(ring, z + at, z + at + (0.07 if high > 0.5 else 0.18), DARK, bottom=True)


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in (q for q in p.d["buildings"] if q["id"] in IDS):
        known = table[b["id"]]
        h = House(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(p.own.detail(Polygon(b["body"][0][0])))
        if h.doorway:  # the walk to its door, as for the kit's houses
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
