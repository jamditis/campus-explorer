"""Houses that the kit builds from their looks (looks/-5_-3.json), each with what a look cannot say.
The house at the edge of the town, of which the scan has only a piece: its whole roof and the way it
stands are measured on the aerial of 2020, and so is the way that the house with the steep gable
stands. Seen in the street in October 2026: the black iron rail on a flat porch and the arched
glass, side windows and transom of the door under it, the flat canopy on lacy iron posts, the small
balcony under an arch in a gable, the lattice under a porch with its steps at the right end, the
chimneys up the outside of two houses, the shutters in a gable, and in the views of 2018 to 2024 the
garage doors of many panes, the belt line, the arched hood and the iron rails at a street wall. From
the air: the skylights, the thin chimney, the shutters of the upper windows on a gambrel, the row of
small windows in a garage door. The house with the wide steps, its frieze, its dark pediment and its
small panes are on a photograph of 1978-79. Two walks of red brick, seen in the street in October
2026. UNVERIFIED: the sizes of all these, and how the balcony
lies behind its gable."""

import json
import math
from contextlib import contextmanager
from functools import cache
from pathlib import Path

import build as town
import houses
import looks
import porches as fore
import sides
from facade import Wall
from frontwalks import REACH, wide
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

EDGE, STEEP, RAIL, AWNING = "s-717_-442", "s-692_-345", "s-694_-402", "s-649_-434"
BROAD, STACK, GATE = "s-644_-323", "s-670_-416", "s-652_-469"
CLOSED, FLAT = "s-709_-423", "s-680_-352"
TALL, GAMBREL, PANES, ROWS = "s-660_-423", "s-704_-337", "s-651_-340", "s-706_-455"
IDS = (EDGE, STEEP, RAIL, AWNING, BROAD, STACK, GATE, TALL, GAMBREL, PANES, ROWS, CLOSED, FLAT)
FRAMES = {
    EDGE: {"at": [-716.98, -448.47], "turn": [0.5, 0.86603], "chimneys": [],
           "parts": [[0, 9.7, 2.5, 11.3, "ridge_x", 5.7, 0.75],
                     [5.8, 9.2, 0, 2.5, "flat", 5.3, 0]]},
    STEEP: {"at": [-691.32, -332.03], "turn": [-0.57358, -0.81915]},
}  # fmt: skip


class Home(houses.House):
    """The house with the wide steps: its posts stand clear of them, and the bays have small panes
    on the second floor only."""

    @contextmanager
    def painted(self, spec):
        """A closed porch and a bay window have no shutters."""
        with super().painted(spec):
            if spec and (spec.get("kind") == "enclosed" or "shape" in spec):
                self.mats = {k: v for k, v in self.mats.items() if k != "shutter"}
            yield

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
    mats = h.mats | {
        "dark": looks.paint("#34322f"),
        "white": looks.paint("#eeece6"),
        "iron": looks.paint("#1f2123", "metal"),
        "glass": h.mats["glass"],
    }
    return Wall(h.m, h.xy(*a), h.xy(*b), mats), h.line(p, h.head)[0], p


def bars(h, w, a, b, z, high, mat="trim"):
    """A rail with thin bars between two points (metres along the wall, out from it)."""
    long, trim = math.dist(a, b), w.mats[mat]
    at = lambda t: w.at(a[0] + (b[0] - a[0]) * t, z, a[1] + (b[1] - a[1]) * t)[:2]  # noqa: E731
    p, q = at(0), at(1)
    along = ((q[0] - p[0]) / long, (q[1] - p[1]) / long)
    for low in (0.08, high - 0.08):
        h.m.box(at(0.5), along, (long / 2, 0.035), z + low, z + low + 0.07, trim, bottom=True)
    n = max(1, round(long / 0.2))
    for k in range(n + 1):
        r = 0.05 if k in (0, n) else 0.018
        h.m.box(at(k / n), along, (r, r), z, z + high - (0.0 if r > 0.02 else 0.08), trim)


