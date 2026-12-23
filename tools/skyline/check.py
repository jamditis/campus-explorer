"""Check the towers people know by name against the checked list (known.json) and the FAA's
measured tops: place and height.

    python3 tools/skyline/check.py DATA_DIR [COUNT]

Prints a table of the COUNT (60) highest listed towers and the middle and worst errors. The height
of a tower in the model is measured from the street, as the list's are; the list gives a tower up
to three heights (roof, architectural top, tip), and the nearest counts. heights.py takes a tower's
height from that same list where the maps have none or a wrong one, so the FAA's column is the
independent one. The place is checked as the distance from the listed point to the tower's outline
(0: inside it). Then the tops of the plain's buildings that the LiDAR measured (roofs.py), against
the marks that stand on them in the FAA's file.
"""

from __future__ import annotations

import json
import math
import statistics
import sys
from pathlib import Path

import build
import plain
import shapely
import sources
from shapely.geometry import Point, Polygon

LEVELS = ("roof", "height", "tip")
SAME = 0.12  # an obstacle whose height differs by a larger share is another building's


def compare(known: list[dict], towers: list[dict], obstacles: list[dict]) -> list[dict]:
    """A row for each listed tower: what is built for it, how far off its place and height are."""
    by_name = {t.get("known") or t["name"]: t for t in towers}
    rows = []
    for e in known:
        t = by_name.get(e["name"])
        if t is None:
            rows.append({"name": e["name"], "listed": e["height"], "built": None})
            continue
        shapes = [Polygon(p["ring"]).buffer(0) for p in t["parts"]]
        here = Point(e["x"], e["y"])
        goal = min((e[k] for k in LEVELS if k in e), key=lambda h: abs(h - t["height"]))
        near = [o["agl"] for o in obstacles if shapes[0].distance(Point(o["x"], o["y"])) < 30]
        near = [h for h in near if abs(h - t["height"]) < SAME * t["height"]]
        faa = min(near, key=lambda h: abs(h - t["height"]), default=None)
        rows.append(
            {
                "name": e["name"],
                "listed": goal,
                "built": t["height"],
                "off": t["height"] - goal,
                "faa": faa,
                "away": min(s.distance(here) for s in shapes),
                "centre": math.dist((e["x"], e["y"]), (t["x"], t["y"])),
            }
        )
    return rows


def against(towers: list[dict], obstacles: list[dict], measured) -> list[tuple[str, float]]:
    """How far the top of each measured building stands from the highest of the FAA's marks on it
    (metres over the sea), where a mark was surveyed to 6 m or better (accuracy A to C)."""
    good = [o for o in obstacles if o["type"].startswith("BLDG") and o["accuracy"][1:] in "ABC"]
    tree = shapely.STRtree([Point(o["x"], o["y"]) for o in good])
    out = []
    for t in towers:
        if t["id"] not in measured:
            continue
        on = tree.query(Polygon(t["parts"][0]["ring"]).buffer(0), predicate="contains")
        if len(on):
            top = max(good[k]["amsl"] for k in on)
            out.append((t["id"], t["ground"] + t["height"] - top))
    return out


def main() -> None:
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    folder, count = Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 60
    known = json.loads((build.HERE / "known.json").read_text())["towers"]
    for e in known:
        e["x"], e["y"] = map(float, sources.to_model(*e["at"]))
    known.sort(key=lambda e: -e["height"])
    towers, marks = build.gather(folder), sources.obstacles(folder)
    rows = compare(known[:count], towers, marks)
    print("| Tower | Listed m | Built m | Off m | FAA m | Place off m |\n|---|---|---|---|---|---|")
    for r in rows:
        if r["built"] is None:
            print(f"| {r['name']} | {r['listed']:.0f} | none | | | |")
            continue
        faa = f"{r['faa']:.0f}" if r["faa"] else ""
        print(
            f"| {r['name']} | {r['listed']:.0f} | {r['built']:.0f} | {r['off']:+.1f} | {faa} "
            f"| {r['away']:.0f} |"
        )
    there = [r for r in rows if r["built"]]
    for k, what in (("off", "height against the list"), ("away", "place")):
        size = [abs(r[k]) for r in there]
        print(f"{what}: middle {statistics.median(size):.1f} m, worst {max(size):.1f} m")
    both = [abs(r["built"] - r["faa"]) for r in there if r["faa"]]
    print(f"height against the FAA ({len(both)}): middle {statistics.median(both):.1f} m")
    print(f"{len(there)} of {len(rows)} towers built")
    measured = json.loads((folder / "roofs.json").read_text())
    off = sorted(abs(d) for _, d in against(plain.pick(towers), marks, measured))
    nine = off[int(0.9 * len(off))]
    print(
        f"the plain against the FAA ({len(off)}): middle {statistics.median(off):.1f} m, "
        f"nine of ten within {nine:.1f} m"
    )


if __name__ == "__main__":
    main()
