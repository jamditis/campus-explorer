"""What stands at the foot of Richardson Hall: the white beam with the hall's name, the pulls of the
red doors, the floor of the porch, the loading dock on the east side; and the end of the link to
Reid Hall, whose other end the webster area has.

Pure; a part is (label, [(material key, faces), ...], rods).
"""

from dropincenter import letters
from facade import blocks
from facade.carved import shell
from facade.lines import Line


def sign(plan):
    v = plan["sign"]
    (u0, u1), z = v["u"], v["z"]
    line = Line((0.0, u0), 0)
    a0, a1, m0, m1 = v["mark"]
    return {
        "white": blocks.box(v["at"], (u0, u1), z),
        "letter": [
            *letters.word(line, v["text"], v["letters"], v["tall"], v["off"]),
            *blocks.box((a0, a1), (u0 - 0.025, u0 + 0.02), (m0, m1)),
        ],
    }


def pulls(plan):
    """An upright bar on each leaf of the two pairs of doors, beside the line where they meet."""
    v, rods = plan["doors"], []
    (z0, z1), u = v["z"], v["u"] - v["bow"]
    h = v["hinges"]
    for mid in ((h[0] + h[1]) / 2, (h[2] + h[3]) / 2):
        for x in (mid - 0.1, mid + 0.1):
            rods.append(("steel", 0.012, (x, u, z0), (x, u, z1)))
            for z in (z0 + 0.03, z1 - 0.03):
                rods.append(("steel", 0.01, (x, u, z), (x, v["u"] + 0.01, z)))
    return rods


def porch(plan):
    v = plan["porch"]
    floor = blocks.box(v["s"], v["u"], (v["foot"], v["floor"]))
    u0, u1, u2 = v["bed_u"]
    soil = [f for s, top in v["beds"] for f in blocks.box(s, (u0, u2), (v["foot"], top))]
    soil += [f for s, top in v["ends"] for f in blocks.box(s, (u1, u2), (v["foot"], top))]
    return {"floor": floor, "soil": soil}


def dock(plan):
    v = plan["dock"]
    strip = v["strip"]
    return {
        "white": blocks.box(v["s"], v["u"], v["z"]),
        "letter": blocks.box(strip["s"], strip["u"], strip["z"]),  # the dark strip at its back
        "steel": [f for x in v["sheets"] for f in blocks.box(x["s"], x["u"], x["z"])],
    }


def link(plan):
    """Walls round a flat roof. The rim beside each stretch of the roof has its own height; a high
    one carries the white coping that Reid Hall's piece has."""
    v = plan["link"]
    (s0, s1), u, (z0, z1), c = v["s"], v["u"], v["z"], v["rim"]
    boxes = [(v["s"], u, (z0, z1), "brick")]
    for r in v["rims"]:
        cap = r["top"] - r["cap"]
        if cap > z1:
            boxes.append((v["s"], r["u"], (z1, cap), "brick"))
        boxes.append((v["s"], r["u"], (cap, r["top"]), "white"))
        boxes.append(((s0 + c, s1 - c), r["u"], (z1, r["top"]), None))
    return shell([*boxes, ((s0 + c, s1 - c), u, (z1 - 0.1, z1), "tar")])


def parts(plan):
    return [
        ("_entrance", list(sign(plan).items()), pulls(plan)),
        ("_porch_floor_UNVERIFIED", list(porch(plan).items()), []),
        ("_link_to_Reid_Hall_UNVERIFIED", list(link(plan).items()), []),
        ("_loading_dock", list(dock(plan).items()), []),
    ]
