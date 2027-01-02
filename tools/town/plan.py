"""A part of a town from public data: streets, walks, lawns, decks, buildings and trees as one plan.

usage: python tools/town/plan.py PLACE_DIR EVIDENCE_DIR [--houses]   (writes PLACE_DIR/plan.json)
`--houses`: only the houses that the map does not have, in the plan that is there (2 minutes)

PLACE_DIR/place.json holds the place: its origin, in metres of the campus's frame, and its box.

EVIDENCE_DIR (never in the repository) holds `osm/map*.osm` (OpenStreetMap, ODbL, from
https://api.openstreetmap.org/api/0.6/map?bbox=...) and `lid/lidar.npz` (USGS 3DEP point cloud,
tools/evidence/fetch.py lidar). The plan holds what was measured (outlines, levels, trees) and is
the input of build.py. Needs numpy, scipy, shapely and pyproj.

Frame: metres east and north of ORIGIN, which is in the campus's frame (fetch.py E0, N0); heights
NAVD88. UNVERIFIED: kerbs (half a walk from the mapped line of the sidewalk), widths of streets
without mapped sidewalks, lane lines, what a yard is paved with, the species of a tree.
"""

import json
import math
import multiprocessing
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import blas  # noqa: F401, before numpy
import cover
import houseplan
import numpy as np
import shapely
import shapes
import verges
from pyproj import Transformer
from scipy.ndimage import gaussian_filter, maximum_filter, median_filter
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapely.strtree import STRtree

E0, N0, FT = 575880.0, 738340.0, 3937 / 1200
CAR = {"primary", "secondary", "tertiary", "residential", "unclassified", "primary_link",
       "secondary_link", "tertiary_link", "living_street"}  # fmt: skip
FAST = {"motorway", "motorway_link"}
RIM = 24.0  # metres past the plan's box in which a house that stands across its edge is looked for
TREES = ["HoneyLocust", "LondonPlane", "PinOak", "RedMaple"]


def read_place(folder):
    """The place of a folder: name, title, mark, origin, box."""
    return json.loads((Path(folder) / "place.json").read_text())


def read_osm(folder, origin):
    """{id: (points, tags)} of the ways, relations and tagged nodes, in the plan's frame."""
    to = Transformer.from_crs(4326, 6527, always_xy=True).transform
    nodes, ways, rels, points = {}, {}, {}, {}
    for f in sorted(Path(folder).glob("m*.osm")):
        for e in ET.parse(f).getroot():
            tags = {t.get("k"): t.get("v") for t in e.findall("tag")}
            if e.tag == "node":
                nodes[e.get("id")] = (float(e.get("lon")), float(e.get("lat")))
                if tags:
                    points[e.get("id")] = tags
            elif e.tag == "way":
                ways[e.get("id")] = ([n.get("ref") for n in e.findall("nd")], tags)
            elif e.tag == "relation":
                rels[e.get("id")] = ([(m.get("type"), m.get("ref"), m.get("role"))
                                      for m in e.findall("member")], tags)  # fmt: skip
    ids = list(nodes)
    x, y = to([nodes[i][0] for i in ids], [nodes[i][1] for i in ids])
    at = {i: ((a - E0) / FT - origin[0], (b - N0) / FT - origin[1])
          for i, a, b in zip(ids, x, y, strict=True)}  # fmt: skip
    return (
        {k: ([at[n] for n in ns if n in at], t) for k, (ns, t) in ways.items()},
        rels,
        [(at[k], t) for k, t in points.items()],
    )


def area(p):
    """A valid polygon of a closed way, or None."""
    if len(p) < 4:
        return None
    q = Polygon(p).buffer(0)
    return q if q.area > 1 else None


def areas(ways, rels, want):
    """Polygons of the ways and multipolygons whose tags `want` likes."""
    out = [(k, area(p), t) for k, (p, t) in ways.items() if want(t) and p and p[0] == p[-1]]
    for k, (members, t) in rels.items():
        if not want(t):
            continue
        rings = {"outer": [], "inner": []}
        for kind, ref, role in members:
            if kind == "way" and ref in ways and role in rings and len(ways[ref][0]) > 1:
                rings[role].append(LineString(ways[ref][0]))
        made = {r: unary_union(list(shapely.ops.polygonize(unary_union(v)))) if v else Polygon()
                for r, v in rings.items()}  # fmt: skip
        out.append((k, made["outer"].difference(made["inner"]), t))
    return [(k, q, t) for k, q, t in out if q is not None and not q.is_empty]


class Heights:
    """A grid of heights, bilinear between its points."""

    def __init__(self, z, x0, y0, step):
        self.z, self.x0, self.y0, self.step = z, x0, y0, step

    def __call__(self, x, y):
        u = np.clip((np.asarray(x) - self.x0) / self.step, 0, self.z.shape[1] - 1.001)
        v = np.clip((np.asarray(y) - self.y0) / self.step, 0, self.z.shape[0] - 1.001)
        i, j = u.astype(int), v.astype(int)
        a, b, z = u - i, v - j, self.z
        low = z[j, i] * (1 - a) + z[j, i + 1] * a
        return low * (1 - b) + (z[j + 1, i] * (1 - a) + z[j + 1, i + 1] * a) * b


def grid_of(x, y, z, bounds, step, how, sigma=0.0):
    """Points as a grid (the median or the top of each cell), its holes filled from the nearest
    cells, then smoothed."""
    x0, y0, x1, y1 = bounds
    nx, ny = int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1
    i, j = np.round((x - x0) / step).astype(int), np.round((y - y0) / step).astype(int)
    m = (i >= 0) & (i < nx) & (j >= 0) & (j < ny)
    key, zz = (j * nx + i)[m], z[m]
    order = np.lexsort((zz, key))
    key, zz = key[order], zz[order]
    first = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    last = np.r_[first[1:], len(key)]
    pick = (first + last) // 2 if how == "median" else last - 1
    g = np.full(nx * ny, np.nan)
    g[key[first]] = zz[pick]
    g = g.reshape(ny, nx)
    have = ~np.isnan(g)
    if how == "median" or sigma:
        jj, ii = np.nonzero(have)
        gj, gi = np.nonzero(~have)
        if len(gj):
            d, k = cKDTree(np.c_[ii, jj]).query(np.c_[gi, gj], k=6)
            w = 1 / np.maximum(d, 0.1) ** 2
            g[gj, gi] = (g[jj[k], ii[k]] * w).sum(1) / w.sum(1)
    return gaussian_filter(g, sigma) if sigma else g


