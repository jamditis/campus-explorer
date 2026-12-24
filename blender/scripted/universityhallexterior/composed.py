"""The parts of University Hall that a plan file tells whole by lists: storeyed blocks with their
windows (walls.py), tiled roofs with their eaves (roofs.py), beam ends, downpipes, mouldings along a
path and plain things (facade/fittings.py). Pure.

A plan has `parts`, {label: {what: [entries]}}, and the styles its entries name: window `kinds`,
`tiles`, `eaves` and `pipes`.
"""

from facade import blocks, fittings
from recreationexterior import cover

from . import eaves, roofs, walls


def _pipe(v, plan):
    """Downpipes on a wall `on`, a line between two points from left to right as seen."""
    line, _ = blocks.side(v["on"], 0)
    k = max((0, 1), key=lambda i: abs(line.w[i]))
    out = []
    for place in v["at"]:
        a = (place - line.start[k]) * line.w[k]
        out += eaves.downpipe(line, a, v["z"], plan["eaves"][v["eave"]], plan["pipes"])
    return {"frame": out}


def _arms(v, plan):
    """The beam ends under an eave whose tiles end over the line `along` at the height `z`."""
    e = plan["eaves"][v["eave"]]
    return {"soffit": eaves.arms(*v["along"], v["z"], e, v["ends"])}


def _band(v, _plan):
    """A moulding with a `profile` of (out, z) round a `ring` or along a `path`."""
    profile = [tuple(p) for p in v["profile"]]
    if "ring" in v:
        return {v["what"]: blocks.loop(v["ring"], profile)}
    return {v["what"]: blocks.strip(v["path"], profile)}


MAKES = {
    "blocks": lambda v, plan: walls.block(v, plan["kinds"]),
    "roofs": lambda v, plan: roofs.roof(v, plan["tiles"], plan["eaves"]),
    "downpipes": _pipe,
    "arms": _arms,
    "bands": _band,
}


def parts(plan):
    """[(label, [(material, faces)], rods)]."""
    out = []
    for label, told in plan["parts"].items():
        pieces = [MAKES[what](v, plan) for what in MAKES for v in told.get(what, ())]
        things, rods = fittings.part({k: v for k, v in told.items() if k not in MAKES})
        out.append((label, cover.merged(*pieces, things), rods))
    return out
