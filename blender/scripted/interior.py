"""Interiors from a plan's `interiors` list (see rooms.py and <area>/interior.json): partitions,
glazed partitions, slabs, ceilings, stair and lift blocks and piers, one object per floor and kind.
A shut door is a wood leaf in a maroon frame; an open one too, or glass in a frame on a floor with
`"doors": "glass"` (an opening with `"wood": true` keeps the wood). A floor with `"skirting": true`
gets a dark base where its walls and piers meet the floor, one with `"skirting": "#8f8c87"` a base
of that colour, `"skirting_height"` metres high. `"door_paint": "#565652"` paints a floor's shut and
wooden doors and their frames, `"frame_paint"` the frames alone. `"bar_paint"` is the colour of the
posts and rails of its glass walls and glass doors, and of these doors' frames; a glass wall may
have its own. `"wall_paint"` is the colour of its walls.
`rails` are glass guards (handrail.py),
`writing` words on the walls (writing.py), `swing_doors` doors that open for the walker as an
entrance's do.

Colours are neutral (white walls, grey floors): the source is a floor plan, which gives no
finishes. Every object is UNVERIFIED (positions from a sign plan, heights not on it).
"""

import math

import building
import geom
import handrail
import kit
import rooms
import writing
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

# warm white in the range of the published CCOM interior's walls (0.66 to 0.74 linear)
WALL = ("plaster", "interior_wall", "#d6d0c6", 0.9)
GLASS = ("glass", "interior_partition", "#9fb3bd", 0.05)
SLAB = ("concrete", "interior_floor", "#a4a4a0", 0.8)
# a shut door's leaf in a partition: the oak tone of the CCOM stair doors, in a frame of the
# maroon of the CCOM lobby's door frames (UNVERIFIED)
DOOR = ("wood", "interior_door", "#8f5b45", 0.6)
FRAME = ("paint", "interior_592d28", "#592d28", 0.6)
FRAME_W = 0.06  # a door frame's jambs and head, metres
# the posts and rails of a glass wall and of a glass door: the dark red of Joe's photographs of the
# corridor beside the newsroom
BARS = ("metal", "interior_6e1d22", "#6e1d22", 0.5)
STEEL = ("metal", "interior_c9ccce", "#c9ccce", 0.35)
# a floor's `skirting: true`: a dark base where its walls meet the floor (UNVERIFIED)
SKIRT = ("paint", "interior_skirting", "#3a3633", 0.6)
SKIRT_H, SKIRT_PROUD = 0.08, 0.015  # over the finished floor; before the wall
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


def _frame(leaf):
    """Jambs and head round a shut door's leaf, as wall pieces a little prouder than its wall."""
    (px, py), (qx, qy) = leaf["p"], leaf["q"]
    d = ((qx - px) ** 2 + (qy - py) ** 2) ** 0.5
    if d <= 2 * FRAME_W:
        return []
    ux, uy = (qx - px) / d * FRAME_W, (qy - py) / d * FRAME_W
    t, z0, z1 = leaf.get("wall", rooms.WALL) + 0.02, leaf["z0"], leaf["z1"]
    return [
        dict(p=(px, py), q=(px + ux, py + uy), t=t, z0=z0, z1=z1),
        dict(p=(qx - ux, qy - uy), q=(qx, qy), t=t, z0=z0, z1=z1),
        dict(p=(px + ux, py + uy), q=(qx - ux, qy - uy), t=t, z0=z1 - FRAME_W, z1=z1),
    ]


def _paint(colour):
    return ("paint", "interior_" + colour[1:], colour, 0.6)


def _base(f):
    """The finish of a floor's skirting."""
    return SKIRT if f["skirting"] is True else _paint(f["skirting"])


def _high(f):
    return f.get("skirting_height", SKIRT_H)


def _door(f):
    """The finishes of a floor's shut and wooden doors: the leaf and the frame."""
    leaf, frame = (f.get(k) for k in ("door_paint", "frame_paint"))
    both = (_paint(leaf),) * 2 if leaf else (DOOR, FRAME)
    return (both[0], _paint(frame)) if frame else both


