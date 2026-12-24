"""The few shapes that both buildings are put together from: upright slabs on a wall that is told
its places by the frame's own numbers, roof sheets, gable boards and eaves. Pure; faces look out.
"""

from facade import blocks
from facade.gables import pitched, sheet
from facade.lines import Line
from facade.lowroof import bend, sweep
from facade.mass import upright

HEADINGS = {"south": 270, "north": 90, "east": 0, "west": 180}


def wall(face, at):
    """The wall that looks one way, at its place in the frame, and the sign of the frame's number
    along it: u on the south and north walls, s on the others."""
    start = (at, 0.0) if face in ("south", "north") else (0.0, at)
    return Line(start, HEADINGS[face]), 1 if HEADINGS[face] < 180 else -1


def slab(face, at, ring, deep):
    """A closed slab `deep` behind a wall's face, over an outline of (place, z)."""
    line, sign = wall(face, at)
    points = [(sign * p, z) for p, z in ring]
    turn = sum(
        p[0] * q[1] - q[0] * p[1] for p, q in zip(points, [*points[1:], points[0]], strict=True)
    )
    return upright(line, points if turn > 0 else points[::-1], (0.0, deep))


def plane(top, thick):
    """One plane of a roof between two values each of s and u, whose height changes along u."""
    (s0, s1), (u0, u1), (z0, z1) = top["s"], top["u"], top["z"]
    return sheet([[(s0, u0, z0), (s1, u0, z0), (s1, u1, z1), (s0, u1, z1)]], thick)


def ridge(n, thick):
    """A gable roof whose ridge runs along u. Its eaves start at `eave_from`, where the roof that it
    crosses ends; from there to the start of the ridge it stops under that roof."""
    (m, z), k, (u0, u1), v = n["ridge"], n["fall"], n["u"], n["eave_from"]
    half = (z - n["low"]) / k
    left = [(m - half, v, n["low"]), (m, u0, z), (m, u1, z), (m - half, u1, n["low"])]
    right = [(m, u0, z), (m + half, v, n["low"]), (m + half, u1, n["low"]), (m, u1, z)]
    return sheet([left, right], thick)


def boards(n):
    """The white boards along the edge of a gable roof and the soffit behind them."""
    line, sign = wall(n["face"], n["at"])
    o = n["out"]
    profile = [
        (-0.02, -0.07),
        (o - 0.03, -0.07),
        (o - 0.03, -0.2),
        (o, -0.2),
        (o, -0.004),
        (-0.02, -0.004),
    ]
    return pitched(line, (sign * n["apex"][0], n["apex"][1]), n["fall"], n["half"], profile)


def eave(n):
    """The soffit and the board of a level eave with its gutter."""
    line, sign = wall(n["face"], n["at"])
    a, b = sorted((sign * n["from"], sign * n["to"]))
    z, o = n["z"], n["out"]
    path = bend([line.at(a), line.at(b)], [line.outward(0)], [z, z])
    box = [(-0.02, -0.14), (o - 0.03, -0.14), (o - 0.03, -0.004), (-0.02, -0.004)]
    gutter = [
        (o - 0.028, -0.115),
        (o + 0.05, -0.115),
        (o + 0.09, -0.08),
        (o + 0.1, -0.01),
        (o + 0.085, -0.01),
        (o + 0.075, -0.07),
        (o + 0.045, -0.1),
        (o - 0.028, -0.1),
    ]
    return sweep(path, box) + sweep(path, gutter)


def bodies(plan):
    """The plain walls and the foot they stand on."""
    walls, stone, low = [], [], plan["stone"]
    for n in plan["bodies"]:
        walls += blocks.box(n["s"], n["u"], (low["top"], n["top"]))
        e = low["out"]
        # behind another body the foot starts inside that one's, so that no two lie in one plane
        s, u0 = (n["s"][0] - e, n["s"][1] + e), n["u"][0] + (e if n.get("joined") else -e)
        u = u0, n["u"][1] + e
        stone += blocks.box(s, u, (plan["foot"], low["top"]))
    for n in plan["gables"]:
        walls += slab(n["face"], n["at"], n["ring"], n["deep"])
    return walls, stone
