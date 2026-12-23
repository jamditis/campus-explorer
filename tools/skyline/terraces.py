"""Setbacks from the city's 2017 LiDAR, for buildings the map has as one plain block.

    python3 tools/skyline/terraces.py DATA_DIR

Reads the public point cloud NY_NewYorkCity (USGS, public domain; EPT) at about 3 m, grids the
points over each plain building of fetch.py's data that stood in 2017, and cuts it into the steps
its roof has. Writes DATA_DIR/terraces.json: by building, [[height over the ground, ring], ...]
from the lowest step up. The points stay in DATA_DIR/ept (cloud.py). New Jersey's roofs: roofs.py.
Needs laspy with lazrs, numpy, pyproj and shapely.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import prisms
from cloud import Cloud, over

DEEPEST = 6  # octree level: one point every 3 m
CELL = 3.0  # metres
FLOWN = 2016  # a building finished later is not in the cloud, or not whole
LOWEST = 45.0  # metres: lower buildings keep their plain block
STEP = 6.0  # metres: a lower step than this does not show 20 km away
SHARE = 0.10  # of the outline: a smaller step is left out
LEAST = 4.0  # metres between one level and the next; a closer one is the same roof
WHOLE, WHOLE_THIN = 0.85, 0.6  # the share of the outline from which the lowest level is all of it
BESIDE = -1, 0, 1


def steps(z: np.ndarray, step=STEP, share=SHARE) -> list[tuple[float, np.ndarray]]:
    """Cut a grid of heights over the ground (nan outside the building) into nested levels:
    [(height, cells that reach it), ...] from the lowest up. A flat roof gives one level."""
    region = np.isfinite(z)
    total = region.sum()
    levels = []
    while True:
        low = float(np.percentile(z[region], 10))
        above = region & (np.nan_to_num(z, nan=-1.0) > low + step)
        if above.sum() < max(share * total, 4):
            levels.append((float(np.percentile(z[region], 60)), region))
            return levels
        if low > step:
            levels.append((low, region))
        region = above


def outline(mask: np.ndarray, x, y, cell=CELL) -> list | None:
    """The ring round the largest block of cells; x and y are the grid's cell edges. A block that
    fills most of its rectangle is that rectangle."""
    import shapely

    cells = [shapely.box(x[i], y[j], x[i + 1], y[j + 1]) for j, i in np.argwhere(mask)]
    shape = shapely.union_all(cells)
    big = max(getattr(shape, "geoms", [shape]), key=lambda g: g.area)
    if big.area < 0.5 * shape.area:
        return None
    if big.area > 0.82 * big.envelope.area:
        big = big.envelope
    return prisms.tidy(list(big.exterior.coords), 1.2 * cell)


def filled(z: np.ndarray, inside: np.ndarray) -> np.ndarray:
    """The grid with its empty cells inside the building filled from the cells beside them: with
    the middle one of their heights, so a wall stays a wall."""
    z = z.copy()
    while True:
        edge = np.pad(z, 1, constant_values=np.nan)
        rows, cols = z.shape
        near = [edge[1 + j : 1 + j + rows, 1 + i : 1 + i + cols] for j in BESIDE for i in BESIDE]
        near = np.sort(np.stack(near), axis=0)  # nan comes last
        many = np.isfinite(near).sum(axis=0)
        new = inside & ~np.isfinite(z) & (many > 0)
        if not new.any():
            return z
        z[new] = np.take_along_axis(near, np.maximum(many - 1, 0)[None] // 2, axis=0)[0][new]


def cut(t: dict, points: np.ndarray, ground: float, cell=CELL, thin=False) -> list | None:
    """The levels of one building from the points over it (x, y, height over the sea), on a grid
    of `cell` metres. `thin`: a cloud with hardly a point for each cell; its gaps are filled, and
    what covers most of the outline is as large as the outline."""
    ring = t["parts"][0]["ring"]
    u, along, left = prisms.box(ring)
    s, r = points[:, 0] * u[0] + points[:, 1] * u[1], points[:, 1] * u[0] - points[:, 0] * u[1]
    nx, ny = (max(2, round((b - a) / cell)) for a, b in (along, left))
    x, y = np.linspace(*along, nx + 1), np.linspace(*left, ny + 1)
    i, j = np.searchsorted(x, s) - 1, np.searchsorted(y, r) - 1
    ok = (i >= 0) & (i < nx) & (j >= 0) & (j < ny)
    z = np.full((ny, nx), -np.inf)
    np.maximum.at(z, (j[ok], i[ok]), points[ok, 2] - ground)
    inside = _within(ring, u, (x[1:] + x[:-1]) / 2, (y[1:] + y[:-1]) / 2)
    z[~inside | ~np.isfinite(z) | (z > t["height"] * 1.3 + 20)] = np.nan
    if np.isfinite(z).sum() < 0.6 * inside.sum() or np.isfinite(z).sum() < 9:
        return None
    if thin:
        z = filled(z, inside)
    levels = steps(z)
    top = levels[-1][0]
    if not 0.75 < top / t["height"] < 1.25:  # another building stood here, or none
        return None
    out = []
    for k, (height, mask) in enumerate(levels):
        most = k == 0 and mask.sum() > (WHOLE_THIN if thin else WHOLE) * inside.sum()
        shape = ring if most else outline(mask, x, y, cell)
        if shape is None:
            return None
        if shape is not ring:
            shape = [(p[0] * u[0] - p[1] * u[1], p[0] * u[1] + p[1] * u[0]) for p in shape]
        out.append([round(height, 1), [[round(v, 1) for v in p] for p in shape]])
    return to_top(out, round(t["height"], 1))


def to_top(levels: list, height: float) -> list:
    """The levels with the last one at the tower's height, and no two of them the same roof."""
    while len(levels) > 1 and height - levels[-2][0] < LEAST:
        levels = levels[:-1]
    return [*levels[:-1], [height, levels[-1][1]]]


