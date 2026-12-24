"""The white walls of the Drop-In Center: the cottage, the deeper part behind its west chimney, the
two gables and the red windows with their brick sills.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out. What no photograph shows is a part of its own.
"""

from facade.carved import Side, shell
from facade.masonry import block
from facade.mass import extruded

LOW = 0.02  # m: how far a solid reaches into its neighbour


def window(plan, w):
    """The boxes of one window: the opening, its red frame, and a pane behind every light."""
    side, inner = Side(*w["side"]), w.get("reveal", plan["reveal"])
    back, glass = inner + plan["frame_depth"], inner + plan["pane"]
    lights = [(a, w["wide"]["z"]) for a in w["wide"]["at"]]
    lights += [(a, z) for a in w["narrow"]["at"] for z in w["narrow"]["z"]]
    out = [
        side.box(w["at"], (0, inner), w["z"], None),
        side.box(w["at"], (inner, back), w["z"], "red"),
    ]
    if "gaps" in w:  # the thin dark gaps beside the side casements
        half, deep = plan["groove"][0] / 2, plan["groove"][1]
        for a in w["gaps"]["at"]:
            at = (a - half, a + half)
            out.append(side.box(at, (inner, inner + deep), w["gaps"]["z"], None))
    for a, z in lights:
        out.append(side.box(a, (inner, glass), z, None))
        out.append(side.box(a, (glass, back), z, "glass"))
    return out


def sill(plan, w):
    """Bricks on edge under a window, proud of the mortar they stand in."""
    v, side = plan["sills"], Side(*w["side"])
    a0, a1 = side.a(w["at"])
    a0, a1, z = a0 - v["over"], a1 + v["over"], (w["z"][0] - v["high"], w["z"][0])
    n = round((a1 - a0) / v["brick"])
    step, out = (a1 - a0) / n, {"mortar": [], "brick": []}
    out["mortar"] += block(
        side.line, (a0 + 0.02, a1 - 0.02), (0.015 - v["out"], v["in"]), (z[0] + 0.015, z[1] - 0.015)
    )
    for i in range(n):
        a = a0 + i * step + 0.004, a0 + (i + 1) * step - 0.004
        out["brick"] += block(side.line, a, (-v["out"], 0.0), z)
    return out


def gable(plan, half):
    """The triangle of wall over the eaves, in one half of the cottage, as a closed solid."""
    (u1, z1), (u0, z0) = plan["gable"]["ridge"], plan["gable"]["eave"]
    s, top = plan["body"]["s"], plan["body"]["top"]
    ring = [(u0, top), (u1, top), (u1, z1), (u0, z0)]
    if half == "east":
        ring = [(2 * u1 - u, z) for u, z in reversed(ring)]
    sides, ends = extruded(ring, s)
    return [*sides, *ends]


def lean_to(plan):
    """The low room on the south gable under a roof that falls to the south."""
    v = plan["lean_to"]
    (s0, s1), (z0, z1), (r0, r1), t = v["s"], v["high"], v["roof_s"], v["thick"]

    def at(s):
        return z0 + (z1 - z0) * (s - r0) / (r1 - r0)

    def bar(section, u):  # a ring of (s, z), clockwise as seen from the west
        west, east = ([(s, x, z) for s, z in section] for x in u)
        n = len(section)
        rim = [[west[i], east[i], east[i - 1], west[i - 1]] for i in range(n)]
        return [*rim, west[::-1], east]

    low = t + LOW
    base = plan["foot"] - 0.03
    walls = bar([(s0, base), (s0, at(s0) - low), (s1, at(s1) - low), (s1, base)], v["u"])
    roof = bar([(r0, at(r0) - t), (r0, at(r0)), (r1, at(r1)), (r1, at(r1) - t)], v["roof_u"])
    return walls, roof


def parts(plan):
    b, foot, mid = plan["body"], plan["foot"], plan["body"]["middle"]
    west = [(b["s"], (b["u"][0], mid), (foot, b["top"]), "white")]
    west.append(
        (plan["outshot"]["s"], plan["outshot"]["u"], (foot, plan["outshot"]["top"]), "white")
    )
    for w in plan["windows"]:
        west += window(plan, w)
    front = shell(west)
    front["white"] += gable(plan, "west")
    for w in plan["windows"]:
        for key, faces in sill(plan, w).items():
            front.setdefault(key, []).extend(faces)
    d = plan["door"]
    side = Side(*d["side"])
    east = shell([
        (b["s"], (mid, b["u"][1]), (foot, b["top"]), "white"),
        side.box(d["at"], (0, d["deep"]), d["z"], None),
        side.box(d["at"], (d["deep"], d["deep"] + 0.06), d["z"], "red"),
    ])  # fmt: skip
    walls, roof = lean_to(plan)
    east["white"] += [*gable(plan, "east"), *walls]
    east["shingle"] = roof
    return [
        ("", list(front.items()), []),
        ("_east_and_south_sides_UNVERIFIED", list(east.items()), []),
    ]
