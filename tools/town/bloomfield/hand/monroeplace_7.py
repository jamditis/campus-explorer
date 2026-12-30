"""The ten frame houses on the south side of Monroe Place, drawn by the kit's House as their looks
say
(looks/1_-1.json), with what a look cannot say: mansards with their dormers, round windows with
hoods, the scallops of a bargeboard, sawn scrollwork, dentils, porches that turn a corner.
From the Bloomfield Green nomination of 1977: storeys, roof forms, bays, side doors, sash, window
heads,
porches, brackets, dentils, bargeboard. From the survey: outlines and heights. UNVERIFIED: colours,
how many
dormers, on which side a porch turns, the exact shapes of brackets and scrolls, windows of the flanks."""  # noqa: E501

import math
from pathlib import Path

import build as town
import fronts
import houses
import looks
import porches as fore
import sides
from facade import Wall
from openings import Face, arch
from shapely.affinity import affine_transform
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

RAFTERS, BRACKETS, GOTHIC, TALL, ARCHED, DECKED, LOW, SHINGLED, WING, SMALL = (
    f"12891322{k}" for k in range(59, 69))  # fmt: skip
IDS = {RAFTERS, BRACKETS, GOTHIC, TALL, ARCHED, DECKED, LOW, SHINGLED, WING, SMALL}
FRAMES = {  # the plan has these as plain blocks; x runs east along the back, y north to the street
    DECKED: ((250.08, -15.58), (0.9964, -0.0847), [[0.3, 7.2, 0.0, 12.0, "flat", 6.35, 0.0]]),
    TALL: ((221.19, -16.45), (0.9953, -0.0966),
           [[0.0, 6.93, 4.0, 15.9, "flat", 6.5, 0.0], [0.0, 4.9, 0.0, 4.0, "flat", 4.9, 0.0]]),
    SMALL: ((309.76, -23.02), (0.9964, -0.0847),
            [[0.0, 6.84, 6.0, 14.1, "flat", 7.05, 0.0], [0.0, 6.84, 0.0, 6.0, "flat", 7.0, 0.0]]),
}  # fmt: skip
# (height, how far inside the eaves) of each break of a mansard, and its dormers by side
MANSARDS = {
    DECKED: ([(9.55, 1.6)], -0.3, {"n": (0.27, 0.73), "e": (0.3, 0.7), "w": (0.3, 0.7)}),
    TALL: ([(9.75, 0.75), (10.55, 2.6)], 0.0,
           {"n": (0.27, 0.73), "e": (0.2, 0.5, 0.8), "w": (0.2, 0.5, 0.8)}),
    SMALL: ([(9.8, 0.7), (10.12, 1.8)], 0.0, {"n": (0.5,), "e": (0.27, 0.73), "w": (0.27, 0.73)}),
}  # fmt: skip
# porches as boxes: (a roof's row, its open sides); the first has the steps before the front doors
GALLERIES = {
    DECKED: [([0.2, 8.95, 11.88, 15.4, "flat", 3.5, 0.0], "nwe"), ([7.08, 8.95, 4.6, 11.88,
    "flat", 3.5, 0.0], "es")],
    ARCHED: [([0.1, 8.1, 13.65, 16.5, "shed_s", 3.5, 0.2], "new")],
    WING: [([3.5, 10.9, 13.65, 16.5, "flat", 4.1, 0.0], "ne"), ([0.1, 3.5, 12.15, 16.5, "flat",
    4.1, 0.0], "nw")],
}  # fmt: skip
SCROLLED = {RAFTERS: (0,), BRACKETS: (1,), GOTHIC: (0,), SMALL: (0,)}  # which open porches have sawn brackets


