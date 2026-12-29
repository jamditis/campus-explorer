"""Bloomfield station: raised tracks, a concrete base with a deck, the gabled block with its round
arches, two platform roofs and the shelter across the tracks. Every length and height is from the
2023 scan; forms and colours are from photographs and the state's survey of the station. UNVERIFIED:
what stands on the platforms, and the doors and windows of the block."""

import looks
from frame import Frame
from shapely.geometry import Polygon, box

# s runs south along the tracks, v to the street
ORIGIN, TURN = (-212.0, -425.0), (0.2726, -0.9621)  # s: south along the tracks, v: to the street
OWN = {"s-226_-437", "s-208_-424"}
STREET, DECK, FLOOR = 38.2, 42.05, 42.36
WEST = [(-81.9, -14.7), (-81.3, -16.6), (-53.5, -16.9), (0, -16.9), (0, -16.1), (26, -16.1),
        (26, -16.9), (109, -16.3), (108.7, -12.7), (55.7, -10.9), (34.8, -10.6), (8.2, -10.7),
        (-6.8, -11.2), (-40.2, -12.4), (-53.5, -13.0)]  # fmt: skip
EAST = [
    (-82.2, -5.1),
    (-82, -6.5),
    (-26.1, -4.0),
    (-3.4, -3.2),
    (30.7, -3.2),
    (58.1, -3.0),
    (100.6, -4.5),
    (100.6, -0.5),
    (43.6, 1.6),
    (-26.6, 1.6),
    (-29.6, -0.7),
    (-82.5, -3.5),
]
BASE = (-24.0, 29.0, 1.6, 10.0)  # the deck behind the tracks: s, s, v, v
BLOCK = (-2.7, 5.7, -1.9, 9.8)
RIDGE, HIGH = 6.6, 51.7
SHELTER = (1.0, 25.0, -23.2, -16.1)

WALL = ("concrete", "station_concrete", "#a48f75")
TRIM = ("concrete", "station_trim", "#8f7c65")
GREEN = ("rooftile", "roof_3a5f48", "#3a5f48")
WOOD = ("wood", "station_rafters", "#8a6d49")
COPPER = ("metal", "station_copper", "#6fa3a0")
BLACK = ("metal", "station_fence", "#232527")
RUST = ("metal", "station_gantry", "#6d3f38")
PAVED = ("asphalt", "platform_asphalt", "#5a5958")
YELLOW = ("", "platform_edge", "#d2a92c")
GLASS = ("glass", "window", "#2b3640")
MATS = looks.mats("concrete", "#a48f75", "#8f7c65", "#8f7c65", "#3b4a40")


def shape(pts):
    f = Frame(None, ORIGIN, TURN)
    return Polygon([f.xy(*q) for q in pts])


def rect(s0, s1, v0, v1):
    return [(s0, v0), (s1, v0), (s1, v1), (s0, v1)]


def holes():
    return shape(rect(*SHELTER))


def raised():
    """Where the station stands on its own walls: no ground is seen there."""
    out = shape(rect(*BASE))
    for q in (WEST, EAST):
        out = out.union(shape(q).buffer(0))
    return out


def level(x, y, z):
    """The ground before the retaining walls, which the plan's coarse net smooths away."""
    s, v = Frame(None, ORIGIN, TURN).back(x, y)
    if -40 < s < 45 and 9.9 < v < 26:
        return min(z, STREET + 0.45 * max(0.0, BASE[0] - 1 - s, s - BASE[1] - 1))
    if -4 < s < 32 and -45 < v < -22.9:
        return min(z, 38.6 + 0.45 * max(0.0, -s, s - 26))
    return z


def build(m, p):
    f = Frame(m, ORIGIN, TURN)
    platforms(f, p)
    base(f)
    block(f)
    for s0, wing in ((5.7, 1), (-2.7, -1)):
        side(f, s0, wing)
    canopy(f, -56.0, 64.0, 25, -16.2, 45.0, -11.1, 46.65)
    canopy(f, -24.5, 28.6, 11, 1.7, 45.05, -3.1, 46.25)
    shelter(f)
    with m.inferred():
        for s in (-70, -28, 40, 92):
            gantry(f, s)


