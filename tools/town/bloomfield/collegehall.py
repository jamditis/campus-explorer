"""College Hall of Bloomfield (1968): sixteen piers of gray concrete across the south front with
dark glass between them from the door's floor to the roof, over a low storey; broad steps up to
four doors under a slab of concrete, and a sunken court of buff brick beside them. On Spruce Street
pairs of windows between plain panels of brick, over a low storey of glass in a concrete frame that
looks into a sunken strip behind a long low wall, and a door at each end.

Every place and height of the body, the steps, the court and the roof is from the 2023 scan and the
2020 aerial. The front, the court and the planting are from photographs of about 2012, a walk filmed
in September 2024 and the street in 2016, 2020 and 2021; the side to Spruce Street from the street
in September 2025. UNVERIFIED: the north and west sides (the rhythm of their windows is from the
air), the number of pairs on each side, how deep the strip is, the sizes of windows and doors, where
each plant stands, and the number of the front's windows (15 here, 16 counted on a picture).
"""

import math
from types import SimpleNamespace

import garden
import windows
from facade import Wall
from houseparts import rod
from looks import material
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from shapes import cdt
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
PLANTER = (0.9, 3.0), (-2.6, -1.1)  # of brick, with the bush in the middle of the court
TABLES = [(356.9, -125.1), (358.7, -125.2), (356.9, -127.3), (358.7, -127.4)]
PATH = [(341.0, -115.0), (341.3, -121.5), (342.5, -125.5), (345.2, -129.6), (346.5, -133.0)]
# machines on the roof: (middle, half as long, half as wide, top)
OPEN = (365.3, -91.6), (2.75, 1.5), 52.25  # the unit of open fans: middle, half sizes, top
MACHINES = [  # the first five are long, with fans on top
    ((358.3, -85.6), 2.7, 1.2, 50.28), ((378.9, -89.2), 2.5, 1.2, 50.35),
    ((353.1, -103.5), 2.7, 1.2, 50.26), ((377.3, -107.6), 2.5, 1.2, 50.25),
    ((378.6, -116.4), 2.3, 0.8, 50.3), ((363.1, -97.0), 1.1, 1.8, 51.3),
    ((368.6, -98.0), 1.8, 1.2, 51.3), ((372.4, -104.0), 1.7, 1.1, 52.13),
    ((359.2, -118.0), 0.5, 0.8, 50.3),
    ((369.4, -119.2), 0.5, 1.2, 50.0),
]  # fmt: skip
# ducts: (width, top, corners)
DUCTS = [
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
# thin pipes round the roof, two side by side
PIPES = [[(350.2, -86), (348, -113.6), (374.4, -116)], [(382.9, -90.5), (381.7, -113.5)]]
STALLS = [-76.4 - 2.66 * k for k in range(15)]  # lines of the stalls along the west wall

BRICK = material("brick", "#8e5b48")
PALE = ("concrete", "wall_a0a3a5", "#a0a3a5")
FIN = ("concrete", "wall_a8abac", "#a8abac")
BASE = ("concrete", "wall_c3bfb3", "#c3bfb3")  # the pale base, the frame of the low storey
TAN = ("concrete", "wall_b7ad9c", "#b7ad9c")  # the box on the roof
BAND = ("brick", "court_7e3f34", "#7e3f34")  # dark red, between the squares of the walk
SOIL = garden.MULCH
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
    "base": BASE,
    "grille": BRONZE,
}
FINS = 16
BARBERRY = ("leaf", "flower_4a3038", "#4a3038")
PALE_BLADES = tuple(("leaf", f"flower_{c}", f"#{c}") for c in ("a9a878", "dccfa8"))
BLADES = tuple(("leaf", f"flower_{c}", f"#{c}") for c in ("8a9a4d", "b9a572"))
LOOSE = ("leaf", "flower_66755a", "#66755a")  # the grey-green bush of the court
LIME = ("leaf", "flower_8d9a48", "#8d9a48")
BROWN = tuple(("leaf", f"flower_{c}", f"#{c}") for c in ("6b5440", "7d6a45"))
MAROON = ("leaf", "flower_5c2328", "#5c2328")
TRUNK = ("wood", "trim_5b4d42", "#5b4d42")
MAPLE = (376.6, -126.2)
SPRUCE = 6  # the wall to Spruce Street, from the corner of Liberty Street to the north
END, PITCH = 3.25, 5.55  # brick before the first pair of windows, about one pair to the next
STRIP = (4.2, 40.8, 2.0, 37.75)  # the sunken strip along it: from, to, how wide, its floor
FENCE = 3.2  # the long low wall before that strip
DOORS = [(2.3, 38.72), (42.75, 39.08)]  # on Spruce Street: middle, floor
SIGN = (385.2, -130.6), (0.85, 0.527)  # its middle and the way it is read


