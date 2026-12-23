"""Walls with round arches in them: a cast stone ring round each arch, standing on a band or on
stone blocks, and the windows and glass doors that fill the arches. Pure; pieces as in
facade/patchwork.py.
"""

import math

from facade.patchwork import Piece, around, box

from .wingwall import layers

STEP = 180 / 28  # degrees from point to point of a half circle
EDGE = 0.05  # m: how far round a ring the wall is cut out for it


class Arch:
    """A round-headed opening `half` metres to each side of `c`, from `foot` up; `levels` are the
    heights at which something ends on its curve, so that all that meets there shares the point."""

    def __init__(self, c, half, foot, spring, levels=()):
        self.c, self.half, self.foot, self.spring, self.levels = c, half, foot, spring, levels

    def _turns(self, r):
        """The angles, in degrees from the right, of the points on the circle with the radius r."""
        cuts = [math.degrees(math.asin((z - self.spring) / r)) for z in self.levels
                if 0 < z - self.spring < r]  # fmt: skip
        cuts += [180 - t for t in cuts]
        even = [i * STEP for i in range(29)]
        return sorted([*cuts, *(t for t in even if all(abs(t - x) > 1 for x in cuts))])

    def _on(self, r, t):
        t = math.radians(t)
        return self.c + r * math.cos(t), self.spring + r * math.sin(t)

    def right(self, r, z0, z1):
        """Up the right side of the arch with the half width r, from one height to another."""
        low = math.degrees(math.asin(max(0.0, min(1.0, (z0 - self.spring) / r))))
        high = math.degrees(math.asin(max(0.0, min(1.0, (z1 - self.spring) / r))))
        foot = [(self.c + r, z0)] if z0 < self.spring else []
        if z1 <= self.spring:
            return [*foot, (self.c + r, z1)]
        return foot + [self._on(r, t) for t in self._turns(r) if low - 1e-6 <= t <= high + 1e-6]

    def left(self, r, z0, z1):
        return [(2 * self.c - a, z) for a, z in self.right(r, z0, z1)]

    def top(self, r):
        return self.spring + r

    def over(self, r, z):
        """From the right side at the height z over the crown and down to the left side there."""
        up = self.right(r, z, self.top(r))
        return up + [(2 * self.c - a, h) for a, h in reversed(up[:-1])]

    def inside(self, r, z0, z1=None):
        """What lies inside the half width r between two heights, or over the lower one."""
        if z1 is None:
            return self.over(r, z0)
        return [*self.right(r, z0, z1), *reversed(self.left(r, z0, z1))]


def _beside(arch, r, z, top):
    """Both halves of the wall over the height z round the outline with the half width r."""
    curve, more = arch.over(r, z), arch.half * 0 + r + EDGE
    k = len(curve) // 2
    crown = (arch.c, top)
    right = [(arch.c + more, z), (arch.c + more, top), crown, *reversed(curve[: k + 1])]
    left = [crown, (arch.c - more, top), (arch.c - more, z), *reversed(curve[k:])]
    return [right, left]


def wall(long, z, arches, w, joints=()):
    """The skin of a wall from z[0] to z[1] round its arches: a stone base, a band on which the
    rings stand, the rings, the wall between them, and fine joints at the places `joints`."""
    (foot, top), (b0, b1), base = z, w["band"]["z"], w["base"]
    r = w["ring"]["wide"]
    if any(a.spring < b0 for a in arches):
        raise ValueError("an arch springs from the band at its ring's foot or from over it")
    pieces, low, high = [], [], []
    for a in arches:
        ring = a.half + r
        over = a.top(ring) + EDGE
        pieces.append(
            Piece([*a.over(ring, b1), *reversed(a.over(a.half, b1))], -w["ring"]["out"], "stone")
        )
        pieces += [Piece(p, 0.0, "wall") for p in _beside(a, ring, b1, over)]
        low.append((a.c - a.half, a.c + a.half, a.foot, b0))
        high.append((a.c - ring - EDGE, a.c + ring + EDGE, b1, over))
        if s := w.get("sill"):
            slab = (a.c - a.half - s["more"], a.c + a.half + s["more"], a.foot - s["tall"], a.foot)
            pieces.append(Piece(box(*slab), -s["out"], "stone"))
            low.append(slab)
    e = w.get("joint", 0.012) / 2
    cuts = [(a - e, a + e, *zz) for a in joints for zz in ((base["top"], b0), (b1, top))]
    pieces += [Piece(box(*c), 0.008, "wall") for c in cuts]
    pieces += layers((0, long), (foot, base["top"]), low, -base["out"], "stone")
    pieces += layers((0, long), (base["top"], b0), [*low, *cuts], 0.0)
    pieces += layers((0, long), (b1, top), [*high, *cuts], 0.0)
    return pieces + _band(long, (b0, b1), sorted(arches, key=lambda a: a.c), w["band"])


