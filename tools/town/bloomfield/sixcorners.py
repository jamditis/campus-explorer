"""The two small squares at the six corners, where Bloomfield Avenue meets Broad Street, Glenwood
Avenue and Washington Street: brick between the walks, low curved brick walls with a pale coping,
beds, a hedge, benches. And the strip of brick behind the curb of the shopping streets.

Places are read from the state's aerial of 2020, within half a metre. The wall with a round plaque
is on a street-level photograph of 6 August 2018 (tools/kit/CREDITS.md). UNVERIFIED: every height,
the backs of the walls, the plants' kinds, the strip's width and where it stops.
"""

import math

from looks import material
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union
from streetlines import ISLANDS, STREETS

PAVER = ("pavers", "herringbone_walk", "#a06d5f")
BRICK = material("brick", "#8a5a48")
COPING = ("stone", "trim_c9c3b4", "#c9c3b4")
RED = ("roof", "roof_8e3a36", "#8e3a36")
# centre, radius outside, from and to in degrees, where a plaque stands on a rise of the coping
NORTH = ((-7.9, -346.5), 3.9, 100, 252, None)
SOUTH = ((-30.3, -374.4), 3.9, 5, 112, 72)
LOW = ((-22.9, -377.3), 3.8, 180, 262, None)
WALLS = [NORTH, SOUTH, LOW]
BED = Polygon(
    [(-34.5, -374.7), (-33.2, -372.3), (-32, -370.4), (-27.7, -368), (-27.1, -371.2), (-26.6, -374),
     (-29.4, -375.7), (-30.8, -377.6), (-31.6, -375.5)]
)  # fmt: skip
SMALL = Polygon([(-26, -377.4), (-25.6, -379.2), (-24.4, -380.4), (-22.9, -380.8), (-23.6, -378.6)])
BRICKS = [
    Polygon([(-3.9, -333), (-4.8, -341), (-5.3, -347), (-6.2, -351), (-7.1, -357.7), (-9.9, -351.6),
             (-12.4, -347.6), (-12.3, -344.6), (-10.6, -342), (-8.7, -339.7)]),
    Polygon([(-36.3, -376), (-34.2, -379), (-32.8, -381), (-31.5, -381.2), (-29.4, -378.4),
             (-26.5, -379.6), (-22.6, -381.2), (-22.6, -379.6), (-25, -375.2), (-26.3, -373.4),
             (-30, -373), (-34.6, -374.4)]),
]  # fmt: skip
PAVED = [  # concrete up to the shops
    Polygon([(-1, -326), (-0.5, -338), (-4, -361), (-9, -358), (-15.5, -347), (-13, -340),
             (-5, -328)]),
    Polygon([(-42, -381), (-34, -368), (-29, -365), (-25, -366), (-15, -385), (-22, -388)]),
]  # fmt: skip
BENCHES = [((-4.5, -343.4), 184), ((-4.1, -347.3), 184), ((-6.7, -353.9), 190),
           ((-33, -376.2), 250), ((-28.8, -377.5), 250)]  # fmt: skip
SHRUBS = [
    ("shrub_tall", -30.4, -373.6), ("shrub_round", -32.3, -373.4), ("shrub_round", -28.4, -373.4),
    ("shrub_round", -29.6, -371.9), ("shrub_low", -31.4, -371.9), ("shrub_low", -28.2, -369.2),
    ("shrub_low", -29.5, -375), ("shrub_round", -30.9, -375.6), ("hydrangea", -33.3, -374),
    ("shrub_round", -24.9, -378.8), ("shrub_low", -23.8, -379.7), ("shrub_low", -25.2, -377.8),
]  # fmt: skip
STRIP, SHOPPING = 0.9, ("Broad Street", "Bloomfield Avenue", "Washington Street", "Glenwood Avenue",
                        "Lackawanna Place")  # fmt: skip


