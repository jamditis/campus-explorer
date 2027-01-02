"""The walking graph of a town of tools/town/: what build_paths.py needs beside the campus's rules.

The map's sidewalks lie up to a few metres beside the walks that the town's model draws (its plan
puts a strip of lawn between the curb and the walk). A point of a walk that lies on lawn here goes
to the drawn walk beside it, so a route does not lead over grass. Beside a street for which the map
has no walk, the drawn one gives the line (`beside`), and its ends join the walks near them, over a
street as a crossing. Standard library only.
"""

from __future__ import annotations

import heapq
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

from crosswalks import crosswalks

STEP_M = 2.0  # the points of a way stand this far apart while it is laid
SHIFT_M = 4.0  # a drawn walk farther away than this is another walk
INSET_M = 0.6  # a route keeps this far from the edge of the walk, where the walk is that wide
TILE_M = 160
# streets with a walk beside them; a service way, a track or a motorway has none
WALKED = {"primary", "secondary", "tertiary", "unclassified", "residential", "living_street"}
FAR_M = 14.0  # from the middle of a street to its walk, at most
JUMP_M = 1.0  # a longer step in the distance from the street is a corner
THIN_M = 0.8  # narrower paving is no walk
LINE_M = 6.0  # a shorter line is a corner's rest
KNOWN_M = 2.5  # a walk of the map this near is the same walk
GAP_M = 6.0  # two lines of one side this near are one
CORNER_M = 14.0  # the end of a walk joins another this near, round a corner
ARM_M = 20.0  # a street is crossed this near its corner
JOG_M = 6.0  # a longer way between two others is a walk of its own
JOG_DEG = 15.0
WAY_M = 0.3  # half the width that is looked at under a straight way
STRIPES_M = 0.4  # a walker keeps this near to the middle of a crossing
MARK_M = 4.0  # a crossing of the map this near to a marked one is that one
LAWN_M, ROAD_M = 0.5, 2.0  # so much of them may lie between (paint ends before the curb)
AROUND_M = 15.0  # a longer way round to a crossing is none
MEET_M = 7.0  # a walk this far from the end of a marked crossing is the one it leads to
ROOM_M = 1.5  # a walker leaves the middle of a walk no farther than this
NO_STRIPES_M = 0.3
SAME_M = 1.6  # a point of a walk this near the drawn one's middle lies on it
NEW = -1  # the number of the edges that are no edge of the map


class Ground:
    """The polygons of one kind of ground: is a point on them."""

    def __init__(self, polygons: list, cell: float = 10.0):
        self.cell, self.rows = cell, defaultdict(list)
        for polygon in polygons:
            for ring in polygon:
                for a, b in zip(ring, [*ring[1:], ring[0]], strict=True):
                    low, high = sorted((a[1], b[1]))
                    for row in range(math.floor(low / cell), math.floor(high / cell) + 1):
                        self.rows[row].append((a, b))

    def has(self, x: float, z: float) -> bool:
        within = False
        for a, b in self.rows.get(math.floor(z / self.cell), ()):
            if (a[1] > z) != (b[1] > z) and x < (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]) + a[0]:
                within = not within
        return within


def onto(p: tuple, walk: Ground) -> tuple | None:
    """The nearest place on the walk, INSET_M from its edge where it is that wide; None: too far."""
    turns = [(math.cos(i * math.pi / 12), math.sin(i * math.pi / 12)) for i in range(24)]
    for inset in (INSET_M, 0.0):
        for k in range(1, round(SHIFT_M / 0.2) + 1):
            for dx, dz in turns:
                x, z = p[0] + dx * k * 0.2, p[1] + dz * k * 0.2
                if walk.has(x, z) and all(
                    walk.has(x + ex * inset, z + ez * inset) for ex, ez in turns[::6]
                ):
                    return x, z
    return None


def cross(a: tuple, b: tuple, c: tuple, d: tuple) -> tuple[float, float] | None:
    """Where the lines a-b and c-d cross, as the share of each; None: they do not."""
    ux, uz, vx, vz = b[0] - a[0], b[1] - a[1], d[0] - c[0], d[1] - c[1]
    if not (by := ux * vz - uz * vx):
        return None
    wx, wz = c[0] - a[0], c[1] - a[1]
    s, t = (wx * vz - wz * vx) / by, (wx * uz - wz * ux) / by
    return (s, t) if 0 <= s < 1 and 0 <= t < 1 else None


