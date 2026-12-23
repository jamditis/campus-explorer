"""What stands out from the pavilions' walls: the moulded plinth round their feet and the flood
lights on bent pipes. Pure; `a` runs to the right along a wall as seen from outside. The numbers are
in fronts.json.
"""

from facade import blocks, lowroof
from facade.masonry import block
from facade.plates import bar


def plinth(p, wing, ends):
    """The moulding round a pavilion's north side and back along its flanks as far as the two u in
    `ends`, west and east."""
    (z0, z1), o = p["z"], p["out"]
    (s0, s1), u = wing["s"], wing["u"][1]
    path = [(s1, ends[1]), (s1, u), (s0, u), (s0, ends[0])]
    return blocks.strip(path, [
        (-0.05, z0), (0.45 * o, z0), (0.55 * o, z0 + 0.04), (0.9 * o, z0 + 0.09), (o, z0 + 0.11),
        (o, z0 + 0.19), (0.0, z1), (-0.05, z1),
    ])  # fmt: skip


def floodlight(line, a, p):
    """A flood light: a plate on the wall, a pipe that bends out and up from it, a collar, and the
    flat tilted head with its panes."""
    z, half, out, top = p["z"], p["plate"] / 2, p["out"], p["collar"]
    brown = block(line, (a - half, a + half), (-0.03, 0.02), (z - half, z + half))
    bend = [(0.0, z), (0.45 * out, z), (0.85 * out, z + 0.16), (out, top)]
    way = lowroof.rounded([(*line.at(a, -x), h) for x, h in bend], 0.12)
    skin, ends = lowroof.pipe(way, 0.035, 8)
    collar, lids = blocks.turned(
        line.at(a, -out), [(0.07, top - 0.05), (0.07, top + 0.08), (0.03, top + 0.08),
                           (0.03, top + 0.24)], 8,
    )  # fmt: skip
    (wide, tall), foot = p["head"], top + 0.2
    low, high = (out - 0.12, foot), (out + 0.24, foot + tall * 0.75)
    head = bar([(*line.at(a, -x), h) for x, h in (low, high)], wide, 0.05)
    near = [(out + x, foot + tall * h - 0.045) for x, h in ((0.05, 0.27), (0.23, 0.63))]
    pane = bar([(*line.at(a, -x), h) for x, h in near], wide - 0.1, 0.03)
    return [
        ("spout", brown + ends), ("round spout", skin), ("round black", collar), ("black", lids),
        ("unit", head), ("panel", pane),
    ]  # fmt: skip
