"""The ground the 4 km skirt takes inside the campus box (skirt_ground.mjs), from the 1 m LiDAR.

The skirt is the only ground in the ring of campus tiles that no area or session has built, and it is
coarse there (about 10 m triangles, 42.9 % of it more than 0.5 m off the LiDAR, #216). This grid holds
the heights it should have, made the way the scripted build makes its ground (blender/scripted/terrain.py):

- 3DEP class-2 ground returns averaged per 1 m cell, the NJ 2017 survey first and 2014 where 2017 has
  none (the EPT sources of tools/evidence/fetch.py);
- cells with no return (roofs, decks, dense canopy) filled from the ground round them, widest gaps from
  the widest smoothing;
- soft ground lightly smoothed (terrain.py's `rough`, 1 m);
- OpenStreetMap carriageways and paths graded as terrain.py grades paving: each paved cell takes a plane
  fitted to the paving's own cells over GRADE metres (`_masked_plane`), so the LiDAR's noise leaves the
  road and a bank beside it does not pull it. Widths: the lanes tag times 3.35 m, else a default per
  class (UNVERIFIED, the same table the roads audit used); paths 1.8 m (UNVERIFIED). Bridges, tunnels,
  other layers and steps are left out.

usage: python3 skirt_dem.py DATA_DIR
  DATA_DIR (outside the repository) caches the LiDAR per 200 m block (chunks/) and the OpenStreetMap
  extract (osm.json, fetched once with tools/evidence/fetch.py); writes skirt_dem.f32 (float32, row 0
  north), skirt_dem_paved.u8 (1 on graded cells and the two rings round them, where skirt_ground.mjs
  simplifies to a finer error) and skirt_dem.json (box, cell, rows, cols, id). A second run with the caches in place makes the
  same grid. Needs numpy, plus laspy and pyproj when a cache is missing.
"""

import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "blender" / "scripted"))
sys.path.insert(0, str(HERE.parents[1] / "tools" / "evidence"))
import terrain  # noqa: E402

# The campus box: every campus tile (160 m tiles t_-4_-4 to t_3_9: x -640..640, y -640..1600) and 60 m
# past it, so the skirt's blend back to its own heights at the box edge (skirt_ground.mjs) lies outside.
X0, Y0, X1, Y1, CELL = -700, -700, 700, 1700, 1.0
BLOCK = 200  # metres per cached LiDAR block
ROAD_W = 3.35  # metres per lane
DEFW = {
    "motorway": 14,
    "trunk": 14,
    "primary": 12,
    "secondary": 10,
    "tertiary": 9,
    "unclassified": 7,
    "residential": 8,
    "service": 5.5,
    "living_street": 6,
    "motorway_link": 6,
    "trunk_link": 6,
    "primary_link": 6,
    "secondary_link": 6,
    "tertiary_link": 6,
}  # carriageway width without a lanes tag (UNVERIFIED defaults, metres)
SVCW = {"parking_aisle": 7, "driveway": 4}
PATHS = {"footway", "pedestrian", "path", "cycleway", "bridleway"}
PATH_W = 1.8  # metres (UNVERIFIED default)
FILL_SIGMAS = (
    2,
    4,
    8,
    16,
    32,
)  # cells: gaps filled from ever wider smoothing of the ground round them


def block(data, bx, by):
    """Class-2 sums and counts per 1 m cell of one 200 m block, per survey (row 0 south), cached."""
    f = data / "chunks" / f"{bx}_{by}.npz"
    if not f.exists():
        import fetch

        n = int(BLOCK / CELL)
        out = {}
        for si, src in enumerate(fetch.EPT):
            for attempt in range(6):
                try:
                    p = fetch.ept_points(src, bx, by, bx + BLOCK, by + BLOCK)
                    break
                except OSError as e:
                    print("lidar retry", bx, by, attempt, type(e).__name__, flush=True)
                    time.sleep(20 * (attempt + 1))
            else:
                sys.exit(f"skirt_dem: no LiDAR for block {bx} {by}")
            g = p[:, 3] == 2
            col = np.clip(((p[g, 0] - bx) / CELL).astype(int), 0, n - 1)
            row = np.clip(((p[g, 1] - by) / CELL).astype(int), 0, n - 1)
            s, c = np.zeros((n, n)), np.zeros((n, n), "f4")
            np.add.at(s, (row, col), p[g, 2])
            np.add.at(c, (row, col), 1)
            out[f"s{si}"], out[f"c{si}"] = s, c
        f.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(f, **out)
        print("lidar block", bx, by, flush=True)
    return np.load(f)


