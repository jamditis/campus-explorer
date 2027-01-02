"""Load the plan files and work out what the builders share: dense outlines, layers, paint sheets.

Pure Python (no bpy, no numpy), so `paint.py` (system Python) and `ground.py` (Blender) see the same
layout.
"""

import json
import math
from pathlib import Path

import court_steps
import doorways
import gaps
import geom
import letters
import marks
import plants
import rough

# water lies over soft ground (a pond in a gravel yard) and under paving (a walk across it wins)
LAYER = {
    "lawn": 0,
    "mulch": 1,
    "gravel": 2,
    "river_stone": 2,
    "water": 2.5,
    "asphalt": 3,
    "turf": 4,
    "concrete_worn": 4.9,  # laid round the lighter slabs
    "concrete": 5,
    "brick": 6,
    "pavers": 6,
    "brick_pavers": 6,
    "flagstone": 6,
}
YD = 0.9144
PAINTABLE = {"asphalt", "turf", "gravel"}  # gravel: chalk lines on a clay infield
# texture sheet resolution, pixels per metre: 4 in lines are 2 to 3 pixels wide
PPM = {"asphalt": 20.0, "turf": 24.0, "gravel": 24.0, "lawn": 20.0}


def closed():
    """The closed buildings (closed.json `closed`: area name -> {building, door, why}): their
    interior plans stay in git but are not built (areas), listed (build_rooms.py, build_indoor.py)
    or entered; a walker who would start inside one stands at its `door` (model metres)."""
    f = Path(__file__).resolve().parent / "closed.json"
    return json.loads(f.read_text())["closed"]


def areas(args=()):
    """The plan folders to work on: every folder beside this file that holds a footprint.json (an
    area that owns ground) or an interior.json (interiors only: no ground, no supersede rules),
    or only those named after `--areas` (comma separated) in `args`."""
    here = Path(__file__).resolve().parent
    shut = closed()
    found = sorted(
        d
        for d in here.iterdir()
        if (d / "footprint.json").exists()
        or ((d / "interior.json").exists() and d.name not in shut)
    )
    if "--areas" in args:
        want = args[args.index("--areas") + 1].split(",")
        missing = set(want) - {d.name for d in found}
        if missing:
            raise SystemExit(f"no such area: {sorted(missing)}")
        found = [d for d in found if d.name in want]
    after = {}
    for d in found:
        f = d / "footprint.json"
        if f.exists():
            after[d.name] = json.loads(f.read_text()).get("build_after", [])
    order = build_order([d.name for d in found], after)
    return sorted(found, key=lambda d: order.index(d.name))


TILE = 160.0  # metres: the export's tile grid (tools/web-export/make_chunks.py TILE)


def tile_group(area, x, y):
    """Tile group of an object of an area with `own_tiles`, from the centre (x, y) of its box: the
    area name and the grid cell, in letters only (cell -1, 2 is "mbpc"), since the group name sits
    in a tile name before `_t_<x>_<y>`. One group per cell, so each is filed in a tile of its
    own."""

    def code(n):
        k = abs(n)
        letters = ""
        while True:
            letters = chr(97 + k % 26) + letters
            k //= 26
            if not k:
                return ("m" if n < 0 else "p") + letters

    return area + code(math.floor(x / TILE)) + code(math.floor(y / TILE))


