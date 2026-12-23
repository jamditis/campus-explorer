"""The wall of the south gable: its curved top with the raised edge, the arches on it and the
openings in them, as pieces of one skin. Pure: `a` runs to the east from the gable's middle."""

import math

from facade.patchwork import Piece, arc, arched, around, box

from . import maindoor, sashes
from .sashes import ROUND


def mirrored(points):
    """The same points on the other side of the middle, in the order that keeps their way round."""
    return [(-a, z) for a, z in reversed(points)]


def _bow(circle, a0, a1, radius=None, over=True, parts=10):
    """The part of a circle over (or under) its middle, between two values of `a`."""
    (x, z), r = circle["centre"], radius or circle["radius"]
    first, last = (math.degrees(math.acos((a - x) / r)) for a in (a0, a1))
    return arc((x, z), r, *((first, last) if over else (-first, -last)), parts)


def _reach(circle, z, radius=None, side=1):
    """Where a circle comes to the height z on its right (or, with -1, its left) side."""
    (x, h), r = circle["centre"], radius or circle["radius"]
    return x + side * math.sqrt(r * r - (z - h) ** 2)


def _bulge(circle, z, a1, radius=None):
    """Up a circle's right side from the height z and over its top to a1."""
    (x, h), r = circle["centre"], radius or circle["radius"]
    first = math.degrees(math.asin((z - h) / r))
    return arc((x, h), r, first, math.degrees(math.acos((a1 - x) / r)), 10)


def edge(top, half):
    """The right half of the gable's outline, from the wall's side up to the belfry's wall."""
    scallop = top["scallop"]
    inner = _reach(scallop, top["shoulder"], side=-1)
    return [
        (half, top["flat"]),
        *_bulge(top["bulge"], top["flat"], top["step"]),
        *_bow(scallop, top["step"], inner, over=False),
        (top["belfry"], top["shoulder"]),
    ]


def rim(top, band, half):
    """The lower edge of the raised band along it, the same way."""
    scallop, r = top["scallop"], band["scallop"]
    inner = _reach(scallop, band["shoulder"], r, side=-1)
    return [
        (half, band["flat"]),
        *_bulge(top["bulge"], band["flat"], band["step"], band["bulge"]),
        *_bow(scallop, band["step"], inner, r, over=False),
        (band["end"], band["shoulder"]),
        (band["end"], top["shoulder"]),
    ]


def quatrefoil(q, more=0.0, lobes=True):
    """The outline of the four-lobed window, `more` wider on every side; without its side lobes it
    is the middle light."""
    (x, r), (w, h), (c, tall, k) = q["lobe"], q["bar"], q["tall"]
    r, w, h, c, tall, k = (v + more for v in (r, w, h, c, tall, k))
    side = [(w, -h), *(_lobe(x, r, w) if lobes else []), (w, h)]
    top = [(c, h), *arc((c - k, tall - k), k, 0, 90, 8)]
    half = [*((a, -z) for a, z in reversed(top)), *side, *top]
    return [(a, q["z"] + z) for a, z in [*half, *mirrored(half)]]


def lobe(q, more):
    """Its right side light, whose frame is `more` narrower than the opening (a minus)."""
    (x, r), w = q["lobe"], q["bar"][0]
    return [(a, q["z"] + z) for a, z in _lobe(x, r + more, w)]


def _lobe(x, r, w):
    turn = math.degrees(math.acos((w - x) / r))
    return arc((x, 0), r, -turn, turn, 18)


