"""Louvres of beige sheet metal: a frame with slanted slats before a dark back. They hang on a wall
or lie in the slope of a sill. Pure."""

from facade import blocks


def grille(line, a, foot, way, high, v, sheet="cream"):
    """The louvre between two values of `a` along a wall as {key: faces}. `foot` is (d, z) of its
    lower edge on the face that carries it and `way` the unit vector (d, z) up that face, `high`
    metres long. `v` holds the width of its frame (`bar`), how far that stands `out` and the
    `pitch` of the slats."""
    (dx, dz), b, o = way, v["bar"], v["out"]
    n = max(3, round((high - 2 * b) / v["pitch"]))
    step = (high - 2 * b) / n

    def rod(a0, a1, ring):
        """A closed bar; `ring` is anticlockwise in (out from the face, up along it)."""
        path = [line.at(a0), line.at(a1)]
        return blocks.strip(path, [(-(foot[0] + x * dx - y * dz), foot[1] + x * dz + y * dx)
                                   for y, x in ring])  # fmt: skip

    def flat(x0, x1, y0, y1):
        return [(y0, x0), (y1, x0), (y1, x1), (y0, x1)]

    sunk, back = -0.012, 0.016
    out = {sheet: [*rod(*a, flat(0, b, sunk, o)), *rod(*a, flat(high - b, high, sunk, o))]}
    for a0, a1 in ((a[0], a[0] + b), (a[1] - b, a[1])):
        out[sheet] += rod(a0, a1, flat(b, high - b, sunk, o))
    inner = a[0] + b, a[1] - b
    out["dark"] = rod(*inner, flat(b, high - b, sunk, back))
    for k in range(n):
        x = b + (k + 0.3) * step
        out[sheet] += rod(
            *inner,
            [
                (back - 0.002, x + 0.35 * step),
                (o - 0.006, x),
                (o - 0.006, x + 0.2 * step),
                (back - 0.002, x + 0.6 * step),
            ],
        )
    return out


def on_wall(side, v, size):
    """A louvre that hangs on a wall's face; it may have a `pitch` of its own."""
    (z0, z1), up = v["z"], (0.0, 1.0)
    return grille(
        side.line, side.a(v["at"]), (0.0, z0), up, z1 - z0, {**size, **v}, v.get("what", "grey")
    )


def merged(*made):
    """Several {key: faces} as one."""
    out = {}
    for part in made:
        for key, faces in part.items():
            out.setdefault(key, []).extend(faces)
    return out
