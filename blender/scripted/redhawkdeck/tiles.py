"""The tiled roofs of Red Hawk Deck's stair towers: four equal slopes over a rectangle, a lower link
between two of them, the rows of tile ends, the round tiles on the ridges, the metal in the valleys
and the boards of the eaves. Pure; what is plain here is plain because nobody comes near.
"""

import math

from facade import lowroof, masonry
from facade.lines import Line


def eaves(place):
    """The four eaves of a rectangle (s0, s1, u0, u1): {side: (its line, its length)}."""
    s0, s1, u0, u1 = place
    return {
        "south": (Line((s0, u0), 0), s1 - s0),
        "east": (Line((s1, u0), 90), u1 - u0),
        "north": (Line((s1, u1), 180), s1 - s0),
        "west": (Line((s0, u1), 270), u1 - u0),
    }


def hip(place, z, fall):
    """A roof with four equal slopes on the rectangle `place`, its tiles' edge at the height z: (its
    top faces, the ridges and hips as pairs of points, the low one first)."""
    s0, s1, u0, u1 = place
    h = min(s1 - s0, u1 - u0) / 2
    top = z + fall * h
    p = s0 + h, u0 + h, top
    q = (s0 + h, u1 - h, top) if u1 - u0 > s1 - s0 else (s1 - h, u0 + h, top)
    sw, se, ne, nw = (s0, u0, z), (s1, u0, z), (s1, u1, z), (s0, u1, z)
    if q[0] == p[0]:
        tops = [[sw, se, p], [se, ne, q, p], [ne, nw, q], [nw, sw, p, q]]
        return tops, [(sw, p), (se, p), (ne, q), (nw, q), (p, q)]
    tops = [[sw, se, q, p], [se, ne, q], [ne, nw, p, q], [nw, sw, p]]
    return tops, [(sw, p), (nw, p), (se, q), (ne, q), (p, q)]


def closed(tops, z):
    """The tiled body under its top faces, down to the height z."""
    sides, under = lowroof.body(tops, z)
    return [*tops, *sides, *under]


def ends(line, long, z, fall, t):
    """The tiles' round ends along an eave from its start on, the tiles' edge at the height z. Each
    is closed: three faces round, one below, one at either end."""
    count, out = max(1, round(long / t["pitch"])), []
    for k in range(count):
        a = (k + 0.5) * long / count
        low = (*line.at(a, -t["out"]), z - t["low"])
        high = (*line.at(a, 0.3), z + 0.3 * fall - t["low"])
        round_, shut, end = lowroof.barrel(low, high, t["radius"], 0.9 * t["radius"], 3)
        out += [*round_, *shut, end]
    return out


def roll(p, q, radius):
    """The round tiles over a hip or a ridge as one body from `p` to `q`, half sunk in the roof."""
    long = math.dist(p, q)
    step = [0.1 * (b - a) / long for a, b in zip(p, q, strict=True)]  # past both ends
    low, high = ([c + k * d for c, d in zip(e, step, strict=True)] for e, k in ((p, -1), (q, 1)))
    low[2], high[2] = low[2] - 0.35 * radius, high[2] - 0.35 * radius
    round_, shut, end = lowroof.barrel(low, high, radius, radius, 4)
    return [*round_, *shut, end]


def valley(p, q, wings, high=0.015):
    """The metal in a valley from `p` up to `q`: a fold with a wing on either slope. `wings` are the
    steps in space from the valley to their edges, first the one on the right of the way up."""
    rows = []
    for e in (p, q):
        right, left = (tuple(c + d for c, d in zip(e, w, strict=True)) for w in wings)
        rows.append([*((*v[:2], v[2] + high) for v in (left, e, right)), (*e[:2], e[2] - 0.05)])
    return lowroof.tube([row[::-1] for row in rows])


