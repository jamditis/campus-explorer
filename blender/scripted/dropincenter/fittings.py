"""What hangs on the Drop-In Center's walls: its name in gold letters, two electric boxes with their
pipes, the floodlight under the eave, a lamp at the north chimney.

Pure; a part is (label, [(material key, faces), ...], rods).
"""

from facade import blocks
from facade.lines import Line

from . import letters

FRONT = Line((0.0, 0.0), 0)


def parts(plan):
    off = tuple(plan["off"])
    out = {
        "gold": [
            f for v in plan["letters"] for f in letters.word(FRONT, v["text"], v["at"], v["z"], off)
        ]
    }
    m = plan["meters"]
    (a0, a1), (z0, z1), g = m["at"], m["z"], 0.004
    box = [
        blocks.box((a0, m["split"] - g), (-m["out"], 0.02), (z0, z1)),
        blocks.box((m["split"] + g, a1), (-m["out"], 0.02), (z0, z1)),
        blocks.box((a0 + 0.02, a1 - 0.02), (0.02 - m["out"], 0.04), (z0 + 0.02, z1 - 0.02)),
    ]
    for c in plan["conduits"]:
        box.append(
            blocks.box(
                (c["at"] - c["wide"] / 2, c["at"] + c["wide"] / 2), (-c["out"], 0.02), c["z"]
            )
        )
    f = plan["flood"]
    dark = blocks.box(f["at"], f["u"], f["z"])
    (a, z), (b, y) = f["arm"], f["box"]
    box.append(blocks.box((b - 0.05, b + 0.05), (-0.2, -0.1), (y, y + 0.08)))
    lens = [
        (f["at"][0] + 0.03, f["at"][1] - 0.03),
        (f["u"][0] - 0.012, f["u"][0] + 0.01),
        (f["z"][0] + 0.03, f["z"][1] - 0.03),
    ]
    out |= {"steel": [r for b_ in box for r in b_], "dark": dark, "lens": blocks.box(*lens)}
    p, l_ = m["radius"], plan["lamp"]
    rods = [("steel", p, (c, -0.12, 138.45), (c, -0.12, z0 + 0.02)) for c in m["pipes"]]
    rods += [
        ("dark", 0.02, (a, -0.2, f["z"][1] - 0.02), (a, -0.2, z)),
        ("steel", 0.008, (b, -0.15, y + 0.02), (a, -0.18, f["z"][1] - 0.01)),
    ]
    head, neck, foot = ((s, l_["u"], z) for s, z in (l_["top"], l_["hood"], l_["foot"]))
    rods += [  # the lamp hangs down, its hood over it
        ("steel", l_["radius"], neck, foot),
        ("dark", l_["radius"] + 0.012, head, neck),
        ("dark", 0.015, head, (-0.12, l_["u"], head[2])),
    ]
    return [("", list(out.items()), rods)]
