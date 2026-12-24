"""The electronic message sign on the island at Valley Road: a white block whose front opens under a
flat arch round a dark screen. Pure."""

import math

from facade import masonry
from facade.lines import Line
from facade.patchwork import Piece, box, skin


def _over(a0, a1, spring, crown, parts):
    """The points of a flat arch from its right end to its left one."""
    half, rise = (a1 - a0) / 2, crown - spring
    r = (half * half + rise * rise) / (2 * rise)
    turn = math.asin(half / r)
    points = []
    for i in range(parts + 1):
        t = turn * (1 - 2 * i / parts)
        points.append((a0 + half + r * math.sin(t), crown - r + r * math.cos(t)))
    return points


def parts(plan):
    b, o, n = plan["body"], plan["opening"], plan["screen"]
    line, foot = Line(b["at"], b["degrees"]), b["foot"]
    (a0, a1), sill = o["a"], o["sill"]
    arch = _over(a0, a1, o["spring"], o["crown"], o["parts"])
    middle = min(arch, key=lambda p: abs(p[0] - (a0 + a1) / 2))
    k, top = arch.index(middle), [tuple(p) for p in b["top"]]
    peak = max(range(len(top)), key=lambda i: (top[i][1], -abs(top[i][0] - middle[0])))
    peak_at = (middle[0], top[peak][1])
    left = [p for p in top if p[0] < peak_at[0]]
    right = [p for p in top if p[0] > peak_at[0]]
    long = b["long"]
    pieces = [
        [(0, foot), (long, foot), (long, sill), (0, sill)],
        [(0, sill), (a0, sill), *arch[k:][::-1], peak_at, *left[::-1]],
        [(a1, sill), (long, sill), *right[::-1], peak_at, *arch[: k + 1][::-1]],
    ]
    back = [(a0, sill), (a1, sill), *arch]
    made = [Piece(p, 0.0, "wall") for p in pieces] + [Piece(back, o["deep"], "recess", side="wall")]
    faces = skin(line, made, b["thick"])
    m = n["frame"]
    (s0, s1), (z0, z1) = n["a"], n["z"]
    rings = [Piece(r, 0.0, "case") for r in (
        [(s0, z0), (s1, z0), (s1 - m, z0 + m), (s0 + m, z0 + m)],
        [(s1, z0), (s1, z1), (s1 - m, z1 - m), (s1 - m, z0 + m)],
        [(s1, z1), (s0, z1), (s0 + m, z1 - m), (s1 - m, z1 - m)],
        [(s0, z1), (s0, z0), (s0 + m, z0 + m), (s0 + m, z1 - m)],
    )]  # fmt: skip
    rings.append(Piece(box(s0 + m, s1 - m, z0 + m, z1 - m), 0.02, "screen", side="case"))
    ahead = Line(line.at(0, n["d"][0]), b["degrees"])
    screen = skin(ahead, rings, n["d"][1] - n["d"][0], back="case")
    slab = plan["plinth"]
    plinth = masonry.block(
        line,
        (-slab["out"], long + slab["out"]),
        (-slab["out"], b["thick"] + slab["out"]),
        (foot + 0.05, slab["top"]),
    )
    return [
        ("message_sign_UNVERIFIED", [*faces.items(), ("base", plinth)], []),
        ("message_sign_screen_UNVERIFIED", list(screen.items()), []),
    ]
