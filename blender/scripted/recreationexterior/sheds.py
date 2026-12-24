"""The two tiled sheds against the east wall of the east hall. Pure; the frame is that hall's, the
roofs fall with s."""

from facade import blocks, cuteave

from . import cover


def parts(plan):
    return [(r["name"], _shed(plan, r), []) for r in plan["roofs"]]


def _block(ring, a, b):
    """The solid between u = a and u = b over an outline of (s, z), anticlockwise from the south."""
    low, high = ([(s, u, h) for s, h in ring] for u in (a, b))
    n = len(low)
    sides = [[low[i], high[i], high[(i + 1) % n], low[(i + 1) % n]] for i in range(n)]
    return [*sides, low, high[::-1]]


def _shed(plan, r):
    (u0, u1), (a, b), s0, s1 = r["u"], r["walls"], plan["wall"] - 0.25, r["to"]

    def z(s):
        return r["at_0"] - r["fall"] * s

    top = [(s0, u0, z(s0)), (s1, u0, z(s1)), (s1, u1, z(s1)), (s0, u1, z(s0))]
    far, drop = s1 - plan["over"], plan["thick"] - 0.01
    c = plan["base"]["top"] - 0.05
    walls = _block([(s0, c), (far, c), (far, z(far) - drop), (s0, z(s0) - drop)], a, b)
    e = plan["base"]["out"]
    base = blocks.box((s0, far + e), (a - e, b + e), (r["foot"], plan["base"]["top"]))
    e = {**plan["eave"], "fall": r["fall"]}
    boards = []
    for edge, side in ((u0, 1), (u1, -1)):  # the boards along both verges
        inner = edge + side * 0.04
        c0, c1 = sorted((edge + side * 0.005, inner))
        ends = ((s0, z(s0)), (s1 - 0.1, z(s1 - 0.1)))
        ring = [
            (s, h - d)
            for (s, h), d in zip((*ends, *ends[::-1]), (0.4, 0.4, 0.062, 0.062), strict=True)
        ]
        boards += _block(ring, c0, c1)
    edge = [((s1, u0, z(s1)), (s1, u1, z(s1)), (False, False))]
    eave = cuteave.along([(s1, u0 + 0.06), (s1, u1 - 0.06)], z(s1), e)
    return cover.merged(
        {"wall": walls, "base": base, "frame": boards},
        cover.laid([top], plan["thick"]),
        eave,
        cover.eave_tiles(edge, r["fall"], plan["tiles"]),
        cover.caps([(top[1], top[0]), (top[2], top[3])], plan["tiles"]),
    )
