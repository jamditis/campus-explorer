"""Slits between areas that lie side by side: in the plans, and in the published tiles.

usage: python3 tools/evidence/gap_check.py                             the plans only (seconds)
       python3 tools/evidence/gap_check.py DUMP_DIR X0 Y0 X1 Y1        the tiles in a box too
       python3 tools/evidence/gap_check.py DUMP_DIR --holes HOLES.json the holes of ground_check.py

Two areas side by side stand up to 0.2 m apart, and one of them closes that strip
(blender/scripted/gaps.py). When both cut it out of the ground below, each cut takes the other's
strip too, only the skirt is left, and a visitor sees a dark line. In the plans this shows as two
cuts that overlap. In the tiles three points across the strip are tested every 0.25 m along it; a
place is open when no surface but the skirt covers one of them.

ground_check.py --json lists holes in the ground; --holes prints those over which nothing at all
lies (no step, wall, slab or roof).

DUMP_DIR is a triangle dump of the published tiles (tools/evidence/dump_tiles.mjs with
--no-instances). Exits 1 on a finding. Needs numpy and shapely.
"""

import argparse
import itertools
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "blender" / "scripted"))

STEP, WIDEST = 0.25, 0.2
SMALL = 0.02  # m2 that two cuts may share: corners, rounding


def outlines():
    """Each area with tiles of its own: its outline, and the wider one it cuts other ground with.
    Of an area that another one claims, what the claim leaves (supersede.mjs)."""
    import gaps
    import layout
    import supersede
    from shapely.geometry import Polygon
    from shapely.validation import make_valid

    found, claims = {}, []
    for plan in layout.areas():
        path = plan / "footprint.json"
        rules = json.loads(path.read_text()) if path.exists() else {}
        if not rules.get("own_tiles") or "footprint" not in rules:
            continue
        lay = layout.load(plan)
        ring = [p[:2] for p in lay["footprint"]]
        kept = supersede.closed_from_outside(plan.name)
        cut = gaps.closed(ring, lay["beside"], kept=kept)
        found[plan.name] = make_valid(Polygon(ring)), make_valid(Polygon(cut))
        claims += [(plan.name, claimed) for claimed in lay["claim"]]
    over = {name: outline for name, (outline, _) in found.items()}
    for name, claimed in claims:
        if claimed in found:
            found[claimed] = tuple(shape.difference(over[name]) for shape in found[claimed])
    return found


def taken_twice(areas):
    """The pairs of areas whose cuts overlap: [(a, b, m2)]."""
    out = []
    for a, b in itertools.combinations(sorted(areas), 2):
        if areas[a][0].distance(areas[b][0]) <= WIDEST:
            both = areas[a][1].intersection(areas[b][1]).area
            if both > SMALL:
                out.append((a, b, both))
    return out


def places(areas, window):
    """Points in the strips between two areas, and for each its pair and place on the outline."""
    points, owners = [], []
    for a, b in itertools.combinations(sorted(areas), 2):
        if areas[a].distance(areas[b]) > WIDEST:
            continue
        edge, other = areas[a].boundary, areas[b].boundary
        for i in range(int(edge.length / STEP)):
            p = edge.interpolate(i * STEP)
            if not window.contains(p) or not 0.02 < other.distance(p) <= WIDEST:
                continue
            if areas[b].contains(p):
                continue
            q = other.interpolate(other.project(p))
            for k in (0.2, 0.5, 0.8):
                points.append((p.x + (q.x - p.x) * k, p.y + (q.y - p.y) * k))
                owners.append((a, b, round(p.x, 1), round(p.y, 1)))
    return np.array(points).reshape(-1, 2), owners


def covered(points, triangles):
    """Which points lie under or over one of the triangles, seen from above."""
    done, order = np.zeros(len(points), bool), np.argsort(points[:, 0])
    xs = points[order, 0]
    for tris in triangles:
        first = np.searchsorted(xs, tris[..., 0].min(1))
        last = np.searchsorted(xs, tris[..., 0].max(1), side="right")
        some = last > first
        for (a, b, c), i, j in zip(tris[some].astype("f8"), first[some], last[some], strict=True):
            k = order[i:j]
            k = k[~done[k]]
            area = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if not len(k) or abs(area) < 1e-12:
                continue
            x, y = points[k, 0] - a[0], points[k, 1] - a[1]
            u = (x * (c[1] - a[1]) - (c[0] - a[0]) * y) / area
            v = ((b[0] - a[0]) * y - x * (b[1] - a[1])) / area
            done[k[(u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9)]] = True
    return done


def surfaces(dump):
    """The dump's triangles, mesh by mesh, without the skirt."""
    entries = json.loads((dump / "tiles.json").read_text())["entries"]
    numbers = np.memmap(dump / "tiles.bin", dtype="f4", mode="r")
    unit = 9 if len(entries) > 1 and entries[1]["offset"] == entries[0]["tris"] else 1
    for e in entries:
        if "skirt" not in e["mesh"].lower() and e["tris"]:
            start = e["offset"] * unit
            yield np.asarray(numbers[start : start + e["tris"] * 9]).reshape(-1, 3, 3)


def report(owners, done):
    """{pair: [places, the open ones]}; a place is open when one of its three points is."""
    pairs = {}
    for i in range(0, len(owners), 3):
        a, b, x, y = owners[i]
        row = pairs.setdefault((a, b), [0, []])
        row[0] += 1
        if not done[i : i + 3].all():
            row[1].append((x, y))
    return pairs


def bare(dump, holes):
    """The holes of ground_check.py's JSON over which no surface lies."""
    found = [f for f in json.loads(holes.read_text())["found"] if f["kind"] == "hole"]
    points = np.array([(f["x"], f["y"]) for f in found]).reshape(-1, 2)
    done = covered(points, surfaces(dump))
    return [f for f, under in zip(found, done, strict=True) if not under]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("dump", type=Path, nargs="?")
    ap.add_argument("box", type=float, nargs="*", metavar="X0 Y0 X1 Y1")
    ap.add_argument("--holes", type=Path)
    o = ap.parse_args(argv)
    if o.dump and len(o.box) != (0 if o.holes else 4):
        ap.error("a dump needs a box of four numbers, or --holes")
    if o.holes:
        found = bare(o.dump, o.holes)
        for f in found:
            print(f"nothing at ({f['x']}, {f['y']}): {f['m2']} m2")
        return bool(found)
    areas = outlines()
    twice = taken_twice(areas)
    for a, b, both in twice:
        print(f"{a} | {b}: both cuts take {both:.2f} m2")
    print(f"plans: {len(areas)} areas with tiles of their own, {len(twice)} pair(s) cut twice")
    if not o.dump:
        return bool(twice)
    from shapely.geometry import box

    points, owners = places({n: a[0] for n, a in areas.items()}, box(*o.box))
    pairs = report(owners, covered(points, surfaces(o.dump)))
    for (a, b), (n, holes) in sorted(pairs.items()):
        print(f"{a} | {b}: {len(holes) * STEP:.2f} m open of {n * STEP:.2f} m", *holes[:4])
    return bool(twice) or any(holes for _, holes in pairs.values())


if __name__ == "__main__":
    sys.exit(main())
