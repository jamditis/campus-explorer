"""The Leshowitz Recital Hall: tall white walls under a tiled roof, a hip in the north, and in the
south a curved gable with a dark coping, a sunk roundel and the great window with its metal band.

Pure: `parts` gives [(label, [(material key, faces), ...], rods), ...]; faces are rings of (s, u, z)
in the building's frame that look out, rods are thin round bars (material key, radius, foot, head).
The numbers are in recital.json.
"""

import math

from facade import blocks, lowroof, patchwork
from facade.lines import Line
from facade.patchwork import Piece, around, box

from .school import BAR, JOINT, Body, along, gather


def _walls(p):
    """The walls east and north; the gable closes the south, tower and west block the west."""
    w, r = p["walls"], p["roof"]
    body = Body((r["south_end"], w["north"]), (w["east"], w["west"]), (w["foot"], r["under"]))
    windows = p["east_windows"]
    for s in windows["s"]:
        for z in windows["rows"]:
            half = windows["wide"] / 2
            body.window("east", (s - half, s + half), z, z[0] + 0.65)
    for step in p["base"]["east"]:
        body.put("east", step["s"], (w["foot"] + 0.1, step["top"]), -p["base"]["out"], "base")
    return body.shell()


def _foot(p):
    """The stone along the gable's foot, from inside the tower to round the east corner."""
    g, b = p["gable"], p["base"]
    s = g["face"] - b["out"], g["face"] + g["thick"] + 0.01
    u = g["corner"] - b["out"], g["west_end"] - 0.5
    return blocks.box(s, u, (p["walls"]["foot"], b["south"]))


def _outline(g):
    """The gable's top from its west end to its east corner, as (u, z)."""
    axis, (_, crown), steps = g["axis"], g["crown"], g["steps"]
    low, high = steps["z"]
    half = (steps["u"][1][0] - steps["u"][0][1]) / 2
    r = (half**2 + (crown - high) ** 2) / (2 * (crown - high))
    turn = math.asin(half / r)
    arc = [
        (axis + r * math.sin(t), crown - r + r * math.cos(t))
        for t in (turn * (1 - k / 9) for k in range(19))
    ]
    edge = (steps["u"][1][1] - steps["u"][0][0]) / 2
    curve = [*g["shoulder"]["convex"], *g["shoulder"]["concave"]]
    side = [(edge, high), (edge, low), *map(tuple, curve)]
    west = [(axis + o, z) for o, z in reversed(side)]
    return [(g["west_end"], west[0][1]), *west, *arc, *((axis - o, z) for o, z in side)]


def _gable(p):
    g, w = p["gable"], p["walls"]
    line = Line((g["face"], g["west_end"]), -90)
    top = [(g["west_end"] - u, z) for u, z in _outline(g)]  # (a, z), from left to right

    def a(u):
        return g["west_end"] - u

    foot = w["foot"] - 0.05
    whole = [(top[0][0], foot), (top[-1][0], foot), *reversed(top)]
    window, wide = g["window"], g["window"]["u"]
    hole = box(a(wide[1]), a(wide[0]), *window["z"])
    (u, z), r = g["roundel"]["at"], g["roundel"]["radius"]
    ring = patchwork.arc((a(u), z), r, 0, 360, 32)[:-1]
    j, h = g["joints"], JOINT / 2
    left, right = a(j["u"][1]), a(j["u"][0])
    joint = _yoke(left, right, j, h)
    pieces = [Piece(r_, 0.0, "wall_new") for r_ in around(whole, [hole, ring, joint])]
    pieces.append(Piece(joint, JOINT, "wall_new"))
    pieces.append(Piece(ring, g["roundel"]["deep"], "wall_new"))
    pieces += _great_window(hole, [a(m) for m in reversed(window["mullions"])], window["rail"])
    made = patchwork.skin(line, pieces, g["thick"], "wall_new")
    band = along(line, (hole[0][0] - 0.02, hole[1][0] + 0.02), _awning(window))
    coping = _coping(line, [(0.05, top[0][1]), *top[1:]], g)
    return gather(made.items(), [("maroon", band), ("gutter", coping), ("base", _foot(p))])


def _yoke(left, right, j, h):
    """The joint over the window: up on the left, level under the crown, down on the right."""
    foot, z = j["foot"], j["level"]
    return [
        (left - h, foot), (left + h, foot), (left + h, z - h), (right - h, z - h),
        (right - h, foot), (right + h, foot), (right + h, z + h), (left - h, z + h),
    ]  # fmt: skip


