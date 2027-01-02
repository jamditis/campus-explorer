"""Build the far ground west and north of the campus, into models/main/context.glb.

The model's own far ground (BD_farfield_3DEP_ortho) ends 1.4 km west and 3.3 km north of the campus,
so from the air the land stopped there in a straight edge. This adds the node BD_farfield_west_3DEP:
ground out to 10 km, where the colour and crown maps of the far view end (build_farview.py). It
takes the corners of the old ground's rim as its own, so the two meet with no step and no crack, and
it goes under the 4 km skirt as the old ground does.

Heights: USGS 3DEP (public domain), bilinear on 60 m cells in the model's frame, less the earth's
curve (DROP) as in the old ground. Corners are put where the ground is farthest from the triangles,
until no cell is farther off than `slack` allows at its distance. Nothing here is imagery.

Usage (Python with numpy, scipy and Pillow; the heights stay outside the repository):
    python3 tools/farview/build_west.py --cache /some/dir/outside/the/repo
A second run replaces the node of the first.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import time
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial import Delaunay

ROOT = Path(__file__).resolve().parents[2]
GLB = ROOT / "models" / "main" / "context.glb"
DEM = "https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage"
E0, N0, FT = 575880.0, 738340.0, 1200 / 3937  # model origin (EPSG:6527 ftUS) and ftUS -> m
CELL = 60.0
DROP = 6.83e-8  # tools/skyline/build.py
HALF = ROOT / "tools" / "web-export" / "far_west.mjs"  # reads the old rim, writes the node
WEST, NORTH = -10000.0, 10000.0  # the maps' box (build_farview.py X0, Y1)
EAST_END = 21960.0  # the north part's far corner; its near one is the old ground's own
SKIRT = 1975.0  # the 4 km ground's half width
UNDER, LAP = 4.0, 90.0  # m: how deep the new ground lies under the skirt, this far inside its edge
# the server times out on the whole box, so it is asked for pieces (x0, x1, y0, y1)
ROWS = [-20040, -14040, -8040, -2040, 3960, 10020]
COLS = [-1020, 6000, 12000, 18000, 22020]
PIECES = [(-10020, -1020, a, b) for a, b in zip(ROWS, ROWS[1:], strict=False)]
PIECES += [(a, b, 3000, 10020) for a, b in zip(COLS, COLS[1:], strict=False)]


SLACK = 0.0016


def slack(d: np.ndarray) -> np.ndarray:
    """Metres the ground may be off at `d` metres from the campus: what an eye there sees as one
    pixel or two."""
    return np.clip(d * SLACK, 3.0, 20.0)


def fetch(cache: Path) -> list[tuple[tuple[int, int, int, int], np.ndarray]]:
    """The height pieces, cached."""
    out = []
    for piece in PIECES:
        x0, x1, y0, y1 = piece
        path = cache / f"d_{x0}_{y0}_{x1}_{y1}.tif"
        if not path.exists():
            box = (E0 + x0 / FT, N0 + y0 / FT, E0 + x1 / FT, N0 + y1 / FT)
            query = {
                "bbox": ",".join(map(str, box)),
                "bboxSR": 6527,
                "imageSR": 6527,
                "size": f"{round((x1 - x0) / CELL)},{round((y1 - y0) / CELL)}",
                "format": "tiff",
                "pixelType": "F32",
                "interpolation": "RSP_BilinearInterpolation",
                "f": "image",
            }
            with urllib.request.urlopen(f"{DEM}?{urllib.parse.urlencode(query)}", timeout=110) as r:
                path.write_bytes(r.read())
            time.sleep(3)  # a shared public server: one piece at a time
        out.append((piece, np.array(Image.open(path), dtype=float)))
    return out


def cells(pieces) -> np.ndarray:
    """The middle of every cell, in the viewer's axes: x, height, z."""
    rows = []
    for (x0, _, _, y1), a in pieces:
        r, c = np.indices(a.shape)
        x, y = x0 + (c + 0.5) * CELL, y1 - (r + 0.5) * CELL
        rows.append(np.stack([x, a - DROP * (x**2 + y**2), -y], -1).reshape(-1, 3))
    return np.concatenate(rows)


