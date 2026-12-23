"""The outer wall of a wing: the hall with the great windows to the north, two storeys of class
rooms to the south. Pure.

Lengths in the plan count from the wall's north end. `side` is 1 for the west wing, whose wall runs
to the south as seen from outside, and -1 for the east wing, where everything is turned round.
"""

from facade import corners
from facade.corners import Cornered
from facade.patchwork import Piece, box

from . import brows, curtain, front, lettering, sashes, sidedoor, wingwall
from .wingwall import WINGS, layers


class Part:
    """One of the wall's two parts: its line, and what turns a length into the line's `a`."""

    def __init__(self, p, side, ends):
        self.long, self.side = p["long"], side
        (s, u), n = p["start"], p["long"]
        start, way = ((s, u), -90) if side > 0 else ((s, u - n), 90)
        self.line = Cornered(start, way, n, ends if side > 0 else ends[::-1])

    def a(self, v):
        return v if self.side > 0 else self.long - v

    def span(self, v, half):
        return self.a(v) - half, self.a(v) + half

    def all(self, values):
        return sorted(self.a(v) for v in values)

    def skin(self, pieces, gap=()):
        """The wall and its plinth band, which leaves out what lies between the two `gap`s."""
        cuts = [0, *gap, self.long]
        spans = zip(cuts[::2], cuts[1::2], strict=True)
        band = [f for a0, a1 in spans for f in wingwall.plinth(self.line, a0, a1)]
        return [*wingwall.skin(self.line, pieces).items(), ("wall", band)]

    def base(self, windows, foot, cut=()):
        return wingwall.base(self.long, sorted([self.a(v), *w] for v, *w in windows), foot, cut)


def hall(p, plan, side, foot, door=None):
    """The north part, with a narrow window at its south end that the string course runs round and,
    on the east side, a `door` under it."""
    part, n, s = Part(p, side, (True, False)), p["narrow"], WINGS["string"]
    (a0, a1), z, (tall, more) = part.span(n["at"], n["half"]), n["z"], n["apron"]
    out, slab = s["out"], (a0 - more, a1 + more, z[0] - tall, z[0])
    b0, b1 = part.span(n["at"], n["round"])
    top = n["label"] - 0.03
    pieces = sashes.window((a0, a1), z, n["meet"], n["front"], WINGS["sash"])
    pieces.append(Piece(box(*slab), -out, "wall"))
    pieces += layers((b0, b1), (s["z"][1], top), [(a0, a1, *z)], -out)
    holes = [(a0, a1, *z), slab, (b0, b1, s["z"][1], top)]
    under, gap = [], ()
    if door:
        more, over, under, gap = sidedoor.wall(part.a(door["at"]), door, foot)
        pieces, holes = pieces + more, holes + over
    pairs = sorted((part.a(c), b) for c, b in zip(p["great"], p["blinds"], strict=True))
    greats, blinds = zip(*pairs, strict=True)
    pieces = wingwall.hall(p["long"], greats, blinds, pieces, holes)
    pieces += part.base(p["small"], foot, under)
    v = plan["label"]
    hood = (a0 - v["more"], a1 + v["more"])
    made = [*part.skin(pieces, gap), ("wall", brows.label(part.line, hood, n["label"], v))]
    return part, made


