"""Read the public LiDAR clouds (USGS 3DEP as entwine tiles, public domain), thinned to a few
points on each roof, and keep what was read in a folder outside the repository.

Needs laspy with lazrs, numpy and pyproj.
"""

from __future__ import annotations

import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

BUCKET = "https://s3-us-west-2.amazonaws.com/usgs-lidar-public/"
TRIES = 4


def corner(bounds, key: str) -> tuple:
    """West, south, east, north of a node of the octree, in the cloud's own metres."""
    x0, y0, x1 = bounds[0], bounds[1], bounds[3]
    d, i, j, _ = map(int, key.split("-"))
    size = (x1 - x0) / 2**d
    return x0 + i * size, y0 + j * size, x0 + (i + 1) * size, y0 + (j + 1) * size


def meet(a, b) -> bool:
    """Whether two boxes (west, south, east, north) touch."""
    return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]


class Cloud:
    """One cloud, down to `deepest` levels of its octree. `noise`: the classes that are no points
    of the land (a cloud numbers its flight lines' overlaps in its own way)."""

    def __init__(self, name: str, cache: Path, deepest: int, noise=(7, 18)):
        self.url, self.cache = f"{BUCKET}{name}/", Path(cache)
        self.deepest, self.noise = deepest, noise
        self.cache.mkdir(parents=True, exist_ok=True)
        info = json.loads(self.get("ept.json"))
        self.bounds, self.whole = info["bounds"], info["boundsConforming"]

    def get(self, path: str) -> bytes:
        file = self.cache / path.replace("/", "_")
        for left in reversed(range(TRIES)):
            if file.exists():
                break
            try:
                with urllib.request.urlopen(self.url + path, timeout=100) as answer:
                    data = answer.read()
            except OSError:
                if not left:
                    raise
                time.sleep(3)
                continue
            file.with_suffix(".part").write_bytes(data)
            file.with_suffix(".part").rename(file)
        return file.read_bytes()

    def nodes(self, box=None) -> list[str]:
        """Every node that holds points, or those that touch a box (web mercator)."""
        found, todo = [], ["0-0-0-0"]
        while todo:
            page = json.loads(self.get(f"ept-hierarchy/{todo.pop()}.json"))
            for key, count in page.items():
                depth = int(key.split("-")[0])
                if box and not meet(corner(self.bounds, key), box):
                    continue
                if count == -1 and depth < self.deepest:
                    todo.append(key)
                elif depth <= self.deepest and count:  # -1: counted on a page of its own
                    found.append(key)
        return found

    def fetch(self, keys) -> None:
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(lambda key: self.get(f"ept-data/{key}.laz"), keys))

    def points(self, key: str) -> tuple[np.ndarray, np.ndarray]:
        """A node's points (east, north in web mercator, metres over the sea) and their classes."""
        import laspy

        las = laspy.read(self.cache / f"ept-data_{key}.laz")
        p = np.column_stack([np.asarray(las.x), np.asarray(las.y), np.asarray(las.z)])
        kind = np.asarray(las.classification)
        west, south, _, east, north, _ = self.whole
        keep = (p[:, 0] > west) & (p[:, 0] < east) & (p[:, 1] > south) & (p[:, 1] < north)
        keep &= ~np.isin(kind, self.noise)
        return p[keep], kind[keep]


def over(cloud: Cloud, shapes, also=None) -> list[np.ndarray]:
    """The cloud's points inside each shape (shapely, the model's frame) as x, y and metres over
    the sea. `also(points, kinds, inside)` sees every point of the shapes' box as it is read, with
    the number of a shape round it or -1."""
    import shapely
    import sources
    from pyproj import Transformer

    turn = Transformer.from_crs(3857, 6527, always_xy=True)
    west, south, east, north = shapely.total_bounds(shapes)
    corners = np.array([(west, south), (east, south), (east, north), (west, north)])
    grid = corners / sources.US_FOOT + (575880, 738340)
    e, n = turn.transform(grid[:, 0], grid[:, 1], direction="INVERSE")
    keys = cloud.nodes((min(e), min(n), max(e), max(n)))
    cloud.fetch(keys)
    tree = shapely.STRtree(shapes)
    owner, found = [], []
    for key in keys:
        p, kind = cloud.points(key)
        x, y = turn.transform(p[:, 0], p[:, 1])
        p[:, 0], p[:, 1] = (x - 575880) * sources.US_FOOT, (y - 738340) * sources.US_FOOT
        ok = (p[:, 0] > west) & (p[:, 0] < east) & (p[:, 1] > south) & (p[:, 1] < north)
        p, kind = p[ok], kind[ok]
        point, shape = tree.query(shapely.points(p[:, :2]), predicate="within")
        owner.append(shape)
        found.append(p[point])
        if also:
            inside = np.full(len(p), -1)
            inside[point] = shape
            also(p, kind, inside)
    owner = np.concatenate(owner) if owner else np.empty(0, int)
    found = np.vstack(found) if found else np.empty((0, 3))
    by = np.argsort(owner, kind="stable")
    ends = np.searchsorted(owner[by], np.arange(1, len(shapes)))
    return np.split(found[by], ends)
