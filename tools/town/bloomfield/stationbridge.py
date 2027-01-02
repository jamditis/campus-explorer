"""The railway's concrete bridge over Washington Street at the north end of Bloomfield station, the
disused track's deck beside it, and the two open stairs up to the platforms. Lengths, heights and
the places of the piers are from the 2023 scan; the forms are as seen in the street in October 2026.
In the frame of station.py. UNVERIFIED: the columns under the bridge, the height of its sides'
openings, the roof that one stair may have."""

import math

import letters
from frame import Frame
from shapely.geometry import Polygon

ORIGIN, TURN = (-212.0, -425.0), (0.2726, -0.9621)
WALL = ("concrete", "station_concrete", "#8a8276")
DARK = ("concrete", "station_streak", "#6b645b")
PALE = ("concrete", "station_bleached", "#a59e93")
SHADE = ("", "station_pierced", "#24231f")
BED = ("gravel", "track_ballast", "#77716a")
TREAD = ("concrete", "station_tread", "#8d877d")
PLATE = ("metal", "station_plate", "#e0b62c")
INK = ("", "station_ink", "#1c1c1c")

TOP, HEAD = 43.45, 43.62  # the parapet, and where a pier's round head begins
SOFFIT, SIDE = 40.92, 40.45  # over the road, over the walks
DECK = 42.08  # the disused track's
OUT, EDGE = -24.1, -20.0  # that deck's outer face and its side toward the tracks
EAST = {"ends": (-121.5, -82.8), "piers": (-113.5, -109.5, -98.0, -94.0)}
WEST = {"ends": (-119.0, -83.0), "piers": (-110.5, -106.5, -95.0, -90.8)}
LIFT = [(0.0, 36.95), (4.3, 39.75), (6.1, 39.75), (10.3, 42.38)]  # both stairs: way, height
STAIRS = ((-93.0, -6.35, -4.2), (-91.4, -19.6, -16.75))  # where they begin, and their sides


def east(s):
    return -9.2 + 0.0907 * (s + 119.8)  # just outside the tracks' deck, east


def west(s):
    return -15.5 + 0.0972 * (s + 79.8)  # that deck's west edge


def between(table, t):
    for (a, za), (b, zb) in zip(table, table[1:], strict=False):
        if t <= b:
            return za + (zb - za) * max(0.0, t - a) / (b - a)
    return table[-1][1]


def beds():
    """The disused deck, solid at both ends of the bridge, as strips along the tracks."""
    out = []
    for cuts in ((-137, -132, -127, -122, -117, -113.5, -110.8), (-90.6, -86, -82)):
        for a, b in zip(cuts, cuts[1:], strict=False):
            inner = (lambda s: west(s)) if b < -100 else (lambda s: EDGE)
            out.append((a, b, inner(a), inner(b)))
    for a, b in ((-82, -77), (-77, -72), (-72, -67), (-67, -62)):
        out.append((a, b, -16.8, -16.8))
    return out


def raised():
    f = Frame(None, ORIGIN, TURN)
    rings = [[(a, OUT), (b, OUT), (b, vb), (a, va)] for a, b, va, vb in beds()]
    rings += [[(s + 1.2 + 1.8 * (v0 < -9), v0 - 0.4), (s + 10.4, v0 - 0.4),
               (s + 10.4, v1 + 0.3), (s + 1.2 + 1.8 * (v0 < -9), v1 + 0.3)]
              for s, v0, v1 in STAIRS]  # fmt: skip
    return [Polygon([f.xy(*q) for q in r]) for r in rings]


def build(f, p):
    ground = lambda s, v: p.z(*f.xy(s, v))  # noqa: E731
    old_deck(f, ground)
    portal(f, ground, EAST, lambda s: east(s), 1)
    portal(f, ground, WEST, lambda s: OUT, -1)
    skin(f)
    with f.m.inferred():
        for e, w in zip(EAST["piers"][1:3], WEST["piers"][1:3], strict=True):
            for v in (-11.2, -14.6, -21.6):
                s = e + (w - e) * (v + 8.5) / -15.5
                f.box((s - 0.45, s + 0.45), (v - 0.45, v + 0.45),
                      (ground(s, v) - 0.4, SOFFIT), WALL)  # fmt: skip
    for s, v0, v1 in STAIRS:
        stair(f, ground, s, v0, v1)


