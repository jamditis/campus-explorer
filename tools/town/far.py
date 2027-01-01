"""The country round a place, to 1.8 km: ground, main streets, river, parks and every building
as a plain body, so that the streets do not end at a void.

usage: python tools/town/far.py PLACE_DIR EVIDENCE_DIR     (reads EVIDENCE_DIR/far/*.osm, writes
PLACE_DIR/far.json)
`python tools/town/far.py PLACE_DIR EVIDENCE_DIR lanes` writes only the streets beside the town new.
EVIDENCE_DIR/far/houses.json, if it is there, gives the buildings in the place of the map's: what
tools/evidence/fetch.py structures writes.

Outlines from OpenStreetMap, ground from the USGS 3DEP elevation model. Heights of buildings from
their OpenStreetMap tags; without a tag a usual height for the use and size (UNVERIFIED).
"""

import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import plan
import shapely
from pyproj import Transformer
from shapely.geometry import LineString, box
from shapely.ops import unary_union

DEM = "https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/getSamples"
REACH, STEP = 1800, 120
WIDE = {"motorway": 15, "motorway_link": 7, "trunk": 14, "primary": 14, "secondary": 13,
        "tertiary": 11, "primary_link": 7, "residential": 9}  # fmt: skip
MAIN = {"motorway", "motorway_link", "trunk", "primary", "secondary", "tertiary", "primary_link"}


LANES, NEAR = {"residential", "unclassified", "living_street", "secondary_link"} | MAIN, 400


def lanes(ways, core):
    """[(kind, line)] of the streets outside `core` up to `NEAR` metres from it: those that leave
    the town go on there (outskirts.py)."""
    out, ring = [], core.buffer(NEAR, join_style="mitre").difference(core)
    for p, t in ways.values():
        if t.get("highway") not in LANES or t.get("tunnel") == "yes" or len(p) < 2:
            continue
        rest = LineString(p).intersection(ring)
        for g in getattr(rest, "geoms", [rest]):
            if g.geom_type == "LineString" and g.length > 1:
                line = [[round(a, 1), round(b, 1)] for a, b in g.simplify(0.3).coords]
                out.append([t["highway"], line])
    return sorted(out)


def samples(points, origin, cache):
    """Ground heights in metres at (x, y) of the plan's frame, kept in `cache`."""
    if cache.exists():
        return json.loads(cache.read_text())
    e0, n0 = origin[0] + plan.E0 / plan.FT, origin[1] + plan.N0 / plan.FT
    to = Transformer.from_crs(6527, 4326, always_xy=True).transform
    out = []
    for i in range(0, len(points), 400):
        part = [to((x + e0) * plan.FT, (y + n0) * plan.FT) for x, y in points[i : i + 400]]
        geometry = {"points": [[round(a, 6), round(b, 6)] for a, b in part],
                    "spatialReference": {"wkid": 4326}}  # fmt: skip
        form = urllib.parse.urlencode(
            {"geometry": json.dumps(geometry), "geometryType": "esriGeometryMultipoint",
             "returnFirstValueOnly": "true", "f": "json"}).encode()  # fmt: skip
        req = urllib.request.Request(DEM, data=form, headers={"User-Agent": "places-builder/1.0"})
        with urllib.request.urlopen(req, timeout=90) as r:
            got = {s["locationId"]: s["value"] for s in json.loads(r.read())["samples"]}
        out += [
            float(got[k]) if got.get(k, "NoData") != "NoData" else None for k in range(len(part))
        ]
        time.sleep(1)
    cache.write_text(json.dumps(out))
    return out


def height(t, size):
    for key, k, more in (("height", 1.0, 0.0), ("building:levels", 3.4, 1.0)):
        try:
            return float(t[key].split()[0].rstrip("m")) * k + more
        except (KeyError, ValueError):
            pass
    use = t.get("building", "house")
    if use in ("house", "detached", "terrace", "semidetached_house", "garage", "shed", "garages"):
        return 9.0 if size > 60 else 3.5
    if use in ("apartments", "dormitory", "hospital"):
        return 16.0
    return 9.5 if size < 600 else 8.0 if use in ("industrial", "warehouse") else 11.0


