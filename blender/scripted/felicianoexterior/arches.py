"""Round-headed openings of the Feliciano School of Business as patchwork pieces: the arched window
in its archivolt, and what stands under it, down to the ground. Pure; places are (a, z) on the
wall's line, depths count into the wall."""

from facade.patchwork import Piece, box

from . import windows


def notched(places, z, arch, e):
    """A wall from `z[0]` up between two places, with an arch cut out of its foot."""
    (a0, a1), (z0, z1) = places, z
    left, right, *curve = arch.ring(e, z0)
    return [(a0, z0), left, *reversed(curve), right, (a1, z0), (a1, z1), (a0, z1)]


def dressed(arch, v, places, z, d=0.0):
    """The wall round an arch from `z[0]` up, with its raised band and the bead round that."""
    band, bead = v["wide"], v["wide"] + v["bead"]
    return [
        Piece(notched(places, z, arch, bead), d, "wall"),
        Piece(arch.head(band, bead, z[0]), d - v["proud"], "wall"),
        Piece(arch.head(0.0, band, z[0]), d - 0.5 * v["proud"], "wall"),
    ]


def under(arch, n, bay, d, line):
    """What fills an opening under the sill of its arched window: a panel, the lower window and a
    base, `d` behind the face. (pieces, bars)"""
    a0, a1 = arch.mid - arch.r, arch.mid + arch.r
    sill, foot, (low, high) = bay["sill"], bay["foot"], bay["lower"]
    out = [
        Piece(box(a0, a1, sill, arch.foot), d - bay["out"], "wall"),
        Piece(box(a0, a1, low - 0.16, low), d - bay["out"], "cap"),
        Piece(box(a0, a1, foot, low - 0.16), d, "stone"),
    ]
    z = high
    for tall, back in bay.get("head", ()):  # the mouldings along the panel's lower edge
        out.append(Piece(box(a0, a1, z, z + tall), d + back, "wall"))
        z += tall
    out.append(Piece(box(a0, a1, z, sill), d - bay["panel"], "wall"))
    pieces, bars = windows.square_head(line, (a0, a1), (low, high), n, d)
    return out + pieces, bars
