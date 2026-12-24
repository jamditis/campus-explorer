"""The sign walls: white walls in straight facets under one slope of clay tiles that falls to the
front, with round tiles along the top at the back, on the bends and up the free ends. Pure; a wall
is the line of its front from left to right, as points (s, u)."""

import math

from facade import lowroof, stiles
from facade.lines import Line, mitre


def backs(front, thick, skew=(0.0, 0.0)):
    """The step from every point of the front to the back of the wall, mitred at the bends; `skew`
    says how far the back of either end lies inside a square cut."""
    pieces = [(p, q, math.dist(p, q)) for p, q in zip(front, front[1:], strict=False)]
    ways = [((q[1] - p[1]) / n, (p[0] - q[0]) / n) for p, q, n in pieces]
    pairs = zip([ways[0], *ways], [*ways, ways[-1]], strict=True)
    into = [tuple(-thick * c for c in mitre(m, n)) for m, n in pairs]
    for k, side in ((0, 1), (-1, -1)):
        x, y = ways[k]
        into[k] = (into[k][0] - side * skew[k] * y, into[k][1] + side * skew[k] * x)
    return into


def limits(near, far, long, deep, out):
    """(the range of `a`, the lower and the upper limit) of a facet's slope whose cuts at both ends
    move by `near` and `far` along the wall per metre into it."""
    left, right = (-near * out, near * (deep - out)), (long - far * out, long + far * (deep - out))
    start, end = [], []
    if left[1] > left[0] + 1e-6:
        end += [(left[0], 0.0), (left[1], 1.0)]
    elif left[1] < left[0] - 1e-6:
        start += [(left[1], 1.0), (left[0], 0.0)]
    if right[1] < right[0] - 1e-6:
        end += [(right[1], 1.0), (right[0], 0.0)]
    elif right[1] > right[0] + 1e-6:
        start += [(right[0], 0.0), (right[1], 1.0)]
    return (min(left), max(right)), start, end


class Run:
    """Neighbouring facets under one coping: `front` its points, `into` their steps to the back."""

    def __init__(self, front, into, thick, eave, c):
        self.front, self.into, self.thick, self.eave, self.c = front, into, thick, eave, c

    def at(self, k, y, z):
        """The point `y` metres behind the front at the corner k, on its mitre."""
        (s, u), (x, v) = self.front[k], self.into[k]
        return s + y / self.thick * x, u + y / self.thick * v, z

    def level(self, y):
        """The height of the tiles' bed `y` metres behind the front."""
        return self.eave + self.c["fall"] * (y + self.c["out"])

    def tube(self, sections):
        rows = [[self.at(k, y, z) for y, z in ring[::-1]] for k, ring in enumerate(sections)]
        return lowroof.tube(rows)

    def body(self, foot, top=None):
        """The wall from its foot, a height at every corner, up into the tiles' bed."""
        t = self.thick
        if top is None:
            high = self.level(0) - 0.002, self.level(t) - 0.002
            return self.tube([[(0, z), (t, z), (t, high[1]), (0, high[0])] for z in foot])
        e = 0.02  # the footing lies behind the plaster's edge
        inner = []
        for p, q in (self.front[:2], self.front[-1:-3:-1]):
            part = e / math.dist(p, q)
            inner.append(tuple(a + (b - a) * part for a, b in zip(p, q, strict=True)))
        run = Run([inner[0], *self.front[1:-1], inner[1]], self.into, t, self.eave, self.c)
        rows = zip(foot, top, strict=True)
        return run.tube([[(e, z), (t - e, z), (t - e, h), (e, h)] for z, h in rows])

    def tiles(self):
        """The courses of all facets: (upper sides, the rest)."""
        c, skin, rest = self.c, [], []
        for k, (p, q) in enumerate(zip(self.front, self.front[1:], strict=False)):
            line, long = (
                Line(p, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))),
                math.dist(p, q),
            )
            near, far = (
                sum(a * b for a, b in zip(self.into[i], line.w, strict=True)) / self.thick
                for i in (k, k + 1)
            )
            eave = Line(line.at(0, -c["out"]), math.degrees(math.atan2(line.w[1], line.w[0])))
            slope = stiles.Slope(eave, self.eave, c["fall"])
            up = c["deep"] / slope.level
            span, start, end = limits(near, far, long, c["deep"], c["out"])
            cuts = tuple([(a, d * up) for a, d in cut] or None for cut in (start, end))
            made = stiles.field(slope, self.c["tile"], span, up, cuts)
            skin, rest = skin + made[0], rest + made[1]
        return skin, rest

    def cap(self, points, high):
        """Round tiles over each other along a line of points on the bed: (skin, the rest)."""
        c, skin, rest = self.c["cap"], [], []
        for a, b, end in lowroof.ridge(points, c["length"], c["radius"], high, c["slim"], 0.0, 5):
            skin, rest = skin + a, [*rest, *b, end]
        return skin, rest

    def caps(self, bends, ends, back=True):
        """The round tiles: along the `back`, over the corners `bends`, and up the `ends` that are
        free (0 the left one, -1 the right one). (skin, the rest)"""
        c, out = self.c, [[], []]
        y = c["deep"] - c["out"] - 0.07
        rows = []
        if back:
            rows.append(
                ([self.at(k, y, self.level(y) + 0.03) for k in range(len(self.front))], 0.09)
            )
        for k in bends:
            low, top = (self.at(k, e, self.level(e)) for e in (-c["out"] - 0.05, y - 0.08))
            rows.append(([low, (*top[:2], top[2] + 0.05)], c["cap"]["high"]))
        for k in ends:  # these hang down over the end of the wall
            other = self.front[1] if k == 0 else self.front[-2]
            over = [c["end"]["out"] * (a - b) / math.dist(self.front[k], other)
                    for a, b in zip(self.front[k], other, strict=True)]  # fmt: skip
            pair = [self.at(k, e, self.level(e) - c["end"]["low"]) for e in (c["end"]["from"], y)]
            rows.append(([(s + over[0], u + over[1], z) for s, u, z in pair], c["end"]["high"]))
        for points, high in rows:
            for into, faces in zip(out, self.cap(points, high), strict=True):
                into += faces
        return out


def runs(w, c):
    """Each run of a wall: its plan, the points of the front that it takes, itself."""
    into = backs(w["front"], w["thick"], w.get("skew", (0.0, 0.0)))
    for r in w["runs"]:
        i, j = r["corners"]
        cut = slice(i, j + 1)
        yield r, cut, Run(w["front"][cut], into[cut], w["thick"], r["eave"], c)


def ends(w, c):
    """The round tiles up the free ends of a wall: (round clay, other clay)."""
    made = [run.caps([], r["ends"], back=False) for r, _, run in runs(w, c)]
    return tuple([f for m in made for f in m[k]] for k in (0, 1))


def wall(w, c):
    """(plaster, footing, round clay, other clay) of a wall: one or more runs, each over the facets
    between two of the front's points at a height of its own. The tiles at its free ends are left
    to `ends` where the plan says that no picture shows them (`ends_unseen`)."""
    plaster, footing, skin, clay = ([] for _ in range(4))
    for r, cut, run in runs(w, c):
        if "plaster" in w:
            plaster += run.body(w["plaster"][cut])
            footing += run.body(w["foot"][cut], [z + 0.03 for z in w["plaster"][cut]])
        else:
            plaster += run.body(w["foot"][cut])
        tiles, caps = run.tiles(), run.caps(r["hips"], [] if w.get("ends_unseen") else r["ends"])
        skin += tiles[0] + caps[0]
        clay += tiles[1] + caps[1]
    return plaster, footing, skin, clay