def claims(dirs):
    """Claimed area -> its claimants, over the plan folders `dirs`. An area may claim (supersede
    `claim`) the ground other scripted areas published first, inside its own footprint; the export
    cuts that ground out of their tiles (tools/web-export/claim.mjs). A claimant has tiles of its
    own, so the cut never reaches its own ground; it claims only areas with ground, never itself.
    A claimant may be claimed too (`route46` takes a strip of `cloveeast`, which claims `overlook`):
    its own cut leaves the tiles of the areas that claim it alone, so claims may not run in a ring.
    Several areas may claim parts of a large one (`core`), each its own part: two claimants may not
    lie over each other."""
    found = {d.name: load(d) for d in dirs if (d / "footprint.json").exists()}

    def under(name):
        """The areas a claim reaches, and those their own claims reach."""
        seen, todo = set(), list(found[name]["claim"])
        while todo:
            c = todo.pop()
            if c in found and c not in seen:
                seen.add(c)
                todo += found[c]["claim"]
        return seen

    out = {}
    for name, lay in found.items():
        for c in lay["claim"]:
            if not lay["own_tiles"]:
                raise SystemExit(f"{name}: a claim needs own_tiles")
            if c not in found or not found[c]["footprint"] or name in under(name):
                raise SystemExit(f"{name}: cannot claim {c}")
            for by in out.get(c, []):
                mine, theirs = lay["footprint"], found[by]["footprint"]
                if any(geom.inside(theirs, x, y) for x, y, *_ in geom.resample(mine, 1.0, True)):
                    raise SystemExit(f"{c}: the claims of {by} and {name} overlap")
                if any(geom.inside(mine, x, y) for x, y, *_ in geom.resample(theirs, 1.0, True)):
                    raise SystemExit(f"{c}: the claims of {by} and {name} overlap")
            out.setdefault(c, []).append(name)
    return out


def check_claims(built):
    """Refuse a build of a claimant together with an area it claims: the claimed areas are not
    built again (their LiDAR boxes were never recorded), and every seam and edge rule of one build
    assumes that its areas meet at their edges, not that one lies over another."""
    names = {d.name for d in built}
    for c, claimants in claims(areas()).items():
        for by in claimants:
            if c in names and by in names:
                raise SystemExit(f"{by} claims {c}: build {by} alone (--areas {by})")


def build_order(names, after):
    """The order the areas `names` are built in: by name, except that an area comes after every
    area its footprint.json names in `build_after` (`after`: name -> names; a name not being built
    is ignored). Along a shared edge the area built first sets the heights of the vertices both
    meshes have (seam.py), so an area fitted into reviewed neighbours builds after them and takes
    their edge as it is, instead of moving their paving to its own. A loop is an error."""
    left = sorted(names)
    out = []
    while left:
        ready = [n for n in left if all(a in out or a not in left for a in after.get(n, []))]
        if not ready:
            raise SystemExit(f"build_after goes round in a loop: {left}")
        out.append(ready[0])
        left.remove(ready[0])
    return out


def take_fields(lay):
    """Put the height fields a plan names (`fields`: name -> points [x, y, z], court_steps.Field)
    in place of their names on the surfaces and buildings that use them."""
    for s in lay["surfaces"]:
        if "field" in s:
            s["field"] = lay["fields"][s["field"]]
    for b in lay["buildings"]:
        if b.get("style") == "court_steps":
            b["upper"], b["lower"] = lay["fields"][b["upper"]], lay["fields"][b["lower"]]
    court_steps.fit_openings(
        lay["surfaces"], [b for b in lay["buildings"] if b.get("style") == "court_steps"]
    )


