"""Fetch the open data the skyline is built from, into a folder outside the repository.

    python3 tools/skyline/fetch.py OUT_DIR

- parts.parquet, buildings.parquet: building parts and buildings of the Overture Maps Foundation
  (mostly OpenStreetMap, ODbL): outlines, heights, roof shapes, colours and materials
- plain.parquet: the lower buildings of New Jersey's side of it that are large, for the plain
  between the campus and the towers
- roads.parquet: the main roads of the same map, for the street lamps, and every street of the
  ridge in front of the towers
- streets.parquet: New Jersey's small streets and the aisles of its car parks, for the rows of
  houses and trees and their lamps
- poles.parquet: its pylons, water towers and bell towers
- nyc.json: New York City's building footprints (NYC Open Data 5zhs-2jue) over 60 m: roof height,
  ground height and year
- ground.tif: bare-earth heights (USGS 3DEP) on a 50 m grid
- lots.json: New York City's tax lots (PLUTO, 64uk-42ks) with 10 floors or more: building class
  and year
- obstacles.json: the FAA's Digital Obstacle File (public domain): measured tops of towers and
  masts over the sea, and the aviation lights they carry
- aerial.png, aerial.json: New Jersey's 2020 orthophotograph at 4 m, for the tones of the roofs

Files that are there already are kept. No key is needed; the Overture bucket is public and read
without one. Needs duckdb and Pillow.
"""

from __future__ import annotations

import csv
import io
import json
import os
import sys
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

RELEASE = "2026-12-16.0"
BOX = WEST, EAST, SOUTH, NORTH = -74.26, -73.88, 40.60, 40.90  # degrees: Newark to Queens
RIDGE = -74.11, -73.99, 40.73, 40.84  # degrees: the Palisades, North Bergen to Jersey City
LOW = 18  # metres, or 6 floors: the lowest building worth reading
BLANK = 400  # square metres: a building without a height is read from this size (see towers.json)
SODA = "https://data.cityofnewyork.us/resource/"
FAA = "https://aeronav.faa.gov/Obst_Data/DAILY_DOF_CSV.ZIP"
DEM = "https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage"
OVERTURE = f"s3://overturemaps-us-west-2/release/{RELEASE}/theme="

JERSEY = "bbox.xmin < -73.99"
LARGE = 450  # square metres: the smallest building of the plain worth reading

LOOK = "roof_shape, roof_height, roof_direction, roof_color, facade_color, facade_material"
AREA = "ST_Area(geometry) * 111320 * 84400"
BUILDING = f"id, names.primary AS name, subtype, class, has_parts, height, num_floors, {LOOK}"
FILES = {  # file: theme and type, columns, rows
    "parts.parquet": (
        "buildings/type=building_part",
        f"id, building_id, names.primary AS name, height, min_height, {LOOK}",
        "true",
    ),
    "buildings.parquet": (
        "buildings/type=building",
        BUILDING,
        f"has_parts OR height >= {LOW} OR num_floors >= 6 OR (height IS NULL"
        f" AND num_floors IS NULL AND {AREA} > {BLANK})",
    ),
    "plain.parquet": (
        "buildings/type=building",
        BUILDING,
        f"{JERSEY} AND ({AREA} > {LARGE} OR num_floors > 3 OR height > 14)",
    ),
    "roads.parquet": (
        "transportation/type=segment",
        "class",
        "class IN ('motorway', 'trunk', 'primary', 'secondary', 'tertiary') OR (class ="
        " 'residential' AND bbox.xmin > {} AND bbox.xmax < {} AND bbox.ymin > {}"
        " AND bbox.ymax < {})".format(*RIDGE),
    ),
    "streets.parquet": (
        "transportation/type=segment",
        "class",
        f"{JERSEY} AND (class IN ('residential', 'unclassified', 'living_street')"
        " OR subclass = 'parking_aisle')",
    ),
    "poles.parquet": (
        "base/type=infrastructure",
        "id, names.primary AS name, class, height",
        f"{JERSEY} AND class IN ('power_tower', 'water_tower', 'bell_tower')",
    ),
}
AERIAL = "https://img.nj.gov/imagerywms/Natural2020"
AERIAL_BOX = -1500, -18000, 21700, 3400  # west, south, east, north in the model's frame, metres
PIXEL, BLOCK = 4.0, 1450  # metres; pixels asked for at a time


def overture(out: Path) -> None:
    """The box's buildings, building parts, streets and pylons, one parquet file each."""
    import duckdb

    for key in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN"):
        os.environ.pop(key, None)  # the bucket refuses a signed request it does not know
    con = duckdb.connect()
    con.execute(f"SET home_directory='{out}'; INSTALL httpfs; LOAD httpfs; INSTALL spatial")
    con.execute("LOAD spatial; SET s3_region='us-west-2'; SET threads=2; SET memory_limit='1200MB'")
    for name, (kind, columns, rows) in FILES.items():
        if (out / name).exists():
            continue
        con.execute(
            f"""COPY (SELECT {columns}, ST_AsWKB(geometry) AS wkb
            FROM read_parquet('{OVERTURE}{kind}/*', hive_partitioning=1)
            WHERE bbox.xmin > {WEST} AND bbox.xmax < {EAST} AND bbox.ymin > {SOUTH}
              AND bbox.ymax < {NORTH} AND ({rows})) TO '{out / name}' (FORMAT PARQUET)"""
        )


