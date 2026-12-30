"""Glen Ridge station: two platforms in a cutting, the arched bridge of Ridgewood Avenue over them,
and the station house at the height of the street. Plan, heights and every roof slope are from the
2023 scan; walls, stones, windows, posts, brackets and colours were seen in the street in October
2026 (toward Darwin Place in September 2025) and are on photographs on Wikimedia Commons and of the
nomination of 1978-79. UNVERIFIED: the walls behind the house, the flights under the stair roofs,
the hut south of the bridge."""

import math

import forms
import letters
import looks
from cuttings import deck_heights
from frame import Frame, between
from openings import Face, arch, pane, plate, slope
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from streetlines import cut

# s runs south-east along the tracks, v to the left of that (north-east)
_K = math.hypot(0.605, 0.796)
ORIGIN, TURN = (-590.0, 415.0), (0.605 / _K, -0.796 / _K)
OWN = {"s-590_430", "s-569_410", "s-574_375"}  # the scan's roofs of stairs, ramps and platforms
MIDDLE = [(-300, -1.9), (0, -1.9), (35, -3.0), (300, -3.2)]  # between the two tracks
BACK = -10.4
WEST, EAST = (-52.0, 60.0), (-48.0, 60.0)
RISE = 0.45  # the platform over the bed
STREET = 58.45
# the house, the street and its bridge stand askew to the tracks: s to the street, v to the tracks,
# from the middle of the house's ridge
HOUSE, ASKEW = (-14.74, -19.88), math.radians(11.46)
SPRING, CROWN = (
    54.5,
    56.95,
)  # the bridge's arch over the platforms' floor, v from ARCH[0] to ARCH[1]
ARCH = (BACK, 5.5)
FLIGHT = (12.8, 15.05, 2.85, 6.6)  # the west stair's upper flight, down to the tracks
LOWER = (6.6, 9.0)  # its lower flight, v, down along the house's side from s 12.8

BRICK = looks.material("brick", "#9a5b45")
PINK = looks.material("fieldstone", "#a58f80")
RUBBLE = looks.material("fieldstone", "#8b8378")
STONE = looks.material("brownstone", "#8c6a5d")
COPING = looks.material("brownstone", "#a07c70")
SMOOTH = looks.paint("#a98f84")  # one dressed block
SHINGLES = looks.material("shingles", "#80504a")
BOARDS = looks.material("boards", "#6f3f3b")
SLATE = ("shingle", "roof_5d6166", "#5d6166")
GREEN_DOOR = looks.paint("#6c7056")
OLIVE = looks.paint("#8f8a6c")
DARK = looks.paint("#4b4a3c")
CREAM = looks.paint("#d8d4c2")
TIN = ("metal", "glenridge_tin", "#a4a9a6")
POST = ("concrete", "glenridge_post", "#b9b4a4")
GREEN = ("metal", "glenridge_green", "#4a6a5c")
WALL = ("concrete", "glenridge_wall", "#a09a8d")
PAVED = ("concrete", "platform_concrete", "#aaa69c")
PAVER = ("concrete", "forecourt_paver", "#8f8d89")
PALE = ("concrete", "forecourt_square", "#d2d1cb")
DIAMOND = looks.paint("#6b2a28")
YELLOW = ("", "platform_edge", "#d2a92c")
RUST = ("metal", "station_gantry", "#6d3f38")
BLACK = ("metal", "station_fence", "#232527")
MESH = {False: RUST, True: ("metal", "station_mesh", "#3b3a30")}
NAVY = ("metal", "glenridge_sign", "#1d2733")
GOLD = ("metal", "glenridge_gold", "#d9b45a")
GLASS = ("glass", "window", "#2b3640")
MATS = {"wall": BRICK, "stone": RUBBLE, "trim": OLIVE, "frame": DARK, "glass": GLASS,
        "shingles": SHINGLES, "green": GREEN_DOOR, "pink": PINK,
        "bridge": STONE, "coping": COPING, "smooth": SMOOTH, "diamond": DIAMOND,
        "navy": NAVY, "gold": GOLD,
        "door": DARK, "boards": BOARDS, "cream": CREAM, "concrete": WALL}  # fmt: skip


def frame(m=None):
    return Frame(m, ORIGIN, TURN)


def askew(m=None):
    """The frame of the house and of the street."""
    f, c, s = frame(), math.cos(ASKEW), math.sin(ASKEW)
    (ax, ay), (bx, by) = f.a, f.b
    return Frame(m, f.xy(*HOUSE), (ax * c + bx * s, ay * c + by * s))


def side(v, east=False):
    """Where along the tracks the bridge begins and ends."""
    return 19.3 - 0.2 * v if east else -2.85 - 0.2 * v


def street():
    """The bridge in the tracks' frame."""
    return Polygon([(side(-40), -40), (side(-40, True), -40), (side(40, True), 40), (side(40), 40)])


def turned(rect):
    """A rectangle of the house's frame (s, s, v, v) in the tracks' frame."""
    f, h = frame(), askew()
    s0, s1, v0, v1 = rect
    ring = [(s0, v0), (s1, v0), (s1, v1), (s0, v1)]
    return Polygon([f.back(*h.xy(*q)) for q in ring])


def platform(way):
    """The outline of a platform (s, v), 3.5 m from the middle of the tracks to its edge."""
    s0, s1 = WEST if way < 0 else EAST
    at = [s0 + (s1 - s0) * i / 16 for i in range(17)]
    edge = [(s, between(MIDDLE, s) + 3.5 * way) for s in at]
    if way > 0:
        return Polygon([*edge, (s1, 5.5), (s0, 5.5)]).buffer(0)
    # beside the house the cutting is wider, up to the wall under it
    f, h = frame(), askew()
    wall = [f.back(*h.xy(*q)) for q in ((8.6, 6.3), (0.0, 6.3))]
    ring = [*edge, (s1, BACK), (-4.0, BACK), *wall, (-20.0, -14.2), (-30.0, BACK), (s0, BACK)]
    return Polygon(ring).buffer(0)


def well():
    """What the west stair opens in the ground (tracks' frame)."""
    s0, s1, v0, v1 = FLIGHT
    return turned((s0, s1, v0, v1 + 0.1)) | turned((5.5, s1, *LOWER))


def raised():
    """Where a platform is the ground; under the bridge the street is."""
    f, bridge = frame(), street()
    bed = box(WEST[0], -7.0, WEST[1], 5.4)  # and the strip between it and the track
    out = unary_union([q.difference(bridge) for q in (platform(-1), platform(1), bed)] + [well()])
    return unary_union([Polygon([f.xy(*q) for q in g.exterior.coords]).buffer(0)
                        for g in getattr(out, "geoms", [out])])  # fmt: skip


def plaza():
    """The paved square between the house and the street, on under the porches."""
    h = askew()
    ring = [(-12.0, -10.2), (17.0, -10.2), (17.0, 6.2), (-4.0, 6.2), (-4.0, 3.0), (-12.0, 3.0)]
    return Polygon([h.xy(*q) for q in ring])


