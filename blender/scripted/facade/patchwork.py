"""A wall whose face is a patchwork: pieces of any outline, each at its own depth.

Pure. Where relief.py lays rectangles on a wall, here a piece is a ring of (a, z), so arches, round
windows, archivolts and curved gables lie in one skin with their reveals. The pieces fill the face
without gap or overlap and share the points of their curves; a side between two depths belongs to
the piece that stands further out. Faces are rings of (s, u, z), anticlockwise as seen from outside.
"""

import math
from collections import defaultdict
from functools import cache

SAME = 1e-4  # m: points closer than this are one point
CURVE = (0.3, 25.0)  # degrees: an outline that turns so little at a point follows a curve
CELL = 0.25  # m: the squares in which points are looked up


class Piece:
    """The area inside `ring`, anticlockwise in (a, z), `d` behind the wall's face (a minus stands
    out), made of `what`; its sides toward deeper pieces are made of `side`."""

    def __init__(self, ring, d, what, side=None):
        self.ring, self.d, self.what, self.side = list(ring), d, what, side or what


def arc(centre, radius, first, last, parts):
    """Points on a circle from one angle to another, in degrees anticlockwise from the right."""
    turn = [math.radians(first + (last - first) * i / parts) for i in range(parts + 1)]
    return [(centre[0] + radius * math.cos(t), centre[1] + radius * math.sin(t)) for t in turn]


def arched(a0, a1, foot, crown, parts=28):
    """A round-headed outline between a0 and a1 whose half circle ends at `crown`."""
    r = (a1 - a0) / 2
    return [(a0, foot), (a1, foot), *arc((a0 + r, crown - r), r, 0, 180, parts)]


def box(a0, a1, z0, z1):
    return [(a0, z0), (a1, z0), (a1, z1), (a0, z1)]


def _edges(ring):
    return zip(ring, [*ring[1:], ring[0]], strict=True)


def area(ring):
    return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in _edges(ring)) / 2


def _side(p, q, r):
    return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])


def _crosses(p, q, ring):
    """Whether the line from p to q touches an edge of the ring that does not end at p or q."""
    for r, t in _edges(ring):
        if r in (p, q) or t in (p, q):
            continue
        if _side(p, q, r) * _side(p, q, t) <= 0 and _side(r, t, p) * _side(r, t, q) <= 0:
            return True
    return False


def _inside(p, ring):
    odd = False
    for q, r in _edges(ring):
        if (q[1] > p[1]) != (r[1] > p[1]):
            odd ^= p[0] < q[0] + (p[1] - q[1]) / (r[1] - q[1]) * (r[0] - q[0])
    return odd


