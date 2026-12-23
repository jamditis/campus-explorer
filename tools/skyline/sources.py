"""Read what fetch.py stored into one list of towers: outlines, heights and parts in the model's
frame (metres; x east, y north, as viewer/geo.js), and what is known of their age and use.

A tower is a dict: id, name, x, y, ground (metres over the sea), height (metres over the ground),
floors, year, use, colour, material, parts. A part: ring, low, top, shape, rise, toward, colour,
material. Needs duckdb, numpy, Pillow, pyproj and shapely.
"""

from __future__ import annotations

import collections
import json
import math
from pathlib import Path

import numpy as np
import shapely
from pyproj import Transformer
from shapely.geometry import shape

FOOT = 0.3048
US_FOOT = 1200 / 3937
SEEN = 0.8  # metres: a part whose outline is smaller than this is left out
# obstacle type: half its width at the foot and at the top, the least height, metres; air
STANDS = {
    "TOWER": (0.9, 0.9, 45.0, 0.0),
    "STACK": (3.2, 2.2, 45.0, 0.0),
    "T-L TWR": (3.0, 0.8, 58.0, 0.6),
}
FAR = 60.0  # metres: a lower one does not show from 10 km
PAINTED, BANDS = {"P", "M"}, 7
PAINT = "#BE5230", "#D6D3CC"  # orange and white, orange at both ends
_grid = Transformer.from_crs(4326, 6527, always_xy=True)


def to_model(lon, lat):
    east, north = _grid.transform(lon, lat)
    return (np.asarray(east) - 575880) * US_FOOT, (np.asarray(north) - 738340) * US_FOOT


def place(geometry):
    """A shapely geometry in degrees, moved into the model's frame."""
    c = shapely.get_coordinates(geometry)
    return shapely.set_coordinates(
        shapely.force_2d(geometry), np.column_stack(to_model(c[:, 0], c[:, 1]))
    ).buffer(0)


class Ground:
    """Bare-earth heights over the sea, from the coarse 3DEP grid of fetch.py. Where the grid lies
    is in the file: the service widens the box it is asked for until its cells are square."""

    def __init__(self, folder: Path):
        from PIL import Image

        with Image.open(Path(folder) / "ground.tif") as image:
            self.z = np.array(image)
            self.step = image.tag_v2[33550][:2]  # degrees to the east and to the south
            self.west, self.north = image.tag_v2[33922][3:5]
        self.back = Transformer.from_crs(6527, 4326, always_xy=True)

    def __call__(self, x, y):
        lon, lat = self.back.transform(
            np.asarray(x) / US_FOOT + 575880, np.asarray(y) / US_FOOT + 738340
        )
        rows, cols = self.z.shape
        i = (self.north - lat) / self.step[1] - 0.5
        j = (lon - self.west) / self.step[0] - 0.5
        i0 = np.clip(np.floor(i).astype(int), 0, rows - 2)
        j0 = np.clip(np.floor(j).astype(int), 0, cols - 2)
        s, t = np.clip(i - i0, 0, 1), np.clip(j - j0, 0, 1)
        z = self.z
        top = z[i0, j0] * (1 - t) + z[i0, j0 + 1] * t
        low = z[i0 + 1, j0] * (1 - t) + z[i0 + 1, j0 + 1] * t
        return np.maximum(top * (1 - s) + low * s, 0.0)


def rows(path: Path) -> list[dict]:
    """A parquet file's rows, with `poly` in the model's frame in place of the stored outline."""
    import duckdb

    cursor = duckdb.connect().execute(f"SELECT * FROM '{path}'")
    names = [d[0] for d in cursor.description]
    out = [dict(zip(names, r, strict=True)) for r in cursor.fetchall()]
    for r in out:
        r["poly"] = place(shapely.from_wkb(r.pop("wkb")))
    return out


def pieces(poly) -> list:
    """The single polygons of a geometry, largest first."""
    found = [g for g in getattr(poly, "geoms", [poly]) if g.geom_type == "Polygon"]
    return sorted((g for g in found if g.area >= SEEN), key=lambda g: -g.area)


def ring(poly) -> list:
    return [tuple(p) for p in shapely.get_coordinates(poly.exterior)[:-1]]


def part(poly, low, top, r) -> dict:
    return {
        "ring": ring(poly),
        "low": low,
        "top": top,
        "shape": r.get("roof_shape") or "flat",
        "rise": r.get("roof_height") or 0.0,
        "toward": r.get("roof_direction"),
        "colour": r.get("facade_color"),
        "material": r.get("facade_material"),
        "roof": r.get("roof_color"),
    }


