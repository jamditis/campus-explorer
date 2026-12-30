"""Seven houses that the kit builds from their looks (looks/-5_-3.json), each with what a look
cannot say. The house at the edge of the town, of which the scan has only a piece: its whole roof
and the way it stands are measured on the aerial of 2020, and so is the way that the house with the
steep gable stands. Seen in the street in October 2026: the balcony rail on a flat porch, the curved
awning on thin posts, the small balcony in a gable, the lattice under a porch with its steps at the
right end, and the chimney up the outside of a gambrel's end; in the views of 2020 and 2024 the
arched hood and the iron rails at a street wall. The house with the wide steps, its frieze, its dark
pediment and its small panes are on a photograph of 1978-79. UNVERIFIED: the sizes of all these, how
the balcony lies behind its gable, and the two posts under the arched hood."""

import json
import math
from functools import cache
from pathlib import Path

import build as town
import houses
import looks
import porches as fore
from facade import Wall
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

EDGE, STEEP, RAIL, AWNING = "s-717_-442", "s-692_-345", "s-694_-402", "s-649_-434"
BROAD, STACK, GATE = "s-644_-323", "s-670_-416", "s-652_-469"
IDS = (EDGE, STEEP, RAIL, AWNING, BROAD, STACK, GATE)
FRAMES = {
    EDGE: {"at": [-716.98, -448.47], "turn": [0.5, 0.86603], "chimneys": [],
           "parts": [[0, 10.2, 2.5, 11.3, "ridge_x", 5.7, 0.75],
                     [5.8, 9.2, 0, 2.5, "shed_n", 2.9, 0.25]]},
    STEEP: {"at": [-691.32, -332.03], "turn": [-0.57358, -0.81915]},
}  # fmt: skip
N = 10  # pieces of the awning's curve


class Home(houses.House):
    """The house with the wide steps: its posts stand clear of them, and the bays have small panes
    on the second floor only."""

    def set_doors(self, porches):
        super().set_doors(porches)
        if self.row["id"] == BROAD:
            self.groups = [(t, 1.6) for t, _ in self.groups]

    def bay(self, spec):
        old = self.look
        if self.row["id"] == BROAD and spec["floors"] == [2]:
            self.look = old | {"panes": [3, 2, 1, 1]}
        super().bay(spec)
        self.look = old


def wall_of(h):
    """The wall at the street as one sees it, and the metres along the front at its left end."""
    p = h.owner(h.head, sum(h.extent[h.head]) / 2, 1)
    a, b = p.side(h.head)
    mats = h.mats | {"dark": looks.paint("#34322f"), "white": looks.paint("#eeece6")}
    return Wall(h.m, h.xy(*a), h.xy(*b), mats), h.line(p, h.head)[0], p


def bars(h, w, a, b, z, high):
    """A rail with thin bars between two points (metres along the wall, out from it)."""
    long, trim = math.dist(a, b), h.mats["trim"]
    at = lambda t: w.at(a[0] + (b[0] - a[0]) * t, z, a[1] + (b[1] - a[1]) * t)[:2]  # noqa: E731
    p, q = at(0), at(1)
    along = ((q[0] - p[0]) / long, (q[1] - p[1]) / long)
    for low in (0.08, high - 0.08):
        h.m.box(at(0.5), along, (long / 2, 0.035), z + low, z + low + 0.07, trim, bottom=True)
    n = max(1, round(long / 0.2))
    for k in range(n + 1):
        r = 0.05 if k in (0, n) else 0.018
        h.m.box(at(k / n), along, (r, r), z, z + high - (0.0 if r > 0.02 else 0.08), trim)


def balcony(h):
    """The rail round the flat roof of the porch before the door."""
    x0, x1, y0, y1, _, z, _ = fore.rect(h, h.look["porches"][0], h.head)
    w, t0, _ = wall_of(h)
    ends = sorted(h.sign(h.head) * k for k in ((x0, x1) if h.head in "sn" else (y0, y1)))
    a, b = (t - t0 for t in ends)
    out = ((y1 - y0) if h.head in "sn" else (x1 - x0)) - 0.12
    ring = [(a + 0.12, 0.05), (a + 0.12, out), (b - 0.12, out), (b - 0.12, 0.05)]
    for p, q in zip(ring, ring[1:], strict=False):
        bars(h, w, p, q, h.low + z + 0.02, 0.8)


def awning(h, half=1.25, out=2.3, rise=0.5):
    """White metal bent to an arch over the middle door, on two thin posts."""
    w, t0, _ = wall_of(h)
    s, z = h.groups[0][0] - t0, h.low + h.base + 2.35
    line = [(s - half * math.cos(math.pi * k / N), z + rise * math.sin(math.pi * k / N))
            for k in range(N + 1)]  # fmt: skip
    for (a, za), (b, zb) in zip(line, line[1:], strict=False):
        r = [w.at(a, za, out), w.at(b, zb, out), w.at(b, zb, 0), w.at(a, za, 0)]
        h.m.poly(r, w.mats["white"])
        h.m.poly([(x, y, k - 0.04) for x, y, k in r[::-1]], w.mats["white"])
        w.m.poly([w.at(a, za - 0.12, out), w.at(b, zb - 0.12, out), w.at(b, zb, out),
                  w.at(a, za, out)], w.mats["white"])  # fmt: skip
    for t in (s - half + 0.05, s + half - 0.05):
        q = w.at(t, z, out - 0.08)[:2]
        h.m.box(q, h.u, (0.03, 0.03), h.ground(*q) - 0.2, z, w.mats["white"])


