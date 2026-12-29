"""Fetch free public evidence for one part of the campus, in the model's local frame.

The model frame is metres east and north of E0, N0 in EPSG:6527 (see docs/VIEWER.md). Every output
goes to a data folder OUTSIDE the repository (DATA, default /workspace/data): imagery, rasters and
point clouds are never committed.

usage: python tools/evidence/fetch.py ortho NAME X0 Y0 X1 Y1 [M_PER_PX]   NJ 2020 natural colour
ortho (NJOGIS WMS)
       python tools/evidence/fetch.py lidar NAME X0 Y0 X1 Y1 [CELL_M]     USGS 3DEP point clouds
       (public EPT bucket)
       python tools/evidence/fetch.py scan  NAME X0 Y0 X1 Y1 [CELL_M]     the 2023 LiDAR (USGS
       NJ_NE6County_B23, 13 returns per m2), whole tiles of up to 400 MB kept in DATA/tiles
       python tools/evidence/fetch.py osm   NAME X0 Y0 X1 Y1              OpenStreetMap (Overpass
       API, ODbL)
       python tools/evidence/fetch.py structures NAME X0 Y0 X1 Y1         building outlines with
       their use (USA Structures, FEMA and ORNL, CC BY 4.0), for the buildings OpenStreetMap lacks

Outputs: DATA/NAME/ortho2020.png + ortho2020.json (bounds, metres per pixel),
         DATA/NAME/lidar.npz (points x, y, z, cls, ret, nret; grids dsm, last, ground on CELL_M
         cells),
         scan writes the same lidar.npz (its points alone, `pts` column 6 = 2023) and
         DATA/NAME/intensity2023.png + .json: how bright each 0.2 m of the ground sent the laser
         back, which tells kinds of paving apart,
         DATA/NAME/osm.json (elements with local x, y added to every node),
         DATA/NAME/structures.json ({id: {ring, use, height}}, model metres; no addresses).
Needs pillow; lidar and scan need laspy[lazrs], numpy and pyproj; osm needs pyproj.
"""

import io
import json
import math
import os
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

E0, N0, FT = 575880.0, 738340.0, 3937 / 1200  # model origin (EPSG:6527, ftUS) and metres -> ftUS
WMS = "https://img.nj.gov/imagerywms/Natural2020"
# 3DEP point clouds, newest first. The 2017 cloud ends near the station; the 2014 cloud covers the
# rest.
EPT = os.environ.get(
    "EPT",
    "https://s3-us-west-2.amazonaws.com/usgs-lidar-public/NJ_NW6Co_2017,"
    "https://s3-us-west-2.amazonaws.com/usgs-lidar-public/USGS_Lidar_Point_Cloud_NJ_SdL5_2014_LAS_2015",
).split(",")
SCAN = os.environ.get(
    "SCAN",
    "https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/LPC/Projects/NJ_NE6County_B23/"
    "NJ_NE6Co_{}_B23/LAZ/USGS_LPC_NJ_NE6County_B23_{}.laz",
)
# the tiles that hold the campus and the middle of Bloomfield, by their south-west corners
# (EPSG:6527, 5,000 ft squares), and those that lie in the survey's second part
SCAN_TILES = {
    (570000, 735000): "J5D5",
    (575000, 735000): "J5D6",
    (570000, 715000): "J6B5",
    (575000, 715000): "J6B6",
    (570000, 710000): "J6B9",
    (575000, 710000): "J6B10",
}
SCAN_PART_TWO = {"J6B10"}
# the 2023 survey reads this much higher than the 2017 one on asphalt that has not changed (m)
SCAN_LEVEL = 0.089
OVERPASS = (
    "https://overpass-api.de/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
)
OSM_API = "https://api.openstreetmap.org/api/0.6/map.json"
STRUCTURES = (
    "https://services2.arcgis.com/FiaPA4ga0iQKduv3/arcgis/rest/services/"
    "USA_Structures_View/FeatureServer/0/query"
)
UA = {"User-Agent": "campus-model-evidence/1.0"}
REPO = Path(__file__).resolve().parents[2]


