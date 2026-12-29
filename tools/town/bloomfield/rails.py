"""The two tracks through Bloomfield for the viewer's trains (viewer/bloomfield.js), in the form of
viewer/tracks.json: the rails as the model has them (glenridge.track, the plan's rail heights), and
where a train's middle stands at each station. UNVERIFIED: which track each way uses (the right one
of the two, as American lines have it), the speed limit, and the way past the map's edge."""

import math

import glenridge
from shapely.geometry import LineString, Point
from shapely.ops import linemerge

STANDS = {"bloomfield": (-209.8, -432.7), "glenridge": (-587.6, 411.8)}  # the platforms' middles
TOP = 0.21  # a rail's top over the bed (build.py tracks)
STEP, PAST = 8.0, 220.0  # metres between points; a train comes and goes out of sight of a station
LIMIT = 22.4  # m/s, UNVERIFIED


def lines(rails):
    """The two tracks from south to north, the eastern one first: [LineString]."""
    joined = linemerge([[tuple(q) for q in r] for r in rails])
    long = sorted(getattr(joined, "geoms", [joined]), key=lambda t: -t.length)[:2]
    up = [t if t.coords[0][1] < t.coords[-1][1] else t.reverse() for t in long]
    return sorted(up, key=lambda t: -t.coords[0][0])


def past(a, b, length):
    """The point `length` beyond b on the way from a."""
    k = length / math.dist(a, b)
    return tuple(q + (q - p) * k for p, q in zip(a, b, strict=True))


def points(line, z):
    """(x, y, height of the rail's top) along a track, and straight on past the map's edges."""
    n = round(line.length / STEP)
    at = [
        glenridge.track(*line.interpolate(i / n, normalized=True).coords[0]) for i in range(n + 1)
    ]
    out = [(x, y, z(x, y) + TOP) for x, y in at]
    ends = past(out[8], out[0], PAST), past(out[-9], out[-1], PAST)
    # beyond the edge the bed keeps its height: the slope of its last metres says little
    return [(*ends[0][:2], out[0][2]), *out, (*ends[1][:2], out[-1][2])]


def routes(rails, z, origin):
    """{outBloomfield, inBloomfield}: away from New York, and toward it."""
    east, west = lines(rails)
    out = {}
    for name, line, back in (("outBloomfield", east, False), ("inBloomfield", west, True)):
        p = points(line, z)[:: -1 if back else 1]
        way = LineString([q[:2] for q in p])
        out[name] = {
            "limits": [[0.0, LIMIT]],
            "rails": [PAST, round(way.length - PAST, 1)],  # the part the model has rails for
            "stops": {k: {"at": round(way.project(Point(q)), 1), "side": "right"}
                      for k, q in STANDS.items()},
            "points": [round(c, 2) for x, y, h in p for c in (x + origin[0], h, -y - origin[1])],
        }  # fmt: skip
    return out