def _within(ring, u, x, y) -> np.ndarray:
    """Which cell centres of the turned grid lie inside the ring."""
    px = np.array([p[0] * u[0] + p[1] * u[1] for p in ring])
    py = np.array([p[1] * u[0] - p[0] * u[1] for p in ring])
    gx, gy = np.meshgrid(x, y)
    inside = np.zeros(gx.shape, bool)
    for k in range(len(ring)):
        x0, y0, x1, y1 = px[k - 1], py[k - 1], px[k], py[k]
        crosses = (y0 > gy) != (y1 > gy)
        with np.errstate(divide="ignore", invalid="ignore"):
            inside ^= crosses & (gx < (x1 - x0) * (gy - y0) / (y1 - y0) + x0)
    return inside


def main() -> None:
    import shapely
    import sources
    from fetch import BOX

    if len(sys.argv) != 2:
        sys.exit(__doc__)
    folder = Path(sys.argv[1])
    plain = [
        t
        for t in sources.towers(folder, BOX)
        if len(t["parts"]) == 1 and t["height"] >= LOWEST and (t["year"] or 0) <= FLOWN
    ]
    around = [shapely.Polygon(t["parts"][0]["ring"]).buffer(3).envelope for t in plain]
    found = over(Cloud("NY_NewYorkCity", folder / "ept", DEEPEST), around)
    out = {}
    for t, points in zip(plain, found, strict=True):
        levels = cut(t, points, t["ground"]) if len(points) else None
        if levels and len(levels) > 1:
            out[t["id"]] = levels
    (folder / "terraces.json").write_text(json.dumps(out, separators=(",", ":")) + "\n")
    print(f"{folder / 'terraces.json'}: {len(out)} of {len(plain)} plain buildings cut into steps")


if __name__ == "__main__":
    main()
