"""Courses that lap over one another: clapboards and shingles on a wall, shingles on a roof, louvres
in a shutter, the sections of a garage door. Each course leans out toward its foot, where it covers
the head of the one below.

Pure. A place is (a, d, h): `a` to the right as seen from outside, `d` into the body, `h` up the
wall or up the slope; `at` turns it into a point of the building's own frame. The result is one
closed solid, so it needs no wall behind it. A face is a ring of points that looks out.
"""

import math

NEAR = 1e-4  # m: levels and places closer than this are one


class Slope:
    """The plane of a roof over a level eave: `line` is the eave in plan (lines.py: `a` along it,
    `d` in from it), `z` its height and `pitch` the rise for each metre in."""

    def __init__(self, line, z, pitch):
        self.line, self.z = line, z
        self.cos = 1 / math.hypot(1, pitch)
        self.sin = pitch * self.cos

    def at(self, a, d, h):
        run = h * self.cos + d * self.sin
        return (*self.line.at(a, run), self.z + h * self.sin - d * self.cos)


def upright(line):
    """The same for a wall: `h` is the height itself."""
    return lambda a, d, h: (*line.at(a, d), h)


def kept(ring, height):
    """What is left of a convex ring of (a, h) where `height`, linear in both, is not negative."""
    out, over = [], [height(*p) for p in ring]
    for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1], strict=True)):
        v, w = over[i], over[(i + 1) % len(ring)]
        if v >= -1e-9:
            out.append(p)
        if v * w < 0 and min(abs(v), abs(w)) > 1e-9:
            t = v / (v - w)
            out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return out


def _span(ring, h):
    """The two values of `a` between which a convex ring lies at the height `h`."""
    met = []
    for (a, y), (b, z) in zip(ring, ring[1:] + ring[:1], strict=True):
        if min(y, z) - 1e-9 <= h <= max(y, z) + 1e-9:
            met += [a, b] if abs(z - y) < 1e-9 else [a + (b - a) * (h - y) / (z - y)]
    return min(met), max(met)


def _levels(values):
    out = []
    for v in sorted(values):
        if not out or v - out[-1] > NEAR:
            out.append(v)
    return out


def _unique(points):
    out = []
    for p in points:
        if not out or math.dist(p, out[-1]) > NEAR / 2:
            out.append(p)
    while len(out) > 1 and math.dist(out[0], out[-1]) <= NEAR / 2:
        out.pop()
    return out


class _Row:
    """The strip between two levels, as the pieces that the openings leave of it: each a pair of
    ends, (a at the foot, a at the head)."""

    def __init__(self, ring, h, k, holes):
        self.h, self.k = h, k
        (l0, r0), (l1, r1) = _span(ring, h), _span(ring, k)
        mid = (h + k) / 2
        self.pieces, left = [], (l0, l1)
        for a0, a1, *_ in sorted(o for o in holes if o[2] < mid < o[3]):
            if a0 > max(left) + NEAR:
                self.pieces.append((left, (a0, a0)))
            left = (a1, a1)
        if max(r0, r1) > min(left) + NEAR:
            self.pieces.append((left, (r0, r1)))

    def spans(self, end):
        return [(p[0][end], p[1][end]) for p in self.pieces]


def lapped(at, ring, step, lap, thick, holes=(), start=None):
    """Courses over the convex outline `ring`, (a, h) anticlockwise: {"face": what shows, "side":
    the ends and the sides of openings, "back": what lies against the body}.

    A course is `step` high, its foot stands `lap` out of the plane d = 0 and its head lies in it;
    the solid ends at d = `thick`. `holes` are openings (a0, a1, h0, h1) inside the outline, and
    `start` is the foot of a course when the lowest one is cut.
    """
    low, high = min(h for _, h in ring), max(h for _, h in ring)
    start = low if start is None else start
    n0, n1 = math.floor((low - start) / step), math.ceil((high - start) / step)
    levels = [start + i * step for i in range(n0, n1 + 1)]
    levels = [v for v in levels if low + NEAR < v < high - NEAR]
    levels += [low, high, *(h for _, h in ring)]
    levels = _levels([*levels, *(v for o in holes for v in o[2:] if low < v < high)])

    def depth(h, over):
        """How far the face lies in at a level, just over it or just under it."""
        t = (h - start) / step
        k = math.floor(t + (1e-3 if over else -1e-3))
        return -lap * (1 - min(1.0, max(0.0, t - k)))

    rows = [_Row(ring, h, k, holes) for h, k in zip(levels, levels[1:], strict=False)]
    cuts = []  # the places along each level where something begins or ends
    for i in range(len(levels)):
        met = [p for r, e in ((rows[i - 1] if i else None, 1),
                              (rows[i] if i < len(rows) else None, 0))
               if r for s in r.spans(e) for p in s]  # fmt: skip
        cuts.append(_levels(met))

    def along(i, a, b):
        return [c for c in cuts[i] if a - NEAR < c < b + NEAR]

    def put(key, points):
        points = _unique(points)
        if len(points) > 2:
            out[key].append([at(*p) for p in points])

    out = {"face": [], "side": [], "back": []}
    for i, row in enumerate(rows):
        h, k, d, e = row.h, row.k, depth(row.h, True), depth(row.k, False)
        for (l0, l1), (r0, r1) in row.pieces:
            foot, head = along(i, l0, r0), along(i + 1, l1, r1)[::-1]
            put("face", [*((a, d, h) for a in foot), *((a, e, k) for a in head)])
            put(
                "back", [*((a, thick, h) for a in foot[::-1]), *((a, thick, k) for a in head[::-1])]
            )
            under = depth(h, False) if i else d
            step_ = [under] if d + 1e-9 < under and _held(rows[i - 1], 1, (l0, r0)) else []
            for a0, a1, left in ((l0, l1, True), (r0, r1, False)):
                side = [(a0, thick, h), *((a0, v, h) for v in step_), (a0, d, h)]
                side += [(a1, e, k), (a1, thick, k)]
                put("side", side if left else side[::-1])
    for i, h in enumerate(levels):
        above = rows[i].spans(0) if i < len(rows) else []
        below = rows[i - 1].spans(1) if i else []
        d, e = depth(h, True), depth(h, False)
        bits = [(x, y, _over(above, x, y), _over(below, x, y))
                for x, y in zip(cuts[i], cuts[i][1:], strict=False)]  # fmt: skip
        for n, (x, y, up, down) in enumerate(bits):
            if up and down and d < e - 1e-9:
                put("face", [(x, d, h), (x, e, h), (y, e, h), (y, d, h)])
            elif up and not down:
                mid = [n > 0 and bits[n - 1][3], n + 1 < len(bits) and bits[n + 1][3]]
                a, b = (
                    [(v, e, h)] if m and e > d else [] for v, m in zip((x, y), mid, strict=True)
                )
                put("side", [(x, d, h), *a, (x, thick, h), (y, thick, h), *b, (y, d, h)])
            elif down and not up:
                put("side", [(x, e, h), (y, e, h), (y, thick, h), (x, thick, h)])
    return out


def _over(spans, x, y):
    return any(a - NEAR < x and y < b + NEAR for a, b in spans)


def _held(row, end, span):
    return any(min(b, span[1]) - max(a, span[0]) > NEAR for a, b in row.spans(end))