class Old(houses.House):
    """A house whose arched windows have their own round heads, with a hood or without;
    `covered`: its
    porch is drawn below, so that its doors need no step."""

    covered = False

    def sill_steps(self, groups):
        if not self.covered:
            super().sill_steps(groups)

    def roof(self, p):
        """Level eaves high over a side porch stand out as the others do (the kit drops them)."""
        for q in self.solids:
            for s in houses.RISES[q.kind]:
                if q.over[s] or not q.next[s] or any(n[2].top() > q.low - 0.8 for n in q.next[s]):
                    continue
                edge = {"s": "y0", "n": "y1", "w": "x0", "e": "x1"}[s]
                setattr(q, edge, getattr(q, edge) + (houses.OVER if s in "ne" else -houses.OVER))
                q.low, q.over[s] = q.low - q.rise * houses.OVER, houses.OVER
        super().roof(p)

    def row_on(self, p, s, name, floor, t0, length):
        row = super().row_on(p, s, name, floor, t0, length)
        a, b = p.side(s)
        k0 = (t0 - self.line(p, s)[0]) / math.dist(a, b)
        k1 = k0 + length / math.dist(a, b)
        a, b = ((a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k) for k in (k0, k1))
        eaves = p.low - 0.05 if p.kind == "flat" else min(p.z(*a), p.z(*b))
        high = (eaves - self.base) / max(1, self.floors(p))
        z0 = self.base + high * (floor - 1)
        w = Face(self.m, self.xy(*a), self.xy(*b), self.mats)
        for m, kind, more in row:
            if kind != "arch":
                continue
            wide, tall, sill, _ = sides.size(kind, more)
            foot, head = z0 + sill, min(z0 + sill + tall, z0 + high - 0.3)
            x, y = a[0] + (b[0] - a[0]) * m / length, a[1] + (b[1] - a[1]) * m / length
            behind = [
                0.0 if q not in self.solids and head < q.z(x, y) - 0.1 else q.z(x, y)
                for c, d, q in p.next[s]
                if c < (x if s in "sn" else y) < d
            ]  # an open porch hides nothing under its roof
            if (
                foot > max(behind, default=0.0) + 0.1
                and wide / 2 + 0.2 < m < length - wide / 2 - 0.2
            ):
                self.headed(w, m, foot, wide, head - foot, more.get("shutters", True))
        return [r for r in row if r[1] != "arch"]

    def attic(self, w, name, t0, z, eaves, peak, s):
        rows = (self.look.get("windows") or {}).get(name)
        row = sides.items(rows.get("attic") or []) if isinstance(rows, dict) else []
        if not any(r[1] == "arch" for r in row):
            return super().attic(w, name, t0, z, eaves, peak, s)
        lo, hi = self.extent[s]
        f = Face(w.m, w.at(0, 0)[:2], w.at(w.len, 0)[:2], self.mats)
        for at, _, more in row:
            wide, m = more.get("w", 0.8), lo + (hi - lo) * at - t0
            if wide / 2 < m < w.len - wide / 2:
                self.headed(f, m, eaves + more.get("sill", 0.4), wide, more.get("h", 1.3),
                            more.get("shutters", True))  # fmt: skip
        return None

    def headed(self, w, m, z0, wide, tall, shutters=True):
        """A window with a round head laid on the wall: glass, casing, hood, sill, 2/2 bars, and
        shutters where the look has them."""
        z0, half, head = z0 + self.low, wide / 2, self.look.get("heads")
        top = z0 + tall
        spring, glass = top - half, Polygon(arch(m, half, z0, top))
        case = glass.buffer(0.1, join_style="mitre", mitre_limit=2)
        w.sheet(glass, "glass", 0.02)
        w.raised(case.difference(glass), "trim", 0.05)
        if head:
            hood = glass.buffer(0.2, join_style="mitre", mitre_limit=2).difference(case)
            w.raised(hood.intersection(box(m - 2, spring - 0.12, m + 2, top + 1)), "trim", 0.14)
        w.slab(m - half - 0.15, m + half + 0.15, z0 - 0.12, z0, 0.09, "trim")
        mid, (cols, *_) = (z0 + top) / 2, self.look.get("panes", [2, 1, 2, 1])
        bars = [box(m - half, mid - 0.03, m + half, mid + 0.03)]
        bars += [box(m - 0.015, z0, m + 0.015, top)] if cols > 1 else []
        w.sheet(unary_union(bars).intersection(glass), "frame", 0.035)
        if shutters and "shutter" in self.mats:
            for a in (m - half - 0.15 - half, m + half + 0.15):
                w.slab(a, a + half, z0 - 0.05, top - 0.1, 0.06, "shutter")

    def both(self, pts, mat):
        """A thin board, seen from both sides."""
        self.face(pts, mat)
        self.face(pts[::-1], mat)


