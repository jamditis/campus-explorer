"""The small map's lines (viewer/map-campus.json, viewer/map-bloomfield.json).

Streets, walks, tracks, water, green and building outlines, a file for each place.

    python tools/places/build_map.py CAMPUS_OSM.json BLOOMFIELD_OSM.json

The two files are from `tools/evidence/fetch.py osm` (campus -1800 -1800 1800 1800, Bloomfield
-1700 -8600 1550 -5400). Bloomfield's buildings inside its box come from its plan
(tools/town/bloomfield/plan.json), which its model is built from; every other outline is
OpenStreetMap's (ODbL). Coordinates are quarter metres of the viewer's frame (x east, z south): the
first point of a line, then steps. Needs shapely.
"""

import json
import re
import sys
from pathlib import Path

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import polygonize, unary_union
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parents[2]
UNIT = 4  # steps in a metre
# the kind of a street on the map, and its width in metres where none is on record
# (UNVERIFIED: common local widths)
ROAD = {
    "motorway": (0, 14),
    "trunk": (0, 11),
    "primary": (1, 12),
    "secondary": (1, 11),
    "tertiary": (2, 10),
    "residential": (3, 8.5),
    "unclassified": (3, 8),
    "living_street": (3, 7),
    "service": (4, 5),
}
WALK = {"footway", "path", "pedestrian", "steps", "cycleway"}
GREEN = {
    ("leisure", "park"): 0,
    ("leisure", "garden"): 0,
    ("leisure", "golf_course"): 0,
    ("leisure", "nature_reserve"): 1,
    ("landuse", "grass"): 0,
    ("landuse", "recreation_ground"): 0,
    ("landuse", "cemetery"): 0,
    ("natural", "wood"): 1,
    ("landuse", "forest"): 1,
    ("natural", "scrub"): 1,
    ("leisure", "pitch"): 2,
    ("leisure", "stadium"): 2,
    ("leisure", "track"): 2,
}
# buildings that are open to the public or the university's own: dark on the map, in both places. By
# their kind on record alone; a house or a flat is never one.
PUBLIC = {
    "building": {
        *("university", "college", "dormitory", "school", "library", "church", "government"),
        *("public", "civic", "fire_station", "police_station", "hospital", "train_station"),
    },
    "amenity": {
        *("place_of_worship", "school", "library", "townhall", "courthouse", "police"),
        *("fire_station", "community_centre", "theatre"),
    },
}
# the two boxes in the viewer's frame: what the map can show from anywhere a visitor can stand
BOX = {"campus": (-1750, -1750, 1750, 1750), "bloomfield": (-1550, 5600, 1450, 8450)}
BESIDE = 6  # metres from the point of a building to its outline
TOWN = 7040  # the plan's own middle, south of the campus's


def flat(points):
    """Points in metres as whole steps, or None for a line that shrinks to a point."""
    out, last = [], None
    for x, z in points:
        q = (round(x * UNIT), round(z * UNIT))
        if last is None:
            out += q
        elif q != last:
            out += (q[0] - last[0], q[1] - last[1])
        last = q
    return out if len(out) >= 4 else None


def parts(shape, kind):
    if shape.is_empty:
        return []
    return [g for g in getattr(shape, "geoms", [shape]) if g.geom_type == kind]


