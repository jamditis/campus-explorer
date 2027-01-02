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
from cuttings import deck_heights, lowered
from frame import Frame, between
from openings import Face, arch, pane, plate, slope
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union
from streetlines import areas, cut, rings

# s runs south-east along the tracks, v to the left of that (north-east)
_K = math.hypot(0.605, 0.796)
ORIGIN, TURN = (-590.0, 415.0), (0.605 / _K, -0.796 / _K)
OWN = {"s-590_430", "s-569_410", "s-574_375"}  # the scan's roofs of stairs, ramps and platforms
BACK = -10.4
WEST, EAST = (-52.0, 60.0), (-57.0, 60.0)
RISE = 0.45  # the platform over the bed
STEP = 0.17  # the floor before the house over the platform
STREET = 58.45
# the house, the street and its bridge stand askew to the tracks: s to the street, v to the tracks,
# from the middle of the house's ridge
HOUSE, ASKEW = (-14.74, -19.88), math.radians(11.46)
SPRING, CROWN = (
    54.5,
    56.95,
)  # the bridge's arch over the platforms' floor, v from ARCH[0] to ARCH[1]
ARCH = (BACK, 5.5)
WING = 11.4  # v to which the bridge's north wall goes on beside the bank
FLIGHT = (12.8, 15.05, 2.85, 6.6)  # the west stair's upper flight, down to the tracks
LOWER = (6.6, 9.0)  # its lower flight, v, down along the house's side from s 12.8

BRICK = looks.material("brick", "#9a5b45")
PINK = looks.material("fieldstone", "#a58f80")
RUBBLE = looks.material("fieldstone", "#a89b86")
STONE = looks.material("brownstone", "#bd7d66")
ROCK = looks.material("brownstone", "#a07064")
MORTAR = looks.paint("#cbbda6")
COPING = looks.material("brownstone", "#bd8d79")
SMOOTH = looks.paint("#a98f84")  # one dressed block
SHINGLES = looks.material("shingles", "#c07f77")
BOARDS = looks.material("boards", "#6f3f3b")
SLATE = ("shingle", "roof_7c7a72", "#7c7a72")
GREEN_DOOR = looks.paint("#6c7056")
OLIVE = looks.paint("#8f8a6c")
DARK = looks.paint("#4b4a3c")
CREAM = looks.paint("#e2dabd")
CEILING = looks.paint("#a3a5a4")
BEAM = looks.paint("#aaa495")
WOOD = looks.paint("#b5794c", "wood")
TIN = ("metal", "glenridge_tin", "#a4a9a6")
POST = ("concrete", "glenridge_post", "#b9b4a4")
EDGE = ("metal", "glenridge_edge", "#85898a")
GREEN = ("metal", "glenridge_green", "#73887c")
STAIR = ("metal", "glenridge_stair", "#6b7b70")
IRON = ("metal", "glenridge_iron", "#2f3b38")
STRING = ("metal", "glenridge_string", "#4a4740")
TIE = ("concrete", "station_tie", "#a39d92")
STEEL = ("metal", "station_steel", "#5a5f62")
FENCE = ("metal", "station_pickets", "#77736a")
GRAIN = ("concrete", "glenridge_grain", "#a69f8f")
VAULT = ("concrete", "glenridge_vault", "#8f8470")
SALT = ("metal", "station_salt", "#d8b41f")
BALLAST = ("gravel", "track_ballast", "#77716a")
WALL = ("concrete", "glenridge_wall", "#a09a8d")
PAVED = ("concrete", "platform_concrete", "#aaa69c")
PAVER = ("concrete", "forecourt_paver", "#8f8d89")
PALE = ("concrete", "forecourt_square", "#bfb298")
DIAMOND = looks.paint("#6b2a28")
YELLOW = ("", "platform_edge", "#d2a92c")
RUST = ("metal", "station_gantry", "#8d4b3c")
BLACK = ("metal", "station_fence", "#232527")
MESH = {False: RUST, True: ("metal", "station_mesh", "#3b3a30")}
NAVY = ("metal", "glenridge_sign", "#3a3b3f")
GOLD = ("metal", "glenridge_gold", "#d9b45a")
GLASS = ("glass", "window", "#2b3640")
LEAF = looks.paint("#4d3b35", "wood")
SASH = looks.paint("#7c332d", "wood")
SASH_PALE = looks.paint("#b9c8c6", "wood")
MATS = {"wall": BRICK, "stone": RUBBLE, "trim": OLIVE, "frame": DARK, "glass": GLASS,
        "shingles": SHINGLES, "green": GREEN_DOOR, "pink": PINK,
        "bridge": STONE, "coping": COPING, "smooth": SMOOTH, "diamond": DIAMOND,
        "navy": NAVY, "gold": GOLD,
        "door": DARK, "boards": BOARDS, "cream": CREAM, "concrete": WALL,
        "rock": ROCK, "mortar": MORTAR, "leaf": LEAF, "sash": SASH, "pale": SASH_PALE}  # fmt: skip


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
    edge = [(s, middle(s) + 3.5 * way) for s in at]
    if way > 0:
        return Polygon([*edge, (s1, 5.5), (s0, 5.5)]).buffer(0)
    # beside the house the cutting is wider, up to the wall under it
    f, h = frame(), askew()
    wall = [f.back(*h.xy(*q)) for q in ((8.6, 6.3), (4.0, 6.1), (4.0, 5.62), (-6.9, 5.62))]
    ring = [*edge, (s1, BACK), (-4.0, BACK), *wall, (-25.0, -14.6), (-30.0, BACK), (s0, BACK)]
    return Polygon(ring).buffer(0)


def trackbed():
    """The bed from platform to platform, a little under both their edges."""
    s0, s1 = EAST[0], WEST[1]
    at = [s0 + (s1 - s0) * i / 16 for i in range(17)]
    return Polygon([(s, middle(s) - 3.7) for s in at] + [(s, middle(s) + 3.7) for s in at[::-1]])


def well():
    """What the west stair opens in the ground (tracks' frame)."""
    s0, s1, v0, v1 = FLIGHT
    return turned((s0, s1, v0, v1 + 0.1)) | turned((5.5, s1, *LOWER))


def raised():
    """Where a platform is the ground; under the bridge the street is."""
    f, bridge = frame(), street()
    bed = box(EAST[0], -5.4, WEST[1], 5.4)  # and the strip between it and the track
    parts = (platform(-1), platform(1), bed, trackbed())
    out = unary_union([q.difference(bridge) for q in parts] + [well()])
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
    hole = [(side(v) - out, v) for v, out in ((4.8, -0.5), (18, -0.5), (18, 14), (4.8, 14))]
    hole = Polygon([f.xy(*q) for q in hole])
    for key in ("pave", "road", "lot", "yard", "lawn"):
        cut(d, key, hole)
    d["lawn"].append(rings(hole))  # what no layer has the kit paves
    foot = [(side(v, True) + out, v) for v, out in ((5.5, 0.12), (WING, 0.12), (WING, 6), (5.5, 6))]
    wall = [(side(v, True) + out, v) for v, out in ((5.5, -0.3), (WING, -0.3), (WING, 6), (5.5, 6))]
    for key in ("pave", "road", "lot", "yard", "lawn"):
        cut(d, key, Polygon([f.xy(*q) for q in wall]))
    d["lawn"].append(rings(Polygon([f.xy(*q) for q in foot])))
    # the rail bed goes on under the arch up to its walls, or the kit walls it off on the platforms
    ends = ((side(v, east), v) for v, east in ((-10.9, 0), (-10.9, 1), (5.9, 1), (5.9, 0)))
    bed = d["decks"]["rail"]
    whole = unary_union([Polygon(r[0], r[1:]).buffer(0) for r in bed["area"]]
                        + [Polygon([f.xy(*q) for q in ring])
                           for ring in (ends, trackbed().exterior.coords)])  # fmt: skip
    bed["area"] = [rings(g) for g in areas(whole)]


