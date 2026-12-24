"""What stands on Bohn Hall's roofs: the plant screen of corrugated sheet with the dishes round it,
the mast on the stair shaft, pipe rails, skylights, and the terrace on the north wing with its
windscreen. Pure; `parts` as in tower.py, the numbers are in rooftop.json."""

import math
from itertools import pairwise

from facade import blocks
from facade.grilles import net
from facade.lines import steps
from facade.mass import extruded


def railing(path, z, r):
    """Posts and level rails along a path, as rods: `z` is the roof under them."""
    rods = []
    for p, q in zip(path, path[1:], strict=False):
        rods += [("iron", r["rail"], (*p, z + h), (*q, z + h)) for h in r["levels"]]
        for t in steps(0.0, 1.0, r["pitch"] / math.dist(p, q))[:-1]:
            at = [a + t * (b - a) for a, b in zip(p, q, strict=True)]
            rods.append(("iron", r["post"], (*at, z), (*at, z + r["levels"][-1])))
    end = path[-1]
    return [*rods, ("iron", r["post"], (*end, z), (*end, z + r["levels"][-1]))]


def dish(at, heading, radius, deep, tilt=0.0, sides=20):
    """A round aerial whose face looks along `heading`, in degrees from +s toward +u, and `tilt`
    degrees up: a flat front, a drum `deep` behind it and a cone that closes it at the back."""
    t, e = math.radians(heading), math.radians(tilt)
    left = (-math.sin(t), math.cos(t), 0.0)
    way = (math.cos(e) * math.cos(t), math.cos(e) * math.sin(t), math.sin(e))
    up = (-math.sin(e) * math.cos(t), -math.sin(e) * math.sin(t), math.cos(e))
    rows = []
    for r, d in ((0.3 * radius, -1.7 * deep), (radius, -deep), (radius, 0.0)):
        turn = [2 * math.pi * i / sides for i in range(sides)]
        rows.append(
            [
                tuple(
                    at[k] + d * way[k] + r * (math.cos(v) * left[k] + math.sin(v) * up[k])
                    for k in range(3)
                )
                for v in turn
            ]
        )
    skin = [
        [a[i - 1], a[i], b[i], b[i - 1]]
        for a, b in zip(rows, rows[1:], strict=False)
        for i in range(sides)
    ]
    return [*skin, rows[0][::-1], rows[-1]]


def _screen(q):
    """A fence of corrugated sheet round the plant: waves that run level, closed at both rims."""
    (s0, s1), (u0, u1), (z0, z1) = q["s"], q["u"], q["z"]
    ring = [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]
    waves = [z0 + (z1 - z0) * i / (2 * q["waves"]) for i in range(2 * q["waves"] + 1)]
    outer = [(0.0 if i % 2 else -q["wave"], z) for i, z in enumerate(waves)]
    return blocks.loop(ring, [(-q["thick"], z0), *outer, (-q["thick"], z1)])


def _along(key, radius, path):
    """Rods from point to point."""
    return [(key, radius, tuple(a), tuple(b)) for a, b in pairwise(path)]


def _plant(p):
    q, grey = p["screen"], []
    for b in p["plant"]:
        grey += blocks.box(b["s"], b["u"], b["z"])
    d = q["door"]
    face, rim = q["u"][0], d["rim"]
    leaf = blocks.box(d["s"], (face - 0.09, face), d["z"])
    around = blocks.box(
        (d["s"][0] - rim, d["s"][1] + rim),
        (face - 0.06, face + 0.02),
        (d["z"][0] - 0.03, d["z"][1] + rim),
    )
    lead = p["cable"]
    return [
        (
            "_plant_screen",
            [("screen", _screen(q)), ("black", leaf), ("white", around)],
            _along("iron", lead["radius"], lead["path"]),
        ),
        ("_plant_UNVERIFIED", [("unit", grey)], []),
    ]


