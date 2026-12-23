"""The front pavilion's roof: dark red sheet metal round three sides of a flat well that is open
toward the gymnasium, with white walls round the well and a deep fascia. Pure; `parts` as in
front.py, the numbers are in frontroof.json."""

import math

from facade import blocks, lowroof, seams
from facade.masonry import prism


def sheets(tops, soffit, g):
    """A roof of flat sheets with their seams, closed down to its soffit."""
    sides, under = lowroof.body(tops, soffit)
    ribs = [r for t in tops for r in seams.ribs(t, g["pitch"], g["wide"], g["high"], g["short"])]
    return [("sheet", [*tops, *ribs]), ("fascia", sides), ("soffit", under)]


def parts(p):
    e, run = p["eave"], p["run"]
    (s0, s1), (u0, u1), z = e["s"], e["u"], e["z"]
    top = z + p["slope"] * run
    low = [(s0, u0, z), (s1, u0, z), (s1, u1, z), (s0, u1, z)]
    high = [
        (s0 + run, u0 + run, top), (s1 - run, u0 + run, top),
        (s1 - run, u1 - run, top), (s0 + run, u1 - run, top),
    ]  # fmt: skip
    legs = [(s1 - run, u1, z), (s0 + run, u1, z)]  # where the well parts the west slope
    tops = [
        [low[0], low[1], high[1], high[0]],
        [low[1], low[2], high[2], high[1]],
        [low[2], legs[0], high[2]],
        [legs[1], low[3], high[3]],
        [low[3], low[0], high[0], high[3]],
    ]
    roof = dict(sheets(tops, p["soffit"], p["seams"]))
    b, w, q = p["soffits"], p["well"], p["pipe"]
    ends = [(s0 + run - 0.02, u1), (s1 - run + 0.02, u1)]
    ring = [ends[0], *(q[:2] for q in (low[3], low[0], low[1], low[2])), ends[1]]
    gutter = blocks.strip(ring, p["gutter"])

    def inside(face):
        return all(
            s0 + run - 0.01 < s < s1 - run + 0.01 and u > u0 + run - 0.01 for s, u, _ in face
        )

    walls = [face for face in roof["fascia"] if inside(face)]
    fascia = [face for face in roof["fascia"] if not inside(face)]
    a, c, d = s0 + b["in"], s1 - b["in"], u0 + b["in"]  # the boards lie under the slopes only
    e, f, west = s0 + run - 0.05, s1 - run + 0.05, u0 + run + 0.4
    boards = [(a, d), (c, d), (c, b["west"]), (f, b["west"]), (f, west), (e, west), (e, b["west"])]
    boards = prism([*boards, (a, b["west"])], *b["z"])
    foot = boards.pop()  # the level soffit; the sides are the boards behind the gutter
    ridge = blocks.strip([high[k][:2] for k in (3, 0, 1, 2)], [(o, top + h) for o, h in p["ridge"]])
    hips = [(low[0], high[0]), (low[1], high[1]), (low[2], high[2]), (low[3], high[3])]
    hips += [(legs[0], high[2]), (legs[1], high[3])]
    caps = [("sheet", p["hip"], x, y) for x, y in hips]
    spout = [("fascia", q["radius"], x, y) for x, y in zip(q["way"], q["way"][1:], strict=False)]
    k = w["reach"]
    floor = blocks.box(
        (high[0][0] - k, high[1][0] + k), (high[0][1] - k, w["west"]), (w["under"], w["z"])
    )
    skin = [("sheet", roof["sheet"]), ("fascia", [*fascia, *gutter, *boards, *ridge])]
    skin += [("soffit", [*roof["soffit"], foot]), ("white_wall", walls)]
    return [
        ("", skin, [*caps, *spout]),
        ("_well", [("membrane", floor)], []),
        ("_well_unit", *_unit(p["unit"], w["z"])),
    ]


def _unit(n, z):
    """The cooling unit in the well: two fans in its top, a dark grille in the south and a mast."""
    top, r = n["top"], n["fan"]
    turn = [2 * math.pi * k / 20 for k in range(20)]
    dark = [
        face
        for s, u in n["fans"]
        for face in prism(
            [(s + r * math.cos(t), u + r * math.sin(t)) for t in turn], top - 0.05, top + 0.02
        )
    ]
    (s0, _), (u0, u1) = n["s"], n["u"]
    dark += blocks.box((s0 - 0.02, s0 + 0.05), (u0 + 0.08, u1 - 0.08), (z + 0.35, top - 0.35))
    s, u, high = n["mast"]
    body = blocks.box(n["s"], n["u"], (z - 0.05, top))
    return [("white", body), ("iron", dark)], [("iron", 0.03, (s, u, z), (s, u, high))]
