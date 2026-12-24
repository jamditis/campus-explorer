"""The windows of the Feliciano School of Business: a frame and its glass as patches on a wall of
facade/outline.py or as pieces of a patchwork, and the bars between the panes as closed boxes
before the glass, which every window function gives back. Pure."""

import math

from facade import patchwork
from facade.mass import upright
from facade.patchwork import Piece, around, box

STEP = 0.013  # m: how far bars that cross lie behind each other
THIN = 0.065  # m: up to this width a bar is a wedge


def light(body, side, places, z, n, b):
    """The glass of a window, `b` inside its opening and `deep` behind its frame."""
    a0, a1 = sorted(places)
    glass = (a0 + b, a1 - b), (z[0] + b, z[1] - b)
    body.patch(side, *glass, n["back"] + n["deep"], "glass")


def sash(body, side, places, z, n):
    """The usual window: a heavy cross, the lower lights in rows. Gives its bars."""
    (a0, a1), (z0, z1), b, thin = body.a(side, *places), z, n["bar"], n["thin"]
    body.patch(side, places, z, n["back"], "frame")
    light(body, side, places, z, n, b)
    head = z1 - n["head"]
    low, high = z0 + b, head - n["transom"] / 2
    rails = [(head, n["transom"])]
    rails += [(low + (high - low) * i / n["rows"], thin) for i in range(1, n["rows"])]
    bounds = (a0 + b / 2, a1 - b / 2), (z0 + b / 2, z1 - b / 2)
    post = [((a0 + a1) / 2, n["post"])]
    return crossed(body.line(side), bounds, None, n, n["back"], post, rails, [], None)


def small(body, side, places, z, n):
    """The stairs' little window: four panes."""
    (a0, a1), (z0, z1), b = body.a(side, *places), z, n["bar"]
    body.patch(side, places, z, n["back"], "frame")
    light(body, side, places, z, n, b)
    bounds = (a0 + b / 2, a1 - b / 2), (z0 + b / 2, z1 - b / 2)
    post, rail = [((a0 + a1) / 2, n["thin"])], [((z0 + z1) / 2, n["thin"])]
    return crossed(body.line(side), bounds, None, n, n["back"], post, rail, [], None)


def ribbon(body, side, places, z, n, lights):
    """The band under an eave: casements of four panes between heavy posts, and over them a row of
    lights with thin ones."""
    r, thin, line = n["ribbon"], n["thin"], body.line(side)
    (a0, a1), b, (l0, l1), (h0, h1) = body.a(side, *places), r["bar"], r["low"], r["high"]
    body.patch(side, places, z, n["back"], "frame")
    light(body, side, places, (l0 - b, l1 + b), n, b)
    light(body, side, places, (h0 - thin, h1 + thin), n, thin)
    wide = (a1 - a0) / lights
    posts = [a0 + wide * i for i in range(1, lights)]
    middles = [(a0 + wide * (i + 0.5), thin) for i in range(lights)]
    low = (a0 + b / 2, a1 - b / 2), (l0 - 0.03, l1 + 0.03)
    high = low[0], (h0 - thin / 2, h1 + thin / 2)
    heavy, rail = [(p, r["post"]) for p in posts], [((l0 + l1) / 2, thin)]
    out = crossed(line, low, None, n, n["back"], heavy, rail, middles, None)
    return out + crossed(line, high, None, n, n["back"], [(p, thin) for p in posts], [], [], None)


def wide(body, side, places, z, n):
    """The big window of a pavilion: three bays with a thin post in each, five rows."""
    g = n["wide"]
    (a0, a1), (z0, z1), b, thin = body.a(side, *places), z, g["bar"], n["thin"]
    body.patch(side, places, z, n["back"], "frame")
    light(body, side, places, z, n, b)
    third = (a1 - a0 - b) / 3
    heavy = [(a0 + b / 2 + third * i, g["post"]) for i in (1, 2)]
    middles = [(a0 + b / 2 + third * (i + 0.5), thin) for i in range(3)]
    head = z1 - g["head"]
    low, high = z0 + b, head - g["transom"] / 2
    rails = [(head, g["transom"])]
    rails += [(low + (high - low) * i / g["rows"], thin) for i in range(1, g["rows"])]
    bounds = (a0 + b / 2, a1 - b / 2), (z0 + b / 2, z1 - b / 2)
    return crossed(body.line(side), bounds, None, n, n["back"], heavy, rails, middles, None)


