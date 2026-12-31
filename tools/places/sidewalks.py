"""Sidewalks beside the streets of a town where the map has none, for build_paths.py.

OpenStreetMap draws the sidewalks of Bloomfield's main streets as ways of their own and leaves the
others out, but the town's plan (tools/town/<town>/plan.json, `pave`) has their paving. Each side of
a street that has paving and no mapped walk gets a walk along the middle of that paving. The walks
of two streets meet at the corner, each street with walks can be crossed at a junction, and a
driveway or a footpath that cuts a walk is joined to it. Standard library only.
"""

from __future__ import annotations

import math

STREET, CROSSING, BESIDE = 4, 8, 32  # BESIDE: a street with a walk beside it, no place to walk
SERVICE = 1024  # while building: a driveway or a lane of a car park, which has no walks of its own
CELL_M = 0.5
NEAR_M, FAR_M = 2.5, 15.0  # a sidewalk lies this far from the middle of its street
INNER_M = 1.5  # how far in from its curb a walker keeps on broad paving
SAMPLE_M = 4.0
PART = 0.6  # of a street's piece that must have the walk
LINK_M = 14.0  # how far a walk may reach for the one it goes on in
CORNER_M = 9.0  # a street is crossed this far from the middle of the junction
PIECE_M = 10.0  # paths that end this near to the others are joined to them
SEEN_M = 25.0  # a crossing this near to the junction is the junction's


class Paving:
    """The town's paving as a grid: `at(x, z)`."""

    def __init__(self, areas, box, frame):
        """`areas`: polygons as rings (outer, holes), in the plan's frame; `frame(x, z)`: there."""
        x0, y0, x1, y1 = box
        self.x0, self.y0, self.frame = x0, y0, frame
        self.w, self.h = round((x1 - x0) / CELL_M), round((y1 - y0) / CELL_M)
        self.cells = bytearray(self.w * self.h)
        for rings in areas:
            self._fill(rings)

    def _fill(self, rings):
        rows: dict[int, list[float]] = {}
        for ring in rings:
            for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1], strict=False):
                if ay == by:
                    continue
                if ay > by:
                    ax, ay, bx, by = bx, by, ax, ay
                first = max(0, math.ceil((ay - self.y0) / CELL_M - 0.5))
                last = min(self.h - 1, math.ceil((by - self.y0) / CELL_M - 0.5) - 1)
                for row in range(first, last + 1):
                    y = self.y0 + (row + 0.5) * CELL_M
                    rows.setdefault(row, []).append(ax + (bx - ax) * (y - ay) / (by - ay))
        for row, xs in rows.items():
            xs.sort()
            for a, b in zip(xs[::2], xs[1::2], strict=False):
                i = max(0, math.ceil((a - self.x0) / CELL_M - 0.5))
                j = min(self.w, math.ceil((b - self.x0) / CELL_M - 0.5))
                if j > i:
                    self.cells[row * self.w + i : row * self.w + j] = b"\1" * (j - i)

    def at(self, x: float, z: float) -> bool:
        px, py = self.frame(x, z)
        i, j = math.floor((px - self.x0) / CELL_M), math.floor((py - self.y0) / CELL_M)
        return 0 <= i < self.w and 0 <= j < self.h and bool(self.cells[j * self.w + i])


def foot(p, a, b):
    """(distance, t) from p to the segment ab."""
    dx, dz = b[0] - a[0], b[1] - a[1]
    t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / ((dx * dx + dz * dz) or 1e-9)
    t = max(0.0, min(1.0, t))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dz), t


def meet(p, u, q, v):
    """Where the lines p + s u and q + t v cross, or None when they run almost the same way."""
    d = u[0] * v[1] - u[1] * v[0]
    if abs(d) < 0.25:
        return None
    s = ((q[0] - p[0]) * v[1] - (q[1] - p[1]) * v[0]) / d
    return p[0] + s * u[0], p[1] + s * u[1]


