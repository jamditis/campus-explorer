"""The open belfry on the clock tower: four walls with two arches each and a slanted pier at each
corner whose foot sweeps out onto the cornice, a band at the arches' spring, bracketed eaves under
a tiled roof, and a small lantern with a finial. Pure."""

import math

from facade import blocks, lowroof, patchwork
from facade.lines import grown
from facade.patchwork import Piece
from recreationexterior import cover

from . import eaves

ARCH = 24  # pieces of an arch's half circle


def parts(plan):
    return [
        ("_walls", _walls(plan), []),
        ("_feet", _feet(plan), []),
        ("_brackets", _brackets(plan), []),
        ("_roof", _roof(plan), _rods(plan)),
        ("_lantern", _lantern(plan), _spike(plan)),
        ("_steel_UNVERIFIED", _steel(plan), []),
    ]


def outline(plan):
    """The eight corners, from the south wall's left one; the walls are the sides 0, 2, 4, 6."""
    (s, u), h, f = plan["centre"], plan["half"], plan["flat"]
    ring = [(-f, -h), (f, -h), (h, -f), (h, f), (f, h), (-f, h), (-h, f), (-h, -f)]
    return [(s + x, u + y) for x, y in ring]


def sides(plan):
    """The four walls as lines, each with its middle at half its length."""
    ring = outline(plan)
    return [blocks.side(ring, k)[0] for k in (0, 2, 4, 6)]


def _walls(plan):
    a, f, (z0, z1), t = plan["arch"], plan["flat"], plan["z"], plan["thick"]
    ring, crown = outline(plan), a["spring"] + a["half"]
    wall, round_, trim = [], [], []
    for line in sides(plan):
        holes = [patchwork.arched(f + m - a["half"], f + m + a["half"], a["sill"], crown, ARCH)
                 for m in (-a["at"], a["at"])]  # fmt: skip
        whole = patchwork.box(0.0, 2 * f, z0, z1)
        made = patchwork.skin(
            line, [Piece(p, 0.0, "wall") for p in patchwork.around(whole, holes)], t
        )
        wall += made["wall"]
        round_ += made.get("round wall", [])
        n = plan["sill"]
        section = [(-t - 0.02, n["z"][0]), (n["out"], n["z"][0]), (n["out"], n["z"][1] - 0.02),
                   (n["out"] - 0.03, n["z"][1]), (-t - 0.02, n["z"][1])]  # fmt: skip
        trim += lowroof.bracket(line, f, 2 * n["half"], section)
        inner, outer = a["at"] - a["half"], a["at"] + a["half"]
        pier = [
            line.at(f - inner),
            line.at(f + inner),
            line.at(f + inner, t),
            line.at(f - inner, t),
        ]
        wall += blocks.loop(pier, _impost(plan))
        wall += _corner_band(plan, line, outer)
    for k in (1, 3, 5, 7):  # the piers between the walls
        p, q = ring[k], ring[(k + 1) % 8]
        m, n = (blocks.side(ring, j)[0] for j in (k - 1, (k + 1) % 8))
        pier = [p, q, n.at(0.0, t), m.at(2 * f, t)]
        body = blocks.shell(pier, z0, z1)
        wall += [*body["wall"], *body["dark"]]
    lid = blocks.shell(grown(ring, -0.02), z1 - 0.16, z1 + 0.1)
    dark = [*lid["wall"], *lid["dark"]]
    return cover.merged({"wall": wall, "round wall": round_, "trim": trim, "shade": dark})


def _impost(plan):
    return [tuple(p) for p in plan["impost"]]


def _corner_band(plan, line, outer):
    """The band from an arch's right side round the pier to the next wall's first arch."""
    f, t = plan["flat"], plan["thick"] - 0.03
    after = sides(plan)[([v.start for v in sides(plan)].index(line.start) + 1) % 4]
    path = [line.at(f + outer, t), line.at(f + outer), line.at(2 * f), after.at(0.0),
            after.at(f - outer), after.at(f - outer, t)]  # fmt: skip
    return blocks.strip(path, _impost(plan))


def _feet(plan):
    """The flared foot of each slanted pier, a true arc, and the roll over it."""
    n, ring, out = plan["foot"], outline(plan), []
    curve = arc_through(*n["curve"], 9)
    (r0, r1, o) = n["roll"]
    for k in (1, 3, 5, 7):
        line, long = blocks.side(ring, k)
        section = [(-0.2, n["low"]), (curve[-1][0], n["low"]), *curve[::-1], (-0.2, curve[0][1])]
        out += lowroof.bracket(line, long / 2, n["wide"], section)
        roll = [(-0.05, r0), (o * 0.7, r0), (o, (r0 + r1) / 2), (o * 0.7, r1), (-0.05, r1)]
        out += lowroof.bracket(line, long / 2, n["wide"] + 0.05, roll)
    return [("wall", out)]


