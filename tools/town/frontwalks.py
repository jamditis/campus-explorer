"""The walk from a house's front door to the pavement. The scan is too coarse to show most of
them, so where they lie and how wide they are is a guess (UNVERIFIED): the shortest way out of
the door."""

import math
import zlib

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapely.strtree import STRtree

REACH = 24.0  # metres to look for the pavement or a drive
BESIDE = 1.2  # a porch this near the door is the door's own
TURNS = [math.radians(k) for k in (0, 12, -12, 25, -25, 40, -40)]


class Near:
    """Many shapes, asked for those near a place."""

    def __init__(self, shapes):
        parts = [g for s in shapes for g in getattr(s, "geoms", [s]) if g.geom_type == "Polygon"]
        self.parts, self.tree = parts, STRtree(parts)

    def at(self, g):
        return unary_union([self.parts[i] for i in self.tree.query(g)]).intersection(g)


def wide(name):
    return 1.0 + 0.2 * (zlib.crc32(name.encode()) % 100) / 100


def step(s, way, p):
    return p[0] + s * math.cos(way), p[1] + s * math.sin(way)


def plan(homes, porches, outlines, paved, road, trees):
    """`homes`: (id, the front wall's ends, its doors); `outlines`: {id: footprint} of every
    building. Returns [(id, walk)] and {(id, door): why it has none}."""
    paved, road = Near(paved), Near([road])
    names, walls = list(outlines), list(outlines.values())
    built, fronts = STRtree(walls), Near([Polygon(q).buffer(0) for q in porches])
    trunks = STRtree([Point(t[0], t[1]) for t in trees])
    walks, why = [], {}
    for name, a, b, *doors in homes:
        d, half, own = math.dist(a, b), wide(name) / 2, []
        if d < 0.5:
            continue
        out = math.atan2(a[0] - b[0], b[1] - a[1])
        for k, q in enumerate(doors):
            here = box(q[0] - REACH, q[1] - REACH, q[0] + REACH, q[1] + REACH)
            porch = [g for g in getattr(fronts.at(here), "geoms", [fronts.at(here)])
                     if g.distance(Point(q)) < BESIDE]  # fmt: skip
            ray = LineString([q, step(9, out, q)])
            foot = max((Point(q).hausdorff_distance(c) for c in (g.intersection(ray) for g in porch)
                        if not c.is_empty), default=0.0) + 0.5  # fmt: skip
            goal, foot = paved.at(here), step(foot, out, q)
            if goal.distance(Point(foot)) < 0.6:
                why[name, k] = "paved at the door"
                continue
            if any(w.distance(Point(foot)) < 1.0 for w in own):
                why[name, k] = "shares the walk beside it"
                continue
            others = [walls[i] for i in built.query(here)  # a row's houses share an outline
                      if names[i] != name and walls[i].distance(Point(q)) > 0.3]  # fmt: skip
            stops = unary_union([*others, road.at(here), fronts.at(here).difference(
                unary_union(porch).buffer(0.1))])  # fmt: skip
            found, seen = None, False
            for turn in TURNS:
                hit = LineString([foot, step(REACH, out + turn, foot)]).intersection(goal)
                if hit.is_empty:
                    continue
                seen, far = True, Point(foot).distance(hit) + half * abs(math.tan(turn)) + 0.15
                line = LineString([q, foot, step(far, out + turn, foot)])
                walk = line.buffer(half, cap_style="flat", join_style="mitre")
                if walk.intersects(stops) and walk.intersection(stops).area > 0.05:
                    continue
                if len(trunks.query(walk, predicate="dwithin", distance=0.35)):
                    continue
                if found is None or line.length < found[0] - 0.01:
                    found = line.length, walk
                if turn == 0:
                    break
            if found:
                own.append(found[1])
                walks.append((name, found[1]))
            elif goal.intersects(LineString([q, foot])):  # its steps end on the pavement
                why[name, k] = "paved at the door"
            else:
                why[name, k] = "something in the way" if seen else "nothing paved within reach"
    return walks, why