def load(plan_dir):
    """Merge every *.json of one area folder (sorted by name) into one layout dict."""
    out = dict(
        footprint=None,
        free_edges=[],
        surfaces=[],
        curbs=[],
        markings=[],
        points=[],
        stands=[],
        fences=[],
        buildings=[],
        interiors=[],
        lifts=[],
        field_frame=None,
        adopt=[],  # adopt.json: objects taken from a main-model release (adopt.py)
        volumes=[],  # footprint.json supersede.volumes: what supersede.mjs takes out of other tiles
        # footprint.json: an area added next to reviewed ones asks that their paving keep the edge
        # samples its arrival took away (seam.held_samples)
        hold_neighbour_paving=False,
        # footprint.json: the area's objects go in tiles of their own (tile_group), so its export
        # writes no tile another area's objects are in
        own_tiles=False,
        # footprint.json: metres between the ground's inner points, where the usual 2 m are not
        # needed (ground.triangulate)
        grid=None,
        # footprint.json supersede.claim: the scripted areas whose published ground this area takes
        # over (claims)
        claim=[],
        # footprint.json supersede.closes_gap_to: the outlines of the neighbours with tiles of
        # their own that this area's cut and ground reach across the gap to (gaps.py)
        beside=[],
        # bridges, road heights, barriers and raised paint (network.py writes it; roadworks.py)
        roadworks=None,
        # the garage and truck doors of buildings with a builder of their own (doorways.py)
        ways_in=[],
        fields={},  # heights of paving on two levels (court_steps.py), by name
    )
    out["area"] = Path(plan_dir).name
    for f in sorted(Path(plan_dir).glob("*.json")):
        if f.name == "edge_heights.json":
            continue  # derived data, read by build.py
        plan = json.loads(Path(f).read_text())
        zone = plan.get("zone", f.stem)
        if plan.get("footprint"):
            out["footprint"] = geom.expand(plan["footprint"], True)
        if plan.get("hold_neighbour_paving"):
            out["hold_neighbour_paving"] = True
        if plan.get("own_tiles"):
            out["own_tiles"] = True
        if plan.get("grid"):
            out["grid"] = float(plan["grid"])
        for other in plan.get("supersede", {}).get("closes_gap_to", []):
            theirs = json.loads((Path(plan_dir).parent / other / "footprint.json").read_text())
            out["beside"].append(geom.expand(theirs["footprint"], True))
        for e in plan.get("free_edges", []):
            out["free_edges"].append(geom.expand(e["ring"], True))
        if plan.get("field_frame"):
            out["field_frame"] = plan["field_frame"]
        for s in plan.get("surfaces", []):
            if s.get("reference"):
                continue  # drawn for checking only: the thing itself is in another source model
            check_surface(s)
            out["surfaces"].append(
                dict(
                    s,
                    zone=zone,
                    ring=geom.expand(s["ring"], True),
                    holes=[geom.expand(h, True) for h in s.get("holes", [])],
                )
            )
        for s in plan.get("strips", []):
            check_surface(s)
            out["surfaces"].append(
                dict(s, zone=zone, ring=geom.ribbon(s["centre"], s["width"]), holes=[])
            )
        for c in plan.get("curbs", []):
            out["curbs"].append(
                dict(c, zone=zone, line=geom.expand(c["path"], c.get("closed", False)))
            )
        for m in plan.get("markings", []):
            out["markings"].extend(primitives(m))
        for lift in plan.get("lifts", []):
            out["lifts"].append(dict(lift, zone=zone, ring=geom.expand(lift["ring"], True)))
        for q in plan.get("points", []):
            check_point(q)
            out["points"].extend(dict(r, zone=zone) for r in planted(q))
        for f in plan.get("fences", []):
            check_fence(f)
        for q in plan.get("stands", []):
            if q.get("style") not in (None, "bowl", "planks"):
                raise ValueError(f"stand {q['name']!r}: no builder for style {q['style']!r}")
        for key in ("stands", "fences", "buildings"):
            out[key].extend(dict(p, zone=zone) for p in plan.get(key, []))
        # floors from plans and rough floors from footprints and levels (rough.py)
        out["interiors"].extend(dict(p, zone=zone) for p in rough.expand(plan))
        out["fields"].update(plan.get("fields", {}))
        out["ways_in"].extend(plan.get("ways_in", []))
        if plan.get("roadworks"):
            out["roadworks"] = plan["roadworks"]
        if plan.get("adopt"):
            out["adopt"].append(dict(plan["adopt"], zone=zone))
        out["volumes"].extend((plan.get("supersede") or {}).get("volumes", []))
        out["claim"].extend((plan.get("supersede") or {}).get("claim", []))
    take_fields(out)
    doorways.pave(out)
    if out["footprint"]:
        # an opening has the outline of the stair in it
        paved = [
            s
            for s in out["surfaces"]
            if LAYER[s["kind"]] >= LAYER["asphalt"] and not s.get("opening")
        ]
        rings = gaps.to_outline([s["ring"] for s in paved], out["footprint"])
        for s, ring in zip(paved, rings, strict=True):
            s["ring"] = ring
    for i, s in enumerate(out["surfaces"]):
        s["layer"] = (s.get("layer", LAYER[s["kind"]]), i)
        if geom.area(s["ring"]) < 0:
            s["ring"] = s["ring"][::-1]
    out["surfaces"].sort(key=lambda s: s["layer"])
    if out["field_frame"]:
        out["markings"].extend(football(out["field_frame"]))
    painted = painted_surfaces(out["surfaces"], out["markings"])
    for i, s in enumerate(out["surfaces"]):
        # sheet names carry the surface's number, not its name: the web exporter refuses images
        # whose
        # names contain words such as "mask" or "photo", and a surface name must not be able to trip
        # that
        s["sheets"] = (
            geom.sheets(f"{out['area']}_p{i:03d}", s["ring"], ppm=PPM[s["kind"]])
            if i in painted
            else None
        )
    for j, b in enumerate(out["buildings"]):
        if "markings" in b:
            roof_paint(b, f"{out['area']}_d{j:03d}")
    return out


