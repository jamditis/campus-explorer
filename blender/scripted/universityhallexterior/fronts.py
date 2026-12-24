"""The two arcaded fronts of the ground storey, the bowed one on the south and the straight one on
the east: arched windows whose sides are splayed through a thick wall, the base of cut stones under
its moulded cap that turns into each opening, and the black wall lanterns. Pure.

A front has its places in the plan's own numbers, bearings in degrees on the bow and s or u on a
straight wall. `front.a(place)` is that place in metres along the wall, to the right as seen from
outside, `front.at(a, d)` the point in plan `d` metres in, and `front.flat(a)` a straight line that
touches the wall at `a` and counts as it does.
"""

import math
from itertools import accumulate, pairwise

from facade import blocks, bow, lowroof, patchwork
from facade.lines import steps
from facade.relief import merged
from panzercenter.lantern import lantern

from . import openings


class Round:
    """The face of a wall on a true circle; 0 degrees lie furthest toward -u. Where the circle
    comes back to the height `flat` in u the wall runs straight on along s; a place there is [s]."""

    most = 0.6  # m: the longest straight piece of a moulding

    def __init__(self, centre, radius, flat):
        self.wall, self.radius, self.level = bow.Bow(centre, radius), radius, flat
        self.turn = math.acos((centre[1] - flat) / radius) * radius  # `a` of the corner
        self.bends = -self.turn, self.turn

    def a(self, place):
        if not isinstance(place, list):
            return math.radians(place) * self.radius
        way = place[0] - self.wall.centre[0]
        return way + math.copysign(self.turn - self.radius * math.sin(self.turn / self.radius), way)

    def at(self, a, d=0.0):
        if abs(a) <= self.turn + 1e-9:
            return self.wall.at(math.degrees(a / self.radius) - 90, d)
        corner, _ = self.wall.at(math.degrees(self.turn / self.radius) - 90)
        way = corner - self.wall.centre[0] + abs(a) - self.turn
        return self.wall.centre[0] + math.copysign(way, a), self.level + d

    def flat(self, a):
        way, (s, u) = a / self.radius, self.at(a)
        start = s - a * math.cos(way), u - a * math.sin(way)
        return blocks.side([start, (start[0] + math.cos(way), start[1] + math.sin(way))], 0)[0]

    def stops(self, a0, a1):
        """From a0 to a1 in steps that pass for round, with the corners between them."""
        marks = [a0, *(c for c in (-self.turn, self.turn) if a0 < c < a1), a1]
        out = [a0]
        for p, q in pairwise(marks):
            out += steps(p, q, self.most if abs(p + q) / 2 < self.turn else 99)[1:]
        return out


class Straight:
    """A wall from the point p to q, from left to right as seen."""

    def __init__(self, p, q):
        self.line = blocks.side([p, q], 0)[0]
        self.k = max((0, 1), key=lambda i: abs(self.line.w[i]))
        self.at = self.line.at

    def a(self, place):
        return (place - self.line.start[self.k]) * self.line.w[self.k]

    def flat(self, _a):
        return self.line

    def stops(self, a0, a1):
        return [a0, a1]


class Bent:
    """A wall that turns corners: a path through `points`, from left to right as seen. A place on it
    is a distance along it."""

    def __init__(self, points):
        self.sides = [blocks.side([p, q], 0) for p, q in pairwise(points)]
        self.corners = [0.0, *accumulate(long for _, long in self.sides)]

    def a(self, place):
        return place

    def at(self, a, d=0.0):
        k = max(i for i in range(len(self.sides)) if self.corners[i] <= a + 1e-9)
        return self.sides[k][0].at(a - self.corners[k], d)

    def stops(self, a0, a1):
        return [a0, *(c for c in self.corners if a0 + 1e-6 < c < a1 - 1e-6), a1]


def front(told):
    """The front that a plan entry tells: a `circle` [centre, radius, u of its straight ends], a
    `path` that turns corners or a wall `on` [p, q]."""
    if "path" in told:
        return Bent(told["path"])
    return Round(*told["circle"]) if "circle" in told else Straight(*told["on"])


def path(wall, a0, a1):
    """Points along a front, close enough together to pass for round where it is."""
    return [wall.at(a) for a in wall.stops(a0, a1)]


def window(wall, a, k):
    """{material: faces} of an arched window about `a` of the kind `k` (openings.py): the splay
    from the wall's face to the flat frame, [how far outside the opening, depth] for each edge of
    its steps, and the frame with its panes. The hole in the wall has the outline `hole`."""
    n, flat, made = k.get("parts", 24), wall.flat(a), []
    rows = []
    for more, d in k["splay"]:
        line = flat if d else wall
        rows.append([(*line.at(x, d), z) for x, z in openings.outline(k, (a, 0), more, n)])
    for outer, inner in pairwise(rows):
        ring = [*zip(outer, inner, strict=True)]
        sides = [[p, q, t, r] for (p, r), (q, t) in zip(ring, [*ring[1:], ring[0]], strict=True)]
        # the foot and the two upright sides are flat, the head is round
        made.append({"wall": [*sides[:2], sides[-1]], "round wall": sides[2:-1]})
    bars = {"frame": _posts(flat, a, k)} if "proud" in k else {}
    return merged(*made, patchwork.skin(flat, openings.opening(k, (a, 0))[0]), bars)


