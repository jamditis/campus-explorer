"""The stair from the lower walk up to the entrance terrace, between the tower and the dining hall:
three flights between two walls, the terrace's own walls with the round arch in the north one, and
the dark red rails. The terrace's floor inside these walls is ground. Pure; in the dining hall's
frame, s runs north and u west, so the stair climbs along a falling u."""

import math

from facade import blocks, courses, masonry, pickets
from facade.outline import Outline
from facade.patchwork import Piece, arched, around, box
from facade.relief import Patch

from . import portal


def parts(plan):
    walls, rails = _terrace(plan), [("rail", _rails(plan))]
    return [
        ("_walls", walls, []),
        ("_stair", _stair(plan), []),
        ("_rails", rails, []),
    ]


def _terrace(plan):
    t = plan["terrace"]
    (s0, s1), (u0, u1), (z0, z1) = t["s"], t["u"], t["z"]
    ring = [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]
    body, a = Outline(ring, (z0, z1), {"north": 1, "west": 2}), t["arch"]
    (at,), r = body.a("north", a["at"]), a["half"]
    hole = arched(at - r, at + r, a["foot"], a["crown"])
    frame = (at - r - 0.3, at + r + 0.3, a["foot"] - 0.2, a["crown"] + 0.3)
    pieces = [Piece(ring, 0.0, "tan") for ring in around(box(*frame), [hole])]
    pieces.append(Piece(hole, a["deep"], "void", "tan"))
    body.panels["north"] = [(Patch(*frame, 0.0, None), pieces)]
    skins = body.faces("tan", "step")
    line = body.line("north")
    lamps = portal.lamps(
        line, {**a["lamps"], "a": [at - a["lamps"]["off"], at + a["lamps"]["off"]]}
    )
    rim = courses.course(ring, [1, 2], [tuple(p) for p in t["coping"]])
    return [*skins.items(), *lamps, ("step", rim)]


def flights(plan):
    """The nosing points (u, z) of the stair from its foot to the terrace, and its section."""
    z, line, section = plan["stair"]["z"][0], [], []
    rise = (plan["stair"]["z"][1] - z) / sum(n for n, _ in plan["stair"]["flights"])
    for n, u in plan["stair"]["flights"]:
        line.append((u, z))
        for i in range(n):
            at = u - i * plan["stair"]["tread"]
            section += [(at, z), (at, z + rise)]
            z += rise
        line.append((u - (n - 1) * plan["stair"]["tread"], z))
    return line, section


def _stair(plan):
    n = plan["stair"]
    line, section = flights(plan)
    (s0, s1), foot, end = n["s"], n["foot"], n["end"]
    ring = [(line[0][0], foot), *section, (end, n["z"][1]), (end, foot)]
    out = [("step", extruded(ring, (s0, s1)))]
    for s in n["walls"]:
        top = _wall_top(plan)
        ring = [(top[0][0], foot), *top, (top[-1][0], foot)]
        out.append(("tan", extruded(ring, s)))
        cap = [(u, z - 0.02) for u, z in top] + [(u, z + n["cap"]) for u, z in reversed(top)]
        out.append(("step", extruded(cap[::-1], (s[0] - 0.03, s[1] + 0.03))))
    return out


def _wall_top(plan):
    """The top of the walls beside the stair: over the nosings along the flights, level between."""
    line, up, n = flights(plan)[0], plan["stair"]["over"], plan["stair"]
    top = [(u, z + up) for u, z in line]
    return [(n["start"], top[0][1]), *top, (n["wall_end"], top[-1][1])]


def extruded(ring, s):
    """A section, points (u, z), as a closed body between two values of s."""
    turn = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, [*ring[1:], ring[0]], strict=True))
    ring = ring if turn > 0 else ring[::-1]
    low, high = ([(x, *p) for p in ring] for x in s)
    n = len(ring)
    sides = [[low[i], low[(i + 1) % n], high[(i + 1) % n], high[i]] for i in range(n)]
    return [*sides, high, low[::-1]]


def _nearer(p, q, by=0.04):
    """The end of a rail, a little inside the end of the wall that carries it."""
    t = by / math.dist(p, q)
    return tuple(a + t * (b - a) for a, b in zip(p, q, strict=True))


def _rails(plan):
    """Pickets on both walls of the stair and round the terrace, and two rails in the stair."""
    n, t, out = plan["stair"], plan["terrace"], []
    top = [(u, z + n["cap"]) for u, z in _wall_top(plan)]
    top[0], top[-1] = _nearer(top[0], top[1]), _nearer(top[-1], top[-2])
    for s in n["walls"]:
        out += pickets.rail([(sum(s) / 2, u, z) for u, z in top], plan["rail"])
    (s0, s1), (_, u1), z = t["s"], t["u"], t["coping"][-2][1]
    e = 0.12
    out += pickets.rail([(s1 - e, t["u"][0] + 0.3, z), (s1 - e, u1 - e, z), (s0 + e, u1 - e, z)],
                        plan["rail"])  # fmt: skip
    h, line = plan["handrail"], flights(plan)[0]
    for s in h["at"]:
        for (u0, z0), (u1, z1) in zip(line[::2], line[1::2], strict=True):
            e = h["beyond"]
            run = [(s, u0 + e, z0), (s, u0, z0), (s, u1, z1), (s, u1 - e, z1)]
            path, w = [p[:2] for p in run], h["wide"] / 2
            profile = [(-w, h["top"] - 2 * w), (w, h["top"] - 2 * w), (w, h["top"]), (-w, h["top"])]
            out += blocks.strip(path, profile, [p[2] for p in run])
            for u, z in ((u0 + e / 2, z0), (u1 - e / 2, z1)):
                ring = [(s - w, u - w), (s + w, u - w), (s + w, u + w), (s - w, u + w)]
                out += masonry.prism(ring, z - 0.03, z + h["top"] - w)
    return out
