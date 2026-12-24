"""Wooden windows put together as a joiner does: a casing on the wall, two sashes that slide one
behind the other, each with its stiles, rails and bars, a sill and a hood. Pure; places are (a, z)
on a wall as in lines.py, and every piece is a closed solid. The pane is the wall's own: a recess
in it."""

from .lowroof import bend, sweep
from .mass import upright


def bar(line, a, z, d):
    """A closed box on a wall between two values each of a, z and d."""
    return upright(line, [(a[0], z[0]), (a[1], z[0]), (a[1], z[1]), (a[0], z[1])], d)


def sash(line, a, z, d, lights, stile, muntin):
    """One sash: a frame `stile` wide round `lights` (across, up) panes, parted by thin bars that
    lie a little behind its face."""
    (a0, a1), (z0, z1), (d0, d1) = a, z, d
    faces = [
        *bar(line, (a0, a0 + stile), z, d),
        *bar(line, (a1 - stile, a1), z, d),
        *bar(line, (a0 + stile, a1 - stile), (z0, z0 + stile), d),
        *bar(line, (a0 + stile, a1 - stile), (z1 - stile, z1), d),
    ]
    across, up = lights
    x0, x1, y0, y1 = a0 + stile, a1 - stile, z0 + stile, z1 - stile
    half, thin = muntin / 2, (d0 + 0.008, d1)
    places = [x0 + (x1 - x0) * i / across for i in range(1, across)]
    for x in places:
        faces += bar(line, (x - half, x + half), (y0, y1), thin)
    for j in range(1, up):
        y = y0 + (y1 - y0) * j / up
        for x, w in zip(
            [x0, *(p + half for p in places)], [*(p - half for p in places), x1], strict=True
        ):
            faces += bar(line, (x, w), (y - half, y + half), thin)
    return faces


def casing(line, a, z, wide, out, lip=0.015):
    """The flat boards round an opening: two at its sides, one over it. They reach a `lip` over the
    opening's edges, as a stop for the sash."""
    d, top = (-out, 0.01), z[1] - lip
    return [
        *bar(line, (a[0] - wide, a[0] + lip), (z[0], top), d),
        *bar(line, (a[1] - lip, a[1] + wide), (z[0], top), d),
        *bar(line, (a[0] - wide, a[1] + wide), (top, z[1] + wide), d),
    ]


def ledge(line, a, z, profile):
    """A moulding along a wall between two values of `a` that returns to the wall at both ends:
    a sill or a hood. `profile` is an anticlockwise ring of (out, z over the height `z`)."""
    points = [line.at(a[0], 0.02), line.at(a[0]), line.at(a[1]), line.at(a[1], 0.02)]
    (x, y), w = line.outward(0), line.w
    ways = [(-w[0], -w[1]), (x, y), w]
    return sweep(bend(points, ways, [z] * 4), profile)
