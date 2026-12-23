"""The glazed link between the south wing and Morehead Hall: a wall of glass eight lights wide on
the terrace, with a door at its north end and a pair at its south end, a flat roof over it, a white
box with a window set back on that roof, and a low block behind. Pure."""

from facade import blocks
from facade.lines import Line
from facade.masonry import block, frame
from facade.patchwork import Piece, around, box, skin


def _bars(line, window, d, bar, columns, rows):
    return [ring for b in frame(line, window, d, bar, columns, rows) for ring in b]


def _pane(line, window, d):
    a0, a1, z0, z1 = window
    return [[(*line.at(a, d), z) for a, z in ((a0, z0), (a1, z0), (a1, z1), (a0, z1))]]


def _leaf(line, a, z, m):
    """A closed door leaf: two stiles, a low and a top rail, and its pane."""
    (a0, a1), (z0, z1), (d0, d1) = a, z, m["d"]
    stile, foot, top = m["stile"], m["foot"], m["top"]
    bars = [block(line, (a0, a0 + stile), (d0, d1), z), block(line, (a1 - stile, a1), (d0, d1), z)]
    inner = (a0 + stile, a1 - stile)
    bars += [block(line, inner, (d0, d1), h) for h in ((z0, z0 + foot), (z1 - top, z1))]
    pane = (inner[0] - 0.01, inner[1] + 0.01, z0 + foot - 0.01, z1 - top + 0.01)
    return [r for b in bars for r in b], _pane(line, pane, (d0 + d1) / 2)


def _front(plan, line):
    """The glazing on the terrace: the lights over the doors, those between them, the leaves."""
    g, (d0, d1) = plan["glass"], plan["glass"]["d"]
    (a0, a1), z1, head, bar = g["s"], g["top"], g["head"], g["bar"]
    posts, half, ground = g["posts"], g["bar"] / 2, plan["floor"] + 0.01
    red = _bars(line, (a0, a1, head - half, z1), (d0, d1), bar, posts, g["rows"])
    panes = _pane(line, (a0 + 0.03, a1 - 0.03, head, z1 - 0.03), g["pane"])
    # under the head, 2 cm behind the bars over it
    low, top = (d0 + 0.02, d1 - 0.02), head - half + 0.02
    single, first, last = posts[0], posts[g["between"][0]], posts[g["between"][1]]
    cols = [p for p in posts if first < p < last]
    red += _bars(line, (first - half, last + half, g["sill"], top), low, bar, cols, [])
    panes += _pane(line, (first, last, g["sill"] + 0.03, top), g["pane"])
    pair, end = posts[-1], (posts[-1] - half, a1 + 0.02)
    red += [r for a in ((a0, a0 + bar), end) for r in block(line, a, low, (ground, top))]
    middle = (last + half + pair - half) / 2
    for a in (
        (a0 + bar + 0.005, single - half - 0.005),
        (last + half + 0.005, middle - 0.004),
        (middle + 0.004, pair - half - 0.005),
    ):
        made, pane = _leaf(line, a, (ground + 0.01, top - 0.03), g["leaf"])
        red, panes = red + made, panes + pane
    return red, panes, (first - half, last + half)


def parts(plan):
    (s0, s1), (u0, u1) = plan["s"], plan["u"]
    line, g, up = Line((0.0, u0), 0), plan["glass"], plan["upper"]
    lid, room, foot, floor = plan["lid"], plan["room"], plan["foot"], plan["floor"]
    joint, deep, back = plan["joint"], plan["deep"], u0 + g["d"][1]
    red, panes, between = _front(plan, line)

    def body(front, z):
        """A block from `front` to the back. Next to the newsroom only the front of the link
        reaches the wing's corner; behind that it keeps clear of the room's own wall."""
        parts_ = blocks.box((s0, s1), (front, joint), z) if front < joint else []
        return parts_ + blocks.box((room, s1), (max(front, joint), u1), z)

    wall = body(u0 - lid["out"], lid["z"])
    wall += blocks.box((s0, g["s"][0]), (u0, joint), (foot, lid["z"][0]))  # the white jamb
    base = block(line, (g["s"][0], s1), (0.0, g["d"][1]), (foot, floor - 0.005))
    base += block(line, between, (-0.02, g["d"][1] - 0.01), (foot + 0.05, g["sill"]))
    # the box on the roof
    front = Line((0.0, up["u"]), 0)
    a0, a1, y0, y1 = up["glass"]
    face = box(s0, up["s1"], lid["z"][1], up["top"])
    pieces = [Piece(r, 0.0, "wall") for r in around(face, [box(a0, a1, y0, y1)])]
    wall += skin(front, pieces, up["thick"])["wall"]
    panes += _pane(front, (a0 - 0.01, a1 + 0.01, y0 - 0.01, y1 + 0.01), 0.12)
    red += _bars(front, (a0, a1, y0, y1), (0.05, 0.2), up["bar"], up["posts"], up["rows"])
    wall += blocks.box((room, up["s1"]), (up["u"] + up["thick"], u1), (lid["z"][1], up["roof"]))
    # behind the glass: a floor, a back wall and the end towards Morehead Hall, in shade
    inside = body(back, (foot + 0.02, floor)) + body(deep, (floor, lid["z"][0]))
    inside += blocks.box(
        (s1 - 0.16, s1 - 0.03), (back + 0.1, deep + 0.05), (floor - 0.05, lid["z"][0] + 0.05)
    )
    # pale curtains behind two of the lights
    drapes = []
    for k in g["curtains"]:
        a, z = (
            (g["posts"][k] + 0.07, g["posts"][k + 1] - 0.07),
            (g["sill"] + 0.05, g["rows"][2] - 0.06),
        )
        drapes += block(line, a, (g["d"][1] + 0.06, g["d"][1] + 0.09), z)
    # the newsroom's south wall where the adopted model has none: a corner pier and a lining
    n = plan["lining"]
    inside += blocks.box((s0 - 0.1, n["s"][1]), (back + 0.1, n["u"][0]), (foot - 0.03, n["z"][1]))
    inside += blocks.box(n["s"], n["u"], n["z"])
    return [
        ("_link", [("wall", wall), ("base", base), ("frame", red), ("glass", panes)], []),
        ("_link_inside_UNVERIFIED", [("wall", inside), ("blind", drapes)], []),
    ]
