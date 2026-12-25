"""The field house at the north end of the stand: two low halls under gable roofs that meet at right
angles, and the end of the stand's back rows beside it, which stop where the annex stands.

Pure; a part is (label, [(material key, faces), ...], rods), in the field's own frame: s runs north
and u west.
"""

import math
from collections import Counter

from facade.blocks import box
from facade.lines import Line
from facade.masonry import block


def _gable(h, along, foot, slab):
    """A hall as one closed body: its outline across the ridge, drawn out along it."""
    across, (a, b) = (h["u"], h["s"]) if along == "s" else (h["s"], h["u"])
    eaves = [h["top"] - h["fall"] * abs(c - h["ridge"]) - slab for c in across]
    ring = [(across[0], foot), (across[1], foot), (across[1], eaves[1])]
    ring += [(h["ridge"], h["top"] - slab), (across[0], eaves[0])]
    if along == "s":  # anticlockwise in (u, z) looks along s, in (s, z) against u
        near, far = [(a, *p) for p in ring], [(b, *p) for p in ring]
    else:
        near, far = ([(s, u, z) for s, z in ring] for u in (b, a))
    n = len(ring)
    sides = ([near[i], near[(i + 1) % n], far[(i + 1) % n], far[i]] for i in range(n))
    return [far, near[::-1], *sides]


def _slope(ring, z, slab):
    """A roof slope as a slab over its outline in plan, `z` its height at a place: (its top and
    underside, its edges)."""
    size = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(ring, [*ring[1:], ring[0]], strict=True))
    top = [(*p, z(*p)) for p in (ring if size > 0 else ring[::-1])]
    low, n = [(s, u, v - slab) for s, u, v in top], len(top)
    edge = [[low[i], low[(i + 1) % n], top[(i + 1) % n], top[i]] for i in range(n)]
    return [top, low[::-1]], edge


def roofs(plan):
    """(the slopes, their edges in view). The annex's ridge runs into the hall's south slope, and
    its slopes end in the two valleys there; between two slopes there is no edge."""
    a, b, d = plan["hall"], plan["annex"], plan["slab"]
    (s0, s1), (u0, u1) = a["edge"]["s"], a["edge"]["u"]
    e0, (v0, v1) = b["edge"]["s"][0], b["edge"]["u"]

    def hall(s, _u):
        return a["top"] - a["fall"] * abs(s - a["ridge"])

    def annex(_s, u):
        return b["top"] - b["fall"] * abs(u - b["ridge"])

    into = a["ridge"] - (a["top"] - b["top"]) / a["fall"]  # where the annex's ridge meets the slope
    half = (b["top"] - hall(s0, 0)) / b["fall"]  # and its slopes the hall's eaves
    wall, r, over = a["s"][0], b["ridge"], half + 0.4  # under the eaves they go on to the wall
    left, right = (s0, r - half), (s0, r + half)
    made = [
        _slope(
            [(s0, u0), left, (into, r), right, (s0, u1), (a["ridge"], u1), (a["ridge"], u0)],
            hall,
            d,
        ),
        _slope([(a["ridge"], u0), (a["ridge"], u1), (s1, u1), (s1, u0)], hall, d),
        _slope([(e0, v0), (e0, r), (into, r), left, (wall, r - over), (wall, v0)], annex, d),
        _slope([(e0, r), (e0, v1), (wall, v1), (wall, r + over), right, (into, r)], annex, d),
    ]
    edges = [f for _, faces in made for f in faces]

    def key(f):
        return frozenset((round(s, 4), round(u, 4), round(z, 4)) for s, u, z in f)

    count = Counter(key(f) for f in edges)
    return [f for faces, _ in made for f in faces], [f for f in edges if count[key(f)] == 1]


def _east(plan):
    """What is fixed to the wall toward the field: the vent, the boxes and the corner board."""
    a, v = plan["hall"], plan["vent"]
    face, b = a["u"][0], plan["board"]
    out = {"white": box(v["s"], (face - 0.03, face + 0.05), v["z"]), "grey": [], "maroon": []}
    for s, deep, z, key in plan["boxes"]:
        out[key] += box(s, (face - deep, face + 0.05), z)
    low = plan["plinth"]["top"]

    def head(s):
        return a["top"] - a["fall"] * abs(s - a["ridge"]) - plan["slab"] - 0.02

    n = a["s"][1]
    out["maroon"] += box((n - b, n + 0.03), (face - 0.03, face + 0.05), (low, head(n)))
    return out


def _stand_end(plan):
    """The panel behind the front rows and the rail where the back rows end."""
    n, e, rods = plan["panel"], plan["end"], []
    (s0, s1), (z0, z1), u = n["s"], n["z"], n["u"]
    sheet = box((s0, s1), (u, u + 0.03), (z0 + 0.35, z1 - 0.03))
    count = math.ceil((s1 - s0) / n["post"])
    for i in range(count + 1):
        s = s0 + (s1 - s0) * i / count
        rods.append(("steel", 0.03, (s, u + 0.06, z0 - 0.2), (s, u + 0.06, z1)))
    rods.append(("steel", 0.03, (s0, u + 0.06, z1), (s1, u + 0.06, z1)))
    (u0, u1), (f0, f1), (t0, t1), s = e["u"], e["foot"], e["top"], e["s"]
    count = round((u1 - u0) / e["post"])

    def at(k, a, b):
        return (s, u0 + (u1 - u0) * k, a + (b - a) * k)

    rods += [
        ("steel", 0.03, at(i / count, f0 - 0.3, f1 - 0.3), at(i / count, t0, t1))
        for i in range(1, count + 1)
    ]
    for low in (0.0, 0.5, 0.95):
        rods.append(("steel", 0.022, at(0, t0 - low, t1 - low), at(1, t0 - low, t1 - low)))
    return sheet, rods


def parts(plan):
    a, b, d, foot = plan["hall"], plan["annex"], plan["slab"], plan["foot"]
    p, line = plan["plinth"], Line((a["s"][1], 0.0), 90)
    slopes, edges = roofs(plan)
    east = _east(plan)
    k = p["out"]
    plinth = box((a["s"][0] - k, a["s"][1] + k), (a["u"][0] - k, a["u"][1] + k), (foot, p["top"]))
    plinth += box(
        (b["s"][0] - k, a["s"][0] - k), (b["u"][0] - k, b["u"][1] + k), (foot, p["top"] - 0.02)
    )
    door = block(line, plan["door"]["u"], (-0.05, 0.05), plan["door"]["z"])
    sheet, rods = _stand_end(plan)
    return [
        (
            "",
            [
                ("slate", _gable(a, "u", foot + 0.1, d) + _gable(b, "s", foot + 0.1, d)),
                ("roof", slopes),
                ("maroon", edges + east["maroon"] + door),
                ("white", plinth + east["white"]),
                ("grey", east["grey"]),
            ],
            [],
        ),
        ("_stand_end", [("grey", sheet)], rods),
    ]
