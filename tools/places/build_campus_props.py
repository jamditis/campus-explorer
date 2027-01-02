#!/usr/bin/env python3
"""Write viewer/campus-props.json: the cars in the campus's marked stalls and the signal masts at
its junctions and the lamps that the model lacks, placed with the kit and the rules of a town
(tools/town/props.py). viewer/props.js draws it as a town's square.

The stalls and masts are in campus_props.json. A car stands only where the model has paving under it
and nothing in its place (ground_probe.mjs), clear of every walk that the directions use
(viewer/paths.json) and of every door. A mapped bicycle rack that the model lacks gets three hoops
beside its walk, under the same two rules. Run it again after a change of the list or of the ground:

    npm ci --prefix tools/web-export
    python3 tools/places/build_campus_props.py
"""

import json
import math
import subprocess
import sys
from pathlib import Path

from shapely import prepare
from shapely.geometry import LineString, Point, Polygon
from shapely.strtree import STRtree

ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(ROOT / "tools/town"))
import props  # noqa: E402

OUT = ROOT / "viewer/campus-props.json"
PITCH = 2.65  # metres from one stall to the next (tools/town/plan.py)
FULL, ACCESSIBLE = (
    0.45,
    0.12,
)  # the share of stalls with a car (UNVERIFIED: a choice, near a town's lots)
MIDDLE = 4  # of the nine spots under a car
PAVED = ("asphalt", "roof_deck")
LEAVES = ("leaf", "Leaf")  # a crown hangs over a stall


def along(points, off, step):
    """(x, z, heading of the row) every `step` metres of the line, `off` metres to its right."""
    parts = [(a, b, math.dist(a, b)) for a, b in zip(points, points[1:], strict=False)]
    total = sum(p[2] for p in parts)
    n = max(1, round(total / step) + 1)
    out = []
    for i in range(n):
        d = i * total / max(1, n - 1)
        for k, (_, _, length) in enumerate(parts):
            if d <= length + 1e-6 or k == len(parts) - 1:
                break
            d -= length
        a, b, length = parts[k]
        u = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        x, z = a[0] + u[0] * d - u[1] * off, a[1] + u[1] * d + u[0] * off
        out.append((x, z, math.atan2(u[1], u[0])))
    return out


def stalls(lots):
    """Each marked stall once: where, which way its car lies in the x/z plane, and its row."""
    for lot in lots:
        for row in lot["rows"]:
            turn = math.radians(row.get("turn", 0))
            step = row.get("step", PITCH)
            for off in (-PITCH, PITCH) if row.get("double") else (0.0,):
                for x, z, heading in along(row["at"], off, step):
                    yield x, z, heading + math.pi / 2 + turn, row, lot


def size(solid):
    """Half the length and half the width of a car, from its box in the kit."""
    return max(-solid[0], solid[2]), max(-solid[1], solid[3])


def spots(long, wide):
    """Nine points under a car, along and across."""
    return [(a, b) for a in (0.3 - long, 0.0, long - 0.3) for b in (0.1 - wide, 0.0, wide - 0.1)]


def outline(x, z, t, long, wide):
    c, s = math.cos(t), math.sin(t)
    corners = ((long, wide), (long, -wide), (-long, -wide), (-long, wide))
    return Polygon([(x + c * a - s * b, z + s * a + c * b) for a, b in corners])


def paths():
    """The lines of the walks of the directions, in x/z."""
    net = json.loads((ROOT / "viewer/paths.json").read_text())
    at = list(zip(net["nodes"][::2], net["nodes"][1::2], strict=True))
    return [LineString([at[e[0]], at[e[1]]]) for e in net["edges"] if at[e[0]] != at[e[1]]]


def walks():
    """The walks of the directions and the ground before each door, in x/z."""
    keep = [line.buffer(0.3) for line in paths()]
    for file in sorted((ROOT / "models/main/doors").glob("*.json")):
        for door in json.loads(file.read_text())["doors"]:
            x, north = door["at"][:2]
            keep.append(LineString([(x, -north), (x, -north + 0.01)]).buffer(4.0))
    return keep


