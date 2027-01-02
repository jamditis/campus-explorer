"""A brook between walls, and swimming pools. The brook is measured on the scan (measure, needs
the evidence folder) and built as a channel with moving water. A run is one open stretch between
two bridges: a list of stations [left x, left y, right x, right y, water], looking downstream."""

import math

import blas  # noqa: F401, before numpy
import numpy as np
import shapes
from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

try:
    from scipy.ndimage import median_filter
except ImportError:  # only measure() needs it
    median_filter = None

STEP = 2.0  # metres between two stations
REACH = 13.0  # how far from the map's line the brook may lie
DEEP = 1.0  # metres that the banks stand over the water at least
NARROW = 3.0  # a brook is no narrower
FAR = 30.0  # metres without a clear section that are filled in from both ends
WALL, WATER = ("concrete", "brook_wall", "#77736b"), ("water", "brook", "#3d4a49")
POOL = ("water", "pool", "#4f97a6")
DARK = ("metal", "culvert", "#0c0d0e")
PLANKS, RAIL = ("wood", "station_boards", "#a8906c"), ("metal", "fence_iron", "#26282a")
COPING, RIM = 0.35, 0.12  # width of the wall's top and its height over the ground


def section(pts, c, u):
    """(left, right, water) across the brook at c, looking along u; None where it is not clear."""
    d = pts[:, :2] - c
    k = abs(d @ u) < 1.5
    o, z = d[k] @ np.array([u[1], -u[0]]), pts[k, 2]
    k = abs(o) < REACH
    o, z = o[k], z[k]
    if len(z) < 20:
        return None
    low = np.percentile(z, 3)
    wet, dry = np.sort(o[z < low + 0.55]), o[z > low + 0.9]
    # water sends little light back: a gap belongs to the brook unless a bank stands in it
    cut = [i + 1 for i in range(len(wet) - 1)
           if wet[i + 1] - wet[i] > 1 and ((dry > wet[i]) & (dry < wet[i + 1])).any()]  # fmt: skip
    wet = max(np.split(wet, cut), key=len)
    left, right = wet[0], wet[-1]
    banks = [z[(o > a) & (o < b)] for a, b in ((left - 5, left), (right, right + 5))]
    if min(len(b) for b in banks) < 3 or min(np.percentile(b, 60) for b in banks) < low + DEEP:
        return None
    return (left, right, low) if NARROW < right - left < 12 else None


def measure(pts, line, road, step=STEP):
    """The runs of a brook. `pts`: the scan's points (x, y, z, class), `line`: the map's brook,
    downstream; `road`: the streets, which cross it on bridges."""
    over, deck = road.buffer(3.4), pts[pts[:, 3] == 17][:, :2]
    pts = pts[np.isin(pts[:, 3], (2, 9, 20))]
    at = np.arange(1.0, line.length - 1.0, step)
    runs, run = [], []
    for s in at:
        a, b = (np.array(line.interpolate(v).coords[0]) for v in (max(s - 3, 0), s + 3))
        u, c = (b - a) / np.hypot(*(b - a)), np.array(line.interpolate(s).coords[0])
        if over.contains(Point(*c)) or (np.hypot(*(deck - c).T) < 1.5).sum() > 5:
            runs.append(run)
            run = []
        else:
            run.append((*c, *u, *(section(pts, c, u) or (np.nan,) * 3)))
    out, top = [], np.inf
    for found in [*runs, run]:
        r = np.array(found).reshape(-1, 7)
        clear = np.flatnonzero(~np.isnan(r[:, 4]))
        for part in np.split(clear, np.flatnonzero(np.diff(clear) > FAR / step) + 1):
            if len(part) < 4:
                continue
            q = r[part[0] : part[-1] + 1]
            for k in (4, 5, 6):
                q[:, k] = np.interp(np.arange(len(q)), part - part[0], r[part, k])
                q[:, k] = median_filter(q[:, k], 9, mode="nearest")
            q[:, 6] = np.minimum(np.minimum.accumulate(q[:, 6]), top)
            top = q[-1, 6]
            side = np.c_[q[:, 3], -q[:, 2]]
            left, right = q[:, :2] + side * q[:, 4:5], q[:, :2] + side * q[:, 5:6]
            keep = kept(np.c_[left, right])
            out.append(np.round(np.c_[left, right, q[:, 6]], 2)[keep].tolist())
    return out


