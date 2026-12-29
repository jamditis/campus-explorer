"""Streets that cross over a railway or a freeway. The plan's heights of a track are the scan's, and
on a bridge the scan sees the bridge: those points go down to the track's height beside it. Pure."""

import math
import statistics

from shapely.geometry import MultiPoint, Point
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


def crossing(high, ways, track):
    """The parts of the streets and walks `ways` that lie over `track` at the points `high`."""
    over = ways.buffer(0.6).buffer(-0.6).intersection(track)
    here = MultiPoint([s[:2] for s in high])
    parts = [g for g in getattr(over, "geoms", [over]) if g.area > 20]
    return unary_union([g for g in parts if high and g.distance(here) < 2])


def deck_heights(samples):
    tree = STRtree([Point(s[0], s[1]) for s in samples])

    def z(x, y):
        i = tree.query_nearest(Point(x, y))[0]
        near = tree.query(Point(x, y).buffer(16))
        near = near if len(near) else [i]
        w = [1 / (0.5 + math.dist((x, y), samples[k][:2])) ** 2 for k in near]
        return sum(samples[k][2] * v for k, v in zip(near, w, strict=True)) / sum(w)

    return z
