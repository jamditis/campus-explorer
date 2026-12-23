"""The glass link between the middle block and the gymnasium: dark red panels, tall panes and three
doors. Pure; `parts` as in front.py, the numbers are in link.json."""

from facade import blocks
from facade.masonry import block
from facade.mass import Mass


def parts(p):
    b, g, f, d = p["block"], p["g"], p["front"], p["door_walls"]
    m = Mass(b["s"], b["u"], b["z"])
    m.window("east", f["s"], f["z"], g, f["posts"], f["rails"])
    levels = [f["z"][0] + 0.02, *f["rails"], f["z"][1] - 0.02]
    ends = [f["s"][0] + 0.02, *f["posts"], f["s"][1] - 0.02]
    half, back = g["bar"] / 2, g["back"] + 0.02
    for i in range(len(ends) - 1):
        for j in range(len(levels) - 1):
            if j in f["panel_rows"] or i == f["panel_column"]:
                a, z = (
                    (ends[i] + half, ends[i + 1] - half),
                    (levels[j] + half, levels[j + 1] - half),
                )
                m.patch("east", a, z, back, g["leaf"])
    for leaf in d["leaves"]:
        m.leaf("east", leaf, (f["z"][0] + 0.02, d["top"]), g, d["lights"])
    h, u = d["handle"], b["u"][0] + g["back"] + g["step"]
    rods = []
    for s, foot in zip(h["s"], h["foot"], strict=True):
        low, high = ((s, u - h["out"], z) for z in h["z"])
        rods.append(("alu", 0.013, low, high))
        rods += [("alu", 0.013, q, (foot, u + 0.01, q[2])) for q in (low, high)]
    v, z = d["hinges"], (f["z"][0] + 0.03, d["top"])
    strips = [
        face
        for s in v["s"]
        for face in block(
            m.line("east"), m.a("east", s - v["wide"] / 2, s + v["wide"] / 2), v["d"], z
        )
    ]
    c = p["coping"]
    edge = blocks.box(
        (b["s"][0] + 0.02, b["s"][1] - 0.02), (b["u"][0] - c["out"], b["u"][0] + 0.3), c["z"]
    )
    skin = m.faces("maroon", "membrane").items()
    return [("", [*skin, ("screen", edge), ("alu", strips)], rods)]
