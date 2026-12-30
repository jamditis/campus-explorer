"""Houses of a plan from the scan: which roofs stand where, their parts, chimneys and dormers.
Needs numpy, scipy and shapely; the fit itself is roofs.py."""

import math

import numpy as np
import shapely
from roofs import CELL, parts_of, surface, top_of
from scipy.ndimage import (
    binary_closing,
    binary_dilation,
    distance_transform_edt,
    find_objects,
    generic_filter,
    label,
)
from shapely.affinity import affine_transform
from shapely.geometry import MultiPoint, Polygon, box
from shapely.ops import unary_union

LOWEST = 1.8  # metres: an eave lower than this is no roof of a house
FINE, APART = 0.4, 25.0  # the cells in which a gap is looked for; the least roof of a neighbour, m2
PIECE = 18.0  # square metres: a loose piece of a cluster this large is a building of its own


def clusters(x, y, taken, bounds):
    """Points of each roof that no known outline holds: arrays of their numbers."""
    free = np.flatnonzero(~shapely.contains_xy(taken.buffer(0.8), x, y))
    i = np.floor((x[free] - bounds[0]) / CELL).astype(int)
    j = np.floor((y[free] - bounds[1]) / CELL).astype(int)
    size = [math.ceil((bounds[k + 2] - bounds[k]) / CELL) + 1 for k in (1, 0)]
    keep = (i >= 0) & (j >= 0) & (i < size[1]) & (j < size[0])
    free, i, j = free[keep], i[keep], j[keep]
    full = np.zeros(size, bool)
    full[j, i] = True
    names, _ = label(binary_closing(full, np.ones((3, 3))) | full)
    who = names[j, i]
    order = np.argsort(who, kind="stable")
    ends = np.flatnonzero(np.diff(who[order])) + 1
    return [free[g] for g in np.split(order, ends) if len(g) > 60]


def apart(points, under):
    """The points of each of several houses side by side whose eaves almost touch: between two of
    them the scan sees the ground or a wall, `under` the eaves. Arrays of their numbers."""
    corner = points.min(0) - 2 * FINE
    cell = lambda p: np.floor((p - corner) / FINE).astype(int)  # noqa: E731
    size = cell(points.max(0)) + 3
    full, low = np.zeros(size, bool), np.zeros(size, bool)
    full[tuple(cell(points).T)] = True
    full = binary_closing(full, np.ones((5, 5)))
    i = cell(under)
    i = i[((i >= 0) & (i < size)).all(1)]
    low[tuple(i.T)] = True
    names, n = label(full & ~binary_dilation(low, np.ones((3, 3))))
    areas = np.bincount(names.ravel(), minlength=n + 1) * FINE * FINE
    big = [k for k in range(1, n + 1) if areas[k] >= APART]
    if len(big) < 2:
        return [np.arange(len(points))]
    bare = ~np.isin(names, big)
    where = distance_transform_edt(bare, return_distances=False, return_indices=True)
    who = names[tuple(where)][tuple(cell(points).T)]
    return [np.flatnonzero(who == k) for k in big]


def houses(points, z, ground, under):
    """[(numbers of its points, row)] of the houses of one cluster of roofs, the largest first."""
    out = []
    for i in apart(points, under):
        got = house(points[i], z[i], ground) if len(i) > 60 else None
        if not got:
            continue
        loose = pieces(got[0])
        if len(loose) > 1:
            far = np.array([shapely.distance(q, shapely.points(points[i])) for q in loose])
            for k in range(len(loose)):
                j = i[far.argmin(0) == k]
                part = house(points[j], z[j], ground) if len(j) > 60 else None
                out += [(j, part[0])] if part else []
        else:
            out.append((i, got[0]))
    return sorted(out, key=lambda e: -Polygon(e[1]["body"][0][0]).area)


def pieces(row):
    """The outlines of a house's parts where they stand apart from one another."""
    (x, y), (a, b) = row["at"], row["turn"]
    rects = [box(p[0], p[2], p[1], p[3]).buffer(0.3, join_style="mitre") for p in row["parts"]]
    whole = unary_union(rects).buffer(-0.62, join_style="mitre")
    whole = [g for g in getattr(whole, "geoms", [whole]) if g.area >= PIECE]
    return [affine_transform(g, [a, -b, b, a, x, y]) for g in whole]


def turned(points, u):
    v = (-u[1], u[0])
    return points[:, 0] * u[0] + points[:, 1] * u[1], points[:, 0] * v[0] + points[:, 1] * v[1]


def heading(points):
    """The direction of a roof's edges: of the smallest rectangle round it."""
    r = list(MultiPoint(points).minimum_rotated_rectangle.exterior.coords)
    a, b = max(zip(r, r[1:], strict=False), key=lambda e: math.dist(*e))
    d = math.dist(a, b)
    return ((b[0] - a[0]) / d, (b[1] - a[1]) / d)