def get(url, data=None, tries=4):
    """GET (or POST when `data` is given) with a few retries; public servers drop requests now and
    then.
    """
    last = None
    for _ in range(tries):
        try:
            return urllib.request.urlopen(
                urllib.request.Request(url, data=data, headers=UA), timeout=180
            ).read()
        except OSError as e:  # URLError and timeouts
            last = e
    raise last


def out_dir(name):
    d = Path(os.environ.get("DATA", "/workspace/data")).resolve() / name
    if REPO in d.parents or d == REPO:
        sys.exit(
            "refusing to write evidence inside the repository: set DATA to a folder outside it"
        )
    d.mkdir(parents=True, exist_ok=True)
    return d


def ortho(name, x0, y0, x1, y1, mpp=0.15):
    """Stitch WMS blocks into one image whose pixel (0, 0) is the north-west corner."""
    from PIL import Image

    w, h = round((x1 - x0) / mpp), round((y1 - y0) / mpp)
    img = Image.new("RGB", (w, h))
    step = 1800
    for j in range(0, h, step):
        for i in range(0, w, step):
            bw, bh = min(step, w - i), min(step, h - j)
            bx0, by1 = x0 + i * mpp, y1 - j * mpp
            box = (
                E0 + bx0 * FT,
                N0 + (by1 - bh * mpp) * FT,
                E0 + (bx0 + bw * mpp) * FT,
                N0 + by1 * FT,
            )
            q = urllib.parse.urlencode(
                dict(
                    SERVICE="WMS",
                    VERSION="1.1.1",
                    REQUEST="GetMap",
                    LAYERS="Natural2020",
                    STYLES="",
                    SRS="EPSG:6527",
                    BBOX=",".join(f"{v:.3f}" for v in box),
                    WIDTH=bw,
                    HEIGHT=bh,
                    FORMAT="image/png",
                )
            )
            img.paste(Image.open(io.BytesIO(get(f"{WMS}?{q}"))).convert("RGB"), (i, j))
    d = out_dir(name)
    img.save(d / "ortho2020.png")
    json.dump(
        dict(x0=x0, y0=y0, x1=x1, y1=y1, mpp=mpp, source=WMS), open(d / "ortho2020.json", "w")
    )
    print("ortho", d / "ortho2020.png", img.size)


def scan_tiles(x0, y0, x1, y1):
    """Names of the 2023 tiles that the box touches, and whether they cover it whole."""
    e0, n0, e1, n1 = E0 + x0 * FT, N0 + y0 * FT, E0 + x1 * FT, N0 + y1 * FT
    names, found = [], 0.0
    for (e, n), name in SCAN_TILES.items():
        wide, high = min(e1, e + 5000) - max(e0, e), min(n1, n + 5000) - max(n0, n)
        if wide > 0 and high > 0:
            names.append(name)
            found += wide * high
    return names, found > 0.9999 * (e1 - e0) * (n1 - n0)


def scan_points(path, x0, y0, x1, y1):
    """The points of one 2023 tile inside the box: columns as `ept_points`, then 2023 and the
    intensity, heights brought to the level of the 2017 survey."""
    import laspy
    import numpy as np

    parts = [np.zeros((0, 8), "f4")]
    with laspy.open(path) as f:
        for las in f.chunk_iterator(4_000_000):
            x, y = (np.asarray(las.x) - E0) / FT, (np.asarray(las.y) - N0) / FT
            m = (x >= x0) & (x < x1) & (y >= y0) & (y < y1)
            if m.any():
                z = np.asarray(las.z)[m] / FT - SCAN_LEVEL
                own = (las.classification, las.return_number, las.number_of_returns)
                year = np.full(int(m.sum()), 2023)
                cols = [np.asarray(c)[m] for c in own]
                bright = np.asarray(las.intensity)[m]
                parts.append(np.stack([x[m], y[m], z, *cols, year, bright], 1).astype("f4"))
    return np.concatenate(parts)