def plant(p):
    """The bed before the porch: a small tree over low bushes (photographs of December
    2026; their kinds: UNVERIFIED)."""
    h, x = askew(), p.props
    c = h.xy(11.0, -5.5)
    p.d["trees"].append([round(c[0], 1), round(c[1], 1), 4.6, 2.0, p.d["kinds"].index("RedMaple")])
    for s, v, tall in ((-26.5, 8.6, 25.0), (-46.5, 9.5, 23.0)):  # the white planes on the bank
        c = frame().xy(s, v)
        p.d["trees"].append(
            [round(c[0], 1), round(c[1], 1), tall, 6.0, p.d["kinds"].index("LondonPlane")]
        )
    n = 0
    for i, (a, b) in enumerate(
        ((10.6, -6.4), (11.6, -6.5), (12.3, -4.7), (11.2, -4.5), (10.5, -4.9))
    ):
        n += bool(x.put("shrub_low", *h.xy(a, b), 1.3 * i, 0.2, 0.55, always=True))
    for i, (a, b) in enumerate(((12.4, -5.4), (12.0, -5.8), (12.35, -6.6), (11.8, -4.4))):
        n += bool(x.put("hydrangea", *h.xy(a, b), 2.1 * i, 0.2, 0.35, always=True))
    return n


def middle(s):
    """Between the two tracks, from the scan: 1.9 m before the frame's line in the south and 3.0 m
    in the north, with one soft bend between them."""
    t = min(1.0, max(0.0, (s + 15) / 65))
    return -1.9 - 1.15 * t * t * (3 - 2 * t)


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
        return min(z, 47.95)  # the hollow behind the east stair (the scan), up to the wall
    elif 5.4 < v < WING and s > side(v, True) + 0.1:  # the bank goes round the end of the wall
        return max(z, 57.8 - 1.3 * math.hypot(max(0.0, s - side(v, True) - 0.4), WING - v))
    away = max(side(v) - 0.4 - s, s - side(v, True) - 0.4, 0.0)
    return max(z, 58.3 - 0.047 * max(0.0, v) - 1.3 * away) if v > -30 else z


def floors(f, p):
    """The height of the platforms at a place along the tracks."""
    bed = deck_heights(lowered(p.d["decks"]["rail"]["z"])[0])
    return lambda s, v: bed(*f.xy(s, middle(s))) + RISE


def build(m, p):
    f, h = frame(m), askew(m)
    floor = floors(f, p)
    platforms(f, p, floor)
    bridge(f)
    house(h)
    sign(f, h)
    canopy(f, floor, (-50.5, -15.6), (-9.9, -5.9), (56.95, 56.35), -8.3, 1)
    by_stair = lambda s: max(-9.9, min(0.2027 * s - 7.6, -8.55))  # noqa: E731
    canopy(f, floor, (-15.6, side(-8.0)), (-9.9, -5.9), (56.35, 56.15), -8.3, 1, (), by_stair)
    ties(f, p)
    rear = [(s, 5.85) for s in (-19.3, -15.9, -9.0, -5.5)] + [(-19.3, 9.2)]
    canopy(f, floor, (-21.0, side(4.0)), (1.9, 6.0), (56.35, 56.15), 3.5, -1, rear)
    before_house(f, floor)
    lean(f, h)
    east(f, floor)
    west(f, h, floor)
    furniture(f, h, floor)
    with m.inferred():
        f.box((21.8, 26.8), (BACK, -9.1), (51.0, 55.2), WALL)
    for s0, s1, v in (
        (side(BACK, True) + 0.4, 58, BACK + 0.3),
        (20.5, 58, 5.3),
        (-56.8, -21.2, 5.3),
    ):
        rail(f, (s0, v), (s1, v), floor, BLACK, 1.1)
    rail(f, (-51.9, -5.9), (-51.9, -10.0), floor, BLACK, 1.1)
    f.box((-52.4, -52.0), (BACK - 0.1, -5.0), (51.5, 55.7), RUBBLE)  # the bank begins behind it
    for s, turn in ((-52.0, 1), (-52.4, -1)):  # as high as the bank behind it
        ring = [(s, -8.2, 55.6), (s, BACK - 0.3, 55.6), (s, BACK - 0.3, 56.7), (s, -8.2, 55.9)]
        f.face(RUBBLE, *ring[::-turn])
    f.face(
        RUBBLE, (-52.4, -8.2, 55.9), (-52.0, -8.2, 55.9), (-52.0, BACK, 56.7), (-52.4, BACK, 56.7)
    )
    # the walls of the cutting go on to both ends of the western platform
    south = [(s, -5.7 + 0.045 * (s + 58.6)) for s in (-58.6, -52.3)]
    north = [(WEST[1] + 0.05, v) for v in (-6.3, BACK - 0.3)]
    for ends, out in ((south, (0, -0.3)), (north, (0.4, 0))):
        low = [(*q, floor(*q) - RISE - 0.3) for q in ends]
        top = [(s, v, p.z(*f.xy(s + out[0], v + out[1])) + 0.4) for s, v in ends]
        f.face(WALL, *low, *top[::-1])
        f.face(WALL, *low[::-1], *top)
    with m.inferred():
        wing(f, floor)
    between_tracks(f, floor)
    for s, z in ((-48.9, 60.9), (65.5, 59.9)):
        gantry(f, s, z)
    for s in (-55.0, -47.5, -41.0, -34.4, -27.0, 26, 32, 38, 46, 56):
        lamp(f, s, 5.0, -1, floor(s, 0))
    for s in (28, 40, 52):
        lamp(f, s, -9.7, 1, floor(s, 0))
    for v, k in ((-9.0, 1), (4.2, -1)):  # lamps under the arch
        for s in (2.0, 7.0, 12.0, 16.5):
            bell(f, (s - 0.2 * v, v + 0.4 * k), 55.75)


def wing(f, floor):
    """The low wall that holds the bank beside the bridge, behind the railing of the eastern
    platform: it falls with the edge of the lawn until the platform is as high (UNVERIFIED)."""
    v, top = 5.5, [(side(5.5, True) + 0.05, 55.75), (18.84, 54.95), (22.5, 52.27)]
    for (a, za), (b, zb) in zip(top, top[1:], strict=False):
        low = min(floor(a, 0), floor(b, 0)) - 0.3
        for w, turn in ((v, 1), (v + 0.3, -1)):
            f.face(RUBBLE, *[(a, w, low), (b, w, low), (b, w, zb), (a, w, za)][::turn])
        f.face(RUBBLE, (a, v, za), (b, v, zb), (b, v + 0.3, zb), (a, v + 0.3, za))


