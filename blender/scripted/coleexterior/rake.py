"""Where the roof of the wing toward the Alumni Green ends beside the gable's block: the eave runs
on past the block's back corner, and its open end shows a metal board along the slope with a wooden
one under it. Pure; points are (a, u, z) of the eastern half, as in `cover`."""

from facade import lowroof

from . import roofs


def _solid(ring, near, far):
    """A closed bar with the outline `ring` of (a, z), anticlockwise as seen from the south."""
    return lowroof.tube([[(a, u, z) for a, z in ring] for u in (near, far)])


def _band(a, b, high, low, floor=None):
    """An outline between two depths under the tiles from `a` to `b`, never lower than `floor`."""

    def at(x, d):
        return x, roofs.plane("gable", x, 0.0) - d

    ring = [at(a, low), at(b, low), at(b, high), at(a, high)]
    if floor is not None and ring[1][1] < floor:
        turn = a + (ring[0][1] - floor) / roofs.ROOFS["slope"]
        ring[1:2] = [(turn, floor), (b, floor)]
    return ring


def end(v, edge):
    """{material key: faces}: the eave's end from the block's back `v["back"]` to the roof's own,
    with the tiles' lower edge at `edge`."""
    u0, u1, m, w = v["back"], roofs.ROOFS["ends"]["gable"], v["metal"], v["wood"]
    slab = _solid(_band(v["in"], edge, 0.0, v["thick"]), u0, u1 - 0.02)
    top = [f for f in slab if all(abs(z - roofs.plane("gable", a, u)) < 1e-9 for a, u, z in f)]
    inner = u1 - m["thick"]
    return {
        "tile": top,
        "wood": [
            *(f for f in slab if f not in top),
            *_solid(_band(v["in"], w["to"], *w["deep"], w["floor"]), inner - w["thick"], inner),
        ],
        "gutter": _solid(_band(v["in"], m["to"], *m["deep"]), inner, u1),
    }