def _cuts(ring, hole, holes):
    """Two free lines from a hole to its ring, as pairs of places in the two, well apart on the hole
    if there are such; None if the other holes stand in the way."""
    n, walls = len(hole), [ring, *holes]

    @cache
    def free(i, j):
        middle = [(x + y) / 2 for x, y in zip(hole[i], ring[j], strict=True)]
        clear = _inside(middle, ring) and not any(_inside(middle, h) for h in holes)
        return clear and not any(_crosses(hole[i], ring[j], w) for w in walls)

    links = sorted((math.dist(h, r), i, j) for i, h in enumerate(hole) for j, r in enumerate(ring))
    for apart in (n // 4, 1):
        for _, i, j in links:
            for _, k, h in links if free(i, j) else ():
                if apart <= (k - i) % n <= n - apart and h != j and free(k, h):
                    if not _crosses(hole[k], ring[h], [hole[i], ring[j]]):
                        return (i, j), (k, h)
    return None


def around(ring, holes):
    """What is left of a ring when others are cut out of it: rings without holes. Each hole parts
    its ring along two lines between points that are there already."""
    if not holes:
        return [list(ring)]
    found = ((h, cuts) for h in holes if (cuts := _cuts(ring, h, holes)))
    hole, (one, two) = next(found)
    m, n, halves = len(ring), len(hole), []
    for (p, q), (r, t) in ((one, two), (two, one)):
        out = [ring[(q + v) % m] for v in range((t - q) % m + 1)]
        halves.append(out + [hole[(r - v) % n] for v in range((r - p) % n + 1)])
    rest = [h for h in holes if h is not hole]
    return [
        part for half in halves for part in around(half, [o for o in rest if _inside(o[0], half)])
    ]


def _knit(rings):
    """The rings with points that lie close together made one, and every point that lies on another
    ring's edge put into that edge."""
    seen, spots = {}, defaultdict(list)

    def one(p):
        x, y = (round(c / SAME) for c in p)
        for i in (x, x - 1, x + 1):
            for j in (y, y - 1, y + 1):
                if (i, j) in seen:
                    return seen[i, j]
        seen[x, y] = p = (float(p[0]), float(p[1]))
        spots[math.floor(p[0] / CELL), math.floor(p[1] / CELL)].append(p)
        return p

    clean = []
    for ring in rings:
        at = [one(p) for p in ring]
        clean.append([p for p, q in zip(at, [at[-1], *at[:-1]], strict=True) if p != q])
    return [
        [v for p, q in _edges(ring) for v in [p, *_between(p, q, spots)]] for ring in clean
    ]  # fmt: skip


def _between(p, q, spots):
    """The points on the straight line between p and q, in their order."""
    long, found = math.dist(p, q), []
    x, y = (sorted(math.floor(v / CELL) for v in pair) for pair in zip(p, q, strict=True))
    for i in range(x[0] - 1, x[1] + 2):
        for j in range(y[0] - 1, y[1] + 2):
            for v in spots.get((i, j), ()):
                t = ((v[0] - p[0]) * (q[0] - p[0]) + (v[1] - p[1]) * (q[1] - p[1])) / long**2
                if SAME < t * long < long - SAME and abs(_side(p, q, v)) / long < SAME:
                    found.append((t, v))
    return [v for _, v in sorted(found)]


def skin(line, pieces, thick=None, back="wall"):
    """The faces {what: [ring]} of the pieces and of the sides between them. The sides along a
    curve have the key "round " + what. With `thick` the wall is a closed body: its outline and
    what no piece fills are closed to a back made of `back`, `thick` behind the face."""
    rings, out = _knit([p.ring for p in pieces]), defaultdict(list)
    owner, met, rim = {}, defaultdict(set), {}
    for piece, ring in zip(pieces, rings, strict=True):
        for p, q in _edges(ring):
            if (p, q) in owner:
                raise ValueError(f"two pieces overlap at {p}")
            owner[p, q] = piece
            met[p].add(piece.d)

    def at(p, d):
        return (*line.at(p[0], d), p[1])

    def between(p, d, e):
        return [v for v in sorted(met[p]) if d < v < e]

    steps = {}
    for piece, ring in zip(pieces, rings, strict=True):
        out[piece.what].append([at(p, piece.d) for p in ring])
        for p, q in _edges(ring):
            beside = owner.get((q, p))
            e = beside.d if beside else thick
            if not beside:
                rim[p] = q
            if e is not None and e > piece.d:
                steps[p, piece.d, e] = q, piece.side
    curved = _curved(steps)
    for (p, d, e), (q, side) in steps.items():
        into = [at(p, v) for v in (d, *between(p, d, e), e)]
        step = [at(q, d), *into, at(q, e), *(at(q, v) for v in reversed(between(q, d, e)))]
        out[("round " if (p, d, e) in curved else "") + side].append(step)
    if thick is not None:
        for ring in around(*_loops(rim)):
            out[back].append([at(p, thick) for p in reversed(ring)])
    return dict(out)


def _curved(steps):
    """Those steps that follow a curve: at both ends the way turns on, but only a little."""
    ways = {(p, d, e): q for (p, d, e), (q, _) in steps.items()}
    turns = {}
    for (p, d, e), q in ways.items():
        r = ways.get((q, d, e))
        if r is None:
            continue
        a, b = (math.atan2(y[1] - x[1], y[0] - x[0]) for x, y in ((p, q), (q, r)))
        turns[q, d, e] = abs(math.degrees(math.remainder(b - a, 2 * math.pi)))
    before = {(q, d, e): p for (p, d, e), q in ways.items()}

    def bends(p, d, e, follow):
        """Whether the way bends at p, or at the next point along `follow` that is not straight."""
        for _ in range(len(ways)):
            turn = turns.get((p, d, e))
            if turn is None or turn > CURVE[0]:
                return turn is not None and turn < CURVE[1]
            p = follow[p, d, e]
        return False

    return {
        (p, d, e)
        for (p, d, e), q in ways.items()
        if bends(p, d, e, before) and bends(q, d, e, ways)
    }


def _loops(rim):
    """The outline of the pieces, and the holes between them, all anticlockwise."""
    left, loops = dict(rim), []
    while left:
        p, q = left.popitem()
        ring = [p]
        while q != p:
            ring.append(q)
            q = left.pop(q)
        loops.append(ring)
    outer = [r for r in loops if area(r) > 0]
    if len(outer) != 1:
        raise ValueError("the pieces do not lie in one outline")
    return outer[0], [r[::-1] for r in loops if area(r) < 0]
