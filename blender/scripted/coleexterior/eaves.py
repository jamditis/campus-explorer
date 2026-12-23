"""What hangs under the edge of the tiled roofs all round Cole Hall: the gutter, the dark strip
behind it, the narrow white soffit, the scrolled brackets and the downspouts. Pure.

The path along the edge of the roof is that of the eastern half; the western half is its mirror.
Profiles are measured from that path, positive outward; the soffit's from its own edge, which keeps
one distance from the walls where the path does not.
"""

from facade import blocks, lowroof
from facade.lines import Line

from . import innerwalls, roofs


def path(e):
    """The edge of the roof (or of the soffit) in plan, with the outside on the right."""
    return [(roofs.MIDDLE + a, u) for a, u in e["path"]]


def both(faces):
    """Faces of the eastern half and their mirror images in the western one."""
    return [*faces, *turned(faces)]


def turned(faces):
    m = 2 * roofs.MIDDLE
    return [[(m - s, u, z) for s, u, z in reversed(ring)] for ring in faces]


def places(plan, west=False):
    """Where the brackets stand on the eastern half: [(line, a), ...]. Under the scallops of the
    bar and the legs they stand in the hollows and past the ends (`arms`: how far past the first
    and the last window, null for none); the others stand where the plan's `rows` put them. With
    `west` those of the western half, turned round, as in `pipes`."""
    spots = []
    for p in plan["walls"]:
        if "groups" not in p:
            continue
        side = innerwalls.Side(p, True)
        for g in p["groups"]:
            at, (first, last) = side.all(g["at"]), g.get("arms", [g["brow"]["end"]] * 2)
            feet = [(a + b) / 2 for a, b in zip(at, at[1:], strict=False)]
            feet += [at[0] - first] if first is not None else []
            feet += [at[-1] + last] if last is not None else []
            spots += [(side.line, a) for a in feet]
    for r in plan["eaves"]["rows"]:
        (a, u), more = r["start"], r.get("west", 0.0) if west else 0.0
        line = Line((roofs.MIDDLE + a + more, u), r["way"])
        spots += [(line, x) for x in r["at"]]
    return spots


def pipes(plan, west=False):
    """The downspouts of the eastern half: out of the gutter's bottom, back to the wall under the
    soffit, down it, and into the wider pipe over the base. With `west` those of the western
    half, turned round: where its wall is not the mirror image, `west` in the plan is how much
    further out it stands. One with a `jog` steps aside, past the eave of a porch, and ends on
    the low block's roof."""
    e, made, straps = plan["eaves"], [], []
    p, side = e["pipe"], "west" if west else "east"
    for r in p["at"]:
        if r.get("only", side) != side:
            continue
        (a, u), more = r["start"], r.get("west", 0.0) if west else 0.0
        line = Line((roofs.MIDDLE + a + more, u), r["way"])
        o, base, out = p["off"], p["off"] + p["base"], r["lip"] - more - p["inside"]
        x = r.get("aside", 0.0)
        shape = [(x, out, p["top"]), (x, out, p["bend"][0]), (0, o, r.get("elbow", p["bend"][1]))]
        if "jog" in r:
            x, (z1, z0) = r["jog"]
            shape += [(0, o, z1), (x, o, z0), (x, o, r["foot"])]
        else:
            shape.append((0, o, p["shoe"]["z"] - 0.08))
            made += _shoe(line, p, r["foot"])
        points = [(*line.at(x, -d), z) for x, d, z in shape]
        made += lowroof.square_pipe(points, p["wide"], line.w)
        w = p["wide"] / 2 + 0.03
        for z in (z for z in p["straps"] if z > r["foot"]):
            d = base if z < p["shoe"]["z"] else o
            ring = [
                (o - 0.09, z),
                (d + w - 0.01, z),
                (d + w - 0.01, z + 0.05),
                (o - 0.09, z + 0.05),
            ]
            straps += lowroof.bracket(line, 0.0, 2 * w, ring)
    return made, straps


def _shoe(line, p, foot):
    """The wider box over the base into which a downspout runs just above the plinth band."""
    v, wide = p["shoe"], p["wide"] + p["shoe"]["more"]
    z, mid = v["z"], p["off"] + p["base"]
    near, far, back = mid - wide / 2, mid + wide / 2, p["off"] - 0.06
    ring = [(near, foot), (far, foot), (far, z - 0.03), (far - 0.03, z), (back, z)]
    return lowroof.bracket(line, 0.0, wide, [*ring, (back, z - 0.09), (near, z - 0.20)])


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    e, points = plan["eaves"], path(plan["eaves"])
    band = {name: blocks.strip(points, e[name]) for name in ("gutter", "fascia", "drip")}
    soffit = blocks.strip(path(e["soffit"]), e["soffit"]["ring"])
    b = e["bracket"]
    arms, wests = (
        [f for p in places(plan, west) for f in lowroof.bracket(*p, b["wide"], b["ring"])]
        for west in (False, True)
    )
    east, west = ([*down, *straps] for down, straps in (pipes(plan), pipes(plan, True)))
    trough = [
        ("gutter", band["gutter"]),
        ("clay", band["drip"]),
        ("shade", band["fascia"]),
    ]
    return [
        ("_gutters", [(key, both(faces)) for key, faces in trough], []),
        ("_soffits", [("wall", both(soffit))], []),
        ("_brackets", [("wood", [*arms, *turned(wests)])], []),
        ("_downspouts", [("gutter", [*east, *turned(west)])], []),
    ]