def at(e, n):
    x, y = RING[FRONT]
    return (x + E[0] * e + N[0] * n, y + E[1] * e + N[1] * n)


def spruce(s, out):
    """A place before the wall to Spruce Street."""
    a, b = RING[SPRUCE], RING[SPRUCE + 1]
    u = garden.along(a, b)
    return (a[0] + u[0] * s + u[1] * out, a[1] + u[1] * s - u[0] * out)


def strip_plan(inner=-0.05):
    s0, s1, wide, _ = STRIP
    return [spruce(s0, inner), spruce(s0, wide), spruce(s1, wide), spruce(s1, inner)]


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
    return unary_union([Polygon(RING), court(), steps(), Polygon(strip_plan())]).buffer(0)


def plaza():
    """The path round the west side, and the paving between the steps and the sidewalk."""
    n = LANDING - (COUNT - 1) * TREAD
    foot = [at(STEPS[0], n), at(STEPS[0], -12), at(STEPS[1], -12), at(STEPS[1], n)]
    yard = [spruce(41.0, -0.05), spruce(41.0, 4.6), spruce(45.6, 4.6), spruce(45.6, -0.05)]
    gate = [spruce(1.0, 3.6), spruce(1.0, 5.6), spruce(3.6, 5.6), spruce(3.6, 3.6)]
    return unary_union([LineString(PATH).buffer(0.65), *map(Polygon, (foot, yard, gate))])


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


def narrow(w, s, wide, z0, z1, panes):
    """A narrow window in dark bronze, flush with the wall."""
    w.flat(s - wide / 2, s + wide / 2, z0, z1, "glass", 0.01)
    windows.frame(w, s - wide / 2, s + wide / 2, z0, z1, 0.03, 0.06, 1, panes, "sash", 0.05)


