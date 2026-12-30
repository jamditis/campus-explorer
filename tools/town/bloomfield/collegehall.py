"""College Hall of Bloomfield: three storeys under a flat roof full of ducts, broad steps up to the
door on the middle floor, and a sunken court with curved seats beside them.

Every place and height is from the 2023 scan and the 2020 aerial. The brick, its colour and the
number of floors are as in looks.json. UNVERIFIED: windows, doors and rails, which no photograph
shows.
"""

import math

import windows
from facade import Wall, bays_of
from looks import material
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union
from techcenter import GLASS, STEEL

ID = "786603389"
# the walls, anticlockwise from the north-west corner
RING = [(348.4, -72.4), (345.02, -116.97), (352.71, -117.55), (352.41, -121.5),
        (376.26, -123.29), (376.53, -119.7), (384.85, -120.33), (388.25, -75.4)]  # fmt: skip
HEAD = [(387.9, -80.06), (388.2, -76.07), (380.25, -75.47), (379.95, -79.45)]  # over the stair
FOOT, COURT, DOOR, UPPER, ROOF, TOP = 37.6, 38.36, 41.0, 44.9, 48.87, 51.33
FRONT = 3  # the wall from RING[3] to RING[4], with the door
# the frame of the front: e along it to the east, n north, from the corner RING[3]
E, N = (0.9972, -0.0748), (0.0748, 0.9972)
STEPS = (8.85, 14.8)  # west and east side
LANDING, TREAD, COUNT = -3.55, 0.3, 13  # the landing's edge, depth of a step, number of rises
WALK = 38.85  # the ground before the steps
# seats of the court: arcs round one point, (radius of the front edge, height); the last is the back
ROUND, SEATS, BACK = (7.1, -4.0), [(7.7, 38.8), (8.85, 39.2), (10.05, 39.65)], 10.95
TABLES = [(356.9, -125.1), (358.7, -125.2), (356.9, -127.3), (358.7, -127.4)]
PATH = [(341.0, -115.0), (341.3, -121.5), (342.5, -125.5), (345.2, -129.6), (346.5, -133.0)]
# machines on the roof: (middle, half as long, half as wide, top)
MACHINES = [
    ((358.3, -85.6), 2.7, 1.2, 50.28), ((378.9, -89.2), 2.5, 1.2, 50.35),
    ((353.1, -103.5), 2.7, 1.2, 50.26), ((377.3, -107.6), 2.5, 1.2, 50.25),
    ((378.6, -116.4), 2.3, 0.8, 50.3), ((363.1, -97.0), 1.1, 1.8, 51.3),
    ((368.6, -98.0), 1.8, 1.2, 51.3), ((372.4, -104.0), 1.7, 1.1, 52.13),
    ((365.5, -91.7), 2.5, 1.3, 52.25), ((359.2, -118.0), 0.5, 0.8, 50.3),
    ((369.4, -119.2), 0.5, 1.2, 50.0),
]  # fmt: skip
# ducts: (width, top, corners)
DUCTS = [
    (0.45, 49.28, [(350.2, -86), (348, -113.6), (374.4, -116)]),
    (0.6, 49.7, [(352, -76.2), (351.6, -88.4), (362.8, -89.2)]),
    (0.25, 49.5, [(353.8, -74.2), (353.4, -88)]),
    (0.6, 50.4, [(357.2, -81.6), (355, -81.2), (354.6, -87.6), (356.8, -90.4), (356.4, -101.6),
                 (359.2, -102.8), (360.4, -104), (370.8, -104.6)]),
    (0.55, 50.88, [(369.6, -96.8), (372, -97.2), (374, -99), (383.4, -99.8), (383.4, -103.8),
                   (380.6, -103.6), (378.6, -105), (375.6, -105.2)]),
    (0.4, 50.2, [(382.6, -90.2), (381.4, -108)]),
    (0.4, 49.6, [(382.8, -104), (381.6, -116.4)]),
    (0.55, 50.3, [(374.4, -87.4), (375.4, -87.6), (375.6, -92), (378.4, -95.6), (378.2, -102.8),
                  (375.6, -104)]),
    (0.4, 50.22, [(364.6, -105.6), (365.6, -106.8), (375.2, -107.6)]),
]  # fmt: skip
STALLS = [-76.4 - 2.66 * k for k in range(15)]  # lines of the stalls along the west wall

BRICK = material("brick", "#8e5b48")
TRIM = ("concrete", "trim_bdb7aa", "#bdb7aa")
STEP = ("concrete", "steps_c4b18f", "#c4b18f")
PAVER = ("square_block", "court_a58874", "#a58874")
BLACK = ("concrete", "roof_595f63", "#595f63")
METAL = ("metal", "duct_c3cbc8", "#c3cbc8")
MATS = {"wall": BRICK, "trim": TRIM, "band": TRIM, "glass": GLASS, "frame": STEEL}