def grid(s, t, z, pick):
    """Heights by cell, a bare cell inside the roof filled from its neighbours."""
    i, j = np.floor(s / CELL).astype(int), np.floor(t / CELL).astype(int)
    g = np.full((j.max() + 1, i.max() + 1), np.nan)
    key = j * g.shape[1] + i
    order = np.lexsort((z, key))
    key, zz = key[order], z[order]
    first = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    last = np.r_[first[1:], len(key)]
    g.flat[key[first]] = zz[last - 1 if pick == "top" else (first + last) // 2]
    if pick == "top":
        return g

    def middle(w):
        if not math.isnan(w[4]):
            return w[4]
        w = w[~np.isnan(w)]
        return np.median(w) if len(w) > 4 else math.nan

    return generic_filter(g, middle, 3, mode="constant", cval=math.nan)


def model(z, parts):
    """The heights of all parts together, NaN outside them."""
    g = np.full(z.shape, np.nan)
    for p in parts:
        cut = g[p["j0"] : p["j1"], p["i0"] : p["i1"]]
        np.fmax(cut, surface(p), out=cut)
    return g


def extras(top, parts):
    """Chimneys [x, y, top] and dormers [x0, x1, y0, y1, side, top] that stand out of the roof."""
    over = np.nan_to_num(top - model(top, parts), nan=0.0)
    names, n = label(over > 0.55)
    chimneys, dormers = [], []
    for k, (sj, si) in enumerate(find_objects(names), 1):
        cells = names[sj, si] == k
        w, h, high = si.stop - si.start, sj.stop - sj.start, float(top[sj, si][cells].max())
        if cells.sum() <= 7 and max(w, h) <= 4 and over[sj, si][cells].max() > 0.9:
            chimneys.append([(si.start + w / 2) * CELL, (sj.start + h / 2) * CELL, high])
            continue
        p = next((p for p in parts if p["i0"] <= si.start + w / 2 <= p["i1"]
                  and p["j0"] <= sj.start + h / 2 <= p["j1"]), None)  # fmt: skip
        if not p or p["kind"] == "flat" or not 3 <= min(w, h) or max(w, h) > 14:
            continue
        if cells.sum() < 0.6 * w * h:
            continue
        room = {"s": sj.start - p["j0"], "n": p["j1"] - sj.stop,
                "w": si.start - p["i0"], "e": p["i1"] - si.stop}  # fmt: skip
        rises = {"ridge_x": "sn", "ridge_y": "ew", "hip": "senw", "shed_n": "s", "shed_s": "n",
                 "shed_e": "w", "shed_w": "e"}[p["kind"]]  # fmt: skip
        side = min(rises, key=lambda s, room=room: room[s])
        dormers.append([si.start * CELL, si.stop * CELL, sj.start * CELL, sj.stop * CELL, side,
                        float(np.percentile(top[sj, si][cells], 85))])  # fmt: skip
    return chimneys, dormers


def house(points, z, ground, u=None):
    """The row of one house, or None: `at`, `turn`, `low`, `parts`, `chimneys`, `dormers`, `body`
    and `pitched`, the share of its roof that slopes."""
    u = u or heading(points)
    s, t = turned(points, u)
    s0, t0 = float(s.min()), float(t.min())
    at = (s0 * u[0] - t0 * u[1], s0 * u[1] + t0 * u[0])
    mid = points.mean(0)
    low = float(ground(*mid))
    s, t, h = s - s0, t - t0, z - low
    parts = [p for p in parts_of(grid(s, t, h, "mid")) if p["low"] > LOWEST]
    size = [(p["i1"] - p["i0"]) * (p["j1"] - p["j0"]) * CELL * CELL for p in parts]
    if not parts or sum(size) < 14:
        return None
    chimneys, dormers = extras(grid(s, t, h, "top"), parts)
    rects = [box(p["i0"] * CELL, p["j0"] * CELL, p["i1"] * CELL, p["j1"] * CELL) for p in parts]
    whole = unary_union([r.buffer(0.3, join_style="mitre") for r in rects])
    whole = whole.buffer(-0.62, join_style="mitre")
    whole = max(getattr(whole, "geoms", [whole]), key=lambda g: g.area)
    if whole.is_empty:
        return None
    r2 = lambda *v: [round(float(c), 2) for c in v]  # noqa: E731
    line = shapely.geometry.polygon.orient(Polygon(whole.exterior)).exterior.coords
    ring = [r2(at[0] + a * u[0] - b * u[1], at[1] + a * u[1] + b * u[0]) for a, b in line]
    row = dict(
        low=round(low, 2), at=r2(*at), turn=[round(float(c), 5) for c in u],
        parts=[[*r2(*r.bounds[::2], *r.bounds[1::2]), p["kind"], *r2(p["low"], p["rise"])]
               for r, p in zip(rects, parts, strict=True)],
        body=[[ring[:-1], round(low + max(map(top_of, parts)), 2)]],
    )  # fmt: skip
    if chimneys:
        row["chimneys"] = [r2(*c) for c in chimneys]
    if dormers:
        row["dormers"] = [[*r2(*d[:4]), d[4], round(d[5], 2)] for d in dormers]
    slope = sum(a for a, p in zip(size, parts, strict=True) if p["kind"] != "flat")
    return row, slope / sum(size)