def redraw(d, center):
    """The ground layers `d` with the brick and the beds; `center`: the shopping streets' area."""
    beds = unary_union([BED, SMALL])
    paved = unary_union(PAVED).difference(d["road"] | d["white"] | d["yellow"] | beds)
    for key in ("lawn", "yard", "lot"):
        d[key] = d[key].difference(paved)
    d["pave"] = d["pave"] | paved
    d["lawn"], d["pave"] = d["lawn"] | beds, d["pave"].difference(beds)
    lines = unary_union([LineString(s["line"]) for s in STREETS if s["name"] in SHOPPING])
    roadway = (d["road"] | d["white"] | d["yellow"]).intersection(center.buffer(20))
    strip = roadway.buffer(STRIP, join_style="mitre").intersection(lines.buffer(17))
    brick = (strip.intersection(center) | unary_union(BRICKS)).intersection(d["pave"])
    brick = brick.difference(unary_union([Polygon(r) for k in ISLANDS.values() for r in k]))
    return {"brick": brick, **d}


def round_wall(m, p, centre, r, a0, a1, plaque):
    z = p.z(*centre)
    n = max(6, round((a1 - a0) / 9))
    turn = [math.radians(a0 + (a1 - a0) * k / n) for k in range(n + 1)]
    at = lambda t, r: (centre[0] + r * math.cos(t), centre[1] + r * math.sin(t))  # noqa: E731
    top = [0.0 if plaque is None else 0.6 * math.exp(-((r * (t - math.radians(plaque)) / 1.1) ** 2))
           for t in turn]  # fmt: skip
    top = [z + 0.75 + e for e in top]
    for foot, high, out, back, mat in ((-0.3, 0, 0, 0.32, BRICK), (0, 0.1, 0.05, 0.37, COPING)):
        low = [z + foot] * (n + 1) if mat is BRICK else top
        for k in range(n):
            a, b = at(turn[k], r + out), at(turn[k + 1], r + out)
            c, d = at(turn[k + 1], r - back), at(turn[k], r - back)
            up = top[k] + high, top[k + 1] + high
            m.poly([(*a, low[k]), (*b, low[k + 1]), (*b, up[1]), (*a, up[0])], mat)
            m.poly([(*c, low[k + 1]), (*d, low[k]), (*d, up[0]), (*c, up[1])], mat)
            if mat is COPING:
                m.poly([(*a, up[0]), (*b, up[1]), (*c, up[1]), (*d, up[0])], mat)
        for k, (e, f) in ((0, (r - back, r + out)), (n, (r + out, r - back))):
            e, f = at(turn[k], e), at(turn[k], f)
            m.poly([(*e, low[k]), (*f, low[k]), (*f, top[k] + high), (*e, top[k] + high)], mat)
    if plaque is None:
        return
    t = math.radians(plaque)
    u = (-math.sin(t), math.cos(t))
    for size, out, mat in ((0.36, 0.08, COPING), (0.29, 0.1, RED)):
        (x, y), ring = at(t, r + out), []
        for k in range(16):
            e = math.tau * k / 16
            ring.append((x + u[0] * size * math.cos(e), y + u[1] * size * math.cos(e),
                         z + 0.86 + size * math.sin(e)))  # fmt: skip
        m.poly(ring, mat)


def build(m, p):
    with m.inferred():
        for wall in WALLS:
            round_wall(m, p, *wall)


def spots():
    """(x, y, radius) of what the props keep away from."""
    out = []
    for (x, y), r, a0, a1, _ in WALLS:
        out += [(x + r * math.cos(t), y + r * math.sin(t), 0.45)
                for t in (math.radians(a) for a in range(a0, a1 + 1, 12))]  # fmt: skip
    return out


def furnish(x):
    """The hedge round the northern wall, the beds' shrubs, the benches and a planter."""
    n, ((cx, cy), r, a0, a1, _) = 0, NORTH
    k = round(math.radians(a1 - a0) * (r + 0.55) / 1.7)
    for i in range(k + 1):
        t = math.radians(a0 + (a1 - a0) * i / k)
        q = cx + (r + 0.55) * math.cos(t), cy + (r + 0.55) * math.sin(t)
        n += x.put("hedge", *q, t, 0.3, always=True)
    for kind, px, py in SHRUBS:
        n += x.put(kind, px, py, px * 7 % math.tau, 0.3, always=True)
    for q, look in BENCHES:
        n += x.put("bench", *q, math.radians(look), 0.6)
    return n + x.put("planter_town", -6.9, -345.9, 0, 0.7)
