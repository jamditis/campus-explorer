"""Wings and tail as sheets through the middle lines of their long feathers.

A sheet has two coordinates: u counts the long feathers, v runs along them from root (0) to end
(1). Feathers and coverts are laid out in u and v and then set in space, so each row follows the
bend of the wing.
"""

from typing import NamedTuple

import numpy as np
from redhawk import mesh, picture, plumage

FINE = 33  # points along each feather line
COVERT = plumage.pattern(  # a plump shingle: its root sunk, its end over the next row
    [(0, 0, -1.0), (0.32, -0.46, -0.6), (0.82, -0.5, 0.0), (1, -0.36, 0.4), (1, 0.36, 0.4)],
    [(0.32, 0.10, 0.35), (0.76, 0.12, 1.0)],
    [(0, 0, -1.0), (0.32, 0.46, -0.6), (0.82, 0.5, 0.0), (1, 0.36, 0.4)],
)
SHAFT = 8  # the vertex in the middle of its shaft
# how the shading of a blade leans toward its inner side at the six points of `Sheet.blade`
ROUND = (0.6, 0.35, -0.25, -0.6, -0.35, 0.25)
# how far across it each strip between two of them begins and ends. On both faces the vane that
# lies under a neighbour's edge is the one below 0, where the feathers' picture is dark
SPREAD = ((1, 0.70), (0.70, 0), (0, -1), (1, 0.62), (0.62, 0), (0, -1))
SLAT = 0.7  # how much higher than the middle the free side of a covert lies, in lifts per width


class Row(NamedTuple):
    """A row of coverts. The rules are places u along the wing with a value at each."""

    start: tuple  # rule: where along the long feathers (v) they begin
    end: tuple  # rule: and where they end
    wide: float  # width in long feathers
    lift: float  # how high they swell
    first: float = 0.0  # from which long feather on
    lean: tuple = ((0, 0),)  # rule: how many long feathers further the end lies than the root
    every: float = 1.0  # how many long feathers it is from one to the next


def slim(count):
    """How a long feather's thickness falls over its `count` stations from root to end."""
    return np.linspace(1.15, 0.8, count)


def curve(points, t):
    """A cubic curve of four control points at t (0 to 1)."""
    t = np.asarray(t)[:, None]
    a, b, c, d = np.asarray(points, float).reshape(4, 3)
    return (1 - t) ** 3 * a + 3 * t * (1 - t) ** 2 * b + 3 * t * t * (1 - t) * c + t**3 * d


def even(line, n):
    """A polyline cut into n points at equal steps."""
    way = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    q = np.linspace(0, way[-1], n)
    return np.stack([np.interp(q, way, line[:, k]) for k in range(3)], 1)


def unit(v):
    """Vectors at length one."""
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


