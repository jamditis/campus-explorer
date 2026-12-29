"""Glen Ridge station: tracks in a cutting under Ridgewood Avenue, two platforms, and the stone
house with its wide roofs at the height of the street. Lengths, heights and roof slopes are from the
2023 scan; forms and materials from photographs in the state's survey of stations. UNVERIFIED: the
colours, windows, doors and posts."""

import math

import looks
from cuttings import deck_heights
from frame import Frame, between
from shapely.geometry import Polygon, box

# s runs south-east along the tracks, v to the left of that (north-east)
_K = math.hypot(0.605, 0.796)
ORIGIN, TURN = (-590.0, 415.0), (0.605 / _K, -0.796 / _K)
OWN = {"s-590_430", "s-569_410", "s-574_375"}  # the scan's roofs of stairs, ramps and platforms
MIDDLE = [(-300, -1.9), (0, -1.9), (35, -3.0), (300, -3.2)]  # between the two tracks
BACK, BRIDGE = -10.4, (-4.6, 20.3)
WEST, EAST = (-52.0, 60.0), (-48.0, 60.0)
RISE, KNEE = 0.45, 1.2  # the platform over the bed; a bridge's depth
HOUSE = (-19.5, -9.3, -28.4, -13.6)
RIDGE, EAVE, HIGH = -15.0, 62.4, 66.7
FALL = [
    (-25.4, 62.35),
    (-19.5, 62.9),
    (RIDGE, HIGH),
    (-9.5, 62.1),
    (-6.8, 61.0),
]  # the roof along s

STONE = ("concrete", "glenridge_stone", "#85705f")
TRIM = ("wood", "glenridge_trim", "#4a3b33")
ROOF = ("shingle", "roof_6d5f57", "#6d5f57")
WALL = ("concrete", "glenridge_wall", "#8f897e")
PAVED = ("asphalt", "platform_asphalt", "#5a5958")
YELLOW = ("", "platform_edge", "#d2a92c")
BLACK = ("metal", "station_fence", "#232527")
GREEN = ("metal", "glenridge_canopy", "#39483f")
GLASS = ("glass", "window", "#2b3640")
MATS = looks.mats("concrete", "#85705f", "#4a3b33", "#6f5f52", "#4a3b33")


def frame(m=None):
    return Frame(m, ORIGIN, TURN)


def platform(side):
    """The outline of a platform (s, v), 3.5 m from the middle of the tracks to its edge."""
    s0, s1 = WEST if side < 0 else EAST
    at = [s0 + (s1 - s0) * i / 16 for i in range(17)]
    edge = [(s, between(MIDDLE, s) + 3.5 * side) for s in at]
    back = BACK if side < 0 else 5.5
    return Polygon([*edge, (s1, back), (s0, back)]).buffer(0)


def raised():
    """Where a platform is the ground; under the bridge the street is."""
    f = frame()
    under = box(BRIDGE[0], -40, BRIDGE[1], 40)
    bed = box(WEST[0], -7.0, WEST[1], 5.4)  # and the strip between it and the track
    out = [q.difference(under) for q in (platform(-1), platform(1), bed)]
    parts = [g for q in out for g in getattr(q, "geoms", [q])]
    shape = Polygon()
    for g in parts:
        shape = shape.union(Polygon([f.xy(*q) for q in g.exterior.coords]).buffer(0))
    return shape


def track(x, y):
    """The map's tracks lie up to 2.5 m beside the scan's at the platforms."""
    f = frame()
    s, v = f.back(x, y)
    k = max(0.0, 1 - max(0.0, abs(s - 3) - 66) / 60)
    if k == 0 or abs(v) > 9:
        return x, y
    mid = between(MIDDLE, s)
    return f.xy(s, v + k * (mid + (2.0 if v > 0 else -2.0) - v))


