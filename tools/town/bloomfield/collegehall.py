"""College Hall of Bloomfield (1968): sixteen piers of gray concrete across the south front with
dark glass between them from the door's floor to the roof, over a low storey; broad steps up to
four doors under a slab of concrete, and a sunken court of buff brick beside them.

Every place and height is from the 2023 scan and the 2020 aerial. The front, the steps, the court
and the planting are from photographs of about 2012 and a walk filmed in September 2024.
UNVERIFIED: the other three sides, and the sizes of windows and doors.
"""

import math
from types import SimpleNamespace

import garden
import windows
from facade import Wall, bays_of
from houseparts import rod
from looks import material
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union
from signs import plate, sign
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
STEPS = (9.6, 15.85)  # west and east side: from the seventh pier to the eleventh, as photographed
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
PALE = ("concrete", "wall_a0a3a5", "#a0a3a5")
FIN = ("concrete", "wall_a8abac", "#a8abac")
SLATE = ("metal", "panel_4b5054", "#4b5054")  # the panels between the floors
BUFF = material("brick", "#a39172")
BRONZE = ("metal", "trim_38322c", "#38322c")
CRIMSON = ("metal", "trim_a3384a", "#a3384a")
WHITE = ("concrete", "trim_c6c7c4", "#c6c7c4")
LIGHT = ("glass", "lampglass", "#ffe2b0")
RAIL = ("metal", "rail_c3c7c6", "#c3c7c6")
TRIM = ("concrete", "trim_bdb7aa", "#bdb7aa")
STAIR = ("concrete", "steps_aaacab", "#aaacab")
STEP = ("concrete", "steps_c4b18f", "#c4b18f")
PAVER = ("square_block", "court_a58874", "#a58874")
BLACK = ("concrete", "roof_595f63", "#595f63")
METAL = ("metal", "duct_c3cbc8", "#c3cbc8")
MATS = {"wall": BRICK, "trim": TRIM, "band": TRIM, "glass": GLASS, "frame": STEEL}
HALL = {
    **MATS,
    "wall": PALE,
    "sash": BRONZE,
    "fin": FIN,
    "tan": SLATE,
    "leaf": CRIMSON,
    "buff": BUFF,
    "white": WHITE,
}
FINS = 16
BARBERRY = ("leaf", "flower_4a3038", "#4a3038")
BLADES = tuple(("leaf", f"flower_{c}", f"#{c}") for c in ("8a9a4d", "b9a572"))
FIR = ("wood", "trim_33472f", "#33472f")
SIGN = (385.2, -130.6), (0.85, 0.527)  # its middle and the way it is read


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


def strip(w, s, wide, z0, z1, panes):
    """A narrow window in dark bronze, flush with the wall."""
    w.flat(s - wide / 2, s + wide / 2, z0, z1, "glass", 0.01)
    windows.frame(w, s - wide / 2, s + wide / 2, z0, z1, 0.03, 0.06, 1, panes, "sash", 0.05)


def tall(w, s, wide, foot=DOOR + 0.12):
    """Glass over both upper floors, a dark panel between them."""
    if foot < 43:
        strip(w, s, wide, foot + 0.55, 43.85, 2)
        w.flat(s - wide / 2, s + wide / 2, foot, foot + 0.55, "tan", 0.015)
    w.flat(s - wide / 2, s + wide / 2, 43.85, 44.95, "tan", 0.015)
    strip(w, s, wide, 44.95, ROOF - 0.7, 1)
    w.flat(s - wide / 2, s + wide / 2, 45.95, 46.02, "sash", 0.04)