def mend(d):
    """The plan's walks reach past the edges of the bridge, which the scan has."""
    f = frame()
    for east, k in ((False, -1), (True, 1)):
        ring = [
            (side(v, east) + out * k, v)
            for v, out in ((-10.3, 0), (11.5, 0), (11.5, 3), (-10.3, 3))
        ]
        cut(d, "pave", Polygon([f.xy(*q) for q in ring]))


def plant(p):
    """The bed before the porch: a small tree and low flowers (which: UNVERIFIED)."""
    h, x = askew(), p.props
    c = h.xy(10.6, -5.7)
    p.d["trees"].append([round(c[0], 1), round(c[1], 1), 4.0, 1.2, p.d["kinds"].index("RedMaple")])
    n = 0
    for i in range(9):
        r, w = (0.75, 2 * math.pi * i / 6) if i < 6 else (0.36, 2 * math.pi * (i + 0.5) / 3)
        spot = h.xy(10.6 + r * math.cos(w), -5.7 + r * math.sin(w))
        n += bool(x.put("hydrangea", *spot, 40.0 * i, 0.2, 0.4, always=True))
    return n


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
    if -20 < s < side(v, True) and -40 < v < BACK - 0.05:
        z = STREET
    elif side(v, True) < s < 62 and -24 < v < BACK - 0.05:
        z = max(z, 58.4 - 0.045 * (s - 22))
    elif -30 < s < side(v) - 0.5 and 9.6 < v < 17:
        z = min(z, 47.95)
    away = max(side(v) - 0.4 - s, s - side(v, True) - 0.4, 0.0)
    return max(z, 58.3 - 0.047 * max(0.0, v) - 1.3 * away) if v > -30 else z


def build(m, p):
    f, h = frame(m), askew(m)
    bed = deck_heights(p.d["decks"]["rail"]["z"])
    floor = lambda s, v: bed(*f.xy(s, between(MIDDLE, s))) + RISE  # noqa: E731
    platforms(f, p, floor)
    bridge(f)
    house(h)
    sign(f, h)
    canopy(f, floor, (-50.5, -15.6), (-9.9, -5.9), (56.95, 56.35), -8.9, 1)
    canopy(f, floor, (-15.6, side(-8.0)), (-9.9, -5.9), (56.35, 56.15), -8.9, 1)
    canopy(f, floor, (-21.0, side(4.0)), (1.9, 6.0), (56.35, 56.15), 5.0, -1)
    lean(f, h)
    east(f, floor)
    with m.inferred():
        west(f, h, floor)
        f.box((21.8, 26.8), (BACK, -9.1), (51.0, 55.2), WALL)
    for s0, s1, v in ((side(BACK, True) + 0.4, 58, BACK + 0.3), (20.5, 58, 5.3), (-46, -21.2, 5.3)):
        f.fence((s0, v), (s1, v), floor, BLACK)
    between_tracks(f, floor)
    for s, z in ((-48.9, 60.9), (65.5, 59.9)):
        gantry(f, s, z)
    for s in (-46, -39, -32, -25, 26, 36, 46, 56):
        lamp(f, s, 5.05, -1, floor(s, 0))
    for s in (28, 40, 52):
        lamp(f, s, -9.7, 1, floor(s, 0))


def platforms(f, p, floor):
    for way in (-1, 1):
        shape = platform(way)
        if way < 0:
            shape = shape.difference(turned((9.0, 13.0, 2.0, 9.0)).buffer(-0.01))
        inner = [(s, between(MIDDLE, s) + 4.15 * way) for s in range(90, -91, -10)]
        far = -30 if way < 0 else 30
        line = shape.difference(Polygon([(-90, far), (90, far), *inner]).buffer(0))
        for s0 in range(-60, 75, 7):  # a square of the map takes what lies in it
            cut = box(s0, -30, s0 + 7, 30)
            f.sheet(PAVED, shape.difference(line).intersection(cut), floor)
            f.sheet(YELLOW, line.intersection(cut), floor)
        whole = platform(way) | well() if way < 0 else shape
        ring = list(whole.exterior.coords)
        if not whole.exterior.is_ccw:
            ring.reverse()
        track_ = lambda q, way=way: abs(q[1] - between(MIDDLE, q[0]) - 3.5 * way) < 0.3  # noqa: E731
        for a, b in zip(ring, ring[1:], strict=False):
            n = max(1, math.ceil(math.dist(a, b) / 5))
            at = [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
                  for i in range(n + 1)]  # fmt: skip
            for c, d in zip(at, at[1:], strict=False):
                if math.dist(c, d) < 0.02:
                    continue
                zc, zd = floor(*c), floor(*d)
                foot = [min(z - 0.7, p.z(*f.xy(*q)) - 0.4) for z, q in ((zc, c), (zd, d))]
                if way > 0 or (track_(c) and track_(d)) or c[0] == d[0]:
                    f.face(WALL, (*c, foot[0]), (*d, foot[1]), (*d, zd), (*c, zc))
                    continue
                k = 0.35 / math.dist(c, d)  # the cutting's wall, seen from the platform
                out = [(q[0] + (d[1] - c[1]) * k, q[1] - (d[0] - c[0]) * k) for q in (c, d)]
                tops = [max(z + 0.1, p.z(*f.xy(*(2 * o - i for o, i in zip(q, r, strict=True))))
                            + 0.12) for z, q, r in ((zc, out[0], c), (zd, out[1], d))]  # fmt: skip
                mid = ((c[0] + d[0]) / 2, (c[1] + d[1]) / 2)
                if side(mid[1]) - 0.2 < mid[0] < side(mid[1], True) + 0.2:
                    tops = [57.1, 57.1]
                f.face(WALL, (*d, zd - 0.2), (*c, zc - 0.2), (*c, tops[0]), (*d, tops[1]))
                f.face(WALL, (*out[0], 50), (*out[1], 50), (*out[1], tops[1]), (*out[0], tops[0]))
                f.face(WALL, (*out[0], tops[0]), (*out[1], tops[1]), (*d, tops[1]), (*c, tops[0]))