def round_head(w, s, z, r, mat, out, n=8):
    """A half circle on the wall over (s, z)."""
    w.m.poly([w.at(s + r * math.cos(math.pi * k / n), z + r * math.sin(math.pi * k / n), out)
              for k in range(n + 1)], w.mats[mat])  # fmt: skip


def leaf(h):
    """How far a door's leaf lies out from a wall of wood: near the route it stands in a hole."""
    return -0.05 if h.fine > 1 else 0.042


def entry(h):
    """The black door: an arched glass behind ironwork, a window at each side, a transom."""
    (w, t0, _), o = wall_of(h), leaf(h)
    s, z = h.groups[0][0] - t0, h.low + h.base
    w.flat(s - 0.25, s + 0.25, z + 0.35, z + 1.55, "glass", o + 0.01)
    round_head(w, s, z + 1.55, 0.25, "glass", o + 0.01)
    for k in range(-1, 2):
        w.flat(s + 0.12 * k - 0.008, s + 0.12 * k + 0.008, z + 0.35, z + 1.6, "iron", o + 0.018)
    for q in (0.65, 0.95, 1.25, 1.55):
        w.flat(s - 0.25, s + 0.25, z + q, z + q + 0.016, "iron", o + 0.018)
    for a in (s - 0.98, s + 0.62):
        w.flat(a - 0.06, a + 0.42, z, z + 2.12, "trim", 0.04)
        w.flat(a, a + 0.36, z + 0.5, z + 2.02, "glass", 0.05)
        for q in (0.88, 1.26, 1.64):
            w.flat(a, a + 0.36, z + q, z + q + 0.024, "trim", 0.055)
    w.flat(s - 1.04, s + 1.04, z + 2.12, z + 2.55, "trim", 0.04)
    w.flat(s - 0.98, s + 0.98, z + 2.2, z + 2.48, "glass", 0.05)
    for k in range(1, 8):
        q = s - 0.98 + 1.96 * k / 8
        w.flat(q - 0.012, q + 0.012, z + 2.2, z + 2.48, "trim", 0.055)


def balcony(h):
    """The iron rail round the flat roof of the porch before the door."""
    entry(h)
    x0, x1, y0, y1, _, z, _ = fore.rect(h, h.look["porches"][0], h.head)
    w, t0, _ = wall_of(h)
    ends = sorted(h.sign(h.head) * k for k in ((x0, x1) if h.head in "sn" else (y0, y1)))
    a, b = (t - t0 for t in ends)
    out = ((y1 - y0) if h.head in "sn" else (x1 - x0)) - 0.12
    ring = [(a + 0.12, 0.05), (a + 0.12, out), (b - 0.12, out), (b - 0.12, 0.05)]
    for p, q in zip(ring, ring[1:], strict=False):
        bars(h, w, p, q, h.low + z + 0.02, 0.8, "iron")


def canopy(h, half=1.1, out=1.5):
    """A flat white canopy on lacy iron posts, the side light of the door, the cooler in the small
    window over it, the darker brick round the corner, the thin chimney at the peak."""
    w, t0, p = wall_of(h)
    s, z = h.groups[0][0] - t0, h.low + h.base + 2.3
    w.slab(s - half, s + half, z, z + 0.14, out, "white", under=True)
    for t in (s - half + 0.07, s + half - 0.27):
        foot = min(h.ground(*w.at(t, 0, out - 0.08)[:2]), h.low + h.base) - 0.05
        for d in (0.0, 0.2):
            h.m.box(w.at(t + d, 0, out - 0.08)[:2], w.u, (0.012, 0.012), foot, z, w.mats["iron"])
        n = max(1, round((z - foot) / 0.22))
        for k in range(n):  # the scrolls between the two bars, as crossed strips
            c, e = foot + (z - foot) * k / n, foot + (z - foot) * (k + 1) / n
            for q, r in ((c, e), (e, c)):
                ring = [
                    w.at(t, q, out - 0.08),
                    w.at(t, q + 0.02, out - 0.08),
                    w.at(t + 0.2, r + 0.02, out - 0.08),
                    w.at(t + 0.2, r, out - 0.08),
                ]
                h.m.poly(ring, w.mats["iron"])
                h.m.poly(ring[::-1], w.mats["iron"])
    a = s + 0.68
    w.flat(a - 0.05, a + 0.45, h.low + h.base, h.low + h.base + 2.12, "trim", 0.03)
    w.flat(a, a + 0.4, h.low + h.base + 0.3, h.low + h.base + 2.05, "glass", 0.04)
    up = h.low + h.base + h.storey(p) + 1.22
    w.slab(s - 0.6, s - 0.05, up, up + 0.38, 0.3, "white", under=True)
    e = p.side(h.side_named("left"))
    f = Wall(h.m, h.xy(*e[0]), h.xy(*e[1]), h.mats)
    f.flat(f.len - 1.5, f.len, h.low + h.base, h.low + p.low - 0.1, "wall", 0.02)
    c = h.xy((p.x0 + p.x1) / 2, (p.y0 + p.y1) / 2)
    h.m.box(c, h.u, (0.2, 0.2), h.low + p.top() - 0.4, h.low + p.top() + 0.8, h.mats["chimney"])


