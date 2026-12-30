"""What the map knows of a place's streets beyond their ground: the middle line of each with its
kind and name, and the things that stand on it. Written once from the evidence folder into the
place's `streets.json`, so that a build needs no survey.

usage: python tools/town/streetmap.py PLACE_DIR EVIDENCE_DIR
"""

import json
import math
import sys
from pathlib import Path

from plan import CAR, read_osm, read_place

THINGS = {
    "pole": ("power", "pole"),
    "bus": ("highway", "bus_stop"),
    "stop": ("highway", "stop"),
    "crossing": ("highway", "crossing"),
    "bin": ("amenity", "waste_basket"),
    "bench": ("amenity", "bench"),
    "bicycles": ("amenity", "bicycle_parking"),
}


def main(folder, evidence):
    where = read_place(folder)
    ways, _, nodes = read_osm(Path(evidence) / "osm", where["origin"])
    x0, y0, x1, y1 = where["box"]
    inside = lambda p, pad=0: x0 - pad < p[0] < x1 + pad and y0 - pad < p[1] < y1 + pad  # noqa: E731
    streets = []
    for p, t in ways.values():
        if t.get("highway") in CAR and t.get("area") != "yes" and any(inside(q) for q in p):
            streets.append(
                {
                    "kind": t["highway"],
                    "name": t.get("name", ""),
                    "lanes": int(float(t.get("lanes", 2))),
                    "oneway": t.get("oneway") == "yes",
                    "line": [[round(v, 1) for v in q] for q in p],
                }
            )
    things = {k: [] for k in THINGS}
    for p, t in nodes:
        for k, (tag, value) in THINGS.items():
            if (
                t.get(tag) == value
                and inside(p, -2)
                and all(math.dist(p, q) > 1 for q in things[k])
            ):
                things[k].append([round(v, 1) for v in p])
    out = {"about": "OpenStreetMap, ODbL (tools/town/streetmap.py)", "streets": streets, **things}
    text = json.dumps(out, separators=(",", ":")).replace('{"kind"', '\n{"kind"')
    (Path(folder) / "streets.json").write_text(text + "\n")
    print(len(streets), "streets;", {k: len(v) for k, v in things.items()})


if __name__ == "__main__":
    main(*sys.argv[1:3])
