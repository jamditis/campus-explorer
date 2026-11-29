"""Build the far view's maps, viewer/canopy.webp and viewer/farcover.webp, and their .json files.

Reads two public-domain NLCD layers from the MRLC GeoServer (WCS 1.0.0, EPSG:3857) and resamples
them onto grids in the model's own frame (Blender x east, y grid north, metres from the EPSG:6527
origin, as in viewer/geo.js) over the same box, so the viewer can look them up from world x and z:

- canopy.webp: the USFS Tree Canopy Cover (percent canopy per 30 m cell) on 60 m cells, bilinear.
  One 8-bit channel, 0 to 100 % as 0 to 255, greyscale WebP.
- farcover.webp: the NLCD 2021 Land Cover (one class per 30 m cell) on 120 m cells, from 8 x 8
  nearest samples each. Red: how built up the cell is, the mean of the developed classes'
  impervious share (DEVELOPED); green: the share of open water. Both in steps of 1/16 (0 to 255),
  lossless WebP: lossy WebP mixes the channels through its colour subsampling.

The viewer puts tree cover where it really is on the far ground and sinks far houses into it, and
colours the far 3DEP ground past the 4 km skirt by how built up it is and where the water is
(docs/VIEWER.md "Far view"). Nothing here is imagery: both layers are modelled classes and
percentages.

Usage (Python with numpy, pyproj, Pillow and tifffile; downloads stay outside the repository):
    python3 tools/farview/build_farview.py --cache /some/dir/outside/the/repo
"""

from __future__ import annotations

import argparse
import io
import json
import urllib.request
from pathlib import Path

import numpy as np
import tifffile
from PIL import Image
from pyproj import Transformer

# WCS 1.0.0: the server's 2.0.1 GetCoverage fails on the canopy coverage's time axis
WCS = "https://www.mrlc.gov/geoserver/wcs"
CANOPY = "mrlc_NLCD-Tree-Canopy_conus_year_data:NLCD-Tree-Canopy_conus_year_data"
LANDCOVER = "mrlc_download:NLCD_2021_Land_Cover_L48"
NATIVE = 38.0  # the coverages' cell in EPSG:3857 units (30 m on the ground at this latitude)
ROOT = Path(__file__).resolve().parents[2]
E0, N0, FT = 575880.0, 738340.0, 1200 / 3937  # model origin (EPSG:6527 ftUS) and ftUS -> m
# the box the far view needs (Blender m): the campus, the ridges round it, east past Manhattan
X0, X1, Y0, Y1 = -10000.0, 21980.0, -20000.0, 10000.0  # whole 60 m cells
CELL = 60.0  # canopy: the near view has real trees; past 1 km a 60 m cell is a few pixels
# land cover: it colours only the ground past 2 km; samples per cell side; levels per share
COVER_CELL, SUB, STEPS = 120.0, 8, 16
WATER = 11
# NLCD developed classes and the middle of their impervious range (open space under 20 %, low 20 to
# 49 %, medium 50 to 79 %, high 80 to 100 %); barren land (quarries, rock, sand) counts as half
# built up
DEVELOPED = {21: 0.1, 22: 0.35, 23: 0.65, 24: 0.9, 31: 0.5}


def fetch(
    cache: Path, name: str, coverage: str, box3857: tuple[float, float, float, float], extra: str
) -> Path:
    """GeoTIFF of a coverage over box3857, cached."""
    path = cache / f"{name}_{'_'.join(str(round(v)) for v in box3857)}.tif"
    if path.exists():
        return path
    x0, y0, x1, y1 = box3857
    w, h = round((x1 - x0) / NATIVE), round((y1 - y0) / NATIVE)
    url = (
        f"{WCS}?service=WCS&version=1.0.0&request=GetCoverage&coverage={coverage}&crs=EPSG:3857"
        f"&bbox={x0},{y0},{x1},{y1}&width={w}&height={h}&format=GeoTIFF{extra}"
    )
    with urllib.request.urlopen(url, timeout=300) as r:
        data = r.read()
    if data[:2] not in (b"II", b"MM"):
        raise SystemExit(f"not a TIFF from the WCS: {data[:300]!r}")
    path.write_bytes(data)
    return path


