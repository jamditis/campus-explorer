"""Words as flat faces: outlines of the DejaVu Sans face that comes with matplotlib."""

from functools import cache

from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapes import cdt


@cache
def word(text, height, bold=True):
    """Triangles [(x, y) * 3] of a line of text with capitals `height` high, its middle at 0, its
    foot on y = 0; and its width."""
    font = FontProperties(family="DejaVu Sans", weight="bold" if bold else "normal")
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


def write(wall, text, height, s, z, mat, out=0.02):
    """`text` on a facade.Wall: its middle at s, its foot at z."""
    for t in word(text, height)[0]:
        wall.m.poly([wall.at(s + x, z + y, out) for x, y in t], wall.mats[mat])
