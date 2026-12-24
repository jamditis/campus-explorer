"""The top storey of a gabled pavilion: walls over any outline, of which some run on through
the eave as a curved gable that stands free over the roof, with their windows; and the coping of cast stone
that follows the steps and curves of a gable. Pure; faces are rings of (s, u, z) that look out.
"""

from itertools import pairwise

from facade import blocks, moulding, patchwork
from facade.lines import grown
from facade.patchwork import Piece, around, box
from facade.relief import merged

from . import openings


def storey(v, plan):
    """{material: faces} of a storey between the heights `z` over the anticlockwise outline `ring`.
    Each of its `gables` has its `side`, by its place in the ring, the place `at` of its axis in the
    building's frame, how thick it is (`deep`), the left half of its `edge` as [from the axis, z]
    from the shoulder to the axis, its `openings` [kind, from the axis, z] and `sunk` rectangles
    [a0, a1, z0, z1, depth, material]. A dark joint parts the storey from the one below it."""
    ring, (low, high), gables = v["ring"], v["z"], {g["side"]: g for g in v["gables"]}
    lid, made = [], []
    for k in range(len(ring)):
        line, long = blocks.side(ring, k)
        if k not in gables:
            made.append({"wall": [_flat(line, box(0, long, low, high))]})
            lid.append((*ring[k], high))
            continue
        g = gables[k]
        a = place(line, g["at"])
        edge = [(a + x, z) for x, z in _whole(g["edge"])]
        top = [(edge[-1][0], high), *reversed(edge), (edge[0][0], high)]
        face = [(0, low), (long, low), (long, high), *top, (0, high)]
        made += [_front(line, a, face, g, plan["kinds"]), _back(line, top, g["deep"])]
        lid += [(*line.at(x, d), high) for x, d in _notch(top, g["deep"])]
        made.append(_coping(line, a, g))
    made.append({"wall": [[(*p, low) for p in reversed(ring)], lid]})
    core = blocks.shell(grown(ring, -0.05), low - 0.07, low + 0.03)
    return merged(*made, {"joint": [*core["wall"], *core["dark"]]})


def place(line, at):
    """A place in the building's frame, s or u, as a distance along a wall."""
    k = max((0, 1), key=lambda i: abs(line.w[i]))
    return (at - line.start[k]) * line.w[k]


def _whole(edge):
    return [*edge, *((-x, z) for x, z in reversed(edge) if x)]


def _flat(line, ring, d=0.0):
    return [(*line.at(a, d), z) for a, z in ring]


def _notch(top, deep):
    """The outline of the wall's top where the gable stands on it, from left to right."""
    a0, a1 = top[-1][0], top[0][0]
    return [(0, 0), (a0, 0), (a0, deep), (a1, deep), (a1, 0)]


def _front(line, a, face, g, kinds):
    pieces, holes = [], []
    for name, x, z in g["openings"]:
        some, outline = openings.opening(kinds[name], (a + x, z))
        pieces += some
        holes.append(outline)
    for a0, a1, z0, z1, d, what in g["sunk"]:
        holes.append(box(a + a0, a + a1, z0, z1))
        pieces.append(Piece(holes[-1], d, what, "wall"))
    return patchwork.skin(line, [*(Piece(r, 0.0, "wall") for r in around(face, holes)), *pieces])


def _back(line, top, deep):
    """The gable's back over the roof and its edge all round."""
    sides = [
        [(*line.at(q[0], 0), q[1]), (*line.at(p[0], 0), p[1]),
         (*line.at(p[0], deep), p[1]), (*line.at(q[0], deep), q[1])]
        for p, q in pairwise(top)
    ]  # fmt: skip
    return {"wall": [_flat(line, top[::-1], deep), *sides]}


def _coping(line, a, g):
    """The mouldings on both halves of the edge, from the shoulder, which they overhang, to the
    upright neck in the middle, whose side is the last step of the edge."""
    (first, *way, last), c = g["edge"][:-1], g["coping"]
    left = [(first[0] - c["over"], first[1]), *way, (last[0] + 0.02, last[1])]
    halves = [(a + x, z) for x, z in left], [(a - x, z) for x, z in reversed(left)]
    return {"trim": [f for path in halves for f in moulding.along(line, path, c["profile"])]}
