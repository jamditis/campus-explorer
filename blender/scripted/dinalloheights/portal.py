"""The portal of the west link: a white block before the wall with a cornice, a hollow parapet and a
plinth course, a round arch with a half-round window over a transom, a double door below, and a
lantern at each side. Pure; places in the panel are (a, z) on the block's front."""

from facade import blocks
from facade.masonry import block
from facade.outline import Outline
from facade.patchwork import Piece, arc, around, box
from facade.relief import Patch

from . import lamps

STEP = 0.1  # m: the strip of wall under the threshold


def parts(plan):
    ring, (foot, top) = plan["ring"], plan["z"]
    body = Outline(ring, (foot, top), {"front": 0, "south": 1, "north": 3})
    line, o = body.line("front"), plan["opening"]
    middle = body.a("front", o["at"])[0]
    pieces = panel(o, middle)
    edge = o["moulding"][1] + 0.05
    places = o["at"] - edge, o["at"] + edge
    for side, k in body.names.items():  # the foot of the block is tan, like that of the link
        long = blocks.side(ring, k)[1]
        body.patches[side] = [Patch(0.0, long, foot, plan["tan"], 0.0, "tan")]
    body.panel("front", places, (o["sill"] - STEP, o["spring"] + edge), pieces)
    lights = {}
    for at in plan["lanterns"]["at"]:
        for key, faces in lamps.lantern(line, body.a("front", at)[0], plan["lanterns"]["z"]):
            lights.setdefault(key, []).extend(faces)
    path, jamb, b = [ring[3], *ring[:3]], o["moulding"][1], plan["parapet"]["back"]
    west, east = (
        (path[0], path[1], (o["at"] - jamb, ring[0][1])),
        ((o["at"] + jamb, ring[0][1]), *path[2:]),
    )
    behind = [
        (s + (b if k < 2 else -b), u + (b if k in (1, 2) else 0)) for k, (s, u) in enumerate(path)
    ]
    mouldings = [
        *blocks.strip(path, plan["cornice"]),
        *blocks.strip(behind, plan["parapet"]["profile"]),
        *blocks.strip(west, plan["plinth"]),
        *blocks.strip(east, plan["plinth"]),
    ]
    p, rods = plan["pulls"], []
    for e in (-1, 1):
        a, back = middle + e * p["off"], o["door"]["back"]
        low, high = ((*line.at(a, back - p["out"]), z) for z in p["z"])
        rods.append(("steel", p["radius"], low, high))
        rods += [("steel", p["radius"], q, (*line.at(a, back + 0.01), q[2])) for q in (low, high)]
    return [
        (
            "_walls",
            [*body.faces("wall", "wall").items(), ("bronze", mullions(line, middle, o))],
            rods,
        ),
        ("_mouldings", [("wall", mouldings)], []),
        ("_lanterns", [*lights.items()], []),
    ]


def panel(o, m):
    """The pieces of the front round and in the arch."""
    foot, spring, r = o["sill"], o["spring"], o["radius"]
    inner, outer, out = o["moulding"]
    n = 24

    def round_(radius, turned=False):
        points = arc((m, spring), radius, 0, 180, n)
        return points[::-1] if turned else points

    e = outer + 0.05
    beside = [(m + outer, foot), (m + e, foot), (m + e, spring + e), (m - e, spring + e)]
    beside += [(m - e, foot), (m - outer, foot), *round_(outer, True)]
    band = [(m + inner, foot), (m + outer, foot), *round_(outer)]
    band += [(m - outer, foot), (m - inner, foot), *round_(inner, True)]
    fan, bar, door = o["fan"], o["fan"]["bar"], o["door"]
    glass = [(m - r + bar, spring + bar), (m + r - bar, spring + bar)]
    head = [p for p in round_(r - bar) if p[1] > spring + bar + 0.02]
    glass += head
    frame_low = [(m - r, spring), (m + r, spring), *round_(r)[1:-1]]
    step = box(m - e, m + e, foot - STEP, foot)
    pieces = [Piece(step, 0.0, "wall"), Piece(beside, 0.0, "wall"), Piece(band, -out, "wall")]
    pieces += _ringed(frame_low, glass, fan["back"])
    pieces.append(Piece(glass, fan["back"] + 0.02, "glass", "bronze"))
    pieces.append(Piece(box(m - r, m + r, door["head"], spring), o["transom"], "wall"))
    half, stile = door["gap"] / 2, door["stile"]
    low, high = foot + door["kick"], door["head"] - door["rail"]
    panes = [box(m - r + stile, m - half, low, high), box(m + half, m + r - stile, low, high)]
    whole = box(m - r, m + r, foot, door["head"])
    pieces += _ringed(whole, panes, door["back"], "door")
    pieces += [Piece(p, door["back"] + 0.03, "glass", "door") for p in panes]
    return pieces


def _ringed(whole, holes, back, what="bronze"):
    holes = holes if isinstance(holes[0], list) else [holes]
    return [Piece(ring, back, what, "wall") for ring in around(whole, holes)]


def mullions(line, m, o):
    """The upright bars before the half-round window."""
    fan, r, out = o["fan"], o["radius"], []
    for v in fan["bars"]:
        top = (r**2 - v**2) ** 0.5 - fan["bar"] / 2
        z = o["spring"] + fan["bar"] / 2, o["spring"] + top
        out += block(
            line, (m + v - 0.02, m + v + 0.02), (fan["back"] - 0.012, fan["back"] + 0.05), z
        )
    return out
