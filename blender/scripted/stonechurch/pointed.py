"""Pointed openings in a wall and what stands in them, told by lists in a plan. Pure; a shape is
a convex ring of (a, z), anticlockwise as seen from outside, as facade/patchwork.py takes it."""

import math

from facade.patchwork import Piece, arc, around, box

HEAD = 7  # how many sides each half of a pointed head has


def lancet(a0, a1, foot, spring, crown, n=HEAD):
    """A pointed head of two arcs that begin upright at `spring` and meet at `crown`."""
    w, h, m = (a1 - a0) / 2, crown - spring, (a0 + a1) / 2
    r = (h * h + w * w) / (2 * w)
    turn = math.atan2(h, r - w)
    half = [(r - r * math.cos(turn * i / n), r * math.sin(turn * i / n)) for i in range(n)]
    right = [(a1 - x, spring + z) for x, z in half]
    left = [(a0 + x, spring + z) for x, z in reversed(half)]
    return [(a0, foot), (a1, foot), *right, (m, crown), *left]


def depressed(a0, a1, foot, spring, crown, n=HEAD):
    """A wide low head: each half bends most near the spring and runs nearly straight to the top."""
    m, w, h = (a0 + a1) / 2, (a1 - a0) / 2, crown - spring
    half = []
    for i in range(n):
        t = i / n
        k = 2 * t * (1 - t)
        half.append((w * (k * 0.32 + t * t), h * (k * 0.68 + t * t)))
    right = [(a1 - x, spring + z) for x, z in half]
    left = [(a0 + x, spring + z) for x, z in reversed(half)]
    return [(a0, foot), (a1, foot), *right, (m, crown), *left]


SHAPES = {
    "lancet": lancet,
    "depressed": depressed,
    "box": box,
    "round": lambda a, z, r: arc((a, z), r, 0, 360, 18)[:-1],
    "diamond": lambda a, z, w, h: [(a, z - h), (a + w, z), (a, z + h), (a - w, z)],
    "poly": lambda *points: [tuple(p) for p in points],
}


def shape(v):
    """The ring of {name of the shape: its numbers}, and what the entry says besides."""
    (name, numbers), *_ = v.items()
    return SHAPES[name](*numbers)


def outlines(wall):
    return [shape(v["shape"]) for v in wall.get("openings", [])]


def pieces(wall):
    """The whole face of a wall for patchwork.skin: the wall round its openings, in each opening its
    frame, in each frame its panes. `fields` part a wide wall, each opening whole in one of them."""
    out, holes = [], outlines(wall)
    for field in wall.get("fields", [wall["ring"]]):
        a0, a1 = min(p[0] for p in field), max(p[0] for p in field)
        z0, z1 = min(p[1] for p in field), max(p[1] for p in field)
        mine = [h for h in holes if a0 < h[0][0] < a1 and z0 < h[0][1] < z1]
        out += [Piece(r, 0.0, wall["what"]) for r in around([tuple(p) for p in field], mine)]
    for v in wall.get("openings", []):
        lights = [shape(q) for q in v.get("lights", [])]
        out += [Piece(r, v["deep"], v["frame"]) for r in around(shape(v["shape"]), lights)]
        for ring, q in zip(lights, v.get("lights", []), strict=True):
            out.append(
                Piece(ring, v["deep"] + q.get("back", 0.05), q.get("what", "glass"), v["frame"])
            )
    return out