def roof_paint(part, name):
    """Paint on a flat roof (the top level of a parking deck) or on a deck's ramp (a `shed` roof:
    one sloped plane): the part's `markings` as primitives in `paint`, and one sheet over the whole
    roof in `sheets`. The sheet is mapped straight down from the plan, like the ground's sheets.
    """
    roof = part.get("roof", "flat")
    ramp = roof == "shed" and part.get("style") == "deck"
    if (roof != "flat" and not ramp) or part.get("open"):
        raise ValueError(f"{part.get('name')}: markings need a flat roof or a deck's ramp")
    part["paint"] = [p for m in part["markings"] for p in primitives(m)]
    ring = geom.expand(part["ring"], True)
    part["sheets"] = geom.sheets(name, ring, max_len=1e9, ppm=PPM["asphalt"])


def sheet_uv(sheet, x, y):
    """Texture coordinates of model point (x, y) on a paint sheet (0..1 over the sheet)."""
    u, v = geom.frame((0.0, 0.0), sheet["angle"])[0](x, y)
    return (
        (u - sheet["u0"]) / (sheet["u1"] - sheet["u0"]),
        (v - sheet["v0"]) / (sheet["v1"] - sheet["v0"]),
    )


def primitives(m):
    """
    A marking as paint primitives: {"line": dense polyline, "width", "colour"}, {"ring": outline,
    "colour"} or {"text", "at", "right_angle", "height", "width", "colour", "box": outline}.
    """
    colour = m.get("colour", "white")
    if m["type"] == "area":
        return [dict(ring=geom.expand(m["ring"], True), colour=colour)]
    if m["type"] == "arrow":
        return [
            dict(ring=r, colour=colour)
            for r in marks.arrow(m["at"], m["angle"], m["shape"], m.get("length"))
        ]
    if m["type"] == "wheelchair":
        rings = marks.wheelchair(m["at"], m["angle"], m.get("height", 1.0))
        return [dict(ring=r, colour=colour) for r in rings]
    if m["type"] == "crosswalk":
        rings = marks.crosswalk(
            m["line"],
            m.get("width", 3.0),
            m.get("style", "continental"),
            m.get("bar", 0.6),
            m.get("spacing", 1.2),
        )
        return [dict(ring=r, colour=colour) for r in rings]
    if m["type"] == "text":
        h = m.get("height", 2.4)
        w = m.get("width") or marks.word_width(m["text"], h)
        box = marks.word_box(m["at"], m["angle"], h, w)
        right = m["angle"] - 90  # read by someone facing `angle`: left to right is 90 deg less
        return [
            dict(
                text=m["text"],
                at=tuple(m["at"]),
                right_angle=right,
                height=h,
                width=w,
                colour=colour,
                box=box,
            )
        ]
    if m["type"] == "stalls":
        return [dict(line=seg, width=m.get("width", 0.1), colour=colour) for seg in geom.stalls(m)]
    line = geom.expand(m["path"], m.get("closed", False))
    if m.get("closed"):
        line = line + line[:1]
    parts = geom.dashes(line, *m["dash"]) if m.get("dash") else [line]
    return [dict(line=p, width=m.get("width", 0.1), colour=colour) for p in parts]