def bridge(f):
    """The street's bridge: one flat arch of rough brownstone, a parapet with a coping."""
    v0, v1 = ARCH
    mid, half = (v0 + v1) / 2, (v1 - v0) / 2
    rise = lambda v: SPRING + (CROWN - SPRING) * math.sqrt(  # noqa: E731
        max(0.0, 1 - ((v - mid) / half) ** 2)) ** 0.8  # fmt: skip
    vs = [mid - half * math.cos(math.pi * i / 18) for i in range(19)]
    for a, b in zip(vs, vs[1:], strict=False):  # the vault from below
        for i in range(4):
            sa, sb, ta, tb = (side(v) + (side(v, True) - side(v)) * (i + k) / 4
                              for k in (0, 1) for v in (a, b))  # fmt: skip
            f.face(WALL, (sa, a, rise(a)), (sb, b, rise(b)), (tb, b, rise(b)), (ta, a, rise(a)))
    for s in (0, 1):  # the walls below its springing
        v, k = (v0, -1) if s == 0 else (v1, 1)
        q = [(side(v), v, 50.5), (side(v, True), v, 50.5), (side(v, True), v, SPRING),
             (side(v), v, SPRING)]  # fmt: skip
        f.face(WALL, *(q if k > 0 else q[::-1]))
    for far, lo, hi in ((False, -10.9, 6.05), (True, -12.5, 11.5)):
        k = 1 if far else -1
        a, b = (side(hi, far) + 0.1 * k, hi), (side(lo, far) + 0.1 * k, lo)
        a, b = (b, a) if far else (a, b)
        w = Face(f.m, f.xy(*a), f.xy(*b), MATS)
        along = lambda v, a=a, w=w, hi=hi, lo=lo: abs(v - a[1]) * w.len / (hi - lo)  # noqa: E731
        top = [(0, 59.4), (w.len, 59.4)] if far else [(0, 59.2), (w.len, 59.5)]
        hole = [(along(v), rise(v)) for v in vs]
        if hole[0][0] > hole[-1][0]:
            hole.reverse()
        hole = [(hole[0][0], 49), *hole, (hole[-1][0], 49)]
        ring = Polygon(hole).buffer(0.55, join_style="mitre", mitre_limit=1.5)
        face = Polygon([(0, 50), (w.len, 50), *top[::-1]]).difference(Polygon(hole))
        w.sheet(face, "bridge")
        w.raised(ring.difference(Polygon(hole)) & box(-9, SPRING, 99, 58.0), "coping", 0.05)
        w.rim(Polygon(hole), "bridge", -0.3, 0.05)
        w.slab(0, w.len, 58.05, 58.25, 0.1, "coping")
        (x0, z0), (x1, z1) = top
        w.m.poly([w.at(x1, 57.6, -0.45), w.at(x0, 57.6, -0.45), w.at(x0, z0, -0.45),
                  w.at(x1, z1, -0.45)], STONE)  # fmt: skip
        cap = [(x0, z0, 0.08), (x1, z1, 0.08), (x1, z1, -0.53), (x0, z0, -0.53)]
        q = [w.at(s, z + 0.14, o) for s, z, o in cap]
        slope(w.m, q, COPING, 0.16)
        ends = [(side(v, far) - 0.1 * k, v) for v in (5.9, -7.5)]
        mesh(f, *ends, 59.54 if far else 59.45, 1.3, MESH[far])


def mesh(f, a, b, z, tall, mat):
    """A fence of crossed wires between posts and two rails, seen from both sides."""
    f.fence(a, b, lambda s, v: z, mat, tall, 1.8)
    length, high = math.dist(a, b), tall - 0.05
    at = lambda t, h: (*f.xy(*(p + (q - p) * t / length for p, q in zip(a, b, strict=True))), z + h)  # noqa: E731
    step, wide = 0.14, 0.013
    for i in range(int((length + high) / step)):
        for way in (1, -1):
            x = -high + (i + 0.5) * step
            lo, hi = max(x, 0.0), min(x + high, length)
            if hi - lo < 0.05:
                continue
            up = (lo - x, hi - x) if way > 0 else (high - lo + x, high - hi + x)
            q = [at(lo, up[0]), at(hi, up[1]), at(hi, up[1] + wide), at(lo, up[0] + wide)]
            f.m.poly(q, mat)
            f.m.poly(q[::-1], mat)


def plane(h, pts, deep=0.14, edge=OLIVE):
    """A roof plane by its corners (s, v, z), laid the right way up."""
    turn = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1], strict=True))
    slope(
        h.m, [(*h.xy(s, v), z) for s, v, z in (pts if turn > 0 else pts[::-1])], SLATE, deep, edge
    )


def lunette(mid, half, foot, n):
    """Half a round window, its flat side below."""
    turns = (math.pi * i / n for i in range(n + 1))
    return [(mid + half * math.cos(t), foot + half * math.sin(t)) for t in turns]


def roofs(h):
    """The house's roof, every corner from the scan: steep, with flared eaves over the porches, a
    gable that ends in a hip toward the drive, and gables toward the tracks."""
    top, b0, b1 = 66.75, -5.95, 5.95
    # to the street
    plane(h, [(0, b0, top), (2.47, b0, 64.4), (4.4, -7.6, 62.6), (4.4, b1, 62.6), (0, b1, top)])
    plane(h, [(4.4, -10.1, 62.6), (5.3, -10.1, 62.0), (5.3, b1, 62.0), (4.4, b1, 62.6)])
    plane(h, [(5.3, -10.1, 62.0), (6.95, -10.1, 61.35), (6.95, b1, 61.35), (5.3, b1, 62.0)])
    # away from it, over the low rooms behind
    plane(h, [(0, b1, top), (-1.75, b1, 65.05), (-1.75, b0, 65.05), (0, b0, top)])
    plane(h, [(-1.75, b1, 65.05), (-4.3, b1, 62.65), (-4.3, -8.15, 62.65), (-1.75, -8.15, 65.05)])
    plane(h, [(-4.3, 0.6, 62.65), (-9.1, 0.6, 62.5), (-9.1, -7.6, 62.5), (-4.3, -7.6, 62.65)])
    plane(h, [(-9.1, 0.6, 62.5), (-11.7, 0.6, 61.4), (-11.7, -7.6, 61.4), (-9.1, -7.6, 62.5)])
    plane(h, [(-4.3, 0.6, 62.65), (-4.3, b1, 62.65), (-5.6, b1, 61.95), (-5.6, 2.4, 61.95)])
    plane(h, [(-5.6, 2.4, 61.95), (-5.6, b1, 61.95), (-6.6, b1, 61.7), (-6.6, 2.4, 61.7)])
    plane(h, [(-4.3, 0.6, 62.6), (-5.6, 2.4, 61.95), (-11.7, 2.9, 61.4), (-11.7, 0.6, 61.4),
              (-9.1, 0.6, 62.5)])  # fmt: skip
    plane(
        h,
        [(-9.1, -7.5, 62.6), (-11.55, -7.5, 62.6), (-11.55, -5.7, 61.45), (-9.1, -7.3, 62.52)],
        0.06,
    )
    plane(
        h,
        [(-9.1, -7.5, 62.6), (-11.55, -7.5, 62.6), (-11.55, -8.6, 61.78), (-9.1, -7.7, 62.5)],
        0.06,
    )
    # to the drive: the hip under the gable, the flared porch
    plane(h, [(2.47, b0, 64.4), (-1.05, b0, 64.4), (-0.15, -7.6, 62.65), (4.4, -7.6, 62.65)])
    plane(h, [(-1.75, -8.15, 65.05), (-0.15, -8.15, 62.65), (-0.15, -7.6, 62.65), (-1.05, b0, 64.4),
              (-1.75, b0, 65.05)])  # fmt: skip
    plane(h, [(4.4, -7.6, 62.62), (3.8, -8.6, 61.75), (-11.7, -8.6, 61.75), (-9.1, -7.6, 62.5),
              (-0.15, -7.6, 62.62)])  # fmt: skip
    plane(h, [(3.8, -8.6, 61.75), (3.3, -10.1, 61.1), (-11.7, -10.1, 61.1), (-11.7, -8.6, 61.75)])
    plane(h, [(4.4, -7.6, 62.6), (4.4, -10.1, 62.6), (3.3, -10.1, 61.1), (3.8, -8.6, 61.75)], 0.05)
    # the brick gable over the front, the low one to the tracks
    for k in (-1, 1):
        plane(h, [(1.15, 0.6, 65.65), (4.65, 0.6, 65.65), (4.65, 0.6 + 3.3 * k, 62.55),
                  (4.4, 0.6 + 3.3 * k, 62.6)])  # fmt: skip
    plane(h, [(1.0, 5.7, 65.75), (1.0, 6.45, 65.75), (4.4, 6.45, 62.6), (4.4, 5.7, 62.6)])
    plane(h, [(4.4, 5.7, 62.6), (4.4, 6.45, 62.6), (5.3, 6.45, 62.0), (5.3, 5.7, 62.0)])
    plane(h, [(1.0, 5.7, 65.75), (1.0, 6.45, 65.75), (-1.7, 6.45, 63.0), (-1.7, 5.7, 63.0)])
    for a, b in (((0, 0, 0), 0), ((-1.75, -8.0, 0), 1)):  # ridges
        z = top if b == 0 else 65.05
        h.box((a[0] - 0.07, a[0] + 0.07), (b0, b1) if b == 0 else (-8.15, b0), (z - 0.05, z + 0.06),
              GREEN)  # fmt: skip