def arc_through(p, q, r, parts):
    """Points on the circle through three points, from the first to the last."""
    (ax, ay), (bx, by), (cx, cy) = p, q, r
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    sq = [x * x + y * y for x, y in (p, q, r)]
    x = (sq[0] * (by - cy) + sq[1] * (cy - ay) + sq[2] * (ay - by)) / d
    y = (sq[0] * (cx - bx) + sq[1] * (ax - cx) + sq[2] * (bx - ax)) / d
    radius = math.dist((x, y), p)
    first, last = (math.degrees(math.atan2(v[1] - y, v[0] - x)) for v in (p, r))
    last = first + math.remainder(last - first, 360)
    return patchwork.arc((x, y), radius, first, last, parts)


def _brackets(plan):
    n, out = plan["bracket"], []
    for line in sides(plan):
        for a in n["at"]:
            # the bracket, and the beam end that it carries under the soffit
            for ring, wide in ((n["ring"], n["wide"]), (n["beam"], n["wide"] - 0.04)):
                out += lowroof.bracket(line, plan["flat"] + a, wide, [tuple(p) for p in ring])
    return [("frame", out)]


def roof_ring(plan):
    (s, u), h = plan["centre"], plan["roof"]["half"]
    return [(s - h, u - h), (s + h, u - h), (s + h, u + h), (s - h, u + h)]


def _roof(plan):
    r, ring = plan["roof"], roof_ring(plan)
    z, top = r["edge"], (*plan["centre"], r["edge"] + r["half"] * r["slope"])
    at = [(*p, z) for p in ring]
    edges = list(zip(at, [*at[1:], at[0]], strict=True))
    return cover.merged(
        cover.laid([[p, q, top] for p, q in edges], r["thick"]),
        cover.eave_tiles([(p, q, (True, True)) for p, q in edges], r["slope"], r["tiles"]),
        cover.caps([(p, top) for p in at], r["tiles"]),
        eaves.round_all(ring, z, r["eave"]),
        {"soffit": _corners(plan)},
    )


def _corners(plan):
    """The soffit over the slanted piers, where the walls stand back behind the square of the eave's
    own soffit."""
    e, (s, u) = plan["roof"]["eave"], plan["centre"]
    low, out = plan["roof"]["edge"] - e["soffit"], plan["roof"]["half"] - e["over"] - 0.05
    near, faces = plan["flat"] - 0.2, []
    for x, y in ((1, -1), (1, 1), (-1, 1), (-1, -1)):
        ring = [
            (s + x * near, u + y * out),
            (s + x * out, u + y * out),
            (s + x * out, u + y * near),
        ]
        body = blocks.shell(ring if x * y < 0 else ring[::-1], low, low + 0.06)
        faces += [*body["wall"], *body["dark"]]
    return faces


def _rods(plan):
    """The lightning rods on the hips of the roof, a little in from its corners."""
    (inset, high), r = plan["rods"], plan["roof"]
    (s, u), h, z = plan["centre"], r["half"] - inset, r["edge"] + inset * r["slope"]
    return [("dark", 0.012, (s + x * h, u + y * h, z), (s + x * h, u + y * h, z + high))
            for x in (-1, 1) for y in (-1, 1)]  # fmt: skip


def _lantern(plan):
    n, at = plan["lantern"], plan["centre"]
    square = stacked(at, [(n["half"], n["z"][0]), (n["half"], n["z"][1])])
    flash = stacked(at, [(n["flashing"][0], z) for z in n["flashing"][1:]])
    skin, ends = blocks.turned(at, [tuple(p) for p in n["finial"]], 16)
    return [("trim", [*square, *stacked(at, n["cap"]), *ends]), ("round trim", skin),
            ("sheet", flash)]  # fmt: skip


def stacked(at, rows):
    """A closed body of level squares over each other: `rows` are (half a side, height)."""
    levels = [[(at[0] + x * h, at[1] + y * h, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
              for h, z in rows]  # fmt: skip
    skin = [[a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]]
            for a, b in zip(levels, levels[1:], strict=False) for i in range(4)]  # fmt: skip
    return [*skin, levels[0][::-1], levels[-1]]


def _spike(plan):
    at, z = plan["centre"], plan["lantern"]["finial"][-1][1]
    return [("dark", 0.012, (*at, z - 0.05), (*at, plan["lantern"]["rod"]))]


def _steel(plan):
    """Level bars across the belfry before its arches and the posts that carry them."""
    n, (s, u), h = plan["steel"], plan["centre"], plan["half"] - plan["thick"] + 0.02
    w, p, out = n["wide"] / 2, n["post"] / 2, []
    for z in n["z"]:
        for x in n["at"]:
            out += blocks.box((s - h, s + h), (u + x - w, u + x + w), (z - w, z + w))
            out += blocks.box((s + x - w, s + x + w), (u - h, u + h), (z - w - 0.03, z + w - 0.03))
    for x in n["at"]:
        for y in n["at"]:
            out += blocks.box(
                (s + x - p, s + x + p), (u + y - p, u + y + p), (plan["z"][0], plan["z"][1] - 0.1)
            )
    return [("dark", out)]
