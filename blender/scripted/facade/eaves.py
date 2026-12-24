"""The boxed eave of a tiled roof: a bent gutter at the lip, one board or more that step back and
down under it, and a soffit to the wall. Pure profiles, anticlockwise rings of (out, z) with `out`
from the roof's edge, for `blocks.strip` and `blocks.loop`.

An eave is a dict: `gutter` its two heights, `boards` [(place, foot, top), ...] from the outside in,
and `wall`, how far in the soffit ends and at what height.
"""

THICK = 0.035  # m, a board


def gutter(lip, z0, z1, wide=0.17, t=0.014):
    """The profile of a gutter with a bent front whose lip lies `lip` out."""
    back = lip - wide
    out = [(back, z0 + 0.02), (back + 0.02, z0), (lip - 0.05, z0), (lip, z0 + 0.06), (lip, z1)]
    out += [(lip - t, z1), (lip - t, z0 + 0.06 + t / 2), (lip - 0.05 - t / 2, z0 + t)]
    return [
        *out,
        (back + 0.02 + t / 2, z0 + t),
        (back + t, z0 + 0.02 + t / 2),
        (back + t, z1),
        (back, z1),
    ]


def boxed(n, foot):
    """What hangs under a roof whose own underside is at the level `foot`: [(key, how much longer
    than the path, so that no two end flush, profile)]."""
    boards, (inner, wall), out = n["boards"], n["wall"], []
    (first, _, top), (last, low, _) = boards[0], boards[-1]
    ring = [(inner, wall), (last - 0.034, low + 0.01), (last - 0.034, top), (inner, top)]
    out.append(("soffit", -0.02, ring))
    for (d, z0, z1), (e, _, _) in zip(boards, boards[1:], strict=False):
        ring = [(e - 0.04, z0 + 0.012), (d - 0.034, z0 + 0.012), (d - 0.034, z1 - 0.01)]
        out.append(("soffit", -0.04, [*ring, (e - 0.04, z1 - 0.01)]))
    z = foot  # under the gutter and in the gap behind it the roof's body is dark
    ring = [
        (first - 0.01, z - 0.02),
        (-0.13, z - 0.02),
        (-0.13, z + 0.01),
        (first - 0.01, z + 0.01),
    ]
    out.append(("soffit", -0.03, ring))
    ring = [(-0.13, z - 0.02), (0.015, z - 0.02), (0.015, z + 0.02), (-0.13, z + 0.02)]
    out.append(("frame", -0.03, ring))
    for d, z0, z1 in boards:
        out.append(("frame", 0.02, [(d - THICK, z0), (d, z0), (d, z1), (d - THICK, z1)]))
    return [*out, ("frame", 0.04, gutter(0.02, *n["gutter"]))]