class Covered(Old):
    covered = True


def lawn(m, p, b):
    """Grass on what the plan's outline holds and the house leaves free."""
    (x, y), (ux, uy), parts = FRAMES[b["id"]]
    shape = unary_union([box(q[0], q[2], q[1], q[3]) for q in parts]).buffer(
        -0.45, join_style="mitre"
    )
    free = Polygon(b["body"][0][0]).difference(affine_transform(shape, [ux, -uy, uy, ux, x, y]))
    for g in getattr(free, "geoms", [free]):
        if g.area > 0.05:
            town.lay(m, g, town.GROUND["lawn"], p.z, p.up)


def build(m, p):
    table, road = looks.table(Path(__file__).parents[1]), p.shape("road")
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        name, known = b["id"], table[b["id"]]
        if name in FRAMES:
            lawn(m, p, b)
            at, turn, parts = FRAMES[name]
            b = b | {"at": at, "turn": turn, "parts": parts}
        row = looks.shaped(b, known)
        if name in GALLERIES:  # their porches are drawn below
            row = row | {"says": row["says"] | {"porches": [{"kind": "none"}]}}
        h = (Covered if name in GALLERIES else Old)(m, row, looks.home_mats(row, known), p.z,
                lambda x, y: road.distance(Point(x, y)))  # fmt: skip
        with m.inferred(looks.guessed(row, known).__contains__):
            h.build(p.own.detail(Point(b["at"])))
        with m.inferred():
            extras(h, name, known)


def extras(h, name, known):
    for q in h.solids:
        for s in houses.SIDES:
            if any(n[2] in h.solids for n in q.next[s]):
                continue
            a, c = q.side(s)
            w = Wall(h.m, h.xy(*a), h.xy(*c), h.mats)
            for k in known.get("cornices", []):
                if h.name_of(s) in k.get("sides", ["front"]):
                    fronts.cornice(w, k, h.low + q.low, 2)
                    if name == SMALL:
                        dentils(w, h.low + q.low - k["high"] * 0.35, k["deep"] * 0.35)
    if name in MANSARDS:
        mansard(h, h.main, *MANSARDS[name], looks.material(*known["walls"]["top"]))
    if name in GALLERIES:
        spec = next(q for q in known["porches"] if q["kind"] == "open")
        with h.painted(spec):
            gallery(h, GALLERIES[name], spec)
    if name == GOTHIC: print("PARTS", [(q.x0,q.x1,q.y0,q.y1,q.kind,q.low, q in h.solids) for q in h.parts], [e for e in dir(h) if "porch" in e])
    for k in SCROLLED.get(name, ()):
        spec = [q for q in known["porches"] if q["kind"] != "stoop"][k]
        scrollwork(h, [q for q in h.parts if q not in h.solids][k], spec)
    if name == GOTHIC:
        bargeboard(h, h.main)
    if name == SHINGLED:
        lantern(h, h.main)


def lantern(h, q, half=1.0, high=1.35):
    """The small square lantern on a low roof, near its front (seen in the street, October 2026)."""
    x, y, foot = (q.x0 + q.x1) / 2, q.y1 - 2.6, q.top() - 0.8
    top = q.top() + high
    ring = lambda r: [(x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r)]  # noqa: E731
    for k in range(4):
        a, b, c, d = (ring(r)[(k + j) % 4] for r in (half, half + 0.25) for j in (0, 1))
        w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
        w.flat(0, w.len, h.low + foot, h.low + top, "wall")
        for s in (0.3, 1.05):
            w.flat(s - 0.05, s + 0.7, h.low + top - 1.15, h.low + top - 0.2, "trim", 0.02)
            w.flat(s, s + 0.65, h.low + top - 1.1, h.low + top - 0.25, "glass", 0.03)
        h.face([(*a, top), (*b, top), (*d, top), (*c, top)], "trim")
        h.face([(*c, top), (*d, top), (*d, top + 0.12), (*c, top + 0.12)], "trim")
        h.face([(*c, top + 0.12), (*d, top + 0.12), (x, y, top + 0.5)], "roof")


