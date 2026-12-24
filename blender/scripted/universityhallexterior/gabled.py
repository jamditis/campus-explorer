"""The top storey of a gabled pavilion: walls over any outline, of which some run on through the
eave as a curved gable that stands free over the roof, with their windows; and the coping of cast
stone that follows the steps and curves of a gable. Pure; faces are rings of (s, u, z) looking out.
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
    [a0, a1, z0, z1, depth, material]; those of any other side begin with its number and have their
    places in the building's frame. The coping follows the edge from its point number `first` to the
    upright neck in the middle or, without a neck, right across. With `gap` a dark joint parts the
    storey from the one that ends a little below it."""
    ring, (low, high), gables = v["ring"], v["z"], {g["side"]: g for g in v["gables"]}
    lid, made = [], []
    for k in range(len(ring)):
        line, long = blocks.side(ring, k)
        if k not in gables:
            told = {"openings": (), "sunk": _sunk(line, v, k)}
            made.append(_front(line, 0, box(0, long, low, high), told, plan["kinds"]))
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
    if v.get("gap"):
        core = blocks.shell(grown(ring, -0.05), low - 0.07, low + 0.03)
        made.append({"joint": [*core["wall"], *core["dark"]]})
    return merged(*made)


def _sunk(line, v, k):
    """The sunk rectangles of a side without a gable, by distances along it."""
    return [
        [*sorted((place(line, p), place(line, q))), *rest]
        for side, p, q, *rest in v.get("sunk", ())
        if side == k
    ]


def place(line, at):
    """A place in the building's frame, s or u, as a distance along a wall."""
    k = max((0, 1), key=lambda i: abs(line.w[i]))
    return (at - line.start[k]) / line.w[k]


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
    """The mouldings on the edge, `over` its first point: on both halves up to the neck, whose
    side is the last step of the edge, or in one piece where the edge reaches the axis."""
    c = g["coping"]
    (x0, z0), *way = g["edge"][c.get("first", 0) :]
    left = [(x0 - c["over"], z0), *way]
    if way[-1][0]:
        left[-2:] = [(left[-2][0] + 0.02, left[-2][1])]
        halves = [(a + x, z) for x, z in left], [(a - x, z) for x, z in reversed(left)]
    else:
        halves = [[(a + x, z) for x, z in _whole(left)]]
    return {"trim": [f for path in halves for f in moulding.along(line, path, c["profile"])]}
