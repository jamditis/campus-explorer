"""Small things that a look cannot say at eight houses of the square 2_2 (Belleville Avenue, Spruce
Street, New Street); the houses are the kit's own, from their looks (looks/2_2.json):
- OVALS: the upright oval window over the porch of the twin foursquares, PIERS the white piers under
  their paired columns, SHUT the shutters at a dormer, RED the red frame of a front door;
  WHITE has white frames in the lights beside its door, burgundy ones elsewhere,
- HOOD: a gabled hood with a round arch in it on big brackets, the brick cheeks of its steps, and
  the brick chimney that stands outside the west wall; the sashes of its wide windows on floor 2,
- FLUE: a tall metal flue at a side wall,
- RANCH: a front door in a square recess with a broad white frame, a black rail at the right of its
  steps, and a garage in the front wing whose door stands on an asphalt drive,
- SMALL: small panes in the upper sashes, also in those of the closed porch,
- RAILS: a porch rail that is white at the left of the steps and of dark metal at the right,
- PALE: the uprights of its white porch rail, which the kit leaves out this far from the route.
Seen in the street, views of 2025 (Belleville Avenue, Spruce Street) and 2026 (New Street).
UNVERIFIED: sizes and exact places."""

import json
import math
from pathlib import Path

import build as town
import houses
import looks
import porches
from facade import Wall
from shapely.geometry import Point, Polygon

GREY, WHITE, HOOD, FLUE, RANCH = "s462_356", "s472_356", "s450_357", "s417_372", "s333_478"
SMALL, RAILS, PALE = "s418_366", "s374_469", "s381_470"
IDS = (GREY, WHITE, HOOD, FLUE, RANCH, SMALL, RAILS, PALE)
OVALS = {GREY: "#f0eee7", WHITE: "#6f3036"}
RED, METAL = looks.paint("#8f3a35"), looks.paint("#9a9d9f", "metal")
BRICK = looks.material("brick", "#7d4a3d")
DRIVE = 0.12  # the floor of the garage


class House(houses.House):
    """The kit's house with what its street shows beside it."""

    def before_a_door(self, q):
        """Asked once for each post of a porch: here the pier under it is built too."""
        stop = super().before_a_door(q)
        if self.row["id"] in OVALS and not stop:
            z = self.low + self.base
            self.m.box(self.xy(*q), self.u, (0.33, 0.33), z, z + 0.72, self.mats["trim"])
            self.m.box(self.xy(*q), self.u, (0.37, 0.37), z + 0.72, z + 0.8, self.mats["trim"],
                       bottom=True)  # fmt: skip
        return stop

    def walls(self, p, *more):
        base = self.base
        if self.row["id"] == RANCH and p is not self.main:
            self.base = DRIVE
        super().walls(p, *more)
        self.base = base

    def dormer(self, d, spec=None):
        super().dormer(d, spec)
        x0, x1, y0, y1, s, top = d
        if self.row["id"] != WHITE or s != self.head:
            return
        w = Wall(self.m, self.xy(x1, y0), self.xy(x1, y1), self.mats)  # it looks along x
        head = self.low + top - w.len * 0.3 - 0.12
        for a in (w.len / 2 - 0.86, w.len / 2 + 0.56):
            w.slab(a, a + 0.3, head - 1.0, head + 0.03, 0.05, "shutter")


def oval(w, s, z, colour, half=(0.29, 0.5), wide=0.1):
    """An upright oval window on the wall round (s, z)."""
    turn = [math.tau * k / 16 for k in range(17)]
    (a, b), at = half, w.at
    ring = lambda more, out: [at(s + (a + more) * math.cos(t),  # noqa: E731
                                 z + (b + more) * math.sin(t), out) for t in turn]  # fmt: skip
    w.m.poly(ring(0.0, 0.02)[:-1], w.mats["glass"])
    near, far = ring(0.0, 0.035), ring(wide, 0.035)
    for k in range(16):
        w.m.poly([near[k], far[k], far[k + 1], near[k + 1]], looks.paint(colour))