class Extract:
    def __init__(self, file):
        elements = json.loads(Path(file).read_text())["elements"]
        self.at = {e["id"]: (e["x"], -e["y"]) for e in elements if e["type"] == "node"}
        # a way that is a part of a relation comes twice, the second time without its tags
        self.way = {}
        for e in elements:
            if e["type"] == "way" and not (e["id"] in self.way and not e.get("tags")):
                self.way[e["id"]] = e
        self.rel = [e for e in elements if e["type"] == "relation"]
        self.nodes = [e for e in elements if e["type"] == "node" and e.get("tags")]

    def line(self, way):
        return [self.at[n] for n in way["nodes"] if n in self.at]

    def lines(self):
        for w in self.way.values():
            pts = self.line(w)
            if len(pts) > 1:
                yield w.get("tags", {}), LineString(pts)

    def areas(self):
        for w in self.way.values():
            pts = self.line(w)
            if len(pts) > 3 and w["nodes"][0] == w["nodes"][-1]:
                yield w.get("tags", {}), Polygon(pts).buffer(0)
        for r in self.rel:
            tags = r.get("tags", {})
            if tags.get("type") != "multipolygon":
                continue
            rings = {"outer": [], "inner": []}
            for m in r["members"]:
                if m["type"] == "way" and m["ref"] in self.way:
                    pts = self.line(self.way[m["ref"]])
                    if len(pts) > 1:
                        rings["inner" if m.get("role") == "inner" else "outer"].append(
                            LineString(pts)
                        )
            shape = {
                k: unary_union(list(polygonize(unary_union(v)))) if v else Polygon()
                for k, v in rings.items()
            }
            yield tags, shape["outer"].difference(shape["inner"])


def number(text):
    m = re.fullmatch(r"(\d+(?:\.\d+)?)( ?m)?", text or "")
    return float(m[1]) if m else None


def draw(name, file, own_names):
    osm, frame = Extract(file), box(*BOX[name])
    out = {
        "box": BOX[name],
        "water": [],
        "green": [],
        "ground": [],
        "roads": [],
        "walks": [],
        "rail": [],
        "buildings": [],
    }
    water, green = [], {0: [], 1: [], 2: []}
    built, plan = [], None

    if name == "bloomfield":
        plan = json.loads((ROOT / "tools/town/bloomfield/plan.json").read_text())
    x0, y0, x1, y1 = plan["box"] if plan else (0, 0, 0, 0)
    inside = box(x0, TOWN - y1, x1, TOWN - y0) if plan else Polygon()

    for tags, area in osm.areas():
        if area.is_empty or not area.intersects(frame):
            continue
        if tags.get("building", "no") != "no":
            if (
                tags["building"] == "roof"
                or tags.get("location") == "underground"
                or inside.contains(area.centroid)
            ):
                continue
            built += [
                (g, any(tags.get(key) in kinds for key, kinds in PUBLIC.items()))
                for g in parts(area, "Polygon")
            ]
        elif tags.get("natural") == "water" or tags.get("waterway") == "riverbank":
            water.append(area)
        elif tags.get("amenity") in ("university", "college"):
            out["ground"] += [
                flat(g.simplify(1).exterior.coords)
                for g in parts(area.intersection(frame), "Polygon")
            ]
        for (key, value), kind in GREEN.items():
            if tags.get(key) == value:
                green[kind].append(area)
                break
    if plan:
        for b in plan["buildings"]:
            shape = unary_union(
                [Polygon([(x, TOWN - y) for x, y in ring]).buffer(0) for ring, _ in b["body"]]
            )
            built += [(g, b["use"] in PUBLIC["building"]) for g in parts(shape, "Polygon")]

    names = [(Point(p["x"], p["z"]), p) for p in own_names]
    tree = STRtree([g for g, _ in built])
    named, inside_one = {}, set()
    for point, place in names:
        if place["kind"] == "station":
            continue
        for i in tree.query(point, predicate="within"):
            named[int(i)] = place
            inside_one.add(place["name"])
    # a building's point can lie just outside its outline: the nearest one without a place is its
    # own (`outlines` in viewer/map-math.js has the same rule)
    for point, place in names:
        if place["kind"] != "building" or place["name"] in inside_one:
            continue
        near = [
            (built[i][0].distance(point), int(i))
            for i in tree.query(point, predicate="dwithin", distance=BESIDE)
            if int(i) not in named
        ]
        if near:
            named[min(near)[1]] = place
    for i, (shape, own) in enumerate(built):
        if shape.area < 18 or not shape.intersects(frame):
            continue
        line = flat(shape.simplify(0.35).exterior.coords[:-1])
        if line:
            out["buildings"].append([1 if own or i in named else 0, round(shape.area), line])

    for tags, line in osm.lines():
        kind = tags.get("highway", "")
        base = kind.removesuffix("_link")
        line = line.intersection(frame)
        if line.is_empty:
            continue
        hidden = (
            tags.get("tunnel", "no") != "no"
            or tags.get("covered") == "yes"
            or tags.get("indoor") == "yes"
        )
        if base in ROAD and not hidden:
            if tags.get("service") in ("driveway", "drive-through", "parking_aisle"):
                continue
            level, wide = ROAD[base]
            if kind != base:
                level, wide = max(level, 2), 6
            lanes = number(tags.get("lanes"))
            wide = number(tags.get("width")) or (lanes * 3.65 if lanes and level < 2 else wide)
            for g in parts(line, "LineString"):
                pts = flat(g.simplify(0.4).coords)
                if pts:
                    out["roads"].append(
                        [level, round(wide, 1), tags.get("name", "") if level < 4 else "", pts]
                    )
        elif (
            kind in WALK
            and not hidden
            and tags.get("footway") not in ("sidewalk", "crossing", "traffic_island")
        ):
            for g in parts(line, "LineString"):
                pts = flat(g.simplify(0.4).coords)
                if pts:
                    out["walks"].append(pts)
        elif (
            tags.get("railway") == "rail"
            and not hidden
            and tags.get("service") not in ("yard", "siding", "spur")
        ):
            for g in parts(line, "LineString"):
                pts = flat(g.simplify(0.4).coords)
                if pts:
                    out["rail"].append(pts)
        elif tags.get("waterway") in ("river", "stream") and not hidden:
            water.append(line.buffer(4 if tags["waterway"] == "river" else 1.2))

    for shape in parts(unary_union(water).intersection(frame).simplify(0.6), "Polygon"):
        if shape.area > 25:
            out["water"].append([flat(r.coords[:-1]) for r in (shape.exterior, *shape.interiors)])
    for kind, shapes in green.items():
        for shape in parts(unary_union(shapes).intersection(frame).simplify(0.8), "Polygon"):
            if shape.area > 60:
                out["green"].append(
                    [
                        kind,
                        [
                            r
                            for r in (
                                flat(r.coords[:-1]) for r in (shape.exterior, *shape.interiors)
                            )
                            if r
                        ],
                    ]
                )

    return out


