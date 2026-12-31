"""Words as flat faces: outlines of the DejaVu faces that come with matplotlib."""

from functools import cache

from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapes import cdt

past = []  # (text, east, north) of the words that `write` set beyond an end of their wall

trades = []  # [east, north, word] of each shop on the map (the place's trades.json)
drawn = {}  # {(east, north) of a board that nobody read: whether the map has its trade}


def trade(wall, s0, s1, z):
    """The trade of the shop that the map has behind a board, or None. The map's point stands in the
    shop or on the pavement before its door."""
    (x, y), (e, n) = wall.at((s0 + s1) / 2, z, 0)[:2], wall.at((s0 + s1) / 2, z, 1)[:2]
    e, n, found = e - x, n - y, []
    for east, north, says in trades:
        out = (east - x) * e + (north - y) * n
        aside = abs((east - x) * n - (north - y) * e)
        if -8 < out < 3 and aside <= (s1 - s0) / 2:
            found.append((aside, says))
    drawn[round(x, 1), round(y, 1)] = bool(found)
    return min(found)[1] if found else None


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
    board gets the trade that the map has there, else strokes."""
    if isinstance(text, list) and len(text) > 1:
        cut = z1 - (z1 - z0) * 1.2 / (len(text) + 0.2)
        fill(wall, s0, s1, cut, z1, mat, out, text[0], tall)
        return fill(wall, s0, s1, z0, cut, mat, out, text[1:], tall)
    text = text[0] if isinstance(text, list) else text
    text = text or trade(wall, s0, s1, z0)
    if not text:
        return strokes(wall, s0, s1, z0, z1, mat, out, tall)
    high = min((z1 - z0) * tall, (s1 - s0) * 0.85 / max(word(text, 1.0)[1], 0.1))
    write(wall, text, high, (s0 + s1) / 2, (z0 + z1 - high) / 2, mat, out)


def strokes(wall, s0, s1, z0, z1, mat, out, tall=0.5):
    """A line of writing that nobody read: thin upright strokes in groups like words, most as high
    as small letters, some as high as capitals."""
    high = min((z1 - z0) * tall * 0.8, (s1 - s0) / 5)
    x, y = wall.at(s0, z0)[:2]
    seed, step = round(x) * 7 + round(y) * 13, high * 0.34
    line, room = [], min(int((s1 - s0) * 0.8 / step), 26)
    while len(line) < room:
        many = 5 + (seed + len(line)) % 5
        line += [1.0, *(1.0 if (seed + k * k) % 5 == 0 else 0.66 for k in range(many)), 0]
    line = line[:room]
    s, z = (s0 + s1 - step * len(line)) / 2, (z0 + z1 - high) / 2
    with wall.m.inferred():
        for k, up in enumerate(line):
            if up:
                wall.flat(s + k * step, s + (k + 0.42) * step, z, z + high * up, mat, out)


def advert(wall, s0, s1, z0, z1, mat, out):
    """The poster of a billboard that nobody read: a large line over a small one, a bar between."""
    cut = z0 + (z1 - z0) * 0.42
    strokes(wall, s0, s1, cut, z1, mat, out, 0.6)
    strokes(wall, s0, s1, z0, cut, mat, out, 0.42)
    with wall.m.inferred():
        wall.flat(s0 + 0.15 * (s1 - s0), s1 - 0.15 * (s1 - s0), cut - 0.05, cut + 0.05, mat, out)