def kept(rows, by=0.3):
    """The stations that a straight line between their neighbours does not replace."""
    keep, todo = {0, len(rows) - 1}, [(0, len(rows) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        t = np.linspace(0, 1, b - a + 1)[:, None]
        off = abs(rows[a : b + 1] - (rows[a] * (1 - t) + rows[b] * t)).max(1)
        i = a + int(off.argmax())
        if off.max() > by:
            keep.add(i)
            todo += [(a, i), (i, b)]
    return sorted(keep)


def footprint(runs):
    """The ground that the channel takes away."""
    return unary_union([Polygon([(r[0], r[1]) for r in run] + [(r[2], r[3]) for r in run[::-1]])
                        .buffer(0) for run in runs])  # fmt: skip


def build(m, p, runs):
    """The channel. That its banks are walls is measured; what they are made of is a guess."""
    with m.inferred(lambda mat: mat != WATER):
        for run in runs:
            channel(m, p, run)


def channel(m, p, run):
    left, right = [r[:2] for r in run], [r[2:4] for r in run]
    for a, b in zip(run, run[1:], strict=False):
        m.poly([(a[2], a[3], a[4]), (b[2], b[3], b[4]), (b[0], b[1], b[4]), (a[0], a[1], a[4])],
               WATER)  # fmt: skip
    low = [r[4] - 0.5 for r in run]
    wall(m, p, left, low)
    wall(m, p, right[::-1], low[::-1])
    for r, flip in ((run[0], False), (run[-1], True)):
        head(m, p, r, flip)


def wall(m, p, line, low):
    """A wall with its face on the right of the line, and its coping behind it."""
    back = list(LineString(line).parallel_offset(COPING, "left", join_style=2).coords)
    n = len(line)
    if len(back) != n:  # a corner that the offset has rounded away
        back = [LineString(back).interpolate(i / (n - 1), True).coords[0] for i in range(n)]
    top = [p.z(*q) + RIM for q in line]
    for i in range(n - 1):
        a, b, c, d = line[i], line[i + 1], back[i + 1], back[i]
        ta, tb = top[i], top[i + 1]
        m.poly([(*a, low[i]), (*b, low[i + 1]), (*b, tb), (*a, ta)], WALL)
        m.poly([(*a, ta), (*d, ta), (*c, tb), (*b, tb)][::-1], WALL)
        m.poly([(*d, ta - 0.4), (*c, tb - 0.4), (*c, tb), (*d, ta)][::-1], WALL)


def head(m, p, r, flip):
    """The wall under a bridge at the end of a run, with the dark mouth of the culvert in it."""
    a, b, w = np.array(r[:2]), np.array(r[2:4]), r[4]
    if flip:
        a, b = b, a
    top = [p.z(*a) + RIM, p.z(*b) + RIM]
    m.poly([(*b, w - 0.5), (*a, w - 0.5), (*a, top[0]), (*b, top[1])], WALL)
    u = (b - a) / np.hypot(*(b - a))
    out = np.array([-u[1], u[0]]) * 0.03
    lid = max(w + 0.5, min(top) - 0.75)
    a, b = a + u * 0.4 + out, b - u * 0.4 + out
    m.poly([(*b, w - 0.2), (*a, w - 0.2), (*a, lid), (*b, lid)], DARK)


def footbridge(m, p, runs, way, wide=1.8):
    """A footbridge over the channel where the map's path `way` ([x, y, x, y]) crosses it: a deck
    of planks from wall to wall and a rail on both sides. The place is the map's; the rest is a
    guess."""
    line = LineString([way[:2], way[2:]]).intersection(footprint(runs).buffer(COPING + 0.3))
    (ax, ay), (bx, by) = line.coords[0], line.coords[-1]
    long, mid = line.length, ((ax + bx) / 2, (ay + by) / 2)
    u = ((bx - ax) / long, (by - ay) / long)
    top = max(p.z(ax, ay), p.z(bx, by)) + RIM + 0.04
    with m.inferred():
        m.box(mid, u, (long / 2, wide / 2), top - 0.3, top, PLANKS, bottom=True)
        for side in (-1, 1):
            c = (mid[0] - u[1] * side * wide / 2, mid[1] + u[0] * side * wide / 2)
            for h in (0.55, 1.05):
                m.box(c, u, (long / 2, 0.03), top + h - 0.05, top + h, RAIL, bottom=True)
            n = math.ceil(long / 1.8)
            for k in range(n + 1):
                s = (k / n - 0.5) * (long - 0.1)
                m.box((c[0] + u[0] * s, c[1] + u[1] * s), u, (0.04, 0.04), top, top + 1.0, RAIL)


def basin(m, p, ring):
    """A swimming pool: water a hand under its rim."""
    shape = orient(Polygon(ring))
    rim = min(p.z(*q) for q in ring)
    z, edge = rim - 0.15, list(shape.exterior.coords)
    for t in shapes.cdt(shape):
        m.poly([(*q, z) for q in t], POOL)
    for a, b in zip(edge, edge[1:], strict=False):
        m.poly([(*b, z), (*a, z), (*a, p.z(*a)), (*b, p.z(*b))], WALL)


def main(folder, ev):
    """The runs of the map's open waterways, printed for the place's water.json."""
    import json
    from pathlib import Path

    import plan

    where = json.loads((Path(folder) / "place.json").read_text())
    (ox, oy), land = where["origin"], box(*where["box"]).buffer(-1)
    ways, _, _ = plan.read_osm(Path(ev) / "osm", (ox, oy))
    pts = np.load(Path(ev) / "lid" / "lidar.npz")["pts"][:, :4] - (ox, oy, 0, 0)
    drawn = json.loads((Path(folder) / "plan.json").read_text())["road"]
    road = unary_union([Polygon(q[0], q[1:]).buffer(0) for q in drawn])
    for line, tags in ways.values():
        if tags.get("waterway") and "tunnel" not in tags and len(line) > 1:
            line = LineString(line).intersection(land)
            if line.geom_type == "LineString" and not line.is_empty:
                x0, y0, x1, y1 = line.buffer(REACH + 5).bounds
                x, y = pts[:, 0], pts[:, 1]
                near = pts[(x > x0) & (x < x1) & (y > y0) & (y < y1)]
                print(tags.get("name"), json.dumps(measure(near, line, road)))


if __name__ == "__main__":
    import sys

    main(*sys.argv[1:3])
