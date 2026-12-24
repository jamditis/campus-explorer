"""The parts of University Hall that a plan file tells whole by lists: storeyed blocks with their
windows (walls.py), gabled and glazed top storeys (gabled.py, glazing.py), tiled roofs with their
eaves (roofs.py), beam ends, downpipes, mouldings along a path, the arcaded ground storey (bowed.py,
fronts.py), letters (lettering.py, facade/serifs.py), the stops of cut corners (stops.py), balls of
stone and plain things (facade/fittings.py). Pure.

A plan has `parts`, {label: {what: [entries]}}. The styles its entries name are those of styles.json
for the whole building: window `kinds`, `tiles`, `eaves` and `pipes`, one `base` and one `lantern`.
A part may hold `copies`: what stands alike in several places, told about a middle of its own.
"""

import json
import math
from pathlib import Path

from facade import blocks, fittings, serifs
from recreationexterior import cover
from sinatrahall.common import ball

from . import bowed, eaves, fronts, gabled, glazing, lettering, roofs, stops, walls

CUT = 0.006  # m: half a joint between two stones of a moulding
STYLES = json.loads(Path(__file__).with_name("styles.json").read_text(encoding="utf-8"))["styles"]


def _pipe(v, plan):
    """Downpipes on a wall `on`, a line between two points from left to right as seen."""
    line, _ = blocks.side(v["on"], 0)
    k = max((0, 1), key=lambda i: abs(line.w[i]))
    out = []
    for place in v["at"]:
        a = (place - line.start[k]) * line.w[k]
        style = plan["pipes"] | {k: v[k] for k in ("jog", "wide") if k in v}
        out += eaves.downpipe(line, a, v["z"], plan["eaves"][v["eave"]], style)
    return {"frame": out}


def _arms(v, plan):
    """The beam ends under an eave whose tiles end over the line `along` at the height `z`."""
    e = plan["eaves"][v["eave"]]
    return {"soffit": eaves.arms(*v["along"], v["z"], e, v["ends"])}


def _band(v, _plan):
    """A moulding with a `profile` of (out, z) round a `ring`, along a `path` or along a `front`
    between its two `ends`; a path may be `cut` into stones at distances along it."""
    profile = [tuple(p) for p in v["profile"]]
    if "cut" in v:
        wall = fronts.Bent(v["path"])
        cuts = [0.0, *(c + side * CUT for c in v["cut"] for side in (-1, 1)), wall.corners[-1]]
        ways = [fronts.path(wall, *ends) for ends in zip(cuts[::2], cuts[1::2], strict=True)]
        return {v["what"]: [f for way in ways for f in blocks.strip(way, profile)]}
    if "ring" in v:
        return {v["what"]: blocks.loop(v["ring"], profile)}
    if "front" in v:
        wall = fronts.front(v["front"])
        return {v["what"]: blocks.strip(fronts.path(wall, *map(wall.a, v["ends"])), profile)}
    return {v["what"]: blocks.strip(v["path"], profile)}


def _ball(v, _plan):
    """A ball of the radius `r` round the level `z` on its turned `foot`, (radius, z) going up."""
    foot = [tuple(p) for p in v["foot"]]
    skin, ends = ball(v["at"], v["z"], v["r"], foot, *v.get("parts", (8, 16)))
    return {"round " + v["what"]: skin, v["what"]: ends}


def _word(v, _plan):
    """A word of raised letters with serifs on a wall `on` between two distances along it."""
    line, _ = blocks.side(v["on"], 0)
    return {v["what"]: serifs.word(line, v["text"], v["a"], v["z"], v["off"])}


MAKES = {
    "blocks": lambda v, plan: walls.block(v, plan["kinds"]),
    "gabled": gabled.storey,
    "glazed": glazing.storey,
    "roofs": lambda v, plan: roofs.roof(v, plan["tiles"], plan["eaves"]),
    "downpipes": _pipe,
    "arms": _arms,
    "bands": _band,
    "bows": bowed.body,
    "bases": fronts.bases,
    "balls": _ball,
    "names": lettering.name,
    "words": _word,
    "stops": stops.stop,
}


def parts(plan):
    """[(label, [(material, faces)], rods)]."""
    plan = {**STYLES, **plan}
    return [(label, *_part(told, plan)) for label, told in plan["parts"].items()]


def _part(told, plan):
    """(pieces, rods) of one part, or of what it holds as `copies`."""
    pieces = [MAKES[what](v, plan) for what in MAKES for v in told.get(what, ())]
    lamps = [fronts.lanterns(v, plan) for v in told.get("lanterns", ())]
    lamps += [_copied(v, place, plan) for v in told.get("copies", ()) for place in v["at"]]
    things, rods = fittings.part(
        {k: v for k, v in told.items() if k not in {*MAKES, "lanterns", "copies"}}
    )
    pieces += [faces for faces, _ in lamps]
    return cover.merged(*pieces, things), [*rods, *(bar for _, bars in lamps for bar in bars)]


def _copied(v, place, plan):
    """What a plan entry tells about a middle of its own, set down at `place`: s, u and by how many
    degrees it is turned, against the clock. Outward in it is toward -u before it is turned."""
    s, u, turn = place
    x, y = math.cos(math.radians(turn)), math.sin(math.radians(turn))

    def put(p):
        return s + p[0] * x - p[1] * y, u + p[0] * y + p[1] * x, p[2]

    pieces, rods = _part({k: some for k, some in v.items() if k != "at"}, plan)
    made = [(key, [[put(p) for p in ring] for ring in faces]) for key, faces in pieces]
    return made, [(*rod[:2], *map(put, rod[2:4]), *rod[4:]) for rod in rods]
