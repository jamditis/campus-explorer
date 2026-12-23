"""The door on the hall's east side: a double glass door in a stepped moulding, in a plain slab of
stucco that is one with the plinth band, with a lantern on each side. Pure; pieces as in
facade/patchwork.py. `c` is the door's middle; `d` counts into the wall.
"""

from facade import masonry
from facade.patchwork import Piece, box

from . import curtain, walllamps
from .wingwall import WINGS


def _hoop(c, wide, narrow, foot, high, low):
    """Two legs and the beam over them, in one ring."""
    return [(c - wide, foot), (c - narrow, foot), (c - narrow, low), (c + narrow, low),
            (c + narrow, foot), (c + wide, foot), (c + wide, high), (c - wide, high)]  # fmt: skip


def wall(c, v, foot):
    """The pieces of the wall round the door and in it, and the rectangles that they fill:
    (pieces, holes over the plinth band's middle, holes under it, the band's gap)."""
    join, low, slab, rows = WINGS["wall"]["join"], WINGS["plinth"]["z"][0], v["slab"], v["mould"]
    h, (w, top) = slab["half"], (rows[0]["half"], rows[0]["top"])
    pieces = [
        Piece(box(c - h, c - w, low, slab["top"]), -slab["out"], "wall"),
        Piece(box(c + w, c + h, low, slab["top"]), -slab["out"], "wall"),
        Piece(box(c - w, c + w, top, slab["top"]), -slab["out"], "wall"),
    ]
    inner = [*rows[1:], {"half": v["head"]["half"], "top": v["head"]["z"][1]}]
    for a, b in zip(rows, inner, strict=True):
        ring = _hoop(c, a["half"], b["half"], foot, a["top"], b["top"])
        pieces.append(Piece(ring, -a["out"], "wall"))
    n, door = v["head"], v["door"]
    r, k, (z0, z1), z2 = n["half"], door["half"], door["z"], n["ledge"]
    pieces += [
        Piece(box(c - r, c + r, z2, n["z"][1]), -n["back"], "wall"),
        Piece(box(c - r, c + r, z1, z2), -n["out"], "wall"),
        Piece(box(c - r, c - k, foot, z1), -n["jamb"], "wall"),
        Piece(box(c + k, c + r, foot, z1), -n["jamb"], "wall"),
        Piece(box(c - k, c + k, foot, z0), -0.02, "stone"),
    ]
    e, front, leaf = door["frame"], door["front"], []
    for t in (1, -1):
        a = sorted((c + t * 0.006, c + t * (k - e)))
        pane = sorted(c + t * x for x in door["pane"])
        leaf.append(box(*a, z0 + 0.01, z1 - e))
        pieces += curtain.fill(leaf[-1], [box(*pane, *door["pane_z"])], front + 0.03, 0.03)
    pieces += curtain.fill(box(c - k, c + k, z0, z1), leaf, front, 0.0)[: -len(leaf)]
    over = [(c - h, c + h, join, slab["top"])]
    under = [(c - w, c + w, foot, low), (c - h, c + h, low, join)]
    return pieces, over, under, (c - h, c + h)


def fittings(line, c, v):
    """The lanterns, the door's handles and the small things beside it: ({key: faces}, rods)."""
    out, rods, d = {}, [], v["door"]
    for t in (1, -1):
        made, more = walllamps.lantern(
            line, c + t * v["lantern"]["at"], v["lantern"]["z"], v["lantern"]
        )
        rods += more
        for what, faces in made:
            out.setdefault(what, []).extend(faces)
        a, (z0, z1), front = c + t * d["handle"][0], d["handle"][1], d["front"] + 0.03
        grip = masonry.block(line, (a - 0.014, a + 0.014), (front - 0.075, front - 0.05), (z0, z1))
        for z in (z0 + 0.02, z1 - 0.04):
            grip += masonry.block(
                line, (a - 0.01, a + 0.01), (front - 0.055, front + 0.01), (z, z + 0.02)
            )
        out.setdefault("iron", []).extend(grip)
    boxes(out, line, c, v["boxes"])
    return out, rods


def boxes(out, line, c, rows):
    """Small boxes on the wall: [key, middle from `c`, height, half width, tall, from, to] with the
    last two as distances before the wall."""
    for what, x, z, half, tall, back, deep in rows:
        a = c + x
        faces = masonry.block(
            line, (a - half, a + half), (-deep, -back), (z - tall / 2, z + tall / 2)
        )
        out.setdefault(what, []).extend(faces)
