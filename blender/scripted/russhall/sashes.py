"""Russ Hall's window kinds as patches and pieces of a wall: brown sash windows alone, in pairs and
in threes, the raised panels beside them, and the round arches with their fan lights. Pure; `a` runs
to the right along a wall as seen from outside, `d` into it, `z` up.
"""

import math

from facade import patchwork, relief
from facade.patchwork import Piece, arc, around, box
from facade.relief import Patch

EDGE = 0.12  # m: how far over an arch the wall is cut out for it
PARTS = 18  # of a half circle


def sash(a, z, w, lights=None, meeting=True):
    """The patches of a brown window: a flat casing nearly flush with the wall, behind it a sash in
    each light, the upper pane in its frame and the wider lower one. `lights` are the clear spans
    between the casing's posts, from the window's left side; without them there is one."""
    (a0, a1), (z0, z1), bar, slim = a, z, w["frame"], w["stile"]
    casing, inner, upper, lower = w["depths"]
    out = [Patch(a0, a1, z0, z1, casing, "frame")]
    for x, y in lights or [(bar, a1 - a0 - bar)]:
        x, y, foot, head = a0 + x, a0 + y, z0 + bar, z1 - bar
        out.append(Patch(x, y, foot, head, inner, "frame"))
        if not meeting:
            out.append(Patch(x + slim, y - slim, foot + slim, head - slim, upper, "glass"))
            continue
        rail = z0 + w["meeting"] * (z1 - z0)
        out.append(Patch(x + slim, y - slim, rail + slim / 2, head - slim, upper, "glass"))
        out.append(Patch(x + 0.02, y - 0.02, foot + 0.03, rail - slim / 2, lower, "glass"))
    return out


def pair(wide, w):
    """The two lights of a pair of windows with one broad post between them."""
    bar, half = w["frame"], w["mullion"] / 2
    return [(bar, wide / 2 - half), (wide / 2 + half, wide - bar)]


def raised(a, z, line):
    """A flat panel that stands a little out of the wall, with a narrow step all round."""
    (a0, a1), (z0, z1) = a, z
    return [
        Patch(a0, a1, z0, z1, -0.012, "wall"),
        Patch(a0 + line, a1 - line, z0 + line, z1 - line, -0.024, "wall"),
    ]


def panels(ends, taken, p):
    """The raised panels of a storey: one in each gap between the spans that are `taken` and beside
    the ends of the wall, unless it is too narrow."""
    out, edge = [], ends[0] + p["from_corner"]
    for a0, a1 in [*sorted(taken), (ends[1] - p["from_corner"] + p["from_window"], ends[1])]:
        gap = edge, a0 - p["from_window"]
        if gap[1] - gap[0] > p["least"]:
            out += raised(gap, p["z"], p["line"])
        edge = a1 + p["from_window"]
    return out


def _dome(c, r, z, foot=None):
    """A half circle over the height z, down to `foot` where there is one."""
    low = [] if foot is None else [(c - r, foot), (c + r, foot)]
    return [*low, *arc((c, z), r, 0, 180, PARTS)]


def _sector(c, z, r0, r1, t0, t1, slim):
    """A pane between two circles and two rays, from one angle to another, `slim` clear of the
    middle of each ray."""
    ways = []
    for r, turn in ((r1, (t0, t1)), (r0, (t1, t0))):
        off = math.degrees(slim / r)
        a, b = (t + (off if t == t0 else -off) for t in turn)
        ways += arc((c, z), r, a, b, 4)
    return ways


