"""Low sheet metal roofs over sheds: a flat gable whose ends are the walls' own gables, with ribs, a
red or white edge along the ends, a boxed gutter with downspouts. Pure; faces are rings of (s, u, z)
that look out. The ridge runs along s; `line` is the roof across it, [(u, z), ...] from -u to +u."""

from . import mass, seams


def bar(section, s):
    """The closed solid of a cross-section (u, z), however the ring turns, between two s."""
    turn = sum(
        p[0] * q[1] - q[0] * p[1] for p, q in zip(section, [*section[1:], section[0]], strict=True)
    )
    return mass.extruded(section if turn > 0 else section[::-1], s)


def roof(line, base, s, n, rakes=(True, True)):
    """{"roof", "wall", "trim"}: the body over the walls' level top `base`, its ribs, and the edge
    along each end that `rakes` marks. `n`: `pitch`, `rib` and `high` of the ribs, and the edge's
    `rake` as (how far out of the wall, its height)."""
    sides, ends = bar([(line[0][0], base), (line[-1][0], base), *line[::-1]], s)
    slopes = [f for f in sides if len({round(p[2], 4) for p in f}) == 2 and _lies(f)]
    rest = [f for f in sides if f not in slopes]
    ribs = [f for ring in slopes for f in seams.ribs(ring, n["pitch"], n["rib"], n["high"], 0.02)]
    edge, (out, deep) = [], n["rake"]
    (a, h), *inner, (b, k) = line
    over = [(a - 0.02, h), *inner, (b + 0.02, k)]  # past the body, whose ends it covers
    for k, there in enumerate(rakes):
        if there:
            where = (s[0] - out, s[0] + 0.12) if k == 0 else (s[1] - 0.12, s[1] + out)
            top = [(u, z + n["high"] + 0.02) for u, z in over]
            low = [(u, z - deep) for u, z in over]
            faces, caps = bar([*low, *top[::-1]], where)
            edge += [*faces, *caps]
    return {"roof": [*slopes, *ribs], "wall": [*rest, *ends], "trim": edge}


def _lies(ring):
    """Whether a face is a slope and no upright one."""
    return max(p[1] for p in ring) - min(p[1] for p in ring) > 0.01


def gutter(u, s, z, wide, way):
    """A boxed gutter along an eave, from `u` out to the side `way` (-1 or 1), between two z."""
    a, b = sorted((u, u + way * wide))
    sides, ends = bar([(a, z[0]), (b, z[0]), (b, z[1]), (a, z[1])], s)
    return [*sides, *ends]
