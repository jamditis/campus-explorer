"""Streets that cross over a railway or a freeway. The plan's heights of a track are the scan's, and
on a bridge the scan sees the bridge: those points go down to the track's height beside it. Pure."""

import math
import statistics

from shapely.geometry import LineString, MultiPoint, Point, Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree

STEP, NEAR, WIDE = 3.0, 22.0, 60.0  # metres: a bridge's height over the track; the points beside it


def lowered(samples):
    """`samples`: points [x, y, z] along a track. Returns them with those on a bridge lowered, and
    the points on bridges as they were."""
    out, high = [], []
    for x, y, z in samples:
        ring = [s[2] for s in samples if NEAR < math.dist((x, y), s[:2]) < WIDE]
        (high if ring and z - statistics.median(ring) > STEP else out).append([x, y, z])
    if not out:
        return high, []
    low = []
    for x, y, _ in high:
        near = sorted((math.dist((x, y), s[:2]), s[2]) for s in out)[:4]
        w = [1 / (0.5 + d) for d, _ in near]
        low.append([x, y, sum(k * z for k, (_, z) in zip(w, near, strict=True)) / sum(w)])
    return out + low, high


def crossing(high, ways, track, known=None):
    """The parts of the streets and walks `ways` that lie over `track` at the points `high`, and on
    the bridges `known` to the place, which the scan of the ground leaves out."""
    over = ways.buffer(0.6).buffer(-0.6).intersection(track)
    here = MultiPoint([s[:2] for s in high])
    parts = [g for g in getattr(over, "geoms", [over]) if g.area > 20]
    found = [g for g in parts if high and g.distance(here) < 2]
    return unary_union(found + ([over.intersection(known)] if known else []))


def joined(z, ways, over, track, ground, reach=10.0):
    """The heights `z` of `track`, going over into the ground's where a street or a walk runs onto
    it at the side: on a ramp. Returns them and those places."""
    sides = ways.buffer(0.6).buffer(-0.6).intersection(track).difference(over.buffer(1.0))
    sides = unary_union([g for g in getattr(sides, "geoms", [sides]) if g.area > 20])
    if sides.is_empty:
        return z, sides

    def height(x, y):
        t = max(0.0, 1 - sides.distance(Point(x, y)) / reach)
        t = t * t * (3 - 2 * t)
        return z(x, y) * (1 - t) + ground(x, y) * t if t else z(x, y)

    return height, sides


def dense(shape, zone, road, step=1.0):
    """`shape` with a point at each metre of its edge within `zone`, and two where the edge leaves
    `road`: two surfaces that meet there then have the same heights."""
    if zone.is_empty:
        return shape

    def ring(coords):
        out = []
        for a, b in zip(coords, coords[1:], strict=False):
            line = LineString([a[:2], b[:2]])
            at = {0.0}
            if line.distance(zone) == 0:
                n = math.ceil(line.length / step)
                cuts = line.intersection(road.boundary)
                kerbs = [line.project(q) for q in getattr(cuts, "geoms", [cuts])
                         if q.geom_type == "Point" and not q.is_empty]  # fmt: skip
                at |= {line.length * k / n for k in range(n)}
                at |= {s + e for s in kerbs for e in (-0.03, 0.03) if 0 < s + e < line.length}
            spots = [(s, line.interpolate(s)) for s in sorted(at)]
            out += [(q.x, q.y) for s, q in spots if s == 0 or zone.distance(q) == 0]
        return [*out, out[0]]

    parts = [g for g in getattr(shape, "geoms", [shape]) if g.geom_type == "Polygon"]
    return unary_union([Polygon(ring(g.exterior.coords), [ring(h.coords) for h in g.interiors])
                        for g in parts])  # fmt: skip


def at_ramps(rows, ramps):
    """The edges of a track's surface, [(a, b, ..., height at a, height at b)], cut where a ramp
    begins: one long edge can have a street on a part of it and a lawn on the rest."""
    for row in rows:
        a, b, *of, za, zb = row
        line = LineString([a, b])
        cuts = line.intersection(ramps.boundary) if not ramps.is_empty else ramps
        at = {round(line.project(q), 3) for q in getattr(cuts, "geoms", [cuts])
              if q.geom_type == "Point" and not q.is_empty}  # fmt: skip
        at = [0.0, *sorted(s for s in at if 0.05 < s < line.length - 0.05), line.length]
        spot = lambda s, a=a, b=b, n=line.length: (  # noqa: E731
            a if s == 0 else b if s == n else (a[0] + (b[0] - a[0]) * s / n,
                                               a[1] + (b[1] - a[1]) * s / n))  # fmt: skip
        for s, t in zip(at, at[1:], strict=False):
            high = [za + (zb - za) * k / line.length for k in (s, t)]
            yield (spot(s), spot(t), *of, *high)


def deck_heights(samples):
    tree = STRtree([Point(s[0], s[1]) for s in samples])

    def z(x, y):
        i = tree.query_nearest(Point(x, y))[0]
        near = tree.query(Point(x, y).buffer(16))
        near = near if len(near) else [i]
        w = [1 / (0.5 + math.dist((x, y), samples[k][:2])) ** 2 for k in near]
        return sum(samples[k][2] * v for k, v in zip(near, w, strict=True)) / sum(w)

    return z
