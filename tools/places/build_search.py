"""Build viewer/search.json: what the search finds beside the named places of places.json and
bloomfield.json: every address inside both maps, the streets, their corners, and the shops,
restaurants, offices and parks.

- Addresses: New Jersey's address points (NJ Office of GIS, NJOGIS), number, street and postal town
  only. No name of an owner or resident is in that file, and none is asked for.
- Streets, corners, shops: OpenStreetMap. Names on the shop fronts of the town's build
  (tools/town/bloomfield/looks) go in too where the map has no shop of that name.

Each entry carries `foot`: the point of its street nearest to it, from which the viewer finds where
a visitor stands before it (viewer/landing.js). Standard library only.

Usage:
    python3 tools/places/build_search.py --cache /some/dir/outside/the/repo
    python3 tools/places/build_search.py --cache DIR --offline   # use cached responses only
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import re
import sys
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

import build_places as bp

POINTS = (
    "https://services2.arcgis.com/XVOqAjTOJ5P6ngMu/ArcGIS/rest/services/AddressPoints"
    "/FeatureServer/0/query"
)
FIELDS = "ADD_NUMBER,ADDNUM_SUF,PRIMENAME,POST_COMM,UNIT,PLACEMENT"
PAGE = 2000
EDGE_M = 5.0  # a walker stops this far inside the town's limit (viewer/bloomfield.json)
CORNER_M = 35.0  # two crossings of the same streets closer than this are one corner
SAME_M = 60.0  # a point and an outline of one name closer than this are one shop
FAR_M, BY_M = 60.0, 40.0  # a house this far from its street stands on another one this near
STREETS = {
    "motorway", "trunk", "primary", "secondary", "tertiary", "residential", "unclassified",
    "living_street", "pedestrian", "service",
}  # fmt: skip
SHOP_KEYS = ("shop", "amenity", "office", "leisure", "tourism", "craft", "healthcare")
# what a result says it is, by the tag's value; other values show their own words
WHAT = {
    "fast_food": "Restaurant", "fuel": "Gas station", "place_of_worship": "Church",
    "townhall": "Government", "chemist": "Pharmacy", "copyshop": "Shipping",
    "doctors": "Doctor", "veterinary": "Animal hospital", "alcohol": "Wine and liquor",
    "e-cigarette": "Smoke shop", "variety_store": "Store", "general": "Store", "convenience":
    "Store", "tax_advisor": "Tax office", "financial": "Finance", "lawyer": "Law office",
    "car_repair": "Car repair", "car": "Car dealer", "gardener": "Landscaping", "mobile_phone":
    "Phone store", "pitch": "Sports field", "sports_centre": "Sports", "cafe": "Cafe",
    "grave_yard": "Cemetery", "community_centre": "Community center", "atm": "ATM",
    "beauty": "Beauty supply", "recreation_ground": "Park", "events_venue": "Events",
}  # fmt: skip
# what else people type for it
ALSO = {
    "fast_food": "fast food;restaurant", "cafe": "coffee;cafe", "fuel": "gas;gas station",
    "pharmacy": "drugstore;pharmacy", "chemist": "drugstore;pharmacy", "supermarket":
    "grocery;groceries;supermarket", "restaurant": "restaurant;food", "place_of_worship":
    "church", "alcohol": "liquor store;wine", "clinic": "urgent care;doctor;clinic",
    "doctors": "doctor;clinic", "dentist": "dentist", "bank": "bank;ATM", "atm": "ATM;bank",
    "copyshop": "shipping;copies", "park": "park", "pub": "bar;pub", "bar": "bar;pub",
    "veterinary": "vet;animal hospital", "ice_cream": "ice cream", "parking": "parking",
}  # fmt: skip
SPELLED = {"Vega Jewlry": "Vega Jewelry", "C & J BEATUTY SUPPLY": "C & J Beauty Supply"}
SIGN_WHAT = {"Pizza": "Restaurant", "Restaurant": "Restaurant", "Nails": "Nail salon", "Spa": "Spa",
             "Deli": "Deli", "Wine": "Wine and liquor", "Electric": "Electrician"}  # fmt: skip
SIGN_WORDS = {"GRILL", "SHOP", "SMOKE SHOP", "COFFEE", "URGENT CARE", "WIRELESS"}  # what, not who


def folded(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", name.lower().replace("'", "")).strip()


def nearest_on(line, x: float, z: float) -> tuple[float, float, float]:
    """(distance, x, z) of the point of a line nearest to (x, z)."""
    best = (math.inf, x, z)
    for (ax, az), (bx, bz) in zip(line, line[1:], strict=False):
        dx, dz = bx - ax, bz - az
        size = dx * dx + dz * dz
        t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / size)) if size else 0.0
        px, pz = ax + dx * t, az + dz * t
        best = min(best, (math.hypot(px - x, pz - z), px, pz))
    return best


def foot(streets: dict, name: str | None, x: float, z: float):
    """The point before (x, z) on the street of that name. On the nearest street of all where the
    map has none of that name, or only far off with another close by (mapped by another name)."""
    none = (math.inf, x, z)
    own = streets.get(folded(name), []) if name else []
    d, px, pz = min((nearest_on(line, x, z) for line in own), default=none)
    if d > FAR_M:
        every = (nearest_on(line, x, z) for lines in streets.values() for line in lines)
        other = min(every, default=none)
        if d == math.inf or other[0] < BY_M:
            d, px, pz = other
    return (round(px, 1), round(pz, 1)) if d < 250 else (round(x, 1), round(z, 1))


def middle(rows: list[dict]) -> dict:
    """Of the points of one address (its flats) the one nearest to all others."""
    return min(rows, key=lambda a: sum(math.hypot(a["x"] - b["x"], a["z"] - b["z"]) for b in rows))


def pieces(line, inside):
    """The parts of a line whose points lie inside, with one point more at an end that leaves."""
    out, run = [], []
    for i, p in enumerate(line):
        if inside(*p):
            if not run and i:
                run.append(line[i - 1])
            run.append(p)
        elif run:
            out.append([*run, p])
            run = []
    return [r for r in [*out, run] if len(r) > 1]


def read_streets(data: bp.OsmData, inside) -> tuple[dict, dict, dict]:
    """By folded name: the lines inside, the whole lines (a house at the rim can have its street
    outside), the name."""
    lines, whole, names = {}, {}, {}
    for wid, nodes in data.ways.items():
        tags = data.way_tags.get(wid, {})
        if tags.get("highway") not in STREETS or not tags.get("name"):
            continue
        line = [bp.to_local(*data.nodes[n]) for n in nodes if n in data.nodes]
        if len(line) > 1:
            whole.setdefault(folded(tags["name"]), []).append(line)
        for run in pieces(line, inside):
            names.setdefault(folded(tags["name"]), tags["name"])
            lines.setdefault(folded(tags["name"]), []).append(run)
    return lines, whole, names


def corners(data: bp.OsmData, inside) -> list[tuple[str, str, float, float]]:
    """Where two streets of different names meet: (name, name, x, z), names in order."""
    at: dict[int, set] = {}
    for wid, nodes in data.ways.items():
        tags = data.way_tags.get(wid, {})
        if tags.get("highway") in STREETS and tags.get("name"):
            for n in nodes:
                at.setdefault(n, set()).add(folded(tags["name"]))
    out = []
    for n, met in sorted(at.items()):
        if len(met) < 2 or n not in data.nodes:
            continue
        x, z = bp.to_local(*data.nodes[n])
        for a in sorted(met):
            for b in sorted(met):
                if a < b and inside(x, z) and not any(
                    p[:2] == (a, b) and math.hypot(p[2] - x, p[3] - z) < CORNER_M for p in out
                ):
                    out.append((a, b, round(x, 1), round(z, 1)))
    return out


def kind_of(tags: dict) -> str | None:
    """The value that says what a shop is, or None for what is no place to go to."""
    value = next((tags[k] for k in SHOP_KEYS if k in tags and tags[k] != "yes"), None)
    if value == "parking" and tags.get("access") in ("private", "customers", "permit", "no"):
        return None
    return value


def shops(data: bp.OsmData, inside, streets: dict, names: dict, known: list[dict], unnamed: bool):
    """The shops, restaurants, offices, parks inside that no named place of the map is yet."""
    out = []
    for osm_type, table in (("way", data.way_tags), ("node", data.node_tags)):
        for oid, tags in sorted(table.items()):
            value = kind_of(tags)
            if value is None or value in ("university", "college", "parking_space"):
                continue
            geometry = bp.geometry(data, osm_type, oid)
            if geometry is None or not inside(*geometry[:2]):
                continue
            x, z, r = geometry
            name, street = tags.get("name"), tags.get("addr:street")
            if not name:
                if value != "parking" or not unnamed or osm_type != "way" or r < 15:
                    continue
                before = foot(streets, None, x, z)
                road = next(
                    names[k] for k, every in streets.items()
                    if any(nearest_on(line, *before)[0] < 0.2 for line in every)
                )  # fmt: skip
                name = f"Parking lot, {road}"
            name = SPELLED.get(name, name)
            if any(
                folded(p["name"]) == folded(name) and math.hypot(p["x"] - x, p["z"] - z) < SAME_M
                for p in [*known, *out]
                if p.get("kind") != "intersection"  # a shop can have the name of its corner
            ) or any(p.get("osm") == f"{osm_type}/{oid}" for p in known):
                continue
            house = tags.get("addr:housenumber")
            also = [ALSO.get(value, ""), tags.get("cuisine", "").replace("_", " ")]
            out.append({
                "name": name, "what": WHAT.get(value, value.replace("_", " ").capitalize()),
                "x": round(x, 1), "z": round(z, 1), "r": round(min(r, 60), 1) or 8,
                "foot": foot(streets, street, x, z),
                **({"at": f"{house} {street}"} if house and street else {}),
                "also": ";".join(filter(None, also)),
            })  # fmt: skip
    return out


def signs(looks: Path, buildings: dict, move, streets: dict, known: list[dict]) -> list[dict]:
    """The names on the shop fronts of the town's build, read off the street."""
    out = []
    for file in sorted(looks.glob("*.json")):
        for bid, look in json.loads(file.read_text()).items():
            if bid not in buildings or not isinstance(look, dict):
                continue
            for shop in look.get("shops") or []:
                text = (shop.get("sign") or {}).get("text")
                if not text or text in SIGN_WORDS:
                    continue
                name = " ".join(w if w in ("MDL",) else w.capitalize() for w in text.split())
                x, z = bp.centroid([[(px + move[0], -py - move[1]) for px, py in buildings[bid]]])
                mine = set(folded(name).split())
                if any(
                    math.hypot(p["x"] - x, p["z"] - z) < SAME_M
                    and mine <= set(folded(p["name"]).split())
                    for p in [*known, *out]
                ):
                    continue
                what = next((w for word, w in SIGN_WHAT.items() if word in name), "Store")
                out.append({"name": name, "what": what, "x": round(x, 1), "z": round(z, 1),
                            "r": 10, "foot": foot(streets, None, x, z), "also": ""})  # fmt: skip
    return out


