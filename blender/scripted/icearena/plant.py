"""The cooling plant on the north side: since the summer of 2026 a long brown condenser on a
galvanised platform with a caged ladder, over a row of white cabinets and a grey switch cabinet; and
farther east the older towers on their steel frame.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out. What was read only in the laser scan or half hidden is a part of its own.
"""

import math

from facade import blocks, plates, relief
from facade.lines import Line
from facade.mass import extruded

from .hall import slab

LOW = 0.02  # m: how far a solid reaches into its neighbour


def stand(p):
    """A steel frame: posts, a beam round its deck, the deck, and the braces at the posts."""
    (s0, s1), (u0, u1), z = p["s"], p["u"], p["deck"]
    steel, b, w = [], p["beam"], p["post"]
    for s in p["posts"]["s"]:
        for u in p["posts"]["u"]:
            steel += blocks.box((s - w / 2, s + w / 2), (u - w / 2, u + w / 2), (p["foot"], z - b))
    ring = [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]
    steel += blocks.loop(ring, [(-0.12, z - b), (0.0, z - b), (0.0, z - 0.05), (-0.12, z - 0.05)])
    for s in p["posts"]["s"][1:-1]:
        steel += blocks.box((s - 0.06, s + 0.06), (u0 + 0.12 - LOW, u1 - 0.12 + LOW),
                            (z - b + 0.02, z - 0.06))  # fmt: skip
    for u in p.get("joists", ()):
        steel += blocks.box((s0 + 0.12 - LOW, s1 - 0.12 + LOW), (u - 0.05, u + 0.05),
                            (z - b + 0.04, z - 0.065))  # fmt: skip
    deck = blocks.box((s0 + 0.02, s1 - 0.02), (u0 + 0.02, u1 - 0.02), (z - 0.054, z))
    k = p.get("brace")
    for u in p["posts"]["u"] if k else ():
        for s, near in ((s, n) for s in p["posts"]["s"] for n in (-1, 1)):
            far = s + near * k
            if s0 < far < s1:
                ends = (s + near * w / 2, u, z - b - k), (far, u, z - b + 0.02)
                steel += plates.bar(ends, 0.07, 0.07)
    return {"steel": steel, "deck": deck}


def guard(p):
    """The three rails round the deck on their uprights, open at the ladder."""
    (s0, s1), (u0, u1), z, r = p["s"], p["u"], p["deck"], p["guard"]
    s0, s1, u0, u1 = s0 + 0.05, s1 - 0.05, u0 + 0.05, u1 - 0.05
    runs = [((s0, u0), (s1, u0)), ((s1, u0), (s1, u1)), ((s0, u1), (s0, u0))]
    if "ladder" in p:
        a, w = p["ladder"]["s"], p["ladder"]["wide"] / 2
        runs += [((s1, u1), (a + w, u1)), ((a - w, u1), (s0, u1))]
    else:
        runs.append(((s1, u1), (s0, u1)))
    rods = []
    for a, b in runs:
        n = max(1, round(math.dist(a, b) / r["step"]))
        for h in r["rails"]:
            rods.append(("rail", 0.021, (*a, z + h), (*b, z + h)))
        for i in range(n + 1):
            at = tuple(x + (y - x) * i / n for x, y in zip(a, b, strict=True))
            rods.append(("rail", 0.021, (*at, z - 0.02), (*at, z + r["rails"][-1])))
    return rods


def ladder(p):
    """The ladder on the outer side with its cage of hoops and flat bars."""
    v, u, top = p["ladder"], p["u"][1] + 0.12, p["deck"] + 1.09
    s, w, rods = v["s"], v["wide"] / 2, []
    for x in (s - w, s + w):
        rods.append(("rail", 0.026, (x, u, v["foot"]), (x, u, top)))
    n = round((p["deck"] - v["foot"]) / 0.305)
    for i in range(1, n + 1):
        z = v["foot"] + (p["deck"] - v["foot"]) * i / n
        rods.append(("rail", 0.012, (s - w, u, z), (s + w, u, z)))
    turn = [math.radians(180 * i / 6) for i in range(7)]
    hoop = [(s + v["cage"] * math.cos(t), u + 2 * v["cage"] * math.sin(t)) for t in turn]
    low, high = v["cage_z"]
    count = round((high - low) / 1.1)
    for i in range(count + 1):
        z = low + (high - low) * i / count
        rods += [("rail", 0.014, (*a, z), (*b, z)) for a, b in zip(hoop, hoop[1:], strict=False)]
    rods += [("rail", 0.012, (*q, low), (*q, high)) for q in hoop[1:-1]]
    return rods