def recess(h, half=0.85, high=1.6):
    """The dark opening of the small balcony in the steep gable, with its rail."""
    w, _, p = wall_of(h)
    s, z = w.len / 2, h.low + p.low + 0.7
    top = z + high - half
    w.flat(s - half, s + half, z, top, "dark", 0.03)
    round_head(w, s, top, half, "dark", 0.03)
    for a, b in ((s - half - 0.12, s - half), (s + half, s + half + 0.12)):
        w.flat(a, b, z, top, "trim", 0.05)
    sides.ring(w, s, top, half, 0.12, "trim", out=0.05)
    w.slab(s - half - 0.12, s + half + 0.12, z - 0.14, z, 0.2, "trim", under=True)
    bars(h, w, (s - half, 0.14), (s + half, 0.14), z, 0.75)
    bars(h, w, (s - half, 0.08), (s + half, 0.08), z + high + 0.16, 0.34)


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


def side_steps(h, share=0.85, half=0.75):
    """The balcony, the lattice, the balustrade round the porch with its gap, and the steps with
    white rails at the front's right end, with the walk to them."""
    recess(h)
    for ring in h.fronts:
        lattice(h, ring)
    a, b, _ = h.doorway
    w = Wall(h.m, a, b, h.mats)
    pieces = {p.piece: p for p in h.parts if getattr(p, "piece", "")}
    front, side, corner = (pieces[k] for k in ("front", "side", "corner"))
    x, y0, y1, y2 = front.x1 - 0.37, corner.y0 + 0.37, front.y0, front.y1 - 0.37
    mid = y0 + (y2 - y0) * share
    white, z = looks.paint("#f1efe9"), h.low + h.base
    runs = [((side.x0 + 0.37, y0), (x, y0)), ((x, y0), (x, y1)), ((x, y1), (x, mid - half)),
            ((x, mid + half), (x, y2))]  # fmt: skip
    for p, q in runs:
        f = Wall(h.m, h.xy(*p), h.xy(*q), h.mats | {"white": white})
        if f.len > 0.3:
            bars(h, f, (0, 0), (f.len, 0), z, 0.9, "white")
    old = h.mats
    h.mats = old | {"trim": white, "steps": looks.paint("#8f8f8b")}
    fore.steps(h, (x + 0.12, mid), h.head, half, 0.0, 1.1)
    h.mats = old
    x, y = h.xy(x + 0.12, mid)
    s = (x - a[0]) * w.u[0] + (y - a[1]) * w.u[1]
    h.doorway = [a, b, w.at(min(s, w.len), 0)[:2]]