def platforms(f, p, floor):
    for way in (-1, 1):
        shape = platform(way)
        if way < 0:
            shape = shape.difference(turned((9.0, 13.0, 2.0, 9.0)).buffer(-0.01))
        inner = [(s, middle(s) + 4.15 * way) for s in range(90, -91, -10)]
        far = -30 if way < 0 else 30
        line = shape.difference(Polygon([(-90, far), (90, far), *inner]).buffer(0))
        if way < 0:  # the floor goes on under the west stair up to the bridge
            under = unary_union([turned((6.7, 15.1, 1.9, 9.1)), box(-9.5, -16.0, 0.6, BACK)])
            with f.m.inferred():
                f.sheet(
                    PAVED,
                    under.buffer(0.4).difference(shape.buffer(-0.3)),
                    lambda s, v: floor(s, v) - 0.02,
                )
        else:  # and the earth of the bank up to the bridge's wall
            foot = Polygon(
                [(side(5.3, True) - 0.5, 5.3), (26.0, 5.3), (26.0, 7.5), (22.0, 10.0), (16.0, 10.0)]
            )
            with f.m.inferred():
                f.sheet(("", "station_bank", "#6f6552"), foot, lambda s, v: floor(s, v) - 0.03)
        for s0 in range(-60, 75, 7):  # a square of the map takes what lies in it
            cut = box(s0, -30, s0 + 7, 30)
            f.sheet(PAVED, shape.difference(line).intersection(cut), floor)
            f.sheet(YELLOW, line.intersection(cut), floor)
        whole = platform(way) | well() if way < 0 else shape
        ring = list(whole.exterior.coords)
        if not whole.exterior.is_ccw:
            ring.reverse()
        track_ = lambda q, way=way: abs(q[1] - middle(q[0]) - 3.5 * way) < 0.3  # noqa: E731
        for a, b in zip(ring, ring[1:], strict=False):
            n = max(1, math.ceil(math.dist(a, b) / 5))
            parts = [i / n for i in range(n + 1)]
            if track_(a) and track_(b):  # in the pieces of the floor, so that no slit opens
                cuts = ((s - a[0]) / (b[0] - a[0]) for s in range(-60, 82, 7))
                parts = [0.0, *sorted(k for k in cuts if 0 < k < 1), 1.0]
            at = [(a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k) for k in parts]
            for c, d in zip(at, at[1:], strict=False):
                if math.dist(c, d) < 0.02:
                    continue
                zc, zd = floor(*c), floor(*d)
                foot = [min(z - 0.7, p.z(*f.xy(*q)) - 0.4) for z, q in ((zc, c), (zd, d))]
                if way > 0 or (track_(c) and track_(d)) or c[0] == d[0]:
                    lip = 0.005 if track_(c) and track_(d) else 0
                    f.face(WALL, (*c, foot[0]), (*d, foot[1]), (*d, zd + lip), (*c, zc + lip))
                    continue
                k = 0.35 / math.dist(c, d)  # the cutting's wall, seen from the platform
                out = [(q[0] + (d[1] - c[1]) * k, q[1] - (d[0] - c[0]) * k) for q in (c, d)]
                tops = [max(z + 0.1, p.z(*f.xy(*(2 * o - i for o, i in zip(q, r, strict=True))))
                            + 0.12) for z, q, r in ((zc, out[0], c), (zd, out[1], d))]  # fmt: skip
                mid = ((c[0] + d[0]) / 2, (c[1] + d[1]) / 2)
                if side(mid[1]) - 0.2 < mid[0] < side(mid[1], True) + 0.2:
                    tops = [57.1, 57.1]
                mat = stones(f, mid)
                if mat is None:
                    continue
                f.face(mat, (*d, zd - 0.2), (*c, zc - 0.2), (*c, tops[0]), (*d, tops[1]))
                f.face(mat, (*out[0], 50), (*out[1], 50), (*out[1], tops[1]), (*out[0], tops[0]))
                f.face(mat, (*out[0], tops[0]), (*out[1], tops[1]), (*d, tops[1]), (*c, tops[0]))


def stones(f, q):
    """What a cutting's wall is made of at q: field stones round the stair and the terrace, blocks
    under the street's parapet, the house's own wall beside the house."""
    a, b = askew().back(*f.xy(*q))
    if -6.95 < a < 3.95 and b < 5.9 or 12.9 < a < 15.0 and b < 3.2:
        return None
    if a > 14.8 and b < 9.5:
        return STONE
    return RUBBLE if a > -14 and b < 9.5 else WALL


def before_house(f, floor):
    """The raised floor between the stair and the house's doors with its yellow edge, the ground
    behind the railing, and the ballast up to both platforms."""
    h = askew()
    back = lambda a, b: f.back(*h.xy(a, b))  # noqa: E731
    ring = [back(0.8, 5.6), back(4.0, 5.6), back(4.0, 6.2), back(6.9, 6.3), back(6.9, 9.0),
            (-9.6, -9.5), (-15.4, -9.5)]  # fmt: skip
    if not Polygon(ring).exterior.is_ccw:
        ring.reverse()
    top = lambda s, v: floor(s, v) + STEP  # noqa: E731
    f.sheet(PAVED, Polygon(ring), top)
    for a, b in zip(ring, ring[1:] + ring[:1], strict=True):
        f.face(YELLOW, (*a, floor(*a)), (*b, floor(*b)), (*b, top(*b)), (*a, top(*a)))
    soil = platform(-1) & Polygon([back(0.75, 5.0), back(-9.0, 5.0), (-30.0, -16.0), (-30.0, -10.0),
                                   (-15.6, -10.0)])  # fmt: skip
    f.sheet(("", "station_bank", "#6f6552"), soil, lambda s, v: floor(s, v) + 0.03)
    rail(f, back(0.8, 5.75), (-15.5, -9.7), floor, BLACK, 1.1)
    rail(f, (-15.5, -9.9), (-51.5, -9.9), floor, BLACK, 1.1)
    for way in (-1, 1):
        for s in range(-57, 60, 9):
            q = [(s, 2.0), (s + 9, 2.0), (s + 9, 3.52), (s, 3.52)]
            q = [(a, middle(a) + v * way, floor(a, 0) - RISE - 0.04) for a, v in q]
            f.face(BALLAST, *(q if way > 0 else q[::-1]))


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
            f.face(VAULT, (sa, a, rise(a)), (sb, b, rise(b)), (tb, b, rise(b)), (ta, a, rise(a)))
    for s in (0, 1):  # the walls below its springing
        v, k = (v0, -1) if s == 0 else (v1, 1)
        q = [(side(v), v, 50.5), (side(v, True), v, 50.5), (side(v, True), v, SPRING),
             (side(v), v, SPRING)]  # fmt: skip
        f.face(VAULT, *(q if k > 0 else q[::-1]))
    for far, lo, hi in ((False, -10.9, 6.05), (True, -12.5, 11.5)):
        k = 1 if far else -1
        a, b = (side(hi, far) + 0.1 * k, hi), (side(lo, far) + 0.1 * k, lo)
        a, b = (b, a) if far else (a, b)
        w = Face(f.m, f.xy(*a), f.xy(*b), MATS)
        along = lambda v, a=a, w=w, hi=hi, lo=lo: abs(v - a[1]) * w.len / (hi - lo)  # noqa: E731
        top = [(0, 59.4), (w.len, 59.4)] if far else [(0, 59.25), (w.len, 59.36)]
        hole = [(along(v), rise(v)) for v in vs]
        if hole[0][0] > hole[-1][0]:
            hole.reverse()
        hole = [(hole[0][0], 49), *hole, (hole[-1][0], 49)]
        ring = Polygon(hole).buffer(0.55, join_style="mitre", mitre_limit=1.5)
        ring = ring.difference(Polygon(hole)) & box(-9, SPRING, 99, 58.0)
        face = Polygon([(0, 50.5), (w.len, 50.5), *top[::-1]]).difference(Polygon(hole))
        blocks(w, face.difference(ring), 0.4, far)
        middle = along(mid)  # the arch's stones, one beside the other
        for i in range(-24, 25):
            t = math.atan2(1.0, 0.0) + i * 0.065
            q = [(middle + r * math.cos(t + d), 47.4 + r * math.sin(t + d))
                 for r, d in ((4, -0.031), (14, -0.031), (14, 0.031), (4, 0.031))]  # fmt: skip
            w.raised(ring & Polygon(q), ("bridge", "rock", "coping")[i % 3], 0.07 + 0.02 * (i % 2))
        w.sheet(ring, "mortar", 0.03)
        w.rim(Polygon(hole), "bridge", -0.3, 0.05)
        (x0, z0), (x1, z1) = top
        cap = [(x0, z0, 0.08), (x1, z1, 0.08), (x1, z1, -0.53), (x0, z0, -0.53)]
        q = [w.at(s, z + 0.14, o) for s, z, o in cap]
        slope(w.m, q, COPING, 0.18)
        # the side to the street
        inner = Face(f.m, w.at(w.len, 0, -0.45)[:2], w.at(0, 0, -0.45)[:2], MATS)
        blocks(inner, Polygon([(0, 57.95), (w.len, 57.95), (w.len, z0), (0, z1)]), 0.36, 1 + far)
        ends = [(side(v, far) - 0.12 * k, v) for v in (5.9, -10.6)]
        mesh(f, *ends, 59.54 if far else 59.44, 1.3, MESH[far])
    # the wall of the bank goes on behind the east stair, lower than the street
    w = Face(f.m, f.xy(side(18), 18), f.xy(side(6.0), 6.0), MATS)
    blocks(w, box(0, 47.5, w.len, 57.85), 0.4, 2)
    for v in (-7.5, 2.0):  # rust beams that carry the wires' insulators, before the arch
        s = side(v) - 0.5
        f.box((s - 0.06, s + 0.5), (v - 0.09, v + 0.09), (57.1, 57.4), RUST, True)
    f.bar((side(-8.5) - 0.45, -8.5, 57.15), (side(3.0) - 0.45, 3.0, 57.15), 0.05, RUST)
    for v in (-5.6, -2.6, 0.4):
        turn = [(0.03, 56.7), (0.1, 56.74), (0.1, 57.0), (0.03, 57.04), (0.03, 57.15)]
        forms.turned(f.m, f.xy(side(v) - 0.45, v), turn, POST, 7)


