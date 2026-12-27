"""Words and golden arches told by a list in a plan file. Pure; faces are rings of (s, u, z)."""

import math

from facade import typed


def _band(path, pen):
    """The two sides of a stroke along a line of points, mitred between its pieces."""
    left, right = [], []
    for i, (x, y) in enumerate(path):
        (ax, ay), (bx, by) = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
        n = math.dist((ax, ay), (bx, by))
        nx, ny = -(by - ay) / n * pen / 2, (bx - ax) / n * pen / 2
        left.append((x + nx, y + ny))
        right.append((x - nx, y - ny))
    return left, right


def arches(v, fine=14):
    """The two arches side by side as closed bars: `at` is the middle of their feet, `wide` and
    `high` the whole, `pen` how broad the bar is and `deep` how thick, read toward `toward`."""
    (s, u, z), pen, deep = v["at"], v["pen"], v["deep"]
    way = math.cos(math.radians(v["toward"])), math.sin(math.radians(v["toward"]))
    reach, out = (v["wide"] - pen) / 4, []

    def at(x, y, d):
        return (s + x * way[0] + d * way[1], u + x * way[1] - d * way[0], z + y)

    for mid in (-reach, reach):
        turn = [math.pi * (1 - i / fine) for i in range(fine + 1)]
        path = [
            (mid + reach * math.cos(t), (v["high"] - pen / 2) * math.sin(t) ** 0.75) for t in turn
        ]
        left, right = _band(path, pen)
        for i in range(fine):
            ring = [right[i], right[i + 1], left[i + 1], left[i]]
            front, back = ([at(*p, d) for p in ring] for d in (deep / 2, -deep / 2))
            out += [front, back[::-1]]
            out += [[back[0], back[1], front[1], front[0]], [back[2], back[3], front[3], front[2]]]
        for ring in ([right[0], left[0]], [left[-1], right[-1]]):
            (a, b), h = ring, deep / 2
            out.append([at(*b, h), at(*b, -h), at(*a, -h), at(*a, h)])
    return out


def parts(plan):
    out = {}
    for v in plan["signs"]:
        if "arches" in v:
            faces = arches(v["arches"])
        else:
            faces = typed.word(v["text"], v["at"], v["toward"], v["high"], v["long"])
        out.setdefault(v.get("part", "_letters"), {}).setdefault(v["what"], []).extend(faces)
    return [(label, list(faces.items()), []) for label, faces in out.items()]