def brightness(p, x0, y0, x1, y1, cell=0.2):
    """The mean intensity of the ground's returns per cell, row 0 at the north edge; an empty cell
    takes the mean of its neighbours, 0 where there is none within a metre."""
    import numpy as np

    nx, ny = round((x1 - x0) / cell), round((y1 - y0) / cell)
    p = p[p[:, 3] == 2]
    col = np.clip(((p[:, 0] - x0) / cell).astype(int), 0, nx - 1)
    row = np.clip(((y1 - p[:, 1]) / cell).astype(int), 0, ny - 1)
    total, n = np.zeros((ny, nx)), np.zeros((ny, nx))
    np.add.at(total, (row, col), p[:, 7])
    np.add.at(n, (row, col), 1)

    def near(a):
        a = np.pad(a, 1)
        return sum(a[i : i + ny, j : j + nx] for i in range(3) for j in range(3))

    grey, seen = total / np.maximum(n, 1), n > 0
    for _ in range(5):  # the lines of the scan lie up to 0.9 m apart
        count = near(seen.astype(float))
        grey = np.where(seen, grey, near(grey * seen) / np.maximum(count, 1))
        seen = seen | (count > 0)
    return grey


def scan(name, x0, y0, x1, y1, cell=0.5):
    """The 2023 LiDAR of the box: `lidar.npz` as `lidar` writes it, and the brightness picture."""
    import numpy as np
    from PIL import Image

    d, tiles = out_dir(name), out_dir("tiles")
    names, whole = scan_tiles(x0, y0, x1, y1)
    if not whole:
        print("scan: the box goes past the tiles of SCAN_TILES; what lies outside stays empty")
    for n in names:
        path = tiles / f"{n}.laz"
        if not path.exists():
            part = path.with_suffix(".part")
            ask = urllib.request.Request(SCAN.format(2 if n in SCAN_PART_TWO else 1, n), headers=UA)
            with urllib.request.urlopen(ask, timeout=180) as r, open(part, "wb") as f:
                while block := r.read(1 << 20):
                    f.write(block)
            part.rename(path)
    p = np.concatenate([scan_points(tiles / f"{n}.laz", x0, y0, x1, y1) for n in names])
    grey = np.clip(brightness(p, x0, y0, x1, y1), 0, 65535)
    top = float(np.percentile(grey[grey > 0], 99)) if (grey > 0).any() else 1.0
    Image.fromarray((np.clip(grey / top, 0, 1) * 255).astype("u1")).save(d / "intensity2023.png")
    where = dict(x0=x0, y0=y0, x1=x1, y1=y1, mpp=0.2, white=top, source=SCAN)
    json.dump(where, open(d / "intensity2023.json", "w"))
    grids(d, p[:, :7], x0, y0, x1, y1, cell)


def ept_points(src, x0, y0, x1, y1):
    """Points of one EPT dataset inside the box: columns x, y, z, class, return, returns (model
    metres).
    """
    import laspy
    import numpy as np
    from pyproj import CRS, Transformer

    ept = json.loads(get(src + "/ept.json"))
    b = ept["bounds"]
    crs = CRS.from_user_input(ept["srs"].get("wkt") or "EPSG:" + ept["srs"]["horizontal"])
    to_sp = Transformer.from_crs(crs, 6527, always_xy=True).transform
    to_src = Transformer.from_crs(6527, crs, always_xy=True).transform
    cx, cy = to_src(
        [E0 + x * FT for x in (x0, x1, x0, x1)], [N0 + y * FT for y in (y0, y0, y1, y1)]
    )
    q = (min(cx) - 5, max(cx) + 5, min(cy) - 5, max(cy) + 5)
    nodes = []

    def walk(key):
        for k, n in json.loads(get(f"{src}/ept-hierarchy/{key}.json")).items():
            depth, i, j, _ = map(int, k.split("-"))
            s = (b[3] - b[0]) / 2**depth
            if (
                b[0] + (i + 1) * s < q[0]
                or b[0] + i * s > q[1]
                or b[1] + (j + 1) * s < q[2]
                or b[1] + j * s > q[3]
            ):
                continue
            if n == -1:
                walk(k)
            elif n > 0:
                nodes.append(k)

    walk("0-0-0-0")
    parts = [np.zeros((0, 6), "f4")]
    with ThreadPoolExecutor(8) as ex:
        for las in ex.map(lambda k: laspy.read(io.BytesIO(get(f"{src}/ept-data/{k}.laz"))), nodes):
            e, n = to_sp(np.asarray(las.x), np.asarray(las.y))
            x, y = (e - E0) / FT, (n - N0) / FT
            m = (x >= x0) & (x < x1) & (y >= y0) & (y < y1)
            if m.any():
                parts.append(
                    np.stack(
                        [
                            x[m],
                            y[m],
                            np.asarray(las.z)[m],
                            np.asarray(las.classification)[m],
                            np.asarray(las.return_number)[m],
                            np.asarray(las.number_of_returns)[m],
                        ],
                        1,
                    )
                )
    return np.concatenate(parts).astype("f4")