def diamonds(h):
    """Crossed bars in the narrow sashes of the wide window over the steps."""
    w, t0, p = wall_of(h)
    lo, hi = h.extent[h.head]
    at, _, more = h.look["windows"]["front"]["2"][0]
    s, z = lo + (hi - lo) * at - t0, h.low + h.base + h.storey(p) + 0.75
    half, leaf = more["w"] / 2, more["w"] * 0.23
    for a in (s - half, s + half - leaf):
        for k in range(4):
            c, e = z + 0.05 + 0.35 * k, z + 0.05 + 0.35 * (k + 1)
            for q, r in ((c, e), (e, c)):
                w.m.poly([w.at(a + 0.04, q, -0.02), w.at(a + leaf - 0.04, r, -0.02),
                          w.at(a + leaf - 0.04, r + 0.02, -0.02), w.at(a + 0.04, q + 0.02, -0.02)],
                         w.mats["trim"])  # fmt: skip


def broad(h):
    """The diamond panes; the light frieze under the eaves, round the bays too; the shingled face of
    the pediment; the lattice, and a stone pier at each side of the wide steps."""
    diamonds(h)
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


def stack(h, x=6.8, top=11.2, name="right", half=0.42):
    """A brick chimney up the outside of a side wall, from the ground."""
    s = h.side_named(name)
    y, way = h.wall_line(h.main, s), sum(fore.OUT[s])
    q, size = (
        ((x, y + way * 0.29), (half, 0.3)) if s in "sn" else ((y + way * 0.29, x), (0.3, half))
    )
    c = h.xy(*q)
    h.m.box(c, h.u, size, h.ground(*c) - 0.3, h.low + top, h.mats["chimney"])


def tall_stack(h):
    """The big chimney near the front of the left wall, and two skylights in the low roof behind."""
    stack(h, 4.75, 11.0, "left", 0.65)
    p = min(h.solids, key=lambda q: q.low)
    for y in (p.y0 + 1.6, p.y1 - 2.4):
        a, b = p.x0 + 0.9, p.x0 + 1.9
        h.face([(x, y + d, p.z(x, y + d) + 0.06) for x, d in ((a, 0), (b, 0), (b, 0.8), (a, 0.8))],
               "glass")  # fmt: skip


def dormer_shutters(h):
    """Dark shutters beside the windows of the wide dormer to the street."""
    for spec in h.look["dormers"]:
        if spec["side"] != "front":
            continue
        x0, x1, y0, y1, s, top = h.dormer_row(spec)
        at, sign = {"s": y0, "n": y1, "w": x0, "e": x1}[s], h.sign(s)
        a, b = sorted(sign * k for k in ((x0, x1) if s in "sn" else (y0, y1)))
        ends = [(sign * t, at) if s in "sn" else (at, sign * t) for t in (a, b)]
        w = Wall(h.m, h.xy(*ends[0]), h.xy(*ends[1]), h.mats)
        half, z1 = min(0.9, w.len - 0.6) / 2, h.low + top - 0.47
        for t in (w.len / 2 - half - 0.47, w.len / 2 + half + 0.12):
            w.slab(t, t + 0.35, z1 - 1.3, z1, 0.05, "shutter")


def gable_shutters(h):
    """White shutters beside the pair in the front gable."""
    w, t0, p = wall_of(h)
    lo, hi = h.extent[h.head]
    s = lo + (hi - lo) * h.look["windows"]["front"]["attic"][0][0] - t0
    z = h.low + p.low + 0.4
    for t in (s - 0.75 - 0.12 - 0.4, s + 0.75 + 0.12):
        w.slab(t, t + 0.4, z, min(z + 1.15, h.low + p.top() - 1.0), 0.05, "shutter")


