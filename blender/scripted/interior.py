"""Interiors from a plan's `interiors` list (see rooms.py and <area>/interior.json): partitions,
glazed partitions, slabs, ceilings, stair and lift blocks and piers, one object per floor and kind.

Colours are neutral (white walls, grey floors): the source is a floor plan, which gives no
finishes. Every object is UNVERIFIED (positions from a sign plan, heights not on it).
"""

import geom
import kit
import rooms

# warm white in the range of the published CCOM interior's walls (0.66 to 0.74 linear)
WALL = ("plaster", "interior_wall", "#d6d0c6", 0.9)
GLASS = ("glass", "interior_partition", "#9fb3bd", 0.05)
# a finished pale floor (the CCOM atrium terrazzo and corridors in Joe's photos, #255), not raw
# grey concrete, which read as an unfinished shell beside the terrazzo (UNVERIFIED)
SLAB = ("paint", "interior_floor", "#d2cec6", 0.6)
# a shut door's leaf in a partition: the oak tone of the CCOM stair doors (UNVERIFIED)
DOOR = ("wood", "interior_door", "#8f5b45", 0.6)
BLOCK = {"stair": ("concrete", "interior_stair", "#b8b6b0", 0.85), "lift": WALL}
# white lay-in tile, as in Joe's CCOM photos (#255); every interior floor gets one (UNVERIFIED)
CEILING = ("plaster", "interior_ceiling", "#eceae5", 0.9)


def _mat(spec):
    kind, name, colour, rough = spec
    # glass shows the room behind it in Blender too (the viewer treats the glass category itself)
    alpha = 0.3 if kind == "glass" else 1.0
    return kit.mat(kind, name, kit.srgb(colour), rough=rough, alpha=alpha)


def _add(builder, verts, faces, material):
    builder.faces(verts, [tuple(f) for f in faces], material)


def floor(f, ceiling=None):
    """Objects of one floor: {"walls", "slabs", "blocks", "solids", ...} as rooms.py reads them;
    `ceiling`: (z, rings) of its ceiling (rooms.ceilings), one face each, facing down."""
    keep = [k["ring"] for k in f["keep_out"]]
    out = []
    runs = rooms.met_runs(f)
    groups = {
        "walls": [w for w in runs if not w.get("glazed")],
        "glazing": [w for w in runs if w.get("glazed")],
    }
    for kind, runs in groups.items():
        if not runs:
            continue
        b = kit.Builder(f"SW_{f['name']}_{kind}_UNVERIFIED")
        m = _mat(GLASS if kind == "glazing" else WALL)
        for run in runs:
            for piece in rooms.run_pieces(run, f["floor"], f["ceiling"], keep, f["inside"]):
                # a shut door's leaf: wood in a wall, glass in glazing
                leaf = piece.get("door") and kind == "walls"
                _add(b, *rooms.box_mesh(rooms.box(piece)), _mat(DOOR) if leaf else m)
        if b.mats:
            out.append(b.finish(recalc=False))
    for s in f["slabs"]:
        b = kit.Builder(s["name"])
        spec = (
            (s.get("kind", SLAB[0]), "interior_" + s["colour"][1:], s["colour"], 0.6)
            if s.get("colour")
            else SLAB
        )  # a slab may give its own finish (the lobby's terrazzo)
        _add(b, *rooms.prism(s["ring"], s["z0"], s["z1"]), _mat(spec))
        out.append(b.finish(recalc=False))
    for s in f["blocks"]:
        b = kit.Builder(s["name"])
        _add(b, *rooms.prism(s["ring"], s["z0"], s["z1"]), _mat(BLOCK[s["kind"]]))
        out.append(b.finish(recalc=False))
    # finishes and fittings: boxes of their own colour (`repeat`: a row of them)
    for s in f.get("items", []):
        b = kit.Builder(s["name"])
        spec = (s.get("kind", "plaster"), "interior_" + s["colour"][1:], s["colour"], 0.6)
        m = _mat(spec)
        for ring, z0, z1 in rooms.copies(s):
            _add(b, *rooms.prism(ring, z0, z1), m)
        out.append(b.finish(recalc=False))
    if ceiling and ceiling[1]:
        z, rings = ceiling
        b = kit.Builder(f"SW_{f['name']}_ceiling_UNVERIFIED")
        m = _mat(CEILING)
        for ring in rings:
            ring = ring if geom.area(ring) < 0 else ring[::-1]  # clockwise from above: faces down
            _add(b, [(x, y, z) for x, y in ring], [list(range(len(ring)))], m)
        out.append(b.finish(recalc=False))
    if f["solids"]:
        b = kit.Builder(f"SW_{f['name']}_piers_UNVERIFIED")
        for s in f["solids"]:
            _add(b, *rooms.prism(s["ring"], f["floor"], f["ceiling"]), _mat(WALL))
        out.append(b.finish(recalc=False))
    return out


def build(lay):
    """Every interior of the area's plan."""
    return [
        ob
        for f, z, rings in rooms.ceilings(lay.get("interiors", []))
        for ob in floor(f, (z, rings))
    ]