def mesh(f, a, b, z, tall, mat, step=0.1):
    """A fence of crossed wires between posts, a rail above and one below, seen from both sides."""
    length, high = math.dist(a, b), tall - 0.04
    on = lambda t: tuple(p + (q - p) * t / length for p, q in zip(a, b, strict=True))  # noqa: E731
    at = lambda t, h: (*f.xy(*on(t)), z + h)  # noqa: E731
    n = max(1, round(length / 1.45))
    for i in range(n + 1):
        s, v = on(length * i / n)
        f.box((s - 0.025, s + 0.025), (v - 0.025, v + 0.025), (z - 0.05, z + tall), mat)
    for h in (0.03, tall - 0.03):
        f.bar((*a, z + h), (*b, z + h), 0.022, mat)
    for i in range(int((length + high) / step)):
        for way in (1, -1):
            x = -high + (i + 0.5) * step
            lo, hi = max(x, 0.0), min(x + high, length)
            if hi - lo < 0.05:
                continue
            up = (lo - x, hi - x) if way > 0 else (high - lo + x, high - hi + x)
            q = [at(lo, up[0]), at(hi, up[1]), at(hi, up[1] + 0.009), at(lo, up[0] + 0.009)]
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
    # the brick gable over the front
    for k in (-1, 1):
        plane(h, [(1.15, 0.6, 65.65), (4.65, 0.6, 65.65), (4.65, 0.6 + 3.3 * k, 62.55),
                  (4.4, 0.6 + 3.3 * k, 62.6)])  # fmt: skip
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
    """The high gable of rose-red shingles over a wall of field stone with corners of brick, a
    group of windows that stands out on a shingled foot, and at the platform's height two doors and
    two windows (photographs of December 2026)."""
    end = -6.9
    w = face((4.0, 5.6), (end, 5.6))
    at = lambda s: 4.0 - s  # noqa: E731
    ground = 52.95
    low = [
        pane(at(3.0), 0.5, ground + 0.1, 55.65),
        pane(at(0.55), 0.4, 54.15, 55.55),
        pane(at(-3.2), 0.5, ground + 0.1, 55.45),
        pane(at(-5.3), 0.26, 54.2, 55.2),
    ]
    small = arch(at(-5.9), 0.24, 59.7, 60.8, 8)
    outline = [(0, 51.4), (at(end), 51.4), (at(end), 61.6), (at(-6.0), 61.8), (at(-4.4), 62.3),
               (0, 62.3)]  # fmt: skip
    w.skin(outline, [*low, small], "stone", 0.2)
    shapes = [Polygon(q) for q in (*low, small)]
    for q, one in zip((*low, small), shapes, strict=True):
        w.raised((one.buffer(0.27, join_style="mitre") & box(0, 51.4, 99, 61)).difference(one),
                 "wall", 0.03)  # fmt: skip
        x0, z0, x1, z1 = one.bounds
        if one.area > 2:  # a brown door with a panel over it
            w.flat(x0, x1, z0, z1, "leaf", -0.17)
            w.slab(x0, x1, z0 + 1.95, z0 + 2.05, -0.12, "leaf", -0.17)
            w.slab(x0 + 0.12, x1 - 0.12, z0 + 0.15, z0 + 1.8, -0.15, "leaf", -0.17)
        else:
            m_ = (z0 + z1) / 2
            wide = (x1 - x0) / 4
            grid = [[(x0, m_), (x1, m_)]] + [[(x0 + wide * i, m_), (x0 + wide * i, z1)]
                                             for i in (1, 2, 3)]  # fmt: skip
            w.bars(q, grid, 0.035, "frame", 0.2, 0.05)
    w.quoins(51.4, 62.0, 0.04, "wall", ends=(0, 1), long=0.62, short=0.45, tall=0.42)
    w.slab(0, w.len, 58.2, 58.42, 0.06, "wall")
    # the windows that stand out, on their shingled foot
    a0, a1, out = 2.4, -1.95, 6.12
    h.box((a1, a0), (5.6, out), (58.15, 58.75), SHINGLES, True, False)
    h.box((a1, a0), (5.6, out), (61.35, 62.05), SHINGLES, True, False)
    for a, b in (((a0, out), (a1, out)), ((a0, 5.6), (a0, out)), ((a1, out), (a1, 5.6))):
        g = face(a, b)
        n = 4 if g.len > 2 else 1
        wide = g.len / n
        sash = [pane(wide * (i + 0.5), wide / 2 - (0.13 if n > 1 else 0.07), 59.0, 61.2)
                for i in range(n)]  # fmt: skip
        g.skin(pane(g.len / 2, g.len / 2, 58.7, 61.4), sash, "trim", 0.1)
        for q in sash:
            x0, x1 = q[0][0], q[1][0]
            cross = [[(x0, z), (x1, z)] for z in (60.35, 60.62, 60.9)]
            cross += [
                [(x0 + (x1 - x0) * i / 3, 60.35), (x0 + (x1 - x0) * i / 3, 61.2)] for i in (1, 2)
            ]
            g.bars(q, cross, 0.04, "sash", 0.1, 0.07)
        g.slab(-0.05 if n > 1 else 0, g.len + (0.05 if n > 1 else 0), 58.7, 58.86, 0.05, "trim")
        teeth = [
            box(0.1 + 0.2 * i, 58.88, 0.2 + 0.2 * i, 58.97) for i in range(int(g.len / 0.2) - 1)
        ]
        for q in teeth:
            g.raised(q, "trim", 0.04)
    # the gable
    top = 5.95
    g = face((4.4, top), (-5.6, top))
    to = lambda a: 4.4 - a  # noqa: E731
    fan = lunette(to(0.0), 1.22, 62.55, 14)
    whole = [(0, 62.0), (to(-5.6), 62.0), (to(-4.3), 62.6), (to(-1.75), 65.0), (to(0), 66.68),
             (to(2.47), 64.35), (0, 62.55)]  # fmt: skip
    g.skin(whole, [fan], "shingles", 0.12)
    curve = [[(to(0) + 0.92 * math.cos(t), 62.55 + 0.92 * math.sin(t))
              for t in (math.pi * i / 14 for i in range(15))]]  # fmt: skip
    curve += [[(to(0) + r * math.cos(t), 62.55 + r * math.sin(t)) for r in (0.92, 1.22)]
              for t in (math.pi * i / 10 for i in range(1, 10))]  # fmt: skip
    curve += [[(to(0), 62.5), (to(0), 63.5)]]
    g.bars(fan, curve, 0.035, "pale", 0.12, 0.07)
    ring = (Polygon(fan).buffer(0.13) & box(0, 62.45, 99, 70)).difference(Polygon(fan))
    g.raised(ring, "trim", 0.05)
    g.slab(0, g.len, 61.9, 62.03, 0.05, "trim")
    h.face(OLIVE, (4.4, 5.55, 61.95), (-5.6, 5.55, 61.95), (-5.6, top, 61.95), (4.4, top, 61.95))
    for a, b in (((0.05, 66.62), (2.47, 64.3)), ((2.47, 64.3), (4.4, 62.5)),
                 ((-0.05, 66.62), (-1.75, 65.0)), ((-1.75, 65.0), (-4.3, 62.55)),
                 ((-4.3, 62.55), (-5.6, 62.0))):  # fmt: skip
        line = sorted([(to(a[0]), a[1]), (to(b[0]), b[1])])
        g.raised(LineString(line).buffer(0.1, cap_style="flat"), "trim", 0.09)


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
    f.box((s0 + 0.5, s1 - 0.5), (v0 + 0.5, v1 - 0.5), (z - 0.5, z - 0.36), CREAM)
    f.box((s0 + 0.5, s1 - 0.5), (v0 + 0.5, v1 - 0.5), (z - 0.41, z - 0.4), CEILING, True)
    for i in range(9):
        v = v0 + 0.75 + 0.68 * i
        f.box((s0 + 0.5, s1 - 0.5), (v - 0.04, v + 0.04), (z - 0.5, z - 0.4), CREAM, True)
    for s in (s0 + 0.8, s1 - 0.65):
        for v in (v0 + 1.0, (v0 + v1) / 2, v1 - 0.8):
            c = f.xy(s, v)
            forms.turned(f.m, c, [(0.14, STREET - 0.2), (0.14, STREET + 0.12),
                                  (0.085, STREET + 0.16),
                                  (0.085, z - 0.75), (0.15, z - 0.5)], GREEN, 8)  # fmt: skip
            for k in (-1, 1):  # a slanting stay with a scroll in its corner
                if not v0 + 0.3 < v + 0.95 * k < v1 - 0.1:
                    continue
                f.bar((s, v + 0.08 * k, z - 1.3), (s, v + 0.95 * k, z - 0.56), 0.02, GREEN)
                for (y, e), r in (((0.27, z - 0.78), 0.15), ((0.56, z - 0.66), 0.1)):
                    curl = [(v + k * (y + r * math.cos(q)), e + r * math.sin(q))
                            for q in (0.13 + math.tau * i / 9 for i in range(10))]  # fmt: skip
                    for (a, za), (b, zb) in zip(curl, curl[1:], strict=False):
                        f.bar((s, a, za), (s, b, zb), 0.014, GREEN)
    for v in (v1 - 0.55,):  # a pipe from the roof to the parapet
        f.bar((s1 - 0.4, v, z - 0.5), (s1 - 0.55, v - 0.12, z - 0.9), 0.05, CREAM)
        f.box((s1 - 0.6, s1 - 0.5), (v - 0.17, v - 0.07), (59.5, z - 0.88), CREAM)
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
                    for t in (math.pi * 1.6 * i / 8 for i in range(9))]  # fmt: skip
            for (a, za), (b, zb) in zip(turn, turn[1:], strict=False):
                f.bar((s1 - 0.43, a, za), (s1 - 0.43, b, zb), 0.016, GREEN)
    for v in (-15.6, -13.95):
        f.box((s1 - 0.45, s1 - 0.41), (v - 0.02, v + 0.02), (60.95, z - 0.4), BLACK)
    top = 59.5
    for a, b, k in (((15.55, -0.45), (15.55, 7.9), 0), ((15.1, 7.9), (15.1, -0.45), 1)):
        wall = Face(h.m, h.xy(*a), h.xy(*b), MATS)
        blocks(wall, box(0, STREET - 0.05, wall.len, top - 0.18), 0.34, k)
        wall.slab(0, wall.len, STREET - 0.05, STREET + 0.08, 0.06, "rock")
    h.box((15.1, 15.55), (-0.45, 7.9), (STREET - 2.2, STREET - 0.05), STONE)
    h.box((15.1, 15.55), (-0.47, -0.4), (STREET - 0.05, top - 0.18), STONE)
    h.box((15.03, 15.64), (-0.52, 7.9), (top - 0.18, top), COPING, True)
    mesh(h, (15.33, 4.9), (15.33, 7.8), top - 0.02, 1.3, RUST)
    forecourt(h)