POINT_KINDS = {
    "lamp", "light_pole", "sign", "gate", "flasher", "goalpost", "scoreboard", "bench",
    "bike_rack", "ticket_machine", "mini_high", "utility_pole", "pylon", "foul_pole",
    "soccer_goal", "tree", "mast", "clump", "cafe_table", "litter_bin", "boulder",
    # furniture.py
    "post_lamp", "bollard", "strap_bench", "blue_light", "flagpole", "table_chairs",
    "string_lights", "game_table",
    # details.py
    "equipment_box", "cover", "post_sign", "hall_sign", "planter", "hydrant", "vent_pipe",
    "street_lamp", "garden_chair", "shelter", "flood_pole", "lettering",
}  # fmt: skip
FLAGS = {"us", "nj", "msu", "seal"}
FENCE_KINDS = {
    "chain_link_black", "chain_link", "chain_link_galvanised", "netting_black", "hedge",
    "wall_padded", "wall_brick", "wall_concrete", "wall_stone", "rail_tubes", "rail_pickets",
    "rail_panels", "rail_beam", "chain",
}  # fmt: skip


def several(value):
    """A plan's value that may be one or a list of them, as a list."""
    return value if isinstance(value, list) else [value]


def planted(p):
    """The plants of a bed: a `clump` with a `ring` in place of an `at` stands for plants of one
    kind `spacing` metres apart that fill the ring, each a point of its own. They stand in rows like
    a gardener's, a little off them, and differ a little in height; of several `flower` colours each
    takes one. A plain point comes back as it is."""
    if p["kind"] != "clump" or "ring" not in p:
        return [p]
    ring, step, out = geom.expand(p["ring"], True), p["spacing"], []
    own = {k: v for k, v in p.items() if k not in ("ring", "spacing")}
    x0, y0, x1, y1 = geom.bounds(ring)
    for j in range(math.ceil((y1 - y0) / (0.866 * step)) + 1):
        for i in range(math.ceil((x1 - x0) / step) + 2):
            k = 1000 * j + i
            off = [0.16 * step * plants.noise(k, n) for n in (1, 2)]
            x, y = x0 + (i - 0.5 * (j % 2)) * step + off[0], y0 + 0.866 * j * step + off[1]
            if not geom.inside(ring, x, y) or geom.line_distance(ring, x, y, True) < 0.25 * step:
                continue
            q = dict(own, name=f"{p['name']} {len(out) + 1}", at=[round(x, 3), round(y, 3)])
            q["angle"] = round(180 + 180 * plants.noise(k, 3), 1)
            q["height"] = round(p.get("height", 0.6) * (1 + 0.1 * plants.noise(k, 4)), 3)
            if "flower" in p:
                colours = several(p["flower"])
                share = (plants.noise(k, 5) + 1) / 2
                q["flower"] = colours[int(share * len(colours)) % len(colours)]
            out.append(q)
    return out


def check_point(p):
    """A point of a kind no builder makes was skipped without a word (a station canopy was lost
    that way): refuse it when the plan is read."""
    if p.get("kind") not in POINT_KINDS:
        raise ValueError(f"point {p.get('name')!r}: unknown kind {p.get('kind')!r}")
    if p["kind"] == "clump" and "ring" in p and not p.get("spacing", 0) >= 0.15:
        raise ValueError(f"point {p.get('name')!r}: its spacing must be 0.15 m or more")
    if p["kind"] in ("clump", "planter"):
        if p.get("look", "green") not in plants.LOOKS:
            raise ValueError(f"point {p.get('name')!r}: unknown look {p['look']!r}")
        for key, names in (("colour", ()), ("flower", plants.FLOWERS)):
            for c in several(p[key]) if key in p else ():
                if plants.colour(c, names) is None:
                    raise ValueError(f"point {p.get('name')!r}: {key} {c!r} is no colour")
    if p["kind"] == "flagpole" and not set(p.get("flags", ())) <= FLAGS:
        raise ValueError(f"point {p.get('name')!r}: a flag is one of {sorted(FLAGS)}")
    for text, height in p.get("lines", ()):
        letters.pieces(text, height)
    if p["kind"] == "lettering":
        letters.pieces(p["text"], p["height"], p.get("places"))
    if p["kind"] == "string_lights":
        n = len(p.get("poles", ()))
        if any(len(w) != 2 or not all(0 <= i < n for i in w) for w in p.get("wires", ())):
            raise ValueError(f"point {p.get('name')!r}: each wire joins two of its {n} poles")


