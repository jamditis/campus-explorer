"""What stands at the ways into the station's parking deck: the red canopy round the clock tower's
foot, the lamps and boards over the lanes, the guides of the
rolling grilles, and the gates, ticket machines and bollards beside them.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out.
"""

import math

from facade import blocks, plates, seams, words
from facade.carved import Side
from facade.plainletters import SHAPES

from . import roof


def canopy(c):
    """A lean-to of sheet metal along the tower's north side and round its corner."""
    out, (low, high) = c["out"], c["edge"]
    profile = [(0.0, low), (out, low), (out, high), (0.0, c["wall"])]
    made = blocks.strip([tuple(p) for p in c["path"]], profile)
    (s1, u1), (s0, _), (_, u0) = c["path"]
    north = [
        (s1, u1 + out, high),
        (s0 - out, u1 + out, high),
        (s0, u1, c["wall"]),
        (s1, u1, c["wall"]),
    ]
    west = [
        (s0 - out, u1 + out, high),
        (s0 - out, u0, high),
        (s0, u0, c["wall"]),
        (s0, u1, c["wall"]),
    ]
    for slope in (north, west):
        made += seams.ribs(slope, c["pitch"], *c["rib"], 0.05)
    b, rods = c["brackets"], []
    for s in b["north"]:
        rods.append(("frame", 0.03, (s, u1 - 0.02, b["low"]), (s, u1 + 0.8 * out, low + 0.01)))
    for u in b["west"]:
        rods.append(("frame", 0.03, (s0 + 0.02, u, b["low"]), (s0 - 0.8 * out, u, low + 0.01)))
    return [("roof", made)], rods


def wall_lamps(plan):
    """Box lamps on the wall over the middle of each way in for cars."""
    n, body, lens = plan["wall_lamp"], [], []
    for heading, face, c, z in plan["wall_lamps"]:
        side = Side(face, heading)
        a = side.a((c - n["half"], c + n["half"]))
        for into, d, y in ((body, (-n["out"], 0.01), (z, z + n["high"])),
                           (lens, (-n["out"] + 0.05, -0.05), (z - 0.03, z))):  # fmt: skip
            p, q = side.line.at(a[0], d[0]), side.line.at(a[1], d[1])
            into += blocks.box(*(sorted(v) for v in zip(p, q, strict=True)), y)
    return [("steel", body), ("lens", lens)]


def _on_wall(side, ends, d, z):
    """A box on a front between two places, two depths behind its face and two heights."""
    (a0, a1), (d0, d1) = side.a(ends), d
    p, q = side.line.at(a0, d0), side.line.at(a1, d1)
    return blocks.box(*(sorted(v) for v in zip(p, q, strict=True)), z)


def boards(plan):
    """Black boards over the ways in, one of them with raised white letters."""
    black, white = [], []
    for b in plan["boards"]:
        side, (z0, z1) = Side(b["face"], b["heading"]), b["z"]
        black += _on_wall(side, b["at"], (-0.04, 0.01), b["z"])
        if "text" in b:
            a0, a1 = side.a(b["at"])
            each, z = (a1 - a0 - 0.1) / len(b["text"]), (z0 + 0.05, z1 - 0.05)
            for k, c in enumerate(b["text"]):
                a = a0 + 0.06 + k * each
                if c != " ":
                    white += words.word(
                        SHAPES, side.line, (a, a + each - 0.02), z, (0.04, 0.06), c, 0
                    )
    return [("lamp", black), ("white", white)]


def guides(plan):
    """The steel guides of the rolling grilles, in both reveals of the ways north."""
    g, out = plan["guides"], []
    side = Side(g["face"], g["heading"])
    for c0, c1 in g["at"]:
        for ends in ((c0 - 0.02, c0 + g["wide"]), (c1 - g["wide"], c1 + 0.02)):
            out += _on_wall(side, ends, g["d"], g["z"])
    return [("steel", out)]


def cameras(plan):
    """Small white cameras on short arms beside the ways north."""
    c, out = plan["cameras"], []
    side = Side(c["face"], c["heading"])
    for s, z in c["at"]:
        out += _on_wall(side, (s - 0.03, s + 0.03), (-0.2, 0.01), (z + 0.13, z + 0.19))
        out += _on_wall(side, (s - 0.07, s + 0.07), (-0.32, -0.1), (z, z + 0.13))
    return [("white", out)]


def gates(plan):
    """Blue posts with a white arm each, lowered across its lane."""
    n, posts, arms = plan["gate"], [], []
    h, (thick, high) = n["half"], n["arm"]
    for g in plan["gates"]:
        (s, u), z, (s1, u1) = g["at"], g["z"], g["to"]
        posts += blocks.box((s - h, s + h), (u - h, u + h), (z - 0.4, z + n["high"]))
        long, y = math.dist((s, u), (s1, u1)), z + n["over"]
        x, v = (s1 - s) / long, (u1 - u) / long
        foot = (s + v * (h + thick), u - x * (h + thick), y)  # beside the post, not in it
        arms += plates.bar([foot, (s1 + v * (h + thick), u1 - x * (h + thick), y)], thick, high)
        hub = foot[0], foot[1]
        arms += blocks.box(
            *(sorted((c - 0.05, c + 0.05)) for c in (hub[0] - v * thick, hub[1] + x * thick)),
            (y - high - 0.03, y + 0.03),
        )
    return [("blue", posts), ("white", arms)]


def machines(plan):
    out = []
    for key, places in plan["machines"].items():
        faces = []
        for s, u, z, h, high in places:
            faces += blocks.box((s - h, s + h), (u - 0.8 * h, u + 0.8 * h), (z - 0.4, z + high))
        out.append((key, faces))
    return out


def parts(plan):
    return [
        ("_canopy", *canopy(plan["canopy"])),
        ("_wall_lamps", wall_lamps(plan), []),
        ("_boards", boards(plan), []),
        ("_grille_guides", guides(plan), []),
        ("_cameras_UNVERIFIED", cameras(plan), []),
        ("_gates_UNVERIFIED", gates(plan), []),
        ("_machines_UNVERIFIED", machines(plan), []),
        ("_bollards", roof.bollards(plan["bollards"], "bollard"), []),
    ]
