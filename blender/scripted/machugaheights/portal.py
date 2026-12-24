"""The entrance under the letters' tower: a round arch with a stepped band, a glazed half round, a
plain panel and glazed doors between side lights, and the lamps beside it. Pure; places are
(a, z) on the wall."""

from facade import masonry
from facade.patchwork import Piece, arc, arched, around, box
from facade.relief import Patch


def panel(p):
    """The rectangle that the portal takes out of the wall and the pieces that fill it."""
    m, (a0, a1), (z0, z1) = p["middle"], p["a"], p["z"]
    steps = [arched(m - r, m + r, foot, p["spring"] + r) for r, foot, _ in p["steps"]]
    pieces = [Piece(ring, 0.0, "wall") for ring in around(box(a0, a1, z0, z1), steps[:1])]
    for (outer, inner), (_, _, d) in zip(
        zip(steps, steps[1:], strict=False), p["steps"], strict=False
    ):
        pieces += [Piece(ring, d, "wall") for ring in around(outer, [inner])]
    r, back = p["steps"][-1][0], p["steps"][-1][2]
    holes = [_half_round(m, r, p)] + [box(m + x0, m + x1, *z) for x0, x1, z, _, _ in p["fields"]]
    pieces += [Piece(ring, back, "bronze", "wall") for ring in around(steps[-1], holes)]
    pieces.append(Piece(holes[0], back + p["deep"], "glass", "bronze"))
    for x0, x1, z, d, what in p["fields"]:
        pieces.append(Piece(box(m + x0, m + x1, *z), back + d, what, "bronze"))
    return Patch(a0, a1, z0, z1, 0.0, None), pieces


def _half_round(m, r, p):
    """The outline of the glass over the panel."""
    low, bar, spring = p["fan"], p["bar"], p["spring"]
    r -= bar
    foot = [(m - r, low), (m + r, low)] if low < spring - 0.01 else []
    return [*foot, *arc((m, spring), r, 0, 180, 24)]


def lamps(line, n):
    """Upright box lamps on the wall `line` at the places `a`: glass on three sides between a dark
    foot and a dark cap, with a dark bar up its front."""
    case, glass, w, (z0, z1), o = [], [], n["wide"] / 2, n["z"], n["out"]
    for a in n["a"]:
        for z in ((z0, z0 + 0.06), (z1 - 0.08, z1)):
            case += masonry.block(line, (a - w, a + w), (-o, 0.01), z)
        case += masonry.block(line, (a - 0.02, a + 0.02), (-o, 0.03 - o), (z0 + 0.05, z1 - 0.07))
        g = w - 0.015
        glass += masonry.block(line, (a - g, a + g), (0.015 - o, 0.01), (z0 + 0.05, z1 - 0.07))
    return [("lamp", case), ("lamp_glass", glass)]