class Walks:
    """The graph of build_paths.py (`nodes`, `edges`, changed in place) with the walks added."""

    def __init__(self, nodes, edges, paved):
        self.nodes, self.edges, self.paved = nodes, edges, paved
        self.mapped = [e for e in edges if not e[2] & (STREET | CROSSING)]
        self.sides = {}  # (edge index, side) -> metres from the middle, or "mapped"

    def look(self):
        """What each side of each street has."""
        for k, (a, b, flags, _g) in enumerate(self.edges):
            if not flags & STREET or flags & SERVICE:
                continue
            for side in (1, -1):
                has = self._side(self.nodes[a], self.nodes[b], side)
                if has:
                    self.sides[k, side] = has

    def _side(self, a, b, side):
        length = math.dist(a, b)
        if length < 0.5:
            return None
        ux, uz = (b[0] - a[0]) / length, (b[1] - a[1]) / length
        nx, nz = -uz * side, ux * side
        ends = min(8.0, length / 3)  # the corners at both ends are paved round, or road
        n = max(1, math.ceil((length - 2 * ends) / SAMPLE_M))
        mapped, found = 0, []
        for i in range(n + 1):
            m = ends + (length - 2 * ends) * i / n
            x, z = a[0] + ux * m, a[1] + uz * m
            mapped += self._mapped_beside((x, z), (ux, uz), (nx, nz))
            run = []
            for step in range(round((FAR_M - NEAR_M) / CELL_M) + 1):
                d = NEAR_M + step * CELL_M
                if self.paved(x + nx * d, z + nz * d):
                    run.append(d)
                elif len(run) > 1:
                    break
                else:
                    run = []
            if len(run) > 1:
                found.append(run[0] + min((run[-1] - run[0]) / 2, INNER_M))
        if mapped >= PART * (n + 1):
            return "mapped"
        return sorted(found)[len(found) // 2] if len(found) >= PART * (n + 1) else None

    def _mapped_beside(self, p, along, out) -> bool:
        for a, b, _f, _g in self.mapped:
            q, r = self.nodes[a], self.nodes[b]
            d, t = foot(p, q, r)
            if not NEAR_M <= d <= FAR_M:
                continue
            at = (q[0] + (r[0] - q[0]) * t - p[0], q[1] + (r[1] - q[1]) * t - p[1])
            way = math.dist(q, r) or 1e-9
            same = abs((r[0] - q[0]) * along[0] + (r[1] - q[1]) * along[1]) / way
            if same > 0.8 and (at[0] * out[0] + at[1] * out[1]) / d > 0.8:
                return True
        return False

    def build(self):
        self.look()
        streets = [k for k, e in enumerate(self.edges) if e[2] & STREET]
        arms: dict[int, list] = {}  # node -> [(angle, edge, +1 leaves it by the edge's own way)]
        for k, (a, b, _f, _g) in enumerate(self.edges):
            for n, far, way in ((a, b, 1), (b, a, -1)):
                p, q = self.nodes[n], self.nodes[far]
                arms.setdefault(n, []).append((math.atan2(q[1] - p[1], q[0] - p[0]), k, way))
        ends = {}  # (edge, side) -> {node: the walk's end there}
        links, crossed = [], []
        for n, here in arms.items():
            here.sort()
            self._junction(n, here, ends, links, crossed)
        for (k, _side), at in ends.items():
            a, b, flags, grade = self.edges[k]
            if a in at and b in at and at[a] != at[b]:
                self._add(at[a], at[b], flags & ~(STREET | CROSSING | SERVICE), grade)
        for k in streets:
            if self._has_walk(k):
                self.edges[k][2] |= BESIDE
        lines = {k: (e[0], e[1]) for k, e in enumerate(self.edges)}  # before the links split them
        for node, to in links:
            self._link(node, self.mapped if to is None else [self.edges[to]])
        for n, k, way in crossed:
            self._cross(n, lines[k][::way])
        self._join_pieces()

    def _own(self, k, side):
        has = self.sides.get((k, side))
        return has if isinstance(has, float) else None

    def _junction(self, n, here, ends, links, crossed):
        """The corners round node `n`, and the streets to cross there."""
        p, count = self.nodes[n], len(here)
        lit = [i for i, (_a, k, _w) in enumerate(here) if self._has_walk(k)]
        if not lit:
            return
        for at, i in enumerate(lit):
            j = lit[(at + 1) % len(lit)]
            (ai, ki, wi), (aj, kj, wj) = here[i], here[j]
            # the sector from arm i on to arm j: the +1 side of i, the -1 side of j
            di, dj = self._own(ki, wi), self._own(kj, -wj)
            if di is None and dj is None:
                continue
            ui, uj = (math.cos(ai), math.sin(ai)), (math.cos(aj), math.sin(aj))
            pi = di and (p[0] - ui[1] * di, p[1] + ui[0] * di)
            pj = dj and (p[0] + uj[1] * dj, p[1] - uj[0] * dj)
            if di is None or dj is None:
                spot = pi or pj
                if i != j:
                    # past the other street's edge, where its walk is if it has one
                    u, way = (ui, 1) if di is not None else (uj, 1)
                    spot = (spot[0] + u[0] * 6 * way, spot[1] + u[1] * 6 * way)
                node = self._node(spot)
                other = here[j] if di is not None else here[i]
                side = -other[2] if di is not None else other[2]
                if self.sides.get((other[1], side)) == "mapped":
                    links.append((node, None))
                else:
                    links.append((node, other[1]))
            elif i == j:  # the street's end: round it
                node = self._node(pi)
                last = self._node(pj)
                self._add(node, last, 0, -1)
                ends.setdefault((kj, -wj), {})[n] = last
            else:
                spot = meet(pi, ui, pj, uj)
                if spot is None or math.dist(spot, p) > 2.5 * max(di, dj):
                    spot = ((pi[0] + pj[0]) / 2, (pi[1] + pj[1]) / 2)
                node = self._node(spot)
            if di is not None:
                ends.setdefault((ki, wi), {})[n] = node
            if dj is not None and i != j:
                ends.setdefault((kj, -wj), {})[n] = node
            # driveways and footpaths between the two cut the walk
            k = (i + 1) % count
            while k != j:
                links.append((node, here[k][1]))
                k = (k + 1) % count
        if len(lit) > 2:
            crossed += [(n, here[i][1], here[i][2]) for i in lit]

    def _has_walk(self, k) -> bool:
        return (k, 1) in self.sides or (k, -1) in self.sides

    def _node(self, p) -> int:
        self.nodes.append((p[0], p[1]))
        return len(self.nodes) - 1

    def _add(self, a, b, flags, grade):
        self.edges.append([a, b, flags, grade])

    def _nearest(self, p, pool, reach):
        """(edge, t) of the nearest point of the edges in `pool` within `reach` metres, or None."""
        best, at = reach, None
        for e in pool:
            d, t = foot(p, self.nodes[e[0]], self.nodes[e[1]])
            if d < best:
                best, at = d, (e, t)
        return at

    def _link(self, node, pool):
        """Join `node` to the nearest point of an edge of `pool`."""
        at = self._nearest(self.nodes[node], pool, LINK_M)
        if at:
            self._add(node, self._split(*at), 0, 0)

    def _cross(self, n, line):
        """A way over the street that leaves junction `n` along `line`, where the map has none."""
        p, q = self.nodes[n], self.nodes[line[1] if line[0] == n else line[0]]
        length = math.dist(p, q) or 1e-9
        ux, uz = (q[0] - p[0]) / length, (q[1] - p[1]) / length
        end = (p[0] + ux * SEEN_M, p[1] + uz * SEEN_M)

        def out(i):  # metres along the street, and to its side
            x, z = self.nodes[i][0] - p[0], self.nodes[i][1] - p[1]
            return x * ux + z * uz, x * -uz + z * ux

        for a, b, flags, _g in self.edges:
            if flags & CROSSING and not flags & STREET:
                (ma, sa), (mb, sb) = out(a), out(b)
                there = min(ma, mb) < SEEN_M and max(ma, mb) > 1
                over = min(sa, sb) < 1 and max(sa, sb) > -1
                if there and over and min(foot(self.nodes[i], p, end)[0] for i in (a, b)) < FAR_M:
                    return
        m = min(CORNER_M, length / 2)
        spot, found = (p[0] + ux * m, p[1] + uz * m), []
        for side in (1, -1):
            pool = [
                e
                for e in self.edges
                if not e[2] & (STREET | CROSSING) and all(out(i)[1] * side > 1 for i in e[:2])
            ]
            at = self._nearest(spot, pool, FAR_M)
            if at is None:
                return
            found.append(self._split(*at))
        self._add(*found, CROSSING, 0)

    def _join_pieces(self):
        """Paths that stop a few metres short of the network get the piece that lacks."""
        near: dict[int, set] = {}
        for a, b, _f, _g in self.edges:
            near.setdefault(a, set()).add(b)
            near.setdefault(b, set()).add(a)
        pieces, left = [], set(near)
        while left:
            todo = [left.pop()]
            piece = set(todo)
            while todo:
                more = near[todo.pop()] & left
                left -= more
                piece |= more
                todo += more
            pieces.append(piece)
        pieces.sort(key=len)
        for piece in pieces[:-1]:
            pool = [e for e in self.edges if e[0] in pieces[-1] and not e[2] & BESIDE]
            best = (PIECE_M, None, None)
            for n in sorted(piece):
                at = self._nearest(self.nodes[n], pool, best[0])
                if at:
                    e, t = at
                    best = (foot(self.nodes[n], self.nodes[e[0]], self.nodes[e[1]])[0], n, (e, t))
            if best[1] is not None:
                self._add(best[1], self._split(*best[2]), 0, 0)

    def _split(self, edge, t) -> int:
        a, b, flags, grade = edge
        length = math.dist(self.nodes[a], self.nodes[b])
        if t * length < 1:
            return a
        if (1 - t) * length < 1:
            return b
        (ax, az), (bx, bz) = self.nodes[a], self.nodes[b]
        m = self._node((ax + t * (bx - ax), az + t * (bz - az)))
        new = [m, b, flags, grade]
        edge[1] = m
        self.edges.append(new)
        if not flags & (STREET | CROSSING):
            self.mapped.append(new)
        return m


def add_sidewalks(nodes, edges, paved) -> None:
    """Add the walks to the graph; `paved(x, z)`: whether the town's paving is there."""
    Walks(nodes, edges, paved).build()
