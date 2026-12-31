"""Houses that the plan holds in one outline, each with a roof of its own colour: the kit's
houses from their looks, which have one colour for all.
`ROWS` says where in the frame of the plan each house ends and what it has for itself. The
southern roof is dark grey after a street note, the northern one's colour is from the aerial of
2020.

ENTRY: its northern house has the porch and the entry that the NJDEP survey names: chamfered
posts, a low sawn balustrade, a transom of three lights, wide pilasters; the southern one's
porch is closed (its look says so). PANED: its survey
names windows of six panes over one, which the kit leaves out at this distance from the route;
it is drawn finely. UNVERIFIED: the colours of walls and doors here, and the sizes at the
entry."""

import math
from pathlib import Path

import garden
import houses
import looks
import porches as fore
from facade import Wall
from shapely.geometry import Point, Polygon

ENTRY, PANED = "s-39_542", "s207_534"
# id: (the axis along the row, [(where the house ends, what it has for itself), ...])
ROWS = {
    ENTRY: (1, [(10.5, {"roof": "#55595c"}), (99, {"roof": "#c3c5c1"})]),
    PANED: (0, [(99, {})]),
}  # fmt: skip
IDS = set(ROWS)


def own_mats(own):
    out = {}
    if "roof" in own:
        out["roof"] = ("shingle", "roof_" + own["roof"][1:], own["roof"])
    if "wall" in own:
        out["wall"] = looks.material(*own["wall"])
    if "door" in own:
        out["door"] = ("metal", "trim_" + own["door"][1:], own["door"])
    return out


class Row(houses.House):
    def dress(self, x0, x1, y0, y1):
        axis, row = ROWS[self.row["id"]]
        k = (y0 + y1 if axis else x0 + x1) / 2
        self.mats = self.plain | own_mats(next(own for end, own in row if k < end))

    def roof(self, p):
        self.dress(p.x0, p.x1, p.y0, p.y1)
        super().roof(p)

    def walls(self, p, *more):
        self.dress(p.x0, p.x1, p.y0, p.y1)
        super().walls(p, *more)

    def dormer(self, d, spec=None):
        self.dress(*d[:4])
        super().dormer(d, spec)


def chamfered(h, q, top):
    """A square post whose edges are cut off between its foot and its head."""
    c, z, a, b, trim = h.xy(*q), h.low, 0.11, 0.055, h.mats["trim"]
    foot, head = h.base + 0.95, top - 0.4
    h.m.box(c, h.u, (a, a), z + h.base, z + foot, trim)
    ring = [(a, -b), (a, b), (b, a), (-b, a), (-a, b), (-a, -b), (-b, -a), (b, -a)]
    h.m.prism([h.xy(q[0] + x, q[1] + y) for x, y in ring], z + foot, z + head, trim)
    h.m.box(c, h.u, (a, a), z + head, z + top, trim, bottom=True)