def streets(ways):
    """The roadway: for every street its strip between the kerbs, which stand half a walk inside
    the mapped sidewalks; without one, by its lanes. Returns (roadway, strips by way)."""
    walks = [LineString(p) for p, t in ways.values()
             if t.get("footway") == "sidewalk" and len(p) > 1]  # fmt: skip
    tree = STRtree(walks)

    def kerb(p, n):
        ray = LineString([(p[0] + n[0] * 2.5, p[1] + n[1] * 2.5),
                          (p[0] + n[0] * 25, p[1] + n[1] * 25)])  # fmt: skip
        hits = [ray.intersection(walks[i]) for i in tree.query(ray, predicate="intersects")]
        return min((Point(p).distance(h) for h in hits), default=None)

    strips = {}
    for k, (p, t) in ways.items():
        if t.get("highway") not in CAR or len(p) < 2 or t.get("area") == "yes":
            continue
        line = LineString(p)
        n = max(2, round(line.length / 4) + 1)
        lanes = int(float(t.get("lanes", 2)))
        usual = lanes * 3.4 / 2 + (1.8 if t["highway"] in ("residential", "unclassified") else 0.6)
        pts, side = [], ([], [])
        for i in range(n):
            s = line.length * i / (n - 1)
            a, b = line.interpolate(max(0, s - 1)), line.interpolate(min(line.length, s + 1))
            d = math.hypot(b.x - a.x, b.y - a.y)
            u = ((b.x - a.x) / d, (b.y - a.y) / d)
            c = line.interpolate(s)
            pts.append(((c.x, c.y), (-u[1], u[0])))
            for v, sign in ((side[0], 1), (side[1], -1)):
                v.append(kerb((c.x, c.y), (-u[1] * sign, u[0] * sign)))
        half = []
        for v in side:
            seen = [d - 1.75 for d in v if d]
            mid = float(np.median(seen)) if len(seen) * 3 > len(v) else usual
            mid = mid if mid < usual + 9 else usual
            w = [min(max((d - 1.75) if d else mid, mid - 0.8), mid + 0.8) for d in v]
            half.append(median_filter(np.array(w), 5, mode="nearest"))
        left = [(c[0] + m[0] * w, c[1] + m[1] * w) for (c, m), w in zip(pts, half[0], strict=True)]
        right = [(c[0] - m[0] * w, c[1] - m[1] * w) for (c, m), w in zip(pts, half[1], strict=True)]
        q = unary_union([
            Polygon([left[i], left[i + 1], right[i + 1], right[i]]).convex_hull
            for i in range(n - 1)])  # fmt: skip
        strips[k] = dict(line=line, tags=t, left=float(np.median(half[0])), poly=q,
                         right=float(np.median(half[1])), lanes=lanes)  # fmt: skip
    road = unary_union([s["poly"] for s in strips.values()])
    road = road.buffer(5).buffer(-5).buffer(-0.8).buffer(0.8)
    keep = unary_union([w.buffer(1.3, cap_style="flat") for w in walks])
    return road.difference(keep).buffer(-0.3).buffer(0.3), strips


def crossings(ways, road):
    """The bars of every marked crossing, and the crossings' own places."""
    bars, places = [], []
    for p, t in ways.values():
        if t.get("footway") != "crossing" or len(p) < 2 or t.get("crossing") == "unmarked":
            continue
        line = LineString(p).intersection(road)
        for part in getattr(line, "geoms", [line]):
            if part.geom_type != "LineString" or part.length < 4:
                continue
            (ax, ay), (bx, by) = part.coords[0], part.coords[-1]
            d = math.hypot(bx - ax, by - ay)
            u = ((bx - ax) / d, (by - ay) / d)
            n = round((d - 0.6) / 1.1)
            for i in range(n):
                s = 0.3 + (d - 0.6) * (i + 0.5) / n
                c = (ax + u[0] * s, ay + u[1] * s)
                bars.append(rect(c, u, 0.25, 1.45))
            places.append(LineString([(ax, ay), (bx, by)]).buffer(1.6, cap_style="flat"))
    return bars, places


def stalls(ways, lots):
    """The lines between the stalls of the parking lots: on both sides of each aisle that the map
    has, else in rows across the lot (how many cars wide: UNVERIFIED)."""
    aisles = [LineString(p) for p, t in ways.values()
              if t.get("highway") == "service" and len(p) > 1]  # fmt: skip
    out = []
    for lot in getattr(lots, "geoms", [lots]):
        if lot.area < 350:
            continue
        inside = [g for a in aisles for g in [a.intersection(lot)]
                  if g.geom_type == "LineString" and g.length > 12]  # fmt: skip
        box4 = list(lot.minimum_rotated_rectangle.exterior.coords)
        long = max(zip(box4, box4[1:], strict=False), key=lambda e: math.dist(*e))
        if inside:
            c = max(inside, key=lambda g: g.length).coords
            long = (c[0], c[-1])
        d = math.dist(*long) or 1.0
        u = ((long[1][0] - long[0][0]) / d, (long[1][1] - long[0][1]) / d)
        s = [q[0] * u[0] + q[1] * u[1] for q in box4]
        v = [-q[0] * u[1] + q[1] * u[0] for q in box4]
        mids = []
        for g in inside:
            (ax, ay), (bx, by) = g.coords[0], g.coords[-1]
            e = math.hypot(bx - ax, by - ay) or 1.0
            if abs((bx - ax) * u[0] + (by - ay) * u[1]) / e > 0.95:
                m = g.interpolate(0.5, normalized=True)
                mids.append(-m.x * u[1] + m.y * u[0])
        if not mids:
            n = max(1, round((max(v) - min(v)) / 17.4))
            mids = [min(v) + (max(v) - min(v)) * (i + 0.5) / n for i in range(n)]
        room = lot.buffer(-0.4).difference(unary_union([g.buffer(2.9) for g in inside]))
        done = []
        for mid in sorted(mids):
            for way in (-1, 1):
                row = mid + way * 5.9
                if any(abs(row - q) < 4.8 for q in done):
                    continue
                done.append(row)
                for i in range(int((max(s) - min(s)) / 2.65)):
                    a = min(s) + 1.0 + 2.65 * i
                    line = rect((a * u[0] - row * u[1], a * u[1] + row * u[0]), u, 0.05, 2.5)
                    if room.contains(line):
                        out.append(line)
    return out


