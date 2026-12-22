"""Roads at heights of their own: the ground under and beside them (the plan's `roadworks`).

The ground is one height field from the 2017 LiDAR. Where a road was built after it, or crosses
over another, the plan gives the road's height along its centre (`profiles`: [x, y, z] points) and
the ground follows that: exactly on the road, and sloping from its edges back to the LiDAR. In the
last metres before the footprint's edge both give way to the neighbour's ground. A
bridge's deck is not ground (roadworks.py builds it): the ground there is the `unders` ring, at the
height of what runs below.

Numpy only, tested without Blender (tests/py/test_grades.py).
"""

import geom
import numpy as np

SLOPE = 2.0  # metres out per metre of height: an earth bank beside a road
EDGE = 4.0  # metres from the footprint's edge over which roads and banks give way to the neighbour
ON = 0.02  # metres: a point this close to a ring's outline is on it


def along(profile, x, y):
    """Height of a profile ([[x, y, z], ...]) at each point: at the nearest point of its line."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    best, z = np.full(x.shape, np.inf), np.zeros(x.shape)
    for (ax, ay, az), (bx, by, bz) in zip(profile, profile[1:], strict=False):
        dx, dy = bx - ax, by - ay
        t = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0.0, 1.0)
        d = np.hypot(x - ax - t * dx, y - ay - t * dy)
        near = d < best
        best = np.where(near, d, best)
        z = np.where(near, az + t * (bz - az), z)
    return z


class Grades:
    """`works`: the plan's roadworks (profiles, roads, unders)."""

    def __init__(self, works):
        def ring(r):
            return [p[:2] for p in geom.expand(r, True)]

        self.profiles = works["profiles"]
        self.roads = [(ring(r["ring"]), self.profiles[r["profile"]]) for r in works["roads"]]
        self.unders = [(ring(r["ring"]), self.profiles[r["profile"]]) for r in works["unders"]]

    def apply(self, x, y, z, edge):
        """Heights z of points (x, y), `edge` metres inside the footprint, brought to the roads.
        Where two roads overlap (a ramp joining), each counts by its depth inside its own ring, so
        the height runs on across either one's edge."""
        # imported here: terrain.py needs no roads, and the build hands it this object
        from terrain import _edge_distance, _inside

        x, y, z = (np.asarray(v, float) for v in (x, y, z))
        total, weight = np.zeros(len(x)), np.zeros(len(x))
        low, high = np.full(len(x), -np.inf), np.full(len(x), np.inf)
        near, at = np.full(len(x), np.inf), np.zeros(len(x))
        for ring, profile in self.roads:
            d, h = _edge_distance(ring, x, y), along(profile, x, y)
            on = _inside(ring, x, y) | (d < ON)
            w = np.where(on, np.maximum(d, 1e-3), 0.0)
            total, weight = total + w * h, weight + w
            low, high = np.maximum(low, h - d / SLOPE), np.minimum(high, h + d / SLOPE)
            at, near = np.where(d < near, h, at), np.minimum(d, near)
        for ring, profile in self.unders:  # an old bank beside a deck falls to the ground under it
            d = _edge_distance(ring, x, y)
            high = np.minimum(high, along(profile, x, y) + d / SLOPE)
        # between a high road and a low one closer than their banks are wide, the nearer sets it
        both = low > high
        bank = np.where(both, np.clip(at, high, low), np.clip(z, low, high))
        u = np.clip(np.asarray(edge, float) / EDGE, 0.0, 1.0)
        ease = u * u * (3 - 2 * u)
        out = z + (bank - z) * ease
        for ring, profile in self.unders:
            on = _inside(ring, x, y) | (_edge_distance(ring, x, y) < ON)
            out = np.where(on, along(profile, x, y), out)
        road = weight > 0
        height = total[road] / weight[road]
        out[road] = z[road] + (height - z[road]) * ease[road]
        return out
