"""Ribbed metal sheets on upright walls: a rib between every two pans. Pure; faces are rings of
(s, u, z) that look out."""

from .lines import steps


def ribs(line, a, z, pitch, wide, out, d=0.0, keep=lambda _a: True):
    """The ribs of a wall between two values of `a` as closed three-sided bars, `wide` at the foot
    and standing `out` from the sheet, whose face lies `d` behind the line. `z` gives the foot and
    the head at a place along the wall; `keep` says where there is a rib."""
    spots = steps(a[0], a[1], pitch)
    faces = []
    for p, q in zip(spots, spots[1:], strict=False):
        mid = (p + q) / 2
        if not keep(mid):
            continue
        corners = ((mid - wide / 2, d + 0.004), (mid, d - out), (mid + wide / 2, d + 0.004))
        low, high = ([(*line.at(x, e), z(x)[k]) for x, e in corners] for k in (0, 1))
        faces += [low[::-1], high]
        faces += [[low[i], low[(i + 1) % 3], high[(i + 1) % 3], high[i]] for i in range(3)]
    return faces
