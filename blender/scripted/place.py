"""Place what the plan lists besides the ground: stands, fences, hedges and fixtures.

The plan gives positions; the builders (`stand.py`, `fixtures.py`) give shapes. This module only
joins the
two: it seats each thing on the ground and turns it the way the plan says.
"""

import math
import re

import building
import court_steps
import details
import fixtures
import furniture
import geom
import interior
import kit
import plants
import stand


def _slug(text):
    return re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_")


def _name(zone, item, kind=""):
    """Object name: SW_<Zone>_<item>. An item whose name already starts with the zone's first word
    (zone `ne_buildings`, item `NE_bldg_...`) is not given the zone again: Blender cuts names at
    63 characters, and the cut would take the `_UNVERIFIED` ending.
    """
    z, n = _slug(zone), _slug(item.get("name") or kind)
    if n.lower().startswith(z.split("_")[0].lower() + "_"):
        return f"SW_{n}"
    return f"SW_{z.capitalize()}_{n}"


def _front_frame(ring, front):
    """
    Front-left corner, angle, length and depth of a stand: rows rise to the left of the front edge.
    """
    (ax, ay), (bx, by) = front
    cx = sum(p[0] for p in ring) / len(ring)
    cy = sum(p[1] for p in ring) / len(ring)
    if (bx - ax) * (cy - ay) - (by - ay) * (
        cx - ax
    ) < 0:  # the body is to the right: walk the edge the other way
        ax, ay, bx, by = bx, by, ax, ay
    length = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / length, (by - ay) / length
    depth = max((p[0] - ax) * -uy + (p[1] - ay) * ux for p in ring)
    return (ax, ay), math.degrees(math.atan2(uy, ux)), length, depth


def stands(lay, terrain):
    out, back = [], {}
    boxes = [s for s in lay["stands"] if "press" in s["name"].lower()]
    for s in lay["stands"]:
        if s in boxes:
            continue
        ring = geom.expand(s["ring"], True)
        at, angle, length, depth = _front_frame(ring, s["front"])
        z = terrain.at(at[0], at[1])
        name = _name(s["zone"], s)
        rows = int(s.get("rows") or max(3, round(depth / 0.7)))
        if s.get("style") == "bowl":  # solid concrete bowl, absolute levels (stand.bowl)
            out += stand.bowl(name, at, angle, length, depth, s)
        elif s.get("elevated", depth > 12):
            first, rise = s.get("first_row_height", 1.2), s.get("rise", 0.2)
            out += stand.grandstand(
                name,
                (at[0], at[1], z),
                angle,
                length,
                depth,
                rows,
                first_row_height=first,
                rise=rise,
                sections=s.get("sections"),
            )
            back[s["name"]] = dict(
                at=at, angle=angle, length=length, depth=depth, top=z + first + rows * rise, z=z
            )
        else:
            n = int(s.get("sections") or 1)
            gap = s.get("gap", 0.6)
            part = (length - (n - 1) * gap) / n
            place = kit.placer((at[0], at[1], 0.0), angle)
            for i in range(n):  # separate bleacher units side by side, as the photographs show
                px, py, _ = place(i * (part + gap), 0)
                made = stand.bleacher(
                    f"{name}_{i + 1}", (px, py, terrain.at(px, py)), angle, part, depth, rows
                )
                out += made if isinstance(made, list) else [made]
    for s in boxes:  # the press box stands behind the top rows of the stand it belongs to
        ring = geom.expand(s["ring"], True)
        host = back.get(s.get("on")) or next(iter(back.values()), None)
        if host is None:
            continue
        to_local = geom.frame(host["at"], host["angle"])[0]
        loc = [to_local(p[0], p[1]) for p in ring]
        u0, u1 = min(p[0] for p in loc), max(p[0] for p in loc)
        v0, v1 = min(p[1] for p in loc), max(p[1] for p in loc)
        place = kit.placer((host["at"][0], host["at"][1], 0.0), host["angle"])
        px, py, _ = place(u0, v0)
        cabin = s.get("cabin", 3.0)
        # `height` is the roof above the ground where the evidence gives it; else just above the top
        # row
        floor = (
            s["height"] - cabin if s.get("height", 0) > cabin + 2 else host["top"] - host["z"] + 0.3
        )
        out += stand.press_box(
            _name(s["zone"], s),
            (px, py, host["z"]),
            host["angle"],
            u1 - u0,
            v1 - v0,
            cabin,
            floor_z=floor,
            stair_side=s.get("stair_side", "left"),
        )
    return out


