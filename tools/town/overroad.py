"""What stands or hangs low over a driving lane: parts of buildings, posts, screens, stairs.

usage: python tools/town/overroad.py PLACE_DIR RAW_DIR

Reads the raw squares of build.py. Each face is sampled in steps of STEP; a spot counts when it lies
in the roadway, more than EDGE inside the kerb, and between FOOT and CLEAR over the road there."""

import json
import sys
from pathlib import Path

import numpy as np
import shapely

FOOT, CLEAR = 0.3, 4.5  # metres over the road: a kerb is lower, and a lorry passes under the rest
EDGE, STEP, CELL = 0.1, 0.2, 0.5
KINDS = {5121: "<u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}


def faces(path, origin=(0, 0)):
    """(name of the part, its triangles as n x 3 x 3 in the plan's frame) of a raw file."""
    blob = Path(path).read_bytes()
    size = int.from_bytes(blob[12:16], "little")
    head, data = json.loads(blob[20 : 20 + size]), blob[28 + size :]

    def read(i, wide):
        a = head["accessors"][i]
        v = head["bufferViews"][a["bufferView"]]
        at = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        kind = np.dtype(KINDS[a["componentType"]])
        step = v.get("byteStride") or wide * kind.itemsize
        return np.ndarray((a["count"], wide), kind, data, at, (step, kind.itemsize))

    for node in head["nodes"]:
        for prim in head["meshes"][node["mesh"]]["primitives"] if "mesh" in node else ():
            p = read(prim["attributes"]["POSITION"], 3).astype(float)
            p = np.stack([p[:, 0], -p[:, 2], p[:, 1]], 1) - [*origin, 0]
            yield node["name"], p[read(prim["indices"], 1)[:, 0]].reshape(-1, 3, 3)


def spots(tri, step=STEP):
    """Points on triangles, no two neighbours further apart than `step`."""
    sides = np.linalg.norm(tri - np.roll(tri, 1, 1), axis=2).max(1)
    out = []
    for n in np.unique(np.ceil(sides / step).clip(1, 400)).astype(int):
        here = tri[np.ceil(sides / step).clip(1, 400).astype(int) == n]
        i, j = (v.ravel() for v in np.meshgrid(range(n + 1), range(n + 1)))
        keep = i + j <= n
        w = np.stack([i[keep], j[keep], n - i[keep] - j[keep]], 1) / n
        out.append(np.einsum("kc,tcx->tkx", w, here).reshape(-1, 3))
    return np.concatenate(out) if out else np.empty((0, 3))


class Road:
    """The roadway `lane` (a shape) with the height of its drawn surface, in cells of CELL."""

    def __init__(self, lane, tris):
        self.lane, self.inner = lane, lane.buffer(-EDGE)
        shapely.prepare(self.inner)
        self.x, self.y, right, up = lane.bounds
        self.nx, self.ny = (int((b - a) / CELL) + 2 for a, b in ((self.x, right), (self.y, up)))
        top = np.full(self.nx * self.ny, -np.inf)  # the upper one where a street crosses another
        for k in range(0, len(tris), 20_000):
            q = spots(tris[k : k + 20_000], CELL)
            q = q[shapely.contains_xy(lane, q[:, 0], q[:, 1])]
            np.maximum.at(top, self.cell(q), q[:, 2])
        self.top = np.where(np.isfinite(top), top, np.nan)

    def cell(self, q):
        i, j = ((q[:, k] - o) // CELL for k, o in ((0, self.x), (1, self.y)))
        return (j.clip(0, self.ny - 1) * self.nx + i.clip(0, self.nx - 1)).astype(int)

    def low(self, parts):
        """[(name, x, y, lowest, highest, how deep in the road)] of what is low over the lane, one
        row for each part and each place of 3 m."""
        found, floor = {}, np.nanmin(self.top) + FOOT
        for name, tri in parts:
            tri = tri[tri[:, :, 2].max(1) > floor]
            rings = shapely.linestrings(np.concatenate([tri, tri[:, :1]], 1)[:, :, :2])
            solid = shapely.convex_hull(rings)
            q = spots(tri[shapely.intersects(self.inner, solid)])
            q = q[shapely.contains_xy(self.inner, q[:, 0], q[:, 1])]
            high = q[:, 2] - self.top[self.cell(q)]
            keep = (high > FOOT) & (high < CLEAR)
            for (x, y, _), h in zip(q[keep], high[keep], strict=True):
                found.setdefault((name, x // 3, y // 3), []).append((x, y, h))
        rows = []
        for (name, *_), got in found.items():
            g = np.array(got)
            deep = shapely.distance(shapely.points(g[:, :2]), self.lane.boundary)
            k = int(deep.argmax())
            rows.append((name, *g[k, :2], g[:, 2].min(), g[:, 2].max(), deep[k]))
        return sorted(rows, key=lambda r: -r[5])


def main(folder, raw):
    import build

    sys.path[:0] = [str(folder)]
    import own

    p = build.Plan(build.read(Path(folder), "plan"), own)
    lane = shapely.union_all([p.shape(k) for k in ("road", "white", "yellow")])
    parts = [(f"{f.stem} {name}", tri) for f in sorted(Path(raw).glob("*_*_*.glb"))
             for name, tri in faces(f, p.d["origin"])]  # fmt: skip
    asphalt = [tri for name, tri in parts if "asphalt_painted" in name]
    road = Road(lane, np.concatenate(asphalt))
    for name, x, y, a, b, deep in road.low(e for e in parts if "asphalt_painted" not in e[0]):
        print(f"{name} ({x:.1f}, {y:.1f}) {a:.1f} to {b:.1f} m, {deep:.2f} in")


if __name__ == "__main__":
    main(*sys.argv[1:3])
