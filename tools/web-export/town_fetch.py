"""The free data that town.py and landcover.py read, over the 4 km square round the campus:
  OUT/osm/map_<i>_<j>.osm   OpenStreetMap (ODbL), 5 x 5 extracts of the map service, one at a time
  OUT/footprints.geojsonl   Microsoft Global ML Building Footprints (ODbL) with their estimated heights, a GeoJSON line each
What is there already is not fetched again. The laser scan's grids are ndsm_ept.py's.

usage: python town_fetch.py OUT      (a folder outside the repository: nothing of this is committed)
Run with a Python that has numpy and pyproj.
"""

import csv
import gzip
import io
import math
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
from osm_read import E0, FT, N0
from pyproj import Transformer

HALF, SPLIT, ZOOM = 2010.0, 5, 9  # metres; extracts along a side; the zoom of the footprints' files
UA = {"User-Agent": "map-extract/1.0"}
MAP = "https://api.openstreetmap.org/api/0.6/map?bbox="
LINKS = "https://minedbuildings.z5.web.core.windows.net/global-buildings/dataset-links.csv"


def fetch(url, tries=4):
    for k in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180)
        except OSError as e:
            if k == tries - 1:
                raise
            print("again in a while:", e, flush=True)
            time.sleep(20 * (k + 1))


def box():
    """The square's west, south, east and north end in degrees."""
    to = Transformer.from_crs(6527, 4326, always_xy=True).transform
    v = np.linspace(-HALF, HALF, 40)
    x, y = (
        np.concatenate([v, v, v * 0 - HALF, v * 0 + HALF]),
        np.concatenate([v * 0 - HALF, v * 0 + HALF, v, v]),
    )
    lon, lat = to(E0 + x / FT, N0 + y / FT)
    return lon.min(), lat.min(), lon.max(), lat.max()


def quadkey(lon, lat):
    x = int((lon + 180) / 360 * 2**ZOOM)
    s = math.sin(math.radians(lat))
    y = int((0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * 2**ZOOM)
    return "".join(str((x >> i & 1) + 2 * (y >> i & 1)) for i in reversed(range(ZOOM)))


def osm(out, b):
    out.mkdir(parents=True, exist_ok=True)
    w, h = (b[2] - b[0]) / SPLIT, (b[3] - b[1]) / SPLIT
    for i in range(SPLIT):
        for j in range(SPLIT):
            f = out / f"map_{i}_{j}.osm"
            if f.exists():
                continue
            q = (b[0] + w * i, b[1] + h * j, b[0] + w * (i + 1), b[1] + h * (j + 1))
            f.write_bytes(fetch(MAP + ",".join(f"{v:.6f}" for v in q)).read())
            print(f, f.stat().st_size, flush=True)
            time.sleep(3)  # the service is shared


def footprints(out, b):
    if out.exists():
        return
    keys = {quadkey(lon, lat) for lon in (b[0], b[2]) for lat in (b[1], b[3])}
    rows = csv.DictReader(io.TextIOWrapper(fetch(LINKS)))
    urls = [r["Url"] for r in rows if r["Location"] == "UnitedStates" and r["QuadKey"] in keys]
    kept = []
    for url in urls:
        for line in io.TextIOWrapper(gzip.GzipFile(fileobj=fetch(url)), encoding="utf-8"):
            at = line.find("[[[")
            if at < 0 or line[at + 3] == "[":
                continue
            lon, lat = map(float, line[at + 3 : line.index("]", at)].split(","))
            if b[0] < lon < b[2] and b[1] < lat < b[3]:
                kept.append(line.strip())
    out.write_text("\n".join(kept) + "\n")
    print(out, len(kept), "footprints")


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    osm(folder / "osm", box())
    footprints(folder / "footprints.geojsonl", box())
