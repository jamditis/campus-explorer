"""Brick chimneys: a broad foot with a weathering, the stack, corbelled courses, a cap and flues.
Pure: {material key: faces}."""

from facade.beams import slab
from facade.lapped import upright
from facade.masonry import prism

from .planes import side


def _ring(s, u, e=0.0):
    return [(s[0] - e, u[0] - e), (s[1] + e, u[0] - e), (s[1] + e, u[1] + e), (s[0] - e, u[1] + e)]


def chimney(n):
    s, u, (foot, top) = n["s"], n["u"], n["z"]
    out = {n["key"]: []}
    cap = n.get("cap", 0.07)
    neck = top - cap
    if "broad" in n:  # the foot is wider than the stack: (its two ends, where it begins to narrow)
        (w0, w1), z0, z1 = n["broad"]
        ring = [(w0, foot), (w1, foot), (w1, z0), (u[1], z1), (u[1], neck), (u[0], neck)]
        ring += [(u[0], z1), (w0, z0)]
        at = upright(side("west", s[1]).line)  # its `a` is u
        faces = slab(at, ring, 0.0, s[1] - s[0])
    else:
        faces = prism(_ring(s, u), foot, neck)
    for i in range(n.get("corbels", 0)):
        z = neck - 0.075 * (n["corbels"] - i)
        faces += prism(_ring(s, u, 0.025 * (i + 1)), z, z + 0.075 + (0.01 if i else 0.0))
    out[n["key"]] = faces
    lid = prism(_ring(s, u, 0.025 * n.get("corbels", 0) + 0.035), neck, top)
    out.setdefault(n.get("cap_key", "white_cap"), []).extend(lid)
    if "flashing" in n:  # white metal round the stack from inside the roof up to a level
        out["trim"] = prism(_ring(s, u, 0.02), foot + 0.05, n["flashing"])
    k, pots = n.get("flues", 1), out.setdefault(n.get("pot_key", "flue"), [])
    for i in range(k):
        m, c = (u[1] - u[0]) / k, (s[0] + s[1]) / 2
        v, half = u[0] + (i + 0.5) * m, 0.11
        ring = [
            (c - half, v - half),
            (c + half, v - half),
            (c + half, v + half),
            (c - half, v + half),
        ]
        pots += prism(ring, top - 0.02, top + n.get("pot", 0.10))
    return out
