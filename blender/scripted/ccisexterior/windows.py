"""Windows and doors of the Center for Computing and Information Science as pieces of a patchwork:
a dark red frame with panes behind it, level or under an arch. Pure: a piece is a ring of (a, z) at
its own depth in the wall."""

import math

from facade.patchwork import Piece, around, box

NEAR = 1e-6


class Arch:
    """The part of a circle over an opening: its `crown` over the middle, its `radius`."""

    def __init__(self, crown, radius):
        self.radius, self.z = radius, crown - radius

    def over(self, x, inset=0.0):
        """The height of the arch, `inset` inside it, at a place beside its middle."""
        return self.z + math.sqrt((self.radius - inset) ** 2 - x * x)

    def reach(self, z, inset=0.0):
        """How far from the middle the arch, `inset` inside it, comes down to a height over its
        centre; it never comes down to one below."""
        if z <= self.z:
            return math.inf
        return math.sqrt(max(0.0, (self.radius - inset) ** 2 - (z - self.z) ** 2))

    def points(self, x0, x1, inset=0.0, most=6.0):
        """Points on it from one place to another, no more than `most` degrees apart."""
        r = self.radius - inset
        a0, a1 = (math.degrees(math.acos(x / r)) for x in (x0, x1))
        n = max(1, math.ceil(abs(a1 - a0) / most))
        turn = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
        inner = [(r * math.cos(t), self.z + r * math.sin(t)) for t in turn[1:-1]]
        return [(x0, self.over(x0, inset)), *inner, (x1, self.over(x1, inset))]


def opening(x, z0, top, inset=0.0):
    """What lies between two places over the height `z0` and under `top`, a height or an arch that
    is followed `inset` inside it; an arch that comes down to `z0` ends the opening there."""
    if not isinstance(top, Arch):
        return box(*x, z0, top)
    far = top.reach(z0, inset)
    x0, x1 = max(x[0], -far), min(x[1], far)
    ring = [(x0, z0), (x1, z0), *top.points(x1, x0, inset)]
    clean = [p for p, q in zip(ring, [ring[-1], *ring[:-1]], strict=True) if math.dist(p, q) > 1e-4]
    return clean


def cells(edges, bar):
    """The clear spaces between bars: `edges` are the two ends and what stands between them, each
    (its middle, its width); the ends are half as deep inside the opening as they are wide."""
    out = []
    for (p, v), (q, w) in zip(edges, edges[1:], strict=False):
        out.append((p + (v / 2 if v else bar), q - (w / 2 if w else bar)))
    return out


def framed(outline, panes, back, deep, what="glass"):
    """A frame `back` metres behind the wall, with its panes `deep` behind it."""
    out = [Piece(ring, back, "frame") for ring in around(outline, panes)]
    return out + [Piece(ring, back + deep, what, "frame") for ring in panes]


def window(x, z, g, rail, post, top=None):
    """A window between two places and heights with one upright post and one level rail; `top` is
    the arch over it. `g` are the walls' numbers for windows."""
    b = g["bars"]
    head = top or z[1]
    cols = cells([(x[0], 0), (post, b["post"]), (x[1], 0)], b["side"])
    rows = [(z[0] + b["side"], rail - b["rail"] / 2), (rail + b["rail"] / 2, None)]
    panes = []
    for c in cols:
        panes.append(box(*c, *rows[0]))
        if top:
            panes.append(opening(c, rows[1][0], top, b["side"]))
        else:
            panes.append(box(*c, rows[1][0], z[1] - b["side"]))
    return framed(opening(x, z[0], head), panes, g["back"], g["deep"])


def light(x, v, g):
    """A narrow light as tall as the doors beside it: glass in the same frame as the windows, with
    one rail, over a solid foot that ends at the height `v["foot"]`."""
    b, (z0, z1), (x0, x1) = g["bars"], v["z"], x
    ends = x0 + b["side"], x1 - b["side"]
    low, high = (v["rail"] + k * b["rail"] / 2 for k in (-1, 1))
    panes = [box(*ends, v["foot"], low), box(*ends, high, z1 - b["side"])]
    return framed(box(x0, x1, z0, z1), panes, g["back"], g["deep"])


def door(x, d, leaf):
    """A steel door of equal leaves with glass over and under its middle rail, and a light over it,
    in one frame. `d["stiles"]` are the breadths of each leaf's two stiles where they differ from
    those in `leaf`, the numbers of a leaf."""
    (a0, a1), (z0, z1), bar = x, d["z"], leaf["bar"]
    (r0, r1), (m0, m1), stiles = d["rail"], d["mid"], d.get("stiles", [[leaf["stile"]] * 2])
    over, panes, a = box(a0 + bar, a1 - bar, r1, z1 - bar), [], a0 + bar
    top, half = r1 - bar, leaf["gap"] / 2  # the dark joint over the leaves, with one between two
    joint = [(a0 + bar, top - 2 * half)]
    for k, (left, right) in enumerate(stiles):
        b = a + (a1 - a0 - 2 * bar) / len(stiles)
        ends = a + left, b - right
        panes += [box(*ends, z0 + leaf["foot"], m0), box(*ends, m1, r0 - 0.02)]
        if k:
            leg = [(a - half, top - 2 * half), (a - half, z0 + 0.01)]
            joint += [*leg, *((2 * a - x, z) for x, z in reversed(leg))]
        a = b
    joint += [(a1 - bar, top - 2 * half), (a1 - bar, top), (a0 + bar, top)]
    ring = box(a0, a1, z0, z1)
    out = [Piece(r, leaf["back"], "frame") for r in around(ring, [over, *panes, joint])]
    out += [Piece(p, leaf["back"] + leaf["deep"], "glass", "frame") for p in panes]
    out.append(Piece(over, leaf["back"] + leaf["light"], "glass", "frame"))
    return [*out, Piece(joint, leaf["back"] + 0.04, "black", "frame")]


def moved(pieces, a=0.0, d=0.0):
    """The pieces moved along the wall and into it."""
    for p in pieces:
        p.ring, p.d = [(x + a, z) for x, z in p.ring], p.d + d
    return pieces