def forecourt(h):
    """Squares of coarse pale concrete between bands of small pavers, a square bed with a tree and
    a pale stone (photographs of December 2026)."""
    bed = box(10.0, -7.0, 12.9, -4.0)
    keep = box(7.1, -9.3, 17.0, 7.6)
    keep = keep.difference(unary_union([bed, box(12.6, 2.7, 15.7, 9), box(14.95, -0.55, 15.7, 9)]))
    bands = [box(7.1 + 2.1 * i, -9.3, 7.52 + 2.1 * i, 7.6) for i in range(5)]
    bands += [box(7.1, -9.0 + 1.95 * i, 17.0, -8.58 + 1.95 * i) for i in range(9)]
    joint = [box(7.1 + 2.1 * i + k, -9.3, 7.115 + 2.1 * i + k, 7.6) for i in range(5)
             for k in (0.2, 0.42)]  # fmt: skip
    joint += [box(7.1, -9.0 + 1.95 * i + k, 17.0, -8.985 + 1.95 * i + k) for i in range(9)
              for k in (0.2, 0.42)]  # fmt: skip
    joint = unary_union(joint) & keep
    h.sheet(PAVER, (unary_union(bands) & keep).difference(joint), lambda s, v: STREET + 0.015)
    pale = keep.difference(unary_union([*bands, joint]))
    h.sheet(PALE, pale, lambda s, v: STREET + 0.015)
    h.sheet(WALL, joint, lambda s, v: STREET + 0.012)
    for s, v in (((10.0, 12.9), (-7.0, -6.84)), ((10.0, 12.9), (-4.16, -4.0)),
                 ((10.0, 10.16), (-6.84, -4.16)), ((12.74, 12.9), (-6.84, -4.16))):  # fmt: skip
        h.box(s, v, (STREET - 0.1, STREET + 0.16), PALE)
    h.sheet(
        ("", "bed_soil", "#5b4a3a"), box(10.16, -6.84, 12.74, -4.16), lambda s, v: STREET + 0.12
    )
    front, back = 12.55, 12.3  # the stone leans back
    q = [(front, -6.35), (front, -5.75)]
    lean_ = [(back, -5.82), (back, -6.28)]
    face = [(*q[0], STREET + 0.1), (*q[1], STREET + 0.1), (*lean_[0], STREET + 0.62),
            (*lean_[1], STREET + 0.62)]  # fmt: skip
    h.face(PALE, *face)
    h.face(PALE, *[(s - 0.12, v, z) for s, v, z in face[::-1]])
    for i in range(1, 4):
        a, b = face[i], face[(i + 1) % 4]
        h.face(PALE, a, (a[0] - 0.12, *a[1:]), (b[0] - 0.12, *b[1:]), b)


def canopy(f, floor, s, v, z, post, way, back=(), rear_at=None):
    """A platform roof on a row of concrete posts: square with cut corners and fields of coarse
    grain, on two sides a bracket hollowed as a quarter circle under a beam with a carved end;
    boards on rafters above. `way`: where the track lies from the posts; `back`: a second row, plain
    posts at (s, v)."""
    n = max(1, round((s[1] - s[0]) / 3.43))
    high = lambda q: z[0] + (z[1] - z[0]) * (q - s[0]) / (s[1] - s[0])  # noqa: E731
    at = [s[0] + (s[1] - s[0]) * i / n for i in range(n + 1)]
    track_, rear = (v[1], v[0]) if way > 0 else (v[0], v[1])
    low = rear_at or (lambda s: v[0])
    for a, b in zip(at, at[1:], strict=False):
        za, zb = high(a), high(b)
        up = [(a, low(a), za), (b, low(b), zb), (b, v[1], zb), (a, v[1], za)]
        f.face(TIN, *up)
        f.face(CEILING, *[(x, y, q - 0.12) for x, y, q in up[::-1]])
        for i in (0, 2):
            p, q = up[i], up[i + 1]
            for hi, lo, mat in ((0, 0.05, EDGE), (0.05, 0.2, CREAM)):
                f.face(mat, (*p[:2], p[2] - lo), (*q[:2], q[2] - lo), (*q[:2], q[2] - hi),
                       (*p[:2], p[2] - hi))  # fmt: skip
        for x, ends in ((a, (up[3], up[0])), (b, (up[1], up[2]))):
            if x in s:
                p, q = ends
                f.face(CREAM, (*p[:2], p[2] - 0.2), (*q[:2], q[2] - 0.2), q, p)
        many = max(1, round((b - a) / 0.7))
        for i in range(many):  # rafters
            x = a + (b - a) * (i + 0.5) / many
            f.box((x - 0.035, x + 0.035), (low(x) + 0.05, v[1] - 0.03),
                  (high(x) - 0.27, high(x) - 0.12),
                  CEILING, True, False)  # fmt: skip
        for k in (post, (post + track_) / 2 + 0.3 * way):  # beams along the roof
            f.bar((a, k, za - 0.36), (b, k, zb - 0.36), 0.09, BEAM)
        c = (a + b) / 2
        zc = high(c) - 0.45
        u = (f.b[0] * way, f.b[1] * way)
        reach, tail = abs(track_ - post) - 0.35, abs((low(c) if way > 0 else rear) - post) - 0.1
        carved = [(-tail, zc - 0.24), (reach - 0.32, zc - 0.24), (reach - 0.3, zc - 0.16),
                  (reach - 0.12, zc - 0.12), (reach, zc - 0.02), (reach, zc),
                  (-tail, zc)]  # fmt: skip
        plate(f.m, f.xy(c, post), u, carved, 0.09, BEAM)
        column(f, c, post, floor(c, post), zc - 0.24)
        for r, k in ((0.85, 1), (0.42, -1)):
            top, foot = zc - 0.24, zc - 0.36 - r
            turns = [math.pi / 2 * i / 7 for i in range(8)]
            arc = [(k * (0.27 + r * (1 - math.cos(t))), foot + r * math.sin(t)) for t in turns]
            shape = [(k * 0.18, foot - 0.12), (k * 0.27, foot - 0.12), *arc, (k * (0.27 + r), top),
                     (k * 0.18, top)]  # fmt: skip
            plate(f.m, f.xy(c, post), u, shape if k > 0 else shape[::-1], 0.13, POST)
        if b < s[1] - 0.1 or way < 0:
            bell(f, (min(b, s[1] - 0.6), post + 1.45 * way), high(b) - 0.42)
    for c, k in back:
        column(f, c, k, floor(c, k), high(c) - 0.45)


