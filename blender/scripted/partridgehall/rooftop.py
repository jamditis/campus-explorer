"""What stands on the hall's roof: two rows of air units with their ducts in the white well, vents,
and the antennas behind the ridge. Pure; every number stands in rooftop.json."""

import math

from facade import blocks, lowroof
from facade.mass import Mass, extruded

KERB = 0.18


def parts(plan):
    return [
        ("_air_units", [p for unit in plan["units"] for p in air_unit(unit, plan["deck"])], []),
        ("_ducts", ducts(plan), []),
        ("_vents", vents(plan), []),
        ("_walkway_pads", [("pad", pads(plan))], []),
        ("_antennas", antennas(plan["antennas"]), []),
    ]


def air_unit(v, deck):
    """A long steel box on a kerb, its panels parted by seams, with hoods on its sides."""
    s, u, foot = v["s"], v["u"], deck + KERB
    body = Mass(s, u, (foot, v["top"] - 0.05))
    for side in ("north", "south"):
        for at in v["seams"]:
            place = body.a(side, at - 0.012, at + 0.012)
            body.patch(side, place, (foot + 0.06, v["top"] - 0.12), 0.015, "dark")
    lid = blocks.box(grow(s, 0.03), grow(u, 0.03), (v["top"] - 0.05, v["top"]))
    kerb = blocks.box(grow(s, -0.05), grow(u, -0.05), (deck - 0.05, foot))
    out = [*body.faces("unit", "unit").items(), ("unit", lid), ("dark", kerb)]
    for h in v["hoods"]:
        z0, z1 = h["z"]
        out.append(("unit", blocks.box(h["s"], h["u"], (z0, z1))))
        out.append(
            ("dark", blocks.box(grow(h["s"], -0.12), grow(h["u"], -0.12), (deck - 0.05, z0 + 0.02)))
        )
    return out


def grow(ends, by):
    return ends[0] - by, ends[1] + by


def along_u(section, u):
    """What `extruded` makes, but with the section in (s, z) and its length along u."""
    sides, ends = extruded(section, u)
    return [[[(b, a, z) for a, b, z in face[::-1]] for face in made] for made in (sides, ends)]


def ducts(plan):
    """Steel ducts on feet, most of them under a blue cover that sheds the rain."""
    out, deck = [], plan["deck"]
    for d in plan["ducts"]:
        made = along_u if d["along"] == "u" else extruded
        (a0, a1), (z0, z1), c = d["across"], d["z"], d["cover"]
        z2 = z1 - c
        box = [(a0, z0), (a1, z0), (a1, z2), (a0, z2)]
        out += [("duct", [f for faces in made(box, d["at"]) for f in faces])]
        if c:
            third = (a1 - a0) / 4
            top = [(a0 - 0.02, z2 - 0.06), (a1 + 0.02, z2 - 0.06), (a1 + 0.02, z2 + 0.02),
                   (a1 - third, z1), (a0 + third, z1), (a0 - 0.02, z2 + 0.02)]  # fmt: skip
            out += [("blue", [f for faces in made(top, grow(d["at"], 0.02)) for f in faces])]
        feet = [
            (a0 + 0.15, deck - 0.05),
            (a1 - 0.15, deck - 0.05),
            (a1 - 0.15, z0 + 0.02),
            (a0 + 0.15, z0 + 0.02),
        ]
        for end in (d["at"][0] + 0.5, d["at"][1] - 0.6):
            out += [("dark", [f for faces in made(feet, (end, end + 0.1)) for f in faces])]
    out += [("duct", blocks.box(v["s"], v["u"], v["z"])) for v in plan["links"]]
    return out


def vents(plan):
    deck, out = plan["deck"], []
    for p in plan["plinths"]:
        out.append(("deck", blocks.box(p["s"], p["u"], (deck - 0.05, deck + p["high"]))))
    for p in plan["stacks"]:
        ends = [(*p["at"], deck - 0.05), (*p["at"], deck + p["high"])]
        out.append(("dark", tube(ends, p["radius"], 8)))
    v = plan["vents"]
    for s in v["at"]:
        u, z, r = v["wall"], v["z"], v["radius"]
        out.append(("white", tube([(s, u + 0.05, z), (s, u - v["out"], z)], r, 20)))
        out.append(("unit", tube([(s, u - 0.1, z), (s, u - v["out"] - 0.02, z)], r - 0.07, 20)))
    return out


def pads(plan):
    """The grey mats that one walks on over the white deck."""
    deck = plan["deck"]
    return [f for s, u in plan["pads"] for f in blocks.box(s, u, (deck - 0.03, deck + 0.025))]


def tube(points, radius, sides=10):
    skin, ends = lowroof.pipe(points, radius, sides)
    return [*skin, *ends]


def antennas(v):
    """White panels on masts that stand in the well and are tied to its wall, turned outward."""
    out, deep, gap, r = [], v["deep"], v["gap"], v["mast"]
    for g in v["groups"]:
        n, wall = g["faces"], g["wall"]
        t = (-n[1], n[0])
        into = 1 if g["side"] == "south" else -1
        for u, z0, z1, wide in g["panels"]:
            at = wall + into * 0.16, u
            mast = [(*at, g["foot"]), (*at, z1 - 0.15)]
            out.append(("steel", tube(mast, r, 8)))
            for z in (g["foot"] + 0.12, 158.3):
                s = sorted((wall - into * 0.04, at[0]))
                out.append(("steel", blocks.box(s, (u - 0.03, u + 0.03), (z, z + 0.06))))
            for z in (z0 + 0.2, z1 - 0.35):
                out.append(("steel", turned(at, n, t, (0.0, gap + 0.02), 0.05, (z, z + 0.08))))
            out.append(("white", turned(at, n, t, (gap, gap + deep), wide / 2, (z0, z1), 0.04)))
    return out


def turned(at, n, t, out, half, z, edge=0.0):
    """A closed box in front of a mast, square to the way `n` it looks; `edge` cuts its corners."""
    (o0, o1), e = out, edge
    ring = [(o0, half), (o0, -half)]
    if e:
        ring += [(o1 - e, -half), (o1, -half + e), (o1, half - e), (o1 - e, half)]
    else:
        ring += [(o1, -half), (o1, half)]
    plan = [(at[0] + o * n[0] + a * t[0], at[1] + o * n[1] + a * t[1]) for o, a in ring]
    if (
        math.fsum(
            p[0] * q[1] - q[0] * p[1] for p, q in zip(plan, [*plan[1:], plan[0]], strict=True)
        )
        < 0
    ):
        plan.reverse()
    return [*blocks.shell(plan, *z)["wall"], [(*p, z[1]) for p in plan]]
