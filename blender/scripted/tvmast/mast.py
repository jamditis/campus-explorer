"""The TV tower: three legs that lean together, the bracing between them in panels, the platforms,
the cables up the middle, the pole on top and the footings.

Pure: a bar is (material key, radius, foot, head), a face a ring of (s, u, z) that looks out. All
members are thin round bars, which keeps the lattice light and see-through.
"""

import math
from itertools import pairwise

from facade import blocks

FACES = ((0, 1), (1, 2), (2, 0))  # the legs at the two ends of each face


def parts(p):
    rods = _legs(p) + _bracing(p) + _platforms(p) + _cables(p)
    pole, lids = _pole(p)
    solids = [("round red", pole), ("red", lids), ("footing", _footings(p))]
    return [("", solids, rods), ("_beacons_UNVERIFIED", [], _beacons(p))]


def size(p, z):
    """How large the triangle of the legs is at a height, as a share of that at the foot."""
    pieces = list(pairwise(p["taper"]))
    (z0, a), (z1, b) = next((v for v in pieces if z <= v[1][0]), pieces[-1])
    return a + (b - a) * (z - z0) / (z1 - z0)


def leg(p, k, z):
    """The place of leg `k` at a height."""
    (s, u), n, (c, d) = p["legs"][k], size(p, z), p["centre"]
    return c + (s - c) * n, d + (u - d) * n, z


def painted(p, foot, head, radius):
    """A bar as one piece for each band of paint that it crosses."""
    low, high = sorted((foot, head), key=lambda v: v[2])
    limits = [z for z in p["bands"] if low[2] + 0.05 < z < high[2] - 0.05]
    levels = [low[2], *limits, high[2]]
    if not limits:
        return [(colour(p, (low[2] + high[2]) / 2), radius, low, high)]

    def at(z):
        t = (z - low[2]) / (high[2] - low[2])
        return tuple(a + (b - a) * t for a, b in zip(low, high, strict=True))

    return [(colour(p, (a + b) / 2), radius, at(a), at(b)) for a, b in pairwise(levels)]


def colour(p, z):
    """Orange red at the foot, then white and crimson by turns."""
    band = sum(z > limit for limit in p["bands"])
    return "white" if band % 2 else "red" if band else "orange"


def _thick(p, what, z):
    """The radius of a kind of member: it gets less with height."""
    (r0, r1), (z0, z1) = p["radius"][what], (p["taper"][0][0], p["taper"][-1][0])
    return r0 + (r1 - r0) * (z - z0) / (z1 - z0)


def _legs(p):
    out = []
    levels = sorted({p["foot"], *(z for z, _ in p["taper"][1:]), 210.0, 250.0})
    for k in range(3):
        for a, b in pairwise(levels):
            r = _thick(p, "leg", (a + b) / 2)
            out += painted(p, leg(p, k, a), leg(p, k, b), r)
    return out


def _between(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b, strict=True))


def _bracing(p):
    """In each panel two bars from the legs' lower ends meet in the middle of the level bar above.
    In the tall panels at the foot these bars are stiffened by smaller ones."""
    out = []
    for z0, z1 in pairwise(p["levels"]):
        for i, j in FACES:
            a, b, c, d = leg(p, i, z0), leg(p, j, z0), leg(p, j, z1), leg(p, i, z1)
            top = _between(d, c, 0.5)
            out += painted(p, d, c, _thick(p, "level", z1))
            for v in (a, b):
                out += painted(p, v, top, _thick(p, "brace", z0))
            if z1 - z0 > p["tall"]:
                out += _stiffened(p, (a, b, c, d), top)
    return out


def _stiffened(p, corners, top):
    a, b, c, d = corners
    r, out = _thick(p, "small", a[2]), []
    left, right = _between(a, top, 0.5), _between(b, top, 0.5)
    out += painted(p, _between(a, d, 0.5), _between(b, c, 0.5), r)
    for foot, head, middle, t in ((a, d, left, 0.25), (b, c, right, 0.75)):
        out += painted(p, middle, head, r)
        out += painted(p, middle, _between(d, c, t), r)
        low = _between(foot, top, 0.25)
        out += painted(p, _between(foot, head, 0.25), low, r)
        out += painted(p, _between(foot, head, 0.5), low, r)
    return out


def _platforms(p):
    """Rails round the platforms, whose floor is a second bar beside the level bar."""
    out, n = [], p["platforms"]
    for z in n["levels"]:
        key = colour(p, z + 0.5)
        ring = [leg(p, k, z) for k in range(3)]
        mid = p["centre"]
        inner = [
            (mid[0] + 0.86 * (s - mid[0]), mid[1] + 0.86 * (u - mid[1]), z) for s, u, _ in ring
        ]
        for i, j in FACES:
            a, b = inner[i], inner[j]
            out.append((key, n["floor"], a, b))
            for h in n["rail"]:
                out.append((key, 0.03, (*a[:2], z + h), (*b[:2], z + h)))
            count = max(2, round(math.dist(a, b) / n["step"]))
            for k in range(count):
                s, u, _ = _between(a, b, k / count)
                out.append((key, 0.03, (s, u, z), (s, u, z + n["rail"][-1])))
    return out


def _cables(p):
    """The cables that go up the middle and the ladder beside them, with their stays."""
    n, out = p["cables"], []
    (z0, z1), (s, u) = n["z"], p["centre"]
    for a, b, w in ((z0, 180.0, n["wide"]), (180.0, z1, 0.75 * n["wide"])):
        out.append(("cable", 0.13, (s, u, a), (s, u, b)))
        for off in (-w, w):  # sprayed with the tower's paint
            out += painted(p, (s + off, u, a), (s + off, u, b), 0.11)
            out += painted(p, (s + 0.5 * off, u + 0.16, a), (s + 0.5 * off, u + 0.16, b), 0.1)
        for off in (-1.4 * w, 1.4 * w):
            out += painted(p, (s + off, u - 0.25, a), (s + off, u - 0.25, b), 0.05)
        for z in p["levels"]:
            if a < z <= b:
                key, near = colour(p, z), (s - 1.5 * w, s + 1.5 * w)
                out.append((key, 0.04, (near[0], u - 0.25, z), (near[1], u - 0.25, z)))
                far = _between(leg(p, 1, z), leg(p, 2, z), 0.5)
                out.append((key, 0.04, (near[1], u - 0.25, z), far))
                out.append((key, 0.04, (near[0], u - 0.25, z), leg(p, 0, z)))
    return out


def _pole(p):
    n = p["pole"]
    return blocks.turned(p["centre"], [tuple(v) for v in n["profile"]], 10)


def _beacons(p):
    """Red lamps on the legs and on the pole."""
    out, (c, d) = [], p["centre"]
    for z in p["beacons"]["levels"]:
        for k in range(3):
            s, u, _ = leg(p, k, z)
            t = 1 + 0.35 / math.dist((s, u), (c, d))
            at = c + (s - c) * t, d + (u - d) * t
            out.append(("beacon", 0.11, (*at, z), (*at, z + 0.3)))
    z = p["beacons"]["top"]
    out.append(("beacon", 0.16, (c, d, z - 0.02), (c, d, z + 0.4)))
    return out


def _footings(p):
    out = []
    for k, (z0, z1) in enumerate(p["footings"]["z"]):
        s, u, _ = leg(p, k, z1)
        w = p["footings"]["wide"] / 2
        out += blocks.box((s - w, s + w), (u - w, u + w), (z0, z1))
    return out