def bell(f, q, z, mat=("metal", "station_bell", "#4d4c49")):
    """A bell-shaped lamp that hangs at z."""
    c = f.xy(*q)
    shade = [(0.3, z - 0.56), (0.3, z - 0.53), (0.19, z - 0.45), (0.13, z - 0.36), (0.1, z - 0.2),
             (0.045, z - 0.12), (0.045, z)]  # fmt: skip
    forms.turned(f.m, c, shade, mat, 14)
    glass = [(0.05, z - 0.75), (0.13, z - 0.7), (0.17, z - 0.62), (0.18, z - 0.55)]
    forms.turned(f.m, c, glass, ("glass", "lamp_globe", "#f3eedf"), 12)


def lamp(f, s, v, way, z):
    """A grey pole on a fluted foot, bent over like a crook, its bell over the platform."""
    c = f.xy(s, v)
    forms.turned(f.m, c, [(0.17, z - 0.05), (0.17, z + 0.18), (0.12, z + 0.24), (0.1, z + 0.85),
                          (0.055, z + 0.95), (0.045, z + 3.6)], STEEL, 8)  # fmt: skip
    r = 0.5
    bow = [(v + way * r * (1 - math.cos(t)), z + 3.55 + r * 1.2 * math.sin(t))
           for t in (math.pi * i / 8 for i in range(9))]  # fmt: skip
    for (a, za), (b, zb) in zip(bow, bow[1:], strict=False):
        f.bar((s, a, za), (s, b, zb), 0.03, STEEL)
    bell(f, (s, v + 2 * r * way), z + 3.6, STEEL)


def between_tracks(f, floor):
    """The grey steel fence of pointed bars between the two tracks."""
    foot = lambda s, v: floor(s, 0) - RISE  # noqa: E731
    at = [-74, -54, -27, 0, 31, 62]
    for a, b in zip(at, at[1:], strict=False):
        rail(f, (a, middle(a)), (b, middle(b)), foot, FENCE, 1.4, 2.45, 0.16, 0.24)


def flight(f, along, a, b, side_, za, zb, mat=PAVED, thick=0.45):
    """Steps from a (height za) down or up to b along s or v, over the strip `side_`."""
    n = max(2, round(abs(zb - za) / 0.17))
    for i in range(n):
        p, q = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
        z = max(za, zb) - abs(zb - za) * ((i if za > zb else n - 1 - i) + 1) / n
        run = (min(p, q), max(p, q))
        rect = (run, side_) if along == "s" else (side_, run)
        f.box(*rect, (z - thick, z), mat, True)


def west(f, h, floor):
    """The west stair: down from the canopy toward the tracks between a wall of round field stones
    and the parapet, a landing at the bridge, then down beside the house's terrace."""
    s0, s1, v0, v1 = FLIGHT
    land, foot = 56.25, floor(-9.0, -9.0) + STEP
    flight(h, "v", v0, v1, (s0, s1), STREET, land)
    h.box((s0, s1), (v1, LOWER[1]), (land - 0.3, land), PAVED, True)
    flight(h, "s", s0, 6.8, (LOWER[0], LOWER[1]), land, foot)
    slant = lambda s, v: land + (foot - land) * min(1.0, max(0.0, (s0 - s) / (s0 - 6.8)))  # noqa: E731
    out = LOWER[1] - 0.06
    rail(h, (s0, out), (6.8, out), slant, IRON, 0.95, 3.0)
    rail(h, (s1, out), (s0, out), lambda s, v: land, IRON, 1.0)
    mesh(h, (s1, out + 0.05), (s0, out + 0.05), land + 0.1, 2.55, IRON)
    h.bar((s0, LOWER[0] + 0.12, land + 0.9), (6.8, LOWER[0] + 0.12, foot + 0.9), 0.035, IRON)
    h.bar((s1 - 0.1, v0, STREET + 0.85), (s1 - 0.1, v1, land + 0.9), 0.035, IRON)
    # the plastered wall under the lower flight, seen from the platform
    low = foot - 0.9
    o = LOWER[1] + 0.02
    q = [
        (s1, o, low),
        (6.7, o, low),
        (6.7, o, foot + 0.05),
        (s0, o, land + 0.05),
        (s1, o, land + 0.05),
    ]
    h.face(POST, *q)
    # the terrace's stone rim with its railings
    h.box((s0 - 0.35, s0 - 0.02), (v0, v1), (STREET - 0.3, STREET + 0.1), PALE)
    rail(h, (s0 - 0.18, v0), (s0 - 0.18, v1 - 0.2), lambda s, v: STREET + 0.1, IRON, 1.0)
    rail(h, (s0 - 0.18, v1 - 0.25), (6.9, v1 - 0.25), lambda s, v: STREET, IRON, 1.05)
    rail(h, (6.9, v1 - 0.25), (4.3, v1 - 0.45), lambda s, v: STREET, IRON, 1.05)


def lean(f, h):
    """The low roof over the west stair, that falls with it (the scan), and the broad roof from
    the house's wall to the platform's (photographs of December 2026)."""
    v0, v1 = 6.35, 9.0
    line = [(8.1, 56.35), (12.8, 59.1), (15.0, 59.15)]
    for (a, za), (b, zb) in zip(line, line[1:], strict=False):
        plane(h, [(a, v0, za), (b, v0, zb), (b, v1, zb), (a, v1, za)], 0.05, EDGE)
        plane(h, [(a, v0, za - 0.05), (b, v0, zb - 0.05), (b, v1, zb - 0.05), (a, v1, za - 0.05)],
              0.16, CREAM)  # fmt: skip
        for i in range(max(1, round((b - a) / 0.9))):  # rafters under it
            k = (i + 0.5) / max(1, round((b - a) / 0.9))
            y = za + (zb - za) * k - 0.28
            h.bar((a + (b - a) * k, v0 + 0.1, y), (a + (b - a) * k, v1 - 0.05, y), 0.05, CEILING)
    for s, z, foot in ((12.9, 59.0, 56.2), (14.85, 59.0, 56.2)):
        forms.turned(h.m, h.xy(s, v1 - 0.12), [(0.06, foot), (0.06, z)], IRON, 8)
    back = lambda a, b: f.back(*h.xy(a, b))  # noqa: E731
    ring = [(-15.2, -9.88), (-12.0, -9.88), (-8.43, -9.3), back(8.05, 8.95), back(8.05, 6.35),
            back(4.05, 6.1),
            back(4.05, 5.6), back(-0.4, 5.6)]  # fmt: skip
    if not Polygon(ring).exterior.is_ccw:
        ring.reverse()
    plan = [f.xy(*q) for q in ring]
    f.m.prism(plan, 56.03, 56.16, CREAM, bottom=True, top=False)
    f.m.prism(plan, 56.16, 56.22, TIN)
    under = Polygon(plan).buffer(-0.08)
    f.m.prism(list(under.exterior.coords)[:-1], 56.0, 56.03, CEILING, bottom=True, top=False)
    for i in range(13):
        a = -0.1 + 0.66 * i
        h.box((a - 0.035, a + 0.035), (5.7 if a < 4 else 6.4, 8.9), (55.88, 56.01), CEILING, True)
    for a in (0.6, 2.9, 5.2, 7.5):  # its beams, from the wall to the posts
        p, q = back(a, 5.7 if a < 4 else 6.4), back(a, 8.9)
        f.bar((*p, 55.93), (*q, 55.93), 0.09, BEAM)
    for a in (1.8, 5.6):
        bell(h, (a, 7.8), 55.95)


