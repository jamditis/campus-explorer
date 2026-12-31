"""Words as flat faces: outlines of the DejaVu faces that come with matplotlib."""

from contextlib import nullcontext
from functools import cache

from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapes import cdt

past = []  # (text, east, north) of the words that `write` set beyond an end of their wall

# What a shop's board says where nobody read the real one (made up, UNVERIFIED)
SHOPS = (
    "SHOES", "GRILL", "BAKERY", "CLEANERS", "BARBER", "FLOWERS", "DELI", "NAILS", "TAILOR",
    "HARDWARE", "JEWELRY", "PHARMACY", "OPTICIAN", "TRAVEL", "HAIR SALON", "GIFTS", "MARKET",
    "BOOKS", "INSURANCE", "COFFEE", "FABRICS", "PHOTO", "TOYS", "RECORDS",
)  # fmt: skip


def shop(x, y):
    """A word for the board of the shop at (x, y): always the same one there."""
    return SHOPS[(round(x) * 7 + round(y) * 13) % len(SHOPS)]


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


def fill(wall, s0, s1, z0, z1, mat, out, text=None, tall=0.5):
    """`text` in the middle of a board from s0 to s1 and z0 to z1, `tall` of its height at the
    most; a list is so many lines, the first with a little more of the height. Without a text the
    board gets a word that names no real shop, marked as a guess."""
    if isinstance(text, list) and len(text) > 1:
        cut = z1 - (z1 - z0) * 1.2 / (len(text) + 0.2)
        fill(wall, s0, s1, cut, z1, mat, out, text[0], tall)
        return fill(wall, s0, s1, z0, cut, mat, out, text[1:], tall)
    text = text[0] if isinstance(text, list) else text
    known = text is not None
    text = text if known else shop(*wall.at((s0 + s1) / 2, z0)[:2])
    high = min((z1 - z0) * tall, (s1 - s0) * 0.85 / max(word(text, 1.0)[1], 0.1))
    with nullcontext() if known else wall.m.inferred():
        write(wall, text, high, (s0 + s1) / 2, (z0 + z1 - high) / 2, mat, out)


def advert(wall, s0, s1, z0, z1, mat, out, lines):
    """A made-up poster of a billboard: a large line over a small one with a bar between them."""
    with wall.m.inferred():
        cut = z0 + (z1 - z0) * 0.42
        fill(wall, s0, s1, cut, z1, mat, out, lines[0], 0.6)
        wall.flat(s0 + 0.15 * (s1 - s0), s1 - 0.15 * (s1 - s0), cut - 0.05, cut + 0.05, mat, out)
        fill(wall, s0, s1, z0, cut, mat, out, lines[1], 0.42)
