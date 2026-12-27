"""The glazed link between the south wing and Morehead Hall: a wall of glass eight lights wide on
the terrace, with a door at its north end and a pair at its south end, a flat roof over it, a white
box with a window set back on that roof, and glass again at the back, over the yard. The rooms in it
are `ccomlink/interior.json`, the doors swing and are that plan's too. Pure."""

from facade import blocks
from facade.lines import Line
from facade.masonry import block, frame
from facade.patchwork import Piece, around, box, skin


def _bars(line, window, d, bar, columns, rows):
    return [ring for b in frame(line, window, d, bar, columns, rows) for ring in b]


def _pane(line, window, d):
    a0, a1, z0, z1 = window
    return [[(*line.at(a, d), z) for a, z in ((a0, z0), (a1, z0), (a1, z1), (a0, z1))]]


def _front(plan, line):
    """The glazing on the terrace: the lights over the doors, those between them, the leaves."""
    g, (d0, d1) = plan["glass"], plan["glass"]["d"]
    (a0, a1), z1, head, bar = g["s"], g["top"], g["head"], g["bar"]
    posts, half, ground = g["posts"], g["bar"] / 2, plan["floor"] + 0.01
    red = _bars(line, (a0, a1, head - half, z1), (d0, d1), bar, posts, g["rows"])
    panes = _pane(line, (a0 + 0.03, a1 - 0.03, head, z1 - 0.03), g["pane"])
    # under the head, 2 cm behind the bars over it
    low, top = (d0 + 0.02, d1 - 0.02), head - half + 0.02
    first, last = posts[g["between"][0]], posts[g["between"][1]]
    cols = [p for p in posts if first < p < last]
    red += _bars(line, (first - half, last + half, g["sill"], top), low, bar, cols, [])
    panes += _pane(line, (first, last, g["sill"] + 0.03, top), g["pane"])
    end = (posts[-1] - half, a1 + 0.02)
    red += [r for a in ((a0, a0 + bar), end) for r in block(line, a, low, (ground, top))]
    return red, panes, (first - half, last + half)


def _east(plan):
    """The glazing at the hallway's other end, over the yard before the loading dock."""
    s1, out, e = plan["s"][1], Line((0.0, plan["u"][1]), 0), plan["east"]
    a0, z0, z1, (d0, d1) = e["s0"], e["sill"], plan["lid"]["z"][0], e["d"]
    red = _bars(out, (a0, s1, z0, z1), (d0, d1), e["bar"], e["posts"], e["rows"])
    lift, drop = e["band"]  # the end of the upper floor behind the glass
    red += block(out, (a0 + e["bar"], s1 - e["bar"]), (d0 + 0.02, d1 - 0.02), (lift, drop))
    base = block(out, (a0, s1), (d0, d1), (plan["foot"], z0))
    return red, _pane(out, (a0 + 0.03, s1 - 0.03, z0 + 0.03, z1 - 0.03), (d0 + d1) / 2), base


def _shell(plan):
    """The white parts round the rooms: roofs, the box on the roof, the walls inside."""
    (s0, s1), (u0, u1), thick = plan["s"], plan["u"], plan["thick"]
    lid, room, foot, up = plan["lid"], plan["room"], plan["foot"], plan["upper"]
    low, high = lid["z"]
    joint, g, well = plan["joint"], plan["glass"], plan["well"]
    front, end = up["u"] + up["thick"], up["s1"]
    # the lower roof: a strip over the glass, and the part behind the stairs' tall room. Next to the
    # newsroom only the front of the link reaches the wing's corner
    wall = blocks.box((s0, room), (u0 - lid["out"], joint), lid["z"])
    wall += blocks.box((room, well), (u0 - lid["out"], front), lid["z"])
    wall += blocks.box((well, s1), (u0 - lid["out"], u1), lid["z"])
    wall += blocks.box((s0, g["s"][0]), (u0, joint), (foot, low))  # the white jamb
    # the box on it is hollow: roof, south wall, and the east wall over the College's rooms
    wall += blocks.box((room, end), (front, u1), (up["roof"] - thick, up["roof"]))
    wall += blocks.box((end - thick, end), (front, u1), (high, up["roof"] - thick))
    east = (u1 - thick, u1)
    wall += blocks.box((room + 0.04, plan["joined"]), east, (up["over"], up["roof"] - thick))
    wall += blocks.box((plan["joined"], well), east, (low, up["roof"] - thick))
    wall += blocks.box((well, end - thick), east, (high, up["roof"] - thick))
    # inside: the wall beside the newsroom, the one to Morehead Hall, and one that closes the space
    # over the lower roof
    top = up["roof"] - thick
    inside = blocks.box((room + 0.02, room + 0.05), (u0 + g["d"][1], u1 - 0.02), (foot, top))
    inside += blocks.box((s1 - 0.16, s1 - 0.03), (u0 + g["d"][1], u1 - 0.15), (foot, low))
    inside += blocks.box((well + 0.02, well + 0.07), (front, u1 - thick), (high - 0.05, top))
    return wall, inside


def parts(plan):
    (s0, s1), (u0, _u1) = plan["s"], plan["u"]
    line, g, up = Line((0.0, u0), 0), plan["glass"], plan["upper"]
    lid, foot, floor, back = plan["lid"], plan["foot"], plan["floor"], u0 + g["d"][1]
    red, panes, between = _front(plan, line)
    wall, inside = _shell(plan)
    base = block(line, (g["s"][0], s1), (0.0, g["d"][1]), (foot, floor - 0.005))
    base += block(line, between, (-0.02, g["d"][1] - 0.04), (foot + 0.05, g["sill"]))
    for old, new in zip((red, panes, base), _east(plan), strict=True):
        old += new
    # the front of the box on the roof
    front = Line((0.0, up["u"]), 0)
    a0, a1, y0, y1 = up["glass"]
    face = box(s0, up["s1"], lid["z"][1], up["top"])
    pieces = [Piece(r, 0.0, "wall") for r in around(face, [box(a0, a1, y0, y1)])]
    wall += skin(front, pieces, up["thick"])["wall"]
    panes += _pane(front, (a0 - 0.01, a1 + 0.01, y0 - 0.01, y1 + 0.01), 0.12)
    red += _bars(front, (a0, a1, y0, y1), (0.05, 0.2), up["bar"], up["posts"], up["rows"])
    # the newsroom's south wall where the adopted model has none: a corner pier and a lining
    n = plan["lining"]
    inside += blocks.box((s0 - 0.1, n["s"][1]), (back + 0.1, n["u"][0]), (foot - 0.03, n["z"][1]))
    inside += blocks.box(n["s"], n["u"], n["z"])
    return [
        ("_link", [("wall", wall), ("base", base), ("frame", red), ("glass", panes)], []),
        ("_link_inside_UNVERIFIED", [("wall", inside)], []),
    ]
