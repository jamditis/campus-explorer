"""The levels of a town's streets, which the plan's net of heights is too coarse for: a net of ten
metres carries the bank behind a wall into the roadway, and a hill stands where there is none.

    python tools/town/grades.py PLACE_DIR FOLDER

reads the scan's bare ground (FOLDER/lid/lidar.npz, tools/evidence/fetch.py) on the paving along
the lines of PLACE_DIR/streets.json and writes PLACE_DIR/grades.json: every four metres the level of
the walks at five places across the street. `Grades` brings them into the plan's heights
(`Plan.z`, build.py). Needs numpy and shapely, to make them new scipy too."""

import importlib
import json
import math
import sys
from pathlib import Path

import blas  # noqa: F401, before numpy
import numpy as np
import shapely
from shapely.geometry import LineString

STEP = 4.0  # metres between two sections
ACROSS = (-8.5, -4.0, 0.0, 4.0, 8.5)  # a section's places: walks, the lanes' outer halves, middle
REACH = 1.6  # metres round a place whose points count
STIFF = 15.0  # how much more a bend of the grade weighs than a miss of the scan: bends over 10 m
MISS = 0.2  # metres: a place of the scan that is further off counts little
LEAN = 0.05  # the steepest a street or its walk lies across; what is more is a bank or a wall
WIDE, FADE = 12.0, 5.0  # metres: of a street's line paving is the street's; past it the net's again
CELL = 2.5  # metres of the net that carries the difference
BY = 1.5 * CELL  # metres past the paving that go with it, so that its edge has nothing of the net's
TILE = 40.0  # metres: small pieces of paving are found quickly


def smooth(z, tough=STIFF):
    """A street's levels without the scan's noise, and over what the scan does not know (nan: a
    bridge, a parked car): the smoothest line near them, for which a far miss counts little."""
    n, have = len(z), ~np.isnan(z)
    if have.sum() < 3:
        return None
    bend = np.zeros((max(n - 2, 0), n))
    for k in range(n - 2):
        bend[k, k : k + 3] = 1, -2, 1
    w = have.astype(float)
    z = np.where(have, z, 0.0)
    for _ in range(12):
        line = np.linalg.solve(np.diag(w) + tough * bend.T @ bend + 1e-9 * np.eye(n), w * z)
        w = have / (1 + ((z - line) / MISS) ** 2)
    return line


def section(line, s):
    """The point of a street's line at `s` and its way there."""
    a, b = line.interpolate(max(s - 1, 0)), line.interpolate(min(s + 1, line.length))
    d = math.dist((a.x, a.y), (b.x, b.y))
    c = line.interpolate(s)
    return (c.x, c.y), ((b.x - a.x) / d, (b.y - a.y) / d)


def measure(line, level):
    """[[x, y, five levels]] along a street; `level(x, y)`: the scan's there, nan where it has
    none. None for a street that the scan does not know."""
    n = max(2, round(line.length / STEP) + 1)
    at = [section(line, line.length * k / (n - 1)) for k in range(n)]
    got = np.array([[level(x - u[1] * v, y + u[0] * v) for v in ACROSS] for (x, y), u in at])
    known = ~np.isnan(got[:, 1:4]).all(axis=1)
    mid = np.full(n, np.nan)
    mid[known] = np.nanmedian(got[known, 1:4], axis=1)
    mid = smooth(mid)
    if mid is None:
        return None
    out = np.repeat(mid[:, None], 5, axis=1)
    for k, by in ((1, 2), (3, 2), (0, 1), (4, 3)):  # each from its neighbor on the middle's side
        most = LEAN * abs(ACROSS[k] - ACROSS[by])
        lean = got[:, k] - out[:, by]
        lean[abs(lean) > most + 0.05] = np.nan
        lean = smooth(lean)
        out[:, k] = out[:, by] + (0 if lean is None else np.clip(lean, -most, most))
    return [[*(round(float(c), 1) for c in at[k][0]), *(round(float(z), 2) for z in out[k])]
            for k in range(n)]  # fmt: skip