def lidar(name, x0, y0, x1, y1, cell=0.5):
    """Stream the EPT nodes that touch the box; keep the points and three height grids.

    Each 10 m block takes its points from the first dataset (newest) that has ground returns there,
    so
    surveys of different years are not mixed inside one block. `pts` column 6 is the dataset index.
    """
    import numpy as np

    bx, by = math.ceil((x1 - x0) / 10), math.ceil((y1 - y0) / 10)
    taken = np.zeros((by, bx), bool)
    keep = []
    for si, src in enumerate(EPT):
        p = ept_points(src, x0, y0, x1, y1)
        bi = np.clip(((p[:, 0] - x0) / 10).astype(int), 0, bx - 1)
        bj = np.clip(((y1 - p[:, 1]) / 10).astype(int), 0, by - 1)
        has = np.zeros((by, bx), bool)
        has[bj, bi] = True  # any return: under a wide roof a block has no ground returns at all
        use = ~taken[bj, bi] & has[bj, bi]
        keep.append(np.column_stack([p[use], np.full(int(use.sum()), si, "f4")]))
        print(
            "lidar",
            src.rsplit("/", 1)[-1],
            len(p),
            "points in the box,",
            int(use.sum()),
            "kept,",
            int((has & ~taken).sum()),
            "blocks",
        )
        taken |= has
    print("lidar: blocks without points", int((~taken).sum()))
    grids(out_dir(name), np.concatenate(keep), x0, y0, x1, y1, cell)


def grids(d, p, x0, y0, x1, y1, cell):
    """Writes the points `p` and their three height grids to lidar.npz in the folder `d`."""
    import numpy as np

    nx, ny = round((x1 - x0) / cell), round((y1 - y0) / cell)
    x, y, z, c = p[:, 0], p[:, 1], p[:, 2], p[:, 3]
    col = np.clip(((x - x0) / cell).astype(int), 0, nx - 1)
    row = np.clip(
        ((y1 - y) / cell).astype(int), 0, ny - 1
    )  # row 0 is the north edge, like the ortho
    ok = (c != 7) & (c != 18)  # not noise
    dsm = np.full((ny, nx), np.nan, "f4")
    last = np.full((ny, nx), np.nan, "f4")
    np.fmax.at(dsm, (row[ok], col[ok]), z[ok])
    lr = ok & (p[:, 4] == p[:, 5])
    np.fmax.at(last, (row[lr], col[lr]), z[lr])
    g = c == 2
    gs, gn = np.zeros((ny, nx), "f4"), np.zeros((ny, nx), "f4")
    np.add.at(gs, (row[g], col[g]), z[g])
    np.add.at(gn, (row[g], col[g]), 1)
    ground = np.where(gn > 0, gs / np.maximum(gn, 1), np.nan).astype("f4")
    np.savez_compressed(
        d / "lidar.npz",
        pts=p,
        dsm=dsm,
        last=last,
        ground=ground,
        box=np.array([x0, y0, x1, y1, cell]),
    )
    print(
        "lidar",
        d / "lidar.npz",
        len(p),
        "points,",
        f"{len(p) / ((x1 - x0) * (y1 - y0)):.1f} per m2, ground cells",
        f"{100 * float((gn > 0).mean()):.0f}%",
    )