def main(folder, evidence, only=None):
    where, out, ev = plan.read_place(folder), Path(folder) / "far.json", Path(evidence)
    ways, rels, _ = plan.read_osm(ev / "far", where["origin"])
    core = box(*where["box"])
    if only == "lanes":
        data = json.loads(out.read_text()) | {"lanes": lanes(ways, core)}
        out.write_text(json.dumps(data, separators=(",", ":")))
        print(len(data["lanes"]), "streets beside the town")
        return
    x0, y0, x1, y1 = where["box"]
    reach = core.buffer(REACH, quad_segs=4)
    nx, ny = [round((b - a + 2 * REACH) / STEP) + 1 for a, b in ((x0, x1), (y0, y1))]
    grid = [(x0 - REACH + i * STEP, y0 - REACH + j * STEP) for j in range(ny) for i in range(nx)]
    z = samples(grid, where["origin"], ev / "far" / "dem.json")

    def union(want):
        return unary_union([q for _, q, t in plan.areas(ways, rels, want)]).intersection(reach)

    river = union(lambda t: t.get("natural") == "water" or t.get("waterway") == "riverbank")
    green = union(lambda t: t.get("leisure") in ("park", "pitch", "golf_course", "garden")
                  or t.get("landuse") in ("grass", "cemetery", "recreation_ground", "forest")
                  or t.get("natural") in ("wood", "scrub", "grassland"))  # fmt: skip
    roads = unary_union([LineString(p).buffer(WIDE[t["highway"]] / 2, cap_style="flat", quad_segs=1)
                         for p, t in ways.values() if t.get("highway") in MAIN and len(p) > 1
                         and t.get("tunnel") != "yes"]).intersection(reach)  # fmt: skip
    rows, houses = [], ev / "far" / "houses.json"
    built = plan.areas(ways, rels, lambda t: t.get("building", "no") not in ("no", "roof"))
    if houses.exists():  # a town of houses, which the map has only in part: USA Structures
        dx, dy = where["origin"]
        built = [
            (
                k,
                shapely.Polygon([(a - dx, b - dy) for a, b in v["ring"]]).buffer(0),
                {"height": str(v["height"])} if v["height"] else {},
            )
            for k, v in json.loads(houses.read_text()).items()
            if len(v["ring"]) > 3
        ]
    for _, q, t in built:
        for g in getattr(q, "geoms", [q]):
            c = g.centroid
            if g.area < 45 or core.contains(c) or not reach.contains(c):
                continue
            r = g.minimum_rotated_rectangle
            s = r if r.area * 0.72 < g.area else g.simplify(2.5)
            if s.is_empty or s.geom_type != "Polygon":
                continue
            ring = shapely.geometry.polygon.orient(shapely.Polygon(s.exterior)).exterior.coords[:-1]
            rows.append([[[round(a, 1), round(b, 1)] for a, b in ring],
                         round(height(t, g.area), 1)])  # fmt: skip
    slim = lambda g: plan.rounded(g.difference(core).simplify(1.2), 1)  # noqa: E731
    data = dict(reach=REACH, step=STEP, nx=nx, ny=ny, z=z, river=slim(river),
                green=slim(green.difference(river)), road=slim(roads), buildings=rows,
                lanes=lanes(ways, core))  # fmt: skip
    out.write_text(json.dumps(data, separators=(",", ":")))
    print({k: len(v) for k, v in data.items() if hasattr(v, "__len__")}, out.stat().st_size,
          "no height:", sum(v is None for v in z))  # fmt: skip


if __name__ == "__main__":
    main(*sys.argv[1:4])