def raster_pos(
    raster: np.ndarray, box3857: tuple[float, float, float, float], gx: np.ndarray, gy: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Fractional (column, row) in the raster of model-frame points; pixel centres are whole."""
    to_m = Transformer.from_crs("EPSG:6527", "EPSG:3857", always_xy=True)
    mx, my = to_m.transform(E0 + gx / FT, N0 + gy / FT)
    x0, y0, x1, y1 = box3857
    h, w = raster.shape
    return (mx - x0) / (x1 - x0) * w - 0.5, (y1 - my) / (y1 - y0) * h - 0.5


def cells(offset: float = 0.5, cell: float = CELL) -> tuple[np.ndarray, np.ndarray]:
    """Model-frame points at `offset` (0 to 1) across each cell; rows run north (Y1) to south."""
    xs = np.arange(X0, X1 - cell / 2, cell) + offset * cell
    ys = np.arange(Y1, Y0 + cell / 2, -cell) - offset * cell
    return np.meshgrid(xs, ys)


def canopy_share(raster: np.ndarray, box3857: tuple[float, float, float, float]) -> np.ndarray:
    """Canopy share (0 to 1) at each cell centre, bilinear."""
    fc, fr = raster_pos(raster, box3857, *cells())
    h, w = raster.shape
    c0 = np.clip(np.floor(fc).astype(int), 0, w - 2)
    r0 = np.clip(np.floor(fr).astype(int), 0, h - 2)
    tc, tr = np.clip(fc - c0, 0, 1), np.clip(fr - r0, 0, 1)
    v = raster.astype(np.float32)
    v[v > 100] = 0  # no-data (255) and water
    top = v[r0, c0] * (1 - tc) + v[r0, c0 + 1] * tc
    bottom = v[r0 + 1, c0] * (1 - tc) + v[r0 + 1, c0 + 1] * tc
    return (top * (1 - tr) + bottom * tr) / 100


def cover_shares(
    raster: np.ndarray, box3857: tuple[float, float, float, float]
) -> tuple[np.ndarray, np.ndarray]:
    """How built up each COVER_CELL is and its open water share (0 to 1), from SUB x SUB samples."""
    built = np.zeros(cells(cell=COVER_CELL)[0].shape, np.float32)
    water = np.zeros_like(built)
    weight = np.zeros(256, np.float32)
    for k, v in DEVELOPED.items():
        weight[k] = v
    h, w = raster.shape
    for i in range(SUB):
        for j in range(SUB):
            gx, _ = cells((i + 0.5) / SUB, COVER_CELL)
            _, gy = cells((j + 0.5) / SUB, COVER_CELL)
            fc, fr = raster_pos(raster, box3857, gx, gy)
            cls = raster[
                np.clip(np.rint(fr).astype(int), 0, h - 1),
                np.clip(np.rint(fc).astype(int), 0, w - 1),
            ]
            built += weight[cls]
            water += cls == WATER
    n = SUB * SUB
    return built / n, water / n


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--cache", type=Path, required=True, help="folder outside the repository")
    ap.add_argument("--year", type=int, default=2023, help="canopy year (2023)")
    args = ap.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    to_m = Transformer.from_crs("EPSG:6527", "EPSG:3857", always_xy=True)
    corners = [to_m.transform(E0 + x / FT, N0 + y / FT) for x in (X0, X1) for y in (Y0, Y1)]
    pad = 300.0
    box = (
        min(c[0] for c in corners) - pad,
        min(c[1] for c in corners) - pad,
        max(c[0] for c in corners) + pad,
        max(c[1] for c in corners) + pad,
    )

    def read(name: str, coverage: str, extra: str) -> np.ndarray:
        r = tifffile.imread(fetch(args.cache, name, coverage, box, extra))
        return r[..., 0] if r.ndim == 3 else r

    time = f"&time={args.year}-01-01T00:00:00.000Z"
    canopy = canopy_share(read(f"canopy_{args.year}", CANOPY, time), box)
    pct = canopy * 100
    img = Image.fromarray(np.clip(np.rint(pct * 2.55), 0, 255).astype(np.uint8), "L")
    buf = io.BytesIO()
    img.save(buf, "WEBP", quality=80, method=6)
    (ROOT / "viewer" / "canopy.webp").write_bytes(buf.getvalue())
    meta = {
        "source": "USFS Tree Canopy Cover (NLCD), via MRLC; public domain",
        "year": args.year,
        "frame": "Blender metres from the EPSG:6527 origin; x east, y grid north",
        "box": [X0, Y0, X1, Y1],
        "cell": CELL,
        "size": [img.width, img.height],
        "rows": "north to south",
        "value": "canopy percent * 2.55",
        "mean_percent": round(float(pct.mean()), 1),
    }
    (ROOT / "viewer" / "canopy.json").write_text(json.dumps(meta, indent=1) + "\n")
    size = len(buf.getvalue())
    print(f"canopy: {img.width} x {img.height}, mean {pct.mean():.1f} %, {size} bytes")

    nearest = "&interpolation=nearest%20neighbor"
    built, water = cover_shares(read("landcover_2021", LANDCOVER, nearest), box)
    q = np.stack([built, water, np.zeros_like(built)], axis=-1)
    q = np.clip(np.rint(q * STEPS) / STEPS * 255, 0, 255)
    img = Image.fromarray(np.rint(q).astype(np.uint8), "RGB")
    buf = io.BytesIO()
    img.save(buf, "WEBP", lossless=True, quality=100, method=6)
    (ROOT / "viewer" / "farcover.webp").write_bytes(buf.getvalue())
    meta = {
        "source": "NLCD 2021 Land Cover, via MRLC; public domain",
        "year": 2021,
        "frame": "Blender metres from the EPSG:6527 origin; x east, y grid north",
        # whole cells from the north-west corner
        "box": [X0, Y1 - img.height * COVER_CELL, X0 + img.width * COVER_CELL, Y1],
        "cell": COVER_CELL,
        "size": [img.width, img.height],
        "rows": "north to south",
        "channels": {
            "r": "built-up share * 255 (mean impervious share of the developed classes)",
            "g": "open water share * 255",
        },
        "steps": STEPS,
        "developed": {str(k): v for k, v in DEVELOPED.items()},
        "mean": {"built": round(float(built.mean()), 3), "water": round(float(water.mean()), 3)},
    }
    (ROOT / "viewer" / "farcover.json").write_text(json.dumps(meta, indent=1) + "\n")
    shares = f"mean built {built.mean():.3f}, water {water.mean():.3f}"
    print(f"farcover: {img.width} x {img.height}, {shares}, {len(buf.getvalue())} bytes")


if __name__ == "__main__":
    main()
