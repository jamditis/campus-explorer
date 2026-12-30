"""One square of a town, or some of its buildings: what stands there, and a quick look at it.

usage: python tools/town/square.py PLACE_DIR SX_SY [--build OUT_DIR] [--only ID,ID] [--photos DIR]

Prints each building of the square: its number, name, year, size, the sides it has (which way each
looks, how wide it is, how far from the street) and the look or the module that draws it.
With --build it builds only this square with 45 m round it (a few seconds) to OUT_DIR/SX_SY.glb, and
writes OUT_DIR/SX_SY.poses.json: every building from the street, from the front and from both
corners. tools/viewer-test/preview.mjs draws them. --photos: a folder with ID.jpg, ID_2.jpg ... that
the preview puts beside the pictures of the building.
"""

import argparse
import importlib
import json
import math
import sys
from pathlib import Path

import build
import byhand
import fronts
import houses
import looks
import sides
from shapely.geometry import LineString, Point, Polygon
from shapely.strtree import STRtree

ROUND, EYE = 45.0, 1.65
NAMES = ("east", "northeast", "north", "northwest", "west", "southwest", "south", "southeast")


def middle(b):
    return Polygon(b["body"][0][0]).buffer(0).centroid


def square_of(b, cell):
    c = middle(b)
    return math.floor(c.x / cell), math.floor(c.y / cell)


def way(v):
    return NAMES[round(math.atan2(v[1], v[0]) / (math.pi / 4)) % 8]


def faces(b, known, road, p):
    """{side: (where its middle lies, the way it looks, its length)}, the front first."""
    if "parts" in b:
        h = houses.House(None, b, {}, p.z, lambda x, y: road.distance(Point(x, y)))
        h.solids = [q for q in h.parts if q is h.main or not h.is_porch(q, h.main)]
        h.head = h.front(h.main)
        out = {}
        for s in houses.SIDES:
            lo, hi = h.span(s)
            t = h.sign(s) * (lo + hi) / 2
            way_ = 1 if s in "ne" else -1
            face = max((h.face_of(q, s) for q in h.solids), key=lambda f, w=way_: w * f)
            mid = h.xy(*((t, face) if s in "sn" else (face, t)))
            n = {"s": (0, -1), "n": (0, 1), "e": (1, 0), "w": (-1, 0)}[s]
            turn = (h.u[0] * n[0] + h.v[0] * n[1], h.u[1] * n[0] + h.v[1] * n[1])
            out[h.name_of(s)] = (mid, turn, hi - lo)
    else:
        ring = list(Polygon(b["body"][0][0]).exterior.coords)
        if not Polygon(b["body"][0][0]).exterior.is_ccw:
            ring = ring[::-1]
        front = build.heading(b, known, road)
        k = fronts.Block(None, ring, b["low"], b["low"] + 5, {}, {}, front)
        out = {}
        for name, (lo, hi) in k.extent.items():
            along = k.along(name)
            n = (along[1], -along[0])
            far = max(q[0] * n[0] + q[1] * n[1] for q in ring)
            t = (lo + hi) / 2
            out[name] = ((along[0] * t + n[0] * far, along[1] * t + n[1] * far), n, hi - lo)
    return {k: out[k] for k in sides.ORDER if k in out}


def stand(mid, turn, wide, tall, others):
    """How far from a wall one can stand to see it, with nothing in between."""
    want = max(9.0, wide * 0.95, tall * 1.25)
    line = LineString([(mid[0] + turn[0] * d, mid[1] + turn[1] * d) for d in (0.8, want + 1.5)])
    hit = [others.geometries[i] for i in others.query(line, predicate="intersects")]
    near = min((g.distance(Point(line.coords[0])) for g in hit), default=want + 1.5)
    return max(1.5, min(want, near - 0.7))


