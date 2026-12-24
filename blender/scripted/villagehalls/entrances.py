"""The flat canopies over the two entrances of a hall, the name over each and the lamps. The names
are drawn in the hall's own frame, for a mirrored hall has no mirrored letters. Pure."""

from facade import blocks, capitals, lowroof, masonry
from facade.lines import Line
from facade.relief import merged


def canopy(c, wall):
    """A dark flat canopy before the wall `wall` (its u), with the metal strip over it."""
    (s0, s1), (z0, z1) = c["at"], c["z"]
    out = -1 if c["u"][1] < c["u"][0] else 1
    near = wall - out * 0.05
    slab = blocks.box((s0, s1), sorted((near, c["u"][1])), (z0 + 0.05, z1))
    # a second, lower fascia stands back from the edge
    inner = blocks.box(
        (s0 + 0.04, s1 - 0.04), sorted((near + out * 0.02, c["u"][1] - out * 0.04)), (z0, z0 + 0.06)
    )
    strip = blocks.box((s0 + 0.12, s1 - 0.12), sorted((near, wall + out * 0.05)), c["flashing"])
    lid = blocks.box(
        (s0 + 0.05, s1 - 0.05),
        sorted((near + out * 0.02, c["u"][1] - out * 0.05)),
        (z1 - 0.02, z1 + 0.02),
    )
    return merged({"bronze": [*slab, *inner, *strip]}, {c.get("lid", "roof"): lid})


def spout(c, at, foot, n):
    """The downpipe of a canopy: from its edge at the wall straight down."""
    wall = c["u"][0]
    out = -1 if c["u"][1] < c["u"][0] else 1
    way = [(at, wall + out * 0.08, foot - 0.2), (at, wall + out * 0.08, c["z"][0] + 0.12)]
    return lowroof.square_pipe(way, n["pipe"] - 0.01, (1.0, 0.0))


def packs(line, places, z):
    """Wall lamps: a dark hood over a lens that shines down."""
    dark, lens = [], []
    for a in places:
        dark += masonry.block(line, (a - 0.19, a + 0.19), (-0.2, 0.03), (z[0] + 0.13, z[1]))
        lens += masonry.block(line, (a - 0.17, a + 0.17), (-0.17, 0.03), (z[0], z[0] + 0.13))
    return {"bronze": dark, "lamp_glass": lens}


def globes(line, places, z):
    """White globe lamps on short black arms at the wall."""
    made = {"bronze": [], "round lamp_globe": [], "lamp_globe": []}
    for a in places:
        s, u = line.at(a, -0.28)
        made["bronze"] += masonry.block(
            line, (a - 0.05, a + 0.05), (-0.05, 0.03), (z - 0.62, z - 0.22)
        )
        made["bronze"] += masonry.block(
            line, (a - 0.025, a + 0.025), (-0.3, -0.02), (z - 0.42, z - 0.37)
        )
        skin, caps = blocks.turned((s, u), [(0.05, z - 0.4), (0.09, z - 0.2)], 8)
        made["bronze"] += [*skin, *caps]
        round_ = [
            (0.09, z - 0.19),
            (0.17, z - 0.1),
            (0.2, z + 0.02),
            (0.17, z + 0.13),
            (0.09, z + 0.2),
        ]
        skin, caps = blocks.turned((s, u), round_, 12)
        made["round lamp_globe"] += skin
        made["lamp_globe"] += caps
    return made


def parts(n, plan):
    """The canopies and lamps in the shared frame: [(label, faces by material)]."""
    c, f = n["canopy"], n["front"]
    yard = canopy(c["yard"], c["yard"]["u"][0])
    yard["bronze"] += spout(c["yard"], plan["spouts"]["yard"], plan["floors"]["yard"], n)
    g = n["globes"]
    k = n["sides"][g["side"]]
    line = blocks.side(n["ring"], k)[0]
    yard = merged(yard, globes(line, [n["ring"][k][0] - s for s in g["at"]], g["z"]))
    front = canopy(c["front"], c["front"]["u"][0])
    front["bronze"] += spout(c["front"], plan["spouts"]["front"], plan["floors"]["bay2"], n)
    for side, places in f["packs"].items():
        line = Line((0.0, n["ring"][n["sides"][side]][1]), 0)
        front = merged(front, packs(line, places, f["pack_z"]))
    line = Line((0.0, c["front"]["u"][0]), 0)
    for key, (a0, a1, z0, z1, out) in f["boxes"]:
        front.setdefault(key, []).extend(masonry.block(line, (a0, a1), (-out, 0.03), (z0, z1)))
    return [("_yard_entrance", yard), ("_front_entrance", front)]


def name(n, plan, where):
    """The raised name over the entrance in the `front` or the `yard`, in the hall's own frame with
    s from its left corner."""
    sign, front = plan["names"][where], where == "front"
    u, s = n["canopy"][where]["u"][0], sign["at"]
    if plan["mirrored"]:
        s = [n["long"] - v for v in reversed(s)]
    line = Line((0.0, u), 0) if front else Line((0.0, u), 180)
    a = s if front else [-v for v in reversed(s)]
    z = (n["front"] if front else n["portal"])["letters"]["z"]
    return capitals.word(line, sign["text"], a, z, (0.005, 0.03))
