"""The gymnasium: its low gable roof with the red edge, the concrete pillars outside its long walls,
the pale east wall, the end walls of concrete slabs and the university's seal. Pure; `parts` as in
front.py, the numbers are in gym.json. What lies on the roof is in gymroof.py."""

import math

from facade import blocks
from facade.lines import Line
from facade.masonry import block, prism
from facade.mass import Mass, extruded, upright

from . import gymroof
from .flood import flood

NORTH, SOUTH = 90.0, -90.0  # the ways of walls that face north and south
SHOW = 0.02  # m: so far the slabs of an end wall stand before the wall behind them


def roof_height(p, u):
    """The height of the roof's face at `u`."""
    r = p["roof"]
    return r["ridge"]["z"] - r["slope"] * abs(u - r["ridge"]["u"])


def under(p, u):
    """The height at which walls end: inside the roof."""
    return roof_height(p, u) - p["roof"]["thick"] + 0.1


def _roof(p):
    r = p["roof"]
    (u0, u1), m, t = r["u"], r["ridge"]["u"], r["thick"]
    at = [(u, roof_height(p, u)) for u in (u1, m, u0)]
    section = [*((u, z - t) for u, z in reversed(at)), *at]
    (s0, s1), deep, high = r["s"], r["rake"]["deep"], r["rake"]["high"]
    sides, ends = extruded(section, (s0 + 0.03, s1 - 0.03))
    wide = [(u, roof_height(p, u)) for u in (u1 + 0.06, m, u0 - 0.06)]
    board = [*((u, z - high) for u, z in reversed(wide)), *((u, z + 0.02) for u, z in wide)]
    boards = [
        f for s in ((s0, s0 + deep), (s1 - deep, s1)) for part in extruded(board, s) for f in part
    ]
    return [
        ("soffit", sides[:2]), ("fascia", [sides[2], sides[5], *ends]), ("membrane", sides[3:5]),
        ("fascia", boards),
    ]  # fmt: skip


def _eaves(p):
    """The deep red board under both eaves, the gutter on it and the pale drip edge."""
    r, e = p["roof"], p["eaves"]
    (s0, s1), out = r["s"], {"fascia": [], "alu": []}
    rows = (
        ("board", "fascia", 0.04, 0.05),
        ("gutter", "fascia", 0.02, 0.03),
        ("drip", "alu", 0.05, 0.014),
    )
    for u, way in ((r["u"][0], 1), (r["u"][1], -1)):
        for name, key, back, short in rows:  # each ends a little before the next
            (z0, z1), o = e[name]["z"], e[name]["out"]
            path = [(s, u) for s in (s0 + short, s1 - short)][::way]
            out[key] += blocks.strip(path, [(-back, z0), (o, z0), (o, z1), (-back, z1)])
    return [*out.items()]


def _core(p):
    """The closed body inside the walls."""
    c, m = p["core"], p["roof"]["ridge"]["u"]
    u0, u1 = c["u"]
    top = [(u, under(p, u)) for u in (u1, m, u0)]
    sides, ends = extruded([(u0, c["foot"]), (u1, c["foot"]), *top], c["s"])
    return [("endwall", [*sides, *ends])]


def _east_wall(p, s, bay=None):
    """A piece of the pale wall between the eastern pillars; `bay` has its window and louvre."""
    e = p["east_wall"]
    wall = Mass(s, e["u"], e["z"])
    if bay is None:
        return [*wall.faces("stucco", "stucco").items()]
    line, g, w, v, sill = wall.line("east"), e["g"], bay["window"], bay["louvre"], e["sill"]
    wall.window("east", w["s"], w["z"], g, w["posts"], w["rails"])
    wall.patch("east", v["s"], v["z"], 0.09, "iron")
    a = wall.a("east", *v["s"])
    blades = gymroof.blades(line, (a[0] + 0.002, a[1] - 0.002), v["z"], e["blades"])
    z = w["z"][0]
    ledge = block(
        line,
        wall.a("east", *w["s"]),
        (-sill["out"], g["back"] + 0.02),
        (z - sill["high"], z + 0.017),
    )
    return [*wall.faces("stucco", "stucco").items(), ("precast", ledge), ("louvre", blades)]


def _pillars(p):
    """Pillars whose sides splay toward the wall, each with a red metal cap."""
    q, stone, joints, caps = p["pillars"], [], [], []
    levels, gap = p["end_walls"]["joints_z"][:-1], p["end_walls"]["gap"] / 2
    (front, wall), (z0, z1), cap = (w / 2 for w in q["wide"]), q["z"], q["cap"]
    ends = p["end_walls"]["south"], p["end_walls"]["north"]

    def within(s, back):
        """A place no nearer to the building's ends than `back`: the last pillars stand flush."""
        return min(max(s, ends[0] + back), ends[1] - back)

    for k, sign in ((0, 1), (1, -1)):
        u = [q[key][k] for key in ("front", "wall", "back")]
        for s in q["s"]:
            ring = [(s - h, v) for h, v in ((wall, u[2]), (wall, u[1]), (front, u[0]))]
            outline = (ring + [(2 * s - a, v) for a, v in ring[::-1]])[::sign]
            ring = [(within(a, p["end_walls"]["deep"] + 0.055), v) for a, v in outline]
            inner = [(s + (a - s) * 0.93, b + sign * 0.03) for a, b in ring]
            joints += prism(inner, z0 + 0.05, z1 - 0.04)
            up = p["end_walls"]["south_up"] if s == q["s"][-1] else 0.0
            rows = [z + up for z in levels]
            for z, h in zip([z0, *rows], [*rows, z1], strict=True):
                stone += prism(ring, z + gap, h - gap)
            top = [
                (within(a, 0.0), min(v, cap["u"][0]) if k == 0 else max(v, cap["u"][1]))
                for a, v in outline
            ]
            grown = [(a + math.copysign(cap["out"], a - s), b - sign * cap["out"]) for a, b in top]
            caps += prism(grown, z1 - 0.06, cap["top"])
    return [("endwall", stone), ("joint", joints), ("fascia", caps)]


