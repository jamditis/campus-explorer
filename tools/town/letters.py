"""Words as flat faces: outlines of the DejaVu faces that come with matplotlib."""

import math
from functools import cache

import boards
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapes import cdt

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


def write(wall, text, height, s, z, mat, out=0.02, wide=1.0, free=False, raised=0.0, **font):
    """`text` on a facade.Wall: its middle at s, its foot at z. `boards.fit` puts it right on the
    board behind it when the town is built; not letters that stand `free` before a wall.
    `wide`: the letters' width beside their own. `font`: bold and face, as for `word`.
    `raised`: how many metres thick the letters are where a photograph shows that they stand off
    their wall: those keep their shape and get sides. All others are drawn flat by the site build
    (flat_words.mjs), which knows them by their material."""
    shape, long = word(text, height, **font)
    m, at, mat = wall.m, wall.at(s, z, out), wall.mats[mat]
    if not raised:
        mat = ("", f"letter_{mat[2][1:]}", mat[2])
    number, faces = {}, []
    for t in shape:
        faces.append([number.setdefault((x * wide, y), len(number)) for x, y in t])
    part = m._part(mat, at[0], at[1])
    a, (x0, x1), (y0, y1) = len(part[0]), *((min(v), max(v)) for v in zip(*number, strict=True))
    along, off = (tuple(q - p for p, q in zip(at, e, strict=True))
                  for e in (wall.at(s + 1, z, out), wall.at(s, z, out + 1)))  # fmt: skip
    m.tris([wall.at(s + x, z + y, out) for x, y in number], faces, mat, [off] * len(number), at)
    if raised:
        sides(wall, [(s + x, z + y) for x, y in number], faces, out, raised, mat, at)
    m.words.append(
        boards.Word(text, part, a, len(part[0]), at, along, off, (x0, y0, x1, y1), height, free)
    )


def sides(wall, points, faces, out, deep, mat, at):
    """The sides of letters `deep` metres thick, from the edges that only one triangle has."""
    edges = {(f[i], f[i - 2]) for f in faces for i in range(3)}
    pts, ways, quads, (o, u, v) = [], [], [], (wall.at(*q, 0) for q in ((0, 0), (1, 0), (0, 1)))
    u, v = (tuple(q - p for p, q in zip(o, e, strict=True)) for e in (u, v))
    for i, j in sorted(edges):
        if (j, i) in edges:
            continue
        (a, b), (c, d) = points[i], points[j]
        long = math.hypot(c - a, d - b)
        way = tuple((p * (d - b) - q * (c - a)) / long for p, q in zip(u, v, strict=True))
        k = len(pts)
        pts += [wall.at(a, b, out), wall.at(a, b, out - deep), wall.at(c, d, out - deep),
                wall.at(c, d, out)]  # fmt: skip
        ways += [way] * 4
        quads += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
    wall.m.tris(pts, quads, mat, ways, at)


def fill(wall, s0, s1, z0, z1, mat, out, text=None, tall=0.5):
    """`text` in the middle of a board from s0 to s1 and z0 to z1, `tall` of its height at the
    most; a list is so many lines, the first with a little more of the height. Without a text the
    board gets the trade that the map has there, else a worn face (`worn`)."""
    if isinstance(text, list) and len(text) > 1:
        cut = z1 - (z1 - z0) * 1.2 / (len(text) + 0.2)
        fill(wall, s0, s1, cut, z1, mat, out, text[0], tall)
        return fill(wall, s0, s1, z0, cut, mat, out, text[1:], tall)
    text = text[0] if isinstance(text, list) else text
    text = text or trade(wall, s0, s1, z0)
    if not text:
        return worn(wall, s0, s1, z0, z1, out)
    high = min((z1 - z0) * tall, (s1 - s0) * 0.85 / max(word(text, 1.0)[1], 0.1))
    write(wall, text, high, (s0 + s1) / 2, (z0 + z1 - high) / 2, mat, out)


def worn(wall, s0, s1, z0, z1, out):
    """A board that nobody read stays without words: a field a little nearer to the letters' colour,
    where older ones kept the sun off. Walls without "worn" get nothing."""
    if "worn" not in wall.mats:
        return
    x, y = wall.at(s0, z0)[:2]
    seed, long, high = round(x) * 7 + round(y) * 13, s1 - s0, z1 - z0
    a = s0 + long * (0.12 + 0.04 * (seed % 5))
    b = a + min(long * 0.56, high * 6)
    with wall.m.inferred():
        wall.flat(a, b, z0 + high * 0.28, z1 - high * 0.24, "worn", out)
