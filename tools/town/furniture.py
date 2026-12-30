"""Where the traffic signals stand: on the walks, where OpenStreetMap has a signal."""

import math

from shapely.geometry import Point
from shapely.ops import nearest_points

GLOBE = ("glass", "lamp_globe", "#f3eedf")


def corners(p, known=()):
    """The foot of each traffic signal, on the walk at the kerb, and the point of the road that its
    arm goes toward. `known`: the signals whose masts the place sets by hand."""
    walk, out = getattr(p, "laid", {}).get("pave") or p.shape("pave"), []
    for x, y in p.d["signals"]:
        if any(math.dist((x, y), k) < 1 for k in known):
            continue
        q = nearest_points(Point(x, y), walk)[1]
        d = q.distance(Point(x, y))
        if d > 14 or any(math.dist(q.coords[0], c[0]) < 3 for c in out):
            continue
        u = ((q.x - x) / d, (q.y - y) / d) if d > 0.5 else (1.0, 0.0)
        foot = (q.x + u[0] * 0.6, q.y + u[1] * 0.6)
        if walk.contains(Point(foot)):
            out.append((foot, (x, y) if d > 0.5 else (x - 5, y)))
    return out