def at(e, n):
    x, y = RING[FRONT]
    return (x + E[0] * e + N[0] * n, y + E[1] * e + N[1] * n)


def court():
    """The sunken floor, from the building to the fence at the sidewalk."""
    pts = [
        (-3.9, -1.0),
        (-3.9, -8.7),
        (STEPS[0], -8.7),
        (STEPS[0], 0.05),
        (-0.05, 0.05),
        (-0.05, -1.0),
    ]
    return Polygon([at(*p) for p in pts])


def steps():
    n = LANDING - (COUNT - 1) * TREAD
    return Polygon([at(STEPS[0], n), at(STEPS[1], n), at(STEPS[1], 0.05), at(STEPS[0], 0.05)])


def footprint():
    return unary_union([Polygon(RING), court(), steps()]).buffer(0)


def plaza():
    """The path round the west side, and the paving between the steps and the sidewalk."""
    n = LANDING - (COUNT - 1) * TREAD
    foot = [at(STEPS[0], n), at(STEPS[0], -12), at(STEPS[1], -12), at(STEPS[1], n)]
    return unary_union([LineString(PATH).buffer(0.65), Polygon(foot)])


def stalls():
    """The painted lines of the parking stalls along the west wall."""

    def wall(y):
        return 348.4 + (y + 72.4) * 0.0758

    return unary_union([Polygon([(wall(y) - 6.0, y + 0.42), (wall(y) - 0.9, y + 0.03),
                                 (wall(y) - 0.9, y + 0.13), (wall(y) - 6.0, y + 0.52)])
                        for y in STALLS])  # fmt: skip


def bar(m, a, b, half, z0, z1, mat, more=0.0):
    """A box from `a` to `b`, `half` its width, `more` longer at both ends."""
    d = math.dist(a, b)
    u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
    m.box(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), u, (d / 2 + more, half), z0, z1, mat, bottom=True)


def walls(m):
    for i, a in enumerate(RING):
        b = RING[(i + 1) % len(RING)]
        w = Wall(m, a, b, MATS)
        w.flat(0, w.len, FOOT, COURT + 0.3, "trim")
        middles = bays_of(w.len, 3.6)[0] if w.len > 5 else []
        door = (STEPS[0] + 0.55, STEPS[1] - 0.4, DOOR + 0.02, 43.35)
        with m.inferred():
            for z0, z1, foot, head in (
                (COURT + 0.3, DOOR, 39.3, 40.6),
                (DOOR, UPPER, 41.9, 43.9),
                (UPPER, ROOF, 45.8, 47.8),
            ):
                holes = [(s - 0.95, s + 0.95, foot, head) for s in middles]
                if i == FRONT and z0 < UPPER:
                    holes = [h for h in holes if h[1] < STEPS[0] - 0.1 or h[0] > STEPS[1] + 0.1]
                front = [door] if i == FRONT and z0 == DOOR else []
                windows.row(w, z0, z1, holes, front, (3, 2), z0 > COURT + 1)
        w.slab(0, w.len, DOOR - 0.12, DOOR + 0.1, 0.05, "band")
        bar(m, a, b, 0.2, ROOF - 0.35, ROOF + 0.2, TRIM, 0.1)


def roof(m):
    for ring in ([RING[k] for k in (0, 1, 6, 7)], RING[2:6]):
        m.poly([(*p, ROOF) for p in ring], BLACK)
    m.prism(HEAD, ROOF, TOP, BRICK, top=False)
    m.poly([(*p, TOP) for p in HEAD], BLACK)
    for a, b in zip(HEAD, HEAD[1:] + HEAD[:1], strict=True):
        bar(m, a, b, 0.15, TOP - 0.2, TOP + 0.1, TRIM, 0.05)
    for c, long, wide, top in MACHINES:
        m.box(c, E, (long, wide), ROOF, top, METAL)
    for wide, top, pts in DUCTS:
        for a, b in zip(pts, pts[1:], strict=False):
            bar(m, a, b, wide / 2, top - min(wide, 0.6), top, METAL, wide / 2)
        for p in pts if top > 49.6 else ():
            m.box(p, E, (0.05, 0.05), ROOF, top - 0.3, STEEL)


