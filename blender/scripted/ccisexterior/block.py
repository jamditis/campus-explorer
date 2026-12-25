"""The white one-storey block at the west side of the Center for Computing and Information Science:
a room for machines whose sides slant back to the building, with a stone base, a band under a red
coping, and one steel door. Pure: a part is (label, [(material key, faces), ...], rods); a face is
a ring of (s, u, z) that looks out."""

from facade import blocks, masonry
from facade.lines import Line


def line(plan):
    """The west face as a wall: a runs south from s = 0."""
    return Line((0.0, plan["path"][2][1]), plan["way"])


def cut(plan, gap):
    """The path round the block in three pieces, each half the `gap` away from the west face's
    joints."""
    p, (south, north) = plan["path"], plan["door"]["s"]
    u, g = p[2][1], gap / 2
    return [*p[:3], (north + g, u)], [(north - g, u), (south + g, u)], [(south - g, u), *p[3:]]


def walls(plan):
    """The stucco: to the door's top with the doorway as a notch, over it whole. A thin groove runs
    up the west face over each jamb."""
    d, j, (z0, z1) = plan["door"], plan["joint"], plan["z"]
    left, _, right = cut(plan, 0)
    u, (south, north) = left[-1][1], d["s"]
    notch = [(north, u - d["deep"]), (south, u - d["deep"])]
    low = [*left, *notch, *right]
    north_joint, south_joint = (
        [
            (s + j["wide"] / 2, u),
            (s + j["wide"] / 2, u - j["deep"]),
            (s - j["wide"] / 2, u - j["deep"]),
            (s - j["wide"] / 2, u),
        ]
        for s in (north, south)
    )
    high = [*left[:-1], *north_joint, *south_joint, *right[1:]]
    return masonry.prism(low, z0, d["top"]), masonry.prism(high, d["top"], z1)


def door(plan):
    """(frame and southern leaf, northern leaf, rods) of the double door."""
    d, w, f = plan["door"], line(plan), plan["door"]["frame"]
    a0, a1 = sorted(-s for s in d["s"])
    z0, z1, deep, mid = d["sill"], d["top"], d["deep"], (a0 + a1) / 2
    frame = []
    for a, z in (
        ((a0, a0 + f), (z0, z1)),
        ((a1 - f, a1), (z0, z1)),
        ((a0 + f, a1 - f), (z1 - f, z1)),
    ):
        frame += masonry.block(w, a, (deep - 0.1, deep + 0.02), z)
    leaves = [
        masonry.block(w, a, (deep - d["leaf"], deep + 0.02), (z0 + 0.01, z1 - f - 0.006))
        for a in ((a0 + f + 0.004, mid - 0.003), (mid + 0.003, a1 - f - 0.004))
    ]
    x, z, face = mid + 0.09, d["lever"], deep - d["leaf"]
    rods = [
        ("steel", 0.011, (*w.at(x, face + 0.01), z), (*w.at(x, face - 0.055), z)),
        ("steel", 0.011, (*w.at(x - 0.011, face - 0.055), z), (*w.at(x + 0.12, face - 0.055), z)),
    ]
    plate = masonry.block(
        w, (x - 0.035, x + 0.035), (face - 0.017, face + 0.01), (z - 0.09, z + 0.09)
    )
    return frame, leaves[1], leaves[0], plate, rods


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    d, w, b = plan["door"], line(plan), plan["base"]
    a0, a1 = sorted(-s for s in d["s"])
    low, high = walls(plan)
    base = {}
    for k in ("foot", "stone", "cap"):  # their ends stand back from the doorway's sides
        left, right = cut(plan, 2 * b["back"][k])[0], cut(plan, 2 * b["back"][k])[2]
        base[k] = [f for p in (left, right) for f in blocks.strip(p, b[k])]
    sill = masonry.block(
        w, (a0 + 0.002, a1 - 0.002), (-0.02, d["deep"] + 0.02), (plan["z"][0], d["sill"])
    )
    band = [f for p in cut(plan, 0.012) for f in blocks.strip(p, plan["band"])]
    frame, leaf, other, plate, rods = door(plan)
    v = plan["alarm"]
    wide, deep, tall = v["size"]
    alarm = masonry.block(
        w,
        (-v["s"] - wide / 2, -v["s"] + wide / 2),
        (-deep, 0.02),
        (v["z"] - tall / 2, v["z"] + tall / 2),
    )
    flash = masonry.block(
        w,
        (-v["s"] - 0.045, -v["s"] + 0.045),
        (-deep - 0.02, -deep + 0.02),
        (v["z"], v["z"] + 0.045),
    )
    v = plan["lamp"]
    (o0, o1), half, (z0, z1) = v["out"], v["wide"] / 2, v["z"]
    lamp = masonry.block(w, (-v["s"] - half, -v["s"] + half), (-o1, -o0), (z0, z1))
    lens = masonry.block(
        w,
        (-v["s"] - half + 0.03, -v["s"] + half - 0.03),
        (-o1 + 0.03, -o0 - 0.03),
        (z0 - 0.015, z0 + 0.01),
    )
    return [
        (
            "",
            [
                ("wall", low + high + band),
                ("foot", base["foot"]),
                ("stone", base["stone"]),
                ("cap", base["cap"] + sill),
            ],
            [],
        ),
        ("_coping", [("red", blocks.strip(plan["path"], plan["coping"]))], []),
        (
            "_door_alarm_and_lamp",
            [
                ("white", frame + leaf + lamp + flash),
                ("steel", plate),
                ("alarm", alarm),
                ("lamp", lens),
            ],
            rods,
        ),
        ("_door_leaf_UNVERIFIED", [("white", other)], []),
    ]