def lidar(data):
    """1 m ground (row 0 north) and the cells with returns of their own."""
    nx, ny, n = int((X1 - X0) / CELL), int((Y1 - Y0) / CELL), int(BLOCK / CELL)
    g = np.full((ny, nx), np.nan)
    for bx in range(X0, X1, BLOCK):
        for by in range(Y0, Y1, BLOCK):
            z = block(data, bx, by)
            new = np.where(z["c0"] > 0, z["s0"] / np.maximum(z["c0"], 1), np.nan)
            old = np.where(z["c1"] > 0, z["s1"] / np.maximum(z["c1"], 1), np.nan)
            r0, c0 = int((Y1 - by - BLOCK) / CELL), int((bx - X0) / CELL)
            g[r0 : r0 + n, c0 : c0 + n] = np.where(np.isnan(new), old, new)[::-1]
    return g, np.isfinite(g)


def fill(g, has):
    out = g.copy()
    for s in FILL_SIGMAS:
        gap = np.isnan(out)
        if not gap.any():
            break
        out[gap] = terrain._masked_blur(np.nan_to_num(g), has, s)[gap]
    return terrain._fill(out)


def roads(data):
    """OpenStreetMap carriageways and paths in the box: (points in model metres, width)."""
    f = data / "osm.json"
    if not f.exists():
        import fetch

        os.environ["DATA"] = str(data.parent)
        fetch.osm(data.name, X0, Y0, X1, Y1)
    el = json.load(open(f))["elements"]
    nodes = {e["id"]: (e["x"], e["y"]) for e in el if e["type"] == "node" and "x" in e}
    out = []
    for e in el:
        t = e.get("tags", {})
        h = t.get("highway")
        if e["type"] != "way" or (h not in DEFW and h not in PATHS) or t.get("area") == "yes":
            continue
        if (
            t.get("bridge", "no") != "no"
            or t.get("tunnel", "no") != "no"
            or t.get("layer", "0") != "0"
        ):
            continue
        pts = [nodes[i] for i in e["nodes"] if i in nodes]
        if len(pts) < 2:
            continue
        if h in PATHS:
            w = PATH_W
        else:
            try:
                w = float(t["lanes"]) * ROAD_W
            except (KeyError, ValueError):
                w = SVCW.get(t.get("service", ""), DEFW[h])
        out.append((np.asarray(pts, float), w))
    return out


def road_cells(ways, nx, ny):
    """Cells whose centres lie within half a carriageway of its centreline."""
    mask = np.zeros((ny, nx), bool)
    for pts, w in ways:
        h = w / 2
        for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:], strict=True):
            i0 = max(0, int((min(ax, bx) - h - X0) / CELL))
            i1 = min(nx - 1, int((max(ax, bx) + h - X0) / CELL))
            j0 = max(0, int((Y1 - max(ay, by) - h) / CELL))
            j1 = min(ny - 1, int((Y1 - min(ay, by) + h) / CELL))
            if i0 > i1 or j0 > j1:
                continue
            cx = X0 + (np.arange(i0, i1 + 1) + 0.5) * CELL
            cy = Y1 - (np.arange(j0, j1 + 1) + 0.5) * CELL
            px, py = np.meshgrid(cx, cy)
            dx, dy = bx - ax, by - ay
            t = np.clip(((px - ax) * dx + (py - ay) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
            mask[j0 : j1 + 1, i0 : i1 + 1] |= np.hypot(px - ax - t * dx, py - ay - t * dy) <= h
    return mask


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    data = Path(sys.argv[1]).resolve()
    if HERE.parents[1] in data.parents:
        sys.exit("skirt_dem: keep the data outside the repository")
    g, has = lidar(data)
    base = fill(g, has)
    rough = terrain._blur(base, 1.0 / CELL)
    ways = roads(data)
    mask = road_cells(ways, g.shape[1], g.shape[0])
    graded = terrain._masked_plane(base, mask, terrain.GRADE / CELL, data=has, ref=rough)
    z = np.where(np.isfinite(graded), graded, rough).astype("f4")
    near = np.isfinite(graded).astype("u1")
    out = data / "skirt_dem.f32"
    z.tofile(out)
    near.tofile(data / "skirt_dem_paved.u8")
    head = {
        "box": [X0, Y0, X1, Y1],
        "cell": CELL,
        "rows": z.shape[0],
        "cols": z.shape[1],
        "north_first": True,
        "id": hashlib.sha256(z.tobytes() + near.tobytes()).hexdigest()[:12],
    }
    json.dump(head, open(data / "skirt_dem.json", "w"))
    print(
        f"skirt_dem {out}: {z.shape[1]} x {z.shape[0]} cells, {100 * has.mean():.1f} % with returns,"
        f" {len(ways)} carriageways and paths, {int(mask.sum())} paved cells, id {head['id']}"
    )


if __name__ == "__main__":
    main()
