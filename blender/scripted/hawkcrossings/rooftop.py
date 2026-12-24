"""What stands on the roofs of Hawk Crossings: groups of white vent pipes over the bathrooms, the
dark covers of the joints between two sections, and the air handler, the box and the fans on the low
block. Pure."""

import math

from facade import lowroof
from facade.blocks import box, turned
from facade.mass import extruded

WAYS = {"north": (1, 0), "south": (-1, 0), "west": (0, 1)}
ARC = [math.radians(50 * k) for k in range(4)]


def vents(plan):
    n, faces = plan["design"]["vents"], []
    for group in plan["groups"]:
        deck = group["top"] - plan["design"]["roof"]["deck"]
        for s, u, what, *way in group.get("vents", []):
            r, tall = n[what]
            if what == "short":
                skin, ends = turned((s, u), [(r, deck - 0.02), (r, deck + tall)], 6)
            else:  # a bend at the top
                t, foot, (ds, du) = n["turn"], deck + tall, WAYS[way[0]]
                bend = [(t - t * math.cos(a), t * math.sin(a)) for a in ARC]
                points = [(s + o * ds, u + o * du, foot + z) for o, z in bend]
                skin, ends = lowroof.pipe([(s, u, deck - 0.02), *points], r, 6)
            faces += [*skin, *ends]
    return {"white": faces}


def ridges(plan):
    """The cover over the joint between two sections of a group, from coping to coping."""
    n, faces = plan["design"]["ridge"], []
    for group in plan["groups"]:
        for low, high in zip(group["sections"], group["sections"][1:], strict=False):
            ends = low["u"][0], high["u"][1]
            ring = [(ends[u < 0] + u, group["top"] + z) for u, z in n["section"]]
            s, half = high["s"][0], n["wide"] / 2
            sides, caps = extruded(ring[::-1], (s - half, s + half))
            faces += [*sides, *caps]
    return {"lining": faces}


def machines(plan):
    out = {}
    for m in plan.get("machines", []):
        out.setdefault(m["what"], []).extend(box(m["s"], m["u"], m["z"]))
    if "hood" in plan:  # the air handler's, wider at its foot
        h = plan["hood"]
        ring = [(-s, z) for s, z in h["ring"]]
        sides, caps = extruded(ring[::-1], h["u"])
        out["unit"] += [[(-a, u, z) for u, a, z in f] for f in (*sides, *caps)]
    for d in plan.get("domes", []):
        skin, ends = turned(d["at"], d["profile"], 12)
        out.setdefault(d["what"], []).extend([*skin, *ends])
    return out
