"""The north and south ends of the west wing, each the same on both sides of its middle.

`x` is the hall's u on both ends, so the north end's pieces are turned when they become its skin.
"""

from coleexterior.wingwall import layers
from facade import corners
from facade.patchwork import Piece, box

from .panes import SASH, columns, rows
from .walls import foot, group, line, sill, slab


def _halves(a, post):
    """The two lights beside a post in the middle of a window."""
    c, half = (a[0] + a[1]) / 2, post / 2 - SASH["stile"]
    return columns(a, SASH["edge"], [(c - half, c + half)])


def upper(plan):
    """An end from the brown band to the roof: four windows in the stucco, the group of four large
    ones in the brick and two brown squares on either side of it."""
    (x0, x1), t, g, q = plan["u"], plan["top_windows"], plan["group"], plan["squares"]
    e, joint = SASH["edge"], plan["stucco_joint"]
    out, holes, sills = [], [], []
    for c in t["centres"]:
        a = c - t["half"], c + t["half"]
        stack = [("sash", t["bottom"] + e, t["head"] - e, t["meeting"], False)]
        out += rows(a, (t["bottom"], t["head"]), t["back"], _halves(a, t["post"]), stack)
        out.append(sill(*a, t["sill"]))
        holes.append((*a, t["bottom"], t["head"]))
        sills.append((*a, *t["sill"]))
    out += layers((x0, x1), (joint, plan["top"]), holes, 0.0, "stucco")
    out += layers((x0, x1), (plan["stucco"], joint), holes, 0.0, "low_stucco")
    out += layers((x0, x1), tuple(plan["large_blocks"]), sills, 0.0, "large")
    half = q["wide"] / 2
    squares = [(u - half, u + half, z - half, z + half) for u in q["u"] for z in q["z"]]
    out += [Piece(box(*s), 0.0, "brown") for s in squares]
    whole = (*g["u"], g["second"]["sill"][0], g["third"]["head"])
    span = plan["band"][1], plan["large_blocks"][0]
    return [*out, *group(g), *layers((x0, x1), span, [whole, *squares], 0.0, "brick")]


def ground(plan, end, x0=0.0):
    """The ground floor of an end from `x0` on: brown band and piers round a wide window in three
    parts over buff brick, and a panel of buff brick on either side."""
    g, p, feet = plan["ground"], plan["panels"], end["foot"]
    a, x1, sills = g["u"], plan["u"][1], g["sill"]
    low, d = foot(feet, x0, x1), g["back"]
    bottoms = end["panel_bottoms"]
    holes = [(*a, low, g["head"])]
    out = []
    for u, bottom in zip(p["u"], bottoms, strict=True):
        z = max(bottom, low)
        holes.append((*u, z, p["head"]))
        out.append(Piece(box(max(u[0], x0), u[1], z, p["head"]), p["back"], "buff"))
    out += layers((x0, x1), (low, plan["band"][1]), holes, 0.0, "brown")
    e = SASH["edge"]
    wide = columns(a, e, g["mullions"])
    stack = [
        ("sash", sills[1] + e, g["panel"][0] - SASH["rail"], g["meeting"], True),
        ("panel", *g["panel"], None, False),
    ]
    out += rows(a, (sills[1], g["head"]), d, wide, stack, g["mullions"])
    out.append(sill(*a, sills))
    door = end.get("door")
    holes = [(*door["u"], door["floor"], door["head"])] if door else []
    out += layers(a, (low, sills[0]), holes, g["buff"], "buff")
    return out + (_door(door) if door else [])


def _door(door):
    """A steel door in its frame."""
    a, z, f, d = door["u"], (door["floor"], door["head"]), door["frame"], door["back"]
    leaf = (a[0] + f, a[1] - f, z[0] + 0.015, z[1] - f)
    return [*layers(a, z, [leaf], d, "door"), Piece(box(*leaf), d + 0.03, "door")]


def _handle(wall, door):
    """What one takes hold of, on the side away from the hinges."""
    a, d = door["u"][0] + door["frame"] + 0.08, door["back"] + 0.03
    z = door["floor"] + 1.0
    return corners.strip(wall, a, a + 0.12, [(-d - 0.005, z), (0.05 - d, z), (0.05 - d, z + 0.03),
                                             (-d - 0.005, z + 0.03)])  # fmt: skip


def areaway(plan):
    """The south wall where the ground drops away at its west corner: louvres and a shutter."""
    w, end = plan["areaway"], plan["south"]
    x, z = (0.0, w["u"]), (end["foot"][0][1], end["panel_bottoms"][0])
    lou, shut = w["louvres"], w["shutter"]
    holes = [(*lou["u"], *lou["z"]), (*shut["u"], *shut["z"])]
    return [
        *layers(x, z, holes, 0.0, "brown"),
        Piece(box(*holes[0]), lou["back"], "grid"),
        Piece(box(*holes[1]), shut["back"], "pale_door"),
    ]


def _blades(wall, lou):
    """The slanted blades of the louvres and the posts between their fields."""
    (a0, a1), (z0, z1), d, out = lou["u"], lou["z"], lou["back"], []
    n = round((z1 - z0) / lou["pitch"])
    for i in range(n):
        z = z0 + (i + 0.15) * (z1 - z0) / n
        ring = [(-d - 0.005, z + 0.07), (-0.03, z), (-0.03, z + 0.015), (-d - 0.005, z + 0.085)]
        out += corners.strip(wall, a0 - 0.005, a1 + 0.005, ring)
    for k in range(1, lou["fields"]):
        a = a0 + k * (a1 - a0) / lou["fields"]
        ring = [
            (-d - 0.005, z0 - 0.005),
            (-0.01, z0 - 0.005),
            (-0.01, z1 + 0.005),
            (-d - 0.005, z1 + 0.005),
        ]
        out += corners.strip(wall, a - 0.03, a + 0.03, ring)
    return out


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...] in the hall's own frame (s, u, z)."""
    south, north, w = line("south"), line("north"), plan["areaway"]
    whole = plan["south"]
    low = ground(plan, whole)
    # what the areaway's wall takes over: everything of the ground floor below the louvres' head
    cut = w["u"], whole["panel_bottoms"][0]
    low = [p for piece in low for p in _without(piece, *cut)]
    door = _handle(south, whole["door"])
    return [
        ("_south", [*slab(south, upper(plan) + low), ("grid", door)], []),
        ("_south_areaway_UNVERIFIED",
         [*slab(south, areaway(plan)), ("frame", _blades(south, w["louvres"]))], []),
        ("_north", slab(north, upper(plan), True), []),
        ("_north_ground_UNVERIFIED", slab(north, ground(plan, plan["north"]), True), []),
    ]  # fmt: skip


def _without(piece, x, z):
    """A rectangular piece less what of it lies left of `x` and below `z`."""
    xs, zs = ([p[k] for p in piece.ring] for k in (0, 1))
    a, h = (min(xs), max(xs)), (min(zs), max(zs))
    if a[0] >= x or h[0] >= z:
        return [piece]
    hole = (a[0], min(a[1], x), h[0], min(h[1], z))
    return layers(a, h, [hole], piece.d, piece.what)
