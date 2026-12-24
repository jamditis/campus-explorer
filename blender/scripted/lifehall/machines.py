"""The machines on the flat roofs: air handlers, the silver ducts that run in loops between them,
the round vents and the two hoods on the auditorium. Pure; the shapes are the College's."""

import math

from ccom import roofworks
from facade import blocks


def parts(plan):
    out = {"machine": [], "zinc": [], "grille": []}
    for group in plan["groups"]:
        deck = group["deck"]
        made = roofworks.parts({"units": [], "ducts": []} | group)[0][1]
        for key, faces in made:
            out[key] += faces
        for s, u, radius, high in group.get("vents", ()):
            profile = [(0.8, -0.03), (0.8, 0.55), (1.0, 0.6), (1.0, 0.85), (0.45, 1.0)]
            skin, ends = blocks.turned(
                (s, u), [(radius * r, deck + high * z) for r, z in profile], 12
            )
            out["zinc"] += skin + ends
        for n in group.get("hoods", ()):
            out["zinc"] += _hood(n, deck)
    low = [r for n in plan["cases_UNVERIFIED"] for r in blocks.box(n["s"], n["u"], n["z"])]
    made = [(k, f) for k, f in out.items() if f]
    return [("_UNVERIFIED", made, []), ("_cases_UNVERIFIED", [("deck", low)], [])]


def _hood(n, deck):
    """A hood over a shaft: a round back on a square curb, open at neither end."""
    low, top = (deck + z for z in n["z"])
    r, u = top - low, n["u"]
    turn = [math.radians(v) for v in range(0, 181, 30)]
    ring = [(n["half"] * math.cos(t), low + r * math.sin(t)) for t in turn]
    curb = blocks.box(
        (n["s"][0] + 0.15, n["s"][1] - 0.15),
        (u - n["half"] + 0.15, u + n["half"] - 0.15),
        (deck - 0.03, low + 0.02),
    )
    return [*curb, *blocks.strip([(n["s"][0], u), (n["s"][1], u)], ring)]