def osm(name, x0, y0, x1, y1):
    """Everything OpenStreetMap maps in the box, with each node's position in the model frame."""
    from pyproj import Transformer

    to_ll = Transformer.from_crs(6527, 4326, always_xy=True).transform
    to_sp = Transformer.from_crs(4326, 6527, always_xy=True).transform
    lon, lat = to_ll(
        [E0 + x * FT for x in (x0, x1, x0, x1)], [N0 + y * FT for y in (y0, y0, y1, y1)]
    )
    box = f"{min(lat)},{min(lon)},{max(lat)},{max(lon)}"
    query = (
        f"[out:json][timeout:90];(node({box});way({box});relation({box}););out body;>;out skel qt;"
    )
    body, data = urllib.parse.urlencode({"data": query}).encode(), None
    for server in OVERPASS:  # public Overpass servers are often busy: try the next one
        try:
            data = json.loads(get(server, data=body, tries=2))
            break
        except (OSError, ValueError) as e:
            print("overpass", server, "failed:", e)
    if data is None:  # the OpenStreetMap API serves the same elements for a small box
        data = json.loads(get(f"{OSM_API}?bbox={min(lon)},{min(lat)},{max(lon)},{max(lat)}"))
    for el in data["elements"]:
        if el["type"] == "node":
            e, n = to_sp(el["lon"], el["lat"])
            el["x"], el["y"] = round((e - E0) / FT, 3), round((n - N0) / FT, 3)
    d = out_dir(name)
    json.dump(data, open(d / "osm.json", "w"))
    print(
        "osm", d / "osm.json", len(data["elements"]), "elements (ODbL, OpenStreetMap contributors)"
    )


def structures(name, x0, y0, x1, y1):
    """The outlines of USA Structures that touch the box, by their build id, with the kind of use
    and the height in metres that the data set gives."""
    corners = {
        "xmin": E0 + x0 * FT,
        "ymin": N0 + y0 * FT,
        "xmax": E0 + x1 * FT,
        "ymax": N0 + y1 * FT,
    }
    ask = {"where": "1=1", "geometry": json.dumps(corners), "geometryType": "esriGeometryEnvelope",
           "inSR": 6527, "outSR": 6527, "spatialRel": "esriSpatialRelIntersects", "f": "json",
           "outFields": "BUILD_ID,OCC_CLS,PRIM_OCC,HEIGHT",
           "orderByFields": "BUILD_ID"}  # fmt: skip
    out, more = {}, True
    while more:
        page = ask | {"resultOffset": len(out)}
        data = json.loads(get(STRUCTURES, data=urllib.parse.urlencode(page).encode()))
        if "error" in data:
            raise OSError(data["error"])
        for f in data["features"]:
            a = f["attributes"]
            ring = max(f["geometry"]["rings"], key=len)
            out[a["BUILD_ID"]] = {
                "ring": [[round((e - E0) / FT, 2), round((n - N0) / FT, 2)] for e, n in ring],
                "use": [a["OCC_CLS"], a["PRIM_OCC"]], "height": a["HEIGHT"]}  # fmt: skip
        more = data.get("exceededTransferLimit", False) and data["features"]
    d = out_dir(name)
    json.dump(out, open(d / "structures.json", "w"))
    print("structures", d / "structures.json", len(out), "outlines (FEMA, ORNL, CC BY 4.0)")


if __name__ == "__main__":
    kinds = {"ortho": ortho, "lidar": lidar, "scan": scan, "osm": osm, "structures": structures}
    if len(sys.argv) < 7 or sys.argv[1] not in kinds:
        sys.exit(__doc__)
    kind, name = sys.argv[1], sys.argv[2]
    nums = [float(v) for v in sys.argv[3:]]
    kinds[kind](name, *nums)
