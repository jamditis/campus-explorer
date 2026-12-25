"""The building's round-headed openings: a flat raised band round the reveal, and either glass with
its bars or, in a blind arch, plain stucco. Pure; `n` is `arch` of design.json."""

import math

from facade import masonry, panes
from facade.patchwork import Piece, arc, arched, box

ROUND = 24  # pieces of a half circle


def opening(n, mid, blind=None):
    """The skin of such an opening round the place `mid`: its band, reveal and glass, or with
    `blind` the depth of the stucco in it."""
    r, w, (foot, crown), out = n["half"], n["half"] + n["band"], n["z"], []
    centre = (mid, crown - r)
    for side in (-1, 1):
        a0, a1 = sorted((mid + side * r, mid + side * w))
        out.append(Piece(box(a0, a1, foot, centre[1]), -n["out"], "wall"))
    ring = arc(centre, w, 0, 180, ROUND) + arc(centre, r, 180, 0, ROUND)
    out.append(Piece(ring, -n["out"], "wall"))
    inside = arched(mid - r, mid + r, foot, crown, ROUND)
    back = (
        Piece(inside, n["deep"], "glass", "wall") if blind is None else Piece(inside, blind, "wall")
    )
    return [*out, back], arched(mid - w, mid + w, foot, crown + n["band"], ROUND)


def glazing(n, line, mid):
    """The bars of a round-headed window: posts, glazing bars and the curved head."""
    r, (foot, crown), d = n["half"], n["z"], n["deep"]
    head = [(a, h) for a, h in reversed(arc((mid, crown - r), r + 0.005, 0, 180, ROUND))]
    o = {"a": (mid - r - 0.005, mid + r + 0.005), "foot": foot, "head": head}
    bars = {"bar": n["bar"], "d": (d - 0.07, d + 0.02), "pane": (d + 0.03, d + 0.04)}
    posts = [mid + a for a in n["posts"]]
    out = panes.window(line, o, bars, posts)["frame"]
    b = n["bead"] / 2
    for z in n["beads"]:
        reach = math.sqrt(r * r - max(0.0, z - crown + r) ** 2)
        out += masonry.block(
            line, (mid - reach, mid + reach), (d - 0.045, d + 0.01), (z - b, z + b)
        )
    return out
