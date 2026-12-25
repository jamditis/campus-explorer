"""The practice cage beside the lot below the ball park: two lanes of carpet under one frame of
three beams on six posts, closed by nets.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out. s runs across the lanes and u along them.
"""

from facade import blocks
from softballground.field import sheet

SAG = 0.05  # metres the nets hang below the beams


def cage(p):
    out = {"black": [], "pole": [], "net": []}
    (s0, s1), along, top, over = p["across"], p["along"], p["top"], p["over"]
    for u in along:
        for s in (s0, s1):
            skin, ends = blocks.turned((s, u), [(0.06, p["foot"]), (0.05, top)], 6)
            out["black"] += [*skin, *ends]
        out["pole"] += blocks.box((s0 - over, s1 + over), (u - 0.05, u + 0.05), (top, top + 0.1))
    low, high, u0, u1 = p["floor"], top - SAG, along[0], along[-1]
    walls = [((s0, u0), (s1, u0)), ((s1, u0), (s1, u1)), ((s1, u1), (s0, u1)), ((s0, u1), (s0, u0))]
    walls.append(((p["middle"], u0), (p["middle"], u1)))
    for a, b in walls:
        out["net"] += sheet((*a, low, high), (*b, low, high), 0.012)
    roof = [(s0, u0, high), (s1, u0, high), (s1, u1, high), (s0, u1, high)]
    out["net"] += [roof, [(s, u, z - 0.012) for s, u, z in roof[::-1]]]
    return [("", list(out.items()), [])]
