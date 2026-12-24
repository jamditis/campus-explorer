"""The net behind home plate. It has no posts at the wall: a rope carries it, held by ropes from
the posts on the press box, and beside the stands it slopes down to the dugouts.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out.
"""

import math


def _panel(p, q, thick):
    """The net between two points of its rope, a thin sheet that closes."""
    (s0, u0, top0, foot0), (s1, u1, top1, foot1) = p, q
    long = math.dist((s0, u0), (s1, u1)) * 2 / thick
    ds, du = (u1 - u0) / long, (s0 - s1) / long  # to the right of the way from p to q
    plan = [(s0 + ds, u0 + du), (s1 + ds, u1 + du), (s1 - ds, u1 - du), (s0 - ds, u0 - du)]
    low = [(*at, z) for at, z in zip(plan, (foot0, foot1, foot1, foot0), strict=True)]
    high = [(*at, z) for at, z in zip(plan, (top0, top1, top1, top0), strict=True)]
    around = [[low[i], low[(i + 1) % 4], high[(i + 1) % 4], high[i]] for i in range(4)]
    return [low[::-1], high, *around]


def _hang(p, path, seams, stays):
    faces, rods = [], []
    for a, b in zip(path, path[1:], strict=False):
        faces += _panel(a, b, p["thick"])
        rods.append(("black", p["rope"], a[:3], b[:3]))
    rods += [("black", p["rope"] / 2, (s, u, foot), (s, u, top)) for s, u, top, foot in seams]
    rods += [("black", p["rope"], a, b) for a, b in stays]
    return [("net", faces)], rods


def parts(p):
    inferred = _hang(p, p["west"], p["seams_inferred"], p["stays_inferred"])
    return [
        ("", *_hang(p, p["net"], p["seams"], p["stays"])),
        ("_east", *_hang(p, p["east"], [], [])),
        ("_west_UNVERIFIED", *inferred),
    ]