def tin(fixed: np.ndarray, ground: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Triangles over the convex hull of `fixed`, with corners of `ground` added where it is
    farthest from them."""
    points, off = fixed, slack(np.hypot(ground[:, 0], ground[:, 2]))
    for _ in range(60):
        t = Delaunay(points[:, [0, 2]])
        at = t.find_simplex(ground[:, [0, 2]])
        g, lim, s = ground[at >= 0], off[at >= 0], at[at >= 0]
        m = t.transform[s]
        b = np.einsum("ijk,ik->ij", m[:, :2], g[:, [0, 2]] - m[:, 2])
        b = np.column_stack([b, 1 - b.sum(1)])
        over = np.abs((points[t.simplices[s], 1] * b).sum(1) - g[:, 1]) / lim
        order = np.argsort(-over)
        order = order[over[order] > 1]
        if not len(order):
            break
        _, first = np.unique(s[order], return_index=True)  # the worst cell of each triangle
        points = np.concatenate([points, g[order[first]]])
    return points, t.simplices


def line(ground: np.ndarray, a, b, step: float) -> np.ndarray:
    """Corners on the straight line a to b (x, z), each as high as the nearest cell."""
    n = max(2, round(np.hypot(b[0] - a[0], b[1] - a[1]) / step) + 1)
    at = np.column_stack([np.linspace(a[k], b[k], n) for k in (0, 1)])
    near = [np.argmin((ground[:, 0] - x) ** 2 + (ground[:, 2] - z) ** 2) for x, z in at]
    return np.column_stack([at[:, 0], ground[near, 1], at[:, 1]])


def build(rim: np.ndarray, ground: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Corners and triangles (facing up) of both parts."""
    west, north = rim[:, 0].min(), rim[:, 2].min()
    low = rim[:, 2].max()
    # under the skirt it goes down, and ends
    inside = np.minimum(ground[:, 0] + SKIRT, SKIRT - np.abs(ground[:, 2]))
    ground = ground.copy()
    ground[:, 1] -= UNDER * np.clip(inside / LAP, 0, 1)
    left, top = rim[rim[:, 0] < west + 0.01], rim[rim[:, 2] < north + 0.01]
    corner = line(ground, (WEST, north), (west, north), 400)[:-1]  # both parts share this line
    parts = []
    inner = ground[
        (ground[:, 0] > WEST + 30)
        & (ground[:, 0] < west - 30)
        & (ground[:, 2] > north + 30)
        & (ground[:, 2] < low - 30)
    ]
    edge = [
        line(ground, (WEST, north), (WEST, low), 600)[1:],
        line(ground, (WEST, low), (west, low), 600)[1:-1],
    ]
    parts.append(tin(np.concatenate([left, corner, *edge]), inner))
    outer = ground[(ground[:, 0] > WEST + 30) & (ground[:, 2] < north - 30)]
    edge = [
        line(ground, (WEST, -NORTH), (WEST, north), 600)[:-1],
        line(ground, (WEST, -NORTH), (EAST_END, -NORTH), 900)[1:],
    ]
    parts.append(tin(np.concatenate([top, corner, *edge]), outer))
    points, faces = np.empty((0, 3)), np.empty((0, 3), int)
    for p, f in parts:
        faces = np.concatenate([faces, f + len(points)])
        points = np.concatenate([points, p])
    points, where = np.unique(np.round(points, 3), axis=0, return_inverse=True)
    faces = where.reshape(-1)[faces]
    a, b, c = (points[faces[:, k]][:, [0, 2]] for k in range(3))
    area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    faces = np.where((area > 0)[:, None], faces[:, [0, 2, 1]], faces)[np.abs(area) > 1]
    # a triangle wholly under the skirt is not seen
    x, z = points[faces][:, :, 0], points[faces][:, :, 2]
    hidden = (x.min(1) > LAP - SKIRT) & (np.abs(z).max(1) < SKIRT - LAP)
    faces = faces[~hidden]
    used, flat = np.unique(faces, return_inverse=True)
    return points[used], flat.reshape(-1, 3)


def normals(points: np.ndarray, faces: np.ndarray) -> np.ndarray:
    a, b, c = (points[faces[:, k]] for k in range(3))
    n = np.zeros_like(points)
    for k in range(3):
        np.add.at(n, faces[:, k], np.cross(b - a, c - a))
    return n / np.linalg.norm(n, axis=1, keepdims=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--cache", type=Path, required=True)
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    ground = cells(fetch(args.cache))
    rim = subprocess.run(["node", HALF, "rim", GLB], check=True, capture_output=True).stdout
    points, faces = build(np.array(json.loads(rim)), ground)
    mesh = {"points": points, "faces": faces, "normals": normals(points, faces).round(4)}
    told = json.dumps({k: v.tolist() for k, v in mesh.items()}).encode()
    subprocess.run(["node", HALF, "put", GLB], input=told, check=True)


if __name__ == "__main__":
    main()