def parts_of(b: dict, own: list[dict]) -> list[dict]:
    """A building's parts: its mapped parts, and its outline where they leave it without a body."""
    known = [p for p in own if p["height"]]
    for a in [p for p in known if p["poly"].area > 0.9 * b["poly"].area]:
        # the outline mapped as one more part, as tall as the towers that stand in it
        others = [p for p in known if p is not a and p["height"] <= a["height"] + 1]
        if any(p["height"] > 0.9 * a["height"] and not p["min_height"] for p in others):
            if not a["min_height"]:
                known = [p for p in known if p is not a]
    best = max((p["height"] for p in known), default=0.0)
    height = b["height"] or 0.0
    if height > best / 0.9 or not known:
        # a mapped part without a height is the shaft when nothing else reaches the roof
        blank = max((p for p in own if not p["height"]), key=lambda p: p["poly"].area, default=None)
        cover = shapely.union_all([p["poly"] for p in known]) if known else shapely.Polygon()
        rest = b["poly"].difference(cover)
        if blank is not None and blank["poly"].area > 0.15 * b["poly"].area:
            known = known + [{**blank, "height": height}]
        elif rest.area > 0.3 * b["poly"].area:
            known = known + [{**b, "min_height": 0.0, "poly": rest}]
    out = []
    for p in known:
        if p["height"]:
            low = p.get("min_height") or 0.0
            out += [part(g, low, p["height"], p) for g in pieces(p["poly"]) if p["height"] > low]
    return out


def roads(folder: Path, name="roads", rows="true") -> list[np.ndarray]:
    """The main roads (or the `rows` of the small `streets`), each as the corners of its middle
    line."""
    import duckdb

    query = f"SELECT wkb FROM '{Path(folder) / name}.parquet' WHERE {rows}"
    found = shapely.from_wkb([r[0] for r in duckdb.connect().execute(query).fetchall()])
    lon, lat = shapely.get_coordinates(found).T
    corners = np.column_stack(to_model(lon, lat))
    return np.split(corners, np.cumsum(shapely.get_num_coordinates(found))[:-1])


def aerial(folder: Path):
    """The state's aerial photograph: its rows from the north, its corner, metres a dot."""
    from PIL import Image

    told = json.loads((Path(folder) / "aerial.json").read_text())
    Image.MAX_IMAGE_PIXELS = None  # 80 million dots
    with Image.open(Path(folder) / "aerial.png") as image:
        return np.asarray(image.convert("RGB")), told["west"], told["north"], told["pixel"]


def obstacles(folder: Path) -> list[dict]:
    """The FAA's rows with their place in the model's frame."""
    out = json.loads((Path(folder) / "obstacles.json").read_text())
    x, y = to_model([o["lon"] for o in out], [o["lat"] for o in out])
    return [{**o, "x": float(a), "y": float(b)} for o, a, b in zip(out, x, y, strict=True)]


def masts(found: list[dict], towers: list[dict], bars=()) -> list[dict]:
    """The structures of the obstacle file that stand alone in the open: radio towers, chimneys and
    pylons, each as slim parts (STANDS). The FAA measured where they are and how high, and says
    which are painted in bands; how wide they are is UNVERIFIED. `bars`: the crossbars seen in a
    photograph (towers.json)."""
    tree = shapely.STRtree([shapely.Point(t["x"], t["y"]) for t in towers])
    bar = {i: b for b in bars for i in b["ids"]}
    out = []
    for o in found:
        x, y, tall = o["x"], o["y"], o["agl"]
        wide, thin, least, air = STANDS.get(o["type"], (0, 0, 1e9, 0))
        if tall < least or (tall < FAR and math.hypot(x, y) > 10_000):
            continue
        near = tree.query(shapely.box(x - 100, y - 100, x + 100, y + 100))
        if any(towers[i]["height"] > 0.4 * tall for i in near):
            continue
        n = BANDS if o.get("paint") in PAINTED and o["type"] == "TOWER" else 1
        body = [
            strip(x, y, tall * k / n, tall * (k + 1) / n, wide + (thin - wide) * (k + 0.5) / n, air)
            for k in range(n)
        ]
        if n == 1:
            body[0]["strip"] = (wide, thin)
        else:
            for k, p in enumerate(body):
                p["colour"] = PAINT[k % 2]
        if o["id"] in bar:
            b = bar[o["id"]]
            top = tall - b["under"]
            body.append(strip(x, y, top - 0.7, top, b["wide"] / 2))
        t = dict.fromkeys(("name", "floors", "year", "lot", "colour", "material"))
        t |= {"id": o["id"], "x": x, "y": y, "ground": o["amsl"] - tall, "height": tall}
        out.append({**t, "mapped": False, "mast": True, "use": "mast", "parts": body})
    return out


