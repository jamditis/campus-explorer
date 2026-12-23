"""Walls with round arches between square piers: the free-standing curved arcade beside Cole Hall
and the pavilion at its end. Pure: rings of points, tested in tests/py/test_arcade.py.

A wall runs along an arc (`centre` [x, y] and `radius` of its middle line; `piers` as bearings in
degrees, anticlockwise from east, rising) or along a straight `line` [[x, y], [x, y]] (`piers` as
metres from its start). `thick` and `pier` are the piers' two widths, `foot`, `crown` and `top` the
heights of their feet, of every arch and of the wall. The arches are half circles, so a wide one
springs lower. `ends` (two bearings or lengths) runs the wall on past its first and last pier, up to
a building.
"""

import math

STEP = 12  # parts of a half circle
PLINTH, COPING = 0.65, 0.1  # heights of the block round a pier's foot and of the wall's top course
PROUD, LIP = 0.055, 0.025  # how far they stand off the wall


def _course(p):
    """(metres along the middle line for one unit of `piers`, the point at `s` metres along it,
    `off` to its right, which is away from an arc's centre, at height `z`)."""
    if "line" in p:
        (x0, y0), (x1, y1) = p["line"]
        n = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / n, (y1 - y0) / n
        return 1.0, lambda s, off, z: (x0 + ux * s + uy * off, y0 + uy * s - ux * off, z)
    (cx, cy), radius = p["centre"], p["radius"]

    def at(s, off, z):
        a = s / radius
        return (cx + (radius + off) * math.cos(a), cy + (radius + off) * math.sin(a), z)

    return math.radians(1) * radius, at


def spring(p, a, b):
    """The height at which the arch between the piers at `a` and `b` starts."""
    return p["crown"] - ((b - a) * _course(p)[0] - p["pier"]) / 2


def _band(at, a, b, off, z0, z1, n):
    """A closed block along the wall from `a` to `b` metres, `off` to both sides, between two
    heights, in `n` parts."""
    q = [a + (b - a) * k / n for k in range(n + 1)]
    out = []
    for i, j in zip(q, q[1:], strict=False):
        c = [[at(s, r, z) for z in (z0, z1)] for s in (i, j) for r in (-off, off)]
        (a0, a1), (b0, b1), (c0, c1), (d0, d1) = c  # inner and outer at i, inner and outer at j
        out += [[b0, d0, d1, b1], [c0, a0, a1, c1], [a1, b1, d1, c1], [b0, a0, c0, d0]]
        if i == q[0]:
            out.append([a0, b0, b1, a1])
        if j == q[-1]:
            out.append([d0, c0, c1, d1])
    return out


def wall(p):
    """The wall's faces, each a ring of points that looks out; open under the piers only. With
    `pier` 0 the arches stand between two other walls and only what is over them is made."""
    unit, at = _course(p)
    foot, top, off, half, out = p["foot"], p["top"], p["thick"] / 2, p["pier"] / 2, []
    piers = [a * unit for a in p["piers"]]
    lo, hi = [a * unit for a in p.get("ends", ())] or (piers[0] - half, piers[-1] + half)

    def panel(low, high):
        """Both faces of the wall over the points `low`, up to `high`, and its top: points as
        (metres along the wall, height)."""
        ring = low + high[::-1]
        out.append([at(s, off, z) for s, z in ring])
        out.append([at(s, -off, z) for s, z in ring[::-1]])
        for (a, _), (b, _) in zip(high, high[1:], strict=False):
            out.append([at(*q, top) for q in ((a, -off), (a, off), (b, off), (b, -off))])

    def across(a, z, b, h):
        """A face through the wall's thickness, from (a, z) to (b, h)."""
        ends = ((a, -off, z), (b, -off, h), (b, off, h), (a, off, z))
        out.append([at(*q) for q in ends])

    for i, s in enumerate(piers):
        first, last = i == 0, i + 1 == len(piers)
        a, b = (lo if first else s - half), (hi if last else s + half)
        if p["pier"]:
            low = [(a, foot), (b, foot)]
            if not first:
                low.insert(0, (a, spring(p, *p["piers"][i - 1 : i + 1])))
            if not last:
                low.append((b, spring(p, *p["piers"][i : i + 2])))
            panel(low, [(a, top), (b, top)])
            across(a, top if first else low[0][1], a, foot)
            across(b, foot, b, top if last else low[-1][1])
        if not last:
            c, mid = piers[i + 1] - half, (s + piers[i + 1]) / 2
            r, z = (c - b) / 2, spring(p, *p["piers"][i : i + 2])
            turn = [math.pi * k / STEP for k in range(STEP + 1)]
            arch = [(mid - r * math.cos(t), z + r * math.sin(t)) for t in turn]
            for (d, h), (e, g) in zip(arch, arch[1:], strict=False):
                panel([(d, h), (e, g)], [(d, top), (e, top)])
                across(d, h, e, g)
    return out


def plinths(p):
    """A block round the foot of each pier."""
    unit, at = _course(p)
    half, off, z = p["pier"] / 2 + PROUD, p["thick"] / 2 + PROUD, p["foot"]
    piers = [a * unit for a in p["piers"]]
    return [f for s in piers for f in _band(at, s - half, s + half, off, z, z + PLINTH, 2)]


def coping(p):
    """The band along the wall's top."""
    unit, at = _course(p)
    half, off, piers = p["pier"] / 2 + LIP, p["thick"] / 2 + LIP, [a * unit for a in p["piers"]]
    a, b = [e * unit for e in p.get("ends", ())] or (piers[0] - half, piers[-1] + half)
    n = max(1, round((b - a) / 0.7)) if "centre" in p else 1
    return _band(at, a, b, off, p["top"] - COPING, p["top"] + 0.01, n)


def corners(p, side):
    """The corners of a square of `side` metres round the pavilion's `at`, turned by its `angle`,
    anticlockwise."""
    a, (x, y), h = math.radians(p["angle"]), p["at"], side / 2
    u, v = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    turn = ((-h, -h), (h, -h), (h, h), (-h, h))
    return [(x + u[0] * s + v[0] * t, y + u[1] * s + v[1] * t) for s, t in turn]


def pavilion(p):
    """The four walls of a square pavilion open on every side, as parts for `wall`: `side` is its
    outer width, `pier` the width of its corner piers, which are as deep as they are wide. Two walls
    run from corner to corner; between them stand the arches of the other two."""
    ring, side, w, out = corners(p, p["side"] - p["pier"]), p["side"], p["pier"], []
    for i, ((x0, y0), (x1, y1)) in enumerate(zip(ring, ring[1:] + ring[:1], strict=True)):
        whole = i % 2 == 0
        run = (-w / 2 if whole else w / 2) / (side - w)
        dx, dy = (x1 - x0) * run, (y1 - y0) * run
        part = {k: p[k] for k in ("foot", "crown", "top")}
        part["line"] = [[x0 + dx, y0 + dy], [x1 - dx, y1 - dy]]
        part["piers"] = [w / 2, side - w / 2] if whole else [0.0, side - 2 * w]
        out.append({**part, "pier": w if whole else 0.0, "thick": w})
    return out