def _slabs(p, line, sign, spans, joints):
    """The slabs of an end wall, each clear of the next by a joint, before a wall behind them.
    `sign` is -1 where the line's `a` runs against u."""
    e, slabs, back = p["end_walls"], [], []
    gap, front = e["gap"] / 2, (0.0, e["deep"] + 0.05)
    up = e["south_up"] if sign < 0 else 0.0
    levels = [e["foot"], *(z + up for z in e["joints_z"]), 200.0]

    def ring(u0, u1, z0, z1, down=0.0):
        level = (
            p["pillars"]["z"][1] - 0.03
        )  # over the pillars the wall ends level, under their caps
        east, west = p["roof"]["u"]
        turn = [u for u in (west + 0.03, west - 0.03, east + 0.03, east - 0.03) if u0 < u < u1]
        top = [
            (u, min(z1, (under(p, u) if east < u < west else level) - down))
            for u in (u1, *turn, u0)
        ]
        return [(sign * u, z) for u, z in [(u0, z0), (u1, z0), *top]][::sign]

    for (u0, u1), inner in zip(spans, joints, strict=True):
        back += upright(
            line, ring(u0 + 0.03, u1 - 0.03, e["foot"] + 0.02, 200.0, 0.09), (e["deep"], e["thick"])
        )
        stops = [u0 - gap, *inner, u1 + gap]
        for a, b in zip(stops, stops[1:], strict=False):
            for z, h in zip(levels, levels[1:], strict=False):
                if z + 0.05 < min(under(p, a), under(p, b)):
                    slabs += upright(line, ring(a + gap, b - gap, z + gap, h - gap), front)
    return [("endwall", slabs), ("joint", back)]


def _pipes(p):
    s = p["end_walls"]["north"] + p["pipe_out"]
    z = p["end_walls"]["foot"]
    return [(q["key"], q["radius"], (s, q["u"], z), (s, q["u"], q["top"])) for q in p["pipes"]]


def _south(p):
    """The south end wall: slabs where one sees it beside the link, plain over the roofs."""
    e = p["end_walls"]
    line, m = Line((e["south"], 0.0), SOUTH), p["roof"]["ridge"]["u"]
    pieces = _slabs(p, line, -1, e["u"][:1], e["joints_u"][:1])
    (_, u0), (_, u1) = e["u"]
    u1 -= 0.03  # inside the pillar
    ring = [
        (-u1, e["foot"]),
        (-u0 - 0.02, e["foot"]),
        *((-u, under(p, u)) for u in (u0 + 0.02, m, u1)),
    ]
    return [*pieces, ("endwall", upright(line, ring, (0.02, e["thick"])))]


def _seal(p):
    """The seal in relief: a round plate with a raised rim, a ring and a shield."""
    v, parts, m = p["seal"], 48, 0
    line = Line((p["end_walls"]["south"], 0.0), SOUTH)
    turn = [2 * math.pi * i / parts for i in range(parts)]

    def at(r, out, t):
        return (*line.at(-v["u"] + r * math.cos(t), -out), v["z"] + r * math.sin(t))

    rows = [[at(r, out, t) for t in turn] for r, out in v["profile"]]
    m = len(rows)
    skin = [
        [rows[k][i - 1], rows[k][i], rows[k + 1][i], rows[k + 1][i - 1]]
        for k in range(m - 1)
        for i in range(parts)
    ]
    s = v["shield"]
    half, (z0, z1) = s["wide"] / 2, s["z"]
    foot = [
        (half * x, z0 + (z1 - z0) * y)
        for x, y in ((0, 0), (0.55, 0.14), (0.9, 0.36), (1, 0.6), (1, 1))
    ]
    ring = [*foot, *((-x, z) for x, z in reversed(foot[1:]))]
    shield = upright(line, [(x - v["u"], z) for x, z in ring], (-s["out"], 0.0))
    return [("endwall", [*skin, rows[0][::-1], rows[-1], *shield])]


def parts(p):
    e, w = p["end_walls"], p["east_wall"]
    north = _slabs(p, Line((e["north"], 0.0), NORTH), 1, e["u"], e["joints_u"])
    floods = [flood(e["north"], f["u"], f["z"], f["foot"]) for f in p["floods"]]
    north += sum((f[0] for f in floods), [])
    rods = _pipes(p) + sum((f[1] for f in floods), [])
    return [
        ("_roof", [*_roof(p), *_eaves(p)], []),
        ("_roof_seams_and_vents", *gymroof.trim(p, roof_height)),
        ("_roof_wedges", gymroof.wedges(p), []),
        ("_roof_platform", *gymroof.platform(p)),
        ("_core", _core(p), []),
        ("_east_wall", _east_wall(p, w["north"], w["bay"]), []),
        ("_east_wall_south_UNVERIFIED", _east_wall(p, w["south"]), []),
        ("_pillars", _pillars(p), []),
        ("_north_end_walls", north, rods),
        ("_south_end_wall", _south(p), []),
        ("_seal", _seal(p), []),
    ]
