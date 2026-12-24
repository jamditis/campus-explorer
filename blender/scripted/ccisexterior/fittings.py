"""What is fixed to the walls of the Center for Computing and Information Science: the red brackets
under its eaves, the square downspouts that step round the cornice and the mouldings, alarms, the
lamps over the entrance, door pulls and thresholds. Pure: a part is (label, [(material key, faces),
...], rods); a face is a ring of (s, u, z) that looks out."""

import math
from itertools import pairwise

from facade import blocks, lowroof, masonry
from facade.lines import Line


def wall(plan, name):
    return Line(*[tuple(plan["walls"][name][0]), plan["walls"][name][1]])


def place(line, at):
    """The place along a wall of what lies at the value `at` of the frame's axis beside it."""
    return line.reach((at, 0.0))[0] if abs(line.w[0]) > 0.5 else line.reach((0.0, at))[0]


def bay(b):
    return Line(tuple(b["at"]), b["way"])


def brackets(plan):
    """(the brackets that photographs show, those that repeat them on the west front)"""
    seen, inferred, e, r = [], [], plan["eave_brackets"], plan["raised_brackets"]
    for to, places in ((seen, e["at"]), (inferred, e["inferred"])):
        for name, row in places.items():
            line = wall(plan, name)
            for at in row:
                to += lowroof.bracket(line, place(line, at), e["wide"], e["profile"])
    for b in plan["bays"]:
        for side in (-1, 1):
            to = inferred if side in b.get("inferred", []) else seen
            for x in r["in"]:
                to += lowroof.bracket(bay(b), side * (b["half"] - x), r["wide"], r["profile"])
    return seen, inferred


def spouts(plan):
    """The downspouts with their straps, and the white clean-outs at their feet."""
    p, red, white = plan["pipes"], [], []
    rows = [
        (wall(plan, name), at, p[kind], kind != "bridge")
        for kind, places in p["at"].items()
        for name, at in places
    ]
    rows = [(line, place(line, at), path, foot) for line, at, path, foot in rows]
    rows += [(bay(b), b["pipe"] * p["bay_at"], p["bay"], True) for b in plan["bays"] if b["pipe"]]
    v = p["spill"]
    rows.append((bay(plan["bays"][v["bay"]]), v["at"], v["path"], False))
    for line, a, path, foot in rows:
        points = [(*line.at(a, -o), z) for o, z in path]
        red += lowroof.square_pipe(points, p["wide"], line.w, p["deep"])
        red += straps(line, a, path, p)
        if foot:
            f = p["foot"]
            low, high = f["z"]
            shape = [(f["radius"], low), (f["radius"], high - 0.05), (f["radius"] - 0.03, high)]
            for faces in blocks.turned(points[-1][:2], shape, 12):
                white += faces
    return red, white


def straps(line, a, path, p):
    """Bands that hold a downspout to the wall, on each of its long upright pieces."""
    v, half, deep, out = p["strap"], p["wide"] / 2, p["deep"] / 2, []
    for (o, z1), (q, z0) in pairwise(path):
        if o == q and z1 - z0 > 1.5:
            n = max(1, round((z1 - z0) / v["every"]))
            for k in range(n):
                z = z0 + (k + 0.5) * (z1 - z0) / n
                e, f = half + v["over"], deep + v["over"]
                out += masonry.block(
                    line, (a - e, a + e), (-o - f, -o + deep + 0.05), (z, z + v["tall"])
                )
    return out


def drum(line, a, z, radius, d, sides=12):
    """A round box on a wall, its axis square to the wall, between two depths `d`."""
    turn = [math.tau * (i + 0.5) / sides for i in range(sides)]
    front, back = (
        [(*line.at(a + radius * math.cos(t), o), z + radius * math.sin(t)) for t in turn] for o in d
    )
    return [
        front,
        back[::-1],
        *([front[i - 1], back[i - 1], back[i], front[i]] for i in range(sides)),
    ]