def _great_window(hole, mullions, rail):
    """Thin dark red bars nearly flush with the wall round five panes over five."""
    (a0, z0), (a1, _), (_, z1), _ = hole
    b, thin = BAR, 0.05
    ups = [a0 + b, *mullions, a1 - b]
    panes = []
    for k, (x, y) in enumerate(zip(ups, ups[1:], strict=False)):
        x += thin / 2 if k else 0
        y -= thin / 2 if k + 2 < len(ups) else 0
        panes += [box(x, y, z0 + b, rail - thin / 2), box(x, y, rail + thin / 2, z1 - b)]
    bars = [Piece(r, 0.03, "maroon") for r in around(hole, panes)]
    return bars + [Piece(r, 0.07, "glass") for r in panes]


def _awning(window):
    """The section of the sloping metal band across the window, with the rail under it."""
    (z0, z1), out = window["band"], window["band_out"]
    return [(0.05, z0 - 0.05), (-out, z0 - 0.05), (-out, z0 + 0.03), (-0.01, z1), (0.05, z1)]


def _coping(line, top, g):
    """The dark metal on the gable's edge: a flat bar that follows every step and curve."""
    c, thick, rows = g["coping"], g["thick"], []
    e, high = c["out"], c["high"]
    for k, (x, z) in enumerate(top):
        ways = []
        for p, q in ((k - 1, k), (k, k + 1)):
            if 0 <= p and q < len(top):
                (x0, z0), (x1, z1) = top[p], top[q]
                n = math.hypot(x1 - x0, z1 - z0)
                ways.append(((z0 - z1) / n, (x1 - x0) / n))  # square to the edge, away from it
        m, n = ways[0], ways[-1]
        turn = 1 + m[0] * n[0] + m[1] * n[1]
        o = (m[0] + n[0]) / turn, (m[1] + n[1]) / turn
        at = [(x + h * o[0], z + h * o[1]) for h in (-0.015, high - 0.015)]
        rows.append([
            (*line.at(at[0][0], -e), at[0][1]), (*line.at(at[1][0], -e), at[1][1]),
            (*line.at(at[1][0], thick + e), at[1][1]), (*line.at(at[0][0], thick + e), at[0][1]),
        ])  # fmt: skip
    return lowroof.tube(rows)


def _roof(p):
    """The tiled roof: two slopes to the ridge and the hip in the north, ends of round tiles along
    the eaves, cap tiles on ridge and hips."""
    r, tile = p["roof"], p["roof"]["tile"]
    south, ridge, apex = r["south_end"], r["ridge"], r["north_apex"]
    z, north, east, west = r["eave"]["z"], r["eave"]["north_s"], r["eave"]["east_u"], r["valley_u"]
    se, ne, nw, sw = (south, east, z), (north, east, z), (north, west, z), (south, west, z)
    top, back = (apex, ridge["u"], ridge["z"]), (south, ridge["u"], ridge["z"])
    tops = [[se, ne, top, back], [ne, nw, top], [nw, sw, back, top]]
    sides, _ = lowroof.body(tops, r["under"])
    under = [[(*q[:2], r["under"]) for q in (sw, nw, ne, se, back)]]
    round_, clay = [], []
    eaves = (Line((south, east), 0), north - south), (Line((north, east), 90), west - east)
    for line, long in eaves:
        for skin, more, low in lowroof.ends(
            line, 0.3, long - 0.15, 0.03, z, r["slope"], tile, tongues=True
        ):
            round_ += skin
            clay += [*more, low]
    caps = [[ne, top], [nw, top], [back, top]]
    for points in caps:
        for skin, more, low in lowroof.ridge(points, 0.42, tile["radius"] * 1.2, 0.09, parts=4):
            round_ += skin
            clay += [*more, low]
    soffit, board, gutter = lowroof.boards(r)
    path = [(south + 0.05, p["walls"]["east"]), (p["walls"]["north"], p["walls"]["east"]),
            (p["walls"]["north"], west - 0.09)]  # fmt: skip
    return gather(
        [("tile", tops + clay), ("round tile", round_), ("soffit", sides + under)],
        [("soffit", blocks.strip(path, soffit)), ("maroon", blocks.strip(path, board))],
        [("maroon", blocks.strip(path, gutter))],
    )


def parts(p):
    g = p["gable"]
    axis, (_, crown) = g["axis"], g["crown"]
    s = g["face"] + g["thick"] / 2
    rod = [("iron", 0.012, (s, axis, crown + 0.05), (s, axis, crown + 0.6))]
    return [
        ("_walls_UNVERIFIED", _walls(p), []),
        ("_south_gable", _gable(p), rod),
        ("_roof", _roof(p), []),
    ]
