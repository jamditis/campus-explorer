"""What stands at CarParc Diem's two ways in for cars, on the north and on the south front, and the
gate and the fence in the open bay at the north-west corner.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out.
"""

from itertools import pairwise

from facade import blocks, plates
from facade.carved import Side

from . import towers


def clearance(way):
    """Four arms over a way in and the two white bars that hang from them."""
    face, o, z = way["face"], way["out"], way["z"]
    arms, bars, rods = [], [], []
    for u in way["arms"]:
        ends = [(face - o * 0.05, u, z + 0.04), (face + o * way["reach"], u, z + 0.04)]
        arms += plates.bar(ends, 0.08, 0.08)
        plate = sorted((face, face + o * 0.03))
        arms += blocks.box(plate, (u - 0.1, u + 0.1), (z - 0.1, z + 0.1))
    s = face + o * way["off"]
    for u0, u1 in way["bars"]:
        low, high = way["bar"]
        bars += blocks.box((s - 0.03, s + 0.03), (u0, u1), (low, high))
        for u in (v for v in way["arms"] if u0 < v < u1):
            rods.append(("rail", 0.012, (s, u, high - 0.01), (s, u, z)))
    return [("rail", arms), ("sign", bars)], rods


def yard(n):
    """The gate of two leaves and the fence beside it, black, before the open bay."""
    s, rails, out = n["s"], n["rails"], []
    for u in sorted({*n["gate"], *n["fence"]}):
        out += blocks.box((s - 0.04, s + 0.04), (u - 0.04, u + 0.04), (n["foot"], n["top"]))
    for stops in (n["gate"], n["fence"]):  # between the two one walks in
        for u0, u1 in zip(stops, stops[1:], strict=False):
            for z in rails:
                ends = [(s, u, z + 0.025) for u in (u0 + 0.02, u1 - 0.02)]
                out += plates.bar(ends, 0.05, 0.05)
    return out


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    out = []
    for name, way in zip(("north", "south"), plan["ways"], strict=True):
        out.append((f"_clearance_{name}", *clearance(way)))
    b, posts = plan["bollards"], []
    for s, u, z in b["at"]:
        r, top = b["radius"], z + b["high"]
        profile = [(r, z - 0.3), (r, top), (0.7 * r, top + 0.06), (0.15 * r, top + 0.085)]
        posts += [ring for faces in blocks.turned((s, u), profile, 10) for ring in faces]
    white = [ring for box in plan["stations"] for ring in blocks.box(*box)]
    posts += [ring for box in plan["yellow"] for ring in blocks.box(*box)]
    tubes = [("sign", 0.035, *ends) for way in plan["tubes"] for ends in pairwise(way)]
    out.append(("_bollards_UNVERIFIED", [("bollard", posts), ("sign", white)], tubes))
    door, wall, sign, lamp = plan["door"], plan["yard"]["wall"], plan["sign"], plan["lamp"]
    out.append(("_side_door", [("side_door", blocks.box(door["s"], door["u"], door["z"]))], []))
    south = Side(0.0, 270)
    made = towers.dome(south.line, south.a((lamp["u"], lamp["u"]))[0], lamp["z"], 0.17, 0.12)
    out.append(("_side_lamp", list(made.items()), []))
    studs = [
        ring
        for u in sign["studs"]
        for ring in blocks.box((-0.09, -0.05), (u - 0.06, u + 0.06), sign["stud"])
    ]
    board = blocks.box(sign["s"], sign["u"], sign["z"])
    out.append(("_sign_south", [("sign", board), ("rail", studs)], []))
    out.append(("_yard_gate", [("rail", yard(plan["yard"]))], []))
    out.append(("_yard_wall_UNVERIFIED", [("tan", blocks.box(*wall.values()))], []))
    return out
