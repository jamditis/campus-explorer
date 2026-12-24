"""Freeman Hall's four doors with the glass and panels round them, and what is screwed to the west
front near the ground. The steps, landings and rails before them belong to the ground (quads). Pure:
a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that looks out.
"""

from facade import blocks, lowroof
from facade.carved import Side, shell

from .machines import gathered

WEST = Side(0.0, 0)
LAP = 0.05  # m: how far a part runs into the wall round it


def frontage(v, wall=WEST):
    """Glass, panels and doors in one plane: a solid with bars, and in it rows of panes, each
    ([a0, a1], [z0, z1], what); `what` is a material key or the name of a leaf's kind."""
    (a0, a1), (z0, z1), face, back = v["wall"], v["z"], v["face"], v["back"]
    lap = v.get("lap", [LAP, LAP, 0.0, LAP])
    whole = (a0 - lap[0], a1 + lap[1]), (z0 - lap[2], z1 + lap[3])
    out = [wall.box(whole[0], (face, back), whole[1], v["key"])]
    for a, z, what in v["panes"]:
        out.append(wall.box(a, (face, face + 0.04), z, None))
        out.append(wall.box(a, (face + 0.04, back - 0.02), z, what))
    for a, z in v.get("bars", ()):
        out.append(wall.box(a, (face - v["proud"], back - 0.02), z, v["key"]))
    for leaf in v.get("leaves", ()):
        out += leaves(leaf, face, wall)
    if "sill" in v:
        out.append(wall.box(whole[0], (v["sill"][0], back), (z0 - lap[2], v["sill"][1]), "sill"))
    return out


def leaves(v, face, wall=WEST):
    """One leaf of a door: its panes sit in a frame of the leaf's own metal, a dark gap round it."""
    a, z, key, gap = v["a"], v["z"], v["key"], 0.012
    f = face + v.get("in", 0.03)
    grown = (a[0] - gap, a[1] + gap), (z[0], z[1] + gap)
    out = [wall.box(grown[0], (face - 0.01, f + 0.03), grown[1], None)]
    out.append(wall.box(grown[0], (f + 0.03, f + 0.05), grown[1], "dark"))
    out.append(wall.box(a, (f, f + 0.05), z, key))
    for x, h in v.get("panes", ()):
        out.append(wall.box(x, (f, f + 0.015), h, None))
        out.append(wall.box(x, (f + 0.015, f + 0.05), h, "glass"))
    if "plate" in v:
        x, h = v["plate"]
        out.append(wall.box(x, (f - 0.012, f), h, "silver"))
    return out


def pull(v, wall=WEST):
    """A door pull: a bar on two feet."""
    a, z0, z1, d = v["a"], *v["z"], v["d"]
    made = shell([
        wall.box((a - 0.012, a + 0.012), (d - 0.06, d - 0.035), (z0, z1), "silver"),
        *(wall.box((a - 0.012, a + 0.012), (d - 0.035, d + 0.005), z, "silver")
          for z in ((z0, z0 + 0.03), (z1 - 0.03, z1))),
    ])  # fmt: skip
    return made["silver"]


def lamp(v):
    """A flood lamp: a case with its glass underneath, on the brick."""
    (a0, a1), (z0, z1), o = v["a"], v["z"], v["out"]
    rim = 0.03
    boxes = [
        WEST.box((a0, a1), (-o, LAP), (z0, z1), v["key"]),
        WEST.box((a0 + rim, a1 - rim), (rim - o, -rim), (z0, z0 + 0.02), None),
        WEST.box((a0 + rim, a1 - rim), (rim - o, -rim), (z0 + 0.02, z0 + 0.04), "lamp_glass"),
    ]
    return shell(boxes)


def pipes(v):
    """A pipe on the wall with a clip at every `clips`: thin ones have four sides."""
    skin, ends = lowroof.pipe([(a, -v["off"], z) for a, z in v["at"]], v["radius"], v["sides"])
    out = {("round " if v["sides"] > 4 else "") + v["key"]: list(skin)}
    out.setdefault(v["key"], []).extend(ends)
    r = v["radius"] + 0.015
    for a, z in v.get("clips", ()):
        out[v["key"]] += blocks.box((a - r, a + r), (-v["off"] - r, 0.02), (z - 0.03, z + 0.03))
    return out


def disc(key, a, z, r, out):
    """A round plate or knob on the brick."""
    skin, ends = lowroof.pipe([(a, r / 2, z), (a, -out, z)], r, 12)
    return {"round " + key: skin, key: ends}


def grille(v):
    """A grey grille with dark upright slots; `d` is how deep in the wall its face lies."""
    (a0, a1), z, d, n = v["a"], v["z"], v["d"], v["slots"]
    boxes, step = [WEST.box((a0, a1), (d, d + LAP), z, "steel")], (a1 - a0 - 0.04) / n
    for k in range(n):
        slot = a0 + 0.02 + (k + 0.2) * step, a0 + 0.02 + (k + 0.8) * step
        high = z[0] + 0.03, z[1] - 0.03
        boxes.append(WEST.box(slot, (d, d + 0.01), high, None))
        boxes.append(WEST.box(slot, (d + 0.01, d + LAP), high, "dark"))
    return shell(boxes)


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    fronts = {}
    for v in plan["fronts"]:
        held = fronts.setdefault(v["label"], [])
        held += [shell(frontage(v))] + [{"silver": pull(p)} for p in v.get("pulls", ())]
    # what stands out less than nothing sits on the wall under a strip, which stands back
    small = [{key: blocks.box(a, (-o, LAP - min(o, 0)), z)} for key, a, o, z in plan["boxes"]]
    small += [disc(*v) for v in plan["discs"]] + [grille(v) for v in plan["grilles"]]
    small.append(shell([WEST.box(a, (-o, LAP), z, key) for key, a, o, z in plan["flood"]]))
    small += [lamp(v) for v in plan["lamps"]] + [pipes(v) for v in plan["pipes"]]
    fronts["_wall_fittings"] = small
    return [(label, gathered(made), []) for label, made in fronts.items()]
