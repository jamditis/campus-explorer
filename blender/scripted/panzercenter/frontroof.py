"""The front pavilion's roof: dark red sheet metal in four slopes round a flat well, with a deep
fascia. Pure; `parts` as in front.py, the numbers are in frontroof.json."""

from facade import blocks, lowroof, seams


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
    roof = sheets(tops, p["soffit"], p["seams"])
    b, w, n, q = p["soffits"], p["well"], p["unit"], p["pipe"]
    ends = [(s0 + run - 0.02, u1), (s1 - run + 0.02, u1)]
    ring = [ends[0], *(q[:2] for q in (low[3], low[0], low[1], low[2])), ends[1]]
    gutter = blocks.strip(ring, p["gutter"])
    boards = blocks.box((s0 + b["in"], s1 - b["in"]), (u0 + b["in"], b["west"]), b["z"])
    ridge = blocks.loop([q[:2] for q in high], [(o, top + h) for o, h in p["ridge"]])
    foot = boards.pop(4)  # the level soffit; the sides are the boards behind the gutter
    spout = [("fascia", q["radius"], a, c) for a, c in zip(q["way"], q["way"][1:], strict=False)]
    e = w["reach"]
    floor = blocks.box(
        (high[0][0] - e, high[1][0] + e), (high[0][1] - e, w["west"]), (w["under"], w["z"])
    )
    unit = blocks.box(n["s"], n["u"], (w["z"] - 0.05, n["top"]))
    return [
        ("", [*roof, ("fascia", [*gutter, *boards, *ridge]), ("soffit", [foot])], spout),
        ("_well", [("membrane", floor)], []),
        ("_well_unit_UNVERIFIED", [("unit", unit)], []),
    ]