def east(f, floor):
    """The east stair: open, of steel, with posts and a cream roof that climbs with two flights to
    the street (photographs of December 2026, from across the tracks)."""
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
        for under, deep, mat, edge in ((0, 0.05, TIN, EDGE), (0.05, 0.18, CREAM, CREAM)):
            up = [
                (a, v0, za - under),
                (b, v0, zb - under),
                (b, v1, zb - under),
                (a, v1, za - under),
            ]
            slope(f.m, [(*f.xy(s, v), z) for s, v, z in up], mat, deep, edge)
    low, land, top = floor(-17.0, 0), 55.2, 57.98
    foot, i0, i1 = -16.5, v0 + 0.45, v1 - 0.45
    steps = [(foot, low), (-12.5, land), (-11.3, land), (-6.5, top), (-5.0, top)]
    deck = lambda s, v: between(steps, s)  # noqa: E731
    for s in (-12.3, -9.0, -6.3, -4.2):
        roof = between(line, s) - 0.2
        for v in (i0 - 0.12, i1 + 0.12):
            forms.turned(f.m, f.xy(s, v), [(0.075, 51.5), (0.075, roof - 0.35), (0.12, roof - 0.3),
                                           (0.12, roof)], STAIR, 8)  # fmt: skip
    f.box((-20.9, -11.6), (5.4, v1), (47.5, low), PAVED)
    ring = [(-11.6, 5.4), (side(5.4), 5.4), (side(v1), v1), (-11.6, v1)]
    f.sheet(PAVED, Polygon(ring), lambda s, v: floor(s, 0) if v < 5.5 else low)
    f.face(PAVED, (side(v1), v1, 47.5), (-11.6, v1, 47.5), (-11.6, v1, low), (side(v1), v1, low))
    flight(f, "s", foot, -12.5, (i0, i1), low, land, PAVED, 0.06)
    f.box((-12.5, -11.3), (i0, i1), (land - 0.2, land), PAVED, True)
    flight(f, "s", -11.3, -6.5, (i0, i1), land, top, PAVED, 0.06)
    f.box((-6.5, side(9.6) + 0.9), (i0, i1), (top - 0.2, top), PAVED, True)
    for v in (i0 - 0.05, i1 + 0.05):
        for (a, za), (b, zb) in zip(steps, steps[1:], strict=False):
            f.bar((a, v, za - 0.1), (b, v, zb - 0.1), 0.14, STRING)
            rail(f, (a, v), (b, v), deck, STRING if b < -11 else STAIR, 1.05, 2.2)
        mesh(f, (-6.3, v), (-4.2, v), top + 1.05, 1.3, STAIR)
    rail(f, (-20.8, v1 - 0.25), (-4.5, v1 - 0.25), lambda s, v: low, BLACK, 1.1)
    rail(f, (-20.8, 5.4), (-20.8, v1 - 0.25), lambda s, v: low, BLACK, 1.1)
    rail(f, (side(9.6), 9.4), (side(13.3), 13.3), lambda s, v: 57.8, BLACK, 1.2)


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


def blocks(w, shape, course=0.37, seed=0):
    """Rock-faced sandstone in courses over `shape` of a wall: blocks of three colours that stand
    out by a few centimetres before pale joints (photographs of December 2026)."""
    w.sheet(shape, "mortar")
    x0, z0, x1, z1 = shape.bounds
    rows, parts = max(1, round((z1 - z0) / course)), {}
    for k in range(rows):
        lo, hi = z0 + (z1 - z0) * k / rows, z0 + (z1 - z0) * (k + 1) / rows
        x, i = x0 - 0.37 * ((k * 5 + seed) % 3), k * 3 + seed
        while x < x1:
            wide = (1.05, 0.62, 1.4, 0.85, 1.2, 0.5, 0.95)[i % 7]
            one = box(x + 0.012, lo + 0.012, x + wide - 0.012, hi - 0.012) & shape
            if one.area > 0.01:
                kind = ("bridge", "rock", "bridge", "coping", "rock")[(i * 2 + k) % 5]
                parts.setdefault((kind, (0.03, 0.06, 0.045)[(i + k) % 3]), []).append(one)
            x, i = x + wide, i + 1
    for (kind, out), some in parts.items():
        for one in some:
            w.raised(one, kind, out)


def rail(f, a, b, z, mat, tall=1.07, step=2.4, gap=0.16, tips=0.0):
    """A railing of thin upright bars between two rails; `tips`: how far the bars stand over the
    upper one, with points."""
    length = math.dist(a, b)
    at = lambda t: (a[0] + (b[0] - a[0]) * t / length, a[1] + (b[1] - a[1]) * t / length)  # noqa: E731
    n = max(1, round(length / step))
    wide = 0.033 if tips else 0.028
    for i in range(n + 1):
        s, v = at(length * i / n)
        f.box((s - wide, s + wide), (v - wide, v + wide), (z(s, v), z(s, v) + tall), mat)
        if i == n:
            break
        p, q = (s, v), at(length * (i + 1) / n)
        for h in (0.13, tall - tips - 0.03):
            f.bar((*p, z(*p) + h), (*q, z(*q) + h), 0.02, mat)
        many = max(2, round(length / n / gap))
        for j in range(1, many):
            s, v = at(length * (i + j / many) / n)
            foot, thin = z(s, v), 0.013 if tips else 0.009
            f.box((s - thin, s + thin), (v - thin, v + thin), (foot + 0.1, foot + tall - 0.07), mat,
                  top=False)  # fmt: skip
            if tips:
                top = (s, v, foot + tall)
                ring = [(s + thin * c, v + thin * d, foot + tall - 0.07)
                        for c, d in ((-1, -1), (1, -1), (1, 1), (-1, 1))]  # fmt: skip
                for c, d in zip(ring, ring[1:] + ring[:1], strict=True):
                    f.face(mat, c, d, top)


def column(f, s, v, z0, z1):
    """A concrete post with cut corners and a field of coarse grain on each side."""
    r, k = 0.2, 0.07
    ring = [(r, k - r), (r, r - k), (r - k, r), (k - r, r), (-r, r - k), (-r, k - r), (k - r, -r),
            (r - k, -r)]  # fmt: skip
    f.m.prism([f.xy(s + a, v + b) for a, b in ring], z0 - 0.1, z1, POST)
    f.box((s - 0.23, s + 0.23), (v - 0.23, v + 0.23), (z1 - 0.2, z1 - 0.02), POST, True)
    o, w, lo, hi = r + 0.006, r - k - 0.035, z0 + 0.55, z1 - 0.32
    for a, b in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        p, q = ((s + a * o + b * w, v + b * o - a * w), (s + a * o - b * w, v + b * o + a * w))
        f.face(GRAIN, (*p, lo), (*q, lo), (*q, hi), (*p, hi))