def house(h):
    roofs(h)
    foot, eave = STREET, 61.12
    face = lambda a, b: Face(h.m, h.xy(*a), h.xy(*b), MATS)  # noqa: E731
    # the front: brick with panels of field stone (photographs of 2008 and 2010)
    x0, x1, front = -8.0, 5.6, 4.0
    w = face((front, x0), (front, x1))
    at = lambda v: v - x0  # noqa: E731
    sash = [pane(at(v), 0.5, foot + 0.85, foot + 2.45) for v in (-5.1, -0.95, 2.0)]
    sash.append(pane(at(4.3), 0.42, foot + 0.85, foot + 2.45))
    door = pane(at(-3.0), 0.55, foot + 0.05, foot + 2.45)
    w.skin(pane(w.len / 2, w.len / 2, foot - 0.6, 62.5), [*sash, door], depth=0.16)
    holes = unary_union([Polygon(q) for q in (*sash, door)]).buffer(0.1, join_style="mitre")
    for q in sash:
        mid = (q[0][0] + q[1][0]) / 2
        w.bars(q, [[(mid - 1, foot + 1.65), (mid + 1, foot + 1.65)]], 0.07, "frame", 0.16)
        w.slab(mid - 0.6, mid + 0.6, foot + 0.72, foot + 0.85, 0.08, "coping")
    n = at(-3.0)
    w.bars(door, [[(n - 0.3, foot + z), (n + 0.3, foot + z)] for z in (1.1, 1.45, 1.8, 2.15)]
           + [[(n + k, foot + 1.0), (n + k, foot + 2.3)] for k in (-0.15, 0.15)], 0.04, "green",
           0.16, 0.16)  # fmt: skip
    w.flat(n - 0.45, n + 0.45, foot + 0.1, foot + 1.0, "green", -0.1)
    panels = [
        box(at(a), foot, at(b), foot + 2.5)
        for a, b in (
            (-7.3, -5.8),
            (-4.4, -3.75),
            (-2.3, -1.5),
            (-0.4, 0.0),
            (2.7, 3.7),
            (4.85, 5.4),
        )
    ]
    panels += [
        box(at(a), foot, at(b), foot + 0.72)
        for a, b in ((-5.8, -4.4), (-1.5, -0.4), (1.35, 2.7), (3.7, 4.85))
    ]
    base = box(0, foot - 0.3, w.len, foot + 0.35).difference(holes)
    w.raised(base, "pink", 0.06)
    mid, high = at(0.58), foot + 1.5
    block = box(mid - 0.62, high - 0.8, mid + 0.62, high + 0.8)
    lozenge = Polygon([(mid + 0.4 * a, high + 0.55 * b)
                       for a, b in ((-1, 0), (0, -1), (1, 0), (0, 1))])  # fmt: skip
    w.raised(unary_union(panels).difference(holes), "stone", 0.03)
    w.raised(block, "smooth", 0.05)
    w.raised(lozenge, "diamond", 0.065)
    # the gable with half a round window at each side of the chimney
    g = face((4.4, -2.5), (4.4, 3.7))
    half = lunette(3.1, 1.42, 62.95, 14)
    g.skin([(0, 62.4), (6.2, 62.4), (6.2, 62.65), (3.1, 65.55), (0, 62.65)], [half], depth=0.14)
    lines = [[(3.1 + r * math.cos(t), 62.95 + r * math.sin(t)) for t in
              (math.pi * i / 14 for i in range(15))] for r in (1.12,)]  # fmt: skip
    lines += [[(3.1 + r * math.cos(t), 62.95 + r * math.sin(t)) for r in (1.12, 1.42)]
              for t in (math.pi * i / 12 for i in range(1, 12))]  # fmt: skip
    # leaded: small panes along the sill too, one large clear pane in the middle
    lines.append([(1.7, 63.23), (4.5, 63.23)])
    lines += [[(3.1 + 0.28 * i, 62.95), (3.1 + 0.28 * i, 63.23)] for i in range(-4, 5)]
    g.bars(half, lines, 0.035, "cream", 0.14, 0.07)
    ring = Polygon(half).buffer(0.24).difference(Polygon(half)) & box(0, 62.95, 9, 66)
    g.raised(ring, "wall", 0.04)
    for a, b, c in (
        (0.95, 63.05, 0.34),
        (5.25, 63.05, 0.34),
        (2.5, 64.75, 0.22),
        (3.7, 64.75, 0.22),
    ):
        g.raised(box(a - c, b - c * 0.6, a + c, b + c * 0.6), "stone", 0.05)
    g.slab(1.5, 4.7, 62.8, 62.95, 0.1, "frame")
    for k in (-1, 1):  # its boards
        a, b = (3.1, 65.72), (3.1 + 3.35 * k, 62.55)
        q = [a, (3.1, 65.42), (b[0] - 0.32 * k, b[1]), b]
        shape = Polygon(q)
        g.raised(shape, "trim", 0.27, 0.2)
    h.box((4.3, 5.1), (0.08, 1.12), (61.6, 67.75), BRICK)  # the chimney
    for z, k in ((62.35, 0.05), (67.3, 0.06), (67.5, 0.11)):
        h.box((4.3 - k, 5.1 + k), (0.08 - k, 1.12 + k), (z, z + (0.14 if k < 0.1 else 0.28)),
              BRICK, True)  # fmt: skip
    h.box((4.55, 4.85), (0.45, 0.75), (67.7, 68.05), ("metal", "glenridge_pot", "#a9adaf"))
    porch(h, foot, eave)
    tracks_side(h, face, foot)
    other_sides(h, face, foot, x0)