def _band(long, z, arches, band):
    """The band between the arches, from one curve to the next."""
    out, before = [], None
    for a in [*arches, None]:
        left = [(0, z[0]), (0, z[1])] if before is None else before.right(before.half, *z)
        right = [(long, z[0]), (long, z[1])] if a is None else a.left(a.half, *z)
        out.append(Piece([*right, *reversed(left)], -band["out"], band["what"]))
        before = a
    return out


def _case(arch, e, d, closed):
    """The outer frame, `e` wide, that follows the opening; `closed` also runs along its foot."""
    r, c, foot = arch.half, arch.c, arch.foot
    if closed:
        whole, inner = (
            [(c - r + v, foot + v), (c + r - v, foot + v), *arch.over(r - v, arch.spring)]
            for v in (0, e)
        )
        return [Piece(p, d, "door") for p in around(whole, [inner])]
    inner = [(c - r + e, foot), *reversed(arch.over(r - e, arch.spring)), (c + r - e, foot)]
    return [Piece([(c - r, foot), *inner, (c + r, foot), *arch.over(r, arch.spring)], d, "door")]


def _fan(arch, r, z, bars, half):
    """The panes over the height z inside the half width r, between upright bars."""
    wide = math.sqrt(r * r - max(0.0, z - arch.spring) ** 2)
    edges = [-wide, *(v for b in bars for v in (b - half, b + half)), wide]
    out = []
    for x0, x1 in zip(edges[::2], edges[1::2], strict=True):
        t0, t1 = (math.degrees(math.acos(x / r)) for x in (x1, x0))
        turns = [t0, *(t for t in (i * STEP for i in range(29)) if t0 + 1 < t < t1 - 1), t1]
        out.append([(arch.c + x0, z), (arch.c + x1, z), *(arch._on(r, t) for t in turns[1:-1])])
        ends = [arch._on(r, t) for t in (t0, t1)]
        ring = out[-1]
        ring[2:] = [p for p in (ends[0], *ring[2:], ends[1]) if math.dist(p, ring[0]) > 1e-6
                    and math.dist(p, ring[1]) > 1e-6]  # fmt: skip
    return out


def _filled(outline, panes, d, back):
    """A frame round panes of glass that lie `back` behind it."""
    frame = [Piece(p, d, "door") for p in around(outline, panes)]
    return frame + [Piece(p, d + back, "glass") for p in panes]


def window(arch, g):
    """The window in an arch: upright bars and one level bar where the ring stands."""
    d, e, (z0, z1), half = g["front"], g["case"], g["level"], g["bar"] / 2
    r, rim, bars, foot = arch.half - e, g["rim"], g["bars"], arch.foot + e
    out = _case(arch, e, d, True)
    out.append(Piece(arch.inside(r, z0, z1), d - 0.01, "door"))
    edges = [rim - r, *(v for b in bars for v in (b - half, b + half)), r - rim]
    low = [
        box(arch.c + a, arch.c + b, foot + rim, z0 - rim)
        for a, b in zip(edges[::2], edges[1::2], strict=True)
    ]
    out += _filled(arch.inside(r, foot, z0), low, d + g["sash"], g["pane"])
    high = _fan(arch, r - rim, z1 + rim, bars, half)
    return out + _filled(arch.inside(r, z1), high, d + g["sash"], g["pane"])


def door(arch, g):
    """Two glass leaves under a level bar and a half round pane."""
    d, e, (z0, z1) = g["front"], g["case"], g["level"]
    r, rim, c = arch.half - e, g["rim"], arch.c
    out = _case(arch, e, d, False)
    out.append(Piece(arch.inside(r, z0, z1), d - 0.02, "door"))
    x0, x1 = g["glass"]
    panes = [box(c + a, c + b, *g["panes"]) for a, b in ((-x1, -x0), (x0, x1))]
    post = box(c - g["post"], c + g["post"], arch.foot, z0)
    left = [*box(c - r, c - g["post"], arch.foot, z0)]
    right = [*box(c + g["post"], c + r, arch.foot, z0)]
    if z0 > arch.spring:
        raise ValueError("the bar over a door lies on the spring of its arch or under it")
    out.append(Piece(post, d + g["leaf"] - 0.012, "door"))
    for leaf, pane in ((left, panes[0]), (right, panes[1])):
        out += _filled(leaf, [pane], d + g["leaf"], g["pane"])
    return out + _filled(
        arch.inside(r, z1), _fan(arch, r - rim, z1 + rim, [], 0), d + rim, g["pane"]
    )
