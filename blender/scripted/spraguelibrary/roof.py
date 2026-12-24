"""What stands on the flat roofs: four long air units with a taller hood at one end, the ducts
between them, a hatch and vents. The ribbed metal box beside them is in north.py. South as in
south.py. Pure.
"""

import math

from facade.carved import shell


def unit(v, n):
    """One air unit on its curb, with grilles on the long sides and at the end without the hood."""
    (s0, s1), (b0, b1), (h0, h1) = v["s"], v["body"], v["hood"]
    foot, (z0, z1), (y0, y1) = n["foot"] - 0.1, n["body"], n["hood"]
    e, low, high = 0.1, min(b0, h0), max(b1, h1)
    out = [((s0 + 0.15, s1 - 0.15), (low + 0.2, high - 0.2), (foot, z0 + 0.02), "dark")]
    out.append(((s0 + e, s1 - e), (b0, b1), (n["curb"], z1), "unit"))
    out.append(((s0, s1), (h0, h1), (y0, y1), "unit"))
    out.append(((s0 + 0.05, s1 - 0.05), (b0, b1), (z1 - 0.12, z1 + 0.0), "unit"))
    side = 1 if h0 > b0 else -1
    end = b0 if side > 0 else b1
    face = (end - 0.02, end + 0.02)
    out.append(((s0 + 0.5, s1 - 0.5), face, (z0 + 0.35, z1 - 0.25), "dark"))
    for s in (s0 + e, s1 - e):
        near = end + side * 0.35
        spot = tuple(sorted((near, near + side * 0.9)))
        out.append(((s - 0.02, s + 0.02), spot, (z0 + 0.35, z1 - 0.25), "dark"))
        for k in (1, 2, 3):  # the joints between the unit's doors
            u = near + side * (0.9 + 0.85 * k)
            out.append(
                ((s - 0.015, s + 0.015), (u - 0.02, u + 0.02), (z0 + 0.1, z1 - 0.13), "unit")
            )
    return out


def duct(v, g):
    """A sheet duct on legs."""
    (s0, s1), (u0, u1), (z0, z1) = v["s"], v["u"], v["z"]
    out = [((s0, s1), (u0, u1), (z0, z1), "duct")]
    if z0 - 146.0 < 0.3:
        return out
    n = max(1, round((u1 - u0) / g["pitch"]))
    for k in range(n + 1):
        u = u0 + g["in"] + (u1 - u0 - 2 * g["in"]) * k / n
        for s in (s0 + g["in"], s1 - g["in"]):
            half = g["wide"] / 2
            out.append(((s - half, s + half), (u - half, u + half), (146.0, z0), "dark"))
    return out


def tube(at, rings, parts=12):
    """A round thing from its rings (radius, height): (its sides, its two ends)."""
    turn = [2 * math.pi * k / parts for k in range(parts)]
    made = [[(at[0] + r * math.cos(t), at[1] + r * math.sin(t), z) for t in turn] for r, z in rings]
    sides = []
    for low, high in zip(made, made[1:], strict=False):
        for i in range(parts):
            j = (i + 1) % parts
            sides.append([low[i], low[j], high[j], high[i]])
    return sides, [made[-1], made[0][::-1]]


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    units = [b for v in plan["units"] for b in unit(v, plan["unit"])]
    ducts = [b for v in plan["ducts"] for b in duct(v, plan["legs"])]
    small = [(tuple(v["s"]), tuple(v["u"]), tuple(v["z"]), v["key"]) for v in plan["boxes"]]
    things = list(shell(small).items())
    for p in plan["pipes"]:
        sides, ends = tube(p["at"], [(p["radius"], z) for z in p["z"]])
        things += [("round " + p["key"], sides), (p["key"], ends)]
    sides, ends = tube(plan["vent"]["at"], plan["vent"]["rings"])
    things += [("round unit", sides), ("unit", ends)]
    return [
        ("_units", list(shell(units).items()), []),
        ("_ducts", list(shell(ducts).items()), []),
        ("_vents", things, []),
    ]
