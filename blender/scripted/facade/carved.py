"""Thick walls that show both their faces and what lies in their openings: boxes put together and
cut out of one another, closed into one shell. relief.py shapes one face of a wall; this is for
walls that people see from inside too, and for rooms in a solid block. Pure.

A box is (s, u, z, what), with two values each of s, u and z; `what` is its material key, or None
where nothing is left. Later boxes take the place of earlier ones.
"""

from bisect import bisect_left, bisect_right
from collections import defaultdict

import numpy as np

from .lines import Line

NEAR = 1e-5  # m: grid lines closer than this are one


class Side:
    """A straight wall that runs with one of the frame's axes and is told its places by the frame's
    own numbers: s on a wall that looks south or north, u on the others. `heading` as in lines.py:
    0 for one that looks south, 90 east, 180 north and 270 west."""

    def __init__(self, face, heading):
        self.line = Line((0.0, face) if heading % 180 == 0 else (face, 0.0), heading)
        self.sign = 1 if heading < 180 else -1

    def a(self, places):
        """What lies between two places along the wall, as two values of the line's `a`."""
        return tuple(sorted(self.sign * c for c in places))

    def box(self, places, d, z, what):
        return on(self.line, self.a(places), d, z, what)


def on(line, a, d, z, what):
    """The box along a wall that runs with one of the frame's axes: two values each of `a`, `d`
    and `z`, as in lines.py."""
    s, u = (tuple(sorted(v)) for v in zip(line.at(a[0], d[0]), line.at(a[1], d[1]), strict=True))
    return s, u, tuple(z), what


def shell(boxes, seen=()):
    """The surface of the boxes as {material key: [ring]}, without an open edge or a point of one
    face on the edge of another. `seen` names boxes of air, {what: key}: a face that looks into
    one takes that key instead of its own body's, as the inside of an outer wall does."""
    lines = [_lines([v for b in boxes for v in b[k]]) for k in range(3)]
    names = [None, *dict.fromkeys(b[3] for b in boxes if b[3] is not None)]
    seen = dict(seen)
    grid = np.zeros([len(v) + 1 for v in lines], dtype=np.int16)  # with a rim of air
    for *spans, what in boxes:
        cut = (
            slice(_index(v, s[0]) + 1, _index(v, s[1]) + 1)
            for v, s in zip(lines, spans, strict=True)
        )
        grid[tuple(cut)] = names.index(what)
    air = np.array([n is None or n in seen for n in names])
    keys = [None, *dict.fromkeys([*(n for n in names[1:] if n not in seen), *seen.values()])]
    own = np.array([0 if air[i] else keys.index(n) for i, n in enumerate(names)])
    into = np.array([keys.index(seen[n]) if n in seen else 0 for n in names])
    flats = []
    for axis in range(3):
        cells = np.moveaxis(grid, (axis, (axis + 1) % 3, (axis + 2) % 3), (0, 1, 2))
        for body, look, way in ((cells[:-1], cells[1:], 1), (cells[1:], cells[:-1], -1)):
            face = np.where(air[look], np.where(into[look] > 0, into[look], own[body]), 0)
            face = np.where(air[body], 0, face)
            for p in np.flatnonzero(face.any(axis=(1, 2))):
                flats += [(axis, way, int(p), *r) for r in _rectangles(face[p])]
    out = defaultdict(list)
    for key, ring in _rings(flats, lines):
        out[keys[key]].append(ring)
    return dict(out)


def parted(rings):
    """Faces told apart by the way they look: (up, down, to the sides)."""
    out = [], [], []
    for r in rings:
        flat = max(p[2] for p in r) - min(p[2] for p in r) < NEAR
        turn = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(r, [*r[1:], r[0]], strict=True))
        out[(0 if turn > 0 else 1) if flat else 2].append(r)
    return out


def _lines(values):
    out = []
    for v in sorted(values):
        if not out or v - out[-1] > NEAR:
            out.append(v)
    return out


def _index(values, v):
    i = bisect_left(values, v)
    return i if i < len(values) and values[i] - v <= NEAR else i - 1


def _rectangles(face):
    """A layer of the grid gathered into rectangles of one key: (b0, b1, c0, c1, key), in the grid
    lines' own count. The rim of air is one cell wide, so cell i lies between lines i - 1 and i."""
    left, out = face.copy(), []
    for b, c in zip(*(v.tolist() for v in np.nonzero(face)), strict=True):
        key = left[b, c]
        if not key:
            continue
        c1 = c + 1
        while c1 < left.shape[1] and left[b, c1] == key:
            c1 += 1
        b1 = b + 1
        while b1 < left.shape[0] and (left[b1, c:c1] == key).all():
            b1 += 1
        left[b:b1, c:c1] = 0
        out.append((b - 1, b1 - 1, c - 1, c1 - 1, int(key)))
    return out


def _rings(flats, lines):
    """The rectangles as rings, each with the corners of its neighbours that lie on its edges."""
    met = [defaultdict(set) for _ in range(3)]  # per axis: what lies on each line along it

    def corner(axis, p, b, c):
        at = [0, 0, 0]
        at[axis], at[(axis + 1) % 3], at[(axis + 2) % 3] = p, b, c
        return tuple(at)

    for axis, _, p, b0, b1, c0, c1, _ in flats:
        for at in (corner(axis, p, b, c) for b in (b0, b1) for c in (c0, c1)):
            for k in range(3):
                met[k][at[(k + 1) % 3], at[(k + 2) % 3]].add(at[k])
    ways = [{k: sorted(v) for k, v in m.items()} for m in met]
    for axis, way, p, b0, b1, c0, c1, key in flats:
        turn = [corner(axis, p, *q) for q in ((b0, c0), (b1, c0), (b1, c1), (b0, c1))]
        if way < 0:
            turn.reverse()
        ring = []
        for at, to in zip(turn, [*turn[1:], turn[0]], strict=True):
            k = next(i for i in range(3) if at[i] != to[i])
            row = ways[k][at[(k + 1) % 3], at[(k + 2) % 3]]
            lo, hi = sorted((at[k], to[k]))
            stops = row[bisect_right(row, lo) : bisect_left(row, hi)]
            ring.append(at)
            ring += [(*at[:k], v, *at[k + 1 :]) for v in (stops if at[k] < to[k] else stops[::-1])]
        yield key, [tuple(lines[i][v] for i, v in enumerate(at)) for at in ring]
