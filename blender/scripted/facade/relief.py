"""The outer skin of a wall whose face steps in and out: recesses, frames, panes, ribs, sills.

Pure. Everything that lies at another depth than the wall's face is a patch on it, and the skin is
one closed surface over all of them, so a window has its reveal, its frame and its pane without any
face behind another. A face is a ring of (s, u, z), anticlockwise as seen from outside.
"""

import math


class Patch:
    """The rectangle between two values of `a` and two of `z`, `d` behind the wall's face (a minus
    stands out), made of `what`; None is a hole in the wall."""

    def __init__(self, a0, a1, z0, z1, d, what):
        self.a, self.z, self.d, self.what = (a0, a1), (z0, z1), d, what

    def covers(self, a, z):
        return self.a[0] < a < self.a[1] and self.z[0] < z < self.z[1]


def window(a, z, back, bar, posts=(), rails=(), pane=0.035):
    """The patches of a window: a frame `back` behind the face with posts at their `a` and rails at
    their `z`, all `bar` wide, and the pane `pane` behind the frame."""
    half = bar / 2
    inside = a[0] + bar, a[1] - bar, z[0] + bar, z[1] - bar
    out = [Patch(*a, *z, back, "maroon"), Patch(*inside, back + pane, "glass")]
    out += [Patch(p - half, p + half, *inside[2:], back, "maroon") for p in posts]
    return out + [Patch(*inside[:2], h - half, h + half, back, "maroon") for h in rails]


def _cuts(ends, values):
    """The grid's lines: both ends and every value between them, near ones taken as one."""
    out = []
    for v in sorted({*ends, *(v for v in values if ends[0] < v < ends[1])}):
        if not out or v - out[-1] > 1e-5:
            out.append(v)
    out[-1] = ends[1]
    return out


def _nearest(values, v):
    return min(range(len(values)), key=lambda i: abs(values[i] - v))


def _blocks(cells):
    """The cells gathered into rectangles of one kind: [(i0, i1, j0, j1, kind)], ends open. Tall
    ones first and both ends of the wall before the rest, so that at a corner of the building only
    what reaches the corner leaves points for the next wall to match."""
    left, out, last = dict(cells), [], max(i for i, _ in cells)
    for i, j in sorted(cells, key=lambda c: (c[0] not in (0, last), c)):
        if (i, j) not in left:
            continue
        kind, i1, j1 = left[i, j], i + 1, j + 1
        while left.get((i, j1)) == kind:
            j1 += 1
        while all(left.get((i1, k)) == kind for k in range(j, j1)):
            i1 += 1
        for k in range(i, i1):
            for m in range(j, j1):
                del left[k, m]
        out.append((i, i1, j, j1, kind))
    return out


def skin(line, a, z, patches, corners=(False, False), nodes=(), face="wall"):
    """The skin between two values of `a` and of `z`: {what: [ring]}.

    Later patches lie over earlier ones. At an end that `corners` marks, the next wall stands at a
    right angle and the skin runs on to meet it at every depth. `nodes` are more points (a, z) that
    its outline must have, where other faces join on.
    """
    xs = _cuts(a, [v for p in patches for v in p.a] + [n[0] for n in nodes])
    zs = _cuts(z, [v for p in patches for v in p.z] + [n[1] for n in nodes])

    def kind(x, h):
        for p in reversed(patches):
            if p.covers(x, h):
                return (round(p.d, 5), p.what)
        return (0.0, face)

    def middle(v, i):
        return (v[i] + v[i + 1]) / 2

    cells = {
        (i, j): kind(middle(xs, i), middle(zs, j))
        for i in range(len(xs) - 1)
        for j in range(len(zs) - 1)
    }
    blocks = _blocks(cells)
    marks = {(i, j) for i0, i1, j0, j1, _ in blocks for i in (i0, i1) for j in (j0, j1)}
    near = [
        (min(xs, key=lambda v: abs(v - x)), min(zs, key=lambda v: abs(v - h))) for x, h in nodes
    ]
    marks |= {(xs.index(x), zs.index(h)) for x, h in near}

    def at(i, j, d):
        x = xs[i]
        if corners[0] and i == 0:
            x += d
        if corners[1] and i == len(xs) - 1:
            x -= d
        return (*line.at(x, d), zs[j])

    def depths(i, j, d, e):
        """The depths at which something meets the grid's line at a point, from d to e."""
        around = (cells.get((i - k, j - m), (None, None)) for k in (0, 1) for m in (0, 1))
        met = {c[0] for c in around if c[1]}
        return sorted((v for v in met if min(d, e) < v < max(d, e)), reverse=d > e)

    out = {}
    for i0, i1, j0, j1, (d, what) in blocks:
        if what is None:
            continue
        sides = (
            [(i, j0) for i in range(i0, i1 + 1)],
            [(i1, j) for j in range(j0, j1 + 1)],
            [(i, j1) for i in range(i1, i0 - 1, -1)],
            [(i0, j) for j in range(j1, j0 - 1, -1)],
        )
        beyond = ((0, -1), (0, 0), (0, 0), (-1, 0))
        ring = []
        for side, (di, dj) in zip(sides, beyond, strict=True):
            stops = [n for n in side if n in marks]
            ring += [at(i, j, d) for i, j in stops[:-1]]
            for p, q in zip(stops, stops[1:], strict=False):
                e, other = cells.get(
                    (min(p[0], q[0]) + di, min(p[1], q[1]) + dj), (d, None)
                )  # fmt: skip
                if other is None or e <= d:
                    continue
                # a step: the side of what stands further out
                step = [at(*q, d), at(*p, d)]
                step += [at(*p, v) for v in (*depths(*p, d, e), e)]
                step += [at(*q, v) for v in (e, *depths(*q, e, d))]
                out.setdefault(what, []).append(step)
        out.setdefault(what, []).append(ring)
    return out


def merged(*skins):
    """Several skins as one."""
    out = {}
    for s in skins:
        for what, faces in s.items():
            out.setdefault(what, []).extend(faces)
    return out


def rim(skins):
    """The open edges of a skin: {point: the next one}, each point rounded to 0.1 mm."""
    edges = {}
    for ring in (f for faces in skins.values() for f in faces):
        at = [tuple(round(c, 4) for c in p) for p in ring]
        for p, q in zip(at, at[1:] + at[:1], strict=True):
            edges[p, q] = edges.get((p, q), 0) + 1
    return {p: q for (p, q), n in edges.items() if n > edges.get((q, p), 0)}


def walk(open_edges, start, stop):
    """The points along the open edges from the one nearest `start` to the one nearest `stop`."""
    p, last = (min(open_edges, key=lambda q: math.dist(q, x)) for x in (start, stop))
    out = [p]
    while p != last:
        p = open_edges[p]
        out.append(p)
        if len(out) > len(open_edges) + 1:
            raise ValueError("the open edges do not lead there")
    return out
