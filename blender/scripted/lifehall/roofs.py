"""The two tiled roofs: a pyramid over the entrance tower and a hipped one round a flat middle over
the north pavilion, with boxed red eaves, rows of tile ends, cap tiles and snow guards. Pure."""

import math

from ccom.roofs import CAP, TILE, guard, put
from facade import blocks, eaves, lowroof
from facade.lines import grown


def _slopes(n):
    """The corners of the eave and of the crest, one after the other from above, and the tops."""
    (s0, s1), (u0, u1) = n["s"], n["u"]
    low = [(s0, u0, n["eave"]), (s1, u0, n["eave"]), (s1, u1, n["eave"]), (s0, u1, n["eave"])]
    if "apex" in n:
        s, u, z = n["apex"]
        return low, [(s, u, z)] * 4, [[low[i], low[(i + 1) % 4], (s, u, z)] for i in range(4)]
    (s0, s1), (u0, u1), z = n["crest"]["s"], n["crest"]["u"], n["crest"]["z"]
    top = [(s0, u0, z), (s1, u0, z), (s1, u1, z), (s0, u1, z)]
    sides = [[low[i], low[(i + 1) % 4], top[(i + 1) % 4], top[i]] for i in range(4)]
    return low, top, sides


def _body(n):
    """The slopes, closed below, and the flat roof inside the crest with the low edge round it."""
    _, top, tops = _slopes(n)
    out = [("tile", tops)]
    if "apex" not in n:
        ring = [p[:2] for p in top]
        inner, z, floor = grown(ring, -0.25), n["crest"]["z"], n["crest"]["floor"]
        lid = [[(*p, z) for p in ring], [(*p, z) for p in inner]]
        rim = [[lid[0][i], lid[0][(i + 1) % 4], lid[1][(i + 1) % 4], lid[1][i]] for i in range(4)]
        well = [
            [lid[1][i], lid[1][(i + 1) % 4], (*inner[(i + 1) % 4], floor), (*inner[i], floor)]
            for i in range(4)
        ]
        flat = [(*p, floor) for p in inner]
        out += [("flashing", rim), ("deck", [*well, flat])]
        tops = [*tops, *rim, *well, flat]
    sides, under = lowroof.body(tops[:4] + tops[4:], n["foot"])
    return [*out, ("frame", sides), ("soffit", under)]


def _tiles(n):
    """The ends of the tiles along the eaves, cap tiles on hips and crests."""
    low, top, _ = _slopes(n)
    clay, dark, ring = [], [], [p[:2] for p in low]
    for i in range(4):
        line, long = blocks.side(ring, i)
        pitch = _pitch(n)
        for tile in lowroof.ends(
            line, 0.05, long - 0.05, 0.045, n["eave"], pitch, TILE, tongues=True
        ):
            put(tile, clay, dark)
        ways = [(low[i], top[i], CAP["high"], 0.7)]
        if "apex" not in n:
            ways.append((top[i], top[(i + 1) % 4], CAP["high"] * 0.8, 0.9))
        for a, b, high, slim in ways:
            for tile in lowroof.ridge([a, b], CAP["length"], CAP["radius"], high, slim, 0.0, 3):
                put(tile, clay, clay)
    return [("tile", clay), ("soffit", dark)]


def _pitch(n):
    if "apex" in n:
        return (n["apex"][2] - n["eave"]) / (n["apex"][1] - n["u"][0])
    return (n["crest"]["z"] - n["eave"]) / (n["crest"]["u"][0] - n["u"][0])


def _eaves(n):
    low, _, _ = _slopes(n)
    ring = [p[:2] for p in low]
    return [
        (key, blocks.loop(ring, profile)) for key, _, profile in eaves.boxed(n["eaves"], n["foot"])
    ]


def _guards(n):
    """Rows of small plates low on the slopes that hold the snow."""
    low, _, _ = _slopes(n)
    g, faces, ring, slope = n["guards"], [], [p[:2] for p in low], _pitch(n)
    for i in range(4):
        line, long = blocks.side(ring, i)
        for k, up in enumerate(g["rows"]):
            count = math.floor((long - 2 * up - 0.8) / g["pitch"])
            first = (long - count * g["pitch"]) / 2 + (k % 2 - 0.5) * g["pitch"] / 2
            for j in range(count):
                x = first + (j + 0.5) * g["pitch"]
                faces += guard(line, x, up, n["eave"] + slope * up, slope, g)
    return [("frame", faces)]


def parts(plan):
    return [
        ("", _body(plan) + _eaves(plan), []),
        ("_tiles", _tiles(plan), []),
        ("_snow_guards", _guards(plan), []),
    ]
