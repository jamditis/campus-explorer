"""What stands on the walks: traffic signals where OpenStreetMap has them, and street lamps along
the kerbs near the walk from the station to the park. UNVERIFIED: the form of both, and
where each lamp stands (the map has 13 lamps in all)."""

import math

from shapely.geometry import LineString, Point
from shapely.ops import nearest_points
from shapely.strtree import STRtree

POLE = ("metal", "trim_pole", "#3a3f40")
CASE = ("metal", "trim_signal", "#c79a1e")
LENS = [
    ("", "signal_red", "#7a1512"),
    ("", "signal_yellow", "#7a5a10"),
    ("", "signal_green", "#1fae6b"),
]
LAMP = ("glass", "lamp_lens", "#f3eedf")
GLOBE = ("glass", "lamp_globe", "#f3eedf")
SPACING, NEAR = 34.0, 200.0


def beam(m, a, b, half, mat):
    """A level square bar between two points."""
    d = math.dist(a[:2], b[:2])
    u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
    c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    m.box(c, u, (d / 2, half), a[2] - half, a[2] + half, mat, bottom=True)


def signal(m, p, foot, to):
    """A pole at the kerb with an arm over the road toward `to`, and heads that look both ways."""
    d = math.dist(foot, to) or 1.0
    u = ((to[0] - foot[0]) / d, (to[1] - foot[1]) / d)
    n, z, reach = (-u[1], u[0]), p.z(*foot), min(7.5, max(3.0, d))
    m.box(foot, u, (0.11, 0.11), z - 0.2, z + 6.2, POLE)
    beam(m, (*foot, z + 6.0), (foot[0] + u[0] * reach, foot[1] + u[1] * reach, z + 6.0), 0.07, POLE)
    for s, way in ((reach - 0.4, 1), (reach - 1.4, -1), (0.0, 1)):
        top = z + (5.95 if s else 3.9)
        c = (foot[0] + u[0] * s + n[0] * way * 0.24, foot[1] + u[1] * s + n[1] * way * 0.24)
        m.box(c, u, (0.17, 0.14), top - 1.05, top, CASE, bottom=True)
        for i, lens in enumerate(LENS):
            q, e = top - 0.18 - 0.34 * i, 0.105
            f = (c[0] + n[0] * way * 0.15, c[1] + n[1] * way * 0.15)
            pts = [(f[0] - u[0] * a * way, f[1] - u[1] * a * way, q + b)
                   for a, b in ((-e, -e), (e, -e), (e, e), (-e, e))]  # fmt: skip
            m.poly(pts, lens)


def lamp(m, p, foot, u):
    """A street lamp: a pole behind the kerb, an arm over the road, the lens under its head."""
    z = p.z(*foot)
    m.box(foot, u, (0.09, 0.09), z - 0.2, z + 8.6, POLE)
    end = (foot[0] + u[0] * 1.9, foot[1] + u[1] * 1.9)
    beam(m, (*foot, z + 8.5), (*end, z + 8.5), 0.05, POLE)
    m.box(end, u, (0.38, 0.15), z + 8.44, z + 8.6, POLE, bottom=True)
    m.box(end, u, (0.28, 0.11), z + 8.38, z + 8.45, LAMP, bottom=True)


def globe(m, p, foot):
    z = p.z(*foot)
    m.box(foot, (1, 0), (0.06, 0.06), z - 0.2, z + 3.4, POLE)
    m.box(foot, (1, 0), (0.16, 0.16), z + 3.4, z + 3.85, GLOBE, bottom=True)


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


def build(m, p, road, route):
    """All of it; returns how many signals and lamps."""
    walk, lights = p.shape("pave"), corners(p)
    for foot, to in lights:
        signal(m, p, foot, to)
    trunks = STRtree([Point(t[0], t[1]) for t in p.d["trees"]])
    feet, near = [], route.buffer(NEAR)
    for g in getattr(road, "geoms", [road]):
        for ring in (g.exterior, *g.interiors):
            for i in range(int(ring.length / 6)):
                s = i * 6.0
                a, b = ring.interpolate(s), ring.interpolate(min(ring.length, s + 0.5))
                d = a.distance(b)
                if d < 0.4 or not near.contains(a):
                    continue
                u = ((b.x - a.x) / d, (b.y - a.y) / d)
                for n in ((-u[1], u[0]), (u[1], -u[0])):
                    foot = (a.x + n[0] * 0.7, a.y + n[1] * 0.7)
                    over = LineString([(a.x - n[0] * k, a.y - n[1] * k) for k in (1, 3)])
                    free = all(math.dist(foot, f) > SPACING for f in feet)
                    free = free and all(math.dist(foot, c) > 8 for c, _ in lights)
                    free = free and not len(trunks.query(Point(foot).buffer(1.6)))
                    if free and walk.contains(Point(foot)) and road.contains(over):
                        feet.append(foot)
                        lamp(m, p, foot, (-n[0], -n[1]))
    for q in p.d["lamps"]:
        globe(m, p, q)
    return len(lights), len(feet)
