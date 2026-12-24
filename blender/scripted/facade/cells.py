"""Bodies made of blocks between shared grid lines: a wall seen from both sides, with its frames and
panes, comes out as one closed surface. Pure; faces are rings of (s, u, z) that look out.

A block is ((x0, x1), (d0, d1), (z0, z1), what): `x` runs to the right as seen from outside, `d`
goes into the wall and `z` up. Later blocks take the place of earlier ones, and None leaves air.
"""


def _lines(blocks, axis, more=()):
    """The grid's lines along an axis, near ones taken as one."""
    out = []
    for v in sorted({v for block in blocks for v in block[axis]} | set(more)):
        if not out or v - out[-1] > 1e-5:
            out.append(v)
    return out


def _span(lines, ends):
    a, b = (min(range(len(lines)), key=lambda i: abs(lines[i] - v)) for v in ends)
    return range(a, b)


def _sheets(cells, knots):
    """The cells of one plane gathered into rectangles [(i0, i1, j0, j1), what]; none reaches over
    a line `i` or `j` of `knots`."""
    left, out = dict(cells), []
    for i, j in sorted(cells):
        if (i, j) not in left:
            continue
        what, i1, j1 = left[i, j], i + 1, j + 1
        while j1 not in knots[1] and left.get((i, j1)) == what:
            j1 += 1
        while i1 not in knots[0] and all(left.get((i1, k)) == what for k in range(j, j1)):
            i1 += 1
        for a in range(i, i1):
            for b in range(j, j1):
                del left[a, b]
        out.append(((i, i1, j, j1), what))
    return out


def body(blocks, at, bends=()):
    """{what: faces} of the blocks. `at` gives (x, d, z) its place; where it bends along `x`, the
    places are listed in `bends`, so that every face stays flat."""
    ends = [min(b[0][0] for b in blocks), max(b[0][1] for b in blocks)]
    bends = [x for x in bends if ends[0] < x < ends[1]]
    lines = [_lines(blocks, 0, bends), _lines(blocks, 1), _lines(blocks, 2)]
    full = {}
    for *spans, what in blocks:
        ranges = [_span(line, ends) for line, ends in zip(lines, spans, strict=True)]
        for i in ranges[0]:
            for j in ranges[1]:
                for k in ranges[2]:
                    full[i, j, k] = what
    full = {cell: what for cell, what in full.items() if what is not None}
    turns = {_span(lines[0], (lines[0][0], x)).stop for x in bends}
    planes = {}
    for cell, what in full.items():
        for axis in range(3):
            for way in (0, 1):
                near = list(cell)
                near[axis] += 2 * way - 1
                if tuple(near) not in full:
                    i, j = (cell[a] for a in range(3) if a != axis)
                    planes.setdefault((axis, way, cell[axis] + way), {})[i, j] = what
    rings, marks = [], [set(), set(), set()]
    for (axis, way, level), cells in planes.items():
        knots = (turns if axis else (), ())
        for (i0, i1, j0, j1), what in _sheets(cells, knots):
            ring = [(i0, j0), (i1, j0), (i1, j1), (i0, j1)]
            ring = [(*p[:axis], level, *p[axis:]) for p in ring]
            rings.append((ring if (axis == 1) != (way == 1) else ring[::-1], what))
            for p in ring:  # each corner cuts the edges that run past it on the grid's lines
                for a in range(3):
                    marks[a].add(p)
    met, out = set().union(*marks), {}
    for ring, what in rings:
        whole = []
        for p, q in zip(ring, [*ring[1:], ring[0]], strict=True):
            axis = next(a for a in range(3) if p[a] != q[a])
            step = 1 if q[axis] > p[axis] else -1
            for v in range(p[axis], q[axis], step):
                point = (*p[:axis], v, *p[axis + 1 :])
                if v == p[axis] or point in met or (axis == 0 and v in turns):
                    whole.append(at(*(line[c] for line, c in zip(lines, point, strict=True))))
        out.setdefault(what, []).append(whole)
    return out


def glazed(x, z, n, lites=2, rails=(), what=("frame", "clear")):
    """The blocks of a window in a wall `n["thick"]` deep: the opening, a frame `n["back"]` behind
    the face and `n["deep"]` deep with stiles and rails `n["bar"]` wide, posts `n["post"]` wide
    between its `lites`, `n["rail"]` wide bars at the heights `rails`, and one pane in each."""
    (x0, x1), (z0, z1), d = x, z, (n["back"], n["back"] + n["deep"])
    middle = (d[0] + d[1]) / 2
    pane = middle - n["pane"] / 2, middle + n["pane"] / 2
    out = [(x, (0.0, n["thick"]), z, None), (x, d, z, what[0])]
    wide = (x1 - x0 - 2 * n["bar"] - (lites - 1) * n["post"]) / lites
    edges = [z0 + n["bar"], *(h + e * n["rail"] / 2 for h in rails for e in (-1, 1)), z1 - n["bar"]]
    for k in range(lites):
        a = x0 + n["bar"] + k * (wide + n["post"])
        for low, high in zip(edges[::2], edges[1::2], strict=True):
            out += [((a, a + wide), d, (low, high), None)]
            out += [((a, a + wide), pane, (low, high), what[1])]
    return out
