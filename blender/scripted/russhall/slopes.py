"""What every tiled slope of Russ Hall is made of, the big roofs, the dormers and the belfries: a
board under the tiles, the round ends of the lowest tiles, and the faces of single tiles by
material. Pure.
"""

from facade import lowroof


def slab(tops, thick):
    """A roof's top faces as a closed board, `thick` measured upright: (its underside, its
    edges)."""

    def key(p):
        return tuple(round(c, 5) for c in p)

    rim = {}
    for ring in tops:
        for p, q in zip(ring, [*ring[1:], ring[0]], strict=True):
            if rim.pop((key(q), key(p)), None) is None:
                rim[key(p), key(q)] = (p, q)

    def low(p):
        return (*p[:2], p[2] - thick)

    under = [[low(p) for p in reversed(ring)] for ring in tops]
    return under, [[low(p), low(q), q, p] for p, q in rim.values()]


def tile_ends(line, a0, a1, z, fall, t, keep=None, hips=(False, False)):
    """The round ends of the tiles along an eave on the line of the roof's edge, from a0 to a1; `z`
    is the roof's height there and `fall` its slope. `keep` says for a place (s, u) whether one is
    wanted there. `hips` says for both ends whether a hip begins there: tiles near it are shorter,
    so that none runs through it onto the next slope."""
    out, n = [], round((a1 - a0) / t["pitch"])
    for k in range(n):
        a = a0 + (k + 0.5) * (a1 - a0) / n
        (s, u), (x, y) = line.at(a, -t["out"]), line.outward(a)
        if keep and not keep(s, u):
            continue
        low, to = z - t["low"], [d for d, hip in zip((a - a0, a1 - a), hips, strict=True) if hip]
        reach = min([t["reach"], *to])
        back = (s - reach * x, u - reach * y, z + reach * fall - 0.005)
        out.append(lowroof.tongue((s, u, low), back, t["radius"]))
    return out


def clay(tiles, mouth="shade"):
    """Single tiles as parts: their rounds, what closes them, and their low ends, dark hollows at an
    eave and closed with mortar in caps."""
    skin, shut, dark = [], [], []
    for a, b, low in tiles:
        skin, shut, dark = skin + a, shut + b, [*dark, low]
    return [("round tile", skin), ("tile", shut), (mouth, dark)]