def rails(h, ends, along, sawn):
    """Two rails between two posts; `sawn`: flat boards with a waist between them."""
    a, b = ends
    long = math.dist(a, b)
    if long < 0.3:
        return
    mid, z, trim = h.xy((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), h.low + h.base, h.mats["trim"]
    low, high = (0.12, 0.72) if sawn else (0.13, 0.82)
    for k in (low, high):
        h.m.box(mid, along, (long / 2, 0.04), z + k - 0.04, z + k + 0.05, trim, bottom=True)
    if not sawn:
        return
    n = max(1, round(long / 0.22))
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
    z0, z1 = z + low + 0.05, z + high - 0.04
    half = [(0.085, 0.0), (0.085, 0.2), (0.035, 0.38), (0.085, 0.62), (0.085, 1.0)]
    for k in range(n):
        t = long * (k + 0.5) / n
        right = [(t + e, z0 + (z1 - z0) * v) for e, v in half]
        ring = right + [(2 * t - e, v) for e, v in right[::-1]]
        h.m.poly([w.at(*q, 0.012) for q in ring], trim)
        h.m.poly([w.at(*q, -0.012) for q in ring[::-1]], trim)


def porch(h, p, sawn):
    """The posts and the rails of a porch before a front to the east of the plan's frame; the kit
    has made its floor, beam, roof and steps where the look says no posts and no rail."""
    x0, x1, y0, y1 = p.x0, p.x1 - 0.25, p.y0 + 0.25, p.y1 - 0.25
    doors = [(t - y0, half) for t, half in h.groups if y0 - 0.3 < t < y1 + 0.3]
    cuts, gates = fore.spaced(y1 - y0, doors, doors, 2.5)
    line = x1 - 0.12
    spots = [(line, y0 + min(max(t, 0.12), y1 - y0 - 0.12)) for t in cuts]
    for q in spots:
        top = p.z(*q) - 0.1
        if sawn:
            chamfered(h, q, top)
        else:
            fore.post(h, q, "box", h.base, top)
    for k, (a, b) in enumerate(zip(spots, spots[1:], strict=False)):
        if k not in gates:
            rails(h, ((line, a[1] + 0.12), (line, b[1] - 0.12)), h.v, sawn)
    if sawn:  # scroll brackets under the beam
        fore.braces(h, lambda t: (line, y0 + t), [q[1] - y0 for q in spots], y1 - y0,
                    lambda *q: p.z(*q) - 0.02, h.mats["trim"])  # fmt: skip
    for y in (y0 + 0.12, y1 - 0.12):  # its two ends, back to the wall
        rails(h, ((x0 + 0.05, y), (line - 0.12, y)), h.u, sawn)


def entry(h, t):
    """Round the door at `t`: wide flat pilasters, a transom of three lights, a board over all."""
    p = h.owner(h.head, t, 1)
    a, b = p.side(h.head)
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
    s, z = t - h.line(p, h.head)[0], h.low + h.base
    door, wide, head, top = 0.52, 0.32, 2.0, 2.36
    for e in (-1, 1):
        c = s + e * (door + 0.02 + wide / 2)
        w.slab(c - wide / 2, c + wide / 2, z, z + top, 0.08, "trim")
        for z0, z1 in ((z, z + 0.2), (z + top - 0.12, z + top)):  # its foot and its head
            w.slab(c - wide / 2 - 0.03, c + wide / 2 + 0.03, z0, z1, 0.11, "trim")
    w.flat(s - door, s + door, z + head, z + top, "trim", 0.05)
    each = (2 * door - 0.05) / 3
    for k in range(3):
        c = s + (k - 1) * each
        w.flat(c - each / 2 + 0.03, c + each / 2 - 0.03, z + head + 0.07, z + top - 0.03, "glass",
               0.06)  # fmt: skip
    far = door + 0.02 + wide + 0.05
    w.slab(s - far, s + far, z + top, z + top + 0.16, 0.13, "trim", under=True)


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in p.d["buildings"]:
        if b["id"] not in ROWS:
            continue
        known = table[b["id"]]
        b = looks.shaped(b, known)
        h = Row(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
        h.plain = h.mats
        guess = looks.guessed(b, known)
        for _, own in ROWS[b["id"]][1]:
            guess |= {v for k, v in own_mats(own).items() if k != "roof"}
        fine = 2 if b["id"] == PANED else p.own.detail(Polygon(b["body"][0][0]))
        with m.inferred(guess.__contains__):
            h.build(fine)
        if b["id"] == ENTRY:
            with m.inferred():
                h.dress(0, 0, 15, 15)
                for q in (q for q in h.parts if q not in h.solids and q not in h.closed):
                    porch(h, q, sawn=q.y0 > 10)
                entry(h, max(t for t, _ in h.groups))
        if b["id"] == PANED:  # clipped cones, view of 2021; where they stand is a guess
            with m.inferred():
                for x, y in ((7.7, 0.4), (7.7, 4.3), (7.7, 7.6)):
                    c = h.xy(x, y)
                    garden.cypress(m, c, p.z(*c) - 0.05, 0.32, 1.1, garden.BODY)
        if h.doorway:
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
