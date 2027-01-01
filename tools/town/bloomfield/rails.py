"""The two tracks through Bloomfield, one curve each, which the rails, the ties and the viewer's
trains (viewer/bloomfield.js) follow: in the form of viewer/tracks.json, with the plan's heights
and where a train's middle stands at each station. The map has each track as straight pieces with
corners. The curve lies beside the platforms where the 2023 scan has them, and elsewhere along the
map's points. UNVERIFIED: how far a track's middle lies from the edge of Bloomfield's platforms (as
the map has it on average), which track each way uses (the right one of the two, as American lines
have it), the speed limit, and the way past the map's edge."""

import math

import glenridge
import numpy as np
import station
from frame import Frame
from shapely.geometry import LineString, Point
from shapely.ops import linemerge

STANDS = {"bloomfield": (-209.8, -432.7), "glenridge": (-587.6, 411.8)}  # the platforms' middles
TOP = 0.21  # a rail's top over the bed (build.py tracks)
STEP, PAST = 8.0, 220.0  # metres between points; a train comes and goes out of sight of a station
GAP = {1: 2.05, -1: 1.74}  # from the track's middle to the edge of Bloomfield's platform
BLOOMFIELD, GLENRIDGE = (-82, 109), (-57, 60)  # the platforms, along each station's frame
HOLD = 50  # `held`
FADE = 90  # metres beyond a station's platforms over which the map's line comes back
STIFF = 1e4  # how much smoothness counts against nearness (`smooth`)
LIMIT = 22.4  # m/s, UNVERIFIED


def lines(rails):
    """The two tracks from south to north, the eastern one first: [LineString]."""
    joined = linemerge([[tuple(q) for q in r] for r in rails])
    long = sorted(getattr(joined, "geoms", [joined]), key=lambda t: -t.length)[:2]
    up = [t if t.coords[0][1] < t.coords[-1][1] else t.reverse() for t in long]
    return sorted(up, key=lambda t: -t.coords[0][0])


def shifted(at, f, s0, s1, v):
    """The points `at` of a track, moved sideways onto v(s) from s0 to s1 along a station's frame.
    Past the platforms the move that their ends need fades out: the track keeps the map's bends."""
    sv = np.array([f.back(*q) for q in at])
    near = np.abs(sv[:, 1]) < 60
    order = np.argsort(sv[near, 0])
    along, aside = sv[near][order].T
    out = []
    for q, (s, w) in zip(at, sv, strict=True):
        t = 1 - max(s0 - s, s - s1, 0.0) / FADE
        if t <= 0 or abs(w) >= 60:
            out.append(q)
            continue
        e = min(s1, max(s0, s))
        out.append(f.xy(s, w + t * t * (3 - 2 * t) * (v(e) - np.interp(e, along, aside))))
    return out


def aim(way, at):
    """Where the points of the map's track go for the platforms. `way`: 1 the eastern track, -1 the
    western one."""
    f = Frame(None, station.ORIGIN, station.TURN)
    at = shifted(at, f, *BLOOMFIELD, lambda s: station.edge(way, s) - GAP[way] * way)
    return shifted(at, glenridge.frame(), *GLENRIDGE, lambda s: glenridge.middle(s) + 2.0 * way)


def held(at):
    """How firmly each point of a track stays: beside a platform HOLD times as much as elsewhere."""
    w = np.ones(len(at))
    for f, (s0, s1) in ((Frame(None, station.ORIGIN, station.TURN), BLOOMFIELD),
                        (glenridge.frame(), GLENRIDGE)):  # fmt: skip
        s, v = np.array([f.back(*q) for q in at]).T
        w[(s > s0) & (s < s1) & (np.abs(v) < 60)] = HOLD
    w[[0, -1]] = 1e6
    return w


def smooth(at, w):
    """Points at equal steps, with the corners out: as near to `at` as the least change of their
    curvature lets them be, each with its weight `w`."""
    d = np.diff(np.eye(len(at)), 3, axis=0)
    return np.linalg.solve(np.diag(w) + STIFF * d.T @ d, w[:, None] * np.array(at))


def curves(rails):
    """The map's rails as two lines with a point each 4 m, the eastern track first."""
    out = []
    for way, line in zip((1, -1), lines(rails), strict=True):
        n = round(line.length / 4)
        at = [line.interpolate(i / n, normalized=True).coords[0] for i in range(n + 1)]
        at = aim(way, at)
        out.append([tuple(map(float, q)) for q in smooth(at, held(at))])
    return out


def past(a, b, length):
    """The point `length` beyond b on the way from a."""
    k = length / math.dist(a, b)
    return tuple(q + (q - p) * k for p, q in zip(a, b, strict=True))


def points(line, z):
    """(x, y, height of the rail's top) along a track, and straight on past the map's edges."""
    n = round(line.length / STEP)
    at = [line.interpolate(i / n, normalized=True).coords[0] for i in range(n + 1)]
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