def address_points(cache: Path, offline: bool, box) -> list[dict]:
    """The address points of a box of the campus's frame (x0, z0, x1, z1), as x and z in metres."""
    file = cache / ("addresses_" + "_".join(str(round(v)) for v in box) + ".json")
    if not file.exists():
        if offline:
            raise SystemExit(f"offline and not cached: {file.name}")
        feet = 1 / bp.M_PER_FTUS
        x0, z0, x1, z1 = box
        env = [bp.E0_FTUS + x0 * feet, bp.N0_FTUS - z1 * feet,
               bp.E0_FTUS + x1 * feet, bp.N0_FTUS - z0 * feet]  # fmt: skip
        found = []
        while True:
            query = urllib.parse.urlencode({
                "where": "STATUS='A'", "geometry": ",".join(map(str, env)), "f": "json",
                "geometryType": "esriGeometryEnvelope", "inSR": 6527, "outSR": 6527,
                "outFields": FIELDS, "orderByFields": "OBJECTID", "resultOffset": len(found),
                "resultRecordCount": PAGE,
            })  # fmt: skip
            asked = urllib.request.Request(
                f"{POINTS}?{query}", headers={"User-Agent": bp.USER_AGENT}
            )
            with urllib.request.urlopen(asked, timeout=120) as answer:
                body = json.load(answer)
            if "features" not in body:
                raise SystemExit(f"address points: {body}")
            found += body["features"]
            if not body.get("exceededTransferLimit"):
                break
        file.write_text(json.dumps(found))
    out = []
    for f in json.loads(file.read_text()):
        a = f["attributes"]
        if a["ADD_NUMBER"] and a["PRIMENAME"]:
            out.append({
                "number": f"{a['ADD_NUMBER']}{(a['ADDNUM_SUF'] or '').strip()}",
                "street": a["PRIMENAME"].strip(), "town": (a["POST_COMM"] or "").strip(),
                "x": (f["geometry"]["x"] - bp.E0_FTUS) * bp.M_PER_FTUS,
                "z": -(f["geometry"]["y"] - bp.N0_FTUS) * bp.M_PER_FTUS,
            })  # fmt: skip
    return out