def brown_arch(c, o):
    """The pieces of a brown arch: casing, two posts, a transom, a fan of four dark lights round a
    lunette, two casements between side lights, and wooden panels under the sill rail."""
    half, foot, z, crown = o["wide"] / 2, o["foot"], o["transom"], o["crown"]
    spring, e, post, inner = crown - half, o["casing"], o["post"] / 2, o["lunette"]
    whole = [(c - half, foot), (c + half, foot), *arc((c, spring), half, 0, 180, PARTS)]
    clear = half - e
    body = [(c - clear, foot), (c + clear, foot), *arc((c, spring), clear, 0, 180, PARTS)]
    rail, low, high = o["rail"], z - 0.035, z + 0.035
    lights = [box(c - clear + 0.03, c - inner - post, rail[1], low)]
    lights.append(box(c + inner + post, c + clear - 0.03, rail[1], low))
    leaf = o["leaf"]
    lights.append(box(c - inner + post + leaf, c - leaf, rail[1] + leaf, low - leaf))
    lights.append(box(c + leaf, c + inner - post - leaf, rail[1] + leaf, low - leaf))
    fan = [_sector(c, high, inner + 0.04, clear - 0.06, 45 * k, 45 * k + 45, 0.02)
           for k in range(4)]  # fmt: skip
    lunette = _dome(c, inner - 0.035, high)
    wood = o["panel"]
    edges = (-clear, -inner - post, inner + post, clear)
    boards = [box(c + x + 0.07, c + y - 0.07, wood[0], wood[1])
              for x, y in zip(edges, edges[1:], strict=False)]  # fmt: skip
    d = o["depths"]
    pieces = [Piece(r, d["casing"], "frame") for r in _ring(whole, body)]
    pieces += [
        Piece(r, d["frame"], "frame") for r in around(body, [*lights, *fan, lunette, *boards])
    ]
    pieces += [Piece(r, d["glass"], "glass") for r in lights]
    pieces += [Piece(r, d["fan"], "panel") for r in fan]
    pieces += [Piece(r, d["frame"] + 0.015, "panel") for r in boards]
    return [*pieces, Piece(lunette, d["frame"] + 0.02, "lunette")], whole


def white_arch(c, o):
    """The pieces of a white arch: a deep reveal, a white frame with one post and two rails.
    The panes right under the transom are frosted."""
    half, foot, crown, bar = o["wide"] / 2, o["foot"], o["crown"], o["bar"]
    spring, d = crown - half, o["depths"]
    whole = [(c - half, foot), (c + half, foot), *arc((c, spring), half, 0, 180, PARTS)]
    r, z, post = half - bar, o["transom"], o["post"] / 2
    turn = math.degrees(math.acos(post / r))
    first = math.degrees(math.asin(min(1.0, max(0.0, (z + 0.04 - spring) / r))))
    quarter = arc((0, spring), r, first, turn, PARTS // 2)
    right = [(post, z + 0.04), *([] if first else [(r, z + 0.04)]), *quarter]
    levels = o["lights"]
    lower = [(post, r, z0, z1) for z0, z1 in levels]
    ups = [[(c + a, h) for a, h in right], [(c - a, h) for a, h in reversed(right)]]
    downs = [box(c + a, c + b, *h) for x, y, *h in lower for a, b in ((x, y), (-y, -x))]
    pieces = [Piece(p, d["frame"], "frame_white") for p in around(whole, [*ups, *downs])]
    pieces += [Piece(p, d["glass"], "glass") for p in [*ups, *downs[2:]]]
    pieces += [Piece(p, d["glass"], "frosted") for p in downs[:2]]
    return pieces, whole


def _ring(outer, inner):
    """The band between two outlines that share the line of their feet and have the same number of
    points."""
    left, right = (
        [outer[-1], outer[0], inner[0], inner[-1]],
        [outer[1], outer[2], inner[2], inner[1]],
    )
    out = [left, right]
    pairs = zip(outer[2:], outer[3:], inner[2:], inner[3:], strict=False)
    return [*out, *([p, q, s, r] for p, q, r, s in pairs)]


def cut(outline):
    """The hole in a wall's skin for an arch and a little of the wall round it."""
    (a0, a1), (z0, z1) = ((min(v), max(v)) for v in zip(*outline, strict=True))
    return Patch(a0 - EDGE, a1 + EDGE, z0 - EDGE, z1 + EDGE, 0.0, None)


def fill(line, made, hole, pieces, outline):
    """The skin `made` with an arch and the wall round it in the hole that was left for them."""
    (a0, a1), (z0, z1) = hole.a, hole.z

    def way(p):
        """How far a point lies along the hole's edge from its lower left corner, or None."""
        (a, d), z = line.reach(p[:2]), p[2]
        if abs(d) > 1e-3 or not (a0 - 1e-3 < a < a1 + 1e-3 and z0 - 1e-3 < z < z1 + 1e-3):
            return None
        wide, tall = a1 - a0, z1 - z0
        sides = ((z - z0, a - a0), (a1 - a, wide + z - z0), (z1 - z, wide + tall + a1 - a))
        near = [t for off, t in sides if abs(off) < 1e-3]
        near += [2 * wide + tall + z1 - z] if abs(a - a0) < 1e-3 and z > z0 + 1e-3 else []
        return min(near) if near else None

    edge = {t: (line.reach(p[:2])[0], p[2]) for p in relief.rim(made) if (t := way(p)) is not None}
    ring = [edge[t] for t in sorted(edge)]
    wall = [Piece(r, 0.0, "wall") for r in around(ring, [outline])]
    return relief.merged(made, patchwork.skin(line, [*wall, *pieces]))