def lights(h, cols, rows, low=0.0, high=1.0, tone="#3a4148"):
    """Panes in white bars on the garage doors, over the share `low` ... `high` of their height."""
    w, t0, _ = wall_of(h)
    w.mats |= {"pane": looks.paint(tone, "metal")}
    lo, hi = h.extent[h.head]
    for at, kind, more in sides.row_of(h.look, "front", 1):
        wide, tall, _, _ = sides.size(kind, more)
        s, z = lo + (hi - lo) * at - t0, h.low + h.base
        z0, dx, dz = z + 0.08 + (tall - 0.16) * low, (wide - 0.1) / cols, (tall - 0.16) / rows
        dz *= high - low
        if rows > 1:  # the frames hide the joints of the leaf
            w.flat(s - wide / 2, s + wide / 2, z, z + tall, "trim", leaf(h) + 0.015)
        for i in range(cols):
            for j in range(rows):
                a, c = s - wide / 2 + 0.05 + dx * i, z0 + dz * j
                w.flat(a + 0.035, a + dx - 0.035, c + 0.035, c + dz - 0.035, "pane", leaf(h) + 0.02)


def edge_house(h):
    """The white belt between the floors, the chimney at the right end, and two slender posts under
    the arched hood."""
    p = h.main
    for q in "senw":
        if not any(k in h.solids for _, _, k in p.next[q]):
            f = Wall(h.m, h.xy(*p.side(q)[0]), h.xy(*p.side(q)[1]), h.mats)
            z = h.low + h.base + h.storey(p)
            f.slab(0, f.len, z - 0.02, z + 0.16, 0.04, "trim")
    stack(h, 8.2, 11.0)
    w, t0, _ = wall_of(h)
    s, z = h.groups[0][0] - t0, h.low + h.base
    for t in (s - 0.86, s + 0.86):
        h.m.box(w.at(t, 0, 0.9)[:2], w.u, (0.055, 0.055), z - 0.03, z + 2.34, w.mats["white"])


def gate_rails(h, half=0.78):
    """The steps in the low street wall, as far as the ground falls there, an iron rail at both
    sides of them, and the corner boards of the cross wing."""
    cross = next(p for p in h.parts if p.kind == "ridge_y")
    for side in "sn":  # the boards where the wing's wall meets the house's
        y = h.wall_line(cross, side)
        for x in (cross.side(side)[0][0], cross.side(side)[1][0]):
            h.m.box(h.xy(x, y), h.u, (0.09, 0.05), h.low + h.base, h.low + cross.low - 0.1,
                    h.mats["trim"])  # fmt: skip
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


def brick_walk(h, p):
    """Red brick over the walk from the door straight out to the pavement."""
    a, b, door = h.doorway
    way = ((b[1] - a[1]) / math.dist(a, b), (a[0] - b[0]) / math.dist(a, b))
    ray = LineString([door, (door[0] + way[0] * REACH, door[1] + way[1] * REACH)])
    hit = ray.intersection(p.shape("pave"))
    if hit.is_empty:
        return
    porch = [Polygon(q).buffer(0).intersection(ray) for q in h.fronts]
    near = max((Point(door).hausdorff_distance(g) for g in porch if not g.is_empty), default=0.0)
    far, half = Point(door).distance(hit), wide(h.row["id"]) / 2
    n = max(1, round((far - near) / 0.8))
    at = lambda d, s: (door[0] + way[0] * d - way[1] * s, door[1] + way[1] * d + way[0] * s)  # noqa: E731
    cuts = [near + (far - near) * k / n for k in range(n + 1)]
    for c, d in zip(cuts, cuts[1:], strict=False):
        ring = Polygon([at(c, -half), at(d, -half), at(d, half), at(c, half)])
        town.lay(h.m, ring, looks.material("brick", "#8a4636"), lambda x, y: p.z(x, y) + 0.03, p.up)


MORE = {RAIL: balcony, AWNING: canopy, STEEP: side_steps, BROAD: broad, STACK: stack,
        EDGE: edge_house, GATE: gate_rails, TALL: tall_stack, CLOSED: gable_shutters,
        GAMBREL: dormer_shutters, PANES: lambda h: lights(h, 6, 5, tone="#7d7a88"),
        ROWS: lambda h: lights(h, 8, 1, 0.72)}  # fmt: skip


@cache
def ground():
    """What these cover on the ground, those with a frame of their own in it."""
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
                if name in (AWNING, STACK):
                    brick_walk(h, p)
        if h.doorway:
            p.homes.append((name, *h.doorway))
        p.fronts += h.fronts
