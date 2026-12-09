"""Ground check: holes, steps and sunken ground in the published tiles, on a grid.

usage: python3 tools/evidence/ground_check.py DUMP_DIR [--lidar LIDAR.npz] [--cell 0.5]
       [--step 0.5] [--sunk 1.0] [--png OUT.png] [--json OUT.json]

DUMP_DIR is a triangle dump of the published tiles (tools/evidence/dump_tiles.mjs with
--no-instances). The ground is what edge.py reads as ground (blender/scripted/ground_patterns.json),
plus the scripted areas' ground and curbs in the sw_ tiles; the skirt is left out, so where only the
skirt is left the ground has a hole. On each cell the top ground surface is taken, and three
kinds of defect are found:

  hole   no ground on a cell, with ground on most cells within HOLE_R metres round it (a cut with
         nothing put back, a gap between two sources)
  step   two neighbouring cells whose ground differs by more than --step metres, where the LiDAR
         ground does not (a trench, a cliff, a road strip over lower ground); without --lidar every
         step is reported, retaining walls and stairs too
  sunk   ground more than --sunk metres under the LiDAR ground (a trench, a pit), on cells with
         LiDAR ground of their own; steps read the LiDAR with its gaps filled (fill)

Flagged cells are grouped into connected clusters; each is printed with its kind, centre, size
and the largest height difference. Game and simulation teams run the same kind of ray-grid check
on world data (holes where the top hit is the skirt, steps over a walkable limit), so the defects
are found before anyone sees them. The thresholds are this project's: a curb is 0.15 m and a
0.5 m cell can hold a curb and a bank beside it, so a step over 0.5 m is a defect; use --step 0.3
to look closer.
"""

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
_PATTERNS = json.loads((ROOT / "blender/scripted/ground_patterns.json").read_text())
GROUND = re.compile(_PATTERNS["ground"])
NOT_GROUND = re.compile(_PATTERNS["not_ground"])
SCRIPTED = re.compile(r"^SW_(ground|curbs)_")
SKIRT = re.compile(r"skirt", re.I)
HOLE_R = 3.0  # metres: a hole is a cell with no ground and ground on most cells this near
HOLE_SHARE = 0.6


def is_ground(entry):
    """Ground as edge.py reads it, the scripted ground and curbs too, never the skirt or an
    instance."""
    if entry["instanced"] or SKIRT.search(entry["mesh"]):
        return False
    if SCRIPTED.match(entry["mesh"]):
        return True
    label = entry["mesh"] + " " + entry["material"]
    return bool(GROUND.search(label) and not NOT_GROUND.search(entry["mesh"]))