def tall(w, s, wide, foot=DOOR + 0.12):
    """Glass over both upper floors, a dark panel between them."""
    if foot < 43:
        narrow(w, s, wide, foot + 0.55, 43.85, 2)
        w.flat(s - wide / 2, s + wide / 2, foot, foot + 0.55, "tan", 0.015)
    w.flat(s - wide / 2, s + wide / 2, 43.85, 44.95, "tan", 0.015)
    narrow(w, s, wide, 44.95, ROOF - 0.7, 1)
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
            narrow(w, s + pitch / 2, 2 * pitch - 0.7, COURT + 0.75, DOOR - 0.5, 1)
            w.flat(
                s + pitch / 2 - 0.04, s + pitch / 2 + 0.04, COURT + 0.75, DOOR - 0.5, "sash", 0.04
            )
    # one leaf between two piers each, hung at the left, as the walk of 2024 shows; dark doors
    # outside, the two in the middle under red film and a red notice on the pier between them
    between = (ways[len(ways) // 2 - 1] + ways[len(ways) // 2]) / 2
    w.slab(between - 0.14, between + 0.14, 42.25, 42.7, 0.53, "leaf", back=0.5)
    for k, s in enumerate(ways):
        half = (pitch - 0.58) / 2
        w.flat(s - half, s + half, DOOR + 0.02, 43.3, "sash", 0.012)
        w.slab(s - half + 0.05, s + half - 0.05, DOOR + 0.04, 43.1, 0.05, "sash")
        inner = k in (len(ways) // 2 - 1, len(ways) // 2)
        w.flat(s - half + 0.14, s + half - 0.14, DOOR + 0.2, 43.0, "leaf" if inner else "glass",
               0.055)  # fmt: skip
        w.slab(s + half - 0.2, s + half - 0.16, DOOR + 0.8, DOOR + 1.3, 0.12, "fin", back=0.05)


def pairs(length):
    """The middles of the pairs of windows along a side."""
    n = round((length - 2 * END) / PITCH)
    step = (length - 2 * END) / n
    return [END + step * (k + 0.5) for k in range(n)], step


def side(w, street):
    """A long side: pairs of tall windows with one strip of concrete between the two, then a plain
    panel of brick, small dark grilles in some of them."""
    mids, step = pairs(w.len)
    for k, s in enumerate(mids):
        for t in (-0.78, 0.78):
            tall(w, s + t, 1.14)
        w.slab(s - 0.19, s + 0.19, DOOR + 0.06, ROOF - 0.6, 0.2, "fin")
        if k % 3 == 1:
            for z in (41.75, 45.6):
                c = s + step / 2
                w.flat(c - 0.3, c + 0.3, z, z + 0.32, "grille", 0.015)
        if not street:
            for t in (-0.78, 0.78):
                narrow(w, s + t, 1.14, COURT + 1.4, DOOR - 0.45, 1)


def low_storey(w):
    """The ground floor to Spruce Street: a frame of pale concrete with dark glass in every bay."""
    s0, s1, _, floor = STRIP
    n = 13
    step = (s1 - s0) / n
    foot, head = floor + 0.55, DOOR - 0.5
    w.slab(s0, s1, floor, foot, 0.12, "base")
    w.slab(s0, s1, head, DOOR - 0.02, 0.2, "base")
    for k in range(n + 1):
        s = min(max(s0 + step * k, s0 + 0.2), s1 - 0.2)
        w.slab(s - 0.2, s + 0.2, foot, head, 0.2, "base")
        if k < n:
            a, b = s0 + step * k + 0.2, s0 + step * (k + 1) - 0.2
            w.flat(a, b, foot, head, "glass", 0.02)
            windows.frame(w, a, b, foot, head, 0.03, 0.06, 2, 1, "sash", 0.06)


def doors(w):
    """A door at each end of that side in a thick frame of concrete under a flat hood."""
    for k, (s, z) in enumerate(DOORS):
        half, head = (0.62, 0.95)[k], z + 2.2
        for t in (-1, 1):
            a, b = sorted((s + t * half, s + t * (half + 0.36)))
            w.slab(a, b, FOOT, head + 0.42, 0.42, "base")
        w.slab(s - half, s + half, head, head + 0.42, 0.42, "base")
        w.slab(s - half - 0.6, s + half + 0.6, head + 0.42, head + 0.66, 1.15, "base")
        w.slab(s - half, s + half, FOOT, z, 0.42, "base")
        w.flat(s - half, s + half, z, head, "sash", 0.03)
        leaves = [(s - half, s)] * k + [(s - half * (1 - k), s + half)]
        for a, b in leaves:
            w.slab(a + 0.05, b - 0.05, z + 0.03, head - 0.05, 0.07, "sash", back=0.03)
            w.flat(a + 0.17, b - 0.17, z + 0.95, head - 0.2, "glass", 0.08)
            w.flat(b - 0.14, b - 0.1, z + 0.85, z + 1.25, "fin", 0.09)


def walls(m):
    for i, a in enumerate(RING):
        b = RING[(i + 1) % len(RING)]
        w = Wall(m, a, b, HALL)
        high = DOOR if i in (1, 2) else COURT + 0.3  # the base of the set-back end is high
        w.flat(0, w.len, FOOT, high, "base")
        w.flat(0, w.len, high, ROOF, "wall" if i == FRONT else "buff")
        if i == FRONT:
            front(w)
        elif i == 1:  # one upright strip of dark windows beside the projecting part
            tall(w, w.len - 0.85, 1.2)
        elif i == SPRUCE:
            side(w, True)
            low_storey(w)
            doors(w)
        elif w.len > 12:
            with m.inferred():
                side(w, False)
        w.slab(0, w.len, DOOR - (0.02 if i == SPRUCE else 0.4), DOOR + 0.06, 0.12, "fin")
    band = list(Polygon(RING).buffer(-0.1, join_style="mitre").exterior.coords)[:-1]
    first = min(range(len(band)), key=lambda k: math.dist(band[k], RING[0]))
    turn = 1 if Polygon(band).exterior.is_ccw else -1
    band = [band[(first + turn * k) % len(band)] for k in range(len(band))]
    for i, a in enumerate(band):  # a flat pale band, a little higher over the middle part
        b, top = band[(i + 1) % len(band)], ROOF + (0.45 if i in (2, 3, 4) else 0.12)
        bar(m, a, b, 0.2, ROOF - 0.6, top, BASE, 0.2)
        bar(m, a, b, 0.24, top, top + 0.05, FIN, 0.24)


def tube(m, pts, r, z, mat, sides=8):
    """A round duct along `pts`, `z` the height of its middle, its bends mitred."""
    rows = []
    for k, p in enumerate(pts):
        ways = [garden.along(*q) for q in (pts[k - 1 : k + 1], pts[k : k + 2]) if len(q) == 2]
        n = [sum(-u[1] for u in ways), sum(u[0] for u in ways)]
        long = math.hypot(*n)
        n = [v / long for v in n]
        wide = 1 / max(0.35, n[0] * -ways[0][1] + n[1] * ways[0][0])
        rows.append([((p[0] + n[0] * r * wide * math.cos(t), p[1] + n[1] * r * wide * math.cos(t),
                       z + r * math.sin(t)), (n[0] * math.cos(t), n[1] * math.cos(t), math.sin(t)))
                     for t in (2 * math.pi * (j + 0.5) / sides for j in range(sides))])  # fmt: skip
    for a, b in zip(rows, rows[1:], strict=False):
        both = a + b
        faces = []
        for j in range(sides):
            i = (j + 1) % sides
            faces += [(j, i, sides + i), (j, sides + i, sides + j)]
        m.tris([p for p, _ in both], faces, mat, [n for _, n in both])
    m.poly([p for p, _ in rows[0]][::-1], mat)
    m.poly([p for p, _ in rows[-1]], mat)


def roof(m):
    for t in cdt(Polygon(RING)):
        m.poly([(*p, ROOF + 0.03) for p in t], BLACK)
    m.prism(HEAD, ROOF, TOP - 0.15, TAN, top=False)
    m.prism(HEAD, TOP - 0.15, TOP, BLACK)
    m.box(HEAD[2], E, (0.1, 0.1), ROOF, TOP - 0.2, TAN)
    for k, (c, long, wide, top) in enumerate(MACHINES):
        fans = k < 5
        m.box(c, E, (long, wide), ROOF + (0.3 if fans else 0), top - (0.12 if fans else 0), METAL,
              bottom=fans)  # fmt: skip
        for s in (-1, 1) if fans else ():
            m.box((c[0] + E[0] * s * (long - 0.4), c[1] + E[1] * s * (long - 0.4)), E,
                  (0.08, wide), ROOF, ROOF + 0.3, STEEL)  # fmt: skip
        for j in range(3) if fans else ():
            q = (c[0] + E[0] * (j * 1.05 - 1.6), c[1] + E[1] * (j * 1.05 - 1.6))
            fan(m, q, 0.42, top - 0.12, top)
    (c, (a, b), top) = OPEN  # a frame of steel with fifteen fans, open below
    m.box(c, E, (a, b), top - 0.9, top - 0.1, METAL, bottom=True)
    put = lambda e, n: (c[0] + E[0] * e + N[0] * n, c[1] + E[1] * e + N[1] * n)  # noqa: E731
    for e in (-a + 0.1, 0.0, a - 0.1):
        for n in (-b + 0.1, b - 0.1):
            m.box(put(e, n), E, (0.08, 0.08), ROOF, top - 0.9, STEEL)
    for i in range(5):
        for j in range(3):
            fan(m, put((i - 2) * 1.06, (j - 1) * 0.97), 0.42, top - 0.1, top)
    for wide, top, pts in DUCTS:
        r = min(wide, 0.62) / 2
        tube(m, pts, r, top - r, METAL)
        for p in pts if top - 2 * r > ROOF + 0.15 else ():
            m.box(p, E, (0.05, 0.05), ROOF, top - r, STEEL)
    for pts in PIPES:
        for d in (-0.16, 0.16):
            tube(m, [(x + d, y + d) for x, y in pts], 0.07, ROOF + 0.3, METAL, 6)
        for p, q in zip(pts, pts[1:], strict=False):
            for k in range(int(math.dist(p, q) / 3) + 1):
                u = garden.along(p, q)
                m.box((p[0] + u[0] * 3 * k, p[1] + u[1] * 3 * k), u, (0.05, 0.3), ROOF, ROOF + 0.25,
                      STEEL)  # fmt: skip


def fan(m, c, r, low, high):
    """A round fan on a machine: its ring, dark inside."""
    rim = [(c[0] + r * math.cos(t), c[1] + r * math.sin(t))
           for t in (2 * math.pi * k / 12 for k in range(12))]  # fmt: skip
    m.prism(rim, low, high, STEEL, top=False)
    m.poly([(*p, high) for p in rim], BLACK)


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
    mid = (e0 + e1) / 2  # over the pier between the two red doors
    plate(Wall(m, at(mid - 1, -2.56), at(mid + 1, -2.56), HALL), 1.0, 43.34,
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
    turns = [math.pi + math.radians(-15 + 3 * k) for k in range(14)]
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
    # low walls of brick with pale copings: to the street, and higher behind the seats
    street = min(z(*at(-3.9, -8.75)), z(*at(9, -8.75)))
    for a, b, top in (((-1.0, -8.75), (STEPS[0] - 0.3, -8.75), street + 0.32),
                      ((-4.05, -8.75), (-1.0, -8.75), 39.95), ((-4.05, -8.6), (-4.05, -1.0), 39.95),
                      ((-4.05, -0.9), (-0.1, -0.9), 39.6)):  # fmt: skip
        bar(m, at(*a), at(*b), 0.15, FOOT, top, BUFF, 0.15)
        bar(m, at(*a), at(*b), 0.2, top, top + 0.1, WHITE, 0.2)
    f = SimpleNamespace(m=m, at=at)
    for up in (0.45, 0.85):  # the rail of light steel on the wall to the street
        rod(f, (-0.7, -8.75, street + 0.42 + up), (4.4, -8.75, street + 0.42 + up), 0.022, RAIL)
    for k in range(4):
        m.box(at(-0.68 + 1.7 * k, -8.75), E, (0.022, 0.022), street + 0.4, street + 1.29, RAIL)
    (e0, e1), (n0, n1) = PLANTER
    for a, b in (((e0, n0), (e1, n0)), ((e1, n0), (e1, n1)), ((e1, n1), (e0, n1)),
                 ((e0, n1), (e0, n0))):  # fmt: skip
        bar(m, at(*a), at(*b), 0.13, COURT, COURT + 0.75, BUFF, 0.13)
        bar(m, at(*a), at(*b), 0.18, COURT + 0.75, COURT + 0.84, WHITE, 0.18)
    m.poly([(*at(*q), COURT + 0.7) for q in ((e0, n0), (e1, n0), (e1, n1), (e0, n1))], SOIL)
    for e, n, r, high in ((0.75, 0.8, 0.62, 2.0), (1.5, 0.95, 0.55, 1.7), (1.15, 0.5, 0.5, 1.4)):
        garden.cypress(m, at(e0 + e, n0 + n), COURT + 0.65, r, high, LOOSE, 9, 9)


def lane(m, z):
    """The sunken strip on Spruce Street: its floor and the walls that hold the ground."""
    ring, floor = strip_plan(), STRIP[3]
    m.poly([(*p, floor) for p in ring], TRIM)
    for a, b in zip(ring, ring[1:], strict=False):
        m.poly([(*b, floor), (*a, floor), (*a, z(*a) + 0.02), (*b, z(*b) + 0.02)], BASE)


def ramp(m, z):
    """The ramp from the sidewalk to the south door on Spruce Street, between low walls."""
    s, top = DOORS[0]
    far = 3.9
    q = [spruce(s - 0.75, 0.42), spruce(s - 0.75, 1.5), spruce(s + 0.75, 1.5),
         spruce(s + 0.75, 0.42)]  # fmt: skip
    m.prism(q, FOOT, top, STAIR)
    low = z(*spruce(s, far)) + 0.02
    a, b, c, d = (spruce(s - 0.75, 1.5), spruce(s - 0.75, far), spruce(s + 0.75, far),
                  spruce(s + 0.75, 1.5))  # fmt: skip
    m.poly([(*a, top), (*b, low), (*c, low), (*d, top)], STAIR)
    for t in (-0.87, 0.87):
        bar(m, spruce(s + t, 0.45), spruce(s + t, far), 0.12, FOOT, top + 0.5, BASE)
        bar(m, spruce(s + t, 0.45), spruce(s + t, far), 0.15, top + 0.5, top + 0.56, FIN)


def walk(m, z):
    """The walk to the steps: squares of pale concrete between bands of dark red brick, a low wall
    of brick on both sides."""
    n1, n0 = LANDING - (COUNT - 1) * TREAD, -10.95
    (e0, e1), count = STEPS, (4, 2)
    foot = lambda n: (z(*at((e0 + e1) / 2, n0)) + 0.03 - WALK) * (n1 - n) / (n1 - n0) + WALK  # noqa: E731
    cuts = []
    for lo, hi, k in ((e0, e1, count[0]), (n0, n1, count[1])):
        step = (hi - lo + 0.24) / k
        line = [lo]
        for i in range(k):
            line += [lo + step * (i + 1) - 0.24, lo + step * (i + 1)]
        cuts.append(line[:-1])
    for i, (a, b) in enumerate(zip(cuts[0], cuts[0][1:], strict=False)):
        for j, (c, d) in enumerate(zip(cuts[1], cuts[1][1:], strict=False)):
            m.poly([(*at(e, n), foot(n)) for e, n in ((a, c), (b, c), (b, d), (a, d))],
                   BAND if i % 2 or j % 2 else WHITE)  # fmt: skip
    for e in (e0 - 0.1, e1 + 0.1):
        bar(m, at(e, n0 + 0.4), at(e, n1), 0.14, WALK - 0.8, WALK + 0.38, BUFF)
        bar(m, at(e, n0 + 0.35), at(e, n1 + 0.05), 0.19, WALK + 0.38, WALK + 0.47, WHITE)


def planting(m, z):
    """Before the court a row of round shrubs, a low pale wall, a row of grasses and brown shrubs;
    low yellow-green shrubs along the end wall, a small dark-red maple; the plants at the sign."""
    garden.bed(m, [at(-3.9, -11.1), at(9.1, -11.1), at(9.1, -8.95), at(-3.9, -8.95)], z)
    for k in range(11):
        p = at(-3.4 + 1.18 * k, -9.4)
        garden.bush(m, p, z(*p) - 0.05, 0.42, 0.75)
    a, b = at(-3.9, -10.05), at(9.1, -10.05)
    low = min(z(*a), z(*b))
    bar(m, a, b, 0.14, low - 0.3, low + 0.34, WHITE)
    for k in range(15):
        p = at(-3.5 + 0.88 * k, -10.62 + 0.08 * (k % 2))
        if k % 3 == 1:
            garden.grass(m, p, z(*p), 0.42, 0.85, *BLADES, 24)
        else:
            garden.grass(m, p, z(*p), 0.5, 0.58 + 0.1 * (k % 2), *BROWN, 24)
    w = Wall(None, RING[5], RING[6], {})
    for k in range(7):
        p = w.at(0.7 + 1.12 * k, 0, 0.75 + 0.15 * (k % 2))[:2]
        garden.bush(m, p, z(*p) - 0.05, 0.5, 0.55 + 0.1 * (k % 3), LIME)
    for k in range(6):
        p = at(17.2 + 1.15 * k, -0.95)
        garden.bush(m, p, z(*p) - 0.05, 0.48, 0.6 + 0.1 * (k % 2), LIME)
    x, y = MAPLE
    m.box(MAPLE, E, (0.06, 0.06), z(x, y) - 0.1, z(x, y) + 1.5, TRUNK)
    crown = [(0, 0, 1.0, 1.15, 1.9), (0.7, 0.3, 0.9, 0.8, 1.3), (-0.6, 0.5, 0.85, 0.85, 1.35),
             (0.1, -0.75, 0.8, 0.8, 1.3)]  # fmt: skip
    for dx, dy, up, r, high in crown:
        garden.bush(m, (x + dx, y + dy), z(x, y) + up, r, high, MAROON)
    (x, y), (ux, uy) = SIGN
    spot = lambda s, t: (x + ux * s + uy * t, y + uy * s - ux * t)  # noqa: E731
    garden.bed(m, [spot(*q) for q in ((-4.6, -0.6), (-4.4, 1.5), (-1.0, 2.0), (2.6, 1.6),
                                      (2.6, -0.4))], z)  # fmt: skip
    for s, t in ((0.75, 0.85), (1.5, 0.65), (2.15, 0.9)):
        p = spot(s, t)
        garden.bush(m, p, z(*p) - 0.05, 0.4, 0.55, BARBERRY)
    p = spot(-1.75, 1.2)
    garden.grass(m, p, z(*p), 0.85, 1.55, *PALE_BLADES, 70)
    p = spot(-3.6, 0.35)
    garden.bush(m, p, z(*p) - 0.1, 1.15, 1.95)
    for k in range(14):
        p = spot(-0.9 + 0.5 * (k % 7), 1.35 + 0.24 * (k // 7) + 0.07 * math.sin(k * 2.1))
        garden.bush(m, p, z(*p) - 0.05, 0.24, 0.18 + 0.04 * (k % 3))


def trees(p):
    """A tall loose evergreen at the corner, a round broadleaf tree before the end wall, narrow
    evergreens close to the wall on Spruce Street."""
    kinds, around = p.d["kinds"], Polygon(RING).buffer(4.4)
    p.d["trees"] = [t for t in p.d["trees"]
                    if not around.contains(Point(t[:2])) or t[1] > -74]  # fmt: skip
    p.d["trees"] = [t for t in p.d["trees"] if math.dist(t[:2], (371.9, -129.2)) > 0.5]
    rows = [(387.3, -122.6, 12.8, 3.3, "WhitePine"), (381.6, -124.6, 6.6, 2.6, "HoneyLocust")]
    for k, high in enumerate((9.4, 11.0, 8.2, 10.3, 11.6, 9.0, 10.6)):
        rows.append((*spruce(6.4 + 5.1 * k + 0.6 * math.sin(k * 2.2), 2.62), high, 1.35,
                     "NorwaySpruce"))  # fmt: skip
    for x, y, high, r, kind in rows:
        if kind in kinds:
            p.d["trees"].append([x, y, high, r, kinds.index(kind)])
            if getattr(p, "props", None):
                p.props.hold(x, y, 0.45)


def build(m, p):
    walls(m)
    roof(m)
    entrance(m)
    sunken(m, p.z)
    lane(m, p.z)


def surround(m, p):
    sign(m, p.z, *SIGN, pier="left", tall=2.3)
    walk(m, p.z)
    ramp(m, p.z)
    s0, s1 = STRIP[0], STRIP[1] - 0.6  # the long low wall along the sidewalk
    for k in range(9):
        a, b = (spruce(s0 + (s1 - s0) * i / 9, FENCE) for i in (k, k + 1))
        low = max(p.z(*a), p.z(*b))
        bar(m, a, b, 0.14, low - 0.6, low + 0.2, BASE)
        bar(m, a, b, 0.13, low + 0.2, low + 0.56, BUFF)
        bar(m, a, b, 0.18, low + 0.56, low + 0.66, BASE)
    trees(p)
    with m.inferred():
        planting(m, p.z)
