"""Roofs and trees of New Jersey, from the ridge to the Hudson, measured in the public LiDAR.

    python3 tools/skyline/roofs.py DATA_DIR

The open map has heights from pictures there: right for a warehouse, far too low for a tower, and
none for one building in ten. This reads two clouds (USGS 3DEP, public domain) at about one point
in 4.6 m: NJ_NW6Co_2017 for Passaic County, the 2014 cloud of the counties Sandy flooded for the
rest. Writes
- DATA_DIR/roofs.json: by building of buildings.parquet and plain.parquet, the levels of its roof:
  [[metres over the ground, ring], ...] from the lowest step up, as terraces.json; a church's tower
  has a third number, how high the spire on it is
- DATA_DIR/crowns.npz: on a grid of GRID metres, how high the trees and houses stand between the
  large buildings (metres over the ground that one point in ten is over), and which share of the
  points is over HOUSE metres, higher than a house: trees

The clouds stay in DATA_DIR/ept-NAME. Needs duckdb, laspy with lazrs, numpy, Pillow, pyproj and
shapely.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import prisms
import terraces
from cloud import Cloud, over

CLOUDS = [  # name, octree levels, classes that are noise, the box it is read in: x0, y0, x1, y1
    ("NJ_NW6Co_2017", 8, (7, 18), (-1500.0, -5500.0, 9000.0, 3400.0)),
    # classes 17 and 18 are the overlaps of its flight lines
    (
        "USGS_Lidar_Point_Cloud_NJ_SdL5_2014_LAS_2015",
        6,
        (7,),
        (-1500.0, -18000.0, 22500.0, 3400.0),
    ),
]
HUDSON = [  # x, y: down the middle of the river, from the bay to the Palisades
    (13900.0, -18000.0),
    (14650.0, -16300.0),
    (15300.0, -12600.0),
    (19450.0, -3570.0),
    (20600.0, -900.0),
    (22500.0, 2400.0),
]
CELLS = 5.0, 6.0, 7.5  # metres: the grids a roof's steps are cut on, the finest that is full
FEW = 6  # points: fewer do not measure a roof
NONE = 2.5  # metres: a site this low had no building when the cloud was flown
STEPPED = 25.0  # metres: a lower roof is one level
LEVEL = 3.5  # metres: the least height of a hall under a tower, and of the step up to it
SLIVER = 0.15  # of the outline: a lowest level smaller than this is the wall of a neighbour
FILLS = 0.55  # the share of a tower's height most of its roof has if it fills its outline
PRAY = {"church", "cathedral", "chapel", "religious", "synagogue", "mosque", "temple"}
SPIRE = 1.35, 6.0, 21.0, 90.0  # so many times, so many metres over most of the roof; from, to
ROUND = 7.0  # metres: the points of one church tower lie so close to the highest of them
SIDE = 4.5, 9.0  # metres: how wide a church tower is, at least and at most
GRID = 25.0  # metres
HOUSE = 10.0  # metres
HIGH = 45  # metres: over any tree


def steeple(ring, points: np.ndarray, ground: float) -> list:
    """The tower of a church, from the few points that stand high over its roof and close
    together: [[top, ring, rise of the spire]], or nothing. Between the points a needle's tip is
    missed, so its top is a little low."""
    h = points[:, 2] - ground
    roof = float(np.percentile(h, 85))
    high = (h > max(SPIRE[0] * roof, roof + SPIRE[1])) & (h < SPIRE[3])
    if high.sum() < 2 or h[high].max() < SPIRE[2]:
        return []
    p, z = points[high, :2], h[high]
    near = np.hypot(*(p - p[np.argmax(z)]).T) < ROUND
    if near.sum() < 2:
        return []
    p, z, top = p[near], z[near], float(z.max())
    side = np.clip(np.sqrt(near.sum() * abs(prisms.area(ring)) / len(h)), *SIDE)
    # half the points of a pyramid lie in its lowest 29 %
    rise = float(np.clip((top - np.median(z)) / 0.71, 1.0, 0.7 * (top - roof)))
    u, _, _ = prisms.box(ring)
    x, y = np.median(p, axis=0)
    turns = (-1, -1), (1, -1), (1, 1), (-1, 1)
    found = [
        [
            round(float(x + side / 2 * (a * u[0] - b * u[1])), 1),
            round(float(y + side / 2 * (a * u[1] + b * u[0])), 1),
        ]
        for a, b in turns
    ]
    return [[round(top, 1), found, round(rise, 1)]]


def measure(ring, points: np.ndarray, ground: float, church=False) -> list | None:
    """The levels of one building from the points over it; None where none stood."""
    h = points[:, 2] - ground
    if len(h) < FEW or np.median(h) < NONE:
        return None
    most, whole = float(np.percentile(h, 60)), [[round(v, 1) for v in p] for p in ring]
    tower = steeple(ring, points, ground) if church else []
    if tower:
        return [[round(most, 1), whole], *tower]
    if np.percentile(h, 90) > STEPPED:
        top = float(np.percentile(h, 98 if len(h) >= 40 else 90))
        t = {"parts": [{"ring": ring}], "height": top}
        for cell in CELLS:
            levels = terraces.cut(t, points, ground, cell, thin=True)
            if levels and _share(levels[0], whole) > SLIVER:
                return _with_base(levels, whole, h)
        # over a low roof: a crane, or an aircraft on its way to Newark
        return [[round(top if most > FILLS * top else most, 1), whole]]
    return [[round(most, 1), whole]]


def _share(level: list, whole: list) -> float:
    return abs(prisms.area(level[1])) / abs(prisms.area(whole))


def _with_base(levels: list, whole: list, h: np.ndarray) -> list:
    """The levels with the low hall under them that the steps leave out as ground."""
    share = _share(levels[0], whole)
    base = float(np.percentile(h, 50 * (1 - share)))  # half of what is not under the first level
    if share > 0.8 or not LEVEL < base < levels[0][0] - LEVEL:
        return levels
    return [[round(base, 1), whole], *levels]


class Crowns:
    """How high the land between the large buildings stands, gathered point by point."""

    def __init__(self, box, ground):
        self.x0, self.y0, x1, y1 = box
        self.shape = round((y1 - self.y0) / GRID), round((x1 - self.x0) / GRID)
        self.count = np.zeros((*self.shape, HIGH + 1), np.uint16)
        self.ground = ground

    def add(self, points, _kinds, inside) -> None:
        p = points[inside < 0]
        h = p[:, 2] - self.ground(p[:, 0], p[:, 1])
        i = ((p[:, 0] - self.x0) / GRID).astype(int)
        j = ((p[:, 1] - self.y0) / GRID).astype(int)
        ok = (h > -5) & (h < HIGH) & (i >= 0) & (i < self.shape[1]) & (j >= 0) & (j < self.shape[0])
        np.add.at(self.count, (j[ok], i[ok], np.maximum(h[ok], 0).astype(int)), 1)

    def grids(self) -> tuple[np.ndarray, np.ndarray]:
        """For each cell the height one point in ten is over, and the share over HOUSE metres."""
        total = self.count.sum(axis=2)
        under = np.cumsum(self.count, axis=2)
        high = np.argmax(under >= 0.9 * total[..., None], axis=2).astype(np.float32)
        trees = 1 - under[..., int(HOUSE) - 1] / np.maximum(total, 1)
        return np.where(total > 0, high, 0), np.where(total > 0, trees, 0).astype(np.float32)


def in_jersey(x: float, y: float) -> bool:
    """Whether a place lies west of the Hudson."""
    return x < np.interp(y, [p[1] for p in HUDSON], [p[0] for p in HUDSON])


def main() -> None:
    import shapely
    import sources

    if len(sys.argv) != 2:
        sys.exit(__doc__)
    folder = Path(sys.argv[1])
    ground = sources.Ground(folder)
    shapes, churches = {}, set()
    for name in ("buildings", "plain"):
        for r in sources.rows(folder / f"{name}.parquet"):
            c = r["poly"].centroid
            if in_jersey(c.x, c.y):
                shapes[r["id"]] = max(sources.pieces(r["poly"]), key=lambda p: p.area, default=None)
                if {r["class"], r["subtype"]} & PRAY:
                    churches.add(r["id"])
    ids = [i for i, p in shapes.items() if p is not None]
    levels, crowns = {}, None
    for name, deepest, noise, box in CLOUDS:
        here = [i for i in ids if i not in levels and _in(box, shapes[i].centroid)]
        inner = [shapes[i].buffer(-0.8) for i in here]  # the walls' own points are half way up
        gather = Crowns(box, ground)
        cloud = Cloud(name, folder / f"ept-{name}", deepest, noise)
        found = over(cloud, [*inner, _rim(shapely.box(*box))], gather.add)
        for i, points in zip(here, found, strict=False):
            c = shapes[i].centroid
            floor = float(ground(c.x, c.y))
            got = measure(sources.ring(shapes[i]), points, floor, i in churches)
            if got:
                levels[i] = got
        crowns = merge(crowns, gather)
        print(f"{name}: {len(here)} buildings, {len(levels)} roofs measured so far")
    (folder / "roofs.json").write_text(json.dumps(levels, separators=(",", ":")) + "\n")
    high, trees, x0, y0 = crowns
    np.savez_compressed(folder / "crowns.npz", high=high, trees=trees, x0=x0, y0=y0, cell=GRID)


def _in(box, p) -> bool:
    return box[0] < p.x < box[2] and box[1] < p.y < box[3]


def _rim(edge):
    """A hair round the box: a shape no point lies in, which makes `over` read all of it."""
    return edge.difference(edge.buffer(-0.01))


def merge(old, gather: Crowns):
    """A larger cloud's grid with what an earlier, newer one measured laid over it."""
    grids = *gather.grids(), gather.x0, gather.y0
    if old is None:
        return grids
    j, i = round((old[3] - gather.y0) / GRID), round((old[2] - gather.x0) / GRID)
    known = old[0] > 0
    for mine, newer in zip(grids[:2], old[:2], strict=True):
        part = mine[j : j + known.shape[0], i : i + known.shape[1]]
        part[known] = newer[known]
    return grids


if __name__ == "__main__":
    main()
