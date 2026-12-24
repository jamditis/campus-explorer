"""The brick house on the west platform: walls with the south window, the gabled roof that reaches
out over the platform, and what hangs on the walls. Pure; faces are rings of (s, u, z) that look
out."""

from facade import blocks, cells, lowroof, metalroof
from facade.lines import Line
from facade.relief import merged
from msustation.gallery import turned_out


def walls(plan):
    """All four walls as one body with the south window cut into it, seen from the south."""
    (s0, s1), (u0, u1), z = plan["walls"]["s"], plan["walls"]["u"], plan["walls"]["z"]
    line = Line((s0, u1), -90)  # along the south wall from its west end
    n = plan["window"]
    a = tuple(u1 - u for u in n["u"][::-1])
    body = [((0.0, u1 - u0), (0.0, s1 - s0), z, "brick")]
    body += cells.glazed(a, n["z"], n, n["lites"], what=("steel", "glass"))
    behind = n["back"] + (n["deep"] + n["pane"]) / 2  # no void between the pane and the wall
    body += [(a, (behind, s1 - s0), n["z"], "brick")]
    return cells.body(body, lambda x, d, h: (*line.at(x, d), h))


def stones(plan):
    """The splayed flat arch with its raised keystone, and the sill."""
    s0, n = plan["walls"]["s"][0], plan["window"]
    out = []
    for low, high, z0, z1, proud in n["lintel"]:
        ring = [(low[0], z0), (low[1], z0), (high[1], z1), (high[0], z1)]
        rows = [[(s, u, z) for u, z in ring] for s in (s0 - proud, s0 + 0.07 - proud)]
        out += turned_out(lowroof.tube(rows))
    (u0, u1), z = n["sill"]
    return {"stone": [*out, *blocks.box((s0 - 0.04, s0 + 0.05), (u0, u1), z)]}


def roof(plan):
    """Two planes over one flat soffit, a cap on the ridge and along both gables, and the boards
    and gutters round it."""
    n = plan["roof"]
    (s0, s1), (u0, u1), (low, high) = n["s"], n["u"], n["z"]
    r = (s0 + s1) / 2
    planes = [
        [(s0, u1, low), (s0, u0, low), (r, u0, high), (r, u1, high)],
        [(s1, u0, low), (s1, u1, low), (r, u1, high), (r, u0, high)],
    ]
    made = metalroof.sheet(planes, n, n["soffit"])
    out = {"roof": [*made["red"], *metalroof.caps(planes, n)], "soffit": made["soffit"]}
    out["trim"] = []
    w, g, foot = n["board"], n["gutter"], n["foot"]
    for s, way in ((s0, -1), (s1, 1)):  # the eaves: a board, and the box gutter before it
        for a, b, z in ((-0.02, w, (foot, low - 0.16)), (-0.02, g, (low - 0.16, low - 0.012))):
            out["trim"] += blocks.box(
                sorted((s + way * a, s + way * b)), (u0 - w - 0.025, u1 + w + 0.025), z
            )
    for u, way in ((u0, -1), (u1, 1)):  # the gables: a board at the foot, a verge on the slopes
        across = sorted((u - way * 0.02, u + way * w))
        out["trim"] += blocks.box((s0 + 0.021, s1 - 0.021), across, (foot, low - 0.17))
        verge = [(s0, low + 0.03), (r, high + 0.03), (s1, low + 0.03)]
        verge += [(s, z - 0.2) for s, z in verge[::-1]]
        across = [u + way * (w / 2 - 0.02 + e * (w / 2 + 0.025)) for e in (-1, 1)]
        out["trim"] += turned_out(lowroof.tube([[(s, v, z) for s, z in verge] for v in across]))
    return out


def parts(plan):
    more = merged(*({what: blocks.box(s, u, z)} for what, s, u, z in plan["boxes"]))
    bars = [(what, radius, p, q) for what, radius, p, q in plan["pipes"]]
    made = merged(walls(plan), stones(plan), roof(plan), more)
    return [("", list(made.items()), bars)]