def porch(h, foot, eave):
    """Round posts of olive wood under a beam, along the street and round to the drive."""
    row = [(6.35, v) for v in (-9.45, -6.9, -4.0, -1.6, 1.0, 3.5, 5.75)]
    drive = [(s, -9.45) for s in (3.7, 1.1, -1.5, -4.1, -6.7, -9.3, -11.2)]
    for q in row + drive:
        c = h.xy(*q)
        with h.m.inferred(lambda _, q=q: q[1] == -9.45 and q[0] < 3):
            h.box((q[0] - 0.17, q[0] + 0.17), (q[1] - 0.17, q[1] + 0.17), (foot - 0.1, foot + 0.2),
                  POST)  # fmt: skip
            prof = [
                (0.13, foot + 0.2),
                (0.115, eave - 0.45),
                (0.17, eave - 0.36),
                (0.17, eave - 0.26),
            ]
            forms.turned(h.m, c, prof, OLIVE, 10)
    h.box((6.24, 6.46), (-9.56, 5.95), (eave - 0.28, eave), OLIVE, True)
    h.box((-11.5, 6.24), (-9.56, -9.34), (eave - 0.28, eave), OLIVE, True)
    for a in ([(3.9, -10.0), (6.85, -10.0), (6.85, 5.9), (3.9, 5.9)],
              [(-11.6, -10.0), (3.9, -10.0), (3.9, -7.9), (-11.6, -7.9)]):  # fmt: skip
        h.face(OLIVE, *((*q, eave + 0.02) for q in a[::-1]))
    forms.turned(h.m, h.xy(4.4, -10.12), [(0.03, 62.6), (0.1, 62.75), (0.1, 62.85), (0.0, 62.95)],
                 OLIVE, 8)  # fmt: skip
    # the end of the front porch's roof over the drive and at the tracks
    for v, k in ((-10.02, -1), (5.9, 1)):
        q = [(3.3 if k < 0 else 4.0, v, eave), (6.9, v, eave), (6.9, v, 61.25), (5.3, v, 61.9),
             (4.4, v, 62.5)]  # fmt: skip
        h.face(SHINGLES, *(q if k < 0 else q[::-1]))


def tracks_side(h, face, foot):
    """Two shingled gables, a group of windows and a pier of field stone, over the cutting's wall
    (a photograph from the platform)."""
    w = face((4.0, 5.6), (-4.4, 5.6))
    at = lambda s: 4.0 - s  # noqa: E731
    four = [pane(at(s), 0.26, 59.35, 61.45) for s in (0.05, -0.55, -1.15, -1.75)]
    two = [pane(at(s), 0.26, 59.35, 61.45) for s in (-2.75, -3.35)]
    fan = lunette(at(-0.35), 0.36, 64.75, 8)
    w.skin([(0, 51.4), (8.4, 51.4), (8.4, 62.4), (4.0, 66.6), (0, 62.8)], [*four, *two, fan],
           "shingles", 0.14)  # fmt: skip
    for q in (*four, *two):
        mid = (q[0][0] + q[1][0]) / 2
        w.bars(q, [[(mid - 1, 60.75), (mid + 1, 60.75)]], 0.06, "cream", 0.14, 0.06)
    w.bars(fan, [], 0.05, "cream", 0.14, 0.07)
    for a, b in ((-2.1, 0.4), (-3.7, -2.4)):
        w.slab(at(b), at(a), 59.13, 59.33, 0.1, "cream")
        w.slab(at(b), at(a), 61.47, 61.62, 0.08, "cream")
    w.raised(box(0, 51.4, at(0.45), 61.9), "stone", 0.06)
    w.slab(0, w.len, 58.2, 58.4, 0.12, "coping")
    # the low gable in front of it, on flared shingles
    g = face((4.0, 6.15), (-1.5, 6.15))
    round_ = lunette(3.0, 0.72, 62.75, 12)
    g.skin(
        [(0, 62.0), (5.5, 62.0), (5.5, 63.1), (3.0, 65.65), (0, 62.9)], [round_], "shingles", 0.12
    )
    g.bars(round_, [[(3.0, 62.7), (3.0, 63.6)], [(2.2, 63.0), (3.8, 63.0)]], 0.05, "cream", 0.12)
    for a, b in ((4.0, -1.5),):
        lo = [(a, 5.6, 61.3), (b, 5.6, 61.3), (b, 6.15, 62.0), (a, 6.15, 62.0)]
        h.face(SHINGLES, *lo)
        h.face(SHINGLES, (b, 5.6, 61.3), (b, 5.6, 63.1), (b, 6.15, 63.1), (b, 6.15, 62.0))
        h.face(SHINGLES, (a, 5.6, 63.0), (a, 5.6, 61.3), (a, 6.15, 62.0), (a, 6.15, 63.0))
    for k, s in ((-1, -1.8), (1, 4.4)):
        z = 62.95 if k < 0 else 62.55
        lo = sorted([(at(1.0) - 1.0 + 1.0, 65.8), (at(s), z)])
        shape = LineString(lo).buffer(0.11, cap_style="flat")
        w.raised(shape, "cream", 0.87, 0.75)