def entrance(m):
    """Thirteen rises to the landing, walls beside them, and the canopy over the door."""
    (e0, e1), rise = STEPS, (DOOR - WALK) / COUNT
    for k in range(COUNT):
        n0 = LANDING - k * TREAD
        n1 = 0.05 if k == 0 else n0 + TREAD
        m.prism([at(e0, n0), at(e1, n0), at(e1, n1), at(e0, n1)], FOOT, DOOR - k * rise, STEP)
    end = LANDING - (COUNT - 1) * TREAD
    for e in (e0 - 0.1, e1 + 0.1):
        for d in (-0.12, 0.12):  # both faces of the sloping side wall
            f = [(*at(e + d, 0.05), FOOT), (*at(e + d, end), FOOT), (*at(e + d, end), WALK + 0.25),
                 (*at(e + d, LANDING), DOOR + 0.2), (*at(e + d, 0.05), DOOR + 0.2)]  # fmt: skip
            m.poly(f if d < 0 else f[::-1], TRIM)
        a, b = e - 0.12, e + 0.12
        m.poly([(*at(a, end), WALK + 0.25), (*at(b, end), WALK + 0.25),
                (*at(b, LANDING), DOOR + 0.2), (*at(a, LANDING), DOOR + 0.2)], TRIM)  # fmt: skip
        m.poly([(*at(a, LANDING), DOOR + 0.2), (*at(b, LANDING), DOOR + 0.2),
                (*at(b, 0.05), DOOR + 0.2), (*at(a, 0.05), DOOR + 0.2)], TRIM)  # fmt: skip
        m.poly([(*at(a, end), FOOT), (*at(b, end), FOOT), (*at(b, end), WALK + 0.25),
                (*at(a, end), WALK + 0.25)], TRIM)  # fmt: skip
    m.prism([at(e0, -2.55), at(e1 + 0.2, -2.55), at(e1 + 0.2, 0.05), at(e0, 0.05)], 43.45, 43.75,
            TRIM, bottom=True)  # fmt: skip
    for e in (e0 + 0.15, e1 - 0.15):
        m.box(at(e, -2.35), E, (0.12, 0.12), DOOR, 43.45, TRIM)


def sunken(m, z):
    """The court: its floor, the walls up to the ground round it, seats, tables and the fence."""
    ring = list(court().exterior.coords)[:-1]
    ring = ring if court().exterior.is_ccw else ring[::-1]
    west, east = [at(-3.9, -1.0), at(-3.9, -8.7), at(-0.05, -8.7), at(-0.05, -1.0)], [
        at(-0.05, -8.7), at(STEPS[0], -8.7), at(STEPS[0], 0.05), at(-0.05, 0.05)]  # fmt: skip
    for part in (west, east):
        m.poly([(*p, COURT) for p in part], PAVER)
    for a, b in zip(ring, ring[1:] + ring[:1], strict=True):
        m.poly([(*b, COURT), (*a, COURT), (*a, z(*a)), (*b, z(*b))], TRIM)
    turns = [math.pi + math.radians(-15 + 5 * k) for k in range(7)]
    edge = [r for r, _ in SEATS] + [BACK]
    point = lambda r, t: at(ROUND[0] + r * math.cos(t), ROUND[1] + r * math.sin(t))  # noqa: E731
    for (r, top), back, below in zip(SEATS, edge[1:], [COURT, 38.8, 39.2], strict=True):
        for t, u in zip(turns, turns[1:], strict=False):
            a, b, c, d = point(r, t), point(r, u), point(back, u), point(back, t)
            m.poly([(*b, below), (*a, below), (*a, top), (*b, top)], STEP)
            m.poly([(*a, top), (*d, top), (*c, top), (*b, top)], STEP)
            if back == BACK:
                m.poly([(*d, FOOT), (*c, FOOT), (*c, top), (*d, top)], STEP)
        for t, way in ((turns[0], 1), (turns[-1], -1)):
            f = [(*point(back, t), FOOT), (*point(r, t), FOOT), (*point(r, t), top),
                 (*point(back, t), top)]  # fmt: skip
            m.poly(f[::way], STEP)
    for c in TABLES:
        rim = [(c[0] + 0.8 * math.cos(k * math.pi / 8), c[1] + 0.8 * math.sin(k * math.pi / 8))
               for k in range(16)]  # fmt: skip
        m.box(c, E, (0.08, 0.08), COURT, 39.05, STEEL, top=False)
        m.prism(rim, 39.05, 39.12, TRIM, bottom=True)
    with m.inferred():
        for k in range(10):
            p = at(-2.0 + k * 1.2, -8.8)
            m.box(p, E, (0.03, 0.03), z(*p), z(*p) + 1.0, STEEL)
        for up in (0.15, 0.95):
            a, b = at(-2.0, -8.8), at(8.8, -8.8)
            low = max(z(*a), z(*b))
            bar(m, a, b, 0.025, low + up, low + up + 0.05, STEEL)


def build(m, p):
    walls(m)
    roof(m)
    entrance(m)
    sunken(m, p.z)