def gather(which: int, data, inside, points, towns: list[str], out: dict, known, unnamed) -> dict:
    """Add one map's streets, addresses, corners and shops to `out`; returns its street lines."""
    lines, whole, names = read_streets(data, inside)
    houses: dict[str, dict] = {}
    for p in points:
        if inside(p["x"], p["z"]):
            key = folded(p["street"])
            names.setdefault(key, p["street"])
            houses.setdefault(key, {}).setdefault((p["number"], p["town"]), []).append(p)
    first = len(out["streets"])
    order = {key: first + i for i, key in enumerate(sorted(names))}
    for key in order:
        rows = []
        for (number, town), same in sorted(
            houses.get(key, {}).items(), key=lambda r: (int(re.match(r"\d+", r[0][0])[0]), r[0])
        ):
            if town not in towns:
                towns.append(town)
            p = middle(same)
            fx, fz = foot(whole, key, p["x"], p["z"])
            rows.append([int(number) if number.isdigit() else number, towns.index(town),
                         round(p["x"], 1), round(p["z"], 1), fx, fz])  # fmt: skip
        line = [[round(v) for p in run for v in p] for run in lines.get(key, [])]
        out["streets"].append({"name": names[key], "map": which, "line": line, "numbers": rows})
    out["corners"] += [
        [order[a], order[b], x, z] for a, b, x, z in corners(data, inside)
        if a in order and b in order
    ]  # fmt: skip
    found = shops(data, inside, lines, names, known, unnamed)
    out["places"] += [{**p, "map": which} for p in found]
    return lines