def old_deck(f, ground):
    def high(s, v):  # at its far ends it comes down to the ground
        t = max((-122.0 - s) / 15.0, (s + 78.0) / 16.0, 0.0)
        t = min(1.0, t)
        return DECK * (1 - t) + (ground(s, v) + 0.02) * t

    for a, b, va, vb in beds():
        q = [(a, OUT), (b, OUT), (b, vb), (a, va)]
        top = [(s, v, high(s, v)) for s, v in q]
        f.face(BED, *top[:3])
        f.face(BED, top[0], top[2], top[3])
        for i in range(4):
            (s0, v0, z0), (s1, v1, z1) = top[i], top[(i + 1) % 4]
            inside = i in (1, 3) and (s0, i) not in ((-110.8, 1), (-90.6, 3))
            if not inside:  # the bed's sides, and its ends under the bridge
                low = [min(ground(s, v), 38.0) - 0.4 for s, v in ((s0, v0), (s1, v1))]
                f.face(WALL, (s0, v0, low[0]), (s1, v1, low[1]), (s1, v1, z1), (s0, v0, z0))
    a, b = -110.8, -90.6  # over the street
    q = [(a, OUT), (b, OUT), (b, EDGE), (a, EDGE)]
    f.face(BED, *((s, v, DECK) for s, v in q))
    f.face(DARK, *((s, v, SOFFIT) for s, v in q[::-1]))
    f.box((a, b), (EDGE - 0.3, EDGE + 0.02), (SOFFIT, DECK + 0.35), WALL, True)


def portal(f, ground, side, line, way):
    """One face of the bridge: its solid ends, three openings between piers, the parapet."""
    s0, s1 = side["ends"]
    a, b, c, d = side["piers"]
    ends = ((s0, line(s0)), (s1, line(s1)))
    w = f.wall(*(ends[::-1] if way > 0 else ends), {"it": WALL, "dark": DARK, "pale": PALE,
               "pierced": SHADE, "plate": PLATE, "ink": INK, "trim": WALL})  # fmt: skip
    at = lambda s: abs(s - (s1 if way > 0 else s0)) / (s1 - s0) * w.len  # noqa: E731
    back = -0.7
    for q0, q1, low in ((s0, a, None), (a, b, SIDE), (b, c, SOFFIT - 0.1), (c, d, SIDE),
                        (d, s1, None)):  # fmt: skip
        t0, t1 = sorted((at(q0), at(q1)))
        if low is None:
            low = min(ground(s, line(s) + way * 0.4) for s in (q0, (q0 + q1) / 2, q1)) - 0.5
        block(w, t0, t1, low, TOP, back, "it")
        n = max(1, round((t1 - t0) / 0.62))
        for i in range(n):  # the row of small pierced shapes
            t = t0 + (t1 - t0) * (i + 0.5) / n
            pts = [(t - 0.17, 42.98), (t, 42.76), (t + 0.17, 42.98), (t, 43.2)]
            w.m.poly([w.at(x, z, 0.012) for x, z in pts], SHADE)
        w.slab(t0, t1, 42.42, 42.6, 0.1, "it")
        w.slab(t0, t1, TOP - 0.12, TOP + 0.04, 0.09, "pale", back - 0.06)
        for i in range(int((t1 - t0) / 1.7)):  # what the rain has left
            t = t0 + 0.6 + 1.7 * i + 0.5 * math.sin(i * 2.7 + q0)
            deep = 0.5 + 0.9 * abs(math.sin(i * 1.9 + q0))
            foot = max(low + 0.05, 42.42 - deep)
            w.flat(t, t + 0.08 + 0.12 * abs(math.sin(i * 3.3)), foot, 42.42,
                   "pale" if i % 3 else "dark", 0.008)  # fmt: skip
    for s in (s0, a, b, c, d, s1):
        t = min(max(at(s), 0.5), w.len - 0.5)
        low = ground(s, line(s) + way * 0.4) - 0.5
        block(w, t - 0.5, t + 0.5, low, HEAD, back - 0.12, "it", 0.22)
        head(w, t, 0.5, back - 0.12, 0.22)
    t = at((b + c) / 2)
    w.slab(t - 1.15, t + 1.15, 41.35, 41.85, 0.05, "plate")
    letters.write(w, "13 FT 3 IN", 0.3, t, 41.45, "ink", 0.056)