def ground_at(lay, terrain):
    """height(x, y) of the finished ground: a terrace's own level where a surface has one
    (court_steps.own_level), else the graded ground."""
    own = court_steps.own_level(lay["surfaces"])

    def at(x, y):
        z = own(x, y)
        return terrain.at(x, y) if z is None else z

    return at


def fences(lay, terrain):
    out, at = [], ground_at(lay, terrain)
    for f, line in zip(lay["fences"], geom.fence_lines(lay["fences"]), strict=True):
        name, kind = _name(f["zone"], f, "fence"), f.get("kind", "chain_link_black")
        if kind == "hedge":
            size = f.get("height", 4.5), f.get("width", 1.6)
            out.append(hedge(name, line, at, *size, f.get("colour")))
        elif f.get("crown"):
            size = f["thickness"], f["top"], f["foot"] if "foot" in f else at(*line[0]) - 0.3
            own = {k: f[k] for k in ("colour", "cap") if k in f}
            out.append(details.pier(name, line, *size, **own))
        elif kind.startswith("wall"):
            out.append(
                fixtures.wall(
                    name,
                    line,
                    f.get("height", 2.4),
                    ground=at,
                    kind=kind,
                    colour=f.get("colour"),
                    thickness=f.get("thickness", 0.25),
                    top=f.get("top"),
                    foot=f.get("foot"),
                    cap=f.get("cap"),
                    cap_depth=f.get("cap_depth", 0.06),
                )
            )
        elif kind in details.RAILS:
            size = dict(height=f.get("height", 1.0), colour=f.get("colour"), foot=f.get("foot"))
            size.update(middle=f.get("middle", True), loops=f.get("loops", False))
            out.append(details.rail(name, line, ground=at, kind=kind, **size))
        elif kind == "chain":
            size = {k: f[k] for k in ("height", "sag", "colour") if k in f}
            out.append(details.chain(name, f["path"], ground=at, **size))
        elif "net" in kind:
            out.append(fixtures.net_poles(name, line, f.get("height", 9.0), ground=at))
        else:
            colour = "black" if "black" in kind else "galvanised"
            out.append(fixtures.fence(name, line, f.get("height", 1.8), ground=at, colour=colour))
    return out


def hedge(name, line, ground, height, width, colour=None):
    """A clipped row as one solid: a rounded section swept along the line, evergreen unless the plan
    gives its `colour` ("#rrggbb"). Species UNVERIFIED.
    """
    b = kit.Builder(name + "_UNVERIFIED")
    leaf = kit.mat("foliage", "hedge_evergreen", (0.035, 0.075, 0.03), rough=1.0)
    if colour:
        leaf = kit.mat("foliage", f"hedge_{colour[1:]}", kit.srgb(colour), rough=1.0)
    pts = geom.resample(line, 2.0)
    left = geom.offset([(p[0], p[1]) for p in pts], width / 2)
    right = geom.offset([(p[0], p[1]) for p in pts], -width / 2)
    # section across the row: foot, shoulder, rounded top, shoulder, foot (as fractions of width and
    # height)
    sec = [
        (1.0, 0.0),
        (1.0, 0.72),
        (0.6, 0.95),
        (0.0, 1.0),
        (-0.6, 0.95),
        (-1.0, 0.72),
        (-1.0, 0.0),
    ]
    verts, faces = [], []
    for i, p in enumerate(pts):
        z = ground(p[0], p[1])
        wobble = (
            1 + 0.06 * math.sin(i * 1.7) + 0.04 * math.sin(i * 0.61)
        )  # shrubs in a row are not all one height
        for k, h in sec:
            x = p[0] + (left[i][0] - p[0]) * k if k >= 0 else p[0] + (right[i][0] - p[0]) * -k
            y = p[1] + (left[i][1] - p[1]) * k if k >= 0 else p[1] + (right[i][1] - p[1]) * -k
            verts.append((x, y, z - 0.1 + h * height * wobble))
        if i:
            a, c = (i - 1) * len(sec), i * len(sec)
            faces += [(a + j, c + j, c + j + 1, a + j + 1) for j in range(len(sec) - 1)]
    n = len(sec)
    faces += [tuple(range(n)), tuple(range((len(pts) - 1) * n + n - 1, (len(pts) - 1) * n - 1, -1))]
    b.faces(verts, faces, leaf, smooth=True)
    return b.finish()


