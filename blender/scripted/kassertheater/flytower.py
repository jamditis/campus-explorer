"""The theatre's fly tower with its white coping and the smoke vents on its roof, and the low part
on its west side. Pure: a part is a list of (material key, faces); a face is a ring of (s, u, z)
that looks out.
"""

from facade import blocks
from facade.relief import merged

from . import hall


def walls(f):
    """The fly tower and the low part, each a closed shell."""
    low = f["low"]
    tall = blocks.shell(f["ring"], *f["z"], roof=f["roof"], inset=0.45)
    return list(merged(tall, blocks.shell(low["ring"], *low["z"])).items())


def edges(f):
    """The coping round the tower's top, level outside and falling inward; on the low part a band
    along the south edge, which runs on past the tower's corner, and a sheet along the west edge."""
    c, low = f["coping"], f["low"]
    e, w, ((s0, u0), _, (_, u1), _) = low["edge"], low["west_edge"], low["ring"]
    (foot, top), back = c["z"], -c["wide"]
    lip = -(f["ring"][1][1] - c["ring"][1][1]) - 0.05
    ring = [(back, f["roof"] - 0.05), (lip, f["roof"] - 0.05), (lip, foot), (0.0, foot)]
    coping = blocks.loop(c["ring"], [*ring, (0.0, top), (back, c["inside"])])
    (z0, z1), out = e["z"], e["out"]
    band = blocks.box(e["s"], (u0 - out, u0 + 0.03), (z0, z1))
    (z0, z1), top = w["z"], low["z"][1]
    ring = [(-0.03, z0), (w["out"], z0), (w["out"], z1), (-w["wide"], z1), (-w["wide"], top - 0.03)]
    sheet = blocks.strip([(s0, u1 + 0.02), (s0, u0 + 0.05)], [*ring, (-0.03, top - 0.03)])
    return [("wall", coping), ("maroon", band), ("sill", sheet)]


def flashings(f, h):
    """The metal over the joint with the hall's tiles: a sheet on the tower's south side and a
    band along its east side, over the ridge."""
    g, (_, south), (east, _) = f["flashing"], f["ring"][0], f["ring"][1]
    ring = [(-0.03, g["low"] - 0.1), (g["lip"], g["low"] - 0.1), (g["lip"], g["low"])]
    ring += [(0.03, g["high"]), (-0.03, g["high"])]
    sheet = blocks.strip([(s, south) for s in g["south"]], ring)
    band = []
    for u in (south - g["lip"] - 0.015, hall.ridge(h), f["ring"][2][1] + 0.05):
        z, a, b = hall.slope(h, u), east - 0.03, east + g["east"]
        band.append(
            [(a, u, z - 0.05), (b, u, z - 0.05), (b, u, z + g["tall"]), (a, u, z + g["tall"])]
        )
    sides = [
        [p[k], p[k - 1], q[k - 1], q[k]]
        for p, q in zip(band, band[1:], strict=False)
        for k in range(4)
    ]
    return [("zinc", [*sheet, *sides, band[0], band[-1][::-1]])]


def roof(f):
    """Two rows of low smoke vents with clay-coloured lids, a box near the corner, a pipe."""
    v, base, lids, sides = f["vents"], f["roof"] - 0.05, [], []
    for u0, u1 in v["rows"]:
        for s0, s1, top in v["s"]:
            lids += blocks.box((s0, s1), (u0, u1), (top - 0.14, top))
            sides += blocks.box((s0 + 0.08, s1 - 0.08), (u0 + 0.08, u1 - 0.08), (base, top - 0.1))
    s, u, top = f["box"]
    lids += blocks.box(s, u, (base, top))
    at, r, top = f["pipe"]
    skin, ends = blocks.turned(at, [(r, base), (r, top)], 10)
    return [("clay", lids), ("bronze", sides), ("round zinc", skin), ("zinc", ends)]
