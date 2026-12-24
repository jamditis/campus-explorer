"""The painted west wall of the Annex: sixteen round-headed arches and the words RED HAWK COUNTRY,
one letter to an arch. Paint on a flat wall: two sheets a few millimetres before it, without any
edge of their own; the colours of a sheet lie beside each other, never one on another. Pure; places
in mural.json are metres along the wall from its north end, read from the street, and heights."""

from facade import blocks
from facade.patchwork import Piece, arched, around, box, skin

LAYERS = (("white", "black"), ("black", "red"))  # each colour of a letter and what lies in it


def _headed(a0, a1, crown):
    """The way over an arch from its right foot to its left one."""
    ring = arched(a0, a1, 0.0, crown)
    return [*ring[1:], ring[0]]


def arch(n):
    """The pieces [(ring, what)] of one arch round its middle, its foot at 0."""
    half, t, (i0, i1), (l0, l1) = n["wide"] / 2, n["rim"], n["inner"]["a"], n["light"]["a"]
    over = _headed(-half, half, n["high"])
    under = _headed(-half + t, half - t, n["high"] - t)
    niche = _headed(i0, i1, n["inner"]["high"])
    h = n["light"]["high"]
    band = [*niche[::-1], (l0, 0.0), (l0, h), (l1, h), *under[1:]]
    return [
        ([*over, *under[::-1]], "arch_line"),
        (band, "arch_band"),
        (niche, "arch_niche"),
        (box(l0, l1, 0.0, h), "arch_light"),
    ]


def letter(n):
    """The pieces of one letter. Its shapes are [outline, holes...] in red, in black round that and
    in white round the black."""
    out = [(ring, "letter_red") for ring in around(n["red"][0], n["red"][1:])]
    for what, inner in LAYERS:
        outline, *holes = n[what]
        eyes = n[inner][1:]
        # where two arms of a letter come close, the line round them closes a gap of bare paint
        gaps = [h for h in holes if not any(_within(h, eye) for eye in eyes)]
        rings = around(outline, [n[inner][0], *gaps])
        for eye in eyes:
            rings += around(eye, [h for h in holes if _within(h, eye)])
        out += [(ring, "letter_" + what) for ring in rings]
    return out


def _within(ring, other):
    (x0, x1), (y0, y1) = ((min(v), max(v)) for v in zip(*other, strict=True))
    return all(x0 <= x <= x1 and y0 <= y <= y1 for x, y in ring)


def parts(p):
    line, _ = blocks.side(p["wall"], 0)
    made = {}
    low, high = p["out"]
    groups = [
        ([([(a + x, foot + z) for x, z in ring], what) for ring, what in arch(p["arch"])], low)
        for a, foot in p["arches"]
    ]
    groups += [(letter(n), high) for n in p["letters"]]
    for pieces, off in groups:
        for what, faces in skin(line, [Piece(r, -off, what) for r, what in pieces]).items():
            made.setdefault(what, []).extend(faces)
    return [("_UNVERIFIED", list(made.items()), [])]