def points(lay, terrain):
    out, ground = [], ground_at(lay, terrain)
    ff = lay["field_frame"]
    for p in lay["points"]:
        kind, (x, y) = p["kind"], p["at"]
        # `base`: the height of what the thing stands on when that is not this build's ground
        at = (x, y, p["base"] if "base" in p else ground(x, y))
        name, angle = _name(p["zone"], p, kind), p.get("angle", 0.0)
        opt = {}
        if "height" in p:
            opt["height"] = p["height"]
        if kind == "light_pole":
            if ff and "angle" not in p:  # flood lights face the middle of the field
                angle = math.degrees(math.atan2(ff["centre"][1] - y, ff["centre"][0] - x))
            out.append(fixtures.light_pole(name, at, angle, **opt))
        elif kind == "goalpost":
            # the goal stands on the field's long axis, 6 ft behind the end line, facing the field
            if ff:
                to_local, to_model = geom.frame(ff["centre"], ff["angle"])
                side = 1 if to_local(x, y)[0] > 0 else -1
                gx, gy = to_model(side * (60 * 0.9144 + 1.83), 0.0)
                at, angle = (gx, gy, terrain.at(gx, gy)), ff["angle"] + (180 if side > 0 else 0)
            out.append(fixtures.goalpost(name, at, angle, unverified=bool(p.get("unverified"))))
        elif kind == "foul_pole":
            out.append(fixtures.foul_pole(name, at, angle, side=p.get("side", "left"), **opt))
        elif kind == "soccer_goal":
            out.append(fixtures.soccer_goal(name, at, angle))
        elif kind == "pylon":
            out.append(fixtures.pylon(name, at, angle, **opt))
        elif kind == "mast":
            mast = dict(base=p["base_width"], top=p["top_width"], antenna=p.get("antenna", 0.0))
            out.append(fixtures.mast(name, at, angle, p["height"], **mast))
        elif kind == "scoreboard":
            out.append(
                fixtures.scoreboard(
                    name,
                    at,
                    angle,
                    p.get("width", 6.0),
                    p.get("board_height", 3.0),
                    clear=p.get("clear", 3.0),
                )
            )
        elif kind == "bench" and p.get("path"):
            line = geom.expand(p["path"], False)
            out.append(fixtures.curved_bench(name, line, ground))
        elif kind == "litter_bin":
            own = {k: p.get(k) for k in ("colour", "lid")}
            out.append(fixtures.litter_bin(name, at, angle, **own))
        elif kind == "lettering":
            out.append(details.lettering(name, p, ground))
        elif kind == "boulder":
            own = {k: p.get(k) for k in ("width", "colour")}
            out.append(fixtures.boulder(name, at, angle, p.get("length", 1.2), **own, **opt))
        elif kind == "bench":
            if p["zone"] == "field" and ff:
                # a team area: benches end to end along the sideline, players facing the field
                to_local = geom.frame(ff["centre"], ff["angle"])[0]
                facing = ff["angle"] + (-90 if to_local(x, y)[1] > 0 else 90)
                n = max(1, round(p.get("length", 6.0) / 7.5))
                run = kit.placer((x, y, 0.0), ff["angle"])
                for i in range(n):
                    bx, by, _ = run((i - (n - 1) / 2) * 7.5, 0)
                    seat = (bx, by, ground(bx, by))
                    out.append(fixtures.team_bench(f"{name}_{i + 1}", seat, facing, 6.0))
            elif p.get("length", 1.8) >= 4.0:
                # a long bench beside a pitch is a team bench: `angle` is its long direction, and
                # it faces the nearest turf unless the plan gives `facing`
                facing = p.get("facing")
                if facing is None:
                    turf = [t["ring"] for t in lay["surfaces"] if t["kind"] == "turf"]
                    mids = [
                        (sum(q[0] for q in r) / len(r), sum(q[1] for q in r) / len(r)) for r in turf
                    ]
                    facing = angle + 90
                    if mids:
                        mx, my = min(mids, key=lambda m: (m[0] - x) ** 2 + (m[1] - y) ** 2)
                        a = math.radians(facing)
                        if (mx - x) * math.cos(a) + (my - y) * math.sin(a) < 0:
                            facing += 180
                out.append(fixtures.team_bench(name, at, facing, p["length"]))
            else:
                out.append(fixtures.platform_bench(name, at, angle, p.get("length", 1.8)))
        elif kind == "clump":
            own = dict(width=p.get("width"), leaf=p.get("colour"), flower=p.get("flower"))
            out.append(plants.clump(name, at, angle, p.get("look", "green"), **own, **opt))
        elif kind in ("gate", "flasher"):
            out.append(
                fixtures.crossing_gate(
                    name, at, angle, p.get("arm", 7.0 if kind == "gate" else 0.0)
                )
            )
        elif kind == "lamp":
            out.append(fixtures.lot_lamp(name, at, angle, heads=p.get("heads", 1), **opt))
        elif kind == "sign":
            out.append(
                fixtures.station_sign(
                    name,
                    at,
                    angle,
                    p.get("width", 1.8),
                    p.get("board", 0.9),
                    clear=p.get("clear", 1.6),
                )
            )
        elif kind == "bike_rack":
            own = {k: p[k] for k in ("style", "length", "colour") if k in p}
            out.append(fixtures.bike_rack(name, at, angle, p.get("hoops", 4), **own, **opt))
        elif kind in furniture.KINDS:
            out.append(furniture.make(p, name, at, angle, ground))
        elif kind in details.KINDS:
            out += details.make(p, name, at, angle)
        elif kind == "cafe_table":
            out.append(fixtures.cafe_table(name, at, angle, p.get("umbrella", False)))
        elif kind == "ticket_machine":
            out.append(fixtures.ticket_machine(name, at, angle))
        elif kind == "utility_pole":
            out.append(fixtures.utility_pole(name, at, angle, **opt))
        elif kind == "mini_high" and p.get("ring"):
            ring = [(q[0], q[1]) for q in p["ring"]]
            out.append(
                fixtures.mini_high_platform(
                    name, ring, at[2] + p.get("deck", 1.0), at[2], ramp=p.get("ramp")
                )
            )
    return out