def rooms(p, plan, side, foot):
    """The south part: groups of windows in two storeys over the base. The plan's `blinds` say how
    far down each hangs, top storey first; without them the hall's noise does."""
    part, r = Part(p, side, (False, True)), plan["rooms"]
    top, low, slab, h = r["top"], r["square"], r["apron"], r["half"]
    door, cut = plain_door(part.a(p["door"]["at"]), p["door"], foot) if "door" in p else ([], [])
    pieces, holes, mould, bows, ends = door + part.base(p["small"], foot, cut), [], [], [], []
    z1, v = WINGS["string"]["z"][1], plan["label"]
    middles = [part.a(c) for group in p["groups"] for c in group["at"]]
    seen = [dict(zip(middles, row, strict=True)) for row in p.get("blinds", [])]
    for group in p["groups"]:
        spots = part.all(group["at"])
        bow = r["brow"]
        if len(spots) > 1:
            bow = {**bow, "half": min(b - a for a, b in zip(spots, spots[1:], strict=False)) / 2}
        for c in spots:
            a, sill = (c - h, c + h), low["z"][0] + group["fill"]
            shut = [row[c] for row in seen] or [front.blind(c, row) for row in (1, 2)]
            pieces += brows.window(
                a,
                top["z"],
                top["meet"],
                r["front"],
                WINGS["high"],
                top["radius"],
                shut[0],
            )
            square = (sill, low["z"][1])
            pieces += sashes.window(
                a, square, low["meet"], r["front"], WINGS["high"], False, shut[1]
            )
            if group["fill"]:
                pieces.append(Piece(box(*a, low["z"][0], sill), low["back"], "wall"))
            holes += [(*a, *low["z"]), (*a, z1, top["z"][1] + 0.02)]
            pieces += beside_head(a, top)
            skin, more = brows.brow(part.line, c, top["z"][1], bow)
            bows, ends = bows + skin, ends + more
        first, last = spots[0] - h, spots[-1] + h
        apron = (first - slab["more"], last + slab["more"], low["z"][0] - slab["tall"], low["z"][0])
        apron = (max(apron[0], 0.0), min(apron[1], part.long), *apron[2:])
        pieces.append(Piece(box(*apron), -slab["out"], "wall"))
        holes.append(apron)
        hood = max(first - v["more"], v["tall"] + 0.02), min(last + v["more"], part.long - 0.12)
        mould += brows.label(part.line, hood, low["label"], v)
    s, wall = WINGS["string"], WINGS["wall"]
    pieces += layers((0, part.long), (wall["join"], s["z"][0]), holes, 0.0)
    pieces += layers((0, part.long), s["z"], [], -s["out"])
    pieces += layers((0, part.long), (z1, wall["top"]), holes, 0.0)
    return part, [*part.skin(pieces), ("wall", [*mould, *ends]), ("round wall", bows)]


def plain_door(c, v, foot):
    """A single door in the base with a pane over it, where a window was: the window's sill has
    left an ear on each side. The pieces and the holes that they fill."""
    h, out, (z0, z1) = v["half"], WINGS["wall"]["out"], (v["sill"], v["head"])
    e, bar, (more, low, high, stand) = v["frame"], v["transom"], v["ear"]
    outline = box(c - h, c + h, z0, z1)
    leaf = box(c - h + e, c + h - e, z0 + 0.01, bar[0])
    pane = box(c - h + e, c + h - e, bar[1], z1 - e)
    pieces = curtain.fill(outline, [leaf, pane], v["front"] - out, 0.03, dark=(0,))
    pieces.append(Piece(box(c - h, c + h, foot, z0), -out - 0.03, "stone"))
    ears = [(c - h - more, c - h, low, high), (c + h, c + h + more, low, high)]
    pieces += [Piece(box(*ear), -out - stand, "wall") for ear in ears]
    return pieces, [(c - h, c + h, foot, z1), *ears]


def beside_head(a, top):
    """What the head's arc leaves of the wall in the rectangle round a top window."""
    head = brows.segment(*a, 0.0, top["z"][1], top["radius"])[2:]
    (a0, a1), z, half = a, top["z"][1] + 0.02, len(head) // 2
    right, left = head[: half + 1], head[half:]
    mid = right[-1][0]
    return [
        Piece([*reversed(right), (a1, z), (mid, z)], 0.0, "wall"),
        Piece([*reversed(left), (mid, z), (a0, z)], 0.0, "wall"),
    ]


def letters(part, p):
    line = corners.Cornered(part.line.start, -90 if part.side > 0 else 90, 1e9, (False, False))
    line.start = part.line.at(part.a(p["at"]))
    return ("letter", lettering.plates(line, p))
