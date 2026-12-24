"""Signs whose outlines were read in a photograph: thin plates on a wall. Pure."""

from kassertheater.letters import plate

from .patchwork import around


def drawn(line, shapes, off, move=(0.0, 0.0)):
    """The `shapes` as closed plates between the two distances `off` from the wall `line`. A shape
    is its outline and the holes in it, anticlockwise rings of (a, z) in the wall's own metres;
    `move` shifts them."""
    out = []
    for outline, *holes in shapes:
        rings = [[(a, z + move[1]) for a, z in ring] for ring in around(outline, holes)]
        out += plate(line, min(a for a, _ in outline) + move[0], (0.0, 1.0), rings, off)
    return out