def alarms(plan):
    """The red alarms with a white flash light each: a box in the north, round
    ones on the long fronts."""
    v, red, white = plan["alarms"], [], []
    (w, deep, tall) = v["size"]
    for name, at, out, z in v["at"]:
        line = wall(plan, name)
        a = place(line, at)
        red += masonry.block(
            line, (a - w / 2, a + w / 2), (-out - deep, -out + 0.02), (z - tall / 2, z + tall / 2)
        )
        d = -out - deep
        lens = (a - w / 2 - 0.02, a - w / 2 + 0.035), (d - 0.03, d + 0.02)
        white += masonry.block(line, *lens, (z - 0.02, z + 0.035))
    r = v["round"]
    for name, at, out, z in r["at"]:
        line = wall(plan, name)
        a, d = place(line, at), -out - r["deep"]
        red += drum(line, a, z, r["radius"], (d, -out + 0.02))
        white += masonry.block(line, (a - 0.045, a + 0.045), (d - 0.02, d + 0.02), (z, z + 0.05))
    return red, white


def lamps(plan):
    v, out = plan["lamps"], []
    r, (z0, z1) = v["radius"], v["z"]
    for u in v["u"]:
        for faces in blocks.turned((v["s"], u), [(r - 0.012, z0), (r, z0 + 0.012), (r, z1)], 16):
            out += faces
    return out


def pulls(plan):
    """The steel pulls of the entrance doors, as rods: the long ones of the pair and the bow of the
    single leaf."""
    v, line, rods = plan["pulls"], wall(plan, "north"), []
    for row in (v["long"], v["bow"]):
        z0, z1 = row["z"]
        for u in row["u"]:
            a, d = place(line, u), v["leaf"] - v["out"]
            rods.append(("steel", v["radius"], (*line.at(a, d), z0), (*line.at(a, d), z1)))
            for z in (z0 + 0.04, z1 - 0.04):
                rods.append(
                    (
                        "steel",
                        v["radius"] * 0.8,
                        (*line.at(a, d), z),
                        (*line.at(a, v["leaf"] + 0.005), z),
                    )
                )
    return rods


def linings(plan):
    """The red metal that lines the sides and the head of the two north doorways."""
    v, line, out = plan["lining"], wall(plan, "north"), []
    t, z0, z1 = v["thick"], plan["sills"]["z"][1] - 0.01, v["z"]
    for ends in v["north"]:
        a, b = sorted(place(line, u) for u in ends)
        for x, z in (
            ((a - 0.01, a + t), (z0, z1 - t)),
            ((b - t, b + 0.01), (z0, z1 - t)),
            ((a - 0.01, b + 0.01), (z1 - t, z1 + 0.01)),
        ):
            out += masonry.block(line, x, v["d"], z)
    return out


def thresholds(plan):
    """The stone under the doors, between the ends of the walls' stone base."""
    v, out = plan["sills"], []
    for name, *ends in v["doors"]:
        line = wall(plan, name)
        a, b = sorted(place(line, e) for e in ends)
        out += masonry.block(line, (a - 0.022, b + 0.022), (-v["out"], 0.1), v["z"])
    s, u, *ends = v["west"]
    line = Line((s, u), 180)
    return out + masonry.block(line, (-ends[1] - 0.022, 0.022 - ends[0]), (-v["out"], 0.1), v["z"])


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    seen, inferred = brackets(plan)
    pipes, feet = spouts(plan)
    boxes, flashes = alarms(plan)
    v = plan["box"]
    line, (w, deep, tall) = wall(plan, v["wall"]), v["size"]
    grey = masonry.block(
        line,
        (v["at"] - w / 2, v["at"] + w / 2),
        (-deep - v["out"], 0.02 - v["out"]),
        (v["z"] - tall / 2, v["z"] + tall / 2),
    )
    return [
        ("_brackets", [("red", seen)], []),
        ("_west_brackets_UNVERIFIED", [("red", inferred)], []),
        ("_downspouts", [("red", pipes), ("white", feet)], []),
        (
            "_alarms_and_lamps",
            [("alarm", boxes), ("white", flashes), ("lamp", lamps(plan)), ("steel", grey)],
            [],
        ),
        ("_doorways", [("cap", thresholds(plan)), ("frame", linings(plan))], pulls(plan)),
    ]