def rect(c, u, a, b):
    v = (-u[1], u[0])
    return Polygon([(c[0] + u[0] * a * s + v[0] * b * t, c[1] + u[1] * a * s + v[1] * b * t)
                    for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))])  # fmt: skip


def lines(strips, places, road):
    """Lane lines (white dashes, yellow pairs between the directions) and stop bars, none of them
    inside a junction or on a crossing."""
    white, yellow = [], []
    walk = unary_union([p.buffer(1.2) for p in places]) if places else Polygon()
    items = list(strips.items())
    tree = STRtree([s["poly"] for _, s in items])
    for k, s in items:
        t, line, n = s["tags"], s["line"], s["lanes"]
        if n < 2 or line.length < 14:
            continue
        name = t.get("name")
        others = [items[i][1]["poly"] for i in tree.query(s["poly"], predicate="intersects")
                  if items[i][0] != k and items[i][1]["tags"].get("name") != name
                  and items[i][1]["poly"].intersection(line).length > 1]  # fmt: skip
        clear = s["poly"].difference(unary_union([*[o.buffer(2.5) for o in others], walk]))
        width = s["left"] + s["right"]
        lane = min(3.6, width / n)
        off = (s["left"] - s["right"]) / 2  # the middle of the roadway, left of the mapped line
        both = t.get("oneway") != "yes"
        ahead = int(t.get("lanes:forward", n // 2)) if both else n
        for i in range(1, n):  # from the right kerb side to the left
            d = off - n * lane / 2 + i * lane
            path = line.parallel_offset(abs(d), "left" if d > 0 else "right", join_style="mitre")
            for part in getattr(path, "geoms", [path]):
                if part.length < 6:
                    continue
                if both and i == ahead:
                    for e in (-0.13, 0.13):
                        line = part.parallel_offset(abs(e), "left" if e > 0 else "right")
                        yellow.append(line.buffer(0.055, cap_style="flat").intersection(clear))
                    continue
                for q in range(int(part.length // 12)):
                    dash = shapely.ops.substring(part, q * 12 + 3, q * 12 + 6)
                    white.append(dash.buffer(0.06, cap_style="flat").intersection(clear))
    good = [g for g in white if g.area > 0.2], [g for g in yellow if g.area > 0.2]
    return [unary_union(g).intersection(road) for g in good]


def decks(ways, z_at, frame):
    """Railway and freeway on their banks and bridges: outline and heights along their lines."""
    out = {}
    for kind in ("rail", "freeway"):
        shapes, samples = [], []
        for p, t in ways.values():
            rail = t.get("railway") == "rail"
            if len(p) < 2 or not (rail if kind == "rail" else t.get("highway") in FAST):
                continue
            line = LineString(p).intersection(frame.buffer(30))
            if line.is_empty:
                continue
            wide = 2.7 if rail else int(float(t.get("lanes", 1))) * 3.7 / 2 + 1.9
            for part in getattr(line, "geoms", [line]):
                shapes.append(part.buffer(wide, cap_style="flat", join_style="mitre"))
                n = max(2, round(part.length / 8))
                for i in range(n + 1):
                    c = part.interpolate(part.length * i / n)
                    z = z_at(c.x, c.y)
                    if z is not None:
                        samples.append((c.x, c.y, z))
        s = np.array(samples).reshape(-1, 3)
        # each sample to the middle of its neighbours: no poles, no wires
        for _ in range(3 if len(s) else 0):
            near = range(1, min(7, len(s)) + 1)
            _, k = cKDTree(s[:, :2]).query(s[:, :2], k=near)
            s[:, 2] = np.median(s[k, 2], axis=1)
        shape = unary_union(shapes).buffer(2.2, join_style="mitre").buffer(-2.2, join_style="mitre")
        out[kind] = (shape.intersection(frame), s)
    out["freeway"] = (out["freeway"][0].difference(out["rail"][0].buffer(0.6)), out["freeway"][1])
    return out


def frame_of(ring):
    """The unit vector of the outline's main direction (weighted by the length of its edges)."""
    c = s = 0.0
    for (ax, ay), (bx, by) in zip(ring, ring[1:], strict=False):
        d, a = math.hypot(bx - ax, by - ay), math.atan2(by - ay, bx - ax)
        c, s = c + d * d * math.cos(4 * a), s + d * d * math.sin(4 * a)
    a = math.atan2(s, c) / 4
    return math.cos(a), math.sin(a)


def largest(mask):
    """The largest rectangle of true cells: (area, j0, j1, i0, i1)."""
    h, best = np.zeros(mask.shape[1] + 1, int), (0, 0, 0, 0, 0)
    for j, row in enumerate(mask):
        h[:-1] = np.where(row, h[:-1] + 1, 0)
        stack = []
        for i, v in enumerate(h):
            start = i
            while stack and stack[-1][1] >= v:
                start, w = stack.pop()
                if w * (i - start) > best[0]:
                    best = (int(w * (i - start)), int(j - w + 1), j + 1, start, i)
            stack.append((start, int(v)))
    return best


def volumes(q, x, y, z, ground):
    """The bodies of a building: its outline up to the roof that most of it has, and boxes in the
    outline's directions for what stands higher (towers, setbacks, penthouses). [[ring, top]]"""
    ring = [tuple(p) for p in q.exterior.coords]
    u = frame_of(ring)
    v = (-u[1], u[0])
    s, t = x * u[0] + y * u[1], x * v[0] + y * v[1]
    cs = [(px * u[0] + py * u[1], px * v[0] + py * v[1]) for px, py in ring]
    s0, t0 = min(c[0] for c in cs), min(c[1] for c in cs)
    ns, nt = (math.ceil(max(c[k] for c in cs) - (s0, t0)[k]) + 1 for k in (0, 1))
    g = np.full((nt, ns), np.nan)
    i, j = (s - s0).astype(int), (t - t0).astype(int)
    order = np.argsort(z)
    g[j[order], i[order]] = z[order]
    have = ~np.isnan(g)
    if have.sum() < 12:
        return []
    gj, gi = np.nonzero(~have)
    jj, ii = np.nonzero(have)
    if len(gj):
        g[gj, gi] = g[jj, ii][cKDTree(np.c_[ii, jj]).query(np.c_[gi, gj])[1]]
    g = median_filter(g, 3)
    xs = s0 + np.arange(ns) + 0.5
    ys = (t0 + np.arange(nt) + 0.5)[:, None]
    inside = shapely.contains_xy(q, xs * u[0] + ys * v[0], xs * u[1] + ys * v[1])
    total = int(inside.sum())
    if total < 12:
        return []
    high = np.where(inside, g - ground, 0)
    values = high[inside]
    # the lowest roof that at least a sixth of the outline has
    hist = np.histogram(values, bins=np.arange(2.5, 260, 1.5))
    share = np.convolve(hist[0], [1, 1, 1], "same") / total
    if share.max() <= 0:
        return []
    base_bin = next((k for k, w in enumerate(share) if w >= min(0.17, share.max())), 0)
    near = values[np.abs(values - (hist[1][base_bin] + 0.75)) < 2.4]
    base = float(np.median(near)) if len(near) else float(np.median(values))
    out, level = [[ring[:-1], round(ground + base, 2)]], base
    left = inside & (high > level + 2.2)
    small = max(9, 0.012 * total)
    for _ in range(9):
        n, j0, j1, i0, i1 = largest(left)
        if n < small:
            break
        sub = high[j0:j1, i0:i1]
        top = float(np.percentile(sub, 60))
        # only the cells of about this height: a tower on a wider body is a box of its own
        same = np.zeros_like(left)
        same[j0:j1, i0:i1] = True
        a, b, c, d = s0 + i0, s0 + i1, t0 + j0, t0 + j1
        r = Polygon([(m * u[0] + k * v[0], m * u[1] + k * v[1])
                     for m, k in ((a, c), (b, c), (b, d), (a, d))]).intersection(q)  # fmt: skip
        if r.geom_type == "MultiPolygon":
            r = max(r.geoms, key=lambda e: e.area)
        if r.geom_type == "Polygon" and r.area > 6:
            taller = sub > top + 3
            out.append([[tuple(p) for p in r.simplify(0.4).exterior.coords][:-1],
                        round(ground + top, 2)])  # fmt: skip
            left &= ~same
            left[j0:j1, i0:i1] |= taller & inside[j0:j1, i0:i1]
        else:
            left &= ~same
    return out


def trees(x, y, z, nret, ground, blocked, bounds):
    """Trees from the crowns in the scan: [x, y, height, crown radius, kind]. A crown is a top with
    returns all round it at many heights; a pole or a wire is not."""
    h = z - ground(x, y)
    m = (h > 2.5) & (h < 32) & shapely.contains_xy(box(*bounds), x, y)
    m[m] = ~shapely.contains_xy(blocked, x[m], y[m])
    x, y, h, nret = x[m], y[m], h[m], nret[m]
    crown = cKDTree(np.c_[x, y])
    i, j = np.floor(x - bounds[0]).astype(int), np.floor(y - bounds[1]).astype(int)
    top = np.zeros((bounds[3] - bounds[1] + 1, bounds[2] - bounds[0] + 1))
    order = np.argsort(h)
    top[j[order], i[order]] = h[order]
    who = np.full(top.shape, -1)
    who[j[order], i[order]] = order
    peaks = who[(top >= 4.5) & (top == maximum_filter(top, 5))]
    free, out = np.ones(len(x), bool), []
    for i in peaks[np.argsort(-h[peaks])]:
        if not free[i]:
            continue
        r = min(5.5, 1.6 + 0.2 * h[i])
        k = np.array(crown.query_ball_point((x[i], y[i]), r))
        k = k[h[k] > 0.3 * h[i]]
        if len(k) < 14:
            continue
        spread = np.hypot(x[k] - x[k].mean(), y[k] - y[k].mean()).mean()
        turn = np.histogram(np.arctan2(y[k] - y[i], x[k] - x[i]), bins=6, range=(-np.pi, np.pi))
        if spread < 0.32 * r or (turn[0] > 0).sum() < 4 or (nret[k] > 1).mean() < 0.25:
            continue
        free[np.array(crown.query_ball_point((x[i], y[i]), r * 1.15))] = False
        out.append([round(float(x[i]), 1), round(float(y[i]), 1), round(float(h[i]), 1),
                    round(float(r), 1), len(out) * 7 % len(TREES)])  # fmt: skip
    return out


def beside(rows, road, aside=0.9):
    """The trees whose top hangs over the roadway, moved to where a trunk stands: past the kerb."""
    kept, edge = [], road.buffer(aside)
    for row in rows:
        c = Point(row[:2])
        if edge.contains(c):
            q = edge.boundary.interpolate(edge.boundary.project(c))
            if q.distance(c) > 5 or any(math.dist(q.coords[0], r[:2]) < 3 for r in kept):
                continue
            row = [round(q.x, 1), round(q.y, 1), *row[2:]]
        kept.append(row)
    return kept


def lighter(areas, by=0.18):
    """The areas of the ground with fewer points; the edges that two of them share stay the same."""
    areas = {k: unary_union([g for g in getattr(a, "geoms", [a]) if g.geom_type == "Polygon"])
             for k, a in areas.items()}  # fmt: skip
    net = unary_union([shapely.set_precision(g.boundary, 0.01) for g in areas.values()])
    net = unary_union(shapely.set_precision(net, 0.01))
    parts = [(g, k) for k, a in areas.items() for g in getattr(a, "geoms", [a])]
    tree, faces = STRtree([g for g, _ in parts]), {k: [] for k in areas}
    for f in shapely.ops.polygonize(net):
        c = f.representative_point()
        k = next((parts[i][1] for i in tree.query(c) if parts[i][0].contains(c)), None)
        if k:
            faces[k].append(f)
    whole = [shapely.coverage_union_all(v) if v else Polygon() for v in faces.values()]
    slim = shapely.coverage_simplify(whole, by)
    return dict(zip(faces, slim, strict=True))


def roofed(built, x, y, z, look, ground, banks, bounds, under, byhand):
    """{id: row} of the houses with sloping roofs, and of every roof that the map does not have.
    `under`: a tree of the points below the eaves; `byhand`, from place.json: `joined`, {id: ids} of
    the outlines that hold several houses which a hand module draws one by one, with the houses
    beside them that it does not draw, `turned`, {id: degrees} of the houses whose wings hide from
    the scan which way they stand, and `sheds` (shed), what the scan takes for no roof."""
    joined, turned = byhand.get("joined", {}), byhand.get("turned", {})
    jobs = []
    for k, q, _ in built:
        x0, y0, x1, y1 = q.bounds
        if q.area > 3000:
            continue
        i = look.query_ball_point([(x0 + x1) / 2, (y0 + y1) / 2], math.hypot(x1 - x0, y1 - y0) / 2)
        i = np.array(i, int)
        i = i[shapely.contains_xy(q.buffer(0.5), x[i], y[i])] if len(i) else i
        if len(i) > 60:
            jobs.append((k, i, frame_of(list(q.exterior.coords))))
    taken = unary_union([banks, *(q for _, q, _ in built)])
    x0, y0, x1, y1 = bounds
    for i in houseplan.clusters(x, y, taken, (x0 - RIM, y0 - RIM, x1 + RIM, y1 + RIM)):
        jobs.append((called(x[i], y[i], bounds), i, None))
    global _one

    def _one(job):
        k, i, u = job
        points = np.c_[x[i], y[i]]
        if u:
            got = houseplan.house(points, z[i], ground, u)
            return [(k, got[0])] if got and got[1] > 0.4 else []
        whole = houseplan.house(points, z[i], ground) if k in joined else None
        (x0, y0), (x1, y1) = points.min(0), points.max(0)
        reach = math.hypot(x1 - x0, y1 - y0) / 2
        low = under.query_ball_point([(x0 + x1) / 2, (y0 + y1) / 2], reach)
        rows = houseplan.houses(points, z[i], ground, under.data[low])
        named = [(called(*points[j].T, bounds) if n else k, r)  # the largest keeps the whole's name
                 for n, (j, r) in enumerate(rows)]  # fmt: skip
        for n, (name, _) in enumerate(named):
            if name in turned:
                j, way = rows[n][0], math.radians(turned[name])
                u = (math.cos(way), math.sin(way))
                named[n] = name, houseplan.house(points[j], z[i][j], ground, u)[0]
        if whole:
            return [(k, whole[0]), *(e for e in named if e[0] in joined[k])]
        return named

    with multiprocessing.get_context("fork").Pool() as pool:
        got = pool.map(_one, jobs, chunksize=4)
    rows = {k: r for rows in got for k, r in rows if within(r, bounds)}
    return rows | {k: shed(*v, ground) for k, v in byhand.get("sheds", {}).items()}


def called(x, y, bounds):
    """The name of a roof that the map does not have: the middle of its points in the plan's box."""
    here = (x > bounds[0]) & (x < bounds[2]) & (y > bounds[1]) & (y < bounds[3])
    here = here if here.any() else ~here
    return f"s{x[here].mean():.0f}_{y[here].mean():.0f}"


def within(row, bounds):
    """Whether a house reaches into the plan's box: then it is the plan's, whole."""
    q = Polygon(row["body"][0][0])
    return q.intersection(box(*bounds)).area > 0.05 * q.area


def shed(x, y, wide, deep, way, eaves, rise, kind, ground):
    """The row of a small building measured on the aerial: the middle, the size and the direction
    (degrees) of its walls, the height of its eaves, how steep its roof is, its kind (roofs.py)."""
    a, b = math.cos(math.radians(way)), math.sin(math.radians(way))
    to = lambda s, t: [round(x + s * a - t * b, 2), round(y + s * b + t * a, 2)]  # noqa: E731
    low, w, d = round(float(ground(x, y)), 2), wide / 2, deep / 2
    half = {"ridge_x": d, "ridge_y": w, "hip": min(w, d), "flat": 0.0}[kind]
    return dict(low=low, at=to(-w, -d), turn=[round(a, 5), round(b, 5)],
                parts=[[0.0, wide, 0.0, deep, kind, eaves, rise]],
                body=[[[to(-w, -d), to(w, -d), to(w, d), to(-w, d)],
                       round(low + eaves + half * rise, 2)]])  # fmt: skip


def tones(rows, colour, road, bounds):
    """Each roof's colour from the aerial, in the light that gives a street the viewer's asphalt."""
    street = np.median(colour[cover.cells(road.buffer(-1), bounds)], 0)
    gain = np.array([0x5B, 0x5D, 0x61]) / np.maximum(street * 255, 1)
    for row in rows:
        q = Polygon(row["body"][0][0]).buffer(-0.6)
        q = q.intersection(box(*bounds))
        x0, y0, x1, y1 = q.bounds if not q.is_empty else (0, 0, 0, 0)
        small = (x0, y0, x1, y1) = [math.floor(x0), math.floor(y0), math.ceil(x1), math.ceil(y1)]
        i, j = (round((a - b) / cover.STEP) for a, b in ((x0, bounds[0]), (y0, bounds[1])))
        if q.is_empty or i < 0 or j < 0 or x1 > bounds[2] or y1 > bounds[3]:
            continue
        own = cover.cells(q, small)
        part = colour[j : j + own.shape[0], i : i + own.shape[1]][own]
        if len(part) > 8 and part.max() > 0:
            c = np.percentile(part, 60, 0) * 255 * gain
            c = np.clip((c + c.mean()) / 2, 38, 215).astype(int)  # haze and shade tint it
            row["tone"] = "#" + "".join(f"{v:02x}" for v in c)


def structures(ev, origin):
    """[(outline, use)] of USA Structures, where the evidence has it: what kind of house a roof is
    that OpenStreetMap does not have."""
    words = {"Single Family Dwelling": "house", "Multi - Family Dwelling": "homes",
             "Religious": "church", "Retail Trade": "retail"}  # fmt: skip
    out = []
    for path in ev.glob("*/structures.json"):
        for v in json.loads(path.read_text()).values():
            q = Polygon([(a - origin[0], b - origin[1]) for a, b in v["ring"]]).buffer(2)
            use = words.get(v["use"][1], "yes")  # two families in one house is no block of flats
            out.append((q, ("house" if q.area < 380 else "apartments") if use == "homes" else use))
    return out


def outlined(ev, origin, pts):
    """The classes of the scan's points, with a roof (6) where a whole pulse came back from between
    2.2 and 13 m over the ground inside an outline of USA Structures: the 2023 scan leaves most
    roofs of Montclair without their class. place.json asks for it with `outlines`."""
    x, y, z, cls = pts[:, 0] - origin[0], pts[:, 1] - origin[1], pts[:, 2], pts[:, 3].copy()
    soil = np.flatnonzero(cls == 2)
    near = cKDTree(np.c_[x[soil], y[soil]])
    free = np.flatnonzero((cls == 1) & (pts[:, 5] == 1))
    points = cKDTree(np.c_[x[free], y[free]])
    for path in ev.glob("*/structures.json"):
        for v in json.loads(path.read_text()).values():
            q = Polygon([(a - origin[0], b - origin[1]) for a, b in v["ring"]]).buffer(0.3)
            if not 30 < q.area < 3000:
                continue
            x0, y0, x1, y1 = q.bounds
            mid = (x0 + x1) / 2, (y0 + y1) / 2
            i = free[points.query_ball_point(mid, math.hypot(x1 - x0, y1 - y0) / 2)]
            i = i[shapely.contains_xy(q, x[i], y[i])]
            up = z[i] - np.median(z[soil[near.query(mid, 12)[1]]])
            cls[i[(up > 2.2) & (up < 13)]] = 6
    return cls


def rounded(geom, nd=2):
    """A polygon or several as [[outer, hole, ...], ...]."""
    if geom.is_empty:
        return []
    geoms = geom.geoms if hasattr(geom, "geoms") else [geom]
    return [[[[round(a, nd), round(b, nd)] for a, b in r.coords[:-1]]
             for r in (g.exterior, *g.interiors)]
            for g in geoms if g.geom_type == "Polygon" and g.area > 0.05]  # fmt: skip


def used(row, uses):
    """A house's row with the use that USA Structures gives it, where the map gives none."""
    if row.get("use", "yes") == "yes":
        c = Polygon(row["body"][0][0]).representative_point()
        row["use"] = next((u for r, u in uses if r.contains(c)), "yes")
    return row


def edged(bodies):
    return shapes.edge_strips([(b["id"], Polygon(b["body"][0][0]).buffer(0),
                                not b["id"].startswith("s")) for b in bodies])  # fmt: skip


def named(homes, old):
    """The rows by the names of `old`: a house whose middle has moved a little keeps its name."""
    form = lambda b: Polygon(b["body"][0][0]).buffer(0)  # noqa: E731
    news, names = {k: form(r) for k, r in homes.items() if k.startswith("s")}, {}
    for n, g in sorted(((k, form(b)) for k, b in old.items() if k.startswith("s")),
                       key=lambda e: -e[1].area):  # fmt: skip
        best = max(news, key=lambda k: news[k].intersection(g).area)
        if best not in names and news[best].intersection(g).area > 0.6 * g.area:
            names[best] = n
    out = {names.get(k, k): r for k, r in homes.items() if k in names or k not in names.values()}
    for k in names.values():  # who had this name by its middle, and is another house
        if k in homes and k not in names:
            c = news[k].centroid
            out[f"s{c.x:.0f}_{c.y:.0f}"] = homes[k]
    return out


def renew(out, homes, ev, origin, road, bounds, joined, gone, sheds):
    """Only the houses that the map does not have, anew in the plan `out`: a row stays as it is
    unless a third of its outline has changed, and always where a module or a look stands on it
    (`joined`). `gone`: the buildings that somebody saw to be none. `sheds`: the outlines set by
    hand, whose rows are always as place.json has them."""
    plan, uses = json.loads(out.read_text()), structures(ev, origin)
    old = {b["id"]: b for b in plan["buildings"] if b["id"] not in gone}
    homes = named(homes, old)

    def same(k):
        a, b = (Polygon(q["body"][0][0]).buffer(0) for q in (old[k], homes[k]))
        return a.symmetric_difference(b).area < 0.3 * a.area

    stays = {k for k in homes if k in old and k not in sheds and (k in joined or same(k))}
    fresh = [used(dict(id=k) | homes[k], uses) for k in homes if k[0] == "s" and k not in stays]
    tones(fresh, cover.aerial(ev, origin, bounds), road, bounds)
    rows = {b["id"]: b for b in fresh}
    kept = [
        rows.pop(k, b) for k, b in old.items() if not k.startswith("s") or k in homes or k in joined
    ]
    every = [*kept, *rows.values()]
    edges = edged(every)
    plan["buildings"] = [b for b in every if b["id"] not in edges]
    out.write_text(json.dumps(plan, separators=(",", ":")))
    now = {b["id"] for b in plan["buildings"]}
    changed = sorted(b["id"] for b in fresh if b["id"] in old and b != old[b["id"]])
    print(
        "changed", changed, "new", sorted(now - set(old)), "gone", sorted(set(old) - now), sep="\n"
    )


def main(folder, evidence, only=""):
    where, out = read_place(folder), Path(folder) / "plan.json"
    ev, origin, bounds = Path(evidence), where["origin"], where["box"]
    frame, joined, gone = box(*bounds), where.get("joined", {}), where.get("gone", {})
    ways, rels, nodes = read_osm(ev / "osm", origin)
    pts = np.load(ev / "lid" / "lidar.npz")["pts"]
    x, y, z, cls = pts[:, 0] - origin[0], pts[:, 1] - origin[1], pts[:, 2], pts[:, 3]
    if where.get("outlines"):
        cls = outlined(ev, origin, pts)
    every = cKDTree(np.c_[x, y])

    def z_at(px, py, r=1.4):
        i = every.query_ball_point((px, py), r)
        return float(np.percentile(z[i], 25)) if len(i) > 2 else None

    built = areas(ways, rels, lambda t: t.get("building", "no") not in ("no", "roof")
                  and t.get("location") != "underground")  # fmt: skip
    built = [(k, g, t) for k, q, t in built for g in getattr(q, "geoms", [q])
             if g.area > 25 and frame.contains(g.centroid) and k not in gone]  # fmt: skip
    built.sort(key=lambda b: -b[1].area)
    known = [q for _, q, _ in built]
    houses = unary_union(known)
    deck = decks(ways, z_at, frame)
    banks = unary_union([d[0] for d in deck.values()])
    soil = (cls == 2) & ~shapely.contains_xy(unary_union([banks, houses]).buffer(2.0), x, y)
    net = grid_of(x[soil], y[soil], z[soil], bounds, 5, "median", 1.1)
    ground = Heights(net, bounds[0], bounds[1], 5)

    roofs = cls == 6 if (cls == 6).any() else ~np.isin(cls, (2, 7, 9, 18))
    rx, ry, rz = x[roofs], y[roofs], z[roofs]
    look = cKDTree(np.c_[rx, ry])
    homes = {}
    if (cls == 6).any():  # houses with sloping roofs, and those that the map has not
        eaves = np.flatnonzero(~np.isin(cls, (7, 18)))
        eaves = eaves[z[eaves] < ground(x[eaves], y[eaves]) + 2.6]
        under = cKDTree(np.c_[x[eaves], y[eaves]])
        homes = roofed(built, rx, ry, rz, look, ground, banks, bounds, under, where)
        homes = {k: r for k, r in homes.items() if k not in gone}
        found = [Polygon(r["body"][0][0]).buffer(0) for r in homes.values()]
        kept = [q for k, q, _ in built if k not in homes]
        houses = unary_union(kept + found)

    road, strips = streets(ways)
    road = road.intersection(frame).difference(houses.buffer(0.4))
    if only == "--houses":
        renew(out, homes, ev, origin, road, bounds, joined, gone, where.get("sheds", {}))
        return
    bars, places = crossings(ways, road)
    white, yellow = lines(strips, places, road)
    white = unary_union([white, *bars]).intersection(road)

    def union(want, pad=0.0):
        got = [q for _, q, t in areas(ways, rels, want)]
        return unary_union(got).buffer(pad) if got else Polygon()

    paths = unary_union([
        LineString(p).buffer(1.9 if t["highway"] == "pedestrian" else 1.25, cap_style="flat")
        for p, t in ways.values() if t.get("highway") in ("footway", "path", "pedestrian")
        and t.get("footway") not in ("sidewalk", "crossing") and len(p) > 1
        and p[0] != p[-1] and t.get("tunnel") != "yes"])  # fmt: skip
    plaza = union(lambda t: t.get("highway") == "pedestrian" or t.get("place") == "square"
                  and t.get("leisure") != "park")  # fmt: skip
    walks = unary_union([LineString(p).buffer(3.0) for p, t in ways.values()
                         if t.get("footway") == "sidewalk" and len(p) > 1])  # fmt: skip
    lawn = union(lambda t: t.get("landuse") in ("grass", "recreation_ground", "brownfield",
                                                "greenfield", "construction", "village_green")
                 or t.get("leisure") in ("park", "garden", "pitch")
                 or t.get("natural") in ("grassland", "scrub", "wood"))  # fmt: skip
    lots = union(lambda t: t.get("amenity") == "parking" and t.get("parking") != "multi-storey"
                 and "building" not in t)  # fmt: skip
    alleys = unary_union([LineString(p).buffer(2.8) for p, t in ways.values()
                          if t.get("highway") == "service" and len(p) > 1])  # fmt: skip
    free = frame.difference(unary_union([houses, road]))
    pave = unary_union([walks, road.buffer(3.4), plaza]).intersection(free)
    lawn = (
        lawn.difference(unary_union([paths, lots, alleys, plaza]))
        .difference(walks.difference(union(lambda t: t.get("leisure") == "park")))
        .intersection(free)
    )
    lawn = lawn.difference(road.buffer(2.6)).buffer(-0.4).buffer(0.4)
    pave = unary_union([pave, paths.intersection(free)]).difference(lawn)
    yard = free.difference(unary_union([pave, lawn]))
    if len(list(ev.glob("*/ortho2020.json"))) and pts.shape[1] > 7:
        soil = cls == 2
        bright = cover.brightness(x[soil], y[soil], pts[soil, 7], bounds, pts[soil, 5])
        hard = cover.cells(unary_union([road, lots]).buffer(-0.7), bounds)
        soft = cover.cells(lawn.buffer(-1.5), bounds)
        score = cover.paved(cover.aerial(ev, origin, bounds), bright, hard, soft)
        rest = cover.cells(yard.difference(lots), bounds)
        hard = cover.shapes_of(cover.drives(score, ~rest), bounds).intersection(yard)
        # a drive or a court joins the street; what lies loose behind a house is a shaded lawn
        way = unary_union([road, pave, lots]).buffer(1.5)
        hard = unary_union([g for g in getattr(hard, "geoms", [hard]) if g.intersects(way)])
        # open water is as dark in the scan as asphalt
        brook = unary_union([LineString(p).buffer(6) for p, t in ways.values() if len(p) > 1
                             and t.get("waterway") and "tunnel" not in t])  # fmt: skip
        hard = hard.difference(brook)
        green = yard.difference(unary_union([hard, lots])).buffer(-0.3).buffer(0.3)
        lawn = unary_union([lawn, green])
        yard = yard.difference(green)
        fine = cover.brightness(x[soil], y[soil], pts[soil, 7], bounds, pts[soil, 5], verges.CELL)
        verge, walk, reach = verges.walks(road, verges.sampler(fine, bounds), frame)
        verge = verge.union(pave.intersection(reach).difference(walk)).intersection(free)
        verge = verge.difference(unary_union([paths, plaza, alleys, lots]))
        walk = walk.intersection(free).difference(verge)
        pave = unary_union([pave.difference(verge), walk])
        lawn = unary_union([lawn.difference(walk), verge])
        yard = yard.difference(unary_union([verge, walk]))
    lot = lots.intersection(yard).buffer(-0.05).buffer(0.05)
    read = (Path(folder) / "stalls.json").exists()  # a place that has read its rows needs no guess
    marks = Polygon() if read else unary_union(stalls(ways, lot))
    yard = yard.difference(lot)

    bodies = []
    taken = Polygon()
    uses = structures(ev, origin)
    names = dict(name="name", use="building", floors="building:levels", height="height")
    for k, q, t in [*((k, None, {}) for k in homes if k not in {b[0] for b in built}), *built]:
        tags = {a: t[b] for a, b in names.items() if b in t}
        if k in homes:
            bodies.append(used(dict(id=k) | homes[k] | tags, uses))
            continue
        q = q.difference(taken.buffer(0.02)) if taken.intersects(q) else q
        q = max(q.geoms, key=lambda e: e.area) if hasattr(q, "geoms") else q
        if q.is_empty or q.area < 25:
            continue
        taken = unary_union([taken, q])
        q = Polygon(q.simplify(0.25).exterior)
        c = q.centroid
        low = float(ground(c.x, c.y))
        x0, y0, x1, y1 = q.bounds
        i = np.array(look.query_ball_point([(x0 + x1) / 2, (y0 + y1) / 2],
                                           math.hypot(x1 - x0, y1 - y0) / 2), int)  # fmt: skip
        i = i[shapely.contains_xy(q.buffer(-0.3), rx[i], ry[i])] if len(i) else i
        body = volumes(shapely.geometry.polygon.orient(q), rx[i], ry[i], rz[i], low)
        row = dict(id=k, low=round(low, 2), body=[
            [[[round(a, 2), round(b, 2)] for a, b in r], h] for r, h in body])  # fmt: skip
        if not body:
            r = shapely.geometry.polygon.orient(q).exterior.coords[:-1]
            row["body"] = [[[[round(a, 2), round(b, 2)] for a, b in r], None]]
        bodies.append(row | tags)

    if list(ev.glob("*/ortho2020.json")):
        tones(bodies, cover.aerial(ev, origin, bounds), road, bounds)
    floor = lighter(dict(road=road, pave=pave, lawn=lawn, lot=lot, yard=yard))
    edges = edged(bodies)
    plan = dict(
        origin=origin, box=bounds, step=10,
        ground=[[round(float(v), 2) for v in ground(np.arange(bounds[0], bounds[2] + 1, 10), yy)]
                for yy in range(bounds[1], bounds[3] + 1, 10)],
        **{k: rounded(q) for k, q in floor.items()},
        white=rounded(white), yellow=rounded(yellow), stall=rounded(marks),
        decks={k: dict(area=rounded(q), z=[[round(float(v), 2) for v in p] for p in s
                                           if frame.buffer(20).contains(Point(p[0], p[1]))])
               for k, (q, s) in deck.items()},
        rails=[[[round(a, 2), round(b, 2)] for a, b in g.coords]
               for p, t in ways.values() if t.get("railway") == "rail" and len(p) > 1
               for g in [LineString(p).intersection(frame)] if g.geom_type == "LineString"
               and not g.is_empty],
        buildings=[b for b in bodies if b["id"] not in edges],
        kinds=TREES,
        trees=beside(
            trees(x, y, z, pts[:, 5], ground,
                  unary_union([houses.buffer(1.0), banks.buffer(3), road.buffer(-5)]), bounds),
            road),
        signals=[[round(p[0], 2), round(p[1], 2)] for p, t in nodes
                 if t.get("highway") == "traffic_signals" and frame.contains(Point(p))],
    )  # fmt: skip
    out.write_text(json.dumps(plan, separators=(",", ":")))
    print({k: (len(v) if hasattr(v, "__len__") else v) for k, v in plan.items()},
          out.stat().st_size)  # fmt: skip


if __name__ == "__main__":
    main(*sys.argv[1:4])