def block(w, t0, t1, z0, z1, back, mat, out=0.0):
    """A closed box in a wall's frame."""
    w.slab(t0, t1, z0, z1, out, mat, back)
    w.m.poly([w.at(t1, z0, back), w.at(t0, z0, back), w.at(t0, z1, back), w.at(t1, z1, back)],
             w.mats[mat])  # fmt: skip


def head(w, t, half, back, out):
    """A pier's rounded head."""
    n = 6
    arc = [(t + half * math.cos(math.pi * k / n), HEAD + 0.3 * math.sin(math.pi * k / n))
           for k in range(n + 1)]  # fmt: skip
    w.m.poly([w.at(x, z, out) for x, z in arc], WALL)
    w.m.poly([w.at(x, z, back) for x, z in arc[::-1]], WALL)
    for (a, za), (b, zb) in zip(arc, arc[1:], strict=False):
        w.m.poly([w.at(a, za, out), w.at(a, za, back), w.at(b, zb, back), w.at(b, zb, out)], PALE)


def skin(f):
    """Concrete before the tracks' own bridge, which the disused deck half hides."""
    a, b = -111.2, -84.0
    w = f.wall((a, west(a) - 0.12), (b, west(b) - 0.12), {"it": WALL})
    w.slab(0, w.len, SOFFIT - 0.02, TOP, 0.0, "it", -0.7)
    w.m.poly([w.at(w.len, 42.4, -0.7), w.at(0, 42.4, -0.7), w.at(0, TOP, -0.7),
              w.at(w.len, TOP, -0.7)], WALL)  # fmt: skip


def stair(f, ground, s, v0, v1):
    """Two flights with a landing between solid sides."""
    for (a, za), (b, zb) in ((LIFT[0], LIFT[1]), (LIFT[2], LIFT[3])):
        n = 16
        for k in range(n):
            t0, t1 = (s + a + (b - a) * j / n for j in (k, k + 1))
            z0, z1 = (za + (zb - za) * j / n for j in (k, k + 1))
            v = v1 if v0 > -9 or t0 < -83.4 else -16.55  # past the wall, as far as the platform
            f.face(TREAD, (t0, v, z0), (t0, v0, z0), (t0, v0, z1), (t0, v, z1))
            f.face(TREAD, (t0, v0, z1), (t1, v0, z1), (t1, v, z1), (t0, v, z1))
    a, b, z = s + LIFT[1][0], s + LIFT[2][0], LIFT[1][1]
    f.face(TREAD, (a, v0, z), (b, v0, z), (b, v1, z), (a, v1, z))
    a, b, z = s + LIFT[3][0], s + LIFT[3][0] + 0.8, LIFT[3][1]
    f.face(TREAD, (a, v0, z), (b, v0, z), (b, v, z), (a, v, z))
    f.sheet(TREAD, Polygon([(s - 1.5, v0), (s + 3.2, v0), (s + 3.2, v1), (s - 1.5, v1)]),
            lambda q, v: ground(q, v) + 0.03)  # fmt: skip
    cuts = [q for q, _ in LIFT]
    if v0 > -9:  # the outer side climbs with the steps; the inner one is the bridge's own wall
        for a, b in zip(cuts, cuts[1:], strict=False):
            za, zb = (between(LIFT, q) + 1.05 for q in (a, b))
            sloped(f, s + a, s + b, v1, v1 + 0.3, za, zb, ground)
    else:
        f.box((s, -80.9), (EDGE, v0 + 0.02), (36.4, TOP), WALL)
        f.box((s, -83.4), (v1 - 0.02, west(s) + 0.1), (36.4, TOP), WALL)
    if v0 > -9:
        f.box((s + 1, -82.6), (-7.0, v0 + 0.02), (36.4, 42.7), WALL)


def sloped(f, s0, s1, v0, v1, z0, z1, ground):
    low = [min(ground(s0, v1), ground(s1, v1)) - 0.4] * 2
    f.face(WALL, (s1, v1, low[1]), (s0, v1, low[0]), (s0, v1, z0), (s1, v1, z1))
    f.face(WALL, (s0, v0, low[0]), (s1, v0, low[1]), (s1, v0, z1), (s0, v0, z0))
    f.face(PALE, (s0, v0, z0), (s1, v0, z1), (s1, v1, z1), (s0, v1, z0))
    f.face(WALL, (s0, v1, low[0]), (s0, v0, low[0]), (s0, v0, z0), (s0, v1, z0))
    f.face(WALL, (s1, v0, low[1]), (s1, v1, low[1]), (s1, v1, z1), (s1, v0, z1))