def poses(b, side, p, others, origin, photos):
    """The views of one building: its front, and the front with each of its flanks."""
    top = max((t for _, t in b["body"] if t is not None), default=b["low"] + 7) - b["low"]
    mid, turn, wide = side["front"]
    along = (-turn[1], turn[0])
    out = []
    for name, share, look in (("front", 0.0, 0.0), ("left", -0.75, -0.2), ("right", 0.75, 0.2)):
        v = (turn[0] + along[0] * share * 1.15, turn[1] + along[1] * share * 1.15)
        k = math.hypot(*v)
        v = (v[0] / k, v[1] / k)
        d = stand(mid, v, wide + (side.get(name, (0, 0, 0))[2] * 0.5 if share else 0), top, others)
        at = (mid[0] + v[0] * d, mid[1] + v[1] * d)
        to = (mid[0] + along[0] * look * wide, mid[1] + along[1] * look * wide)
        eye, aim = p.z(*at) + EYE, b["low"] + top * 0.46
        row = {
            "name": f"{b['id']}_{name}",
            "camera": [round(at[0] + origin[0], 2), round(eye, 2), round(-at[1] - origin[1], 2)],
            "target": [round(to[0] + origin[0], 2), round(aim, 2), round(-to[1] - origin[1], 2)],
            "fov": min(
                88,
                max(50, round(math.degrees(2 * math.atan(max(top * 0.62, wide * 0.42) / d)) + 8)),
            ),
        }
        if photos and name == "front":
            row["photo"] = [str(f) for f in sorted(Path(photos).glob(f"{b['id']}*.jpg"))][:3]
        out.append(row)
    return out


def main():
    ask = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ask.add_argument("place", type=Path)
    ask.add_argument("square")
    ask.add_argument("--build", type=Path)
    ask.add_argument("--only")
    ask.add_argument("--photos", type=Path)
    args = ask.parse_args()
    sys.path.insert(0, str(args.place))
    where, table = build.read(args.place, "place"), looks.table(args.place)
    years, own = build.read(args.place, "years"), importlib.import_module("own")
    p = build.Plan(build.read(args.place, "plan"), own)
    hands = byhand.owned(byhand.modules(args.place))
    cell, at = where["square"], tuple(int(k) for k in args.square.split("_"))
    x0, y0 = at[0] * cell - ROUND, at[1] * cell - ROUND
    window = (x0, y0, x0 + cell + 2 * ROUND, y0 + cell + 2 * ROUND)
    p.window = Polygon([(x0, y0), (window[2], y0), (window[2], window[3]), (x0, window[3])])
    road = p.shape("road")
    shapes = {b["id"]: Polygon(b["body"][0][0]).buffer(0) for b in p.d["buildings"]}
    only, views = set(args.only.split(",")) if args.only else None, []
    for b in p.d["buildings"]:
        if square_of(b, cell) != at or (only and b["id"] not in only):
            continue
        known = table.get(b["id"])
        side = faces(looks.shaped(b, known, years.get(b["id"])), known, road, p)
        top = max((t for _, t in b["body"] if t is not None), default=b["low"] + 7)
        made = f"look: {', '.join(k for k in known if k != 'src')}" if known else "usual"
        if b["id"] in own.OWN or b["id"] in hands:
            made = f"hand-made: {hands[b['id']].__name__ if b['id'] in hands else 'own.py'}"
        c = middle(b)
        print(f"{b['id']}  {(known or {}).get('name') or b.get('name', '')}  "
              f"[{'roof parts ' + str(len(b['parts'])) if 'parts' in b else 'flat roof'}; "
              f"{top - b['low']:.1f} m high; year {years.get(b['id'], '?')}; use {b.get('use')}] "
              f"at {c.x:.0f},{c.y:.0f}\n    {made}")  # fmt: skip
        for name, (mid, turn, wide) in side.items():
            print(f"    {name:5} looks {way(turn)}, {wide:.1f} m wide, "
                  f"{road.distance(Point(mid)):.0f} m from a street")  # fmt: skip
        if args.build:
            others = STRtree([g for k, g in shapes.items() if k != b["id"]
                              and g.distance(shapes[b["id"]]) < 40])  # fmt: skip
            views += poses(b, side, p, others, where["origin"], args.photos)
    if args.build:
        args.build.mkdir(parents=True, exist_ok=True)
        build.main(args.place, args.build / f"{args.square}.glb", window)
        for kind, (x, y, z) in sides.missed:
            print(f"no room for a {kind} at {x:.1f},{y:.1f}, {z:.1f} m over the sea")
        (args.build / f"{args.square}.poses.json").write_text(json.dumps(views, indent=1))
        print(len(views), "views")


if __name__ == "__main__":
    main()