def ground(hit):
    """The height of the paving under a point, or None: the highest paving the line meets."""
    return max((y for y, name in hit if any(k in name for k in PAVED)), default=None)


def rack(at, lines, tree):
    """Three hoops beside the walk nearest a mapped rack, as (x, z) each and the walk's heading."""
    line = lines[tree.nearest(Point(at))]
    s = line.project(Point(at))
    a, b = line.interpolate(max(s - 0.5, 0)), line.interpolate(min(s + 0.5, line.length))
    u = ((b.x - a.x) / a.distance(b), (b.y - a.y) / a.distance(b))
    foot = line.interpolate(s)
    off = (at[0] - foot.x) * -u[1] + (at[1] - foot.y) * u[0]
    off = math.copysign(max(abs(off), 1.2), off)  # clear of the walk: half a hoop and its margin
    x, z = foot.x - u[1] * off, foot.y + u[0] * off
    return [(x + u[0] * k, z + u[1] * k) for k in (-0.9, 0.0, 0.9)], math.atan2(u[1], u[0])


def near_walk(at, tree, keep):
    return any(
        keep[i].intersects(Point(at).buffer(0.45)) for i in tree.query(Point(at).buffer(0.45))
    )


def free(hit):
    """Ground under a point, and nothing of the model where a hoop would stand."""
    floor = max((y for y, n in hit if "ground" in n.lower()), default=None)
    return floor is not None and not any(
        floor + 0.15 < y < floor + 1.2 and not any(k in n for k in LEAVES) for y, n in hit
    )


def probe(points):
    """What ground_probe.mjs finds under and over each point."""
    done = subprocess.run(
        ["node", str(Path(__file__).parent / "ground_probe.mjs")],
        input=json.dumps(points), capture_output=True, text=True, check=True,
    )  # fmt: skip
    return json.loads(done.stdout)


def seat(spots, hits):
    """The plane of the paving under a stall, as (height at its middle, rise along, rise across),
    or None: too little paving, or something stands where the car would."""
    heights = [ground(h) for h in hits]
    paved = [(a, b, y) for (a, b), y in zip(spots, heights, strict=True) if y is not None]
    if heights[MIDDLE] is None or len(paved) < 6:
        return None
    mid = heights[MIDDLE]
    if any(abs(y - mid) > 0.5 for *_, y in paved):  # a wall's top, a ramp's edge
        return None
    for (a, _), hit in zip(spots, hits, strict=True):
        floor = mid + 0.1 * a  # a lot is no steeper than this
        if any(
            floor + 0.35 < y < floor + 2.0 and not any(k in n for k in LEAVES + PAVED)
            for y, n in hit
        ):
            return None
    n = len(paved)
    ma, mb, my = (sum(p[k] for p in paved) / n for k in range(3))
    rise = sum((a - ma) * (y - my) for a, _, y in paved) / sum((a - ma) ** 2 for a, *_ in paved)
    side = sum((b - mb) * (y - my) for _, b, y in paved) / sum((b - mb) ** 2 for _, b, _ in paved)
    return my - rise * ma - side * mb, rise, side


class Ground:
    """The ground as props.Props asks for it (x east, y north): the plane of one stall at a time."""

    d = {"trees": []}
    plane = (0.0, 0.0, 0.0, 0.0, 0.0, 0.0)  # x, z, cos, sin of the stall, then its rises

    def z(self, x, y):
        x0, z0, turn, height, rise, side = self.plane
        dx, dz = x - x0, -y - z0
        c, s = math.cos(turn), math.sin(turn)
        return height + rise * (c * dx + s * dz) + side * (c * dz - s * dx)


