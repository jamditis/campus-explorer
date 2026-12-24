"""The white retaining wall between the drive of Dinallo Heights and the road below: straight, then
on a true arc round the head of the drive. Pure; the frame is the model's own, s east, u north."""

import math

from facade import blocks


def parts(plan):
    (x, y), r, (first, last) = plan["centre"], plan["radius"], plan["bearings"]
    n = plan["pieces"]
    turn = [math.radians(first + (last - first) * k / n) for k in range(n + 1)]
    path = [tuple(plan["foot"]), *((x + r * math.cos(t), y + r * math.sin(t)) for t in turn)]
    path = path[::-1]
    cap = [longer(path[1], path[0]), *path[1:-1], longer(path[-2], path[-1])]
    return [
        ("", [("wall", blocks.strip(path, plan["wall"]))], []),
        ("_coping", [("coping", blocks.strip(cap, plan["coping"]))], []),
    ]


def longer(p, q, over=0.05):
    """The end `q` of the line from p, a little further on: the coping stands over there too."""
    k = 1 + over / math.dist(p, q)
    return p[0] + k * (q[0] - p[0]), p[1] + k * (q[1] - p[1])
