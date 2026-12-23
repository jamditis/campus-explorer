"""The hall's double-hung windows as pieces of a wall's skin (facade/patchwork.py). Pure."""

from facade.patchwork import Piece, arched, around, box

ROUND = 20  # straight pieces of a half circle, the same in every ring round one arch


def shape(a0, a1, z0, z1, round_head):
    """A window's outline and what it is `e` further in: a function of e."""
    if round_head:
        return lambda e: arched(a0 + e, a1 - e, z0 + e, z1 - e, ROUND)
    return lambda e: box(a0 + e, a1 - e, z0 + e, z1 - e)


def window(a, z, meet, front, s, round_head=False, blind=0):
    """The pieces of a window between two values of `a` and of `z`: a casing whose face lies `front`
    behind the wall's, a stop, the upper sash and, further in, the lower one; one rail at half
    height, the middle of it at `meet`. `blind` is how far a blind hangs down: 1 covers the upper
    pane, 2 the lower one too; `s` are the sizes that all windows share. High up on a wall the stop
    is left out: its size is 0 and the casing is as wide as both."""
    (a0, a1), (z0, z1), (stop, upper, lower) = a, z, s["steps"]
    ring, e, f = shape(a0, a1, z0, z1, round_head), s["casing"], s["casing"] + s["stop"]
    low, high, bar = meet - s["rail"] / 2, meet + s["rail"] / 2, s["bar"]
    out = [Piece(r, front, "frame") for r in around(ring(0), [ring(e)])]
    front += stop
    if s["stop"]:
        out += [Piece(r, front, "frame") for r in around(ring(e), [ring(f)])]
    front += upper
    b0, b1, foot, head = a0 + f, a1 - f, z0 + f, z1 - f
    sash = shape(b0, b1, low, head, round_head)(0)
    pane = shape(b0 + bar, b1 - bar, high, head - bar, round_head)(0)
    out += [Piece(r, front, "frame") for r in around(sash, [pane])]
    out += _panes(b0 + bar, b1 - bar, high, head - bar, front + s["pane"], round_head, blind)
    front += lower
    sill = foot + s["foot"]
    out.append(Piece(_cup(b0, b1, foot, low, bar, sill), front, "frame"))
    return out + lower_pane((b0 + bar, b1 - bar), (sill, low), front + s["pane"], blind)


def lower_pane(a, z, d, blind):
    """The lower sash's pane, with the end of a blind that hangs down past the meeting rail."""
    edge = z[1] - ((blind or 0) - 1) * (z[1] - z[0])
    if edge >= z[1]:
        return [Piece(box(*a, *z), d, "glass")]
    if edge <= z[0] + 0.02:
        return [Piece(box(*a, *z), d, "blind")]
    return [Piece(box(*a, z[0], edge), d, "glass"), Piece(box(*a, edge, z[1]), d, "blind")]


def _cup(a0, a1, z0, z1, bar, sill):
    """The stiles and the foot rail of the lower sash; its upper rail hides behind the other's."""
    inner = [(a1 - bar, z1), (a1 - bar, sill), (a0 + bar, sill), (a0 + bar, z1)]
    return [(a0, z0), (a1, z0), (a1, z1), *inner, (a0, z1)]


def _panes(a0, a1, z0, z1, d, round_head, blind):
    if not blind or blind >= 1:
        whole = shape(a0, a1, z0, z1, round_head)(0)
        return [Piece(whole, d, "blind" if blind else "glass")]
    edge = z1 - blind * (z1 - z0)  # stays under the spring of a round head
    top = shape(a0, a1, edge, z1, round_head)(0)
    return [Piece(box(a0, a1, z0, edge), d, "glass"), Piece(top, d, "blind")]