def recess(h, half=0.85, high=1.6):
    """The dark opening of the small balcony in the steep gable, with its rail."""
    w, _, p = wall_of(h)
    s, z = w.len / 2, h.low + p.low + 0.7
    w.flat(s - half, s + half, z, z + high, "dark", 0.03)
    for a, b in ((s - half - 0.12, s - half), (s + half, s + half + 0.12)):
        w.flat(a, b, z, z + high, "trim", 0.05)
    w.flat(s - half - 0.12, s + half + 0.12, z + high, z + high + 0.14, "trim", 0.05)
    w.slab(s - half - 0.12, s + half + 0.12, z - 0.14, z, 0.2, "trim", under=True)
    bars(h, w, (s - half, 0.14), (s + half, 0.14), z, 0.75)


def lattice(h, ring):
    """Crossed laths before the dark under a porch, on its free sides, in panels that go down with
    the ground."""
    dark, lath = looks.paint("#34322f"), looks.paint("#eeece6")
    for p, q in zip(ring, ring[1:] + ring[:1], strict=True):
        w = Wall(h.m, p, q, h.mats)
        x, y, _ = w.at(w.len / 2, 0, 0.3)
        x, y = x - h.at[0], y - h.at[1]
        x, y = x * h.u[0] + y * h.u[1], x * h.v[0] + y * h.v[1]
        if any(k.x0 < x < k.x1 and k.y0 < y < k.y1 for k in h.parts):
            continue
        n, z1 = max(1, round(w.len / 1.2)), h.low + h.base - 0.16
        for k in range(n):
            a, b = w.len * k / n + 0.05, w.len * (k + 1) / n - 0.05
            z0 = max(h.ground(*w.at(s, 0)[:2]) for s in (a, b)) + 0.03
            high = z1 - z0
            if high < 0.12:
                continue
            w.m.poly([w.at(a, z0, 0.015), w.at(b, z0, 0.015), w.at(b, z1, 0.015),
                      w.at(a, z1, 0.015)], dark)  # fmt: skip
            for j in range(-int(high / 0.2), int((b - a) / 0.2) + 1):
                c, e = max(0.0, 0.2 * j), min(b - a - 0.03, 0.2 * j + high)
                if e - c < 0.05:
                    continue
                za, zb = z0 + c - 0.2 * j, z0 + e - 0.2 * j
                for s, t, out in ((a + c, a + e, 0.025), (b - c - 0.03, b - e - 0.03, 0.03)):
                    w.m.poly([w.at(s, za, out), w.at(s + 0.03, za, out), w.at(t + 0.03, zb, out),
                              w.at(t, zb, out)], lath)  # fmt: skip


def side_steps(h):
    """The balcony, the lattice, and the walk to the steps at the porch's right end."""
    recess(h)
    lattice(h, h.fronts[0])
    lattice(h, h.fronts[1])
    a, b, door = h.doorway
    w, y = Wall(h.m, a, b, h.mats), h.fronts[0]
    i = "senw".index(h.head)
    f = Wall(h.m, y[i], y[(i + 1) % 4], h.mats)
    s = f.len * h.look["porches"][0]["steps"]
    x, y, _ = f.at(s, 0)
    s = (x - a[0]) * w.u[0] + (y - a[1]) * w.u[1]
    h.doorway = [a, b, w.at(min(s, w.len), 0)[:2]]


def broad(h):
    """The light frieze under the eaves, round the bays too; the shingled face of the pediment; the
    lattice, and a stone pier at each side of the wide steps."""
    p, low, mats = h.main, h.low, h.mats | {"pier": looks.paint("#b5b0a4")}
    for s in "senw":
        if any(q in h.solids for _, _, q in p.next[s]):
            continue
        w = Wall(h.m, h.xy(*p.side(s)[0]), h.xy(*p.side(s)[1]), mats)
        w.slab(0, w.len, low + p.low - 0.45, low + p.low - 0.06, 0.04, "trim")
        for q in h.look["bays"]:
            if h.side_named(q["side"]) != s or q["floors"] != [2]:
                continue
            lo, hi = h.extent[s]
            c = lo + (hi - lo) * q["at"] - h.line(p, s)[0]
            pts = [w.at(c + a, 0, o)[:2] for a, o in fore.outline("canted", q["wide"], q["deep"])]
            for a, b in zip(pts, pts[1:], strict=False):
                f = Wall(h.m, a, b, mats)
                f.slab(0, f.len, low + p.low - 0.45, low + p.low - 0.06, 0.04, "trim")
    lattice(h, h.fronts[0])
    ring, i = h.fronts[1], "senw".index(h.head)
    w = Wall(h.m, ring[i], ring[(i + 1) % 4], mats)
    q = next(q for q in h.parts if q not in h.solids and q.kind.startswith("ridge"))
    z0, z1, mid = low + q.low + 0.1, low + q.top() - 0.17, w.len / 2
    half = (z1 - z0) / fore.ROOFS["gable"]
    w.m.poly([w.at(mid - half, z0, 0.02), w.at(mid + half, z0, 0.02), w.at(mid, z1, 0.02)],
             mats["wall"])  # fmt: skip
    door = h.doorway[2]
    s = (door[0] - ring[i][0]) * w.u[0] + (door[1] - ring[i][1]) * w.u[1]
    for t in (s - 1.72, s + 1.72):
        c = w.at(t, 0, 0.2)[:2]
        h.m.box(c, w.u, (0.2, 0.3), h.ground(*c) - 0.3, low + h.base + 0.03, mats["pier"])