def front(w):
    """The south side: the piers with a rib on each, the glass between them, and the doors."""
    pitch = (w.len - 0.6) / (FINS - 1)
    d0, d1 = STEPS[0] - 0.2, STEPS[1] + 0.2
    ways = []
    for k in range(FINS):
        s = 0.3 + pitch * k
        w.slab(s - 0.29, s + 0.29, DOOR - 0.1, ROOF - 0.6, 0.22, "fin")
        w.slab(s - 0.1, s + 0.1, DOOR - 0.1, ROOF - 0.6, 0.5, "fin", back=0.22)
        if k == FINS - 1:
            break
        s += pitch / 2
        if d0 + 0.5 < s < d1 - 0.5:
            tall(w, s, pitch - 0.58, 43.3)
            ways.append(s)
        else:
            tall(w, s, pitch - 0.58)
        if k % 2 == 0 and not d0 - 0.9 < s + pitch / 2 < d1 + 0.9:
            strip(w, s + pitch / 2, 2 * pitch - 0.7, COURT + 0.75, DOOR - 0.5, 1)
            w.flat(
                s + pitch / 2 - 0.04, s + pitch / 2 + 0.04, COURT + 0.75, DOOR - 0.5, "sash", 0.04
            )
    for k, s in enumerate(ways):  # dark doors outside, the two in the middle under red film
        half = (pitch - 0.58) / 2
        w.flat(s - half, s + half, DOOR + 0.02, 43.3, "sash", 0.012)
        w.slab(s - half + 0.05, s + half - 0.05, DOOR + 0.04, 43.1, 0.05, "sash")
        inner = k in (len(ways) // 2 - 1, len(ways) // 2)
        w.flat(s - half + 0.14, s + half - 0.14, DOOR + 0.2, 43.0, "leaf" if inner else "glass",
               0.055)  # fmt: skip
        w.slab(s + half - 0.2, s + half - 0.16, DOOR + 0.8, DOOR + 1.3, 0.12, "fin", back=0.05)


def walls(m):
    for i, a in enumerate(RING):
        b = RING[(i + 1) % len(RING)]
        w = Wall(m, a, b, HALL)
        w.flat(0, w.len, FOOT, COURT + 0.3, "trim")
        w.flat(0, w.len, COURT + 0.3, ROOF, "wall" if i == FRONT else "buff")
        if i == FRONT:
            front(w)
        elif w.len > 12:
            with m.inferred():
                for s in bays_of(w.len, 3.0)[0]:
                    tall(w, s, 1.1)
                    strip(w, s, 1.2, COURT + 1.4, DOOR - 0.45, 1)
                    for side in (-0.75, 0.75):
                        w.slab(s + side - 0.2, s + side + 0.2, DOOR, ROOF - 0.6, 0.2, "fin")
        w.slab(0, w.len, DOOR - 0.4, DOOR + 0.06, 0.12, "fin")
    slab = Polygon(RING).buffer(0.62, join_style="mitre")
    ring = list(slab.exterior.coords)[:-1]
    ring = ring if slab.exterior.is_ccw else ring[::-1]
    m.prism(ring, ROOF - 0.62, ROOF + 0.02, FIN, True)


def roof(m):
    for ring in ([RING[k] for k in (0, 1, 6, 7)], RING[2:6]):
        m.poly([(*p, ROOF + 0.03) for p in ring], BLACK)
    m.prism(HEAD, ROOF, TOP, BRICK, top=False)
    m.poly([(*p, TOP) for p in HEAD], BLACK)
    for a, b in zip(HEAD, HEAD[1:] + HEAD[:1], strict=True):
        bar(m, a, b, 0.15, TOP - 0.2, TOP + 0.1, TRIM, 0.05)
    for c, long, wide, top in MACHINES:
        m.box(c, E, (long, wide), ROOF, top, METAL)
    for wide, top, pts in DUCTS:
        for a, b in zip(pts, pts[1:], strict=False):
            bar(m, a, b, wide / 2, top - min(wide, 0.6), top, METAL, wide / 2)
        for p in pts if top - min(wide, 0.6) > ROOF + 0.25 else ():
            m.box(p, E, (0.05, 0.05), ROOF, top - 0.3, STEEL)


def entrance(m):
    """Thirteen rises to the landing, walls beside them, and the canopy over the door."""
    (e0, e1), rise = STEPS, (DOOR - WALK) / COUNT
    for k in range(COUNT):
        n0 = LANDING - k * TREAD
        n1 = 0.05 if k == 0 else n0 + TREAD
        m.prism([at(e0, n0), at(e1, n0), at(e1, n1), at(e0, n1)], FOOT, DOOR - k * rise, STAIR)
    end = LANDING - (COUNT - 1) * TREAD
    for e in (e0 - 0.1, e1 + 0.1):
        for d in (-0.12, 0.12):  # both faces of the sloping side wall
            f = [(*at(e + d, 0.05), FOOT), (*at(e + d, end), FOOT), (*at(e + d, end), WALK + 0.25),
                 (*at(e + d, LANDING), DOOR + 0.2), (*at(e + d, 0.05), DOOR + 0.2)]  # fmt: skip
            m.poly(f if d < 0 else f[::-1], BUFF)
        a, b = e - 0.12, e + 0.12
        m.poly([(*at(a, end), WALK + 0.25), (*at(b, end), WALK + 0.25),
                (*at(b, LANDING), DOOR + 0.2), (*at(a, LANDING), DOOR + 0.2)], TRIM)  # fmt: skip
        m.poly([(*at(a, LANDING), DOOR + 0.2), (*at(b, LANDING), DOOR + 0.2),
                (*at(b, 0.05), DOOR + 0.2), (*at(a, 0.05), DOOR + 0.2)], TRIM)  # fmt: skip
        m.poly([(*at(a, end), FOOT), (*at(b, end), FOOT), (*at(b, end), WALK + 0.25),
                (*at(a, end), WALK + 0.25)], TRIM)  # fmt: skip
    m.prism([at(e0 - 0.35, -2.55), at(e1 + 0.35, -2.55), at(e1 + 0.35, 0.05), at(e0 - 0.35, 0.05)],
            43.3, 43.75, WHITE, bottom=True)  # fmt: skip
    for k in range(4):  # the lamps in the slab over the doors
        c = at(e0 + 0.8 + 1.55 * k, -1.7)
        rim = [(c[0] + 0.13 * math.cos(t), c[1] + 0.13 * math.sin(t))
               for t in (-math.pi * i / 4 for i in range(8))]  # fmt: skip
        m.poly([(*p, 43.29) for p in rim], LIGHT)
    mid = (e0 + e1) / 2 + 0.6
    plate(Wall(m, at(mid - 1, -2.56), at(mid + 1, -2.56), HALL), 1.0, 43.62,
          ("COLLEGE HALL", "171 LIBERTY STREET"), 1.35, 0.55, 0.11)  # fmt: skip
    side = Wall(m, at(e0 - 0.22, 0.0), at(e0 - 0.22, -3.0), HALL)  # the door under the landing
    side.flat(0.5, 1.5, COURT + 0.02, COURT + 2.15, "sash", 0.012)
    side.flat(0.62, 1.38, COURT + 0.9, COURT + 2.0, "glass", 0.02)
    f = SimpleNamespace(m=m, at=at)
    middle = (e0 + e1) / 2
    for e in (e0 - 0.1, middle - 0.3, middle + 0.3, e1 + 0.1):  # rails of light steel
        for up in (0.55, 1.0):
            rod(f, (e, LANDING, DOOR + up), (e, end - 0.3, WALK + up), 0.025, RAIL)
        for k in range(5):
            n, z = LANDING + (end - LANDING) * k / 4, DOOR + (WALK - DOOR) * k / 4
            m.box(at(e, n), E, (0.022, 0.022), z - 0.2, z + 1.0, RAIL)
    for e in (e0 - 0.1, e1 + 0.1):
        for up in (0.4, 1.0):
            rod(f, (e, 0.0, DOOR + up), (e, LANDING, DOOR + up), 0.025, RAIL)


def sunken(m, z):
    """The court: its floor, the walls up to the ground round it, seats, tables and the fence."""
    ring = list(court().exterior.coords)[:-1]
    ring = ring if court().exterior.is_ccw else ring[::-1]
    west, east = [at(-3.9, -1.0), at(-3.9, -8.7), at(-0.05, -8.7), at(-0.05, -1.0)], [
        at(-0.05, -8.7), at(STEPS[0], -8.7), at(STEPS[0], 0.05), at(-0.05, 0.05)]  # fmt: skip
    for part in (west, east):
        m.poly([(*p, COURT) for p in part], PAVER)
    for a, b in zip(ring, ring[1:] + ring[:1], strict=True):
        m.poly([(*b, COURT), (*a, COURT), (*a, z(*a)), (*b, z(*b))], BUFF)
    turns = [math.pi + math.radians(-15 + 5 * k) for k in range(7)]
    edge = [r for r, _ in SEATS] + [BACK]
    point = lambda r, t: at(ROUND[0] + r * math.cos(t), ROUND[1] + r * math.sin(t))  # noqa: E731
    for (r, top), back, below in zip(SEATS, edge[1:], [COURT, 38.8, 39.2], strict=True):
        for t, u in zip(turns, turns[1:], strict=False):
            a, b, c, d = point(r, t), point(r, u), point(back, u), point(back, t)
            m.poly([(*b, below), (*a, below), (*a, top), (*b, top)], BUFF)
            m.poly([(*a, top), (*d, top), (*c, top), (*b, top)], TRIM)
            if back == BACK:
                m.poly([(*d, FOOT), (*c, FOOT), (*c, top), (*d, top)], BUFF)
        for t, way in ((turns[0], 1), (turns[-1], -1)):
            f = [(*point(back, t), FOOT), (*point(r, t), FOOT), (*point(r, t), top),
                 (*point(back, t), top)]  # fmt: skip
            m.poly(f[::way], TRIM)
    for c in TABLES:  # round tables of pale concrete, four bent seats round each
        rim = lambda r, t0, t1, n, c=c: [(c[0] + r * math.cos(t0 + (t1 - t0) * k / n),  # noqa: E731
                                          c[1] + r * math.sin(t0 + (t1 - t0) * k / n))
                                         for k in range(n + 1)]  # fmt: skip
        m.box(c, E, (0.2, 0.2), COURT, 39.05, TRIM, top=False)
        m.prism(rim(0.6, 0, 2 * math.pi, 16)[:-1], 39.05, 39.13, WHITE, bottom=True)
        for q in range(4):
            t0, t1 = math.pi / 2 * q + 0.25, math.pi / 2 * q + 1.32
            for k in range(3):
                a, b = (t0 + (t1 - t0) * (k + e) / 3 for e in (0, 1))
                m.prism([*rim(0.8, a, b, 1), *rim(1.12, b, a, 1)], 38.76, 38.83, WHITE, True)
            m.box((c[0] + 0.95 * math.cos((t0 + t1) / 2), c[1] + 0.95 * math.sin((t0 + t1) / 2)), E,
                  (0.08, 0.08), COURT, 38.76, TRIM, top=False)  # fmt: skip
    a, b = at(-3.9, -8.75), at(STEPS[0] - 0.3, -8.75)  # the low wall to the street, its coping
    low = min(z(*a), z(*b))
    bar(m, a, b, 0.15, low - 0.3, low + 0.32, BUFF)
    bar(m, a, b, 0.2, low + 0.32, low + 0.42, WHITE)


def planting(m, z):
    """Round box shrubs between the court and the sidewalk, evergreens toward the
    corner; grass and red barberry at the college's sign."""
    garden.bed(m, [at(-3.9, -9.75), at(8.8, -9.75), at(8.8, -8.95), at(-3.9, -8.95)], z)
    a, b = at(-3.5, -9.35), at(8.3, -9.35)
    for k in range(10):
        p = tuple(a[i] + (b[i] - a[i]) * k / 9 for i in (0, 1))
        garden.bush(m, p, z(*p) - 0.05, 0.42, 0.75)
    garden.hedge(m, (367.8, -124.9), (374.6, -125.5), z, 0.9, 0.9)
    for x, y, r, high in ((371.6, -128.6, 1.7, 7.0), (380.4, -123.4, 1.8, 8.0),
                          (384.6, -122.8, 1.5, 6.2)):  # fmt: skip
        garden.cypress(m, (x, y), z(x, y) - 0.1, r, high, FIR)
    (x, y), (ux, uy) = SIGN
    spot = lambda s, t: (x + ux * s + uy * t, y + uy * s - ux * t)  # noqa: E731
    for k in range(5):
        p = spot(-1.0 + 0.75 * k, 0.75 + 0.12 * (k % 2))
        garden.bush(m, p, z(*p) - 0.05, 0.52, 0.72, BARBERRY)
    for s, t in ((-2.3, 0.5), (-2.9, 0.0)):
        p = spot(s, t)
        garden.grass(m, p, z(*p), 0.95, 1.6, *BLADES)


def build(m, p):
    walls(m)
    roof(m)
    entrance(m)
    sunken(m, p.z)


def surround(m, p):
    sign(m, p.z, *SIGN)
    with m.inferred():
        planting(m, p.z)
