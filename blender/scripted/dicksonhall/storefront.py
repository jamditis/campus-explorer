"""The glass front with a double door that stands at the back of both recesses: a wide green band
over the doors and, in the dark glass above it, a thin bar bent like a bow. Pure pieces for a wall's
skin; `x` runs along the wall the way the plan counts."""

import math

from coleexterior.wingwall import layers
from facade.patchwork import Piece, box


def _bow(r, x):
    """The height of the bow's lower edge at `x`, on a true circle."""
    half, rise = r["bow"]["half"], r["bow"]["crown"] - r["bow"]["spring"]
    radius = (half**2 + rise**2) / (2 * rise)
    return r["bow"]["crown"] - radius + math.sqrt(radius**2 - (x - r["middle"]) ** 2)


def pieces(r):
    """Everything between the sides, the floor and the head of a recess `r`: `posts` are the middles
    of the uprights, `tall` those of them that reach over the band and `doors` the two leaves, each
    (left, right)."""
    x, (z0, z1), d, bar = r["s"], (r["floor"], r["head"]), r["deep"], r["post"] / 2
    (b0, b1), rail = r["header"], r["rail"]
    stops = sorted(r["posts"])
    edges = [x[0], *(v for p in stops[1:-1] for v in (p - bar, p + bar)), x[1]]
    edges[0], edges[-1] = stops[0] + bar, stops[-1] - bar
    lights = list(zip(edges[::2], edges[1::2], strict=True))
    leaves, sunk = [sorted(leaf) for leaf in r["doors"]], d + 0.035
    out, holes = [], []
    for a0, a1 in lights:
        door = any(p - 0.1 < (a0 + a1) / 2 < q + 0.1 for p, q in leaves)
        foot, stile = z0 + (0.16 if door else 0.07), 0.05 if door else 0.0
        for low, high in ((foot, rail - 0.03), (rail + 0.03, b0 - 0.06)):
            holes.append((a0 + stile, a1 - stile, low, high))
            out.append(Piece(box(*holes[-1]), sunk, "glass"))
    out += layers(x, (z0, b0), holes, d, "frame")
    out.append(Piece(box(*x, b0, b1), d - 0.03, "panel"))
    return out + _above(r, x, b1, z1, d, bar)


def _above(r, x, z0, z1, d, bar):
    """The dark glass over the band with the bow and the tall posts that hold it."""
    half, mid, wide = r["bow"]["half"], r["middle"], r["bow"]["bar"]
    ends = [mid - half, mid + half]
    posts = [p for p in sorted(r["posts"]) if p in r["tall"]]
    out, at = [], x[0]
    stops = [*(v for p in posts for v in (p - bar, p + bar)), x[1]]
    for k, b in enumerate(stops):
        if k % 2:  # a post, and glass over one that ends below the head
            out.append(Piece(box(at, b, z0, r["tall_to"]), d, "frame"))
            if r["tall_to"] < z1:
                out.append(Piece(box(at, b, r["tall_to"], z1), d + 0.035, "glass"))
        elif b - at < 1e-6:
            pass  # the post stands against the recess's side
        elif at >= ends[0] - 1e-6 and b <= ends[1] + 1e-6:
            n = max(4, round((b - at) / 0.2))
            low = [(at + (b - at) * i / n, _bow(r, at + (b - at) * i / n)) for i in range(n + 1)]
            high = [(a, h + wide) for a, h in low]
            out.append(Piece([(at, z0), (b, z0), *low[::-1]], d + 0.035, "glass"))
            out.append(Piece([*low, *high[::-1]], d - 0.02, "frame"))
            out.append(Piece([*high, (b, z1), (at, z1)], d + 0.035, "glass"))
        else:
            out.append(Piece(box(at, b, z0, z1), d + 0.035, "glass"))
        at = b
    return out
