"""The dining hall's three roofs, white sheets inside metal edges at three heights, the canopies on
the south side, and the skylights, ducts, fans and machines on them. Pure: a part is (label,
[(material key, faces), ...], rods); a face is a ring of (s, u, z) that looks out.
"""

from facade.carved import shell

from . import machines as m
from .dining import prism


def flat(v):
    """A flat roof over one or more rectangles: its edge in bands, each [z0, z1, in, key] from
    above, and the sheet a little below the edge; `soffit` is how far in its under side begins,
    where people see it."""
    out = []
    for s, u in v["plan"]:
        for z0, z1, i, key in v["bands"]:
            out.append(((s[0] + i, s[1] - i), (u[0] + i, u[1] - i), (z0, z1), key))
    if "soffit" in v:
        z, i = v["bands"][-1][0], v["soffit"]
        for s, u in v["plan"]:
            out.append(((s[0] + i, s[1] - i), (u[0] + i, u[1] - i), (z, z + 0.03), "soffit"))
    top, rim, deck = v["bands"][0][1], v["rim"], v["deck"]
    for s, u in v["plan"]:
        hole = (s[0] + rim, s[1] - rim), (u[0] + rim, u[1] - rim)
        out.append((*hole, (deck - 0.05, deck), "white_roof"))
    for s, u in v["plan"]:
        hole = (s[0] + rim, s[1] - rim), (u[0] + rim, u[1] - rim)
        out.append((*hole, (deck, top), None))
    return shell(out)


def sloping(v):
    """The link's roof: bars that follow the slope, one under another; `line` is its (s, z)."""
    out, (u0, u1) = {}, v["u"]
    (a, za), *more = v["line"]
    for z0, z1, i, key in v["bands"]:
        ends = [(a + i, za - i * (za - more[0][1]) / (more[0][0] - a)), *more]
        ring = [(s, z + z0) for s, z in ends] + [(s, z + z1) for s, z in ends[::-1]]
        out.setdefault(key, []).extend(prism(ring, (u0 + i, u1)))
    return out


def skylight(v, deck):
    """A low glazed box with a flat top on a curb."""
    (s, u), (ds, du) = v["at"], v["size"]
    a, b = (s - ds / 2, s + ds / 2), (u - du / 2, u + du / 2)
    top = v["top"]
    boxes = [(a, b, (deck - m.SUNK, top - 0.1), "white")]
    boxes.append(
        ((a[0] - 0.04, a[1] + 0.04), (b[0] - 0.04, b[1] + 0.04), (top - 0.1, top), "steel")
    )
    inner = (a[0] + 0.06, a[1] - 0.06), (b[0] + 0.06, b[1] - 0.06)
    boxes += [(*inner, (top - 0.03, top), None), (*inner, (top - 0.06, top - 0.03), "skylight")]
    return shell(boxes)


def duct(v, deck):
    """A square duct on blocks: `s`, `u` its box, `z` its foot and top, with a seam every so far."""
    (s0, s1), (u0, u1), (z0, z1) = v["s"], v["u"], v["z"]
    boxes = [((s0, s1), (u0, u1), (z0, z1), "duct")]
    n = max(1, round((s1 - s0) / 1.3))
    for k in range(1, n):
        s = s0 + (s1 - s0) * k / n
        boxes.append(
            ((s - 0.02, s + 0.02), (u0 - 0.025, u1 + 0.025), (z0 - 0.025, z1 + 0.025), "duct")
        )
    out = [shell(boxes)]
    if z0 - deck > 0.05:
        for s in (s0 + 0.4, s1 - 0.5):
            out.append(
                m.box((s, s + 0.12), (u0 + 0.1, u1 - 0.1), (deck - 0.05, z0 + 0.03), "steel")
            )
    return out


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    made = {"_roofs": [flat(v) for v in plan["roofs"]] + [sloping(plan["link"])]}
    made["_canopies_UNVERIFIED"] = [flat(v) for v in plan["canopies"]]
    for group in plan["on"]:
        deck, held = group["deck"], made.setdefault(group["label"], [])
        held += [m.drum(v[0], deck, v[1] - deck, v[2], v[3]) for v in group.get("fans", ())]
        held += [m.fan(at, deck, *v) for at, *v in group.get("hoods", ())]
        held += [m.vent(v[0], deck, v[1], v[2]) for v in group.get("vents", ())]
        held += [m.case(v, deck) for v in group.get("cases", ())]
        held += [skylight(v, deck) for v in group.get("skylights", ())]
        for v in group.get("ducts", ()):
            held += duct(v, deck)
    return [(label, m.gathered(pieces), []) for label, pieces in made.items()]
