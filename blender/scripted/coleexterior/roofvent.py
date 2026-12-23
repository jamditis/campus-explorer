"""The square vent with a red hood on the east wing's roof. Pure."""

from facade import blocks

from . import roofs


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    v, h, e = plan["vent"], plan["vent"]["half"], plan["vent"]["hood"]
    s, u = v["at"]
    z = roofs.height(s, u)
    foot = min(roofs.height(s + x, u + y) for x in (-h, h) for y in (-h, h)) - 0.1
    neck = blocks.box((s - h, s + h), (u - h, u + h), (foot, z + v["neck"]))
    low, rim, top = (z + v["neck"] - 0.03, z + v["neck"] + 0.05, z + v["top"])
    ring = [(s - e, u - e), (s + e, u - e), (s + e, u + e), (s - e, u + e)]
    lid = [[(*p, low) for p in reversed(ring)]]
    for p, q in zip(ring, [*ring[1:], ring[0]], strict=True):
        lid += [[(*p, low), (*q, low), (*q, rim), (*p, rim)], [(*p, rim), (*q, rim), (s, u, top)]]
    return [("_roof_vent", [("vent", neck), ("clay", lid)], [])]