def main(argv: list[str] | None = None) -> int:
    repo = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--cache", type=Path, default=Path(tempfile.gettempdir()) / "search-cache")
    parser.add_argument("--offline", action="store_true", help="use cached responses only")
    parser.add_argument("--out", type=Path, default=repo / "viewer" / "search.json")
    args = parser.parse_args(argv)
    fetcher = bp.Fetcher(args.cache, args.offline)
    out = {
        "about": "What the search finds beside the named places (tools/places/build_search.py). "
        "Each address: number, town, x, z, and the point of its street before it.",
        "licence": "Addresses: NJ Office of Information Technology, Office of GIS (NJOGIS). "
        "Streets and shops (c) OpenStreetMap contributors, ODbL 1.0.",
        "fetched": "", "towns": [], "streets": [], "corners": [], "places": [],
    }  # fmt: skip

    def area(tiles):
        data = bp.OsmData()
        bp.fetch_area(fetcher, data, bp.fetch_bbox(tiles))
        return data

    tiles = bp.load_tiles(repo)
    half = bp.TILE_HALF
    box = (min(x for x, _ in tiles) - half, min(z for _, z in tiles) - half,
           max(x for x, _ in tiles) + half, max(z for _, z in tiles) + half)  # fmt: skip
    known = json.loads((repo / "viewer" / "places.json").read_text())["places"]
    gather(0, area(tiles), lambda x, z: bp.covered(x, z, tiles),
           address_points(args.cache, args.offline, box),
           out["towns"], out, known, False)  # fmt: skip

    town = json.loads((repo / "viewer" / "bloomfield.json").read_text())
    lim = town["limit"]
    x0, x1, z0, z1 = lim["x0"] + EDGE_M, lim["x1"] - EDGE_M, lim["z0"] + EDGE_M, lim["z1"] - EDGE_M
    squares = [(x, z) for x in range(round(x0) + 80, round(x1) + 80, 160)
               for z in range(round(z0) + 80, round(z1) + 80, 160)]  # fmt: skip
    lines = gather(1, area(squares), lambda x, z: x0 <= x <= x1 and z0 <= z <= z1,
                   address_points(args.cache, args.offline, (x0, z0, x1, z1)),
                   out["towns"], out, town["places"], True)  # fmt: skip
    folder = repo / "tools" / "town" / "bloomfield"
    buildings = {str(b["id"]): [tuple(p) for p in b["body"][0][0]]
                 for b in json.loads((folder / "plan.json").read_text())["buildings"]}  # fmt: skip
    move = json.loads((folder / "place.json").read_text())["origin"]
    there = [p for p in out["places"] if p["map"] == 1] + town["places"]
    out["places"] += [
        {**p, "map": 1} for p in signs(folder / "looks", buildings, move, lines, there)
    ]
    out["fetched"] = max(fetcher.fetched_dates, default=dt.date.today().isoformat())

    parts = ",\n".join(
        f"{json.dumps(k)}:"
        + ("[\n" + ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in v)
           + "\n]" if isinstance(v, list) else json.dumps(v))
        for k, v in out.items()
    )  # fmt: skip
    args.out.write_text("{\n" + parts + "\n}\n")
    for which, name in enumerate(("campus", "Bloomfield")):
        mine = [s for s in out["streets"] if s["map"] == which]
        far = [math.hypot(r[2] - r[4], r[3] - r[5]) for s in mine for r in s["numbers"]]
        print(f"{name}: {len(mine)} streets, {len(far)} addresses, "
              f"{sum(d > 60 for d in far)} over 60 m from their street, "
              f"{sum(1 for p in out['places'] if p['map'] == which)} shops and places",
              file=sys.stderr)  # fmt: skip
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
