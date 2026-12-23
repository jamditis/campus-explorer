"""The two round tables with white chairs on the roof terrace. Pure: faces are rings of (s, u, z)
that look out, rods are (material key, radius, foot, head)."""

import math

from facade import blocks
from facade.lines import Line
from facade.masonry import block


def _table(at, floor, t):
    """A round metal top on one leg with a round foot."""
    top, faces = floor + t["high"], []
    for shape in (
        [(t["radius"], top - 0.03), (t["radius"], top)],
        [(0.24, floor - 0.01), (0.22, floor + 0.03)],
    ):
        round_, ends = blocks.turned(at, shape, 20)
        faces += round_ + ends
    return faces, ("canopy", 0.035, (*at, floor + 0.01), (*at, top - 0.01))


def _chair(at, table, floor):
    """A chair that looks at its table: a seat, a back that leans a little and four thin legs."""
    way = math.degrees(math.atan2(table[1] - at[1], table[0] - at[0]))
    line = Line(at, way + 90)  # so that what lies behind the line lies away from the table
    seat = block(line, (-0.23, 0.23), (-0.23, 0.22), (floor + 0.42, floor + 0.45))
    back = [
        [(*line.at(a, d + lean), floor + z) for z, lean in ((0.47, 0.0), (0.84, 0.07))]
        for a in (-0.22, 0.22)
        for d in (0.2, 0.225)
    ]
    foot, head = ([back[k][h] for k in (0, 2, 3, 1)] for h in (0, 1))
    faces = [*seat, foot[::-1], head]
    faces += [[foot[k - 1], foot[k], head[k], head[k - 1]] for k in range(4)]
    legs = [
        ("rail", 0.011, (*line.at(a, d), floor - 0.01), (*line.at(a, d), floor + 0.43))
        for a in (-0.2, 0.2)
        for d in (-0.19, 0.18)
    ]
    legs += [
        ("rail", 0.011, (*line.at(a, 0.2), floor + 0.43), (*line.at(a, 0.225), floor + 0.6))
        for a in (-0.17, 0.17)
    ]
    return faces, legs


def seats(t, floor):
    """The furniture `t` on the terrace: ([(material key, faces), ...], rods)."""
    tops, chairs, rods = [], [], []
    for group in t["groups"]:
        faces, leg = _table(group["table"], floor, t)
        tops, rods = tops + faces, [*rods, leg]
        for at in group["chairs"]:
            faces, legs = _chair(at, group["table"], floor)
            chairs, rods = chairs + faces, rods + legs
    return [("canopy", tops), ("rail", chairs)], rods