def arched_hood(w, s, z, half=1.05, deep=1.0, rise=0.75):
    """A gabled roof before the wall, a round arch cut into its front and going through."""
    at, put, trim, roof = w.at, w.m.poly, w.mats["trim"], w.mats["roof"]
    n, r, low = 12, half - 0.14, z - 0.16
    arch = [(s - r * math.cos(math.pi * k / n), low + 0.5 * math.sin(math.pi * k / n))
            for k in range(n + 1)]  # fmt: skip
    line = [(s - half, low), *arch, (s + half, low)]
    over = lambda q: z + rise * (1 - abs(q - s) / half)  # noqa: E731
    for (a, h), (b, k) in zip(line, line[1:], strict=False):
        put([at(a, h, deep), at(b, k, deep), at(b, over(b), deep), at(a, over(a), deep)], trim)
        put([at(a, h, 0), at(b, k, 0), at(b, k, deep), at(a, h, deep)], trim)
    e, f = s - half, s + half
    put([at(e, low, 0), at(e, low, deep), at(e, z, deep), at(e, z, 0)], trim)
    put([at(f, low, deep), at(f, low, 0), at(f, z, 0), at(f, z, deep)], trim)
    e, f, o = e - 0.08, f + 0.08, deep + 0.08
    k = z - rise * 0.08 / half
    put([at(f, k, o), at(f, k, 0), at(s, z + rise + 0.03, 0), at(s, z + rise + 0.03, o)], roof)
    put([at(e, k, 0), at(e, k, o), at(s, z + rise + 0.03, o), at(s, z + rise + 0.03, 0)], roof)
    for q in (s - half, s + half - 0.14):
        porches.bracket(w, q, low, deep * 0.85, 0.14, 0.75)


def porch_sides(h, step):
    """The open sides of the porch at the front, as porches.porch divides them: {side: (its wall,
    where the posts stand, the bays with steps)}. `step`: metres between posts at the ends."""
    ring, k, found = h.fronts[0], "senw".index(h.head), {}
    for name, turn in (("front", 0), ("right", 1), ("left", 3)):
        i = (k + turn) % 4
        w = Wall(h.m, ring[i], ring[(i + 1) % 4], h.mats)
        n = max(1, round(w.len / step))
        found[name] = w, [w.len * j / n for j in range(n + 1)], set()
    w, (lo, hi), doors = found["front"][0], h.extent[h.head], []
    for t, half in h.groups:
        v, s = houses.Spots(h)("front", (t - lo) / (hi - lo), 1)
        x, y = v.at(s, 0)[:2]
        doors.append(((x - ring[k][0]) * w.u[0] + (y - ring[k][1]) * w.u[1], half))
    found["front"] = w, *porches.spaced(w.len, doors, doors, 2.5)
    return found


def bars(w, a, b, lo, hi, out):
    """The bars of a sash of three by two panes."""
    for k in (1, 2):
        s = a + (b - a) * k / 3
        w.flat(s - 0.012, s + 0.012, lo, hi, "frame", out)
    w.flat(a, b, (lo + hi) / 2 - 0.012, (lo + hi) / 2 + 0.012, "frame", out)


def porch_bars(h):
    """Small panes in the upper sashes of a closed porch (the kit's windows: porches.walls)."""
    lo = h.low + h.base + 0.75
    hi = min(lo + 1.45, h.low + h.closed[0].low - 0.16)
    for w, cuts, gates in porch_sides(h, 2.4).values():
        for k, (c, d) in enumerate(zip(cuts, cuts[1:], strict=False)):
            if d - c <= 0.9 or k in gates:
                continue
            a, mid, b = c + 0.225, (c + d) / 2, d - 0.225
            for e, f in ((a, mid - 0.06), (mid + 0.06, b)):
                bars(w, e, f, (lo + hi) / 2 + 0.03, hi, 0.037)


def porch_rails(m, h):
    """The kit's porch rail (porches.bay), but of dark metal at the right of the steps."""
    z = h.low + h.base
    for name, (w, cuts, gates) in porch_sides(h, 2.6).items():
        at = [min(max(t, 0.12), w.len - 0.12) for t in cuts]
        for k, (a, b) in enumerate(zip(at, at[1:], strict=False)):
            if k in gates:
                continue
            dark = name == "right" or (name == "front" and k > max(gates))
            mat, n = h.mats["iron" if dark else "trim"], max(2, round((b - a) / 0.17))
            for lo, hi in ((0.1, 0.16), (0.82, 0.9)):
                m.box(w.at((a + b) / 2, 0, -0.12)[:2], w.u, ((b - a) / 2, 0.03), z + lo, z + hi,
                      mat, bottom=True)  # fmt: skip
            for j in range(1, n):
                c = w.at(a + (b - a) * j / n, 0, -0.12)[:2]
                m.box(c, w.u, (0.012 if dark else 0.02, 0.012), z + 0.16, z + 0.82, mat, top=False)


