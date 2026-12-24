"""The garage of the President's House: one storey under one gable roof, with a vehicle door in its
south end. Pure; faces are rings of (s, u, z) that look out."""

from facade import timbersash

from . import shapes


def door(plan):
    n = plan["door"]
    line, _ = shapes.wall("south", plan["bodies"][0]["s"][0])
    a, (z0, z1), count = (-n["u"][1], -n["u"][0]), n["z"], n["panels"]
    # the wall's foot stands 3 cm out, so the door lies on it, before the wall
    trim = timbersash.casing(line, a, (z0, z1), n["case"], 0.07)
    high, leaf = (z1 - z0) / count, []
    for k in range(count):
        z = (z0 + k * high + 0.006, z0 + (k + 1) * high - 0.006)
        leaf += timbersash.bar(line, a, z, (-0.05, 0.0))
    dark = timbersash.bar(line, a, (z0, z1), (-0.03, 0.01))
    return [("trim", [*trim, *leaf]), ("dark", dark)]


def parts(plan):
    walls, stone = shapes.bodies(plan)
    roof = [f for n in plan["tops"] for f in shapes.plane(n, plan["sheet"])]
    edges = [f for n in plan["boards"] for f in shapes.boards(n)]
    edges += [f for n in plan["eaves"] for f in shapes.eave(n)]
    return [
        ("_roof", [("shingle", roof)], []),
        ("_walls_UNVERIFIED", [("wall", walls), ("stone", stone)], []),
        ("_boards_and_gutters_UNVERIFIED", [("trim", edges)], []),
        ("_vehicle_door_UNVERIFIED", door(plan), []),
    ]