def _wall(f):
    colour = f.get("wall_paint")
    return (WALL[0], "interior_" + colour[1:], colour, WALL[3]) if colour else WALL


def _bars(f, run=None):
    colour = (run or {}).get("bar_paint") or f.get("bar_paint")
    return _paint(colour) if colour else BARS


def _skirt(f, piece):
    """A floor with `skirting`: a base along a wall piece that stands on the floor."""
    if not f.get("skirting"):
        return []
    top = min(f.get("top", piece["z0"]) + _high(f), piece["z1"])
    out = []
    for s in rooms.standing(f, piece):  # round the free end of a wall too
        d = math.dist(s["p"], s["q"]) or 1.0
        x, y = ((s["q"][i] - s["p"][i]) / d * SKIRT_PROUD for i in (0, 1))
        p, q = (s["p"][0] - x, s["p"][1] - y), (s["q"][0] + x, s["q"][1] + y)
        out.append(dict(s, p=p, q=q, t=s["t"] + 2 * SKIRT_PROUD, z1=top))
    return out


def _boxes(b, pieces, spec):
    for piece in pieces:
        _add(b, *rooms.box_mesh(rooms.box(piece)), _mat(spec))


def _open_doors(b, f, run, keep):
    """The leaves and frames of a run's doors that stand open."""
    z0 = f.get("top", f["floor"])
    painted = [o for o in run.get("openings", []) if o.get("paint")]  # its own colour, a knob
    for o in painted:
        spec = _paint(o["paint"])
        one = dict(run, openings=[o])
        for leaf in rooms.leaves(one, z0, keep, rooms.shell(f)):
            _boxes(b, [leaf], spec)
            _boxes(b, [rooms.knob(leaf)], STEEL)
        for hole in rooms.door_frames(one, z0, keep, rooms.shell(f)):
            _boxes(b, _frame(hole), spec)
    run = dict(run, openings=[o for o in run.get("openings", []) if o not in painted])
    wood = [o for o in run["openings"] if o.get("wood") or f.get("doors") != "glass"]
    glass = [o for o in run["openings"] if o not in wood]
    leaf_of, frame_of = _door(f)
    framed = ((wood, frame_of), (glass, _bars(f) if f.get("bar_paint") else FRAME))
    if run.get("glazed") and not run.get("bars"):  # a leaf of the same glass
        _boxes(b, rooms.leaves(run, z0, keep, rooms.shell(f)), GLASS)
        wood = glass = []
    _boxes(b, rooms.leaves(dict(run, openings=wood), z0, keep, rooms.shell(f)), leaf_of)
    for leaf in rooms.leaves(dict(run, openings=glass), z0, keep, rooms.shell(f)):
        for pieces, spec in zip(rooms.glass_leaf(leaf), (GLASS, _bars(f), STEEL), strict=True):
            _boxes(b, pieces, spec)
    for some, spec in framed:
        for hole in rooms.door_frames(dict(run, openings=some), z0, keep, rooms.shell(f)):
            _boxes(b, _frame(hole), spec)


def _rails(f):
    """A floor's glass guards, one object each."""
    out = []
    for spec in f.get("rails", []):
        b, made = kit.Builder(spec["name"]), handrail.parts(spec)
        steel = _mat(STEEL)
        for foot, head in made["posts"]:
            b.beam(foot, head, handrail.SIDE, 0.02, steel)
        for r, runs in ((0.024, made["rails"]), (0.02, made["holds"])):
            for p, q in runs:
                b.tube(p, q, r, steel, sides=6)
        for pane in made["panes"]:
            _add(b, pane, rooms.SIX, _mat(GLASS))
        out.append(b.finish(recalc=False))
    return out


def _filled(shape):
    """The faces of an outline with holes, wound as the outline."""
    if len(shape) == 1 and len(shape[0]) == 4:
        return [range(4)]
    faces = tessellate_polygon([[Vector(p) for p in ring] for ring in shape])
    verts = [Vector(p) for ring in shape for p in ring]

    def turn(ring):  # twice the area as a vector
        return sum((a.cross(b) for a, b in zip(ring, ring[1:] + ring[:1], strict=False)), Vector())

    out = turn([Vector(p) for p in shape[0]])
    return [t if turn([verts[i] for i in t]).dot(out) > 0 else t[::-1] for t in faces]


