"""The President's House from outside: two steep gables of one height that cross, low rooms on the
west, a south wing with a gable of its own, two dormers and a white chimney. The scan gives the
roofs and the landing; the walls are plain but for the few openings that a source hints at. Pure;
faces are rings of (s, u, z) that look out.
"""

from facade import blocks, timbersash
from facade.gables import pitched, sheet

from . import shapes


def dormers(plan):
    """The two dormers of the east slope: plain bodies under small gable roofs."""
    n, white, trim, shingle = plan["dormers"], [], [], []
    z0, k, h = n["z"][0], n["fall"], n["half"]
    for m in n["at"]:
        top = n["ridge"] - 0.05
        eave = top - k * h
        ring = [(m - h, z0), (m + h, z0), (m + h, eave), (m, top), (m - h, eave)]
        white += shapes.slab("east", n["u"][0], ring, n["u"][1] - n["u"][0])
        r, a, b = n["roof"], n["front"], n["back"]
        low = n["ridge"] - k * r
        shingle += sheet([
            [(m - r, a, low), (m, a, n["ridge"]), (m, b, n["ridge"]), (m - r, b, low)],
            [(m, a, n["ridge"]), (m + r, a, low), (m + r, b, low), (m, b, n["ridge"])],
        ], 0.04)  # fmt: skip
        line, _ = shapes.wall("east", n["u"][0])
        o = n["u"][0] - a - 0.02
        board = [
            (-0.02, -0.05),
            (o - 0.025, -0.05),
            (o - 0.025, -0.15),
            (o, -0.15),
            (o, -0.004),
            (-0.02, -0.004),
        ]
        trim += pitched(line, (m, n["ridge"] - 0.04), k, r - 0.02, board)
    return white, trim, shingle


def chimney(c):
    (s0, s1), (u0, u1), (z0, z1) = c["s"], c["u"], c["z"]
    ring = [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]
    shaft = blocks.box((s0, s1), (u0, u1), (z0, z1 - 0.05))
    cap = blocks.loop(ring, [(-0.08, z1 - 0.2), (0.05, z1 - 0.2), (0.05, z1), (-0.08, z1)])
    hole = blocks.box((s0 + 0.06, s1 - 0.06), (u0 + 0.06, u1 - 0.06), (z1 - 0.06, z1 - 0.03))
    return [*shaft, *cap], hole


def window(face, at, n):
    """A window on a wall's face: `lights` sashes side by side in one flat casing over a sill. The
    pane lies before the wall, so the casing's depth makes the shadow."""
    line, sign = shapes.wall(face, at)
    a, z, count = sorted(sign * s for s in n["s"]), n["z"], n["lights"]
    bar, post = timbersash.bar, 0.12
    wide = (a[1] - a[0] - post * (count - 1)) / count
    trim = timbersash.casing(line, a, z, 0.1, 0.06)
    trim += bar(line, (a[0] - 0.13, a[1] + 0.13), (z[0] - 0.07, z[0] + 0.004), (-0.09, 0.012))
    for k in range(count):
        x = a[0] + k * (wide + post)
        trim += timbersash.sash(line, (x, x + wide), z, (-0.042, -0.004), (1, 2), 0.05, 0.05)
        if k:
            trim += bar(line, (x - post, x), (z[0], z[1] - 0.015), (-0.055, 0.011))
    return trim, bar(line, (a[0] + 0.01, a[1] - 0.01), (z[0] + 0.01, z[1] - 0.01), (-0.017, 0.013))


def windows(plan):
    made = {"trim": [], "glass": []}
    for n in plan["windows"]:
        for s in n["s"]:
            trim, pane = window(n["face"], n["at"], {**n, "s": s})
            made["trim"] += trim
            made["glass"] += pane
    return list(made.items())


def hood(n):
    """The flat hood over the middle of the east wall, on two plain beams."""
    (s0, s1), (u0, u1), (z0, z1) = n["s"], n["u"], n["z"]
    faces = blocks.box((s0, s1), (u0, u1), (z0, z1))
    for s in (s0 + 0.2, s1 - 0.3):
        faces += blocks.box((s, s + 0.1), (u0 + 0.12, u1 - 0.01), (z0 - 0.16, z0 + 0.02))
    return faces


def doors(plan):
    """The plain doors, each with a casing."""
    leaf, trim, dark = [], [], []
    for n in plan["doors"]:
        line, sign = shapes.wall(n["face"], n["at"])
        (a0, a1), z = sorted(sign * s for s in n["s"]), n["z"]
        trim += timbersash.casing(line, (a0, a1), z, 0.12, 0.07)
        dark += timbersash.bar(line, (a0, a1), z, (-0.034, 0.012))
        wide = (a1 - a0) / n["leaves"]
        for k in range(n["leaves"]):
            a = a0 + k * wide + 0.005, a0 + (k + 1) * wide - 0.005
            leaf += timbersash.bar(line, a, z, (-0.05, 0.0))
    return [("door", leaf), ("trim", trim), ("dark", dark)]


def landing(plan):
    """The stone floor between the two west rooms and its step."""
    return [f for s, u, z in plan["landing"] for f in blocks.box(s, u, (plan["foot"], z))]


def parts(plan):
    walls, stone = shapes.bodies(plan)
    white, trim, shingle = dormers(plan)
    roof = [f for n in plan["tops"] for f in shapes.plane(n, plan["sheet"])]
    roof += shapes.ridge(plan["cross"], plan["sheet"])
    shaft, hole = chimney(plan["chimney"])
    edges = [f for n in plan["boards"] for f in shapes.boards(n)]
    edges += [f for n in plan["eaves"] for f in shapes.eave(n)]
    return [
        ("_roof", [("shingle", [*roof, *shingle])], []),
        ("_chimney", [("trim", shaft), ("dark", hole)], []),
        ("_walls_UNVERIFIED", [("wall", walls), ("stone", stone)], []),
        ("_dormer_walls_UNVERIFIED", [("wall", white)], []),
        ("_boards_and_gutters_UNVERIFIED", [("trim", [*edges, *trim])], []),
        ("_windows_UNVERIFIED", windows(plan), []),
        ("_hood_UNVERIFIED", [("trim", hood(plan["hood"]))], []),
        ("_doors_UNVERIFIED", doors(plan), []),
        ("_west_landing", [("stone", landing(plan))], []),
    ]
