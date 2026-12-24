"""The small things on the walls of Dinallo Heights: lanterns, half-round lamps over the walks,
and boxes. Pure: `line` is a wall, `a` a place along it."""

from facade.lowroof import bend, sweep
from facade.masonry import block

DOME = [(-0.03, 0.0), (0.27, 0.0), (0.3, 0.09), (0.2, 0.2), (-0.03, 0.26)]


def lantern(line, a, z, wide=0.25, out=0.15):
    """An upright lantern: a dark back plate, a cap and a foot, and the white glass between them."""
    half, (z0, z1) = wide / 2, z
    span = a - half, a + half
    dark = block(line, (span[0] + 0.02, span[1] - 0.02), (-0.025, 0.02), (z0 + 0.02, z1 - 0.02))
    dark += block(line, span, (-out, 0.01), (z1 - 0.07, z1))
    dark += block(line, span, (-out, 0.01), (z0, z0 + 0.07))
    glass = block(
        line, (a - half + 0.04, a + half - 0.04), (0.025 - out, 0.0), (z0 + 0.05, z1 - 0.05)
    )
    return [("lamp", dark), ("lamp_glass", glass)]


def dome(line, a, z, wide=0.5):
    """A lamp in a dark half-round hood that shines down the wall."""
    points = [line.at(a - wide / 2), line.at(a + wide / 2)]
    return [("lamp", sweep(bend(points, [line.outward(a)]), [(o, z + h) for o, h in DOME]))]


def box(line, a, z, wide, out, what):
    return [(what, block(line, (a - wide / 2, a + wide / 2), (-out, 0.02), z))]