def stack(h, x=6.8, top=11.2):
    """The brick chimney up the middle of the right end, outside the wall."""
    y = h.wall_line(h.main, h.side_named("right"))
    c = h.xy(x, y - 0.29)
    h.m.box(c, h.u, (0.42, 0.3), h.ground(*c) - 0.3, h.low + top, h.mats["chimney"])


def hood_posts(h):
    """Two slender posts under the arched hood."""
    w, t0, _ = wall_of(h)
    s, z = h.groups[0][0] - t0, h.low + h.base
    for t in (s - 0.86, s + 0.86):
        h.m.box(w.at(t, 0, 0.9)[:2], w.u, (0.055, 0.055), z - 0.03, z + 2.34, w.mats["white"])


def gate_rails(h, half=0.78):
    """The steps in the low street wall, as far as the ground falls there, and an iron rail at both
    sides of them."""
    w, t0, _ = wall_of(h)
    spec, (lo, hi) = h.look["fences"][0], h.extent[h.head]
    s, d = lo + (hi - lo) * spec["gate"] - t0, spec["out"]
    iron, stone = looks.paint("#26282a", "metal"), looks.paint(spec["color"], "stone")
    z0, z1 = (h.ground(*w.at(s, 0, d + k)[:2]) for k in (-0.75, 0.75))
    n = round((z0 - z1) / 0.16)
    for k in range(n):
        h.m.box(w.at(s, 0, d - 0.75 + 1.5 * (k + 0.5) / n)[:2], w.u, (0.7, 0.75 / n), z1 - 0.3,
                z0 - (z0 - z1) * k / n, stone)  # fmt: skip
    for t in (s - half, s + half):
        for out, z in ((d - 0.75, z0), (d + 0.75, z1)):
            h.m.box(w.at(t, 0, out)[:2], w.u, (0.025, 0.025), z - 0.2, z + 0.95, iron)
        for up in (0.45, 0.91):
            far, near = w.at(t, z0 + up, d - 0.75), w.at(t, z1 + up, d + 0.75)
            slab(h, w, far, near, iron)


def slab(h, w, p, q, mat, half=0.02, high=0.05):
    """A bar from `p` to `q`, straight out from the wall."""
    x, y = w.u[0] * half, w.u[1] * half
    a, b = ([(e[0] + x * k, e[1] + y * k, e[2]) for e in (p, q)] for k in (-1, 1))
    up = lambda e: (e[0], e[1], e[2] + high)  # noqa: E731
    for ring in ((a[0], a[1], up(a[1]), up(a[0])), (b[1], b[0], up(b[0]), up(b[1])),
                 (up(a[0]), up(a[1]), up(b[1]), up(b[0]))):  # fmt: skip
        h.m.poly(list(ring), mat)


MORE = {RAIL: balcony, AWNING: awning, STEEP: side_steps, BROAD: broad, STACK: stack,
        EDGE: hood_posts, GATE: gate_rails}  # fmt: skip


@cache
def ground():
    """What the seven cover on the ground, those with a frame of their own in it."""
    folder = Path(__file__).parent.parent
    rows = json.loads((folder / "plan.json").read_text())["buildings"]
    table = looks.table(folder)
    mine = [looks.shaped(b, table.get(b["id"])) for b in rows if b["id"] in IDS]
    return unary_union([town.footprint(b | FRAMES.get(b["id"], {})) for b in mine])


def footprint():
    return ground()


def build(m, p):
    road, table = p.shape("road"), looks.table(Path(__file__).parent.parent)
    for b in [q for q in p.d["buildings"] if q["id"] in IDS]:
        name = b["id"]
        known = table[name]
        b = looks.shaped(b, known, known.get("year")) | FRAMES.get(name, {})
        h = Home(m, b, looks.home_mats(b, known), p.z,
                         lambda x, y: road.distance(Point(x, y)))  # fmt: skip
        with m.inferred(looks.guessed(b, known).__contains__):
            fine = p.own.detail(Polygon(b["body"][0][0]).buffer(0))
            h.build(2 if name == BROAD else fine)  # the photograph shows its small panes
        if name in MORE:
            with m.inferred():
                MORE[name](h)
        if h.doorway:
            p.homes.append((name, *h.doorway))
        p.fronts += h.fronts
