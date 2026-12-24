"""Tiled roofs that a plan file tells by their points: every slope rises from its own eave, so where
two slopes meet, a hip, a valley or a ridge follows from the outline. Pure.

A roof of the plan has the height of its tiles' `edge`, its `slope`, its `points` {name: (s, u)}
and its `slopes`, each a list of point names, anticlockwise as seen from above, that begins with two
points of its eave from left to right as seen from outside; `bare` are edges at the eave's height
without a row of tile ends, for they lie inside another part. `hips` are the points where a hip
starts, so that no tile of the lowest row runs through it, `gutters` the paths of the eaves, `caps`
the hips and ridges as (low end, high end). `more` are slopes without an eave, each told by its
corners [s, u, z]. `crickets` are the small roofs that lead the rain round the back of a gable: the
two points of the `eave`, the gable's axis `at` along it, the ridge's height `z` and how far the
gable's `back` lies behind the eave. Tile numbers and eaves are styles that the plan names. A slope
that begins with a number has that fall instead of the roof's.

A roof with a `channel` has a level metal gutter in its slopes: they stop at the first and go on at
the second of its heights `z`. The gutter runs `along` lines of the slopes, one across each end and
one at each corner, told by their points (low, high) from left to right as seen from outside. Its
`profile` tells every corner by the height of the slope at its place and its own height.
"""

import math
from itertools import groupby, pairwise

from facade import blocks, lowroof
from recreationexterior import cover
from russhall import slopes

from . import eaves


def heights(r):
    """{name: (s, u, z)}; a point that two slopes share must get one height from both."""
    found = {}
    for fall, names in _slopes(r):
        p, q = (r["points"][n] for n in names[:2])
        line, _ = blocks.side([p, q], 0)
        for n in names:
            z = r["edge"] + fall * line.reach(r["points"][n])[1]
            if abs(found.setdefault(n, z) - z) > 0.012:
                raise ValueError(f"the slopes do not meet in {n}: {found[n]:.3f} and {z:.3f}")
    return {n: (*r["points"][n], z) for n, z in found.items()}


def _slopes(r):
    """[(fall, names)] of the slopes."""
    own = [v if isinstance(v[0], str) else v[1:] for v in r["slopes"]]
    return [
        (r["slope"] if v is names else v[0], names)
        for v, names in zip(r["slopes"], own, strict=True)
    ]


def roof(r, tiles, eave):
    """[(material, faces)] of a roof with its tiles, their ends, caps, gutters and soffits."""
    at, hips = heights(r), set(r.get("hips", ()))
    t = tiles[r["tiles"]]
    lines = [
        (fall, [(at[p], at[q], (p in hips, q in hips)) for _, p, q in some])
        for fall, some in groupby(sorted(rows(r, at)), key=lambda v: v[0])
    ]
    tops = [[at[n] for n in names] for _, names in _slopes(r)]
    if "channel" in r:
        low, high = r["channel"]["z"]
        tops = [_cut(v, low, -1) for v in tops], [_cut(v, high, 1) for v in tops]
    else:
        tops = [tops]
    crickets = [cricket(v, r) for v in r.get("crickets", ())]
    more = [*r.get("more", ()), *(ring for rings, _ in crickets for ring in rings)]
    caps = [(at[p], at[q]) for p, q in r.get("caps", ())] + [cap for _, cap in crickets]
    if "channel" in r:
        caps = [cap for ends in caps for cap in _parted(ends, r["channel"]["z"])]
    return cover.merged(
        *(cover.laid([v for v in some if v], t["thick"]) for some in tops),
        *(cover.laid([[tuple(p) for p in ring]], t["thick"]) for ring in more),
        *(cover.eave_tiles(some, fall, t) for fall, some in lines),
        _caps([_shortened(p, q) for p, q in caps], t["cap"]),
        *(_gutter(v, r, eave) for v in r.get("gutters", ())),
        *([channel(r["channel"], at)] if "channel" in r else ()),
    )


def _cut(ring, z, way):
    """The part of a slope above (`way` 1) or below (-1) the height z, or nothing."""
    out = []
    for p, q in pairwise([*ring, ring[0]]):
        a, b = way * (p[2] - z), way * (q[2] - z)
        if a >= 0:
            out.append(p)
        if a * b < 0:
            f = a / (a - b)
            out.append(tuple(v + f * (w - v) for v, w in zip(p, q, strict=True)))
    return out if len(out) > 2 else None


def _parted(ends, z):
    """A cap line without its piece between the two heights of a channel."""
    p, q = ends
    if not p[2] < z[0] < z[1] < q[2]:
        return [ends]
    cuts = [(h - p[2]) / (q[2] - p[2]) for h in z]
    low, high = (tuple(a + f * (b - a) for a, b in zip(p, q, strict=True)) for f in cuts)
    return [(p, low), (high, q)]


def channel(c, at):
    """{material: faces} of a gutter in the slopes, closed at its two ends."""
    rows = []
    for names in c["along"]:
        p, q = (at[n] for n in names)
        steps = [(h - p[2]) / (q[2] - p[2]) for h, _ in c["profile"]]
        rows.append([
            (p[0] + f * (q[0] - p[0]), p[1] + f * (q[1] - p[1]), z)
            for f, (_, z) in zip(steps, c["profile"], strict=True)
        ])  # fmt: skip
    n = len(rows[0])
    skin = [
        [p[i], q[i], q[(i + 1) % n], p[(i + 1) % n]] for p, q in pairwise(rows) for i in range(n)
    ]
    return {c["what"]: [*skin, rows[0], rows[-1][::-1]]}


def cricket(v, r):
    """The two slopes of a cricket and its ridge: from the roof's slope out to the gable's back."""
    line, _ = blocks.side([r["points"][n] for n in v["eave"]], 0)
    axis = line.reach(v["at"])[0]
    start, back = (v["z"] - r["edge"]) / r["slope"], v["back"]
    p, q = (*line.at(axis, start), v["z"]), (*line.at(axis, back), v["z"])
    foot = [
        (*line.at(axis + side * (start - back), back), r["edge"] + r["slope"] * back)
        for side in (-1, 1)
    ]
    return [[p, foot[0], q], [p, q, foot[1]]], (p, q)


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
    """[(fall, p, q)]: the edges at the height of the eave, along which the lowest tiles lie."""
    bare = {tuple(b) for b in r.get("bare", ())}
    return [
        (fall, p, q)
        for fall, names in _slopes(r)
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


def _gutter(v, r, styles):
    points = [r["points"][n] for n in v["along"]]
    e = styles[v["eave"]]
    if v.get("closed"):
        return eaves.round_all(points, r["edge"], e)
    return eaves.along(points, r["edge"], e, v.get("ends", (0.4, 0.4)))
