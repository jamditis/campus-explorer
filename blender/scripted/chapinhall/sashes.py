"""The dark bronze windows of the old hall: a casing near the wall's face, the upper sash behind it
and the lower one a little in front of that, flat-headed or under a round arch. Pure; `a` runs to
the right along a wall as seen from outside, `d` into it, `z` up. The sizes are in hall.json.
"""

from facade.patchwork import Piece, arched, around, box
from facade.relief import Patch

ROUND = 20  # parts of a half circle


def _boxes(a, z, w):
    """(the casing's inside, the lower sash, the upper pane, the lower pane) as (a0, a1, z0, z1)."""
    (a0, a1), (z0, z1), c, foot = a, z, w["casing"], w["foot"]
    inside = a0 + c, a1 - c, z0 + foot, z1 - c
    middle, rail = (z0 + z1) / 2 + w.get("meets", 0.0), w["rail"] / 2
    stile, low = w["stile"], w["lower_stile"]
    lower = *inside[:2], inside[2], middle + rail
    upper_pane = inside[0] + stile, inside[1] - stile, middle + rail, inside[3] - stile
    lower_pane = inside[0] + low, inside[1] - low, inside[2] + low * 0.75, middle - rail
    return inside, lower, upper_pane, lower_pane


def patches(a, z, w, back=0.0):
    """A flat-headed window as patches of relief.py, `back` behind the face."""
    inside, lower, upper_pane, lower_pane = _boxes(a, z, w)
    depth = {k: back + v for k, v in w["depths"].items()}
    return [
        Patch(*a, *z, depth["casing"], "frame"),
        Patch(*inside, depth["upper"], "frame"),
        Patch(*lower, depth["lower"], "frame"),
        Patch(*upper_pane, depth["upper_pane"], "glass"),
        Patch(*lower_pane, depth["lower_pane"], "glass"),
    ]


def pieces(a, z, w, back=0.0, crown=False):
    """The same window as pieces of patchwork.py, with a half circle for its head when `crown` is
    set: (the pieces, their outline)."""
    inside, lower, upper_pane, lower_pane = _boxes(a, z, w)
    depth = {k: back + v for k, v in w["depths"].items()}

    def shape(b):
        return arched(*b, ROUND) if crown else box(*b)

    whole, clear = shape((*a, *z)), shape(inside)
    casing = band(whole, clear) if crown else around(whole, [clear])
    out = [Piece(r, depth["casing"], "frame") for r in casing]
    over = shape((*inside[:2], lower[3], inside[3]))
    pane = shape(upper_pane)
    out += [Piece(r, depth["upper"], "frame") for r in _frame(over, pane, crown)]
    out += [Piece(r, depth["lower"], "frame") for r in around(box(*lower), [box(*lower_pane)])]
    out += [Piece(pane, depth["upper_pane"], "glass")]
    return [*out, Piece(box(*lower_pane), depth["lower_pane"], "glass")], whole


def _frame(over, pane, crown):
    """What the upper sash shows round its pane, which stands on the lower sash."""
    if crown:
        return band(over, pane, foot=False)
    (a0, z0), (a1, _), (_, z1), _ = over
    (b0, _), (b1, _), (_, h), _ = pane
    return [box(a0, b0, z0, z1), box(b1, a1, z0, z1), box(b0, b1, h, z1)]


def band(outer, inner, foot=True):
    """The band between two round-headed outlines with the same number of points."""
    pairs = list(zip(outer, inner, strict=True))
    last = len(pairs) - 1
    ways = [(k, k + 1) for k in range(1, last)] + [(last, 0)] + ([(0, 1)] if foot else [])
    return [[pairs[i][0], pairs[j][0], pairs[j][1], pairs[i][1]] for i, j in ways]


def cellar(a, z, w):
    """A cellar window: a deep opening with a narrow frame round one pane."""
    c = w["frame"]
    return [
        Patch(*a, *z, w["back"], "frame"),
        Patch(a[0] + c, a[1] - c, z[0] + c, z[1] - c, w["back"] + 0.04, "glass"),
    ]