def beside_m(p: tuple, a: tuple, b: tuple) -> float:
    """Metres from p to the line a-b."""
    dx, dz = b[0] - a[0], b[1] - a[1]
    t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / ((dx * dx + dz * dz) or 1)
    t = max(0.0, min(1.0, t))
    return math.dist(p, (a[0] + t * dx, a[1] + t * dz))


def split(nodes: list, edges: list, i: int, t: float) -> int:
    """The node at the share t of edge i: an end within 0.3 m, else a new one that cuts it."""
    a, b, flags, grade = edges[i]
    p, q = nodes[a], nodes[b]
    for n, far in ((a, t), (b, 1 - t)):
        if far * math.dist(p, q) < 0.3:
            return n
    nodes.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    edges[i] = [a, len(nodes) - 1, flags, grade]
    edges.append([len(nodes) - 1, b, flags, grade])
    return len(nodes) - 1


class Town:
    def __init__(self, repo: Path, name: str):
        folder = repo / "tools" / "town" / name
        place = json.loads((folder / "place.json").read_text())
        plan = json.loads((folder / "plan.json").read_text())
        made = json.loads((repo / "viewer" / f"{name}.json").read_text())
        (ox, oy), (x0, y0, x1, y1) = place["origin"], place["box"]
        self.limit, self.places = made["limit"], made["places"]
        self.out = repo / "viewer" / f"paths-{name}.json"
        # the plan has y to the north in its own frame, the viewer z to the south
        self.tiles = self._tiles(x0 + ox, -(y1 + oy), x1 + ox, -(y0 + oy))
        # ways that go on past the edge are cut there (lay), so their far ends count as near
        self.round = self._tiles(
            x0 + ox - 2 * TILE_M,
            -(y1 + oy) - 2 * TILE_M,
            x1 + ox + 2 * TILE_M,
            -(y0 + oy) + 2 * TILE_M,
        )

        def ground(kind: str) -> Ground:
            return Ground(
                [[[(x + ox, -(y + oy)) for x, y in ring] for ring in p] for p in plan[kind]]
            )

        self.walk, self.lawn, self.road = ground("pave"), ground("lawn"), ground("road")
        self.marked = [
            tuple((x + ox, -(y + oy)) for x, y in line)
            for line in crosswalks(folder, plan["white"])
        ]

    @staticmethod
    def _tiles(x0: float, z0: float, x1: float, z1: float) -> list[tuple[float, float]]:
        half = TILE_M / 2
        return [
            (x0 + half + i * TILE_M, z0 + half + j * TILE_M)
            for i in range(round((x1 - x0) / TILE_M))
            for j in range(round((z1 - z0) / TILE_M))
        ]

    def within(self, p: tuple) -> bool:
        at = self.limit
        return at["x0"] <= p[0] <= at["x1"] and at["z0"] <= p[1] <= at["z1"]

    def lay(self, edges: dict, local: dict, kinds: dict) -> tuple[dict, dict]:
        """Cuts the edges at the town's limit, lays the walks on the drawn ones and adds the drawn
        walks that the map does not have. `kinds`: the highway tag of each edge of the map, by its
        number. New points get negative numbers in `local`, new edges a key of (point, point,
        (number of the map's edge, part)). Returns (edges, {"moved", "lawn", "added": metres})."""
        fresh, out, metres = -1, {}, {"moved": 0.0, "lawn": 0.0, "added": 0.0}
        placed: dict[int, tuple] = {}
        for (_a, _b, k), (flags, shape) in edges.items():
            line = [shape[0]]
            for n, m in zip(shape, shape[1:], strict=False):
                p, q = local[n], local[m]
                parts = max(1, math.ceil(math.dist(p, q) / STEP_M))
                for i in range(1, parts):
                    local[fresh] = tuple(u + (v - u) * i / parts for u, v in zip(p, q, strict=True))
                    line.append(fresh)
                    fresh -= 1
                line.append(m)
            runs, run = [], []
            for n in line:
                if self.within(local[n]):
                    run.append(n)
                elif run:
                    runs.append(run)
                    run = []
            runs.append(run)
            for part, run in enumerate(r for r in runs if len(r) > 1):
                out[(run[0], run[-1], (k, part))] = (flags, run)
                if flags & 5:  # a street or a stair stays where the map has it
                    continue
                for n in run:
                    if n in placed or not self.lawn.has(*local[n]):
                        continue
                    to = onto(local[n], self.walk)
                    metres["moved" if to else "lawn"] += STEP_M
                    placed[n] = to or local[n]
        local.update(placed)
        metres["added"] = self.beside(out, local, kinds, fresh)
        return out, metres

    def beside(self, edges: dict, local: dict, kinds: dict, fresh: int) -> float:
        """Adds the drawn walks beside streets for which the map has none. Returns their length."""
        known = Near({n: local[n] for (flags, run) in edges.values() if not flags & 5 for n in run})
        lines = []
        for (_a, _b, (k, _part)), (flags, run) in sorted(edges.items()):
            if not flags & 4 or kinds.get(k) not in WALKED:
                continue
            for side in (1, -1):
                line, last = [], None
                for p, q, r in zip([run[0], *run], run, [*run[1:], run[-1]], strict=False):
                    off, at = self._off(local[p], local[q], local[r], side)
                    if off is None or known.any(at, KNOWN_M) or (last and abs(off - last) > JUMP_M):
                        if line:
                            lines.append((k, line))
                        line = []
                    last = off
                    if off is not None and not known.any(at, KNOWN_M):
                        line.append(at)
                lines.append((k, line))
        # one line goes on over a drive, or a thin place of the walk
        for (k, line), (k2, line2) in zip(lines, lines[1:], strict=False):
            if k == k2 and line and line2 and math.dist(line[-1], line2[0]) <= GAP_M:
                if self._way(line[-1], line2[0]) == "walk":
                    line2[:0] = line
                    line.clear()
        made = []  # (number of the street's edge, its points' numbers)
        for k, line in lines:
            if sum(math.dist(p, q) for p, q in zip(line, line[1:], strict=False)) < LINE_M:
                continue
            ids = list(range(fresh, fresh - len(line), -1))
            fresh -= len(line)
            local.update(zip(ids, line, strict=True))
            made.append((k, ids))
        part = 1000  # past the parts of the map's own edges
        for k, ids in made:
            edges[(ids[0], ids[-1], (k, part))] = (0, ids)
            part += 1
        # where a walk stops, round the corner to the next one
        runs_of = defaultdict(list)
        for (a, b, _k), (flags, run) in edges.items():
            if not flags & 5:
                runs_of[a].append(run)
                runs_of[b].append(run)
        met = Counter(n for a, b, _k in edges for n in (a, b))
        walks = Near({n: local[n] for (flags, run) in edges.values() if not flags & 5 for n in run})
        links = {}
        for n, runs in sorted(runs_of.items()):
            if met[n] > 1:
                continue
            own = {m for run in runs for m in run}
            for d, m in sorted(walks.all(local[n], CORNER_M)):
                if d and m not in own and self._way(local[n], local[m]) == "walk":
                    links[min(n, m), max(n, m)] = 0
                    break
        # over each street at each corner, where the map has no crossing there
        crossed = Near({n: local[n] for (flags, run) in edges.values() if flags & 8 for n in run})
        walked = {
            key: run
            for key, (flags, run) in edges.items()
            if flags & 4 and kinds.get(key[2][0]) in WALKED
        }
        met = Counter(n for a, b, _k in walked for n in (a, b))
        for (a, b, _k), run in sorted(walked.items()):
            for n, arm in ((a, run), (b, run[::-1])):
                if met[n] < 3:
                    continue
                for p, q, r in zip(arm, arm[1:], arm[2:], strict=False):
                    if math.dist(local[n], local[q]) > ARM_M:
                        break
                    sides = [self._off(local[p], local[q], local[r], side)[1] for side in (1, -1)]
                    found = [
                        min(walks.all(at, SAME_M), default=None) if at else None for at in sides
                    ]
                    if None not in found:
                        if not crossed.any(local[q], ARM_M / 2):
                            one, two = found[0][1], found[1][1]
                            links[min(one, two), max(one, two)] = 8
                        break
        joints = {n for link in links for n in link}
        for key, (flags, run) in list(edges.items()):  # the walks part where a link meets them
            cuts = [0, *(i for i in range(1, len(run) - 1) if run[i] in joints), len(run) - 1]
            if flags & 5 or len(cuts) < 3:
                continue
            del edges[key]
            for i, j in zip(cuts, cuts[1:], strict=False):
                edges[(run[i], run[j], (key[2][0], part))] = (flags, run[i : j + 1])
                part += 1
        for (a, b), flags in links.items():
            edges[(a, b, (NEW, part))] = (flags, [a, b])
            part += 1
        self._join(edges, local, kinds, fresh, part)
        return sum(
            math.dist(local[a], local[b])
            for _k, ids in made
            for a, b in zip(ids, ids[1:], strict=False)
        )

    @staticmethod
    def _join(edges: dict, local: dict, kinds: dict, fresh: int, part: int) -> None:
        """Parts each drawn walk and each way for cars where they cross, so a route can turn from
        one to the other at a drive. A walk of the map has its own joints: without one it passes
        over or under the way."""
        cars = defaultdict(list)
        for key, (flags, run) in edges.items():
            if flags & 4:
                for i, (a, b) in enumerate(zip(run, run[1:], strict=False)):
                    middle = [(u + v) / 2 for u, v in zip(local[a], local[b], strict=True)]
                    cars[tuple(math.floor(v / TILE_M) for v in middle)].append((key, i, a, b))
        cuts = defaultdict(list)  # key of an edge: [(segment, share of it, point)]
        for key, (flags, run) in sorted(edges.items()):
            if flags & 5 or (key[2][0] != NEW and kinds.get(key[2][0]) not in WALKED):
                continue
            for i, (a, b) in enumerate(zip(run, run[1:], strict=False)):
                col, row = (math.floor(v / TILE_M) for v in local[a])
                for cell in ((col + u, row + v) for u in (-1, 0, 1) for v in (-1, 0, 1)):
                    for other, j, c, d in cars.get(cell, ()):
                        at = None if {a, b} & {c, d} else cross(*(local[n] for n in (a, b, c, d)))
                        if at:
                            s, t = at
                            (ax, az), (bx, bz) = local[a], local[b]
                            local[fresh] = (ax + (bx - ax) * s, az + (bz - az) * s)
                            cuts[key].append((i, s, fresh))
                            cuts[other].append((j, t, fresh))
                            fresh -= 1
        for key, places in cuts.items():
            flags, run = edges.pop(key)
            points = [(i, 0.0, n) for i, n in enumerate(run)]
            whole, joints = sorted(points + places), {n for _i, _s, n in places}
            ends = [i for i, (_i, _s, n) in enumerate(whole) if n in joints]
            for i, j in zip([0, *ends], [*ends, len(whole) - 1], strict=True):
                piece = [n for _i, _s, n in whole[i : j + 1]]
                edges[(piece[0], piece[-1], (key[2][0], part))] = (flags, piece)
                part += 1

    def mark(self, nodes: list, edges: list) -> int:
        """Lays the crossings on the marked ones: each marked crossing that meets a walk on both
        sides becomes an edge along its middle, in place of those of the map beside it. `edges`:
        [a, b, flags, grade]. Returns how many it laid."""
        gone, laid = set(), 0
        for a, b in self.marked:
            long = math.dist(a, b)
            if not (self.within(a) and self.within(b)) or long < 3:
                continue
            u = ((b[0] - a[0]) / long, (b[1] - a[1]) / long)
            old = set()
            for i, (m, n, flags, _grade) in enumerate(edges):
                p, q = nodes[m], nodes[n]
                far = math.dist(p, q)
                if i in gone or not flags & 8 or not far:
                    continue
                if abs((q[0] - p[0]) * u[0] + (q[1] - p[1]) * u[1]) < 0.85 * far:
                    continue
                mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
                on = (mid[0] - a[0]) * u[0] + (mid[1] - a[1]) * u[1]
                if 0 <= on <= long and beside_m(mid, a, b) < MARK_M:  # (past its end it goes on)
                    old.add(i)
            skip = gone | old
            one = self._meets(nodes, edges, skip, a, (-u[0], -u[1]))
            two = self._meets(nodes, edges, skip, b, u)
            if not one or not two:
                continue
            steep = max((edges[i][2] & 2 for i in old), default=0)
            grade = max((edges[i][3] for i in old), default=-1)
            ends = [split(nodes, edges, *one)]
            two = self._meets(nodes, edges, skip, b, u)  # (the first may have cut the same edge)
            ends.append(split(nodes, edges, *two))
            if ends[0] == ends[1]:
                continue
            gone |= old
            laid += 1
            line = [(0.0, len(nodes)), (1.0, len(nodes) + 1)]
            nodes += [a, b]
            for i in range(
                len(edges)
            ):  # the street under it: one who walks there can leave it here
                m, n, flags, _grade = edges[i]
                at = cross(a, b, nodes[m], nodes[n]) if flags & 4 else None
                if at and 0.02 < at[0] < 0.98:
                    line.append((at[0], split(nodes, edges, i, at[1])))
            middle = [n for _share, n in sorted(line)]
            edges += [[m, n, 8 | steep, grade] for m, n in zip(middle, middle[1:], strict=False)]
            edges += [[ends[0], middle[0], steep, grade], [middle[-1], ends[1], steep, grade]]
            # a walk that came to the crossing of the map comes to this one
            for n in sorted({n for i in old for n in edges[i][:2]}):
                live = [e for i, e in enumerate(edges) if i not in gone and not e[2] & 5]
                if any(n in e[:2] for e in live) and not self._joined(nodes, live, n, middle):
                    near = min(middle, key=lambda m: math.dist(nodes[m], nodes[n]))
                    edges.append([n, near, 8 | steep, grade])
        edges[:] = [e for i, e in enumerate(edges) if i not in gone and e[0] != e[1]]
        return laid

    @staticmethod
    def _joined(nodes: list, edges: list, start: int, ends: list) -> bool:
        """Does a way of at most AROUND_M lead from a node to one of `ends`."""
        todo, seen = [(0.0, start)], set()
        while todo:
            far, n = heapq.heappop(todo)
            if n in ends:
                return True
            if n in seen or far > AROUND_M:
                continue
            seen.add(n)
            for a, b, _flags, _grade in edges:
                if n in (a, b):
                    m = b if a == n else a
                    heapq.heappush(todo, (far + math.dist(nodes[n], nodes[m]), m))
        return False

    def _meets(self, nodes: list, edges: list, skip: set, p: tuple, u: tuple):
        """(edge, share) where the way on from the end p of a crossing meets a walk: straight on,
        else the nearest (another crossing where there is no walk); None where lawn or roadway
        lies between."""
        on, near = [], []
        far = (p[0] + u[0] * MEET_M, p[1] + u[1] * MEET_M)
        for i, (m, n, flags, _grade) in enumerate(edges):
            a, b = nodes[m], nodes[n]
            if i in skip or flags & 5 or a == b or beside_m(p, a, b) > MEET_M:
                continue
            at = cross(p, far, a, b)
            if at:
                on.append((flags & 8, at[0] * MEET_M, i, at[1]))
            dx, dz = b[0] - a[0], b[1] - a[1]
            t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / (dx * dx + dz * dz)
            near.append((flags & 8, beside_m(p, a, b), i, max(0.0, min(1.0, t))))
        for _kind, _far, i, t in sorted(on) + sorted(near):
            a, b = nodes[edges[i][0]], nodes[edges[i][1]]
            q = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            n = max(1, math.ceil(math.dist(p, q) / 0.25))
            way = [tuple(v + (w - v) * k / n for v, w in zip(p, q, strict=True)) for k in range(n)]
            lawn = sum(0.25 for w in way if self.lawn.has(*w))
            if lawn <= LAWN_M and sum(0.25 for w in way if self.road.has(*w)) <= ROAD_M:
                return i, t
        return None

    def shorten(self, nodes: list, edges: list) -> int:
        """Adds a straight way past each jog: where a walk of at most JOG_M joins two others that go
        on to opposite sides, and the ground between these two is paved, or is the crossing that
        they belong to. `edges`: [a, b, flags, grade]. Returns how many it added."""
        at = defaultdict(list)
        for i, (a, b, flags, _grade) in enumerate(edges):
            if not flags & 5 and math.dist(nodes[a], nodes[b]) > 0.05:
                at[a].append(i)
                at[b].append(i)
        cuts, links = defaultdict(list), {}  # edge: [(share of it from its a, point)]

        def other(i: int, n: int) -> int:
            return edges[i][1] if edges[i][0] == n else edges[i][0]

        def turn(a: tuple, b: tuple, c: tuple) -> float:
            """Degrees, to one side or the other."""
            one = math.atan2(b[1] - a[1], b[0] - a[0])
            two = math.atan2(c[1] - b[1], c[0] - b[0])
            return math.degrees(math.remainder(two - one, math.tau))

        def on(i: int, n: int, far: float) -> tuple[float, tuple]:
            """The point `far` metres from the end n of edge i, as (share from its a, place)."""
            a, b = nodes[n], nodes[other(i, n)]
            k = min(1.0, far / math.dist(a, b))
            p = (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
            return (k if edges[i][0] == n else 1 - k), p

        for m in range(len(edges)):
            a, b, flags, _grade = edges[m]
            if m not in at[a] or math.dist(nodes[a], nodes[b]) >= JOG_M:
                continue
            for p in at[a]:
                for q in at[b]:
                    if m in (p, q) or p == q:
                        continue
                    one = turn(nodes[other(p, a)], nodes[a], nodes[b])
                    two = turn(nodes[a], nodes[b], nodes[other(q, b)])
                    if one * two >= 0 or min(abs(one), abs(two)) < JOG_DEG:
                        continue
                    over = [
                        (nodes[edges[i][0]], nodes[edges[i][1]])
                        for i in (p, m, q)
                        if edges[i][2] & 8
                    ]
                    for far in (8.0, 6.0, 4.0, 2.5):
                        s, t = on(p, a, far), on(q, b, far)
                        if self._clear(s[1], t[1], over):
                            links[len(links)] = ((p, *s), (q, *t), m, 8 if over else 0)
                            break
        number: dict[tuple, int] = {}

        def point(i: int, share: float, place: tuple) -> int:
            if share <= 0.0 or share >= 1.0:
                return edges[i][1] if share >= 1.0 else edges[i][0]
            key = (i, round(share, 3))
            if key not in number:
                number[key] = len(nodes)
                nodes.append(place)
                cuts[i].append((share, number[key]))
            return number[key]

        made = {}
        for (p, *s), (q, *t), m, flags in links.values():
            a, b = point(p, *s), point(q, *t)
            slopes = [edges[i] for i in (p, m, q)]  # it is as steep as the steepest that it passes
            steep = max(e[2] & 2 for e in slopes)
            made[min(a, b), max(a, b)] = [a, b, flags | steep, max(e[3] for e in slopes)]
        for i, places in cuts.items():
            a, b, flags, grade = edges[i]
            line = [a, *(n for _share, n in sorted(places)), b]
            edges[i] = [line[0], line[1], flags, grade]
            edges += [[c, d, flags, grade] for c, d in zip(line[1:], line[2:], strict=False)]
        edges += made.values()
        return len(made)

    def _paved(self, x: float, z: float) -> bool:
        return self.walk.has(x, z) and not self.road.has(x, z)

    def rooms(self, nodes: list, edges: list) -> None:
        """Adds to each edge but stairs how far a walker may leave its middle, decimetres: on a walk
        to the edge of the paving, on a crossing hardly (STRIPES_M), on a street to the lawn.
        16 times the side to the right of a -> b (x to the east, z to the south), and the other
        side."""
        for edge in edges:
            a, b, flags = nodes[edge[0]], nodes[edge[1]], edge[2]
            long = math.dist(a, b)
            if flags & 1:
                continue
            if not long:
                edge.append(0)
                continue
            nx, nz = -(b[1] - a[1]) / long, (b[0] - a[0]) / long
            most = [round((STRIPES_M if flags & 8 else ROOM_M) * 10)] * 2
            n = math.ceil(long / 0.5)
            road = 0
            for i in range(n + 1):
                x, z = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
                if self.lawn.has(x, z) if flags & 12 else not self._paved(x, z):
                    road += self.road.has(x, z)
                    continue  # the face of a curb, or a walk that is not drawn
                for side, sign in enumerate((0.1, -0.1)):
                    for d in range(1, most[side] + 1):
                        p = x + nx * sign * d, z + nz * sign * d
                        if self.lawn.has(*p) if flags & 12 else not self._paved(*p):
                            most[side] = d - 1
                            break
            if road > 2 and not flags & 12:  # a walk over a roadway without stripes
                most = [min(m, NO_STRIPES_M * 10) for m in most]
            edge.append(round(most[0]) * 16 + round(most[1]))

    def _clear(self, a: tuple, b: tuple, over: list) -> bool:
        """Is the straight way from a to b paved on its width, or inside the crossings `over`."""
        long = math.dist(a, b)
        if long < 0.5:
            return False
        nx, nz = -(b[1] - a[1]) / long * WAY_M, (b[0] - a[0]) / long * WAY_M
        bare, n = 0.0, math.ceil(long / 0.25)
        for i in range(n + 1):
            x, z = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
            crossing = any(beside_m((x, z), *line) < STRIPES_M for line in over)
            for p in ((x, z), (x + nx, z + nz), (x - nx, z - nz)):
                if self.walk.has(*p) or (crossing and not self.lawn.has(*p)):
                    continue
                if self.lawn.has(*p) or self.road.has(*p):
                    return False
                bare += 0.25 / 3
        return bare <= 0.5  # a joint or the face of a curb

    def _off(self, p: tuple, at: tuple, q: tuple, side: int) -> tuple:
        """How far the walk beside a street lies from its middle line at `at`, and where; without
        one (None, None)."""
        dx, dz = q[0] - p[0], q[1] - p[1]
        long = math.hypot(dx, dz)
        if not long or not self.road.has(*at):
            return None, None
        nx, nz = -dz / long * side, dx / long * side
        first = None
        for i in range(8, round((FAR_M + 4) / 0.25)):
            d = i * 0.25
            on = self.walk.has(at[0] + nx * d, at[1] + nz * d)
            if on and first is None:
                if d > FAR_M:
                    break
                first = d
            if first is not None and not on and d - first < THIN_M:
                first = None  # a sliver of paving at the curb
            if first is not None and (not on or d - first >= 2.4):
                d = (first + d) / 2
                to = (at[0] + nx * d, at[1] + nz * d)
                return (d, to) if self.within(to) else (None, None)
        return None, None

    def _way(self, a: tuple, b: tuple) -> str | None:
        """What a straight line between two walks leads over: "walk", "road" (once), or None."""
        n = max(2, math.ceil(math.dist(a, b) / 0.5))
        road, lawn, was, times = 0, 0, False, 0
        for i in range(1, n):
            x, z = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
            on = self.road.has(x, z)
            times += on and not was
            was = on
            road += on
            lawn += not on and not self.walk.has(x, z)
        if lawn * 0.5 > 2.0 or times > 1:
            return None
        return "road" if road else "walk"


class Near:
    """Points by number, looked up by place."""

    def __init__(self, points: dict[int, tuple], cell: float = 8.0):
        self.cell, self.cells = cell, defaultdict(list)
        for n, p in points.items():
            self.cells[math.floor(p[0] / cell), math.floor(p[1] / cell)].append((n, p))

    def all(self, p: tuple, reach: float) -> list[tuple[float, int]]:
        """[(metres, number)] within `reach`."""
        (x0, x1), (z0, z1) = (
            (math.floor((v - reach) / self.cell), math.floor((v + reach) / self.cell)) for v in p
        )
        return [
            (d, n)
            for x in range(x0, x1 + 1)
            for z in range(z0, z1 + 1)
            for n, q in self.cells.get((x, z), ())
            if (d := math.dist(p, q)) <= reach
        ]

    def any(self, p: tuple, reach: float) -> bool:
        return bool(self.all(p, reach))
