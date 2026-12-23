"""The well in the north-east corner of Red Hawk Deck's roof, one storey deep: its two inner walls,
the galvanised mesh round it and the metal casing in it. And the black fence on the east wall south
of it.
Pure: faces are rings of (s, u, z) that look out; rods are (material key, radius, foot, head).
"""

from itertools import pairwise

from facade import carved, plates

from . import rooftop


def well(plan):
    """The walls between the well and the deck as one body, and the metal casing that stands in it:
    its slanted side, and the rim round its open top."""
    out = {}
    for name in ("walls", "rim"):
        for key, faces in carved.shell([tuple(b) for b in plan[name]]).items():
            out.setdefault(key, []).extend(faces)
    unit, (u0, u1) = plan["unit"], plan["unit"]["u"]
    foot = unit["foot"]
    strips = [(p, q, [[(foot, foot), (y, z)]]) for (p, y), (q, z) in pairwise(unit["top"])]
    made = plates.plate(strips, lambda s, z, k: (s, u0 + k * (u1 - u0), z))
    out["well_unit"] += [ring for faces in made.values() for ring in faces]
    return list(out.items())


def fenced(f, r):
    """A fence of the plan: (net faces, rods); its posts stand on the wall."""
    points, posts = ([tuple(p) for p in r[k]] for k in ("path", "posts"))
    return rooftop.fence(f, r["key"], points, posts, lambda _s, _u: r["foot"], r["rails"])


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    made = {name: fenced(plan["bars"], r) for name, r in plan["fences"].items()}
    return [
        ("_well_UNVERIFIED", well(plan), []),
        ("_mesh", [("wire_zinc", made["cage"][0])], made["cage"][1]),
        ("_east_fence", [("wire", made["east"][0])], made["east"][1]),
    ]
