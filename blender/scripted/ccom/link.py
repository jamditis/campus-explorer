"""The glazed link between the south wing and Morehead Hall: a wall of glass from the ground to a
thin white canopy, a window in a white box over it, and a low block behind. Pure."""

from facade import blocks
from facade.lines import Line
from facade.masonry import block, frame
from facade.patchwork import Piece, around, box, skin


def _bars(line, window, d, bar, columns, rows):
    a0, a1 = window[:2]
    step = (a1 - a0) / columns
    bars = frame(line, window, d, bar, [a0 + step * i for i in range(1, columns)], rows)
    return [ring for b in bars for ring in b]


def _pane(line, window, d):
    a0, a1, z0, z1 = window
    return [[(*line.at(a, d), z) for a, z in ((a0, z0), (a1, z0), (a1, z1), (a0, z1))]]


def parts(plan):
    (s0, s1), (u0, u1) = plan["s"], plan["u"]
    line, g, c, up = Line((0.0, u0), 0), plan["glass"], plan["canopy"], plan["upper"]
    z0, z1 = g["z"]
    window = (s0, s1, z0, z1)
    red = _bars(line, window, (0.0, g["deep"]), g["bar"], g["posts"], g["rows"])
    panes = _pane(line, (s0 + 0.03, s1 - 0.03, z0 + 0.03, z1 - 0.03), g["deep"] - 0.04)
    # behind the glass: a floor, a back wall and the ends, in shade
    deep = 2.6
    inside = blocks.box((s0, s1), (u0 + g["deep"], u1), (plan["foot"], plan["floor"]))
    inside += blocks.box((s0, s1), (u0 + deep, u1), (plan["floor"], z1))
    kerb = block(line, (s0 + 0.02, s1 - 0.02), (-0.03, g["deep"]), (plan["foot"] - 0.06, z0 - 0.01))
    lid = blocks.box((s0, s1), (u0 - c["out"], u1), c["z"])
    a0, a1, y0, y1 = up["glass"]
    face = box(s0, up["s1"], up["z"][0] + 0.45, up["z"][1])
    pieces = [Piece(r, 0.0, "wall") for r in around(face, [box(a0, a1, y0, y1)])]
    upper = skin(line, pieces, 0.5)
    panes += _pane(line, (a0 - 0.01, a1 + 0.01, y0 - 0.01, y1 + 0.01), 0.12)
    red += _bars(line, (a0, a1, y0, y1), (0.03, 0.2), 0.07, up["posts"], _rows(y0, y1, up["rows"]))
    block_ = blocks.box((s0, up["s1"]), (u0 + 0.5, u1), (c["z"][1], up["roof"]))
    pier = blocks.box(
        (s0 - 0.1, s0 + 0.2), (u0 + 0.2, 4.12), (plan["foot"] - 0.03, up["roof"] - 0.1)
    )
    wall = [*upper["wall"], *lid, *block_, *pier, *inside]
    return [
        ("_link_UNVERIFIED", [("wall", wall), ("base", kerb), ("frame", red), ("glass", panes)], [])
    ]  # fmt: skip


def _rows(y0, y1, n):
    return [y0 + (y1 - y0) * i / n for i in range(1, n)]