def level(x, y, z):
    """The street on its bridge and the ground beside it, which the plan's coarse net smooths."""
    s, v = frame().back(x, y)
    if not (-60 < s < 75 and -45 < v < 32):
        return z
    if -20 < s < BRIDGE[1] and -40 < v < BACK - 0.05:
        z = 58.45
    elif 22 < s < 62 and -24 < v < BACK - 0.05:
        z = max(z, 58.4 - 0.045 * (s - 22))
    elif -30 < s < BRIDGE[0] - 0.5 and 9.6 < v < 17:
        z = min(z, 47.95)
    away = max(BRIDGE[0] - 0.4 - s, s - BRIDGE[1] - 0.4, 0.0)
    return max(z, 58.3 - 0.047 * max(0.0, v) - 1.3 * away) if v > -30 else z


def build(m, p):
    f = frame(m)
    bed = deck_heights(p.d["decks"]["rail"]["z"])
    floor = lambda s, v: bed(*f.xy(s, between(MIDDLE, s))) + RISE  # noqa: E731
    platforms(f, p, floor)
    house(f)
    entrance(f)
    with m.inferred():
        roof(f, floor, (-50.5, -22.0), (-10.0, -5.9), (56.85, 56.35))
        roof(f, floor, (-22.0, -5.2), (-13.3, -5.9), (56.35, 56.2))
        roof(f, floor, (-22.5, -5.2), (1.9, 5.9), (56.35, 56.15))
        stairs(f)
        for s0, s1, v in ((24, 58, BACK + 0.35), (22.5, 58, 5.3), (-46, -24, 5.3)):
            f.fence((s0, v), (s1, v), floor, BLACK)
        for s in (-46, -34, 28, 40, 52):
            for v, k in ((-9.6, 1), (5.0, -1)):
                lamp(f, s, v, k, floor(s, v))


def platforms(f, p, floor):
    for side in (-1, 1):
        shape = platform(side)
        edge = shape.boundary
        back = BACK if side < 0 else 5.5
        line = shape.difference(
            Polygon(
                [
                    (-90, back),
                    (90, back),
                    *((s, between(MIDDLE, s) + 4.15 * side) for s in range(90, -91, -10)),
                ]
            ).buffer(0)
        )
        for s0 in range(-60, 75, 7):  # a square of the map takes what lies in it
            cut = box(s0, -30, s0 + 7, 30)
            f.sheet(PAVED, shape.difference(line).intersection(cut), floor)
            f.sheet(YELLOW, line.intersection(cut), floor)
        ring = list(edge.coords)
        if not Polygon(ring).exterior.is_ccw:
            ring.reverse()
        for a, b in zip(ring, ring[1:], strict=False):
            n = max(1, round(math.dist(a, b) / 5))
            at = [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
                  for i in range(n + 1)]  # fmt: skip
            for c, d in zip(at, at[1:], strict=False):
                zc, zd = floor(*c), floor(*d)
                foot = [min(z - 0.7, p.z(*f.xy(*q)) - 0.4) for z, q in ((zc, c), (zd, d))]
                f.face(WALL, (*c, foot[0]), (*d, foot[1]), (*d, zd), (*c, zc))
                if side < 0 and c[1] == d[1] == BACK:  # the cutting's wall
                    tops = [max(z + 0.1, p.z(*f.xy(q[0], BACK - 0.6)) + 0.35)
                            for z, q in ((zc, c), (zd, d))]  # fmt: skip
                    under = [min(t, 58.3) for t in tops]
                    f.face(WALL, (*d, zd), (*c, zc), (*c, under[0]), (*d, under[1]))
                    low, high = [(q[0], q[1] - 0.35) for q in (c, d)], tops
                    f.face(WALL, (*low[0], 50), (*low[1], 50), (*low[1], high[1]),
                           (*low[0], high[0]))  # fmt: skip
                    f.face(WALL, (*low[1], high[1]), (*d, high[1]), (*c, high[0]),
                           (*low[0], high[0]))  # fmt: skip
    a, b = BRIDGE  # the street's bridge over the west platform, which the track's bed leaves out
    z = 58.3
    f.face(GREEN, (a, -5, z - KNEE), (a, BACK, z - KNEE), (b, BACK, z - KNEE), (b, -5, z - KNEE))
    for s, k in ((a, -1), (b, 1)):
        for t, turn, foot in ((s, k, KNEE), (s - 0.25 * k, -k, 0.2)):
            q = [(t, BACK, z - foot), (t, -5, z - foot), (t, -5, z + 1.1), (t, BACK, z + 1.1)]
            f.face(WALL, *(q if turn > 0 else q[::-1]))
        lo, hi = min(s, s - 0.25 * k), max(s, s - 0.25 * k)
        f.face(WALL, (lo, BACK, z + 1.1), (hi, BACK, z + 1.1), (hi, -5, z + 1.1), (lo, -5, z + 1.1))