def other_sides(h, face, foot, x0):
    """Toward Darwin Place: two gables with half-round windows, a pair of doors under an arch; the
    low wing's end behind; the walls between are guesses."""
    g = face((-2.4, -5.9), (2.4, -5.9))
    fan = lunette(2.4, 0.62, 64.65, 12)
    g.skin([(0, 64.3), (4.8, 64.3), (2.4, 66.65)], [fan], "shingles", 0.1)
    g.bars(fan, [[(2.4, 64), (2.4, 66)], [(1.5, 64.95), (3.3, 64.95)]], 0.04, "cream", 0.1, 0.06)
    # the lower gable: field stone in edges of brick
    g = face((-4.2, -8.05), (-0.1, -8.05))
    fan = lunette(2.3, 0.55, 63.1, 12)
    outline = [(0, 62.4), (4.1, 62.4), (2.45, 64.95)]
    g.skin(outline, [fan], "stone", 0.12)
    g.bars(fan, [[(2.3, 63), (2.3, 64)]], 0.04, "cream", 0.12, 0.06)
    whole = Polygon(outline)
    rim = whole.difference(whole.buffer(-0.3, join_style="mitre"))
    ring = (Polygon(fan).buffer(0.2) & box(0, 63.1, 9, 66)) | rim
    g.raised(ring.difference(Polygon(fan)), "wall", 0.04)
    high = foot + 2.45
    w = face((-10.6, x0), (4.0, x0))  # a + 10.6 along it
    doors = arch(10.9, 0.85, foot + 0.05, foot + 2.6, 12)
    dark, sash = (
        pane(5.6, 0.5, foot + 0.05, high),
        [pane(t, 0.5, foot + 0.9, high) for t in (3, 13.2)],
    )
    w.skin(pane(w.len / 2, w.len / 2, 51.5, 61.7), [doors, dark, *sash], depth=0.18)
    leaf = [box(k, foot + 0.05, k + 0.8, foot + 1.78) for k in (10.07, 10.93)]
    w.sheet(unary_union(leaf) & Polygon(doors), "green", -0.1)
    w.bars(doors, [[(9, foot + 1.8), (12, foot + 1.8)]], 0.1, "green", 0.18, 0.08)
    for k in (10.2, 11.06):
        for z in (0.2, 1.0):
            w.slab(k, k + 0.54, foot + z, foot + z + 0.62, -0.07, "trim", -0.1)
    crown = Polygon(doors).buffer(0.3) & box(0, foot + 1.75, 99, foot + 4)
    w.raised(crown.difference(Polygon(doors)), "wall", 0.05)
    w.flat(5.15, 6.05, foot + 0.1, high - 0.1, "door", -0.12)
    for q in sash:
        mid = (q[0][0] + q[1][0]) / 2
        w.bars(q, [[(mid - 1, foot + 1.7), (mid + 1, foot + 1.7)]], 0.07, "frame", 0.18)
        w.slab(mid - 0.6, mid + 0.6, foot + 0.77, foot + 0.9, 0.08, "coping")
    for k in range(5):  # bars before the window beside the doors
        w.slab(12.78 + 0.2 * k, 12.81 + 0.2 * k, foot + 0.95, high - 0.05, 0.05, "frame")
    with h.m.inferred():
        panels = [box(a, foot, b, foot + 2.5) for a, b in ((0.5, 2.1), (3.9, 4.8), (6.6, 9.4))]
        w.raised(unary_union(panels), "stone", 0.03)
    # the low wing's end: upright boards over brick with one arched window
    b = 61.45
    g = face((-11.35, -5.9), (-11.35, -9.9))
    g.skin([(0, b), (4.0, 61.15), (1.6, 62.55)], [], "boards")
    w = face((-10.6, 1.9), (-10.6, x0))
    bow = arch(8.6, 0.5, foot + 0.9, foot + 2.5, 10)
    w.skin(pane(w.len / 2, w.len / 2, 51.5, 61.6), [bow], depth=0.16)
    w.bars(bow, [[(8, foot + 1.7), (9.2, foot + 1.7)]], 0.07, "frame", 0.16)
    with h.m.inferred():
        for a, b, wins, top in (
            ((-4.4, 1.9), (-10.6, 1.9), (3.0,), 61.5),
            ((-4.4, 5.6), (-4.4, 1.9), (1.8,), 62.4),
        ):
            w = face(a, b)
            holes = [pane(t, 0.5, foot + 0.9, high) for t in wins]
            w.skin(pane(w.len / 2, w.len / 2, 51.5, top), holes, depth=0.16)
            for q in holes:
                mid = (q[0][0] + q[1][0]) / 2
                w.bars(q, [[(mid - 1, foot + 1.7), (mid + 1, foot + 1.7)]], 0.07, "frame", 0.16)
                w.slab(mid - 0.6, mid + 0.6, foot + 0.77, foot + 0.9, 0.08, "coping")
        h.box((-11.6, -10.6), (x0, 2.6), (61.0, 61.15), OLIVE, True)


def sign(f, h):
    """The canopy over the head of the west stair with the station's name, its wall of rough
    brownstone, and the bed before the porch."""
    s0, s1, v0, v1, z = -4.75, -0.2, -18.4, -11.4, 61.6
    f.box((s0, s1), (v0, v1), (z - 0.12, z), TIN, True)
    f.box((s0 + 0.05, s1 - 0.05), (v0 + 0.05, v1 - 0.05), (z - 0.36, z - 0.12), CREAM, True)
    f.box((s0 + 0.5, s1 - 0.5), (v0 + 0.5, v1 - 0.5), (z - 0.5, z - 0.36), CREAM, True)
    for s in (s0 + 0.8, s1 - 0.65):
        for v in (v0 + 1.0, (v0 + v1) / 2, v1 - 0.8):
            c = f.xy(s, v)
            forms.turned(f.m, c, [(0.12, STREET - 0.2), (0.12, 59.0), (0.085, 59.05),
                                  (0.085, z - 0.75), (0.15, z - 0.5)], GREEN, 8)  # fmt: skip
            for k in (-1, 1):  # scrolled brackets
                bow = [(v + k * (0.09 + 0.75 * math.sin(t)), z - 1.25 + 0.73 * (1 - math.cos(t)))
                       for t in (math.pi / 2 * i / 5 for i in range(6))]  # fmt: skip
                for (a, za), (b, zb) in zip(bow, bow[1:], strict=False):
                    f.bar((s, a, za), (s, b, zb), 0.022, GREEN)
    w = Face(f.m, f.xy(s1 - 0.42, -16.0), f.xy(s1 - 0.42, -13.55), MATS)
    board = pane(w.len / 2, w.len / 2, 60.3, 60.98)
    w.raised(Polygon(board).buffer(-0.09).buffer(0.09, join_style="bevel"), "gold", 0.03)
    w.raised(Polygon(board).buffer(-0.12).buffer(0.08, join_style="bevel"), "navy", 0.045)
    letters.write(w, "GLEN RIDGE", 0.23, w.len / 2, 60.5, "gold", 0.055, face="DejaVu Serif")
    back = Face(f.m, w.at(w.len, 0)[:2], w.at(0, 0)[:2], MATS)
    back.raised(Polygon(board), "navy", 0.05)
    letters.write(back, "GLEN RIDGE", 0.23, w.len / 2, 60.5, "gold", 0.06, face="DejaVu Serif")
    for k in (-1, 1):  # iron scrolls over the board
        for c, r in ((0.95, 0.13), (0.55, 0.17), (0.2, 0.12)):
            turn = [(-14.775 + k * (c + r * math.cos(t)), 61.0 + r * math.sin(t))
                    for t in (math.pi * i / 5 for i in range(6))]  # fmt: skip
            for (a, za), (b, zb) in zip(turn, turn[1:], strict=False):
                f.bar((s1 - 0.43, a, za), (s1 - 0.43, b, zb), 0.016, BLACK)
    for v in (-15.6, -13.95):
        f.box((s1 - 0.45, s1 - 0.41), (v - 0.02, v + 0.02), (60.95, z - 0.4), BLACK)
    top = 59.5
    h.box((15.1, 15.55), (0.2, 7.4), (STREET - 0.4, top - 0.18), STONE)
    h.box((15.05, 15.62), (0.2, 7.4), (top - 0.18, top), COPING, True)
    for k in range(3):  # blocks with a rough face, in courses
        v, i = 0.3, 0
        while v < 7.3:
            wide = (0.95, 0.7, 1.2, 0.8, 1.05)[(i * 3 + k * 2) % 5]
            out = (0.03, 0.07, 0.05, 0.02)[(i + k * 3) % 4]
            z0 = STREET - 0.15 + 0.35 * k
            end = min(7.4, v + wide)
            h.box((15.5, 15.55 + out), (v, end - 0.02), (z0, z0 + 0.33),
                  STONE if (i + k) % 3 else COPING)  # fmt: skip
            v, i = end, i + 1
    h.box((14.95, 15.7), (-0.5, 0.25), (STREET - 0.4, top - 0.1), STONE)
    h.box((14.9, 15.75), (-0.55, 0.3), (top - 0.1, top + 0.08), COPING, True)
    forecourt(h)


