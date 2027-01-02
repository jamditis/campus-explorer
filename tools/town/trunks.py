"""Where the trees of a town stand when all that is built stands: none on ground for cars or trains,
and each with its foot on the ground as it is drawn. The plan's list comes from the scan and from
the modules, and none of them knows the other's courts and drives (tests/py/test_town_trunks.py)."""

import math

import numpy as np
import shapely
from shapely.geometry import Point
from shapely.ops import nearest_points

# materials on which no tree stands, by how their names begin
WAYS = ("painted_", "drive_", "yard_worn", "freeway_", "lot_", "lane_", "kerb", "platform_",
        "track_", "station_tie", "rail_tie", "brook")  # fmt: skip
ASIDE, LAWN = 6.0, 0.5  # metres: how far a tree is moved to a lawn, and how far into it
APART = 2.0  # metres between a tree that is moved and every other trunk
NEAR, REACH = 0.6, 3.5  # the ground is sought so far over and under the height of the plan
SINK = 0.25  # the radius round a trunk that must not show air under it on a slope


def under(m, p):
    """[(material, height, slope) or None] of the drawn ground under each tree of the plan."""
    trees = p.d["trees"]
    if not trees:
        return []  # off() can take out the last one
    spots = shapely.STRtree(shapely.points([t[:2] for t in trees]))
    best = [None] * len(trees)
    for key, (pos, _, idx, *_) in m.parts.items():
        if not len(idx):
            continue
        t = np.asarray(pos, float)[np.asarray(idx, int).reshape(-1, 3)]
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        some = n[:, 2] > 0.3 * np.linalg.norm(n, axis=1)
        t, n = t[some], n[some]
        if not len(t):
            continue
        face, tree = spots.query(shapely.polygons(t[:, :, :2]), "intersects")
        for f, k in zip(face, tree, strict=True):
            x, y = trees[k][:2]
            (ax, ay, az), (nx, ny, nz) = t[f, 0], n[f]
            z = az - (nx * (x - ax) + ny * (y - ay)) / nz
            want = trees[k][5] if len(trees[k]) > 5 else p.z(x, y)
            far = abs(z - want)  # a bed lies on a drive: the highest face that is near the plan's
            rank = (0, -z) if far < NEAR else (1, far)
            if far < REACH and (best[k] is None or rank < best[k][0]):
                best[k] = rank, key[0][1], z, math.hypot(nx, ny) / nz
    return [b and b[1:] for b in best]


def off(m, p):
    """Moves each tree on WAYS to the nearest lawn, or takes it out. Returns (moved, taken out)."""
    lawn, road, rows, count = p.laid["lawn"], p.laid["road"], [], [0, 0]
    shapely.prepare(lawn)
    feet = [t[:2] for t in p.d["trees"]]
    for t, on in zip(p.d["trees"], under(m, p), strict=True):
        if not on or not on[0].startswith(WAYS):
            rows.append(t)
            continue
        spot = onto(lawn, Point(t[:2]), road)
        if spot and any(f != t[:2] and math.dist(f, spot.coords[0]) < APART for f in feet):
            spot = None
        count[spot is None] += 1
        if spot:
            rows.append([round(spot.x, 1), round(spot.y, 1), *t[2:5]])
            feet.append(rows[-1][:2])
    p.d["trees"] = rows
    return tuple(count)


def onto(lawn, spot, road):
    """The nearest place on a lawn with room for a trunk, or None."""
    q = nearest_points(lawn, spot)[0]
    d = q.distance(spot)
    if not 0 < d < ASIDE:
        return None
    at = Point(q.x + (q.x - spot.x) / d * LAWN, q.y + (q.y - spot.y) / d * LAWN)
    return at if lawn.contains(at.buffer(0.3)) and road.distance(at) > 0.6 else None


def stand(m, p):
    """Sets the foot of each tree on the ground as it is drawn. Returns how many of them went more
    than 0.1 m up or down."""
    moved, rows = 0, []
    for t, on in zip(p.d["trees"], under(m, p), strict=True):
        if on:
            was = t[5] if len(t) > 5 else p.z(*t[:2])
            z = round(on[1] - SINK * min(on[2], 1.0), 3)
            moved += abs(z - was) > 0.1
            t = [*t[:5], z]
        rows.append(t)
    p.d["trees"] = rows
    return moved
