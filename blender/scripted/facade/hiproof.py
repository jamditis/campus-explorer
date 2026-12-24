"""Wide hip roofs of sheet metal over a rectangle: four equal slopes with standing seams, caps on
the hips and the ridge, a gutter round the edge and a flat soffit. Pure; faces are rings of
(s, u, z) that look out."""

import math

from . import blocks, lowroof, masonry, plates, seams
from .lines import grown


def slopes(place, z, fall):
    """The four slopes over the rectangle (s0, s1, u0, u1) whose edge lies at the height z, and the
    ridge's two ends."""
    s0, s1, u0, u1 = place
    h = min(s1 - s0, u1 - u0) / 2
    top = z + fall * h
    p = (s0 + h, u0 + h, top)
    q = (s0 + h, u1 - h, top) if u1 - u0 > s1 - s0 else (s1 - h, u0 + h, top)
    sw, se, ne, nw = (s0, u0, z), (s1, u0, z), (s1, u1, z), (s0, u1, z)
    if q[0] == p[0]:
        return [[sw, se, p], [se, ne, q, p], [ne, nw, q], [nw, sw, p, q]], (p, q)
    return [[sw, se, q, p], [se, ne, q], [ne, nw, p, q], [nw, sw, p]], (p, q)


def _cap(p, q, n):
    """The bent sheet over a hip or a ridge from its low end, as a closed bar."""
    long = math.dist(p, q)
    d = [(b - a) / long for a, b in zip(p, q, strict=True)]
    ends = [(p[0], p[1], p[2] + n["high"]), (*(c + 0.03 * v for c, v in zip(q, d, strict=True)),)]
    ends[1] = (*ends[1][:2], ends[1][2] + n["high"])
    return plates.bar(ends, n["wide"], n["high"] + 0.03)


def snow_guard(tops, n):
    """A rail along the foot of every slope that holds the snow, on the seams: `n` has how far up
    the slope it lies (`up`, in plan), its height over the sheet (`over`) and its `bar`."""
    out = []
    for t in tops:
        (s0, u0, z), (s1, u1, _), high = t[0], t[1], t[2]
        long = math.dist((s0, u0), (s1, u1))
        x, y = (s1 - s0) / long, (u1 - u0) / long
        away = (high[1] - u0) * x - (high[0] - s0) * y  # the ridge's way in from the eave
        rise, inset = (high[2] - z) / away, n["up"] + 0.15
        top = z + rise * n["up"] + n["over"] + n["bar"]
        ends = [
            (s0 + x * a - y * n["up"], u0 + y * a + x * n["up"], top) for a in (inset, long - inset)
        ]
        out += plates.bar(ends, n["bar"], n["bar"])
    return out


def roof(place, n):
    """{material key: faces} of a roof. `n` has the height `z` of the sheet's edge over the gutter's
    lip `place`, its `fall`, the seams' `pitch`, `wide` and `high`, the `cap`, the `gutter` (how far
    it reaches back, its heights) and the `soffit`'s height; with `snow` a guard for it."""
    s0, s1, u0, u1 = place
    ring = [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]
    back, (low, high) = n["gutter"]["reach"], n["gutter"]["z"]
    tops, (p, q) = slopes(place, n["z"], n["fall"])
    sides, under = lowroof.body(tops, n["z"] - 0.03)
    sheet = [*tops, *sides, *under]
    for t in tops:
        sheet += seams.ribs(t, n["pitch"], n["wide"], n["high"], 0.12)
    sheet += snow_guard(tops, n["snow"]) if "snow" in n else []
    corners = [t[0] for t in tops]
    ends = [min((p, q), key=lambda e, c=c: math.dist(c, e)) for c in corners]
    for c, e in zip(corners, ends, strict=True):
        sheet += _cap(c, e, n["cap"])
    if math.dist(p, q) > 0.2:
        sheet += _cap(p, q, n["cap"])
    inner = grown(ring, -back)
    trim = blocks.loop(inner, [(0.0, low), (back, low), (back, high), (0.0, high)])
    boards = masonry.prism(inner, n["soffit"], n["z"] - 0.03)
    return {"roof": sheet, "gutter": trim, "soffit": boards}