def forecourt(h):
    """Pale squares between bands of small grey pavers, a round bed with a tree, a low boulder."""
    bed = Point(10.6, -5.7).buffer(1.25, quad_segs=6)
    keep = box(7.1, -9.3, 14.9, 5.6).difference(unary_union([bed, box(12.6, 2.6, 15.6, 9)]))
    bands = [box(7.1 + 1.95 * i, -9.3, 7.4 + 1.95 * i, 5.6) for i in range(5)]
    bands += [box(7.1, -9.3 + 2.1 * i, 14.9, -9.0 + 2.1 * i) for i in range(8)]
    h.sheet(PAVER, unary_union(bands) & keep, lambda s, v: STREET + 0.015)
    h.sheet(PALE, keep.difference(unary_union(bands)), lambda s, v: STREET + 0.015)
    curb = bed.difference(bed.buffer(-0.16))
    h.sheet(WALL, curb, lambda s, v: STREET + 0.16)
    h.sheet(("", "bed_soil", "#5b4a3a"), bed.buffer(-0.16), lambda s, v: STREET + 0.12)
    ring = list(bed.exterior.coords)[::-1]
    for a, b in zip(ring, ring[1:], strict=False):
        h.face(
            WALL, (*a, STREET - 0.1), (*b, STREET - 0.1), (*b, STREET + 0.16), (*a, STREET + 0.16)
        )
    forms.turned(h.m, h.xy(12.3, -3.9), [(0.45, STREET - 0.05), (0.5, STREET + 0.2),
                 (0.34, STREET + 0.45), (0.0, STREET + 0.52)], RUBBLE, 7)  # fmt: skip


def canopy(f, floor, s, v, z, post, way):
    """A platform roof on a row of concrete posts, each with an arm that reaches out to the track on
    a curved bracket; `way`: where the track lies from the posts."""
    n = max(1, round((s[1] - s[0]) / 3.3))
    at = [s[0] + (s[1] - s[0]) * i / n for i in range(n + 1)]
    high = [z[0] + (z[1] - z[0]) * i / n for i in range(n + 1)]
    for a, b, za, zb in zip(at, at[1:], high, high[1:], strict=False):
        up = [(a, v[0], za), (b, v[0], zb), (b, v[1], zb), (a, v[1], za)]
        low = [(x, y, q - 0.3) for x, y, q in up]
        f.face(TIN, *up)
        f.face(CREAM, *low[::-1])
        for i in (0, 2):
            f.face(CREAM, low[i], low[i + 1], up[i + 1], up[i])
        if a == at[0]:
            f.face(CREAM, low[3], low[0], up[0], up[3])
        if b == at[-1]:
            f.face(CREAM, low[1], low[2], up[2], up[1])
        c, zc = (a + b) / 2, (za + zb) / 2 - 0.3
        for k in (post, post + 1.7 * way):  # beams under the roof
            f.bar((a, k, za - 0.4), (b, k, zb - 0.4), 0.1, CREAM)
        f.box((c - 0.19, c + 0.19), (post - 0.23, post + 0.23), (floor(c, post) - 0.1, zc - 0.28),
              POST)  # fmt: skip
        f.box((c - 0.23, c + 0.23), (post - 0.27, post + 0.27), (zc - 0.72, zc - 0.55), POST, True)
        reach, back = 2.35, 0.75
        arm = [(-back, zc - 0.34), (-0.2, zc - 0.5), (0.2, zc - 1.45)]
        arm += [(0.24 + 1.15 * math.sin(t), zc - 1.4 + 0.9 * (1 - math.cos(t)))
                for t in (math.pi / 2 * i / 6 for i in range(1, 7))]  # fmt: skip
        arm += [(reach - 0.15, zc - 0.46), (reach, zc - 0.3), (reach, zc - 0.2), (-back, zc - 0.2)]
        u = (f.b[0] * way, f.b[1] * way)
        plate(f.m, f.xy(c, post), u, arm, 0.13, POST)
        if round((c - s[0]) / 3.3) % 2 == 0:
            q = (c + 1.2, post + 1.25 * way)
            f.box((q[0] - 0.02, q[0] + 0.02), (q[1] - 0.02, q[1] + 0.02), (zc - 0.55, zc + 0.1),
                  BLACK)  # its rod, from the roof
            bell(f, q, zc - 0.5)


def bell(f, q, z):
    """A bell-shaped lamp that hangs at z."""
    c = f.xy(*q)
    forms.turned(f.m, c, [(0.02, z), (0.02, z - 0.28), (0.09, z - 0.32), (0.11, z - 0.5),
                          (0.24, z - 0.68)][::-1], BLACK, 10)  # fmt: skip
    forms.turned(f.m, c, [(0.03, z - 0.86), (0.15, z - 0.8), (0.2, z - 0.68)],
                 ("glass", "lamp_globe", "#f3eedf"), 10)  # fmt: skip


def lamp(f, s, v, way, z):
    """A pole bent over like a crook, its bell over the platform."""
    f.box((s - 0.11, s + 0.11), (v - 0.11, v + 0.11), (z - 0.05, z + 0.5), BLACK)
    f.box((s - 0.045, s + 0.045), (v - 0.045, v + 0.045), (z, z + 3.6), BLACK)
    r = 0.5
    bow = [(v + way * r * (1 - math.cos(t)), z + 3.55 + r * 1.2 * math.sin(t))
           for t in (math.pi * i / 8 for i in range(9))]  # fmt: skip
    for (a, za), (b, zb) in zip(bow, bow[1:], strict=False):
        f.bar((s, a, za), (s, b, zb), 0.03, BLACK)
    bell(f, (s, v + 2 * r * way), z + 3.55)


def between_tracks(f, floor):
    """The black fence of upright bars between the two tracks."""
    rail = lambda s: floor(s, 0) - RISE  # noqa: E731
    f.fence((-54, between(MIDDLE, -54)), (0, between(MIDDLE, 0)), lambda s, v: rail(s), BLACK, 1.25)
    f.fence((0, between(MIDDLE, 0)), (62, between(MIDDLE, 62)), lambda s, v: rail(s), BLACK, 1.25)
    n = 580
    for i in range(n):
        s = -54 + 116 * (i + 0.5) / n
        v = between(MIDDLE, s)
        f.box((s - 0.011, s + 0.011), (v - 0.011, v + 0.011), (rail(s) + 0.12, rail(s) + 1.32),
              BLACK, top=False)  # fmt: skip