def top_surface(tris, x0, y0, nx, ny, cell):
    """Highest z of the triangles over each cell centre (NaN where none): rows run north to south,
    so row 0 is the cell whose centre is y0 + (ny - 0.5) * cell."""
    top = np.full(nx * ny, -np.inf)
    t = np.asarray(tris, float)
    if not len(t):
        return np.full((ny, nx), np.nan)
    gx = (t[:, :, 0] - x0) / cell - 0.5  # cell index space: centres are integers
    gy = (t[:, :, 1] - y0) / cell - 0.5
    i0 = np.ceil(gx.min(1)).astype(int)
    i1 = np.floor(gx.max(1)).astype(int)
    j0 = np.ceil(gy.min(1)).astype(int)
    j1 = np.floor(gy.max(1)).astype(int)
    size = np.maximum(i1 - i0, j1 - j0) + 1
    ok = (size > 0) & (i1 >= 0) & (j1 >= 0) & (i0 < nx) & (j0 < ny)
    b = 1
    while ok.any():
        pick = ok & (size <= b)
        idx = np.nonzero(pick)[0]
        ok &= ~pick
        step = max(1, 4_000_000 // (b * b))
        for s in range(0, len(idx), step):
            k = idx[s : s + step]
            oi, oj = np.meshgrid(np.arange(b), np.arange(b), indexing="xy")
            ci = i0[k, None] + oi.ravel()[None, :]
            cj = j0[k, None] + oj.ravel()[None, :]
            px, py = ci.astype(float), cj.astype(float)
            ax, ay, az = gx[k, 0, None], gy[k, 0, None], t[k, 0, 2, None]
            bx, by, bz = gx[k, 1, None], gy[k, 1, None], t[k, 1, 2, None]
            cx, cy, cz = gx[k, 2, None], gy[k, 2, None], t[k, 2, 2, None]
            den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            den = np.where(den == 0, np.nan, den)
            u = ((by - cy) * (px - cx) + (cx - bx) * (py - cy)) / den
            v = ((cy - ay) * (px - cx) + (ax - cx) * (py - cy)) / den
            w = 1 - u - v
            e = -1e-9
            inside = (u >= e) & (v >= e) & (w >= e) & (ci >= 0) & (ci < nx) & (cj >= 0) & (cj < ny)
            z = u * az + v * bz + w * cz
            np.maximum.at(top, (cj * nx + ci)[inside], z[inside])
        b *= 2
    top[np.isinf(top)] = np.nan
    return top.reshape(ny, nx)[::-1]


def holes(top, cell, share=HOLE_SHARE):
    """Cells with no ground and ground on at least `share` of the cells within HOLE_R."""
    have = np.isfinite(top).astype(float)
    r = max(1, int(round(HOLE_R / cell)))
    pad = np.pad(have, r)
    acc = np.zeros_like(have)
    n = 0
    for dj in range(-r, r + 1):
        for di in range(-r, r + 1):
            if di * di + dj * dj > r * r:
                continue
            acc += pad[r + dj : r + dj + have.shape[0], r + di : r + di + have.shape[1]]
            n += 1
    return (have == 0) & (acc / n >= share)


def steps(top, limit, lidar=None):
    """Cells beside a jump of more than `limit` metres to a neighbour (right or below) that the
    LiDAR does not have; the height of the jump less the LiDAR's on each flagged cell."""
    out = np.zeros(top.shape, bool)
    size = np.zeros(top.shape)
    for dj, di in ((0, 1), (1, 0)):
        a = top[: top.shape[0] - dj, : top.shape[1] - di]
        b = top[dj:, di:]
        d = b - a
        if lidar is not None:
            la = lidar[: top.shape[0] - dj, : top.shape[1] - di]
            lb = lidar[dj:, di:]
            dl = lb - la
            d = np.where(np.isfinite(dl), d - dl, d)
        bad = np.isfinite(d) & (np.abs(d) > limit)
        m = np.abs(np.where(bad, d, 0))
        for sl in (
            (slice(0, top.shape[0] - dj), slice(0, top.shape[1] - di)),
            (slice(dj, None), slice(di, None)),
        ):
            out[sl] |= bad
            size[sl] = np.maximum(size[sl], m)
    return out, size


def clusters(mask):
    """Connected groups (8 neighbours) of True cells: lists of (row, col)."""
    seen = np.zeros(mask.shape, bool)
    groups = []
    for r0, c0 in zip(*np.nonzero(mask), strict=True):
        if seen[r0, c0]:
            continue
        stack, g = [(r0, c0)], []
        seen[r0, c0] = True
        while stack:
            r, c = stack.pop()
            g.append((r, c))
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    rr, cc = r + dr, c + dc
                    if (
                        0 <= rr < mask.shape[0]
                        and 0 <= cc < mask.shape[1]
                        and mask[rr, cc]
                        and not seen[rr, cc]
                    ):
                        seen[rr, cc] = True
                        stack.append((rr, cc))
        groups.append(g)
    return groups


def lidar_grid(path, x0, y0, nx, ny, cell):
    """The LiDAR ground (tools/evidence/fetch.py's lidar.npz: ground, box) at each cell centre."""
    d = np.load(path)
    g, (lx0, _, _, ly1, res) = d["ground"], d["box"]
    xs = x0 + (np.arange(nx) + 0.5) * cell
    ys = y0 + (np.arange(ny)[::-1] + 0.5) * cell
    c = np.floor((xs - lx0) / res).astype(int)
    r = np.floor((ly1 - ys) / res).astype(int)
    out = np.full((ny, nx), np.nan)
    okc, okr = (c >= 0) & (c < g.shape[1]), (r >= 0) & (r < g.shape[0])
    out[np.ix_(okr, okc)] = g[np.ix_(r[okr], c[okc])]
    return out


def fill(a, rounds=40):
    """NaN cells (no ground return: under trees, roofs) take the mean of their measured
    neighbours, ring by ring, so a step is not read against a gap in the LiDAR."""
    a = a.copy()
    for _ in range(rounds):
        miss = ~np.isfinite(a)
        if not miss.any():
            break
        p = np.pad(a, 1, constant_values=np.nan)
        stack = np.stack(
            [
                p[1 + dj : 1 + dj + a.shape[0], 1 + di : 1 + di + a.shape[1]]
                for dj in (-1, 0, 1)
                for di in (-1, 0, 1)
                if dj or di
            ]
        )
        n = np.isfinite(stack).sum(0)
        m = np.where(n > 0, np.nansum(stack, 0) / np.maximum(n, 1), np.nan)
        a[miss & (n > 0)] = m[miss & (n > 0)]
    return a


def check(dump, lidar=None, cell=0.5, step=0.5, sunk=1.0):
    meta = json.loads((dump / "tiles.json").read_text())
    raw = np.fromfile(dump / "tiles.bin", np.float32).reshape(-1, 3, 3)
    x0, y0, x1, y1 = meta["box"]
    nx, ny = int(round((x1 - x0) / cell)), int(round((y1 - y0) / cell))
    keep = [raw[e["offset"] : e["offset"] + e["tris"]] for e in meta["entries"] if is_ground(e)]
    tris = np.concatenate(keep) if keep else np.zeros((0, 3, 3), np.float32)
    top = top_surface(tris, x0, y0, nx, ny, cell)
    lg = lidar_grid(lidar, x0, y0, nx, ny, cell) if lidar else None
    found = []

    def add(kind, mask, size):
        for g in clusters(mask):
            rows, cols = np.array(g).T
            found.append(
                dict(
                    kind=kind,
                    x=round(float(x0 + (cols.mean() + 0.5) * cell), 1),
                    y=round(float(y1 - (rows.mean() + 0.5) * cell), 1),
                    cells=len(g),
                    m2=round(len(g) * cell * cell, 2),
                    dz=round(float(size[rows, cols].max()), 2) if size is not None else None,
                )
            )

    add("hole", holes(top, cell), None)
    st, sz = steps(top, step, fill(lg) if lg is not None else None)
    add("step", st, sz)
    if lg is not None:
        below = lg - top
        add("sunk", np.isfinite(below) & (below > sunk), np.nan_to_num(below))
    found.sort(key=lambda f: -f["cells"])
    return dict(box=[x0, y0, x1, y1], cell=cell, step=step, sunk=sunk, found=found), top


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("dump", type=Path)
    ap.add_argument("--lidar")
    ap.add_argument("--cell", type=float, default=0.5)
    ap.add_argument("--step", type=float, default=0.5)
    ap.add_argument("--sunk", type=float, default=1.0)
    ap.add_argument("--json")
    ap.add_argument("--png")
    a = ap.parse_args(argv)
    out, top = check(a.dump, a.lidar, a.cell, a.step, a.sunk)
    for f in out["found"]:
        print(
            f"{f['kind']:5} at ({f['x']}, {f['y']}): {f['m2']} m2"
            + (f", {f['dz']} m" if f["dz"] else "")
        )
    print(f"ground check: {len(out['found'])} finding(s)")
    if a.json:
        Path(a.json).write_text(json.dumps(out, indent=1))
    if a.png:
        from PIL import Image, ImageDraw

        z = np.nan_to_num(top, nan=np.nanmin(top) if np.isfinite(top).any() else 0)
        lo, hi = np.percentile(z, 2), np.percentile(z, 98)
        g = (np.clip((z - lo) / max(hi - lo, 1e-6), 0, 1) * 200).astype("uint8")
        im = Image.fromarray(np.dstack([g, g, g])).convert("RGB")
        im.putdata(
            [
                (0, 0, 0) if not np.isfinite(v) else p
                for v, p in zip(top.ravel(), im.get_flattened_data(), strict=True)
            ]
        )
        d = ImageDraw.Draw(im)
        col = dict(hole=(255, 0, 255), step=(255, 0, 0), sunk=(0, 160, 255))
        x0, y0, x1, y1 = out["box"]
        for f in out["found"]:
            c, r = (f["x"] - x0) / a.cell, (y1 - f["y"]) / a.cell
            rad = max(3, (f["cells"] ** 0.5))
            d.ellipse([c - rad, r - rad, c + rad, r + rad], outline=col[f["kind"]], width=2)
        im.save(a.png)
    return 1 if out["found"] else 0


if __name__ == "__main__":
    sys.exit(main())