def _writing(f):
    """The words on a floor's walls, one object each."""
    out = []
    for spec in f.get("writing", []):
        b = kit.Builder(spec["name"])
        m = _mat((spec.get("kind", "paint"), "interior_" + spec["colour"][1:], spec["colour"], 0.6))
        for shape in writing.pieces(spec):
            verts = [p for ring in shape for p in ring]
            _add(b, verts, _filled(shape), m)
        out.append(b.finish(recalc=False))
    return out


def _swing_doors(f):
    """The leaves of a floor's `swing_doors` (a vestibule's second row): each entry has a `ring`, on
    whose edge the leaves stand, and `doors` as a building's entrance has them (building.py,
    door_leaves). They open for the walker; `inner` keeps them out of the list of entrances
    (tools/web-export/doors_index.py), and an entry with `"inner": false` is an entrance."""
    out = []
    for part in f.get("swing_doors", []):
        for leaf in building.door_leaves(part, part["doors"]["building"]):
            if part.get("inner", True):
                leaf["door"] = {**leaf["door"].to_dict(), "inner": True}
            out.append(leaf)
    return out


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
        m = _mat(GLASS if kind == "glazing" else _wall(f))
        for run in runs:
            pieces = rooms.run_pieces(run, f["floor"], f["ceiling"], keep, rooms.shell(f))
            if kind == "glazing":  # a shut door in it is glass too
                parts = rooms.glass_wall(run, pieces, f["floor"])
                for made, spec in zip(parts, (GLASS, _bars(f, run), _wall(f)), strict=True):
                    _boxes(b, made, spec)
                pieces = []
            for piece in pieces:
                leaf = piece.get("door")  # a shut door's leaf: wood in a frame
                _add(b, *rooms.box_mesh(rooms.box(piece)), _mat(_door(f)[0]) if leaf else m)
                edge = _frame(piece) if leaf else _skirt(f, piece)
                if edge:
                    _boxes(b, edge, _door(f)[1] if leaf else _base(f))
            _open_doors(b, f, run, keep)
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
        if s.get("open"):  # a stair drawn step by step in `items`: the block is for the routes
            continue
        b = kit.Builder(s["name"])
        _add(b, *rooms.prism(s["ring"], s["z0"], s["z1"]), _mat(BLOCK[s["kind"]]))
        out.append(b.finish(recalc=False))
    # finishes and fittings: boxes of their own colour (`repeat`: a row of them)
    for s in f.get("items", []):
        b = kit.Builder(s["name"])
        spec = (s.get("kind", "plaster"), "interior_" + s["colour"][1:], s["colour"], 0.6)
        m = _mat(spec)
        shapes = s.get("shapes", {})  # furniture that is round or leans (rounded.py)
        for i, (ring, z0, z1) in enumerate(rooms.copies(s)):
            if i in shapes:
                points, curved, flat = shapes[i]
                b.faces(points, curved, m, smooth=True)
                b.faces(points, flat, m)
            else:
                _add(b, *rooms.prism(ring, z0, z1), m)
        out.append(b.finish(recalc=False))
    out += _rails(f) + _writing(f) + _swing_doors(f)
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
            _add(b, *rooms.prism(s["ring"], f["floor"], f["ceiling"]), _mat(_wall(f)))
            if f.get("skirting"):
                base, top = rooms.pier_base(s["ring"], SKIRT_PROUD), f.get("top", f["floor"])
                _add(b, *rooms.prism(base, f["floor"], top + _high(f)), _mat(_base(f)))
        out.append(b.finish(recalc=False))
    return out


def build(lay):
    """Every interior of the area's plan."""
    return [
        ob
        for f, z, rings in rooms.ceilings(lay.get("interiors", []))
        for ob in floor(f, (z, rings))
    ]
