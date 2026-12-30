"""Houses of Spruce Street: the kit's houses from their looks (looks/2_0.json), with what a look
cannot say, as it was seen in the street in 2025: the clipped tip of a front gable and the white
lattice under its porch (TIP), clipped balls (BALLS), bushes at the left (BUSHES), a flower bed
and cone evergreens (CONES), shutters beside the windows of a gable (LEAVES), glazed porches
without any (GLAZED), a picket fence with all its bars and a drive (FENCE). UNVERIFIED: the sizes,
the number and the places of all of it."""

import math
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import build as town
import garden
import houseparts
import houses
import looks
import porches as fore
from facade import Wall
from shapely.geometry import Point, Polygon

TIP, CONES, BUSHES, BALLS = "1289150685", "1289150686", "1289150690", "1289150692"
FENCE = "1289150687"
GLAZED = {"1289150683", "1289150684"}
LEAVES = {"1289150684": 0, "1289150688": 2}  # which of the parts has the gable
IDS = {TIP, CONES, BUSHES, BALLS, FENCE} | GLAZED | set(LEAVES)
DRIVE = (-6.5, 17.0, 11.0, 13.6)  # in the frame of its house: from the street, along the north side
KNEE = 0.7  # the clip begins at this share of the way from the eaves to the ridge
DARK, GREEN = looks.paint("#3a3935"), looks.paint("#43583a", "grass")
BLOOM = [looks.paint(c) for c in ("#c25a6a", "#d9b23f", "#b48ac0", "#e4ded0")]


class Clipped(houses.Part):
    """A ridge along x that leans in at its west end, the front."""

    def reach(self):
        half = (self.y1 - self.y0) / 2
        return half * KNEE, half * (1 - KNEE)  # in from the eaves, back from the gable

    def z(self, x, y):
        side = min(y - self.y0, self.y1 - y)
        return self.low + self.rise * min(side, self.reach()[0] + max(x - self.x0, 0.0))

    def knees(self, a, b):
        if abs(b[1] - a[1]) < 0.05 or (a[0] + b[0]) / 2 > (self.x0 + self.x1) / 2:
            return []
        knee = self.reach()[0]
        ts = ((k - a[1]) / (b[1] - a[1]) for k in (self.y0 + knee, self.y1 - knee))
        return [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in ts if 0 < t < 1]

    def planes(self):
        (knee, back), mid = self.reach(), (self.y0 + self.y1) / 2
        e, f = (self.x0 + back, mid), (self.x1, mid)
        s0, s1 = (self.x0, self.y0 + knee), (self.x0, self.y1 - knee)
        return [[(self.x0, self.y0), (self.x1, self.y0), f, e, s0],
                [(self.x1, self.y1), (self.x0, self.y1), s1, e, f], [s1, s0, e]]  # fmt: skip


class Home(houses.House):
    @contextmanager
    def painted(self, spec):
        with super().painted(spec):
            if spec and spec.get("kind") == "enclosed":
                self.mats = {k: v for k, v in self.mats.items() if k != "shutter"}
            yield


def leaves(h, part):
    """Shutters beside the window in the middle of a front gable, which the kit lays on the wall."""
    p, (_, _, more) = h.solids[part], h.look["windows"]["front"]["attic"][0]
    a, b = p.side(h.head)
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
    z, half = h.low + min(p.z(*a), p.z(*b)) + more["sill"], more["w"] / 2 + 0.12
    for s in (w.len / 2 - half - 0.42, w.len / 2 + half):
        w.slab(s, s + 0.42, z - 0.05, z + more["h"] + 0.05, 0.05, "shutter")


def before(h, at, out):
    """The place `out` metres before the front at a share of it."""
    lo, hi = h.extent[h.head]
    t, s = lo + (hi - lo) * at, h.head
    away = fore.OUT[s][0]  # the fronts look west
    return h.xy(h.wall_line(h.owner(s, t, 1), s) + away * out, h.sign(s) * t)


def lattice(h):
    """White laths before the dark under the floor of the porch."""
    p = next(q for q in h.parts if q not in h.solids)
    x0, x1, y0, y1 = p.x0 + 0.23, p.x1, p.y0 + 0.23, p.y1 - 0.23
    top = h.low + h.base - 0.12
    flat = SimpleNamespace(m=h.m, at=lambda x, y: (x, y))
    for a, b in (((x1, y1), (x0, y1)), ((x0, y1), (x0, y0)), ((x0, y0), (x1, y0))):
        a, b = h.xy(*a), h.xy(*b)
        foot = min(h.ground(*a), h.ground(*b)) - 0.05
        w = Wall(h.m, a, b, {"dark": DARK})
        w.flat(0, w.len, foot, top, "dark")
        houseparts.lattice(flat, a, b, foot, top, h.mats["trim"])


def plants(m, h, key):
    if key == BALLS:
        for at in (0.08, 0.3, 0.52):
            q = before(h, at, 0.9)
            garden.bush(m, q, h.ground(*q), 0.42, 0.85)
    elif key == BUSHES:
        for k, at in enumerate((0.05, 0.2, 0.34, 0.5)):
            q = before(h, at, 0.95)
            garden.bush(m, q, h.ground(*q), 0.55, (0.95, 1.2, 0.85, 1.05)[k])
    elif key == CONES:
        for at in (-0.05, 1.05):
            q = before(h, at, 0.9)
            garden.cypress(m, q, h.ground(*q), 0.6, 2.4, GREEN, 12, 9)
        for a, b in ((0.05, 0.38), (0.62, 0.95)):
            garden.bed(m, [before(h, *q) for q in ((a, 0.45), (a, 1.5), (b, 1.5), (b, 0.45))],
                       h.ground)  # fmt: skip
            spots = [before(h, a + (b - a) * (k + 0.5) / 9, 0.75 + 0.45 * (math.sin(k * 5 + j) + j))
                     for j in (0, 1) for k in range(9)]  # fmt: skip
            garden.flowers(m, spots, h.ground, BLOOM, 0.16)


def drive(m, p, h):
    """A paved strip beside the house from the roadway on, but for the sidewalk; a tree of the scan
    whose trunk would stand in it goes."""
    x0, x1, y0, y1 = DRIVE
    ring = [h.xy(*q) for q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    strip = Polygon(ring).segmentize(1.0)
    p.d["trees"] = [t for t in p.d["trees"] if not strip.contains(Point(t[:2]))]
    free = strip.difference(p.shape("road").buffer(0.2).union(p.shape("pave")))
    for g in getattr(free, "geoms", [free]):
        if g.area > 0.5:
            town.lay(m, g, town.GROUND["lot"], lambda x, y: p.z(x, y) + 0.03, p.up)


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        known = table[b["id"]]
        b = looks.shaped(b, known)
        h = Home(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
        if b["id"] == TIP:
            h.main.__class__ = Clipped
        fences = h.look.pop("fences", [])
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(p.own.detail(Point(b["at"])))
        with m.inferred():
            if b["id"] == TIP:
                lattice(h)
            if b["id"] in LEAVES:
                leaves(h, LEAVES[b["id"]])
            h.fine = 2  # the bars of the fence show from the walk
            for q in fences:
                fore.fence(h, q, h.head)
            plants(m, h, b["id"])
            if b["id"] == FENCE:
                drive(m, p, h)
        if h.doorway:
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