def wall(p):
    """The pieces of the whole wall."""
    half, foot = p["wall"]["half"], p["wall"]["foot"]
    spring, ledge = p["impost"]["z"], p["string"]["z"][1]
    big, one, low, q = p["big"], p["single"], p["square"], p["quatrefoil"]
    belfry, door = p["belfry"], p["door"]

    def over(at, r):
        """Over an arch that stands on the impost's level, from its left foot to its right one."""
        return arc((at, spring), r, 180, 0, ROUND)

    out = []
    # over the impost: between the arches and the raised edge
    r1, r2 = big["half"] + big["band"], one["half"] + one["band"]
    side = rim(p["top"], p["band"], half)
    up = [*side, (p["top"]["belfry"], p["top"]["shoulder"]), (p["top"]["belfry"], p["top"]["eave"])]
    upper = [
        *over(-one["at"], r2), *over(0, r1), *over(one["at"], r2),
        (half, spring), *up, (0, p["top"]["apex"]), *mirrored(up), (-half, spring),
    ]  # fmt: skip
    bell = arched(-belfry["half"], belfry["half"], belfry["sill"], belfry["crown"], ROUND)
    field = quatrefoil(q, q["surround"])
    out += [Piece(r, 0, "wall") for r in around(upper, [field, bell])]
    outer = edge(p["top"], half)
    out += [Piece(r, -p["band"]["out"], "wall") for r in _both([*reversed(side), *outer])]
    # the arches: flat raised bands round the recesses
    for at, a in ((-one["at"], one), (0, big), (one["at"], one)):
        r = a["half"]
        ring = [*over(at, r), *reversed(over(at, r + a["band"]))]
        out.append(Piece(ring, -a["out"], "wall"))
    # between the string course and the impost
    inner, outer_ = one["at"] - one["half"], one["at"] + one["half"]
    for a0, a1 in ((outer_, half), (big["half"], inner)):
        out += [Piece(r, 0, "wall") for r in _both(box(a0, a1, ledge, spring))]
    # under the string course, with the square windows; the base stands out from the wall
    join, proud = p["plinth"]["join"], p["plinth"]["base"]
    lower, base = (_both(box(big["half"], half, *z))[::-1] for z in ((join, ledge), (foot, join)))
    for at, over_, under in zip(low["at"], lower, base, strict=True):
        hole = box(at - low["half"], at + low["half"], *low["z"])
        out += [Piece(r, 0, "wall") for r in around(over_, [hole])]
        inlet = []
        if at < 0:  # the box with the fire hoses' couplings, west of the steps
            inlet.append(box(*p["inlet"]["a"], *p["inlet"]["z"]))
            out.append(Piece(inlet[0], p["inlet"]["deep"] - proud, "iron", "iron"))
        out += [Piece(r, -proud, "wall") for r in around(under, inlet)]
    # the backs of the recesses
    for sign in (-1, 1):
        out += _recess(p, sign * one["at"], one["half"], one["deep"], [sign * one["at"]])
    pair = [-p["arched"]["at"][0], p["arched"]["at"][0]]
    out += _recess(p, 0, big["half"], big["deep"], pair, p["round"])
    arch = arched(-door["half"], door["half"], door["foot"], door["crown"], ROUND)
    side_ = [
        (-big["half"], door["foot"]),
        arch[0],
        *arch[2:][::-1],
        arch[1],
        (big["half"], door["foot"]),
    ]
    out.append(Piece(box(-big["half"], big["half"], foot, door["foot"]), big["deep"], "wall"))
    out += maindoor.pieces(door, big["deep"])
    out.append(Piece([*side_, (big["half"], ledge), (-big["half"], ledge)], big["deep"], "wall"))
    # the windows
    w, sash, blind = p["arched"], p["sash"], p["blinds"]
    places = [(-one["at"], one), *((a, big) for a in pair), (one["at"], one)]
    for (at, recess), share in zip(places, blind["arched"], strict=True):
        a, z = (at - w["half"], at + w["half"]), (w["foot"], spring + w["half"])
        front = recess["deep"] + sash["reveal"]
        out += sashes.window(a, z, w["meet"], front, sash, True, share)
    for at, share in zip(low["at"], blind["square"], strict=True):
        a = (at - low["half"], at + low["half"])
        out += sashes.window(a, low["z"], low["meet"], low["front"], sash, False, share)
    return [*out, *_field(q, field)]


def _both(ring):
    return [ring, mirrored(ring)]


def _recess(p, at, r, deep, windows, eye=None):
    """The back of a round-headed recess that stands on the string course, round its windows and
    round the small round one, whose frame stands out."""
    spring, ledge, w = p["impost"]["z"], p["string"]["z"][1], p["arched"]
    foot = []
    for a in windows:
        lights = arched(a - w["half"], a + w["half"], ledge, spring + w["half"], ROUND)
        foot += [lights[0], *lights[2:][::-1], lights[1]]
    ring = [(at - r, ledge), *foot, (at + r, ledge), *arc((at, spring), r, 0, 180, ROUND)]
    if not eye:
        return [Piece(ring, deep, "wall")]
    hole, light = (arc((at, eye["z"]), eye["radius"] - e, 0, 360, 28)[:-1] for e in (0, eye["bar"]))
    out = [Piece(r_, deep, "wall") for r_ in around(ring, [hole])]
    out += [Piece(r_, deep - eye["out"], "frame") for r_ in around(hole, [light])]
    return [*out, Piece(light, deep - eye["out"] + eye["pane"], "frosted")]


def _field(q, field):
    """The four-lobed window: its raised surround, the frame with the two bars, three panes."""
    opening = quatrefoil(q)
    out = [Piece(r, -q["out"], "wall") for r in around(field, [opening])]
    panes = [quatrefoil(q, -q["frame"], lobes=False), *_both(lobe(q, -q["frame"]))]
    out += [Piece(r, q["back"], "frame") for r in around(opening, panes)]
    return [*out, *(Piece(r, q["back"] + q["pane"], "frosted") for r in panes)]