class Grades:
    """z(x, y, net): the level at a place, the street's on its paving and the net's away from it."""

    def __init__(self, rows, paved, net, bounds):
        x0, y0, x1, y1 = bounds
        self.x0, self.y0 = x0, y0
        nx, ny = (math.ceil(round(v / CELL, 6)) + 1 for v in (x1 - x0, y1 - y0))
        self.off = np.zeros((ny, nx))
        gx, gy = np.meshgrid(x0 + CELL * np.arange(nx), y0 + CELL * np.arange(ny))
        top, all_ = np.zeros((ny, nx)), np.zeros((ny, nx))
        far = np.full((ny, nx), np.inf)
        reach = WIDE + FADE
        for row in rows:
            row = [(x, y, *np.polyfit(ACROSS, z, 2)) for x, y, *z in row]  # no crease along it
            for a, b in zip(row, row[1:], strict=False):
                lo = [max(0, math.floor((min(a[k], b[k]) - reach - o) / CELL))
                      for k, o in enumerate((x0, y0))]  # fmt: skip
                hi = [math.ceil((max(a[k], b[k]) + reach - o) / CELL) + 1
                      for k, o in enumerate((x0, y0))]  # fmt: skip
                cut = np.s_[lo[1] : max(hi[1], 0), lo[0] : max(hi[0], 0)]
                px, py = gx[cut] - a[0], gy[cut] - a[1]
                if not px.size:
                    continue
                ux, uy = b[0] - a[0], b[1] - a[1]
                long = math.hypot(ux, uy) or 1.0
                t = np.clip((px * ux + py * uy) / long**2, 0, 1)
                v = (py * ux - px * uy) / long
                d = np.hypot(px - t * ux, py - t * uy)
                v = np.clip(v, ACROSS[0], ACROSS[-1])
                za, zb = np.polyval(a[2:], v), np.polyval(b[2:], v)
                w = np.maximum(1 - d / reach, 0) ** 3  # the nearest street says the most
                top[cut] += w * (za + (zb - za) * t)
                all_[cut] += w
                far[cut] = np.minimum(far[cut], d)
        near = all_ > 0
        if not near.any():
            return
        tiles = [shapely.clip_by_rect(paved, x, y, x + TILE, y + TILE)
                 for x in np.arange(x0, x1, TILE) for y in np.arange(y0, y1, TILE)]  # fmt: skip
        spots, parts = shapely.points(gx[near], gy[near]), shapely.STRtree(shapely.get_parts(tiles))
        who, which = parts.query_nearest(spots, max_distance=BY + FADE, all_matches=False)
        away = np.full(len(spots), np.inf)
        away[who] = shapely.distance(spots[who], parts.geometries[which])
        on = np.clip(1 - np.maximum(away - BY, far[near] - WIDE) / FADE, 0, 1)
        z = np.array([net(x, y) for x, y in zip(gx[near], gy[near], strict=True)])
        self.off[near] = on * on * (3 - 2 * on) * (top[near] / all_[near] - z)

    def __call__(self, x, y, z):
        u, v = (x - self.x0) / CELL, (y - self.y0) / CELL
        ny, nx = self.off.shape
        u, v = min(max(u, 0), nx - 1.001), min(max(v, 0), ny - 1.001)
        i, j = int(u), int(v)
        a, b, g = u - i, v - j, self.off
        low = g[j, i] * (1 - a) + g[j, i + 1] * a
        return z + float(low * (1 - b) + (g[j + 1, i] * (1 - a) + g[j + 1, i + 1] * a) * b)


def main(folder, evidence):
    import build
    from scipy.spatial import cKDTree

    folder = Path(folder)
    d, streets = (json.loads((folder / f"{k}.json").read_text()) for k in ("plan", "streets"))
    pts = np.load(Path(evidence) / "lid" / "lidar.npz")["pts"]
    pts = pts[pts[:, 3] == 2][:, :3].astype(float)
    pts[:, :2] -= d["origin"]
    sys.path.insert(0, str(folder))
    p = build.Plan(d, importlib.import_module("own"))
    road = shapely.unary_union([p.shape(k) for k in ("road", "white", "yellow")])
    walk = p.shape("pave").difference(road)
    for g in (road, walk):
        shapely.prepare(g)
    low = shapely.contains_xy(road, pts[:, 0], pts[:, 1])
    pts[low, 2] += build.KERB
    pts = pts[low | shapely.contains_xy(walk, pts[:, 0], pts[:, 1])]
    tree = cKDTree(pts[:, :2])

    def level(x, y):
        i = tree.query_ball_point((x, y), REACH)
        return float(np.median(pts[i, 2])) if len(i) > 3 else np.nan

    rows = [measure(LineString(s["line"]), level) for s in streets["streets"]]
    rows = [r for r in rows if r]
    about = "x, y and five levels across the street (tools/town/grades.py), from the USGS 3DEP scan"
    text = json.dumps({"about": about, "streets": rows}, separators=(",", ":"))
    text = text.replace("[[[", "[\n[[").replace("]],[[", "]],\n[[")
    (folder / "grades.json").write_text(text + "\n")
    print(len(rows), "streets,", sum(map(len, rows)), "sections")


if __name__ == "__main__":
    main(*sys.argv[1:3])