def furniture(f, h, floor):
    """What stands and hangs on the platforms, seen across the tracks in December 2026; places to
    about a metre."""
    z = lambda s: floor(s, 0)  # noqa: E731
    for s in (-25.4, -44.0):
        nameboard(f, s, 5.0, z(s))
    colours = (
        ("#b3282d", "#26305c", "#eceae4"),
        ("#d8b23a", "#c9a08a", "#eceae4"),
        ("#eceae4",) * 2,
    )
    for s, some in zip((-31.0, -38.4, -50.4), colours, strict=True):
        board(f, s, 5.0, z(s), 1.9 if len(some) > 2 else 1.1, 1.15, some, -1)
    board(f, -22.5, 4.9, z(-22.5), 0.75, 1.35, ("#e5dccb",), -1)
    board(f, 0.6, 5.15, z(0.6), 2.4, 1.15, ("#d9d6cd", "#2a2c33"), -1)
    board(f, 15.4, 5.1, z(15.4), 1.7, 1.9, ("#5c86bd", "#e4e6e2"), -1)
    board(f, -20.5, -9.6, z(-20.5), 2.1, 1.1, ("#c0503a", "#e5e2da", "#35548f"), 1)
    board(f, 7.2, -9.9, z(7.2), 1.5, 1.4, ("#b8674f", "#4e5a68"), 1)
    for s, v in ((-9.9, 4.6), (-8.6, 4.6), (-0.1, -9.2), (0.8, -9.2)):
        c = z(s)
        f.box((s - 0.32, s + 0.32), (v - 0.3, v + 0.3), (c + 0.08, c + 0.95), BLACK)
        f.box((s - 0.34, s + 0.34), (v - 0.32, v + 0.32), (c + 1.12, c + 1.2), BLACK, True)
        for a in (-0.3, 0.3):
            f.box((s + a - 0.02, s + a + 0.02), (v - 0.28, v + 0.28), (c + 0.95, c + 1.12), BLACK)
    for s, v in ((11.3, 4.75), (3.6, -9.6)):  # boxes for salt
        c = z(s)
        f.box((s - 0.55, s + 0.55), (v - 0.4, v + 0.4), (c + 0.05, c + 0.28), BLACK)
        f.box((s - 0.53, s + 0.53), (v - 0.38, v + 0.38), (c + 0.28, c + 0.8), SALT)
        lid = [(0.44 * math.cos(t), c + 0.8 + 0.42 * math.sin(t))
               for t in (math.pi * i / 8 for i in range(9))]  # fmt: skip
        plate(f.m, f.xy(s, v), f.b, lid, 0.58, SALT)
    bench(f, 3.9, 4.95, z(3.9), -1, BLACK)
    bench(f, 11.0, -9.95, z(11.0), 1, PALE)
    bench(h, 5.3, 6.75, z(-10) + STEP, 1, WOOD)
    nameboard(f, -9.8, 4.4, 55.2 - 1.75, legs=False, k=0.95)
    # the ticket machine at the house's wall, a map on two legs, the signs that show the way
    c = z(-14) + STEP
    h.box((1.15, 1.95), (5.75, 6.4), (c, c + 0.3), POST)
    h.box((1.13, 1.97), (5.72, 6.45), (c + 0.3, c + 1.85), ("metal", "ticket_machine", "#cf6a2a"))
    h.box((1.2, 1.9), (6.45, 6.47), (c + 0.75, c + 1.6), STEEL)
    across = Frame(h.m, h.xy(3.3, 8.2), h.b)  # its sides to both ways along the platform
    for way in (-1, 1):
        board(across, 0, 0, c, 0.7, 1.35, ("#d9d3c0",), way)
    for a, b, foot in ((11.9, 1.9, STREET), (7.2, 6.75, c)):
        h.box((a - 0.04, a + 0.04), (b - 0.04, b + 0.04), (foot, foot + 1.3), BLACK)
        h.box((a - 0.05, a + 0.05), (b - 0.27, b + 0.27), (foot + 1.15, foot + 1.95), NAVY)
        h.box((a - 0.055, a + 0.055), (b - 0.27, b + 0.27), (foot + 1.95, foot + 2.02), TIN)
        for i, wide in enumerate((0.36, 0.42, 0.3, 0.38, 0.28)):
            y = foot + 1.8 - 0.12 * i
            h.box((a + 0.05, a + 0.054), (b - 0.2, b - 0.2 + wide), (y - 0.025, y + 0.025), PALE)


def nameboard(f, s, v, z, legs=True, k=0.85):
    """The station's name on black, white letters to the tracks."""
    if legs:
        for a in (-k, k):
            f.box((s + a - 0.045, s + a + 0.045), (v - 0.045, v + 0.045), (z, z + 2.15), BLACK)
    else:
        for a in (-0.6, 0.6):
            f.box((s + a - 0.015, s + a + 0.015), (v - 0.015, v + 0.015), (z + 2.1, z + 2.5), BLACK)
    f.box((s - k, s + k), (v - 0.06, v + 0.06), (z + 1.75, z + 2.17), BLACK, True)
    w = Face(f.m, f.xy(s - k, v - 0.06), f.xy(s + k, v - 0.06), MATS | {"white": PALE})
    letters.write(w, "GLEN RIDGE", 0.14, w.len / 2, z + 1.89, "white", 0.008, face="DejaVu Serif")


def board(f, s, v, z, wide, tall, colours, way):
    """A case for posters on one or two legs, plain fields of colour in it."""
    legs = (0.0,) if wide > 1.4 else (-wide / 2 + 0.06, wide / 2 - 0.06)
    for a in legs:
        f.box((s + a - 0.04, s + a + 0.04), (v - 0.04, v + 0.04), (z, z + 0.85), TIN)
    f.box(
        (s - wide / 2, s + wide / 2), (v - 0.06, v + 0.06), (z + 0.8, z + 0.8 + tall), BLACK, True
    )
    n = len(colours)
    for i, colour in enumerate(colours):
        a = s - wide / 2 + 0.05 + (wide - 0.1) * i / n
        b = s - wide / 2 + 0.05 + (wide - 0.1) * (i + 1) / n - 0.02
        y = v + 0.066 * way
        q = [(a, y, z + 0.86), (b, y, z + 0.86), (b, y, z + 0.74 + tall), (a, y, z + 0.74 + tall)]
        f.face(looks.paint(colour, "metal"), *(q if way < 0 else q[::-1]))


def bench(f, s, v, z, way, mat):
    """A bench of planks 1.8 m long; `way`: to where one sits."""
    for i in range(4):
        y = v + way * (0.06 + 0.12 * i)
        f.box((s - 0.9, s + 0.9), (y - 0.05, y + 0.05), (z + 0.42, z + 0.46), mat, True)
    for i in range(3):
        y = v - way * (0.03 + 0.03 * i)
        f.box((s - 0.9, s + 0.9), (y - 0.02, y + 0.02), (z + 0.54 + 0.13 * i, z + 0.65 + 0.13 * i),
              mat, True)  # fmt: skip
    for a in (-0.75, 0.0, 0.75):
        deep = (v - 0.09, v + 0.45) if way > 0 else (v - 0.45, v + 0.09)
        f.box((s + a - 0.03, s + a + 0.03), deep,
              (z + 0.36, z + 0.42), BLACK, True)  # fmt: skip
        for y in (v - 0.05 * way, v + 0.38 * way):
            f.box((s + a - 0.03, s + a + 0.03), (y - 0.03, y + 0.03), (z, z + 0.38), BLACK)
        f.box((s + a - 0.02, s + a + 0.02), (v - 0.05 * way - 0.03, v - 0.05 * way + 0.03),
              (z + 0.38, z + 0.92), BLACK)  # fmt: skip


def ties(f, p):
    """The concrete ties of both tracks between the ends of the platforms (the kit lays them round
    the other station only)."""
    z = deck_heights(p.d["decks"]["rail"]["z"])
    for line in p.d["rails"]:
        way = LineString(line)
        for i in range(int(way.length / 0.61)):
            a, b = way.interpolate(i * 0.61), way.interpolate(i * 0.61 + 0.3)
            s, v = f.back(a.x, a.y)
            if not -78 < s < 78 or abs(v) > 9 or a.distance(b) < 0.1:
                continue
            u = ((b.x - a.x) / a.distance(b), (b.y - a.y) / a.distance(b))
            h = z(a.x, a.y)
            f.m.box((a.x, a.y), u, (0.13, 1.3), h - 0.05, h + 0.045, TIE)
