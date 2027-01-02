"""The houses round the campus from a place's plan: buildings alone, since the campus model has
the ground, the streets and the trees there. One raw model for each tile of the campus.

usage: python tools/town/neighbours.py PLACE_DIR OUT_DIR    (then town_pack.mjs)
       python tools/town/neighbours.py PLACE_DIR slim       (plan.json with only what is read here)

The place's `hand/` holds its hand-made buildings (byhand.py), which may use the parts of
Bloomfield's (houseparts.py, quad.py).

Left out: a building in the footprint of an area of `blender/scripted`, which draws its own, those
of the place's `OWN`, and roofs without walls. The site build takes each plain far house away where
one of these stands (tools/web-export/far_clear.mjs)."""

import importlib
import json
import sys
from pathlib import Path

import build
import byhand
import looks
import mesh as mesh_math
import rooftops
import sidewalls
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

AREAS = Path(__file__).resolve().parents[2] / "blender" / "scripted"
KEPT = ("origin", "box", "step", "ground", "road", "buildings", "kinds")


def rings(shape):
    """The outer rings of a footprint, however deep they lie in lists."""
    if shape and isinstance(shape[0][0], int | float):
        yield [q[:2] for q in shape]
    else:
        for part in shape or ():
            yield from rings(part)


def built(folder=AREAS):
    """What the areas of the campus cover."""
    found = []
    for path in sorted(Path(folder).glob("*/footprint.json")):
        found += [
            Polygon(r).buffer(0) for r in rings(json.loads(path.read_text()).get("footprint"))
        ]
    return unary_union(found)


def kept(rows, taken, own):
    """The buildings near the place's route that no area and no module draws."""
    out, route = [], LineString(own.ROUTE)
    for b in rows:
        shape = Polygon(b["body"][0][0]).buffer(0)
        if b["id"] in own.OWN or "roof" in b.get("use", ""):
            continue
        if shape.distance(route) < own.REACH and shape.intersection(taken).area < 0.2 * shape.area:
            out.append(b)
    return out


def tiles(rows, size):
    """{(i, j): the buildings whose middle lies in that tile}: each house is whole in one file."""
    out = {}
    for b in rows:
        c = Polygon(b["body"][0][0]).centroid
        out.setdefault((int(c.x // size), int(c.y // size)), []).append(b)
    return out


def draw(folder):
    """{(i, j): the mesh of its houses} and what place.json says."""
    where, table, years = (build.read(folder, "place"), looks.table(folder),
                           build.read(folder, "years"))  # fmt: skip
    own = importlib.import_module("own")
    p = build.Plan(build.read(folder, "plan"), own)
    p.taken = set()
    hands = byhand.owned(byhand.modules(folder))
    p.rows = {b["id"]: b for b in p.d["buildings"]}
    rows = [looks.shaped(b, table.get(b["id"]), years.get(b["id"]))
            for b in kept(p.d["buildings"], built(), own)]  # fmt: skip
    road, route, out = p.shape("road"), LineString(own.ROUTE), {}
    way = lambda b: build.heading(b, table.get(b["id"]), road)  # noqa: E731
    for at, here in sorted(tiles(rows, where["square"]).items()):
        p.d["buildings"] = [b for b in here if b["id"] not in hands]
        m = out[at] = mesh_math.Mesh(1e5, where["name"], where["mark"])  # one cell: one draw each
        kinds = build.buildings(m, p, table, road, route)
        sidewalls.town(m, p.d["buildings"], table, years, own.OWN, way)
        rooftops.town(m, p.d["buildings"], table, own.OWN)
        for module in dict.fromkeys(hands[b["id"]] for b in here if b["id"] in hands):
            module.build(m, p)
        mesh_math.gather(m)
        print(at, kinds, m.triangles(), "triangles", len(m.parts), "draws")
    return out, where


def main(folder, out):
    sys.path[:0] = [str(folder)]
    sys.path.append(str(Path(__file__).resolve().parent / "bloomfield"))
    if out == "slim":
        path = Path(folder) / "plan.json"
        plan = {k: v for k, v in json.loads(path.read_text()).items() if k in KEPT}
        own = importlib.import_module("own")
        plan["buildings"] = kept(plan["buildings"], built(), own)
        path.write_text(json.dumps(plan, separators=(",", ":")))
        return
    parts, where = draw(Path(folder))
    Path(out).mkdir(parents=True, exist_ok=True)
    for (i, j), m in parts.items():
        name = f"sw_{where['name']}_t_{i}_{j}.glb"
        part = m.square(None, None, where["origin"], False)
        mesh_math.write_glb(part, Path(out) / name, {}, "tools/town/neighbours.py", plain=True)
    (Path(out) / "place.json").write_text(json.dumps({"about": where["about"]}))


if __name__ == "__main__":
    main(*sys.argv[1:3])