def boards(place, z, e):
    """What carries the tiles round the rectangle `place`: (the white box of the eave, the red sheet
    on it). The depths in `e` count from the tiles' edge at the height z."""
    s0, s1, u0, u1 = place
    o, lip = e["reach"], e["reach"] + e["lip"]
    ring, edge = (
        [(s0 - w, u0 - w), (s1 + w, u0 - w), (s1 + w, u1 + w), (s0 - w, u1 + w)] for w in (o, lip)
    )
    low, under, top = z - e["soffit"], z - e["sheet"] - e["high"], z - e["sheet"]
    return masonry.prism(ring, low, under), masonry.prism(edge, under, top)


def guards(place, z, fall, n):
    """The snow guards on the east slope: small upright plates in rows, every second row moved by
    half a step; both faces of each."""
    _, s1, u0, u1 = place
    out = []
    for i in range(n["rows"]):
        x = n["first"] + i * n["step"]
        s, foot, (a, b) = s1 - x, z + fall * x, (u0 + x + 0.15, u1 - x - 0.15)
        u = a + (i % 2) * n["apart"] / 2
        while u + n["wide"] < b:
            h = foot - 0.02, foot + n["high"]
            ring = [(s, u, h[0]), (s, u + n["wide"], h[0]), (s, u + n["wide"], h[1]), (s, u, h[1])]
            out += [ring, ring[::-1]]
            u += n["apart"]
    return out


def link(r, k, g):
    """The lower roof between two hips, its ridge along s; its ends lie a little inside theirs, past
    the valleys. Faces by material, as in `roof`."""
    (s0, s1), (u0, u1), z = k["s"], k["u"], k["z"]
    mid, top, wide = (u0 + u1) / 2, z + k["fall"] * (u1 - u0) / 2, k["wing"]

    def west(h, past=0.0):  # where the west hip's slope is as high as h
        return s0 - (h - r["z"]) / r["fall"] - past

    def east(h, past=0.0):
        return s1 + (h - r["z"]) / r["fall"] + past

    foot, head = ((west(h, 0.15), east(h, 0.15)) for h in (z, top))
    p, q = (head[0], mid, top), (head[1], mid, top)
    tops = [
        [(foot[0], u0, z), (foot[1], u0, z), q, p],
        [(foot[1], u1, z), (foot[0], u1, z), p, q],
    ]
    tile = closed(tops, z - g["eave"]["sheet"])
    for name in ("south", "north"):
        line, long = eaves((west(z), east(z), u0, u1))[name]
        tile += ends(line, long, z, k["fall"], g["tile"])
    metal, up = [], r["fall"] * wide / 2
    for at, way in ((west, 1), (east, -1)):  # `way` leads from the hip's slope to the link's
        on_link, on_hip = (way * wide, 0.0, 0.0), (-way * wide / 2, 0.0, up)
        for u, right in ((u0 - 0.02, way > 0), (u1 + 0.02, way < 0)):  # just past the tiles' edge
            wings = (on_link, on_hip) if right else (on_hip, on_link)
            metal += valley((at(z), u, z), (at(top), mid, top), wings)
    white, red = boards((s0 + 0.1, s1 - 0.1, u0, u1), z, g["eave"])
    return {"tile": tile + roll(p, q, g["roll"]), "trim": white, "maroon": red, "valley": metal}


def roof(r, g):
    """A tower's whole roof: [(material key, faces), ...]."""
    out = {"tile": [], "trim": [], "maroon": [], "valley": [], "post": []}
    for h in r["hips"]:
        tops, edges = hip(h["at"], r["z"], r["fall"])
        out["tile"] += closed(tops, r["z"] - g["eave"]["sheet"])
        for p, q in edges:
            out["tile"] += roll(p, q, g["roll"])
        for name in h["eaves"]:
            line, long = eaves(h["at"])[name]
            out["tile"] += ends(line, long, r["z"], r["fall"], g["tile"])
        white, red = boards(h["at"], r["z"], g["eave"])
        out["trim"] += white
        out["maroon"] += red
        if "guards" in h:
            out["post"] += guards(h["at"], r["z"], r["fall"], h["guards"])
    if "link" in r:
        for key, faces in link(r, r["link"], g).items():
            out[key] += faces
    return [(key, faces) for key, faces in out.items() if faces]
