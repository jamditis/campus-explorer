"""The two tiled porches on the west front and the concrete slabs that fall from them to the road.
Pure; every number stands in porches.json. Along the wall line toward the west `a` is -s."""

from coleexterior.walllamps import lantern
from facade import blocks
from facade.lines import Line
from facade.mass import extruded

from . import leanto


def parts(plan):
    out = []
    for porch in plan["porches"]:
        made, rods, rakes = one(plan, porch)
        out.append((f"_{porch['name']}", made, rods))
        out.append((f"_{porch['name']}_rake_tiles", rakes, []))
        slab = plan["slabs"][porch["name"]]
        out.append((f"_{porch['name']}_slab", ramp(slab, plan["slabs"]["bottom"]), []))
    return out


def one(plan, porch):
    line, u = Line((0.0, plan["front"]), 180), plan["front"]

    def a(*places):
        return tuple(sorted(-s for s in places))

    v = plan["wall"]
    wall = {**v, "arches": {**v["arches"], "at": [-porch["arch"]]}}
    made = leanto.wall(line, a(*porch["wall"]), wall)
    north = porch["held"] > porch["open"]
    free = (not north, north)
    roof, rods, rakes = leanto.roof(
        line, a(porch["held"], porch["open"]), a(*porch["over"]), plan["roof"], free
    )
    made += roof
    if "pipe" in porch:
        pipe = leanto.gutter_pipe(line, -porch["pipe"], -1, plan["roof"], plan["gutter_pipe"])
        made.append(("gutter", pipe))
    for at in porch["lamps"]:
        lamps, irons = lantern(line, -at, plan["lantern"]["z"], plan["lantern"])
        made += lamps
        rods += irons
    return made + sides(plan, porch, north, u), rods, rakes


def sides(plan, porch, north, u):
    """The side away from the pavilion: a pier behind the front wall and a beam from it to the
    building, up to the slope of the roof and open below; and the neck of wall that joins the porch
    to the pavilion's corner."""
    v, t, (z0, z1, z2) = plan["side"], plan["wall"]["thick"], plan["wall"]["z"]
    way = 1 if north else -1
    s = sorted((porch["open"], porch["open"] + way * t))
    pier, back = (v["open"][1], u - t), v["open"][0]
    top, low = (leanto.level(plan["roof"], u - at) - 0.1 for at in (back, u))
    beam = [(back, v["head"]), (u - t, v["head"]), (u - t, z2), (u, z2), (u, low), (back, top)]
    walls = blocks.box(s, pier, (z1, v["head"]))
    walls += [f for faces in extruded(beam, s) for f in faces]
    base = leanto.pier(s, pier, (z0, z1), plan["wall"]["courses"])
    cap = plan["wall"]["cap"]
    end = pier[1] - cap["out"] - 0.02
    ring = [(s[0], end), (s[0], pier[0]), (s[1], pier[0]), (s[1], end)]
    caps = blocks.strip(ring, leanto.edge(cap))
    far = porch["wall"][1 if north else 0]
    neck = sorted((far, far - way * t))
    d = v["neck"], u - t - 0.01
    walls += blocks.box(neck, d, (z1, z2 - 0.06))
    joined = blocks.box(neck, d, (z0 + 0.05, z1))
    return [
        ("wall", walls),
        ("stone", base["stone"] + joined),
        ("joint", base["joint"]),
        ("cap", caps),
    ]


def ramp(slab, bottom):
    """A slab whose top follows points (u, z) down from the porch, paved with brick between the
    two values of `brick`, which are among the points."""
    top, (b0, b1) = slab["top"], slab.get("brick", (0, 0))
    section = [(top[0][0], bottom), (top[-1][0], bottom), *reversed(top)]
    faces, ends = extruded(section, slab["s"])
    laid = [f for f in faces if all(b0 <= u <= b1 for _, u, _ in f)]
    return [("floor", [*(f for f in faces if f not in laid), *ends]), ("brick", laid)]