def check_fence(f):
    """A kind no builder knows would stand there as chain link: refuse it."""
    if f.get("kind", "chain_link_black") not in FENCE_KINDS:
        raise ValueError(f"fence {f.get('name')!r}: unknown kind {f['kind']!r}")


def check_surface(s):
    """Refuse what the builders cannot honour for water: a water surface is one level sheet with
    no paint; `level` (metres, NAVD88) must be a number, on water or paving (paving held at
    another model's level, such as an entrance landing the ground must come down to)."""
    name = s.get("name")
    if "level" in s:
        lv = s["level"]
        if s["kind"] not in ("water", "asphalt", "concrete", "brick"):
            raise ValueError(f"{name}: only water and paving take a level")
        if isinstance(lv, bool) or not isinstance(lv, int | float) or not math.isfinite(lv):
            raise ValueError(f"{name}: level must be a height in metres, not {lv!r}")
    if s["kind"] == "water" and s.get("paint"):
        raise ValueError(f"{name}: water takes no paint")
    if "colour" in s:
        if s["kind"] not in TONED:
            raise ValueError(f"{name}: {s['kind']} takes no colour of its own")
        if plants.colour(s["colour"]) is None:
            raise ValueError(f"{name}: colour {s['colour']!r} is not #rrggbb")
    if "bond" in s and s["bond"] not in BONDS.get(s["kind"], ()):
        raise ValueError(f"{name}: {s['kind']} is not laid in {s['bond']!r}")


# patterns of paving that need a word (viewer/pavers-math.js draws them); without one, running bond
BONDS = {
    "pavers": ("herringbone", "octagon"),
    "brick_pavers": ("herringbone",),
    "concrete_worn": ("aggregate",),  # a finish: the small stones show
}

# kinds that show the colour of their plan. The viewer gives lawns and water theirs by place, and
# asphalt and turf carry the tone of the paint sheets
TONED = {
    "concrete", "concrete_worn", "brick", "pavers", "brick_pavers", "flagstone",
    "gravel", "river_stone", "mulch",
}  # fmt: skip


def tone(s):
    """The last words of a surface's material name: its `bond` (the viewer draws the pavers by it)
    and the digits of its own `colour`; "base" with neither."""
    words = [s["bond"]] if "bond" in s else []
    if "colour" in s:
        words.append(s["colour"].lstrip("#").lower())
    return "_".join(words) or "base"


FEW = 16  # faces: a tile's corner cut off by the grid; it stays with the tile beside it


def join_few(cells):
    """`cells` ({(i, j): set of faces}) with every cell of fewer than FEW faces added to the
    largest cell beside it, so a strip a few metres past a grid line makes no tile of its own
    (an export of a list of tiles would leave it out, and with it a hole in the ground)."""
    out = {k: set(v) for k, v in cells.items()}
    for key in sorted(cells, key=lambda k: (len(cells[k]), k)):
        if len(out[key]) >= FEW:
            continue
        beside = [
            (key[0] + a, key[1] + b)
            for a in (-1, 0, 1)
            for b in (-1, 0, 1)
            if (a or b) and len(out.get((key[0] + a, key[1] + b), ())) >= FEW
        ]
        if beside:
            out[max(beside, key=lambda k: (len(out[k]), k))] |= out.pop(key)
    return out


def road_paving(lay):
    """The paving the roads of an area's `roadworks` make: network.py gives it no painted sheet,
    only the patches cut into it for its crosswalks."""
    return [
        s
        for s in lay["surfaces"]
        if s["kind"] == "asphalt" and s.get("road") and (s.get("paint") is False or s.get("patch"))
    ]


