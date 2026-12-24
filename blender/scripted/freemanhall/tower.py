"""The tower's faces: a brick box with tall niches, a strip of windows in each, and the brick stair
tower on its east side. Pure: a part is (label, [(material key, faces), ...], rods); a face is a
ring of (s, u, z) that looks out.
"""

from facade.carved import Side, shell

from . import plans, strips
from .machines import gathered


def sides(plan):
    """The tower's walls by name."""
    return {name: Side(face, heading) for name, (face, heading) in plan["sides"].items()}


def body(plan):
    """The brick with a niche for every strip and for the doors."""
    out = [(*(tuple(span) for span in box), "brick") for box in plan["brick"]]
    at, d = sides(plan), plan["depth"]
    for v in plan["strips"]:
        out.append(at[v["side"]].box(*strips.niche(v, plan["rows"], d), None))
        if "base" in v:
            out.append(at[v["side"]].box(*strips.base(v, d), None))
    for side, a, deep, z in plans.read("entrances")["niches"]:
        out.append(at[side].box(a, (0.0, deep), z, None))
    return out


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    at, made = sides(plan), {}
    for v in plan["strips"]:
        build = strips.stair if v.get("kind") == "stair" else strips.strip
        solids = [shell(build(at[v["side"]], v, plan["rows"], plan["depth"]))]
        if "open" in v:
            solids.append(strips.awnings(v))
        made.setdefault(v["label"], []).extend(solids)
    out = [("_brick", list(shell(body(plan)).items()), [])]
    return out + [(label, gathered(solids), []) for label, solids in made.items()]