def flight(f, along, a, b, side_, za, zb, mat=PAVED):
    """Steps from a (height za) down or up to b along s or v, over the strip `side_`."""
    n = max(2, round(abs(zb - za) / 0.17))
    for i in range(n):
        p, q = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
        z = max(za, zb) - abs(zb - za) * ((i if za > zb else n - 1 - i) + 1) / n
        run = (min(p, q), max(p, q))
        rect = (run, side_) if along == "s" else (side_, run)
        f.box(*rect, (z - 0.45, z), mat, True)


def west(f, h, floor):
    """The west stair: down from the canopy toward the tracks, a landing at the bridge, then down
    beside the platform."""
    s0, s1, v0, v1 = FLIGHT
    land = 56.25
    flight(h, "v", v0, v1, (s0, s1), STREET, land)
    h.box((s0, s1), (v1, LOWER[1]), (land - 0.3, land), PAVED, True)
    foot = floor(-9.0, -9.0)
    flight(h, "s", s0, 6.8, (LOWER[0], LOWER[1]), land, foot)
    slant = lambda s, v: land + (foot - land) * min(1.0, max(0.0, (s0 - s) / (s0 - 6.8)))  # noqa: E731
    for v in (LOWER[0] + 0.08, LOWER[1] - 0.08):
        h.fence((s0, v), (6.8, v), slant, BLACK, 0.95, 1.5)
    h.fence((s0, LOWER[1] - 0.08), (s1, LOWER[1] - 0.08), lambda s, v: land, BLACK)
    for a, b in (((s0 - 0.1, v0), (s0 - 0.1, v1)), ((s0 - 0.1, v1), (7.6, v1 - 0.4))):
        h.fence(a, b, lambda s, v: STREET, BLACK, 1.2, 1.4)


def lean(f, h):
    """The low roof over the west stair, that falls with it (the scan)."""
    v0, v1 = 6.35, 9.0
    line = [(8.1, 56.35), (12.8, 59.1), (15.0, 59.15)]
    for (a, za), (b, zb) in zip(line, line[1:], strict=False):
        plane(h, [(a, v0, za), (b, v0, zb), (b, v1, zb), (a, v1, za)], 0.18, CREAM)
    for s, z, foot in ((12.9, 59.0, 52.2), (10.4, 57.6, 52.2), (14.8, 59.0, 52.2)):
        h.box((s - 0.1, s + 0.1), (v1 - 0.25, v1 - 0.05), (foot, z), POST)


def east(f, floor):
    """The east stair: open sides, posts and a cream roof that climbs with two flights to the
    street."""
    v0, v1 = 6.0, 9.6
    line = [
        (-20.9, 56.35),
        (-16.2, 56.35),
        (-12.5, 58.45),
        (-11.2, 58.5),
        (-6.0, 61.2),
        (-3.4, 61.25),
    ]
    for (a, za), (b, zb) in zip(line, line[1:], strict=False):
        up = [(a, v0, za), (b, v0, zb), (b, v1, zb), (a, v1, za)]
        slope(f.m, [(*f.xy(s, v), z) for s, v, z in up], TIN, 0.28, CREAM)
        n = max(1, round((b - a) / 2.6))
        for i in range(n):
            s = a + (b - a) * (i + 0.5) / n
            z = za + (zb - za) * (i + 0.5) / n - 0.25
            for v in (v0 + 0.2, v1 - 0.2):
                f.box((s - 0.07, s + 0.07), (v - 0.07, v + 0.07), (50.0, z), GREEN)
    f.fence((side(9.6), 9.6), (side(13.5), 13.5), lambda s, v: 57.7, BLACK, 1.2, 1.4)
    low, land, top = floor(-17.0, 0), 55.2, 57.98
    with f.m.inferred():
        f.box((-20.9, -17.2), (5.4, v1), (low - 1.0, low), PAVED)
        flight(f, "s", -17.2, -12.5, (v0 + 0.3, v1 - 0.3), low, land)
        f.box((-12.5, -11.3), (v0 + 0.3, v1 - 0.3), (land - 0.3, land), PAVED, True)
        flight(f, "s", -11.3, -6.5, (v0 + 0.3, v1 - 0.3), land, top)
        f.box((-6.5, side(9.6) + 0.9), (v0 + 0.3, v1 - 0.3), (top - 0.3, top), PAVED, True)
        steps = [(-17.2, low), (-12.5, land), (-11.3, land), (-6.5, top), (-5.4, top)]
        z = lambda s, v: between(steps, s)  # noqa: E731
        for v in (v0 + 0.25, v1 - 0.25):
            for (a, _), (b, _) in zip(steps, steps[1:], strict=False):
                f.fence((a, v), (b, v), z, BLACK, 1.1, 1.3)
        f.fence((-20.8, v1 - 0.25), (-17.2, v1 - 0.25), lambda s, v: low, BLACK, 1.1, 1.8)
        f.fence((-20.8, v0), (-20.8, v1 - 0.25), lambda s, v: low, BLACK, 1.1, 1.8)
        for v, k in ((v0 + 0.3, -1), (v1 - 0.3, 1)):  # walls under the flights
            for (a, za), (b, zb) in zip(steps, steps[1:], strict=False):
                q = [(a, v, 47.0), (b, v, 47.0), (b, v, zb - 0.2), (a, v, za - 0.2)]
                f.face(WALL, *(q if k < 0 else q[::-1]))
        a = -17.2
        f.face(
            WALL, (a, v1 - 0.3, 47.0), (a, v0 + 0.3, 47.0), (a, v0 + 0.3, low), (a, v1 - 0.3, low)
        )


def gantry(f, s, z):
    """A portal of rust-brown steel over both tracks, its insulators and the arms for the wires."""
    lo, hi = -8.3, 5.6
    for v in (lo, hi):
        f.box((s - 0.15, s + 0.15), (v - 0.15, v + 0.15), (z - 10.5, z + 0.9), RUST)
    f.box((s - 0.16, s + 0.16), (lo, hi), (z - 0.4, z), RUST, True)
    for v, k in ((lo, 1), (hi, -1)):
        f.bar((s, v, z - 1.7), (s, v + 1.5 * k, z - 0.4), 0.07, RUST)
    for v in (-4.1, 0.1):
        f.box((s - 0.07, s + 0.07), (v - 0.07, v + 0.07), (z - 1.6, z - 0.4), RUST, True)
        f.bar((s, v - 1.1, z - 1.65), (s, v + 1.1, z - 1.65), 0.03, RUST)
    for v in (-7.2, 2.6):
        for k in (-0.5, 0.5):
            f.box((s - 0.05, s + 0.05), (v + k - 0.05, v + k + 0.05), (z, z + 1.0), BLACK)
        f.bar((s, v - 0.7, z + 0.6), (s, v + 0.7, z + 0.6), 0.05, RUST)