def meals(name):
    """Where one can eat, by the search's list: a picture on the map, [x, z] in whole metres."""
    x0, z0, x1, z1 = BOX[name]
    shops = json.loads((ROOT / "viewer/search.json").read_text())["places"]
    return [
        [round(p["x"]), round(p["z"])]
        for p in shops
        if p["what"] in ("Restaurant", "Cafe")
        and p["map"] == (name == "bloomfield")
        and x0 < p["x"] < x1
        and z0 < p["z"] < z1
    ]


def main(campus, bloomfield):
    for name, file, names in (
        ("campus", campus, "places.json"),
        ("bloomfield", bloomfield, "bloomfield.json"),
    ):
        lines = draw(name, file, json.loads((ROOT / "viewer" / names).read_text())["places"])
        lines["food"] = meals(name)
        head = {
            "about": "The small map's lines (tools/places/build_map.py), quarter metres",
            "licence": "Data (c) OpenStreetMap contributors, ODbL 1.0",
        }
        out = ROOT / f"viewer/map-{name}.json"
        out.write_text(
            json.dumps({**head, **lines}, separators=(",", ":"), ensure_ascii=False) + "\n"
        )
        print(name, {k: len(v) for k, v in lines.items()}, out.stat().st_size, "bytes")


if __name__ == "__main__":
    main(*sys.argv[1:])