def paintable(surface):
    """Can this surface carry paint? Asphalt, turf and gravel always; natural grass only when the
    plan says so (`"paint": true`: a mown ball field with chalk lines), because painted grass is
    shown as an even, untinted turf and an ordinary lawn must not turn into that by accident.
    """
    if surface.get("paint") is False:  # its paint is raised strips (roadworks.py)
        return False
    return surface["kind"] in PAINTABLE or (
        surface["kind"] == "lawn" and bool(surface.get("paint"))
    )


def painted_surfaces(surfaces, markings):
    """Indices of the surfaces that carry paint: the top surface under a point of some marking.

    Surfaces are sorted by layer, so the last one that contains a point is the one you see there. A
    ring
    walk around a field contains the whole field, but the turf lies over it: the walk gets no sheet.
    Football lines belong to turf only. Only asphalt and turf take paint.
    """
    boxes = [geom.bounds(s["ring"]) for s in surfaces]
    out = set()
    for m in markings:
        pts = m.get("line") or m.get("ring") or m["box"]
        if len(pts) == 2:  # a long straight line: test along it, not only its ends
            pts = [(p[0], p[1]) for p in geom.resample(pts, 3.0)]
        for x, y in pts:
            for i in range(len(surfaces) - 1, -1, -1):
                b, s = boxes[i], surfaces[i]
                if b[0] <= x <= b[2] and b[1] <= y <= b[3] and geom.inside(s["ring"], x, y):
                    if not any(geom.inside(h, x, y) for h in s["holes"]):
                        if paintable(s) and (s["kind"] == "turf" or not m.get("field")):
                            out.add(i)
                        break
    return out


def football(ff):
    """Paint for an American football field, generated from the field frame, never traced.

    Rule-book geometry (NCAA): 120 yd x 53 1/3 yd to the outside of the 4 in boundary lines, a line
    every
    5 yd, hash marks 60 ft in from each sideline and short ticks at the sidelines every yard.
    Numerals and
    lettering are drawn by paint.py, which also draws what the 2025 photographs show (team area
    bands,
    end lettering); those are flagged UNVERIFIED there.
    """
    to_model = geom.frame(ff["centre"], ff["angle"])[1]
    w, half_l, half_w, out = 4 * 0.0254, 60 * YD, 80 * 0.3048, []

    def line(u0, v0, u1, v1, width=w, colour="white"):
        out.append(
            dict(line=[to_model(u0, v0), to_model(u1, v1)], width=width, colour=colour, field=True)
        )

    for side in (-1, 1):  # sidelines and end lines, centred half a line width inside the outer edge
        line(-half_l, side * (half_w - w / 2), half_l, side * (half_w - w / 2))
        line(side * (half_l - w / 2), -half_w, side * (half_l - w / 2), half_w)
    for i in range(-10, 11):  # goal lines and every 5 yd between them
        line(i * 5 * YD, -half_w, i * 5 * YD, half_w)
    hash_v = half_w - 60 * 0.3048
    for yard in range(-49, 50):
        if yard % 5 == 0:
            continue
        u = yard * YD
        for side in (-1, 1):
            line(u, side * hash_v, u, side * (hash_v + 2 * 0.3048))  # inbound hash marks, 2 ft long
            line(u, side * (half_w - w - 2 * 0.3048), u, side * (half_w - w))  # sideline ticks
    for side in (-1, 1):  # extra point marks at the 3 yd lines
        line(side * 47 * YD, -1 * 0.3048, side * 47 * YD, 1 * 0.3048)
    return out


def meets_neighbour(lay, x, y):
    """Does an edge sample at (x, y) count? Not inside a `free_edges` ring: there the footprint
    runs under another model's building, the ground "beside" it is hidden inside that building,
    and the edge follows this area's own grade (footprint.json gives the ring and the reason).
    """
    return not any(geom.inside(r, x, y) for r in lay["free_edges"])
