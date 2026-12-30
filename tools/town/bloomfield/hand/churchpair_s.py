"""Four houses near the green: the kit's houses from their looks (looks/1_1.json), with what was
seen in the street and a look cannot say: black slanting boards on the white ground floor of the
apartment house (TUDOR), an arched recess round the middle door of the white one (ARCHED); a hedge
with leaves (HEDGED) and a picket fence with all its pales (PICKETS). The two slanting boards at
the right end of the apartment house, which lean in towards the last window, and the smooth pale
foot of its east wall follow the photograph of 1977. UNVERIFIED: the boards further left, which a
tree and cars hide there, the colour and the exact height of that foot, the sizes of the recess."""

import math
from pathlib import Path

import garden
import houses
import looks
import sides
from facade import Wall
from shapely.geometry import Point

TUDOR, ARCHED, HEDGED, PICKETS = "s175_228", "s252_259", "s262_177", "s279_175"
IDS = {TUDOR, ARCHED, HEDGED, PICKETS}
BLACK = looks.paint("#2b2a28", "wood")
SMOOTH = looks.material("stucco", "#ece9e0")


class Yard(houses.House):
    def solid(self, colour, kind):
        return garden.HEDGE if kind == "hedge" else super().solid(colour, kind)


def front(h):
    """The wall of the front's ground floor, `s` from its left end."""
    s, (lo, hi) = h.head, h.extent[h.head]
    p = h.owner(s, (lo + hi) / 2, 1)
    face, sign = h.wall_line(p, s), h.sign(s)
    a, b = (h.xy(*((sign * t, face) if s in "sn" else (face, sign * t))) for t in (lo, hi))
    return Wall(h.m, a, b, h.mats | {"beam": BLACK}), p


def boards(h, w, p, row):
    """A board along the top, uprights beside the openings and, on both sides of the last window,
    one that slants from the upper outer corner down towards it."""
    z0, z1, out, half = h.low + h.base + 0.05, h.low + h.base + h.storey(p) - 0.32, 0.03, 0.07
    w.flat(0, w.len, z1 - 0.14, z1, "beam", out)
    ends, begin = [], 0.0
    for at, kind, more in sides.items(row):
        wide = sides.size(kind, more)[0] / 2 + 0.2
        ends.append((begin, w.len * at - wide))
        begin = w.len * at + wide
    ends.append((begin, w.len))
    low, high = z0, z1 - 0.14
    for k, (a, b) in enumerate(ends):
        if b - a < 0.3:
            continue
        for s in (a + half, b - half):
            w.flat(s - half, s + half, low, high, "beam", out)
        if k < len(ends) - 2:
            continue
        run = min(b - a - 4 * half, 0.35 * (high - low))  # as steep as in the photograph
        top, foot = a + 2 * half, a + 2 * half + run
        if k == len(ends) - 1:
            top, foot = b - 2 * half, b - 2 * half - run
        w.m.poly([w.at(foot - half, low, out), w.at(foot + half, low, out),
                  w.at(top + half, high, out), w.at(top - half, high, out)], BLACK)  # fmt: skip


def foot(h):
    """The smooth pale foot of the east wall, under its shingles."""
    w = Wall(h.m, *(h.xy(*q) for q in h.main.side("e")), h.mats | {"smooth": SMOOTH})
    ground = [h.ground(*w.at(s, 0)[:2]) for s in (0, w.len)]
    w.slab(0, w.len, min(ground) - 0.3, max(ground) + 1.3, 0.03, "smooth", under=False)


def recess(h, w, at):
    """A shallow piece of wall before the door with a round arch in it."""
    mid, half, r, deep = w.len * at, 1.04, 0.72, 0.5
    z, n = h.low + h.base - 0.02, 12
    spring, top = z + 1.85, z + 2.85
    arc = [(mid - r * math.cos(math.pi * k / n), spring + r * math.sin(math.pi * k / n))
           for k in range(n + 1)]  # fmt: skip
    for a, b in ((mid - half, mid - r), (mid + r, mid + half)):
        w.slab(a, b, z, top, deep, "wall")
    put, white = w.m.poly, w.mats["trim"]
    for (s, zs), (t, zt) in zip(arc, arc[1:], strict=False):
        put([w.at(s, zs, deep), w.at(t, zt, deep), w.at(t, top, deep), w.at(s, top, deep)],
            w.mats["wall"])  # fmt: skip
        put([w.at(s, zs, 0), w.at(t, zt, 0), w.at(t, zt, deep), w.at(s, zs, deep)], white)
    w.slab(mid - half - 0.08, mid + half + 0.08, top, top + 0.14, deep + 0.1, "trim", under=True)
    f = Wall(w.m, w.at(0, 0, deep)[:2], w.at(w.len, 0, deep)[:2], w.mats)
    sides.ring(f, mid, spring, r, 0.14, "trim")
    for s0, s1 in ((mid - r - 0.14, mid - r), (mid + r, mid + r + 0.14)):
        f.flat(s0, s1, z, spring, "trim", 0.03)


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        me, known = b["id"], table[b["id"]]
        b = looks.shaped(b, known)
        h = Yard(m, b, looks.home_mats(b, known), p.z,
                 lambda x, y: road.distance(Point(x, y)))  # fmt: skip
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(2 if me == PICKETS else p.own.detail(Point(b["at"])))
        w, part = front(h)
        row = known["windows"]["front"]["1"]
        with m.inferred():
            if me == TUDOR:
                boards(h, w, part, row)
                foot(h)
            elif me == ARCHED:
                recess(h, w, next(q[0] for q in row if q[1] == "door"))
        if h.doorway:  # the walk to its door, as for the kit's houses
            p.homes.append((me, *h.doorway))
        p.fronts += h.fronts
