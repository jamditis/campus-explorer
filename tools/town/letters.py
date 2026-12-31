"""Words as flat faces: outlines of the DejaVu faces that come with matplotlib."""

from functools import cache

from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapes import cdt

past = []  # (text, east, north) of the words that `write` set beyond an end of their wall


@cache
def word(text, height, bold=True, face="DejaVu Sans"):
    """Triangles [(x, y) * 3] of a line of text with capitals `height` high, its middle at 0, its
    foot on y = 0; and its width."""
    # only here: the kit and the tests of its other parts load without matplotlib (as in the CI)
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath

    font = FontProperties(family=face, weight="bold" if bold else "normal")
    path = TextPath((0, 0), text, size=10, prop=font)
    path.interpolation_steps = 1
    shape = Polygon()
    for ring in path.to_polygons(closed_only=True):
        if len(ring) > 3:  # a ring inside another is its hole
            shape = shape.symmetric_difference(Polygon(ring).buffer(0))
    shape = unary_union(shape).simplify(0.05)
    x0, _, x1, _ = shape.bounds
    k = height / 7.29  # the height of a capital at size 10
    tri = [[((x - (x0 + x1) / 2) * k, y * k) for x, y in t] for t in cdt_all(shape)]
    return tri, (x1 - x0) * k


def cdt_all(shape):
    return [t for g in getattr(shape, "geoms", [shape]) for t in cdt(g)]


def write(wall, text, height, s, z, mat, out=0.02, wide=1.0, **font):
    """`text` on a facade.Wall: its middle at s, its foot at z.
    `wide`: the letters' width beside their own. `font`: bold and face, as for `word`."""
    shape, long = word(text, height, **font)
    half = long * wide / 2
    if s - half < -0.05 or s + half > wall.len + 0.05:
        past.append((text, *wall.at(s, z, out)[:2]))
    for t in shape:
        wall.m.poly([wall.at(s + x * wide, z + y, out) for x, y in t], wall.mats[mat])