def panes(body, side, places, z, n):
    """The window in the arcade's passage: panes alike in columns and rows in a thin frame."""
    g, (a0, a1), (z0, z1), thin = n["panes"], body.a(side, *places), z, n["thin"]
    b, back = g["bar"], g["back"]
    body.patch(side, places, z, back, "frame")
    body.patch(
        side, (min(places) + b, max(places) - b), (z0 + b, z1 - b), back + n["deep"], "glass"
    )
    posts, rails = (
        [(p + (q - p) * i / count, thin) for i in range(1, count)]
        for p, q, count in ((a0, a1, g["columns"]), (z0, z1, g["rows"]))
    )
    bounds = (a0 + b / 2, a1 - b / 2), (z0 + b / 2, z1 - b / 2)
    return crossed(body.line(side), bounds, None, n, back, posts, rails, [], None)


def door(body, d, n):
    """A door leaf, or two, in a frame; round it a raised band, if it is not `plain`."""
    side, (a0, a1), (z0, z1), leaves = d["side"], d["at"], d["z"], d.get("leaves", 1)
    if not d.get("plain"):
        w = n["side"]
        body.patch(side, (a0 - w, a1 + w), (z0, z1 + n["top"]), -n["proud"], "wall")
    body.patch(side, d["at"], d["z"], n["back"], "frame")
    long = (a1 - a0 - 0.12) / leaves
    for i in range(leaves):
        x = a0 + 0.06 + i * long
        leaf = x + 0.01, x + long - 0.01
        body.patch(side, leaf, (z0 + 0.02, z1 - 0.06), n["back"] + 0.02, "door")
        if d.get("glazed"):
            for z in ((z0 + 0.25, z0 + 1.0), (z0 + 1.15, z1 - 0.2)):
                body.patch(side, (leaf[0] + 0.13, leaf[1] - 0.13), z, n["back"] + 0.045, "glass")


def dressed(body, side, group, z, n):
    """The flat raised bands round the windows of a group and their one sill in steps. Windows
    nearer to each other than `apart` have one band round them all; where it is broad between two
    of them, a fine seam runs up its middle."""
    w, s = n["side"], n["sill"]
    ends = [tuple(sorted(p)) for p in group]
    runs, seams = [list(ends[0])], []
    for a0, a1 in ends[1:]:
        gap = a0 - runs[-1][1]
        if gap < n["apart"]:
            seams += [a0 - gap / 2] if gap > 2 * w else []
            runs[-1][1] = a1
        else:
            runs.append([a0, a1])
    foot = z[0] - s["under"]
    for a0, a1 in runs:
        body.patch(side, (a0 - w, a1 + w), (foot, z[1] + n["top"]), -n["proud"], "wall")
    wide, deep = n["seam"]
    for a in seams:
        body.patch(side, (a - wide / 2, a + wide / 2), (foot, z[1] + n["top"]), deep, "wall")
    for high, out, past in s["steps"]:  # from under the windows down
        reach = ends[0][0] - past, ends[-1][1] + past
        body.patch(side, reach, (foot - high, foot), -out, "wall")
        foot -= high


def bars(line, bounds, clip, posts, rails, d):
    """Glazing bars as closed bodies between two depths `d`: `posts` and `rails` are (middle,
    width) within `bounds` ((a0, a1), (z0, z1)). With `clip`, a circle (centre, radius), the bars
    end on it. The thin ones narrow to an edge behind the glass."""
    (a0, a1), (z0, z1) = bounds
    out = []
    for mid, w in posts:
        p, q = mid - w / 2, mid + w / 2
        tops = [(q, z1), (p, z1)]
        if clip:
            (c, m), r = clip
            tops = [(a, m + math.sqrt(r * r - (a - c) ** 2)) for a in (q, p)]
        out += (upright if w > THIN else wedge)(line, [(p, z0), (q, z0), *tops], d)
    for mid, w in rails:
        low, high = mid - w / 2, mid + w / 2
        ring = [(a0, low), (a1, low), (a1, high), (a0, high)]
        if clip:
            (c, m), r = clip
            e, f = (math.sqrt(r * r - max(0.0, h - m) ** 2) for h in (low, high))
            ring = [(c - e, low), (c + e, low), (c + f, high), (c - f, high)]
        out += upright(line, ring, d) if w > THIN else wedge(line, [*ring[1:], ring[0]], d)
    return out


