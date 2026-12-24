"""A block over any outline whose walls are told their windows by the frame's own numbers: what
mass.py does for four walls, for as many as the outline has. Pure; faces look out.

A wall also takes a *panel*: a rectangle of its skin that is filled with a patchwork of pieces down
to its edges, so an arch may stand on a base of another material and reach into the ground.
"""

import math
from itertools import pairwise

from . import blocks, inlay, patchwork, relief
from .lowroof import bend, sweep
from .mass import Mass

NEAR = 1e-3


class Outline(Mass):
    """A closed block between two values of z over an anticlockwise `ring` whose sides run along s
    or u. `names` names the sides that get patches, by their place in the ring."""

    def __init__(self, ring, z, names):
        self.ring, self.z, self.names = [tuple(p) for p in ring], tuple(z), dict(names)
        self.patches, self.inlays, self.panels = {}, {}, {}

    def line(self, side):
        return blocks.side(self.ring, self.names[side])[0]

    def a(self, side, *places):
        line = self.line(side)
        k = max((0, 1), key=lambda i: abs(line.w[i]))
        return tuple(sorted((v - line.start[k]) * line.w[k] for v in places))

    def panel(self, side, places, z, pieces, d=0.0):
        """`pieces` fill the rectangle between two `places` and two heights; at its edges they lie
        `d` behind the wall's face, as the wall round it does."""
        cut = relief.Patch(*self.a(side, *places), *z, d, None)
        self.panels.setdefault(side, []).append((cut, pieces))

    def faces(self, wall="wall", top="roof", inset=0.4, roof=None):
        skins = {}
        for side in {*self.patches, *self.inlays, *self.panels}:
            k = self.names[side]
            line, long = blocks.side(self.ring, k)
            inlays, panels = self.inlays.get(side, ()), self.panels.get(side, ())
            holes = [inlay.hole(outline, edge) for _, outline, edge in inlays]
            patches = [*self.patches.get(side, ()), *holes, *(cut for cut, _ in panels)]
            nodes = [p for cut, pieces in panels for p in _on_edge(cut, pieces)]
            made = relief.skin(line, (0.0, long), self.z, patches, nodes=nodes)
            for cut, (pieces, outline, _) in zip(holes, inlays, strict=True):
                made = inlay.fill(line, made, cut, pieces, outline)
            for cut, pieces in panels:
                made = seated(line, made, cut, pieces)
            skins[k] = made
        names = {"wall": wall, "round wall": "round " + wall, "dark": top}
        made = blocks.shell(self.ring, *self.z, skins, inset, roof)
        return relief.merged(*({names.get(k, k): faces} for k, faces in made.items()))


def _on_edge(cut, pieces):
    """The corners of pieces on the edge of the hole that they fill."""
    return [
        (a, z)
        for piece in pieces
        for a, z in piece.ring
        if min(*(abs(a - v) for v in cut.a), *(abs(z - v) for v in cut.z)) < NEAR
    ]


def seated(line, made, cut, pieces):
    """The skin `made` with `pieces` in the hole `cut`; they take over the points that the skin has
    on the hole's edge."""
    (a0, a1), (z0, z1) = cut.a, cut.z
    spots = []
    for p in relief.rim(made):
        (a, d), z = line.reach(p[:2]), p[2]
        inside = a0 - NEAR < a < a1 + NEAR and z0 - NEAR < z < z1 + NEAR
        edge = min(abs(a - a0), abs(a - a1), abs(z - z0), abs(z - z1)) < NEAR
        if inside and edge and abs(d - cut.d) < NEAR:
            spots.append((a, z))
    if len(spots) < 4:
        raise ValueError("the hole is not in the skin")
    fitted = []
    for piece in pieces:
        ring = []
        for p, q in pairwise([*piece.ring, piece.ring[0]]):
            ring += [p, *_between(p, q, spots)]
        fitted.append(patchwork.Piece(ring, piece.d, piece.what, piece.side))
    return relief.merged(made, patchwork.skin(line, fitted))


def _between(p, q, spots):
    """Those spots that lie on the straight line from p to q, in their order."""
    long, found = math.dist(p, q), []
    for v in spots:
        t = ((v[0] - p[0]) * (q[0] - p[0]) + (v[1] - p[1]) * (q[1] - p[1])) / long
        off = abs((q[0] - p[0]) * (v[1] - p[1]) - (q[1] - p[1]) * (v[0] - p[0])) / long
        if off < NEAR and NEAR < t < long - NEAR:
            found.append((t, v))
    return [v for _, v in sorted(found)]


def course(ring, profile, gaps=()):
    """A moulding round the whole outline that stops at `gaps`, each a side's place in the ring and
    two distances along it from its start; `profile` is an anticlockwise ring of (out, z)."""
    if not gaps:
        return blocks.loop(ring, profile)
    lengths = [math.dist(p, q) for p, q in pairwise([*ring, ring[0]])]
    start = [sum(lengths[:k]) for k in range(len(ring))]
    whole = sum(lengths)
    stops = sorted((start[k] + a, start[k] + b) for k, a, b in gaps)
    faces = []
    for (_, a), (b, _) in pairwise([*stops, (stops[0][0] + whole, None)]):
        if b - a < NEAR:
            continue
        corners = [t + turn for turn in (0, whole) for t in start if a + NEAR < t + turn < b - NEAR]
        at = [a, *corners, b]
        points = [_point(ring, start, lengths, t % whole) for t in at]
        ways = [blocks._right(p, q) for p, q in pairwise(points)]
        faces += sweep(bend(points, ways), profile)
    return faces


def _point(ring, start, lengths, t):
    k = max(i for i, s in enumerate(start) if s <= t + 1e-9)
    p, q, f = ring[k], ring[(k + 1) % len(ring)], (t - start[k]) / lengths[k]
    return p[0] + f * (q[0] - p[0]), p[1] + f * (q[1] - p[1])