def buildings(lay, terrain):
    """Plain massing for small buildings the evidence gives only an outline and a height for."""
    out = []
    wall = kit.mat("plaster", "massing_wall", kit.srgb("#b9b6ad"), rough=0.9)
    roof = kit.mat("metal", "massing_roof", kit.srgb("#7d8084"), rough=0.6, metal=0.3)
    for b in lay["buildings"]:
        if "top" in b or b.get("style") in building.EXTERIOR_MODELS:
            continue  # building.py makes roofed parts and site-specific models
        ring = geom.expand(b["ring"], True)
        if geom.area(ring) < 0:
            ring = ring[::-1]
        zs = [terrain.at(x, y) for x, y in ring]
        base, top = min(zs) - 0.3, max(zs) + b["height"]
        m = kit.Builder(_name(b["zone"], b) + "_UNVERIFIED")
        m.prism(ring, base, top - 0.25, wall, top=False)
        eave = geom.offset(ring, -0.3, True)  # the roof oversails the walls by 0.3 m
        m.prism(eave, top - 0.25, top, roof, top=True, bottom=True)
        out.append(m.finish())
    return out


# tree meshes of the main model, by the plan's `species` (none given: red maple)
TREES = {
    "red_maple": "Tree_RedMaple_LOD1_v2Oct",
    "sugar_maple": "Tree_SugarMaple_LOD1_v2Oct",
    "pin_oak": "Tree_PinOak_LOD1_v2Oct",
    "tulip_poplar": "Tree_TulipPoplar_LOD1",
    "american_beech": "Tree_AmericanBeech_LOD1",
    "sweetgum": "Tree_Sweetgum_LOD1",
    "white_pine": "Tree_WhitePine_LOD1",
}