def more(m, h):
    """What each house has beside the kit's."""
    name = h.row["id"]
    lo, hi = h.extent[h.head]
    w, s = houses.Spots(h)("front", (h.groups[0][0] - lo) / (hi - lo), 1)  # the front door
    z = h.low + h.base
    if name in OVALS:
        v, c = houses.Spots(h)("front", 0.5, 2)
        oval(v, c, z + h.storey(h.main) + 1.5, OVALS[name])
    if name == GREY:
        w.mats = w.mats | {"red": RED}
        for a in (s - 0.55, s + 0.47):
            w.flat(a, a + 0.08, z, z + 2.16, "red", 0.045)
        w.flat(s - 0.47, s + 0.47, z + 2.08, z + 2.16, "red", 0.045)
    if name == WHITE:
        for at in (0.222, 0.378):
            v, c = houses.Spots(h)("front", at, 1)
            for a in (c - 0.15, c + 0.1):
                v.flat(a, a + 0.05, z + 0.1, z + 2.1, "trim", -0.05)
    if name == SMALL:
        porch_bars(h)
    if name == RAILS:
        porch_rails(m, h)
    if name == HOOD:
        for at in (0.45, 0.817):  # the kit leaves the middle of a `flanked` window one pane
            v, c = houses.Spots(h)("front", at, 2)
            f = z + h.storey(h.main) + 0.75
            v.flat(c - 0.453, c + 0.453, f + 0.72, f + 0.78, "frame", -0.05)
            bars(v, c - 0.453, c + 0.453, f + 0.78, f + 1.5, -0.05)
        arched_hood(w, s, z + 2.42)
        for a in (-0.88, 0.88):
            x, y = w.at(s + a, 0, 1.45)[:2]
            m.box((x, y), w.u, (0.13, 0.45), h.ground(*h.xy(0, 0)) - 0.4, z - 0.12, BRICK)
        x, y = h.main.side("w")[0][0] - 0.3, 3.5
        m.box(h.xy(x, y), h.u, (0.32, 0.52), h.low - 0.6, h.low + 10.2, BRICK)
    if name == FLUE:
        x, y = 4.2, h.main.side("n")[0][1] + 0.16
        c = h.xy(x, y)
        ring = [(c[0] + 0.11 * math.cos(math.tau * k / 8), c[1] + 0.11 * math.sin(math.tau * k / 8))
                for k in range(8)]  # fmt: skip
        m.prism(ring, h.low - 0.6, h.low + 8.9, METAL)
        cap = [(c[0] + (a - c[0]) * 1.6, c[1] + (b - c[1]) * 1.6) for a, b in ring]
        m.prism(cap, h.low + 8.9, h.low + 9.0, METAL, bottom=True)
    if name == RANCH:
        shade = looks.material("siding", "#8a7f6c")
        w.mats = w.mats | {"shade": shade}
        for a, b in ((s - 0.84, s - 0.6), (s + 0.6, s + 0.84)):
            w.flat(a, b, z, z + 2.36, "shade", 0.012)
        for a in (s - 1.08, s + 0.84):
            w.slab(a, a + 0.24, z, z + 2.36, 0.4, "trim")
        w.slab(s - 1.08, s + 1.08, z + 2.36, z + 2.6, 0.4, "trim", under=True)
        t, out = h.groups[0][0], porches.OUT[h.head]
        mid = (h.wall_line(h.main, h.head) + out[0] * 1.2, h.sign(h.head) * t)
        drop = z - h.ground(*h.xy(mid[0] + out[0] * 0.9, mid[1]))
        n = max(2, math.ceil(drop / 0.19) - 1)
        h.mats = h.mats | {"rail": h.mats["iron"]}
        porches.hand_rail(h, mid, h.head, 0.8, (0.05, 0.85), drop, n)


def drive(m, p, h):
    """Asphalt from the garage to the roadway, but for the sidewalk."""
    ring = [h.xy(*q) for q in ((-18.0, 11.2), (0.3, 11.2), (0.3, 13.8), (-18.0, 13.8))]
    strip = Polygon(ring).segmentize(1.0)
    p.d["trees"] = [t for t in p.d["trees"] if not strip.contains(Point(t[:2]))]
    free = strip.difference(p.shape("road").buffer(0.2).union(p.shape("pave")))
    for g in getattr(free, "geoms", [free]):
        if g.area > 0.5:
            town.lay(m, g, town.GROUND["lot"], lambda x, y: p.z(x, y) + 0.03, p.up)


def build(m, p):
    place = Path(__file__).parents[1]
    table, road = looks.table(place), p.shape("road")
    years = json.loads((place / "years.json").read_text())
    for b in p.d["buildings"]:
        name = b["id"]
        if name not in IDS:
            continue
        known = table[name]
        b = looks.shaped(b, known, years.get(name))
        h = House(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(2)
        if h.doorway:
            p.homes.append((name, *h.doorway))
        p.fronts += h.fronts
        more(m, h)
        if name == RANCH:
            drive(m, p, h)
