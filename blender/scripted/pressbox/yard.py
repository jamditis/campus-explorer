"""The yard with the mast's cabinets behind the stand: a wire fence, the cabinets as plain boxes, a
steel rack over them. Pure; a part is (label, [(material key, faces), ...], rods).
"""

import math

from facade.blocks import box


def _fence(p, q, foot, top, step):
    """Posts, a top rail and the wire, one sheet that shows the same from both sides."""
    n = max(1, math.ceil(math.dist(p, q) / step))
    spots = [tuple(a + (b - a) * i / n for a, b in zip(p, q, strict=True)) for i in range(n + 1)]
    rods = [("steel", 0.03, (*s, foot), (*s, top)) for s in spots]
    rods.append(("steel", 0.022, (*p, top - 0.02), (*q, top - 0.02)))
    ring = [(*p, foot + 0.15), (*q, foot + 0.15), (*q, top - 0.03), (*p, top - 0.03)]
    return [ring, ring[::-1]], rods


def parts(plan):
    n, foot = plan["fence"], plan["foot"]
    wire, rods = _fence(*n["line"], foot, n["top"], n["post"])
    white = [f for s, u, top in plan["cabinets"] for f in box(s, u, (foot, top))]
    grey = [f for s, u, top in plan["row"] for f in box(s, u, (foot, top))]
    r = plan["rack"]
    corners = [(s, u) for s in r["s"] for u in r["u"]]
    rods += [("steel", 0.04, (*c, foot), (*c, r["z"])) for c in corners]
    (a, b, c, d) = [(*p, r["z"]) for p in corners]
    rods += [("steel", 0.04, *e) for e in ((a, b), (c, d), (a, c), (b, d))]
    more, bars = [], []
    for side in n["sides"]:
        sheet, posts = _fence(*side, foot, n["top"], n["post"])
        more += sheet
        bars += posts[1:]  # the corner post stands already
    return [
        ("", [("wire", wire), ("white", white), ("grey", grey)], rods),
        ("_fence_sides_UNVERIFIED", [("wire", more)], bars),
    ]