def wedge(line, ring, d):
    """A bar whose front is `ring`, with its ends at the first and the third side, and whose back
    is one edge."""
    p, q, r, s = ((*line.at(a, d[0]), z) for a, z in ring)
    low, high = (
        (*line.at((a + b) / 2, d[1]), (y + z) / 2) for (a, y), (b, z) in (ring[:2], ring[2:])
    )
    return [[p, q, r, s], [p, low, q], [q, low, high, r], [r, high, s], [s, high, low, p]]


def crossed(line, bounds, clip, n, d, heavy, rails, thin, foot):
    """The bars of a wide window. Heavy posts, rails and thin posts lie one behind the other, so
    that no two faces share a plane where they cross; the thin ones begin at `foot`."""
    a, (low, high) = bounds
    back = d + n["deep"] + 0.02
    out = bars(line, bounds, clip, heavy, [], (d + STEP, back))
    out += bars(line, bounds, clip, [], rails, (d + 2 * STEP, back))
    return out + bars(line, (a, (foot or low, high)), clip, thin, [], (d + 3 * STEP, back))


class Arch:
    """The outline of a round-headed opening `r` to both sides of `mid`, from `foot` to `crown`."""

    def __init__(self, mid, r, foot, crown, parts=32):
        self.mid, self.r, self.foot, self.spring, self.parts = mid, r, foot, crown - r, parts

    def ring(self, e=0.0, foot=None):
        """The outline moved out by `e`."""
        r, c = self.r + e, (self.mid, self.spring)
        low = self.foot if foot is None else foot
        curve = patchwork.arc(c, r, 0, 180, self.parts)
        return [(self.mid - r, low), (self.mid + r, low), *curve]

    def head(self, e0, e1, foot):
        """The band between two such outlines, open at the foot."""
        outer, inner = self.ring(e1, foot), self.ring(e0, foot)
        return [*outer[1:], outer[0], inner[0], *inner[:1:-1], inner[1]]


def round_head(line, arch, n, d):
    """A round-headed window: (the pieces that fill the arch, its bars)."""
    w, r = n["arched"], arch.r
    e, low = w["bar"], arch.foot
    inner = arch.ring(-e, low + e)
    pieces = [Piece(p, d, "frame") for p in around(arch.ring(), [inner])]
    pieces.append(Piece(inner, d + n["deep"], "glass"))
    heavy = [(arch.mid + 2 * r / 3 * (i - 0.5), w["post"]) for i in (0, 1)]
    thin = [(arch.mid + 2 * r / 3 * i, w["thin"]) for i in (-1, 0, 1)]
    rails = [(low + h, t) for h, t in w["rails"]]
    clip = (arch.mid, arch.spring), r - 0.6 * e
    bounds = (arch.mid - r + e / 2, arch.mid + r - e / 2), (low + e / 2, None)
    return pieces, crossed(line, bounds, clip, n, d, heavy, rails, thin, rails[0][0])


def square_head(line, places, z, n, d):
    """The window under a round-headed one, of the same width: (its pieces, its bars)."""
    w, (a0, a1), (z0, z1) = n["lower"], places, z
    e, third, mid = w["bar"], (a1 - a0) / 3, (a0 + a1) / 2
    hole = box(a0 + e, a1 - e, z0 + e, z1 - e)
    pieces = [Piece(p, d, "frame") for p in around(box(a0, a1, z0, z1), [hole])]
    pieces.append(Piece(hole, d + n["deep"], "glass"))
    heavy = [(mid + third * (i - 0.5), n["arched"]["post"]) for i in (0, 1)]
    thin = [(mid + third * i, n["arched"]["thin"]) for i in (-1, 0, 1)]
    rails = [(z1 - h, t) for h, t in w["rails"]]
    bounds = (a0 + e / 2, a1 - e / 2), (z0 + e / 2, z1 - e / 2)
    return pieces, crossed(line, bounds, None, n, d, heavy, rails, thin, None)
