"""The mast beside the press box: a tapered pole of twelve sides with two rows of field lamps, two
floodlights at the height of the tower's roof, and two rings of telephone antennas at its head.

Pure; a part is (label, [(material key, faces), ...], rods), in the field's own frame.
"""

import math

from facade import blocks
from facade.lines import Line, heading
from facade.masonry import block


def slab(at, facing, wide, deep, z):
    """An upright box with the middle of its face at `at`, looking toward `facing` degrees."""
    x, y = heading(facing)
    # a wall line runs to the right as seen from outside: a quarter turn left of the way out
    line = Line((at[0] + wide / 2 * y, at[1] - wide / 2 * x), facing + 90)
    return block(line, (0.0, wide), (0.0, deep), z)


def lamp(at, down, radius, deep):
    """A round floodlight as rods that looks toward the field (-u) and `down` degrees."""
    c, s = math.cos(math.radians(down)), math.sin(math.radians(down))
    x, u, z = at
    front = (x, u - deep * c, z - deep * s)
    glass = tuple(f + e for f, e in zip(front, (0.0, -0.015 * c, -0.015 * s), strict=True))
    inside = tuple(f - e for f, e in zip(front, (0.0, -0.03 * c, -0.03 * s), strict=True))
    return [("housing", radius, at, front), ("lens", radius - 0.045, inside, glass)]


def _lights(plan):
    n, (s, u) = plan["lamps"], plan["pole"]["at"]
    steel, rods = [], []
    b, (s0, s1) = n["beam"] / 2, n["s"]
    for z in n["z"]:
        steel += blocks.box((s0 - 0.3, s1 + 0.3), (n["u"], n["u"] + 2 * b), (z - b, z + b))
        steel += blocks.box(
            (s - b, s + b), (n["u"] + 2 * b - 0.02, u), (z - b + 0.02, z + b - 0.02)
        )
        for i in range(n["count"]):
            at = s0 + (s1 - s0) * i / (n["count"] - 1)
            rods += lamp((at, n["u"] + 0.02, z), n["down"], n["radius"], n["deep"])
    for f in plan["floods"]:
        x, y, z = f["at"]
        rods.append(("steel", 0.045, (s, u, z), (x, y + 0.1, z)))
        rods += lamp((x, y + 0.18, z), 40, 0.24, 0.34)
    return steel, rods


def _upper(plan):
    n, pole = plan["crown"], plan["pole"]["at"]
    white, housing, rods = [], [], []
    for p, q in n["sectors"]:
        mid = [(a + b) / 2 for a, b in zip(p, q, strict=True)]
        rods.append(("housing", 0.05, (*p, n["z"]), (*q, n["z"])))
        rods.append(("housing", 0.07, (*pole, n["z"]), (*mid, n["z"])))
        rods.append(("housing", 0.04, (*pole, n["z"] - 1.1), (*mid, n["z"])))
    for key in ("long", "short"):
        wide, deep, z0, z1 = n[key + "_size"]
        for a in n[key]:
            white += slab(a["at"], a["facing"], wide, deep, (z0, z1))
            x, y = heading(a["facing"])
            foot = a["at"][0] - (deep + 0.05) * x, a["at"][1] - (deep + 0.05) * y
            rods.append(("steel", 0.035, (*foot, z0 - 0.15), (*foot, z1 - 0.1)))
    for a in n["boxes"]:
        white += slab(a["at"], a["facing"], *n["box_size"], a["z"])
    return white, housing, rods


def _lower(plan):
    n, (s, u) = plan["lower"], plan["pole"]["at"]
    white, rods = [], []
    wide, deep, z0, z1 = n["panel"]
    for facing in n["facing"]:
        x, y = heading(facing)
        mid = (s + n["reach"] * x, u + n["reach"] * y)
        side = [(mid[0] - k * n["half"] * y, mid[1] + k * n["half"] * x) for k in (-1, 1)]
        for z in n["z"]:
            rods.append(("steel", 0.04, (*side[0], z), (*side[1], z)))
            rods.append(("steel", 0.04, (s, u, z), (*mid, z)))
        for k in (-0.55, 0.85):
            at = mid[0] - k * n["half"] * y, mid[1] + k * n["half"] * x
            rods.append(("steel", 0.035, (*at, n["bars"][0]), (*at, n["bars"][1])))
        at = [m + 0.35 * e for m, e in zip(mid, (x, y), strict=True)]
        white += slab(at, facing, wide, deep, (z0, z1))
    return white, rods


def parts(plan):
    n = plan["pole"]
    skin, ends = blocks.turned(n["at"], n["profile"], n["sides"])
    steel, rods = _lights(plan)
    white, dark, more = _upper(plan)
    panels, bars = _lower(plan)
    return [
        ("", [("round steel", skin), ("steel", ends + steel), ("white", white)], more),
        # the viewer lights every `field_light_pole` at dusk, at its highest points: the lamps alone
        ("_field_light_pole_lamps", [], rods),
        ("_lower_antennas_UNVERIFIED", [("white", panels)], bars),
    ]