def house(f):
    s0, s1, v0, v1 = HOUSE
    top = lambda s: between(FALL, s)  # noqa: E731
    sides = ((s0, v1), (s0, v0)), ((s0, v0), (s1, v0)), ((s1, v0), (s1, v1)), ((s1, v1), (s0, v1))
    walls = [f.wall(a, b, MATS) for a, b in sides]
    for w in walls:
        w.flat(0, w.len, 51.6, EAVE - 0.3, "wall")
    for v, k in ((v0, -1), (v1, 1)):  # the gables, up to the hips over them
        q = [(s0, v, EAVE - 0.3), (s1, v, EAVE - 0.3), (s1, v, top(s1)), (-12.6, v, 64.75),
             (-17.3, v, 64.75), (s0, v, top(s0))]  # fmt: skip
        f.face(STONE, *(q if k < 0 else q[::-1]))
        out = v + 0.35 * k
        with f.m.inferred():  # a round-headed window
            arc = [(-14.95 + 1.1 * math.cos(math.pi * i / 10), 1.1 * math.sin(math.pi * i / 10))
                   for i in range(11)]  # fmt: skip
            pts = [(s, v + 0.06 * k, 62.95 + z) for s, z in arc]
            f.face(GLASS, *(pts if k < 0 else pts[::-1]))
        for (a, za), (b, zb) in ((FALL[1], (-17.3, 64.8)), ((-12.6, 64.7), FALL[3])):  # the verge
            for x, turn in ((out, k), (v, -k)):
                q = [(a, x, za - 0.3), (b, x, zb - 0.3), (b, x, zb), (a, x, za)]
                f.face(TRIM, *(q if turn < 0 else q[::-1]))
        peak = (RIDGE, v - 2.9 * k, HIGH)
        q = [(-17.3, out, 64.8), (-12.6, out, 64.7), peak]
        f.face(ROOF, *(q if k < 0 else q[::-1]))
        for a, b in ((-17.3, FALL[1]), (-12.6, FALL[3])):  # the slopes beside the hip
            z = 64.8 if a < RIDGE else 64.7
            q = [(a, out, z), peak, (b[0], peak[1], b[1]), (b[0], out, b[1])]
            f.face(ROOF, *(q if (a < RIDGE) == (k < 0) else q[::-1]))
    r0, r1 = v0 + 2.9, v1 - 2.9
    for (a, za), (b, zb) in zip(FALL, FALL[1:], strict=False):
        lo, hi = (r0, r1) if FALL[1][0] <= a < FALL[3][0] else (v0 - 0.35, v1 + 0.35)
        f.face(ROOF, (a, lo, za), (b, lo, zb), (b, hi, zb), (a, hi, za))
        if lo != r0:  # a porch: its ceiling and ends
            f.face(
                TRIM, (a, hi, za - 0.25), (b, hi, zb - 0.25), (b, lo, zb - 0.25), (a, lo, za - 0.25)
            )
            for v, k in ((lo, -1), (hi, 1)):
                q = [(a, v, za - 0.25), (b, v, zb - 0.25), (b, v, zb), (a, v, za)]
                f.face(TRIM, *(q if k < 0 else q[::-1]))
    for (s, z), k in ((FALL[0], -1), (FALL[-1], 1)):
        q = [
            (s, v0 - 0.35, z - 0.25),
            (s, v1 + 0.35, z - 0.25),
            (s, v1 + 0.35, z),
            (s, v0 - 0.35, z),
        ]
        f.face(TRIM, *(q if k > 0 else q[::-1]))
    # the porch before the west gable
    a, b, out = -23.0, -9.5, -32.0
    f.face(ROOF, (a, out, 61.4), (b, out, 61.4), (b, v0, 62.25), (a, v0, 62.25))
    f.face(TRIM, (a, v0, 62.0), (b, v0, 62.0), (b, out, 61.15), (a, out, 61.15))
    f.face(TRIM, (a, out, 61.15), (b, out, 61.15), (b, out, 61.4), (a, out, 61.4))
    f.face(TRIM, (a, v0, 62.0), (a, out, 61.15), (a, out, 61.4), (a, v0, 62.25))
    f.face(TRIM, (b, out, 61.15), (b, v0, 62.0), (b, v0, 62.25), (b, out, 61.4))
    f.box((-11.6, -10.6), (-19.4, -18.2), (62.5, 67.3), STONE)
    with f.m.inferred():
        for w, spans in ((walls[1], (2.2, 5.1, 8.0)), (walls[2], (1.7, 9.2, 11.8)),
                         (walls[0], (2.5, 6.0, 9.5, 12.8)), (walls[3], (2.6, 7.6))):  # fmt: skip
            for c in spans:
                w.slab(c - 0.75, c + 0.75, 59.3, 61.4, 0.05, "frame")
                for k in (-0.62, 0.04):
                    w.flat(c + k, c + k + 0.58, 59.42, 61.28, "glass", 0.07)
        w = walls[2]  # the doors behind the pediment
        w.slab(3.7, 6.3, 58.45, 61.0, 0.05, "frame")
        for k in (3.85, 5.05):
            w.flat(k, k + 1.1, 58.55, 60.85, "glass", 0.07)
        for s, v in (
            [(-7.2, v) for v in (-28.2, -21.0, -17.4, -14.0)]
            + [(s, -31.6) for s in (-22.6, -18.2, -13.8, -9.9)]
            + [(-24.9, -28.2), (-24.9, -23.4)]
        ):
            f.box(
                (s - 0.13, s + 0.13), (v - 0.13, v + 0.13), (58.0, 62.0 if s < -24 else 61.1), TRIM
            )
    f.box((HOUSE[1], BRIDGE[0]), (v1 - 0.2, v1 + 0.2), (51.6, 59.4), STONE)  # above the platform


