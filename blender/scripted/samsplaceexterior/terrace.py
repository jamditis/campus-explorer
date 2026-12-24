"""Before the arcade: the curved wall that holds the terrace up over the road, with its curb and the
dark red rail on it, the gas meters at the south end and the platform of the loading dock behind the
building. The terrace's paving is ground. Pure; s runs north and u west."""

import math

from facade import blocks, lowroof, pickets


def parts(plan):
    w = plan["wall"]
    path, top = [tuple(p[:2]) for p in w["line"]], [p[2] for p in w["line"]]
    wide, over = w["wide"], w["curb"]["over"]
    body = blocks.strip(path, [(-wide, -w["deep"]), (0, -w["deep"]), (0, 0), (-wide, 0)], top)
    curb = [(-wide - over, -0.02), (over, -0.02), (over, w["curb"]["high"]),
            (-wide - over, w["curb"]["high"])]  # fmt: skip
    end = _between(path[-1], path[-2], -0.02 / math.dist(path[-1], path[-2]))
    cap = blocks.strip([*path[:-1], end], curb, top)
    line = _inward(path, wide / 2)  # the rail follows the middle of the curb
    rail = [(*p, z + w["curb"]["high"]) for p, z in zip(line, top, strict=True)]
    rail[0] = _between(rail[0], rail[1], w["rail_from"])
    rail[-1] = _between(rail[-1], rail[-2], w["rail_from"])
    return [
        ("_terrace_wall", [("wall", body), ("band", cap)], []),
        ("_terrace_rail", [("rail", pickets.rail(rail, plan["rail"]))], []),
        ("_gas_meters", _meters(plan["gas"]), []),
        (
            "_loading_dock",
            [(b["what"], blocks.box(b["s"], b["u"], b["z"])) for b in plan["dock"]],
            [],
        ),
    ]


def _between(p, q, t):
    return tuple(a + t * (b - a) for a, b in zip(p, q, strict=True))


def _inward(path, d):
    """The points of a path moved to its left by `d`."""
    ways = [blocks.side([p, q], 0)[0].outward for p, q in zip(path, path[1:], strict=False)]
    normals = [way(0) for way in ways]
    out = []
    for k, (s, u) in enumerate(path):
        n, m = normals[max(k - 1, 0)], normals[min(k, len(normals) - 1)]
        x, y = n[0] + m[0], n[1] + m[1]
        f = 2 * d / (x * x + y * y)
        out.append((s - f * x, u - f * y))
    return out


def _meters(n):
    skin, ends, legs = [], [], []
    for run in n["pipes"]:
        made, shut = lowroof.pipe([tuple(p) for p in run], n["radius"], 6)
        skin, ends = skin + made, ends + shut
    for b in n["boxes"]:
        legs += blocks.box(b["s"], b["u"], b["z"])
    return [("round pipe", skin), ("pipe", ends), ("unit", legs)]