def _aerials(p):
    white, rods = [], []
    for d in p["dishes"]:
        white += dish(d["at"], d["heading"], d["radius"], d["deep"], d.get("tilt", 0.0))
        s, u, z = d["at"]
        t, back = math.radians(d["heading"]), 1.5 * d["deep"]
        tail = s - back * math.cos(t), u - back * math.sin(t)
        if "pole" in d:
            foot = tuple(d["pole"])
            rods.append(("steel", 0.035, (*tail, z), (*foot[:2], z)))
    for m in p["masts"]:
        rods += [("steel", m["radius"], (*m["at"], m["z"][0]), (*m["at"], m["z"][1]))]
    n = p["lattice"]
    for z in steps(*n["z"], n["pitch"]):
        rods.append(("steel", 0.022, (*n["legs"][0], z), (*n["legs"][1], z)))
    levels = steps(*n["z"], n["pitch"])
    for k, (a, b) in enumerate(zip(levels, levels[1:], strict=False)):
        i = k % 2
        rods.append(("steel", 0.018, (*n["legs"][i], a), (*n["legs"][1 - i], b)))
    panels = [f for b in p["panels"] for f in blocks.box(b["s"], b["u"], b["z"])]
    rods += _along("steel", 0.02, p["boom"])
    for path in p["leads"]:
        rods += _along("iron", 0.03, path)
    g = p["rungs"]
    for z in g["z"]:
        ends = [(g["back"], g["u"][0]), (g["s"], g["u"][0]), (g["s"], g["u"][1])]
        rods += _along("iron", 0.012, [(*v, z) for v in [*ends, (g["back"], g["u"][1])]])
    return [("_aerials", [("dish", white + panels)], rods)]


def _skylights(p):
    glass, rods, g = [], [], p["bars"]
    for q in p["skylights"]:
        (u0, u1), (z0, z1) = q["u"], q["z"]
        section = [(u0, z0), (u1, z0), ((u0 + u1) / 2, z1)]
        if q["along"] == "s":
            sides, ends = extruded(section, q["s"])
            for s in steps(*q["s"], g["pitch"]):
                feet = ((s, u0, z0), (s, u1, z0))
                rods += [("white", g["radius"], v, (s, (u0 + u1) / 2, z1)) for v in feet]
        else:
            (s0, s1), mid = q["s"], sum(q["s"]) / 2
            low, high = ([(s1, u, z0), (s0, u, z0), (mid, u, z1)] for u in q["u"])
            sides = [[low[i], low[(i + 1) % 3], high[(i + 1) % 3], high[i]] for i in range(3)]
            ends = [low[::-1], high]
        glass += [*sides, *ends]
    return [("_skylights", [("skylight", glass)], rods)]


def _windscreen(p):
    """The green frame with netting round the terrace on the north wing, and the pipe rail in it."""
    q, sheets, rods = p["windscreen"], [], []
    z0, z1 = q["z"]
    for side in q["sides"]:
        a, b = side["path"]
        line, long = blocks.side([a, b], 0)
        sheets += net(line, 0.0, long, 0.0, (q["net"], z1))
        rods.append(("green", 0.045, (*a, z1), (*b, z1)))
        rods += [("green", 0.03, (*line.at(v), z0), (*line.at(v), z1)) for v in side["posts"]]
        rods += [("iron", 0.022, (*a, z), (*b, z)) for z in q["rails"]]
        for v in side.get("short", ()):
            rods.append(("iron", 0.03, (*line.at(v), z0), (*line.at(v), q["rails"][-1])))
    return [("_windscreen", [("net", sheets)], rods)]


def parts(p):
    r = p["rails"]
    rods = [rod for path in r["paths"] for rod in railing(path, r["z"], r)]
    boxes = [f for b in p["boxes"] for f in blocks.box(b["s"], b["u"], b["z"])]
    return [
        *_plant(p),
        *_aerials(p),
        *_skylights(p),
        *_windscreen(p),
        ("_roof_rail", [], rods),
        ("_roof_boxes", [("white", boxes)], []),
    ]
