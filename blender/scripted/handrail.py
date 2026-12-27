"""Glass guards with steel posts and rails along a stair or an edge inside. Pure Python (no bpy).

A floor's `rails` is a list of {"name", "path": [[x, y, z], ...] along the feet (up a stair: through
the nosings), "height" (default 1.05), "post": the widest gap between posts (default 1.25)}. Each
straight piece gets posts at its ends and even gaps between them, a pane from post to post, a rail
on top and a second one to hold on to.
"""

import math

HEIGHT, POST = 1.05, 1.25
PANE = (0.1, 0.94)  # a pane's foot and head over the path, metres
HOLD = 0.88  # the rail to hold on to, over the path
THICK, SIDE = 0.012, 0.04  # a pane; a post
OFF = 0.07  # the rail to hold on to stands this far off the panes


def _at(a, b, t, up=0.0):
    """The point at the part `t` of the way from a to b, `up` metres over the line."""
    x, y, z = (p + (q - p) * t for p, q in zip(a, b, strict=True))
    return x, y, z + up


def parts(spec):
    """{"posts": [(foot, head)], "panes": [eight corners, the lower four first], "rails":
    [(from, to)], "holds": [(from, to)]}."""
    path = [tuple(p) for p in spec["path"]]
    tall, gap = spec.get("height", HEIGHT), spec.get("post", POST)
    out = {"posts": [], "panes": [], "rails": [], "holds": []}
    for a, b in zip(path, path[1:], strict=False):
        d = math.dist(a[:2], b[:2])
        nx, ny = -(b[1] - a[1]) / d, (b[0] - a[0]) / d
        n = max(1, math.ceil(d / gap - 1e-9))
        feet = [_at(a, b, i / n) for i in range(n + 1)]
        for p in feet:
            if not any(math.dist(p, q) < SIDE for q, _ in out["posts"]):
                out["posts"].append((p, (p[0], p[1], p[2] + tall - 0.02)))
        for p, q in zip(feet, feet[1:], strict=False):
            low, high = _at(p, q, 0.05 / math.dist(p, q)), _at(p, q, 1 - 0.05 / math.dist(p, q))
            out["panes"].append(
                [
                    (x + nx * s * THICK / 2, y + ny * s * THICK / 2, z + up)
                    for up in PANE
                    for (x, y, z), s in ((low, -1), (high, -1), (high, 1), (low, 1))
                ]
            )
        out["rails"].append((_at(a, b, 0, tall), _at(a, b, 1, tall)))
        side = spec.get("hold", 1) * OFF
        out["holds"].append(tuple((x + nx * side, y + ny * side, z + HOLD) for x, y, z in (a, b)))
    return out