def strip(x, y, low, top, half, air=0.0) -> dict:
    """A slim part: `half` its width to each side, `air` the share one sees through."""
    ring = [(x + a * half, y + b * half) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    out = dict.fromkeys(("toward", "colour", "material", "roof"))
    out |= {"ring": ring, "low": low, "top": top, "shape": "flat", "rise": 0.0}
    return {**out, "strip": (half, half), "air": air}


def _in(box, geometry) -> bool:
    west, east, south, north = box
    c = shape(geometry).centroid
    return west < c.x < east and south < c.y < north


def towers(folder: Path, box, low=False) -> list[dict]:
    """Every building of the box, New York's own heights, ground and years over the map's; with
    `low`, those of the plain as well (plain.parquet)."""
    folder = Path(folder)
    ground = Ground(folder)
    own = collections.defaultdict(list)
    for p in rows(folder / "parts.parquet"):
        own[p["building_id"]].append(p)
    built = rows(folder / "buildings.parquet")
    if low:
        known = {b["id"] for b in built}
        built += [b for b in rows(folder / "plain.parquet") if b["id"] not in known]
    city = [r for r in json.loads((folder / "nyc.json").read_text()) if _in(box, r["the_geom"])]
    lots = {r["bbl"].split(".")[0]: r for r in json.loads((folder / "lots.json").read_text())}

    out, polys = [], []
    for b in built:
        parts = parts_of(b, own.get(b["id"], []))
        if not parts:  # no height at all: heights.py may find one
            parts = [part(g, 0.0, 1.0, b) for g in pieces(b["poly"])[:1]]
        if not parts:
            continue
        c = b["poly"].centroid
        out.append(
            {
                "id": b["id"],
                "name": b["name"],
                "x": c.x,
                "y": c.y,
                "ground": float(ground(c.x, c.y)),
                "height": max(p["top"] for p in parts),
                "mapped": any(p["height"] for p in own.get(b["id"], [])),
                "year": None,
                "lot": None,
                "use": b["class"] or b["subtype"],
                "floors": b["num_floors"],
                "colour": b["facade_color"],
                "material": b["facade_material"],
                "parts": parts,
            }
        )
        polys.append(b["poly"])
    add_city(out, polys, city, lots)
    return out


def add_city(out, polys, city, lots) -> None:
    """New York's own records: year, use, ground and roof height; towers the map does not have.

    The city draws one outline round buildings that share walls, with the tallest one's roof, so a
    roof height goes to a building of the map only where the two outlines are the same."""
    tree = shapely.STRtree(polys)
    gone = set()
    for r in city:
        poly = place(shape(r["the_geom"]))
        top, floor = float(r["height_roof"]) * FOOT, float(r.get("ground_elevation") or 0) * FOOT
        lot = lots.get((r.get("mappluto_bbl") or "").split(".")[0])
        year = int(r["construction_year"]) if r.get("construction_year") else None
        facts = {"year": year, "lot": lot and lot["bldgclass"], "ground": floor}
        near = [(polys[i].intersection(poly).area, i) for i in tree.query(poly) if i not in gone]
        near = [(a, i) for a, i in near if a > 0.4 * min(poly.area, polys[i].area)]
        for a, i in near:
            if a > 0.5 * polys[i].area and not (out[i]["year"] and out[i]["height"] > top + 5):
                out[i].update(facts, bin=r["bin"], roof=top)
        if any(0.85 * top < out[i]["height"] for _, i in near):
            continue  # the map has the tower
        same = [i for a, i in near if a > 0.6 * max(poly.area, polys[i].area)]
        if same and not out[same[0]]["mapped"]:
            out[same[0]]["parts"][0]["top"] = out[same[0]]["height"] = top
        elif not same:
            # a tower the map does not have, or only as the lower houses that stood there
            gone.update(i for a, i in near if a > 0.6 * polys[i].area and not out[i]["mapped"])
            c = poly.centroid
            blank = {"mapped": False, "name": None, "use": None, "colour": None, "material": None}
            parts = [part(g, 0.0, top, {}) for g in pieces(poly)[:1]]
            who = {"id": "nyc-" + r["bin"], "bin": r["bin"], "x": c.x, "y": c.y, "floors": None}
            out.append({**who, **blank, **facts, "height": top, "roof": top, "parts": parts})
    for i in sorted(gone, reverse=True):
        out.pop(i)
