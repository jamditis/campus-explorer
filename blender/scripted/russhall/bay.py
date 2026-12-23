"""The baroque centre bay of Russ Hall's north front: its portal, balcony and gable have modules of
their own; here are the lanterns and the small tiled roof behind the gable.

Pure: `parts` gives [(label, [(material key, faces), ...], rods), ...]; faces are rings of (s, u, z)
in the building's frame that look out, rods are thin round bars (material key, radius, foot, head).
The numbers are in bay.json.
"""

import math

from facade import blocks, lowroof
from facade.lines import Line
from facade.masonry import block

from . import balcony, parapet, portal


def lanterns(p, line):
    """The two iron lanterns beside the portal: glass in a cage of six bars on an arm."""
    n, black, glass, rods = p["lanterns"], [], [], []
    (z0, z1), r, out = n["z"], n["radius"], n["out"]
    for e in (-1, 1):
        a, at = e * n["at"], line.at(e * n["at"], -out)
        skin, lids = blocks.turned(at, [(r - 0.022, z0 + 0.03), (r - 0.022, z1 - 0.05)], 6)
        glass += skin + lids
        for low, high in (
            (z0, z0 + 0.018),
            (z0 + 0.1, z0 + 0.12),
            (z1 - 0.05, z1 - 0.035),
            (z1 - 0.012, z1),
        ):
            skin, lids = blocks.turned(at, [(r, low), (r, high)], 6)
            black += skin + lids
        shape = [
            (0.012, n["tip"]),
            (0.026, n["tip"] + 0.05),
            (0.02, n["tip"] + 0.08),
            (r - 0.03, z0 + 0.002),
        ]
        skin, lids = blocks.turned(at, shape, 6)
        black += skin + lids
        for k in range(6):
            t = math.pi * k / 3
            s, u = at[0] + (r - 0.004) * math.cos(t), at[1] + (r - 0.004) * math.sin(t)
            rods.append(("black", 0.007, (s, u, z0), (s, u, z1)))
        h, z = n["box"]["half"], n["box"]["z"]
        black += block(line, (a - h, a + h), (-0.06, 0.01), z)
        black += block(line, (a - 0.02, a + 0.02), (-out, -0.05), (z0 + 0.07, z0 + 0.085))
    return [("_lanterns", [("black", black), ("lens", glass)], rods)]


def roof(b, r):
    """The small gabled roof behind the parapet, whose sides run into the main roof."""
    c, half, (u0, u1) = b["axis"], r["half"], r["u"]
    low, foot = r["ridge"] - half * r["slope"], r["foot"]
    ends = [[(c - half, u, foot), (c + half, u, foot), (c + half, u, low), (c, u, r["ridge"]),
             (c - half, u, low)]
            for u in (u0, u1)]  # fmt: skip
    a, d = ends
    tops = [[a[2], d[2], d[3], a[3]], [a[3], d[3], d[4], a[4]]]
    sides = [
        a,
        d[::-1],
        [a[0], d[0], d[1], a[1]],
        [a[1], d[1], d[2], a[2]],
        [a[4], d[4], d[0], a[0]],
    ]
    caps = lowroof.ridge(
        [(c, u1 - 0.02, r["ridge"]), (c, u0 + 0.3, r["ridge"])], 0.35, 0.1, 0.075, parts=4
    )
    skin = [f for cap in caps for f in cap[0]]
    shut = [f for cap in caps for f in (*cap[1], cap[2])]
    return [("_gable_roof", [("tile", tops + shut), ("wall", sides), ("round tile", skin)], [])]


def parts(b):
    line = Line((b["axis"], b["wall"]), 180)
    return [
        *portal.parts(b["portal"], line),
        *balcony.parts(b["portal"], line),
        *parapet.parts(b, line),
        *roof(b, b["gable_roof"]),
        *lanterns(b, line),
    ]