def mansard(h, q, breaks, back, dormers, slope):
    """Steep slopes from the eaves up to a deck, with dormers on the sides that one sees."""
    z0, e = q.low + 0.05, 0.15
    h.mats = h.mats | {"slope": ("shingle", "roof_" + slope[2][1:], slope[2])}
    ring = lambda d: [(q.x0 + d, q.y0 + d), (q.x1 - d, q.y0 + d),  # noqa: E731
                      (q.x1 - d, q.y1 - d), (q.x0 + d, q.y1 - d)]  # fmt: skip
    low, z = ring(-e), z0
    for n, (z1, d) in enumerate(breaks):
        top = ring(d)
        for k in range(4):
            j = (k + 1) % 4
            h.face(
                [(*low[k], z), (*low[j], z), (*top[j], z1), (*top[k], z1)], "roof" if n else "slope"
            )
            if len(breaks) > 1 and not n:  # the moulding at the break
                a, c = h.xy(*top[k]), h.xy(*top[j])
                Wall(h.m, a, c, h.mats).slab(-0.08, math.dist(a, c) + 0.08, h.low + z1 - 0.12,
                                             h.low + z1 + 0.04, 0.1, "trim", back=-0.1)  # fmt: skip
        low, z = top, z1
    h.face([(*t, z) for t in low], "roof")
    for s, places in dormers.items():
        a, c = q.side(s)
        for at in places:
            w = Wall(h.m, h.xy(*a), h.xy(*c), h.mats)
            dormer(h, w, at, h.low + z0, back, h.row["id"] == TALL)


def dormer(h, w, at, z, back, round_=False):
    """A small box before the slope with its window, under a flat hood."""
    s, half, foot, head = w.len * at, 0.68, z + 0.3, z + 2.15
    w.slab(s - half, s + half, foot, head, back, "wall", back=-1.6, under=False)
    w.slab(s - half - 0.12, s + half + 0.12, head, head + 0.14, back + 0.16, "trim", back=-1.75)
    a, b = (w.at(s + k, 0, back)[:2] for k in (-half, half))
    if round_:
        return h.headed(Face(h.m, a, b, h.mats), half, foot + 0.25 - h.low, 0.7, 1.35)
    front = Wall(h.m, a, b, h.mats)
    sides.flat_window(front, half, foot + 0.3, 0.85, 1.35, h.look)


def dentils(w, z, out):
    n = round(w.len / 0.3)
    for k in range(n):
        s = w.len * (k + 0.5) / n
        w.slab(s - 0.07, s + 0.07, z - 0.14, z, out + 0.09, "trim")


def edge_lines(q, open_):
    """The ends of a porch's open sides, 0.25 m inside its roof, as the kit's porches have them."""
    i = {s: 0.25 if s in open_ else 0.0 for s in houses.SIDES}
    x0, x1, y0, y1 = q.x0 + i["w"], q.x1 - i["e"], q.y0 + i["s"], q.y1 - i["n"]
    return {"s": ((x0, y0), (x1, y0)), "e": ((x1, y0), (x1, y1)), "n": ((x1, y1), (x0, y1)),
            "w": ((x0, y1), (x0, y0))}  # fmt: skip