def _tree_meshes(assets, wanted):
    """Load the tree meshes for the wanted species from a main-model .blend (once per run).
    Returns {species: (mesh, lowest z, highest z, crown radius)}; a species whose mesh is missing is
    left out. The meshes do not all start at z 0, so both ends are needed to seat a scaled tree; the
    crown radius (the farthest vertex from the trunk axis) scales a tree to a plan's `crown`.
    """
    import bpy

    names = {sp: TREES.get(sp, TREES["red_maple"]) for sp in wanted}
    missing = sorted({n for n in names.values() if n not in bpy.data.meshes})
    if missing:
        with bpy.data.libraries.load(str(assets)) as (src, dst):
            dst.meshes = [n for n in missing if n in src.meshes]
    out = {}
    for sp, n in names.items():
        mesh = bpy.data.meshes.get(n)
        if mesh is None:
            print("SW", n, "not found in", assets)
            continue
        zs = [v.co.z for v in mesh.vertices]
        r = max(math.hypot(v.co.x, v.co.y) for v in mesh.vertices)
        out[sp] = (mesh, min(zs), max(zs), r)
    return out


def trees(lay, terrain, assets):
    """Single trees, as copies of tree meshes of the main model.

    `assets` is a main-model .blend (a release file will do). Position and height are from the plan.
    The species is a guess at best (the plan's `species`, red maple when it gives none), so every
    tree is UNVERIFIED for it. `crown` (metres across, optional) sets its width. Trees that another
    source model already has (plan field `skip`), trees outside the footprint and trees whose trunk
    stands in a building, stand, wall or fence (geom.tree_room) are left out, and a crown is never
    wider than the room its trunk has to the nearest building.
    """
    import bpy

    todo = [p for p in lay["points"] if p["kind"] == "tree" and not p.get("skip")]
    # an area with no ground of its own has no outline to keep its trees inside
    foot = lay["footprint"]
    todo = [p for p in todo if foot is None or geom.inside(foot, *p["at"])]
    # no trunk in or against a building, stand, wall or fence of the plan (geom.tree_room, #243);
    # a crown that would reach a building is narrowed to the room the trunk has, as a plan
    # `crown` does
    # (a part placed by a point, like a cupola, has no outline)
    rings = [geom.expand(b["ring"], True) for b in lay["buildings"] + lay["stands"] if "ring" in b]
    lines = geom.fence_lines(lay["fences"], hedges=False)
    room = {id(p): geom.tree_room(*p["at"], rings, lines) for p in todo}
    for p in todo:
        if min(room[id(p)]) < geom.TRUNK_CLEAR:
            print(
                "SW tree",
                p["name"],
                "at",
                p["at"],
                "left out: its trunk stands in a building, wall or fence",
            )
    todo = [p for p in todo if min(room[id(p)]) >= geom.TRUNK_CLEAR]
    if not todo:
        return []
    if not assets:
        print("SW no --assets file: skipping", len(todo), "trees")
        return []
    meshes = _tree_meshes(assets, {p.get("species", "red_maple") for p in todo})
    out, ground = [], ground_at(lay, terrain)
    for i, p in enumerate(todo):
        sp = p.get("species", "red_maple")
        if sp not in meshes:
            continue
        mesh, low, high, r = meshes[sp]
        x, y = p["at"]
        ob = bpy.data.objects.new(_name(p["zone"], p, "tree") + "_UNVERIFIEDspecies", mesh)
        k = p.get("height", 12.0) / (high - low)
        # a plan `crown` (metres across) sets the width apart from the height: a young columnar
        # conifer against a wall is far narrower than the species mesh scaled to its height
        kxy = min(p["crown"] / (2 * r) if "crown" in p else k, room[id(p)][0] / r)
        ob.location = (x, y, ground(x, y) - 0.1 - low * k)
        ob.scale = (kxy, kxy, k)
        ob.rotation_euler = (0, 0, math.radians((i * 137.5) % 360))
        kit.collection().objects.link(ob)
        out.append(ob)
    return out


def build(lay, terrain, assets=None):
    return (
        trees(lay, terrain, assets)
        + stands(lay, terrain)
        + building.build(lay, terrain, lambda b: _name(b["zone"], b))
        + fences(lay, terrain)
        + points(lay, terrain)
        + buildings(lay, terrain)
        + interior.build(lay)
    )