def soda(table: str, **query: str) -> list[dict]:
    """Rows of an NYC Open Data table."""
    url = SODA + table + ".json?" + urllib.parse.urlencode({f"${k}": v for k, v in query.items()})
    with urllib.request.urlopen(url, timeout=100) as answer:
        return json.load(answer)


def nyc() -> list[dict]:
    fields = "the_geom,bin,construction_year,ground_elevation,height_roof,mappluto_bbl"
    return soda("5zhs-2jue", select=fields, where="height_roof >= 197", limit="6000")


def lots() -> list[dict]:
    fields = "bbl,bldgclass,yearbuilt,numfloors,latitude,longitude"
    return soda("64uk-42ks", select=fields, where="numfloors >= 10", limit="20000")


def ground(path: Path) -> None:
    query = {
        "bbox": f"{WEST},{SOUTH},{EAST},{NORTH}",
        "bboxSR": 4326,
        "imageSR": 4326,
        "size": "640,660",
        "format": "tiff",
        "pixelType": "F32",
        "interpolation": "RSP_BilinearInterpolation",
        "f": "image",
    }
    with urllib.request.urlopen(DEM + "?" + urllib.parse.urlencode(query), timeout=100) as answer:
        path.write_bytes(answer.read())


def obstacles() -> list[dict]:
    """The obstacle file's rows in the box, heights in metres over the ground and over the sea.
    `planned`: nobody has seen it yet, so it may not be built."""
    with urllib.request.urlopen(FAA, timeout=100) as answer:
        pack = zipfile.ZipFile(io.BytesIO(answer.read()))
    rows = []
    with pack.open("DOF.CSV") as raw:
        for r in csv.DictReader(io.TextIOWrapper(raw, "latin1")):
            lat, lon = float(r["LATDEC"]), float(r["LONDEC"])
            if WEST < lon < EAST and SOUTH < lat < NORTH:
                rows.append(
                    {
                        "id": r["OAS"],
                        "lat": lat,
                        "lon": lon,
                        "type": r["TYPE"].strip(),
                        "agl": round(int(r["AGL"]) * 0.3048, 1),
                        "amsl": round(int(r["AMSL"]) * 0.3048, 1),
                        "light": r["LIGHTING"].strip(),
                        "paint": r["MARKING"].strip(),
                        "accuracy": r["ACCURACY"].strip(),
                        "planned": r["VERIFIED STATUS"].strip() != "O",
                    }
                )
    return rows


def aerial(out: Path) -> None:
    """The state's picture of its ground, block by block, its first pixel the north-west corner."""
    from PIL import Image

    west, south, east, north = AERIAL_BOX
    foot = 3937 / 1200
    wide, high = round((east - west) / PIXEL), round((north - south) / PIXEL)
    picture = Image.new("RGB", (wide, high))
    for j in range(0, high, BLOCK):
        for i in range(0, wide, BLOCK):
            w, h = min(BLOCK, wide - i), min(BLOCK, high - j)
            x, y = west + i * PIXEL, north - j * PIXEL
            box = x, y - h * PIXEL, x + w * PIXEL, y
            box = [v * foot + (575880, 738340)[k % 2] for k, v in enumerate(box)]
            query = {
                "SERVICE": "WMS",
                "VERSION": "1.1.1",
                "REQUEST": "GetMap",
                "LAYERS": "Natural2020",
                "STYLES": "",
                "SRS": "EPSG:6527",
                "BBOX": ",".join(f"{v:.3f}" for v in box),
                "WIDTH": w,
                "HEIGHT": h,
                "FORMAT": "image/png",
            }
            url = AERIAL + "?" + urllib.parse.urlencode(query)
            with urllib.request.urlopen(url, timeout=170) as answer:
                picture.paste(Image.open(io.BytesIO(answer.read())).convert("RGB"), (i, j))
    picture.save(out / "aerial.png")
    told = {"west": west, "north": north, "pixel": PIXEL, "source": AERIAL}
    (out / "aerial.json").write_text(json.dumps(told) + "\n")


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    overture(out)
    if not (out / "ground.tif").exists():
        ground(out / "ground.tif")
    if not (out / "aerial.json").exists():
        aerial(out)
    for name, get in {"nyc": nyc, "lots": lots, "obstacles": obstacles}.items():
        path = out / f"{name}.json"
        if not path.exists():
            path.write_text(json.dumps(get()) + "\n")
        print(f"{path}: {len(json.loads(path.read_text()))} rows")


if __name__ == "__main__":
    main()