def gallery(h, boxes, spec):
    """A porch of several boxes, open from one to the next: floor, roof, posts, rails and steps."""
    for k, (row, open_) in enumerate(boxes):
        q = houses.Part(row)
        line = edge_lines(q, open_)
        h.roof(q)
        ring = [h.xy(*line[s][0]) for s in "senw"]
        h.m.prism(
            ring, min(h.ground(*c) for c in ring) - 0.3, h.low + 0.43, h.mats["base"], top=False
        )
        h.m.prism(ring, h.low + 0.43, h.low + h.base, h.mats["floor"], bottom=True)
        top = lambda x, y, q=q: (q.low if q.kind == "flat" else q.z(x, y)) - 0.1  # noqa: E731
        for s in open_:
            (ax, ay), (bx, by) = line[s]
            long = math.dist(*line[s])
            start = h.sign(s) * (ax if s in "sn" else ay)
            ways = [(t - start, half) for t, half in h.groups] if (k, s) == (0, h.head) else []
            if ways and "steps" in spec:  # elsewhere than before the door; the walk goes there too
                wide = sum(math.dist(*edge_lines(houses.Part(b), o)[s]) for b, o in boxes)
                t = spec["steps"] * wide
                ways = [(t, 0.8)]
                x = ax + (bx - ax) * t / long
                h.doorway = [*h.doorway[:2], h.xy(x, h.main.side("n")[0][1])]
            fore.bay(h, line[s], s, *fore.spaced(long, ways, ways, 2.5), h.base, top, spec)
            for t, half in ways:
                fore.steps(h, (ax + (bx - ax) * t / long, ay + (by - ay) * t / long), s, half - 0.1)


def scrollwork(h, q, spec):
    """Sawn brackets in the corners between the posts of a porch and its beam."""
    shut = max(houses.SIDES, key=lambda s: sum(b - a for a, b, _ in q.next[s]))
    open_ = [s for s in houses.SIDES if s != shut]
    out = {"s": "n", "n": "s", "e": "w", "w": "e"}[shut]
    for s in open_:
        a, b = edge_lines(q, open_)[s]
        long = math.dist(a, b)
        start = h.sign(s) * (a[0] if s in "sn" else a[1])
        doors = [(t - start, half) for t, half in h.groups] if s == out == h.head else []
        doors = [(t, half) for t, half in doors if -0.3 < t < long + 0.3]
        ways = doors or [(long / 2, fore.FREE)]
        cuts, _ = fore.spaced(long, ways, ways, long / spec["bays"] if "bays" in spec else 2.5)
        cuts = (
            cuts
            if s == out
            else [
                long * k / max(1, round(long / 2.6)) for k in range(max(1, round(long / 2.6)) + 1)
            ]
        )
        u, z = ((b[0] - a[0]) / long, (b[1] - a[1]) / long), q.low - 0.32
        inner = (-fore.OUT[s][0] * 0.12, -fore.OUT[s][1] * 0.12)
        for cut in cuts:
            for way in (1, -1):
                t = min(max(cut, 0.12), long - 0.12) + way * 0.05
                if not 0.1 < t < long - 0.1 or not 0 < t + way * 0.6 < long:
                    continue
                # from the corner along the beam, back in a curve with a curl, down the post
                sawn = ((0, 0), (0.55, 0), (0.55, 0.07), (0.44, 0.1), (0.4, 0.2), (0.3, 0.17),
                        (0.2, 0.26), (0.24, 0.38), (0.12, 0.42), (0.07, 0.6), (0, 0.6))  # fmt: skip
                h.both([(a[0] + u[0] * (t + way * d) + inner[0], a[1] + u[1] * (t +
                way * d) + inner[1],
                         z - down) for d, down in sawn], "trim")  # fmt: skip


def bargeboard(h, q):
    """The front gable of the Gothic house: the scallops under its board, two brackets at its
    feet."""
    y, mid, top = q.y1 + 0.03, (q.x0 + q.x1) / 2, q.top()
    n = 9
    for way in (-1, 1):
        half = (q.x1 - q.x0) / 2
        at = lambda t, down, way=way, half=half: (  # noqa: E731
            mid + way * half * (1 - t),
            y,
            q.low + (top - q.low) * t - down,
        )
        for k in range(n):
            t, e = k / n, 1 / n
            h.both(
                [
                    at(t + e * f, d)
                    for f, d in (
                        (0.04, 0.4),
                        (0.04, 0.5),
                        (0.2, 0.62),
                        (0.5, 0.7),
                        (0.8, 0.62),
                        (0.96, 0.5),
                        (0.96, 0.4),
                    )
                ],
                "trim",
            )
        x, wall = mid + way * (half - 0.45), q.side("n")[0][1]
        z = q.z(x, wall) - 0.2
        h.both([(x, wall, z), (x, y, z), (x, y, z - 0.18), (x, wall + 0.12, z - 0.75),
                (x, wall, z - 0.75)], "trim")  # fmt: skip
