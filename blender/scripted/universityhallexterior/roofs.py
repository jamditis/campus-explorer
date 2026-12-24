"""Tiled roofs that a plan file tells by their points: every slope rises from its own eave, so where
two slopes meet, a hip, a valley or a ridge follows from the outline. Pure.

A roof of the plan has the height of its tiles' `edge`, its `slope`, its `points` {name: (s, u)}
and its `slopes`, each a list of point names, anticlockwise as seen from above, that begins with two
points of its eave from left to right as seen from outside; `bare` are edges at the eave's height
without a row of tile ends, for they lie inside another part. `hips` are the points where a hip
starts, so that no tile of the lowest row runs through it, `gutters` the paths of the eaves, `caps`
the hips and ridges as (low end, high end). Tile numbers and eaves are styles that the plan names.
"""

import math

from facade import blocks, lowroof
from recreationexterior import cover
from russhall import slopes

from . import eaves


def heights(r):
    """{name: (s, u, z)}; a point that two slopes share must get one height from both."""
    found = {}
    for names in r["slopes"]:
        p, q = (r["points"][n] for n in names[:2])
        line, _ = blocks.side([p, q], 0)
        for n in names:
            z = r["edge"] + r["slope"] * line.reach(r["points"][n])[1]
            if abs(found.setdefault(n, z) - z) > 0.012:
                raise ValueError(f"the slopes do not meet in {n}: {found[n]:.3f} and {z:.3f}")
    return {n: (*r["points"][n], z) for n, z in found.items()}


def roof(r, tiles, eave):
    """[(material, faces)] of a roof with its tiles, their ends, caps, gutters and soffits."""
    at, hips = heights(r), set(r.get("hips", ()))
    t = tiles[r["tiles"]]
    lines = [(at[p], at[q], (p in hips, q in hips)) for p, q in rows(r, at)]
    return cover.merged(
        cover.laid([[at[n] for n in names] for names in r["slopes"]], t["thick"]),
        cover.eave_tiles(lines, r["slope"], t),
        _caps([_shortened(at[p], at[q]) for p, q in r.get("caps", ())], t["cap"]),
        *(_gutter(v, r, at, eave) for v in r.get("gutters", ())),
    )


def _caps(lines, c):
    """Round tiles on hips and ridges, each drawn in `parts` pieces."""
    tiles = [
        b
        for ends in lines
        for b in lowroof.ridge(
            ends, c["length"], c["radius"], c["high"], rise=0.0, parts=c["parts"]
        )
    ]
    return slopes.clay(tiles, "tile")


def rows(r, at):
    """The edges at the height of the eave, along which the lowest tiles lie."""
    bare = {tuple(b) for b in r.get("bare", ())}
    return [
        (p, q)
        for names in r["slopes"]
        for p, q in zip(names, [*names[1:], names[0]], strict=True)
        if max(abs(at[n][2] - r["edge"]) for n in (p, q)) < 1e-6 and (p, q) not in bare
    ]


def _shortened(p, q, low=0.05, high=0.03):
    """A cap's axis begins a little in from the eave's corner, over the gutter, and stops a little
    before the slopes do."""
    whole = math.dist(p, q)
    return tuple(
        tuple(a + f / whole * (b - a) for a, b in zip(p, q, strict=True))
        for f in (low, whole - high)
    )


def _gutter(v, r, at, styles):
    points = [at[n][:2] for n in v["along"]]
    e = styles[v["eave"]]
    if v.get("closed"):
        return eaves.round_all(points, r["edge"], e)
    return eaves.along(points, r["edge"], e, v.get("ends", (0.4, 0.4)))