def condenser(p):
    """The long unit: two leaning coils that meet at the bottom, grey ends and top, the fans, its
    legs, and the control box at the west end."""
    c, z = p["condenser"], p["deck"]
    (s0, s1), (u0, u1), (z0, z1), t = c["s"], c["u"], c["z"], c["top"]
    mid, steel, coil = (u0 + u1) / 2, [], []
    for side in (1, -1):  # a coil is a leaning slab
        foot, head = mid + side * c["foot"][side < 0], mid + side * (u1 - u0) / 2
        ring = [(foot, z0), (head, z1), (head - side * 0.18, z1), (foot - side * 0.18, z0)]
        sides, ends = extruded(ring if side > 0 else ring[::-1], (s0 + 0.03, s1 - 0.03))
        coil += [*sides, *ends]
    n = c["fields"]
    for i in range(n + 1):  # the plates between the fields
        s = s0 + (s1 - s0) * i / n
        wide = 0.05 if i in (0, n) else 0.015
        (f0, f1), b = (v + 0.02 for v in c["foot"]), (u1 - u0) / 2 + 0.02
        ring = [(mid - f1, z0 - 0.02), (mid + f0, z0 - 0.02), (mid + b, z1), (mid - b, z1)]
        sides, ends = extruded(ring, (s - wide, s + wide))
        steel += [*sides, *ends]
    steel += blocks.box((s0 - 0.08, s1 + 0.08), (u0 - 0.06, u1 + 0.06), (z1 - LOW, t))
    steel += blocks.box((s0 - 0.08, s1 + 0.08), (mid - 0.55, mid + 0.55), (z0 - 0.12, z0 - 0.01))
    legs = []
    for i in range(4):
        s = s0 + 0.2 + (s1 - s0 - 0.4) * i / 3
        for u in (mid - 0.45, mid + 0.45):
            legs += blocks.box((s - 0.05, s + 0.05), (u - 0.05, u + 0.05), (z - LOW, z0 - 0.11))
    black = []
    for i in range(c["fans"]):
        s = s0 + (s1 - s0) * (i + 0.5) / c["fans"]
        for u in (mid - 0.52, mid + 0.52):
            skin, ends = blocks.turned((s, u), [(0.42, t - LOW), (0.42, t + 0.16)], 14)
            black += [*skin, *ends]
    b = c["box"]
    grey = blocks.box(b["s"], b["u"], b["z"])
    black += blocks.box((b["s"][0] + 0.06, b["s"][1] + 0.1), (b["u"][0] + 0.2, b["u"][1] - 0.2),
                        (z0 - 0.1, b["z"][0] + LOW))  # fmt: skip
    return {"steel": steel + legs, "coil": coil, "black": black, "grey": grey}


def cabinets(plan):
    """The white row with its doors, hinges and handles, the grey switch cabinet on its pad."""
    c = plan["cabinets"]
    (s0, s1), (u0, u1), z = c["s"], c["u"], c["z"]
    line, long = Line((s1, u1), 180), s1 - s0
    patches = []
    for s in c["seams"]:
        patches.append(relief.Patch(s1 - s - 0.008, s1 - s + 0.008, z[0] + 0.12, z[1] - 0.18, 0.012,
                                    "black"))  # fmt: skip
    made = slab(line, (0.0, long), z, 0.0, patches, "cabinet", into=u1 - u0)
    white = made.pop("cabinet")
    white += blocks.box((s0 - 0.03, s1 + 0.03), (u0 - 0.03, u1 + 0.03), (z[1] - 0.01, z[1] + 0.05))
    black = made.pop("black")
    for s in c["hinges"]:
        for h in (0.35, 1.25, 2.1):
            black += blocks.box(
                (s - 0.02, s + 0.02), (u1 - 0.03, u1 + 0.02), (z[0] + h, z[0] + h + 0.1)
            )
    for s in c["handles"]:
        black += blocks.box(
            (s - 0.14, s + 0.14), (u1 + 0.004, u1 + 0.035), (z[0] + 1.3, z[0] + 1.33)
        )
        black += blocks.box(
            (s - 0.02, s + 0.02), (u1 - 0.03, u1 + 0.055), (z[0] + 1.22, z[0] + 1.41)
        )
    g = plan["switch"]
    face, wide = Line((g["s"][0], g["u"][1]), 270), g["u"][1] - g["u"][0]
    cuts = [relief.Patch(wide * v - 0.006, wide * v + 0.006, g["z"][0] + 0.06, g["z"][1] - 0.06,
                         0.012, "black") for v in (0.42, 0.72)]  # fmt: skip
    for a, h in ((0.1, 1.55), (0.25, 1.55), (0.75, 0.3), (0.87, 0.3)):  # louvres
        a0, z0 = wide * a, g["z"][0] + h
        cuts.append(relief.Patch(a0, a0 + 0.18, z0, z0 + 0.22, 0.008, "slats"))
    front = slab(face, (0.0, wide), g["z"], 0.0, cuts, "grey", into=g["s"][1] - g["s"][0])
    grey = front.pop("grey")
    black += front.pop("black")
    for h in g["levers"]:
        black += blocks.box((g["s"][0] - 0.05, g["s"][0] + 0.01),
                            (g["u"][0] + 0.12, g["u"][0] + 0.32), (h, h + 0.035))  # fmt: skip
    pad = blocks.box(*g["pad"])
    return {"cabinet": white, "black": black, "grey": grey, "pad": pad, "slats": front["slats"]}


def towers(plan):
    """The older cooling towers east of the awning."""
    t = plan["towers"]
    made = stand(t["stand"])
    made["rail"] = []  # the sheet of the boxes is as bright as the rails, the seams are darker
    for b in t["boxes"]:
        (s0, s1), (u0, u1), (z0, z1) = b["s"], b["u"], b["z"]
        made["rail"] += blocks.box((s0, s1), (u0, u1), (z0, z1))
        n = round((z1 - z0) / 1.2)
        for h in (z0 + (z1 - z0) * i / n for i in range(1, n)):
            made["steel"] += blocks.box(
                (s0 - 0.03, s1 + 0.03), (u0 - 0.03, u1 + 0.03), (h - 0.03, h + 0.03)
            )
    return made, guard(t["stand"])


def parts(plan):
    p = plan["platform"]
    made = relief.merged(stand(p), condenser(p), cabinets(plan))
    rods = guard(p) + ladder(p)
    for q in plan["pipes"]:
        rods.append(("black", q["radius"], tuple(q["from"]), tuple(q["to"])))
    old, more = towers(plan)
    return [
        ("", list(made.items()), rods),
        ("_old_towers_UNVERIFIED", list(old.items()), more),
    ]