def main():
    listing = json.loads((Path(__file__).parent / "campus_props.json").read_text())
    every, masts = list(stalls(listing["lots"])), listing["masts"]
    # which car would stand in each stall, so that the ground is looked at under the whole of it
    keys = [(round(x, 1), round(z, 1)) for x, z, *_ in every]
    cars = [props.pick(props.CARS, "car", *key) for key in keys]
    kit = props.kinds()
    sizes = [size(kit[kind]["solid"]) for kind in cars]
    under_car = [spots(*s) for s in sizes]
    points = [
        [
            round(x + math.cos(t) * a - math.sin(t) * b, 3),
            round(z + math.sin(t) * a + math.cos(t) * b, 3),
        ]
        for (x, z, t, *_), nine in zip(every, under_car, strict=True)
        for a, b in nine
    ]
    lines = paths()
    tree = STRtree(lines)
    racks = [rack(at, lines, tree) for at in listing["racks"]]
    lamps = listing["lamps"]
    feet = [m["at"] for m in masts + lamps] + [list(q) for hoops, _ in racks for q in hoops]
    hits = probe(points + feet)
    keep = walks()
    near = STRtree(keep)

    under = Ground()
    put = props.Props(under)
    put.built = Polygon()
    prepare(put.built)
    lost = {"no paving or not free": 0, "on a walk or before a door": 0}
    parked = {}
    for n, (x, z, t, row, lot) in enumerate(every):
        plane = seat(under_car[n], hits[n * 9 : (n + 1) * 9])
        if plane is None:
            lost["no paving or not free"] += 1
            continue
        # a deck's roof lies over the walks of the ground
        box = outline(x, z, t, *sizes[n])
        if not lot.get("deck") and len(near.query(box, predicate="intersects")):
            lost["on a walk or before a door"] += 1
            continue
        key = keys[n]
        if props.dice("stall", *key) >= (ACCESSIBLE if row.get("accessible") else FULL):
            continue
        under.plane = (x, z, t, *plane)
        nose = math.pi if props.dice("nose", *key) < 0.4 else 0.0
        askew = (props.dice("askew", *key) - 0.5) * 0.05
        if put.car(x, -z, -t + nose + askew, *key, kind=cars[n]):
            parked[lot["name"]] = parked.get(lot["name"], 0) + 1

    def stand(x, z, hit, up=0.0):
        floor = max(y for y, n in hit if "ground" in n.lower())
        under.plane = (x, z, 0.0, floor + up, 0.0, 0.0)

    for mast, hit in zip(masts, hits[len(points) :], strict=False):
        (x, z), (tx, tz) = mast["at"], mast["to"]
        stand(x, z, hit)
        # the arm runs from the pole toward `to`, as a town's does (bloomfield/streetscape.py)
        put.put("signal_mast", x, -z, math.atan2(z - tz, tx - x), 0.4, always=True)

    for lamp, hit in zip(lamps, hits[len(points) + len(masts) :], strict=False):
        x, z = lamp["at"]
        stand(x, z, hit, lamp.get("up", 0.0))
        put.put(lamp["kind"], x, -z, math.radians(lamp.get("turn", 0)), 0.3, always=True)

    hoop_hits = iter(hits[len(points) + len(masts) + len(lamps) :])
    stood = 0
    for hoops, heading in racks:
        three = [next(hoop_hits) for _ in hoops]
        if any(near_walk(q, near, keep) or not free(h) for q, h in zip(hoops, three, strict=True)):
            continue
        stood += 1
        for (x, z), hit in zip(hoops, three, strict=True):
            stand(x, z, hit)
            put.put("bike_rack", x, -z, -heading, 0.3, always=True)

    listed = put.square(None, None, 1.0, (0.0, 0.0))
    about = (
        "The cars in the campus's marked stalls, its signal masts, its bicycle racks and the lamps "
        "that its model lacks, by "
        "tools/places/build_campus_props.py from tools/places/campus_props.json: a list as a "
        "town's square carries (viewer/props-math.js). "
        "`plain`: their plates are left blank. Which stall holds a car, and which car, is "
        "UNVERIFIED."
    )
    OUT.write_text(
        json.dumps({"about": about, "plain": True, **listed}, separators=(",", ":")) + "\n"
    )
    print(
        f"{len(every)} stalls; {lost}; {sum(parked.values())} cars, {len(masts)} signal masts, "
        f"{len(lamps)} lamps"
    )
    print(f"{stood} of {len(racks)} mapped bicycle racks stand")
    print(", ".join(f"{k} {v}" for k, v in sorted(parked.items())))


if __name__ == "__main__":
    main()
