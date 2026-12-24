"""What stands on Richardson Hall's flat roof: two exhaust fans in round rust-red housings with pale
stacks and silver ducts, skylights, small machines on curbs, pipes, vents, the tan walkway mats.

Pure; a part is (label, [(material key, faces), ...], rods).
"""

import math
from collections import defaultdict

from facade import blocks
from facade.lowroof import pipe
from facade.mass import extruded

SINK = 0.05  # m: how far a thing's foot stands in the roof


def turn(out, key, at, profile):
    skin, lids = blocks.turned(at, profile, 14)
    out["round " + key] += skin
    out[key] += lids


def tube(out, key, points, radius, sides=14):
    skin, ends = pipe(points, radius, sides)
    out["round " + key] += skin
    out[key] += ends


def fan(v, level, out):
    """An exhaust fan: a round housing on edge, its open stack, and a round duct that comes up
    through the roof behind it."""
    s, (u0, u1), r, z, low = v["s"], v["u"], v["r"], v["z"], level - SINK
    under = [math.pi * k / 12 for k in range(13)]  # half round below, straight to the outlet
    ring = [(s - r * math.cos(t), z - r * math.sin(t)) for t in under]
    ring += [(s + r, v["top"]), (s - r, v["top"])]
    front, back = ([(a, u, h) for a, h in ring] for u in (u0, u1))
    n = len(ring)
    out["rust"] += [front, back[::-1]]
    out["rust"] += [[front[i], back[i], back[i - n + 1], front[i - n + 1]] for i in range(n)]
    foot = (s - 0.5, s + 0.5), (u0 + 0.15, u1 - 0.15)
    out["rust"] += blocks.box(*foot, (low, z - 0.45))
    u, wide, top = v["stack"]
    rim = [(wide, v["top"] - 0.02), (wide, top), (wide - 0.04, top)]
    turn(out, "pale", (s, u), [*rim, (wide - 0.04, top - 0.3), (0.02, top - 0.3)])
    d = v["duct"]
    bend, end = d["u"]
    tube(out, "duct", [(s, u1 - 0.1, z), (s, bend, z), (s, end, low)], d["r"])
    out["dark"] += blocks.box((s - 0.35, s + 0.35), (bend - 1.5, bend - 1.4), (low, z - 0.3))
    out["rust"] += blocks.box((s - 0.5, s + 0.5), (end - 0.55, end + 0.5), (low, level + 0.12))


def domes(v, level, out):
    """Skylights: a low curved cap on a curb each."""
    z0, z1 = v["dome"]
    for w in v["domes"]:
        (s0, s1), (u0, u1) = w["s"], w["u"]
        out["curb"] += blocks.box((s0, s1), (u0, u1), (level - SINK, z0))
        mid, half = (u0 + u1) / 2, (u1 - u0) / 2 - 0.05
        arc = [math.pi * k / 10 for k in range(11)]
        ring = [(mid + half * math.cos(t), z0 - 0.02 + (z1 - z0) * math.sin(t)) for t in arc]
        skin, ends = extruded(ring, (s0 + 0.05, s1 - 0.05))
        out["dome"] += [*skin, *ends]


def machine(v, level, out):
    (s0, s1), (u0, u1), top, what = v["s"], v["u"], v["z"], v["what"]
    curb = level + 0.15
    out["curb"] += blocks.box(
        (s0 + 0.08, s1 - 0.08), (u0 + 0.08, u1 - 0.08), (level - SINK, curb + 0.02)
    )
    if what == "condenser":
        out["galvanised"] += blocks.box((s0, s1), (u0, u1), (curb, top - 0.04))
        mid = ((s0 + s1) / 2, (u0 + u1) / 2)
        turn(out, "dark", mid, [(0.36, top - 0.08), (0.36, top), (0.3, top + 0.02)])
        for s in (s0 - 0.03, s1 + 0.01):
            out["dark"] += blocks.box(
                (s, s + 0.02), (u0 + 0.08, u1 - 0.08), (curb + 0.1, top - 0.14)
            )
        return
    out[what] += blocks.box((s0, s1), (u0, u1), (curb, top - 0.06))
    out[what] += blocks.box((s0 - 0.04, s1 + 0.04), (u0 - 0.04, u1 + 0.04), (top - 0.08, top))


def parts(plan):
    level, out, rods = plan["level"], defaultdict(list), []
    for s, u in plan["mats"]["runs"]:
        out["mat"] += blocks.box(s, u, (level - SINK, level + plan["mats"]["high"]))
    for v in plan["fans"]:
        fan(v, level, out)
    domes(plan, level, out)
    for v in plan["boxes"]:
        machine(v, level, out)
    for v in plan["pipes"]:
        tube(out, v["what"], v["at"], v["r"], 8)
    half, top, r = plan["hoop"]
    for s, u in plan["hoops"]:  # bent pipes that come out of the roof beside two towers
        feet = [(s - half, u, level - SINK), (s - half, u, top)]
        tube(out, "dark", [*feet, *((s + half, u, z) for *_, z in reversed(feet))], r, 6)
    for s, u, r, top, what in plan["stubs"]:
        turn(out, what, (s, u), [(r, level - SINK), (r, top)])
    r, top = plan["vent"]
    rods += [("galvanised", r, (s, u, level - SINK), (s, u, top)) for s, u in plan["vents"]]
    north, new = plan["north"], defaultdict(list)
    for v in north["boxes"]:
        machine(v, level, new)
    c = north["cone"]
    (r0, r1), (z0, z1, z2) = c["r"], c["z"]
    turn(new, "pale", c["at"], [(r0, z0), (r0, z1), (r1, z2)])
    return [
        ("", list(out.items()), rods),
        ("_north_machines_UNVERIFIED", list(new.items()), []),
    ]