def _posts(line, a, k):
    """The posts of an arched window as bodies of their own, `proud` [how far before its rails, how
    wide], from its foot up into the frame along the curve."""
    made, r, back, (out, wide) = [], k["half"] - k["bar"], k["back"], k["proud"]
    for middle, _ in k["posts"]:
        top = k["spring"] + math.sqrt(r**2 - (abs(middle) + wide / 2) ** 2) + 0.03
        ring = [(-back - 0.02, k["foot"]), (out - back, k["foot"])]
        ring += [(o, top) for o, _ in ring[::-1]]
        made += lowroof.bracket(line, a + middle, wide, ring)
    return made


def hole(a, k):
    """The outline of a splayed window in the wall's face."""
    return openings.outline(k, (a, 0), k["splay"][0][0], k.get("parts", 24))


def base(wall, ends, turns, b):
    """The base of cut stones between two places: courses over a plinth, thin joints, and a moulded
    cap. At an end that `turns` the stones and the cap run on into an opening, `deep` metres."""
    (a0, a1), o, g, made = ends, b["out"], b["gap"], []

    def strip(low, high, back, what, p=a0, q=a1):
        """A band `back` behind the face of the stones from p to q, round the corners it holds."""
        way = path(wall, p, q)
        way = [wall.at(a0, b["deep"])] * (p == a0 and turns[0]) + way
        way += [wall.at(a1, b["deep"])] * (q == a1 and turns[1])
        ring = [(-0.1, low), (o - back, low), (o - back, high), (-0.1, high)]
        made.append({what: blocks.strip(way, ring)})

    low, high = b["courses"][0][0], b["courses"][-1][1]
    strip(b["foot"], low - 2 * g, 0.054, "stone")
    strip(low - 3 * g, high + 2 * g, 0.027, "joint")
    for i, (z0, z1) in enumerate(b["courses"]):
        cuts = [c for c in _joints(wall, a0, a1, b["stone"], i % 2) if a0 + 0.2 < c < a1 - 0.2]
        cuts = [a0, *cuts, a1]
        for p, q in pairwise(cuts):
            ends = p + g / 2 * (p != a0), q - g / 2 * (q != a1)
            strip(z0 + g / 2, z1 - g / 2, 0.0, "stone", *ends)
    way = [wall.at(a0, b["deep"])] * turns[0] + path(wall, a0, a1)
    way += [wall.at(a1, b["deep"])] * turns[1]
    made.append({"trim": blocks.strip(way, [tuple(p) for p in b["cap"]])})
    return merged(*made)


def _joints(wall, a0, a1, stone, odd):
    """Where the upright joints of a course stand: in every other course over the middle of a stone.
    Where a wall turns, a stone runs round the corner."""
    marks, out = [a0, *(c for c in getattr(wall, "corners", ()) if a0 < c < a1), a1], []
    for p, q in pairwise(marks):
        count = round((q - p) / stone)
        shift = odd / 2 if len(marks) == 2 else (1 + odd) / 2
        steps_ = (p + (k + shift) * (q - p) / count for k in range(count))
        out += [c for c in steps_ if len(marks) == 2 or p + 0.1 < c < q - 0.1]
    return [c for c in out if all(abs(c - b) > 0.1 for b in getattr(wall, "bends", ()))]


def lifted(b, by):
    """The base `b` with all its heights `by` metres higher."""
    up = {"foot": b["foot"] + by, "cap": [[o, z + by] for o, z in b["cap"]]}
    return b | up | {"courses": [[z + by for z in course] for course in b["courses"]]}


def bases(v, plan):
    """The base of the plan's kind `base` along a front between its two `ends`, with a gap at each
    opening of `gaps`, [middle, half its width], and `lift` metres higher than the kind tells."""
    wall, b = front(v["front"]), lifted(plan["base"], v.get("lift", 0.0))
    first, last = (wall.a(p) for p in v["ends"])
    gaps = [(wall.a(p), half + b["out"]) for p, half in v["gaps"]]
    cuts = [first, *(m + side * half for m, half in gaps for side in (-1, 1)), last]
    pairs = list(zip(cuts[::2], cuts[1::2], strict=True))
    return merged(
        *(base(wall, p, (i > 0, i < len(pairs) - 1), b) for i, p in enumerate(pairs)),
    )


def lanterns(v, plan):
    """(pieces, rods) of the lanterns `at` places of a front."""
    wall, pieces, rods = front(v["front"]), [], []
    for a in map(wall.a, v["at"]):
        made, bars = lantern(wall.flat(a), a, plan["lantern"])
        pieces.append({k.replace("amber", "lens"): f for k, f in made})
        rods += bars
    return merged(*pieces), rods