def platforms(f, p):
    for pts, inner in ((WEST, -1), (EAST, 1)):
        poly = Polygon(pts).buffer(0)
        track = Polygon([(s, v) for s, v in pts]).buffer(-0.62, join_style="mitre")
        out = box(-90, -30, 120, -14.6) if inner < 0 else box(-90, -2.4, 120, 10)
        paved = track.union(poly.intersection(out))
        for s0 in range(-90, 120, 15):  # a square of the map takes what lies in it
            cut = box(s0, -30, s0 + 15, 20)
            f.sheet(PAVED, paved.intersection(cut), lambda s, v: FLOOR)
            f.sheet(YELLOW, poly.difference(paved).intersection(cut), lambda s, v: FLOOR)
        ring = list(Polygon(pts).exterior.coords)
        if not Polygon(pts).exterior.is_ccw:
            ring.reverse()
        for a, b in zip(ring, ring[1:], strict=False):
            za, zb = (p.z(*f.xy(*q)) - 0.6 for q in (a, b))
            f.face(TRIM, (*a, min(za, FLOOR - 0.9)), (*b, min(zb, FLOOR - 0.9)), (*b, FLOOR),
                   (*a, FLOOR))  # fmt: skip
    z = lambda s, v: FLOOR  # noqa: E731
    with f.m.inferred():
        for a, b in (((-80, -16.4), (-56, -16.7)), ((64, -16.5), (108, -16.2)),
                     ((-81, -3.7), (-30, -0.9)), ((44, 1.4), (100, -0.7))):  # fmt: skip
            f.fence(a, b, z, BLACK)
            n = round(abs(b[0] - a[0]) / 9)
            for i in range(n):  # lamps along the fence
                t = (i + 0.5) / n
                lamp(f, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def lamp(f, s, v):
    f.box((s - 0.07, s + 0.07), (v - 0.07, v + 0.07), (FLOOR, FLOOR + 4.3), BLACK)
    way = 1 if v < -8 else -1
    f.bar((s, v, FLOOR + 4.1), (s, v + way * 0.8, FLOOR + 4.1), 0.03, BLACK)
    c = v + way * 0.8
    f.box((s - 0.16, s + 0.16), (c - 0.16, c + 0.16), (FLOOR + 3.55, FLOOR + 3.95),
          ("glass", "lamp_globe", "#f3eedf"), True)  # fmt: skip
    f.box((s - 0.22, s + 0.22), (c - 0.22, c + 0.22), (FLOOR + 3.95, FLOOR + 4.08), BLACK, True)


def base(f):
    """Eleven bays between piers, the door in the middle one under a copper canopy."""
    s0, s1, v0, v1 = BASE
    top = DECK + 1.0
    f.sheet(PAVED, box(s0, v0, s1, v1 - 0.3), lambda s, v: DECK)
    for a, b in (((s1, v1), (s0, v1)), ((s0, v1), (s0, v1 - 5)), ((s1, v1 - 5), (s1, v1))):
        w = f.wall(a, b, MATS)
        w.flat(0, w.len, STREET - 0.6, top, "wall")
        inner = f.wall(b, a, MATS)
        inner.flat(0, w.len, DECK, top, "wall", -0.3)
        w.slab(0, w.len, top - 0.02, top + 0.14, 0.1, "trim", back=-0.36)
        w.slab(0, w.len, STREET + 2.55, STREET + 2.75, 0.07, "trim")
    front = f.wall((s1, v1), (s0, v1), MATS)
    bay = front.len / 11
    for i in range(12):
        c = min(max(i * bay, 0.35), front.len - 0.35)
        front.slab(c - 0.35, c + 0.35, STREET - 0.6, top + 0.2, 0.26, "trim")
    with f.m.inferred():
        mid = front.len / 2 - 1.0
        for c in (mid - 3.4, mid - 5.6, mid + 3.4):
            front.slab(c - 0.55, c + 0.55, STREET + 0.9, STREET + 2.4, 0.05, "frame")
            front.flat(c - 0.45, c + 0.45, STREET + 1.0, STREET + 2.3, "glass", 0.07)
        front.slab(mid - 1.1, mid + 1.1, STREET + 0.45, STREET + 2.75, 0.06, "frame")
        for k in (-1.0, 0.05):
            front.flat(mid + k, mid + k + 0.95, STREET + 0.5, STREET + 2.65, "glass", 0.08)
        for i in range(3):
            front.slab(mid - 2.6, mid + 2.6, STREET - 0.3, STREET + 0.45 - 0.15 * i, 1.5 + 0.35 * i,
                       "trim")  # fmt: skip
        s, z = s1 - mid, STREET + 3.0
        f.box((s - 3, s + 3), (v1, v1 + 2.6), (z, z + 0.32), COPPER, True)
        for e in (-2.8, 2.8):
            f.bar((s + e, v1 + 0.05, z + 1.9), (s + e, v1 + 2.4, z + 0.32), 0.03, BLACK)


def block(f):
    """The gabled block: a hall at the tracks and, toward the street, a way for carriages through
    round arches in both gables and in the side."""
    s0, s1, v0, v1 = BLOCK
    way, low, far = 4.3, 47.0, 48.4  # where the hall ends; the eaves at the tracks and the street
    gable = [(0.0, low + 0.35), (RIDGE - v0, HIGH + 0.45), (v1 - v0, far + 0.35)]
    mid, half = (way + v1) / 2 - v0, 2.05
    f.pierced((s1, v0), (s1, v1), DECK - 0.1, gable, (mid, half, DECK + 3.0), 0.45, WALL)
    turned = [(v1 - v0 - t, z) for t, z in reversed(gable)]
    f.pierced((s0, v1), (s0, v0), DECK - 0.1, turned, (v1 - v0 - mid, half, DECK + 3.0), 0.45, WALL)
    side = [(0.0, far), (s1 - s0, far)]
    f.pierced((s1, v1), (s0, v1), DECK - 0.1, side, ((s1 - s0) / 2, 2.7, DECK + 2.7), 0.45, WALL)
    for s, k in ((s1, 1), (s0, -1)):  # the copings on the gables
        for (a, za), (b, zb) in zip(gable, gable[1:], strict=False):
            pts = [(s + 0.1 * k, v0 + a, za), (s + 0.1 * k, v0 + b, zb), (s - 0.55 * k, v0 + b, zb),
                   (s - 0.55 * k, v0 + a, za)]  # fmt: skip
            up = [(x, y, z + 0.14) for x, y, z in pts]
            f.face(GREEN, *(up if k > 0 else up[::-1]))
            for i in (0, 2):
                q = [pts[i], pts[i + 1], up[i + 1], up[i]]
                f.face(GREEN, *(q if k > 0 else q[::-1]))
    e, g = s0 + 0.4, s1 - 0.4
    f.face(
        GREEN,
        (e, v0 - 0.4, low - 0.2),
        (g, v0 - 0.4, low - 0.2),
        (g, RIDGE, HIGH),
        (e, RIDGE, HIGH),
    )
    f.face(
        GREEN,
        (g, v1 + 0.3, far - 0.2),
        (e, v1 + 0.3, far - 0.2),
        (e, RIDGE, HIGH),
        (g, RIDGE, HIGH),
    )
    f.face(WOOD, (e, way, far - 0.5), (e, v1, far - 0.5), (g, v1, far - 0.5), (g, way, far - 0.5))
    w = f.wall((s0, v0), (s1, v0), MATS)  # to the tracks
    w.flat(0, w.len, DECK - 0.1, low, "wall")
    d = f.wall((g, way), (e, way), MATS)  # to the way through
    d.flat(0, d.len, DECK - 0.1, far - 0.5, "wall")
    with f.m.inferred():
        for wall, spans in ((w, ((0.9, 2.1), (3.2, 5.2), (6.3, 7.5))), (d, ((2.7, 4.9),))):
            for a, b in spans:
                tall = 2.5 if b - a > 1.5 else 2.3
                wall.slab(a - 0.12, b + 0.12, DECK, DECK + tall + 0.12, 0.05, "frame")
                wall.flat(a, b, DECK + (0.08 if b - a > 1.5 else 0.9), DECK + tall, "glass", 0.07)


def side(f, s, way):
    """A wing: a low gabled room, its gable end with a coping, away from the block."""
    e = s + way * 4.8
    v0, v1, ridge, low, high = -1.0, 4.8, 1.8, 46.5, 47.9
    end = [(v0, low), (ridge, high), (v1, low)]
    pts = [(e, v0, DECK - 0.1), (e, v1, DECK - 0.1), (e, v1, low), (e, ridge, high), (e, v0, low)]
    f.face(WALL, *(pts if way > 0 else pts[::-1]))
    for (a, za), (b, zb) in zip(end, end[1:], strict=False):  # roof, and the coping over it
        for x0, x1, lift in ((s, e, 0.0), (e - way * 0.45, e + way * 0.12, 0.42)):
            q = [(x1, a, za + lift), (x1, b, zb + lift), (x0, b, zb + lift), (x0, a, za + lift)]
            f.face(GREEN, *(q if way > 0 else q[::-1]))
            if lift:
                for x, turn in ((x1, way), (x0, -way)):
                    q = [(x, a, za - 0.1), (x, b, zb - 0.1), (x, b, zb + lift), (x, a, za + lift)]
                    f.face(WALL, *(q if turn > 0 else q[::-1]))
    lo, hi = min(s, e), max(s, e)
    walls = (f.wall((lo, v0), (hi, v0), MATS), f.wall((hi, v1), (lo, v1), MATS))
    for w in walls:
        w.flat(0, w.len, DECK - 0.1, low, "wall")
        w.slab(0, w.len, low - 0.18, low + 0.02, 0.35, "sign")
    with f.m.inferred():
        for w in walls:
            for c in (1.4, 3.4):
                w.slab(c - 0.6, c + 0.6, DECK + 0.9, DECK + 2.9, 0.05, "frame")
                w.flat(c - 0.5, c + 0.5, DECK + 1.0, DECK + 2.8, "glass", 0.07)


def canopy(f, s0, s1, bays, v0, z0, v1, z1):
    """Half a butterfly: a roof that rises toward the track on rafters, on piers with a balustrade
    between them at its back."""
    k = 1 if v1 > v0 else -1  # the way to the track
    at = lambda v: z0 + (z1 - z0) * (v - v0) / (v1 - v0)  # noqa: E731
    step = (s1 - s0) / bays
    pier = v0 + k * 0.95
    for i in range(bays):  # in bays, so that each square of the map has its own
        a, b = s0 + i * step, s0 + (i + 1) * step
        top = [(a, v0, z0), (b, v0, z0), (b, v1, z1), (a, v1, z1)]
        low = [(x, y, z - 0.22) for x, y, z in top]
        f.face(GREEN, *(top if k > 0 else top[::-1]))
        f.face(WOOD, *(low[::-1] if k > 0 else low))
        for j, turn in ((0, 1), (2, 1)):
            q = [low[j], low[j + 1], top[j + 1], top[j]]
            f.face(GREEN, *(q if k * turn > 0 else q[::-1]))
        if not (BLOCK[0] - 5 < (a + b) / 2 < BLOCK[1] + 5 and v0 > 0):
            f.box((a, b), (pier - 0.12, pier + 0.12), (FLOOR - 0.35, FLOOR + 1.0), WALL)
    for i in range(bays + 1):
        s = min(max(s0 + i * step, s0 + 0.2), s1 - 0.2)
        if i in (0, bays):
            e = s0 if i == 0 else s1
            q = [(e, v0, z0 - 0.22), (e, v1, z1 - 0.22), (e, v1, z1), (e, v0, z0)]
            f.face(GREEN, *(q if (i > 0) == (k > 0) else q[::-1]))
        f.box((s - 0.2, s + 0.2), (pier - 0.28, pier + 0.28), (FLOOR - 0.35, at(pier) - 0.2), WALL)
        f.bar((s, v0 + k * 0.1, at(v0) - 0.32), (s, v1 - k * 0.1, at(v1) - 0.32), 0.1, WOOD)
        f.bar((s, pier, at(pier) - 1.1), (s, pier + k * 1.9, at(pier + k * 1.9) - 0.4), 0.08, WOOD)


def shelter(f):
    """Across the tracks: a long gabled house of two levels, the lower one open to the west."""
    s0, s1, v0, v1 = SHELTER
    ridge, high, low, foot = -19.4, 48.45, 46.85, 37.9
    end = [(v0, low), (ridge, high), (v1, low)]
    for s, k in ((s1, 1), (s0, -1)):
        q = [(s, v0, foot), (s, v1, foot), (s, v1, low), (s, ridge, high), (s, v0, low)]
        f.face(WALL, *(q if k > 0 else q[::-1]))
        for (a, za), (b, zb) in zip(end, end[1:], strict=False):
            q = [(s + 0.15 * k, a, za), (s + 0.15 * k, b, zb), (s - 0.4 * k, b, zb),
                 (s - 0.4 * k, a, za)]  # fmt: skip
            up = [(x, y, z + 0.3) for x, y, z in q]
            f.face(GREEN, *(up if k > 0 else up[::-1]))
            for i in (0, 2):
                e = [q[i], q[i + 1], up[i + 1], up[i]]
                f.face(WALL, *(e if k > 0 else e[::-1]))
    f.face(GREEN, (s0, v0 - 0.3, low - 0.15), (s1, v0 - 0.3, low - 0.15), (s1, ridge, high),
           (s0, ridge, high))  # fmt: skip
    f.face(GREEN, (s1, v1, low), (s0, v1, low), (s0, ridge, high), (s1, ridge, high))
    west, east = f.wall((s0, v0), (s1, v0), MATS), f.wall((s1, v1), (s0, v1), MATS)
    west.flat(0, west.len, foot, low, "wall")
    west.slab(0, west.len, 42.1, 42.3, 0.08, "trim")
    east.flat(0, east.len, FLOOR - 0.5, low, "wall")
    with f.m.inferred():
        for i in range(5):
            c = 2.4 + i * 4.8
            for w, z in ((west, 43.3), (west, 39.6), (east, 43.3)):
                w.slab(c - 1.0, c + 1.0, z, z + 1.8, 0.05, "frame")
                for a in (-0.9, 0.04):
                    w.flat(c + a, c + a + 0.86, z + 0.1, z + 1.7, "glass", 0.07)


def gantry(f, s):
    """A steel portal over both tracks for the wires."""
    top = FLOOR + 7.0
    for v in (-16.6, 1.2 if -30 < s < 50 else -1.6):
        f.box((s - 0.15, s + 0.15), (v - 0.15, v + 0.15), (FLOOR - 0.5, top + 0.9), RUST)
    v1 = 1.2 if -30 < s < 50 else -1.6
    n = 12
    at = [-16.6 + (v1 + 16.6) * i / n for i in range(n + 1)]
    for z in (top, top + 0.7):
        f.bar((s, at[0], z), (s, at[-1], z), 0.06, RUST)
    for i, (a, b) in enumerate(zip(at, at[1:], strict=False)):
        f.bar((s, a, top + 0.7 * (i % 2)), (s, b, top + 0.7 * ((i + 1) % 2)), 0.03, RUST)
