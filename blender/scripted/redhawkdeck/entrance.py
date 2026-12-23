"""The way in for cars at the west end of Red Hawk Deck's south front: the name over it, the bar
that shows the clear height, the gate's arm on its kerb island. And the small things on that front:
signs, a lamp, a camera, pipes, the two closed white boxes behind the openings. Pure: faces are
rings of (s, u, z) that look out; rods are (material key, radius, foot, head).
"""

from itertools import pairwise

from facade import blocks
from facade.lines import Line

from . import signs


def island(i):
    """The kerb beside the lane: level across, rising with the lane, its upper edges bent. Its
    sides are painted, its top is bare. (sides, top)"""
    (s0, s1), (u0, u1), (foot, z0, z1), e = i["s"], i["u"], i["z"], i["bevel"]
    slope = (z1 - z0) / (u1 - u0)

    def level(u, z):
        return z if z == foot else z + slope * (u - u0)

    rings = [
        [(s0 + k, u0 + k, z), (s1 - k, u0 + k, z), (s1 - k, u1 - k, z), (s0 + k, u1 - k, z)]
        for k, z in ((0.0, foot), (0.0, z0 - e), (e, z0), (4 * e, z0))
    ]
    rings = [[(s, u, level(u, z)) for s, u, z in ring] for ring in rings]
    faces = [
        [a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]]
        for a, b in zip(rings, rings[1:], strict=False)
        for k in range(4)
    ]
    return [*faces, rings[0][::-1]], [rings[-1]]


def arm(a):
    """The gate: its cabinet on the island and the arm over the lane that goes in, red and white by
    turns. (boxes by material)"""
    (s0, s1), (u0, u1), z = a["cabinet"]
    u, h, n = u0 - 0.03, a["height"], a["bands"]
    out = {"case_pale": blocks.box((s0, s1), (u0, u1), z), "sign": [], "red": []}
    cuts = sorted(s0 + 0.05 + (a["to"] - s0 - 0.05) * k / n for k in range(n + 1))
    for k, (p, q) in enumerate(pairwise(cuts)):
        size = 0.0 if k % 2 else 0.002  # the bands meet end to end and never share a side
        band = blocks.box(
            (p, q), (u - 0.025 - size, u + 0.025 + size), (h - 0.05 - size, h + 0.05 + size)
        )
        out["red" if k % 2 else "sign"] += band
    return out


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    b, gate = plan["bar"], arm(plan["arm"])
    gate["kerb_paint"], gate["case"] = island(plan["island"])
    s0, s1 = b["s"]
    rods = [("bollard", b["radius"], (s0, b["u"], b["z"]), (s1, b["u"], b["z"]))]
    rods += [("steel", 0.01, (s, b["u"], b["z"]), (s, b["u"], b["head"])) for s in b["chains"]]
    for t in plan["letters"]:
        line = Line((0.0, t["face"]), 0)
        made = signs.sign(line, t["text"], t["middle"], t["z"], t["wide"], t["off"])
        gate.setdefault(t["what"], []).extend(made)
    small = {}
    for what, s, u, z in plan["boxes"]:
        small.setdefault(what, []).extend(blocks.box(s, u, z))
    return [
        ("_gate_UNVERIFIED", list(gate.items()), rods),
        ("_small_things", list(small.items()), [tuple(r) for r in plan["rods"]]),
    ]
