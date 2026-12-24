"""The roofs at the two bullpens behind the outfield wall. They were built in 2024 and are seen
only from straight above, so everything but their outlines is inferred.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out.
"""

from facade import blocks, mass

from .shapes import post


def roof(r):
    """A lean-to of sheet metal on four posts, high at the back, with a bench under it."""
    (s0, s1), (u0, u1), (low, high) = r["s"], r["u"], r["z"]
    t = r["thick"]
    slope = [(u0, low), (u1, high), (u1, high + t), (u0, low + t)]
    sides, ends = mass.extruded(slope, (s0, s1))
    posts = []
    for s in (s0 + 0.12, s1 - 0.12):
        for u, top in ((u0 + 0.12, low), (u1 - 0.12, high - 0.1)):
            posts += post((s, u), 0.05, (r["foot"], top + 0.05), 6)
    seat = blocks.box(
        (s0 + 0.4, s1 - 0.4), (u1 - 0.7, u1 - 0.35), (r["foot"] + 0.6, r["foot"] + 0.85)
    )
    return {r["colour"]: [*sides, *ends], "black": posts, "plank": seat}


def parts(p):
    out = {}
    for r in p["roofs"]:
        for key, faces in roof(r).items():
            out[key] = out.get(key, []) + faces
    return [("_UNVERIFIED", list(out.items()), [])]