def entrance(f):
    """The gable over the way in, its eaves turned up."""
    mid, half, s1 = -23.5, 2.5, -2.7
    e = s1 - 0.1
    line = [(-half, 60.55), (-1.5, 60.85), (-0.6, 61.4), (0.0, 61.95), (0.6, 61.4), (1.5, 60.85),
            (half, 60.55)]  # fmt: skip
    back = lambda z: -9.5 if z > 61 else -7.0  # noqa: E731
    for (a, za), (b, zb) in zip(line, line[1:], strict=False):
        sa, sb = back(za), back(zb)
        f.face(ROOF, (sa, mid + a, za), (s1, mid + a, za), (s1, mid + b, zb), (sb, mid + b, zb))
        f.face(TRIM, (e, mid + a, 60.35), (e, mid + b, 60.35), (e, mid + b, zb),
               (e, mid + a, za))  # fmt: skip
    f.face(TRIM, (-7, mid + half, 60.35), (e, mid + half, 60.35), (e, mid - half, 60.35),
           (-7, mid - half, 60.35))  # fmt: skip
    for k in (-1, 1):
        v = mid + half * k
        q = [(-7, v, 60.35), (s1, v, 60.35), (s1, v, 60.55), (-7, v, 60.55)]
        f.face(TRIM, *(q if k < 0 else q[::-1]))
        with f.m.inferred():
            f.box(
                (s1 - 0.45, s1 - 0.15),
                (v - 0.15 - 0.15 * k, v + 0.15 - 0.15 * k),
                (58.0, 60.4),
                TRIM,
            )