class Sheet:
    """`lines`: the feathers' middle lines, FINE points each. `way`: 1 when, seen from the back of
    the sheet with the feathers pointing away, the first one lies to the right; else -1."""

    # the wedge between the feathers: at places v, how far it reaches from the middle to the back
    # and to the underside; and by feather, the v where it runs out and how thick it is there
    thick = ((0.0, 0.03, 0.03),)
    ends = ((0, 1), (1.0, 1.0))
    full = ((0, 1), (1.0, 1.0))  # and by feather, what share of the thickness it has
    edge = 0.005
    rest = thick  # and how far from the middle the coverts lie, on the back and on the underside

    def __init__(self, lines, way):
        self.lines, self.way = np.asarray(lines, float), way
        self.count = len(self.lines)
        self.long = np.linalg.norm(np.diff(self.lines, axis=1), axis=2).sum(axis=1).mean()
        along = unit(np.gradient(self.lines, axis=1))
        across = np.gradient(self.lines, axis=0)
        across = unit(across - (across * along).sum(-1, keepdims=True) * along)
        for _ in range(3):  # one calm sheet: no twist from feather to feather
            wide = np.concatenate([across[:1], across, across[-1:]])
            across = unit(wide[:-2] + 2 * wide[1:-1] + wide[2:])
        out = unit(np.cross(along, across) * way)
        self.sheet = np.concatenate([self.lines, along, out], axis=2)

    def at(self, u, v):
        """Point, way along the feathers and way up (off the sheet's back) at places u, v; a little
        before the roots (v below 0) the sheet goes straight on."""
        u = np.clip(np.asarray(u, float), 0, self.count - 1)
        ahead = np.minimum(v, 0)
        v = np.clip(np.asarray(v, float), 0, 1) * (FINE - 1)
        i, j = np.minimum(u.astype(int), self.count - 2), np.minimum(v.astype(int), FINE - 2)
        a, b = (u - i)[..., None], (v - j)[..., None]
        s = self.sheet
        out = (1 - a) * ((1 - b) * s[i, j] + b * s[i, j + 1])
        out = out + a * ((1 - b) * s[i + 1, j] + b * s[i + 1, j + 1])
        along = unit(out[..., 3:6])
        return out[..., :3] + (ahead * self.long)[..., None] * along, along, unit(out[..., 6:])

    def base(self, steps=13):
        """What the coverts lie on: a wedge that runs out between the long feathers, and beside the
        last one where `hem` tells."""
        places, *thick = np.array([*self.thick, (1, self.edge, self.edge)]).T
        thick = np.array(thick)
        rings = []
        for u in np.linspace(0, self.count - 1, steps):
            v = np.minimum(places, np.interp(u, *self.ends))
            p, _, out = self.at(np.full(len(v), u), v)
            rings.append(self._section(p, out, np.interp(u, *self.full) * thick))
        hem = self.hem(p)
        if hem is not None:
            rings.append(self._section(hem, out, 0.4 * thick))
        rings = np.array(rings)
        return mesh.tube(rings if self.way > 0 else rings[:, ::-1])

    def _section(self, p, out, thick):
        up, down = p + out * thick[0][:, None], p - out * thick[1][:, None]
        return np.concatenate([up, down[::-1]])

    def hem(self, p):
        """Where the wedge goes on to from points `p` along the last feather, if it does."""
        return None

    def coverts(self, row, face):
        """One row of coverts on the sheet's back (face 1) or its underside (-1)."""
        points, faces = COVERT
        u0 = np.arange(row.first, self.count - 0.4, row.every)
        n = len(u0)
        rng = np.random.default_rng(int(1000 * row.lift) + face + 7 * self.way)
        u0 = u0 + rng.uniform(-0.24, 0.24, n)
        start, end, lean = (
            np.interp(u0, *np.array(rule, float).T) for rule in (row.start, row.end, row.lean)
        )
        end = end + rng.uniform(-0.055, 0.045, n)
        lean = lean + rng.uniform(-0.45, 0.45, n)  # no two lie alike
        wide = row.wide * rng.uniform(0.90, 1.18, n)[:, None]
        a, b, h = points.T
        turn = self.way * face
        u = u0[:, None] + b * wide * turn + (a - 0.5) * lean[:, None]
        v = start[:, None] + a * (end - start)[:, None]
        p, _, out = self.at(u, v)
        (place, *rest), (at, *thick) = np.array(self.rest).T, np.array(self.thick).T
        less = (1 - np.interp(u, *self.full)) * np.interp(v, at, thick[face < 0])
        high = np.interp(v, place, rest[face < 0]) - less
        high = high + (h - SLAT * b * turn * face) * row.lift
        high[:, 0] = 0  # their roots in the wedge or in the long feathers
        q = p + out * (face * high)[..., None]
        index = faces[None] + len(points) * np.arange(n)[:, None, None]
        return q.reshape(-1, 3), index.reshape(-1, 3)

    def spacing(self, v):
        """How far apart neighbouring long feathers lie at places v, across them and within the
        sheet: rows of (from the last one, to the next one), feather by feather."""
        p, along, out = self.at(np.arange(self.count)[:, None], np.asarray(v)[None])
        step = np.diff(p, axis=0)
        for way in (along, out):
            way = unit(way[1:] + way[:-1])
            step = step - (step * way).sum(-1, keepdims=True) * way
        step = np.linalg.norm(step, axis=-1)
        step = np.concatenate([step[:1], step, step[-1:]])
        return np.stack([step[:-1], step[1:]], -1)

    def blade(self, i, v, inner, outer, tilt, thick):
        """One long feather, a plump board seen from both faces, with its widths toward the next
        (`inner`) and the last one (`outer`) at places `v`.

        It lies aslant like a slat: on the underside its inner vane covers the next feather and
        ends in a round edge, on the back its outer vane covers the last one. `thick`: half its
        thickness.
        """
        p, along, out = self.at(np.full(len(v), i), np.asarray(v, float))
        side = np.cross(out, along) * self.way  # toward the next feather
        a, b, tilt = (np.broadcast_to(n, len(v))[:, None] for n in (inner, outer, tilt))
        thick = thick * slim(len(v))[:, None]
        ring = [
            p + side * a - out * (a * tilt - 0.15 * thick),  # inner edge
            p + side * 0.70 * a - out * (0.7 * a * tilt + 0.9 * thick),  # its shoulder below
            p - out * 1.1 * thick,  # shaft below
            p - side * b + out * (b * tilt - 0.15 * thick),  # outer edge
            p - side * 0.62 * b + out * (0.62 * b * tilt + 0.9 * thick),  # its shoulder above
            p + out * 1.1 * thick,  # shaft above
        ]
        return mesh.tube(np.stack(ring if self.way < 0 else ring[::-1], 1))

    def rounded(self, shape):
        """How the shading of a long feather leans at each triangle corner, so that its vanes look
        like the two sides of a round body."""
        verts, faces = shape
        rings = verts[: len(verts) // 6 * 6].reshape(-1, 6, 3)
        lean = np.array(ROUND if self.way < 0 else ROUND[::-1])
        side = unit(rings[:, np.argmax(lean)] - rings[:, np.argmin(lean)])
        out = np.zeros(verts.shape)
        out[: 6 * len(rings)] = (side[:, None] * lean[None, :, None]).reshape(-1, 3)
        return out[faces]

    def spots(self, i):
        """Where the triangle corners of long feather `i` lie in the feathers' picture."""
        v = np.asarray(self.places(i), float)
        strip, side, ring = mesh.strips(len(v), 6)
        spread = np.array(SPREAD, float)
        if self.way > 0:
            spread = np.roll(spread[::-1, ::-1], -1, axis=0)
        across = (1 - side) * spread[strip, 0] + side * spread[strip, 1]
        along = 1 - (1 - v[ring]) * self.long / picture.CELLS["flight"][-1]
        return picture.place("flight", i, across, along)
