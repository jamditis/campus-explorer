"""Steel guards and grilles that stand in the openings of a wall: uprights of flat steel, level
rails, and slanted bars that change their lean from field to field. Pure; `a`, `d` and `z` as in
lines.py. The bars are thin and many, so each is a strip that shows the same from both sides.
"""

import math

from .masonry import block


def bars(line, a, z, d, pitch, slope, wide, lean, least=0.0):
    """The slanted bars of a field between two values of `a` and of `z`, `d` behind the wall's
    face: `slope` up for one along, `pitch` apart on the rails; `lean` is 1 where they rise to the
    right and -1 where they fall. Fields with the other lean mirror each other at their upright.
    Bits in the corners that are shorter than `least` stay away."""
    (a0, a1), (z0, z1) = a, z
    half = wide / 2 * math.hypot(1, slope) / slope  # along the rails
    run, out = (z1 - z0) / slope, []
    count = math.ceil((a1 - a0 + run) / pitch)
    first = a0 - run + (a1 - a0 + run - (count - 1) * pitch) / 2
    for k in range(count):
        x = first + k * pitch  # where the bar's middle leaves the lower rail
        ends = []
        for y, h in ((x, z0), (x + run, z1)):
            e = min(max(y, a0), a1)
            up = h + (e - y) * slope  # the upright that ends it before the rail does
            if abs(e - y) < 1e-9:
                ends.append([(e - half, h), (e + half, h)])
            else:
                ends.append([(e, up + half * slope), (e, up - half * slope)])
        (p, q), (r, s) = ends
        if math.dist(p, r) < least:
            continue
        ring = [(min(max(v, a0), a1), min(max(h, z0), z1)) for v, h in (p, q, s, r)]
        if lean < 0:
            ring = [(a0 + a1 - v, h) for v, h in reversed(ring)]
        ring = [(*line.at(v, d), h) for v, h in ring]
        out += [ring, ring[::-1]]
    return out


def _strip(p, q, z):
    """An upright strip of steel between two points in plan, the same from both sides."""
    ring = [(*p, z[0]), (*q, z[0]), (*q, z[1]), (*p, z[1])]
    return [ring, ring[::-1]]


def field(line, stops, levels, d, leans, g, thin=(), light=False):
    """A guard between its uprights at the places `stops` and its rails at the heights `levels`:
    (frame faces, bar faces). `leans[row][column]` counts rows from below. `g` holds the sizes:
    `rail` (high, deep), `plate` (wide, deep), and `pitch`, `slope`, `bar` and `least` as in
    bars(). The uprights with the numbers `thin` are strips `mullion` wide, like the bars. `light`
    also makes strips of the outer uprights and of all rails but the top one, for a building with
    hundreds of guards."""
    (high, thick), (wide, deep) = g["rail"], g["plate"]
    frame, slanted = [], []
    span = (stops[0] + 0.001, stops[-1] - 0.001)  # inside the outer plates
    for i, z in enumerate(levels, 1):
        up = (z - high / 2, z + high / 2)
        if light and i < len(levels):
            slanted += _strip(line.at(span[0], d), line.at(span[1], d), up)
        else:
            frame += block(line, span, (d - thick / 2, d + thick / 2), up)
    foot, head = levels[0] - high / 2 - 0.002, levels[-1] + high / 2 + 0.002
    for i, a in enumerate(stops):
        if i in thin:
            half, up = g["mullion"] / 2, (levels[0], levels[-1])
            slanted += _strip(line.at(a - half, d), line.at(a + half, d), up)
        elif light and i in (0, len(stops) - 1):
            slanted += _strip(line.at(a, d - deep / 2), line.at(a, d + deep / 2), (foot, head))
        else:
            span = (a - wide / 2, a + wide / 2)
            frame += block(line, span, (d - deep / 2, d + deep / 2), (foot, head))
    for row, (z0, z1) in enumerate(zip(levels, levels[1:], strict=False)):
        for column, (a0, a1) in enumerate(zip(stops, stops[1:], strict=False)):
            lean = leans[row][column]
            if lean:
                size = g["pitch"], g["slope"], g["bar"], lean, g.get("least", 0.0)
                slanted += bars(line, (a0, a1), (z0 + high / 2, z1 - high / 2), d, *size)
    return frame, slanted


def net(line, a0, a1, d, z):
    """Wire netting between two places on the wall: one sheet, the same from both sides."""
    return _strip(line.at(a0, d), line.at(a1, d), z)