def roof(f, floor, s, v, z):
    """A flat platform roof that falls with the platform, on pairs of posts."""
    n = max(1, round((s[1] - s[0]) / 4.6))
    at = [s[0] + (s[1] - s[0]) * i / n for i in range(n + 1)]
    h = [z[0] + (z[1] - z[0]) * i / n for i in range(n + 1)]
    for a, b, za, zb in zip(at, at[1:], h, h[1:], strict=False):
        up = [(a, v[0], za), (b, v[0], zb), (b, v[1], zb), (a, v[1], za)]
        low = [(x, y, q - 0.32) for x, y, q in up]
        f.face(GREEN, *up)
        f.face(TRIM, *low[::-1])
        for i in (0, 2):
            f.face(GREEN, low[i], low[i + 1], up[i + 1], up[i])
        if a == at[0]:
            f.face(GREEN, low[3], low[0], up[0], up[3])
        if b == at[-1]:
            f.face(GREEN, low[1], low[2], up[2], up[1])
        c, zc = (a + b) / 2, (za + zb) / 2 - 0.3
        for k in (v[0] + 0.7, v[1] - 1.0):
            f.box((c - 0.09, c + 0.09), (k - 0.09, k + 0.09), (floor(c, k) - 0.1, zc), BLACK)


def stairs(f):
    """East: a covered stair from the platform to the street. West: an open one along the wall."""
    v0, v1, s0, s1, low, high = 6.0, 9.6, -20.0, BRIDGE[0], 52.3, 58.0
    line = [(s0, 55.6), (s0 + 3, 55.6), (-7.5, 61.2), (s1, 61.2)]
    foot = [(s0, low), (s0 + 3, low), (-7.5, high), (s1, high)]
    for (a, za), (b, zb), (_, fa), (_, fb) in zip(line, line[1:], foot, foot[1:], strict=False):
        f.face(GREEN, (a, v0, za), (b, v0, zb), (b, v1, zb), (a, v1, za))
        f.face(PAVED, (a, v0, fa), (b, v0, fb), (b, v1, fb), (a, v1, fa))
        for v, k in ((v0, -1), (v1, 1)):
            for z0, z1, w0, w1, mat in ((47.0, fa + 1.0, 47.0, fb + 1.0, WALL),
                                        (fa + 1.0, za - 0.3, fb + 1.0, zb - 0.3, GLASS),
                                        (za - 0.3, za, zb - 0.3, zb, GREEN)):  # fmt: skip
                q = [(a, v, z0), (b, v, w0), (b, v, w1), (a, v, z1)]
                f.face(mat, *(q if k < 0 else q[::-1]))
    f.face(WALL, (s0, v1, 47.0), (s0, v0, 47.0), (s0, v0, 55.6), (s0, v1, 55.6))
    a, b, z0, z1 = 40.0, 55.0, 57.0, 52.0
    n = 32
    for i in range(n):
        s, z = a + (b - a) * i / n, z0 - (z0 - z1) * i / n
        f.box((s, s + (b - a) / n), (-10.3, -8.9), (z - 1.2, z), WALL)
    f.box((22.0, a), (-10.3, -8.9), (56.0, z0), WALL, True)
    f.fence((22.0, -8.95), (a, -8.95), lambda s, v: z0, BLACK)
    f.fence((a, -8.95), (b, -8.95), lambda s, v: z0 - (z0 - z1) * (s - a) / (b - a), BLACK)


def lamp(f, s, v, way, z):
    f.box((s - 0.07, s + 0.07), (v - 0.07, v + 0.07), (z, z + 4.2), BLACK)
    c = v + 0.8 * way
    f.bar((s, v, z + 4.0), (s, c, z + 4.0), 0.03, BLACK)
    f.box((s - 0.16, s + 0.16), (c - 0.16, c + 0.16), (z + 3.5, z + 3.9),
          ("glass", "lamp_globe", "#f3eedf"), True)  # fmt: skip
    f.box((s - 0.22, s + 0.22), (c - 0.22, c + 0.22), (z + 3.9, z + 4.0), BLACK, True)
