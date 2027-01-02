"""The library of Bloomfield's campus: two brick storeys over a basement, a ring of steep metal roof
round a flat one, three cross gables with raised copings, a low arched dormer over the street door
and a tower on the corner.

Every place and height is from the 2023 scan and the 2020 aerial. The sides to Oakland Avenue and
Liberty Street are as seen in the street (October 2021 to October 2026), their parts measured by
eye on photographs of the college: deep orange-red brick, thin pale lines at the eave and between
the storeys, wide double windows in dark green, the stone frame of the gable bays that goes on into
the gable, the tower's windows in one strip of stone, the brick portal with its deep lintel, five
steps with light grey rails, the sign on the lawn to the right of the walk. UNVERIFIED: the other
two sides, the wall behind the trees of Liberty Street, the sizes of windows and doors, where each
plant stands.
"""

import math
from types import SimpleNamespace

import garden
import windows
from collegehall import BLACK, MATS, STEP, TRIM, bar
from facade import Wall, bays_of
from forms import turned
from houseparts import rod
from looks import material
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
from signs import plate
from techcenter import STEEL

ID = "786603393"
KEY = "bloomfield_college_library"  # of its street door, which opens into rooms/college_library.py
# the frame: e to the east, n to the north, from the corner of the map's outline
O, E, N = (251.45, -186.55), (0.99637, -0.08511), (0.08511, 0.99637)  # noqa: E741
# the walls, anticlockwise from the south-west corner
RING = [(-0.45, -0.5), (14.0, -0.5), (14.0, -1.75), (23.0, -1.75), (23.0, -0.5), (23.9, -0.5),
        (23.9, 8.2), (22.8, 8.2), (22.8, 33.4), (23.9, 33.4), (23.9, 39.3), (18.0, 39.3),
        (18.0, 38.3), (15.5, 38.3), (15.5, 39.3), (6.9, 39.3), (6.9, 38.3),
        (-0.45, 38.3)]  # fmt: skip
TOWER = (18.0, 23.9, 33.4, 39.3)  # west, east, south, north
FOOT, DOOR, UPPER, DECK, RIM, RIDGE = 37.4, 40.65, 44.9, 49.12, 49.7, 53.25
OUT, IN = (0.5, 21.9, 0.5, 37.4), (4.0, 18.4, 4.0, 33.9)  # foot and top of the ring of slopes
HALF = 3.45  # half the width of a cross gable
SPIRE, CORNICE = (20.95, 36.35), 53.6
DORMER, WIDE = (22.3, 26.4), 3.4  # its front's middle, half its width
STREET = 8  # the wall from RING[8] to RING[9] is the tower's; RING[7] to RING[8] has the door
LANDING = (22.75, 25.1, 23.4, 29.6)
BED = [(22.75, 24.9, 8.2, 23.4), (23.85, 24.9, -0.5, 8.2), (22.95, 24.9, -2.1, -0.5)]
AREA = (6.9, 15.0, 39.3, 40.45)  # the sunken area before the basement
MACHINES = [
    (5.1, 7.7, 13.1, 22.2, 51.8),
    (5.1, 7.6, 23.0, 31.0, 51.45),
    (12.6, 15.3, 15.5, 25.3, 51.75),
]

BRICK = material("brick", "#b9674a")
ROOF = ("metal", "roof_b4bbb4", "#b4bbb4")
GREEN = ("metal", "trim_2a5a50", "#2a5a50")
LEAF = ("metal", "trim_23302e", "#23302e")
BLUE = ("glass", "window_blue", "#1f4a7c")
RAIL = ("metal", "trim_dfe2e4", "#dfe2e4")
STONE = ("concrete", "trim_e2dccd", "#e2dccd")
WHITE = ("plaster", "trim_efeee9", "#efeee9")
UNIT = ("metal", "duct_c3cbc8", "#c3cbc8")
CREAM = ("metal", "duct_f1ead8", "#f1ead8")
BRACE = ("metal", "trim_c9502f", "#c9502f")
FAN = ("metal", "trim_3b3f42", "#3b3f42")
WOOD = ("wood", "trim_cfae7c", "#cfae7c")
BLADES = [("grass", f"SW_foliage_{k}_bf", c)
          for k, c in (("blade", "#6f8443"), ("plume", "#c4b27c"))]  # fmt: skip
LAWN = ("grass", "city_lawn", "#4b5d2c")
LOOK = {
    **MATS,
    "wall": BRICK,
    "sash": GREEN,
    "stone": STONE,
    "trim": STONE,
    "leaf": LEAF,
    "glass": BLUE,
    "white": WHITE,
}
GABLES = (2, 5, 14)  # walls under a gable: a group of two by two in stone
LOWER, HIGH, CROWN = (41.55, 43.9), (45.75, 48.1), (49.9, 52.6)  # windows: foot, head
SLIM = 1.0  # half the width of the tower's windows
SEEN = (4, 5, 6, 7, 8, 9, 10, 11, 13, 14, 15)  # walls to the two streets


def at(e, n):
    return (O[0] + E[0] * e + N[0] * n, O[1] + E[1] * e + N[1] * n)


def flat(e0, e1, n0, n1):
    return [(e0, n0), (e1, n0), (e1, n1), (e0, n1)]


def footprint():
    parts = [RING, flat(*LANDING), flat(25.0, 26.3, *LANDING[2:]), flat(*AREA)]
    parts += [flat(*b) for b in BED]
    return unary_union([Polygon([at(*p) for p in q]) for q in parts]).buffer(0)


def plaza():
    """The paving as wide as the steps down to the sidewalk, and its arm to the north."""
    parts = ((26.2, 34.5, 22.6, 31.0), (26.4, 29.0, 30.9, 38.6))
    return unary_union([Polygon([at(*p) for p in flat(*q)]) for q in parts])


def green():
    """The lawn to the right of the walk, with the library's sign on it, and the lawn on the left
    up to the paving."""
    return unary_union([Polygon([at(*p) for p in flat(*q)])
                        for q in ((29.0, 32.4, 31.0, 38.6), (26.4, 34.3, 21.0, 22.6))])  # fmt: skip


def board(m, z):
    """LIBRARY on a white board with a curved head between two posts, near the building."""
    a, b = at(29.7, 31.5), at(29.7, 33.4)
    low = min(z(*a), z(*b))
    for p in (a, b):
        m.box(p, N, (0.07, 0.07), low - 0.2, low + 1.85, WHITE)
        m.box(p, N, (0.095, 0.095), low + 1.85, low + 1.9, WHITE, True)
        ball = ((0.0, 1.9), (0.075, 1.96), (0.075, 2.02), (0.0, 2.08))
        turned(m, p, [(r, low + h) for r, h in ball], WHITE, 8)
    for p, q in ((a, b), (b, a)):
        w = Wall(m, p, q, LOOK)
        plate(w, w.len / 2, low + 1.05, ("LIBRARY",), w.len - 0.24, 0.8, 0.19)


def solid(m, e0, e1, n0, n1, z0, z1, mat, bottom=False):
    m.prism([at(*p) for p in flat(e0, e1, n0, n1)], z0, z1, mat, bottom)


def face(m, pts, mat):
    m.poly([(*at(e, n), z) for e, n, z in pts], mat)


def edges():
    return zip(RING, RING[1:] + RING[:1], strict=True)


def framed(w, s0, s1, sills):
    """The pale stone of a gable bay: two uprights from the base into the gable, level pieces round
    the windows of both storeys, a strip between the two windows that goes on to the gable's point.
    `sills`: (foot, head) of the storeys."""
    mid = (s0 + s1) / 2
    for a, b, top in ((s0 - 0.4, s0, RIM + 0.35), (s1, s1 + 0.4, RIM + 0.35),
                      (mid - 0.25, mid + 0.25, RIDGE - 0.35)):  # fmt: skip
        w.slab(a, b, DOOR - 0.1, top, 0.06, "stone", under=False)
    edges = [DOOR - 0.1, *(z for q in sills for z in q), DECK - 0.55]
    for a, b in zip(edges[::2], edges[1::2], strict=True):
        w.slab(s0, s1, a, b, 0.05, "stone")


def pairs(w, holes):
    """The thick post between the two halves of each wide window."""
    for a, b, z0, z1 in holes:
        w.flat((a + b) / 2 - 0.07, (a + b) / 2 + 0.07, z0, z1, "sash", -0.09)


def walls(m, origin):
    for i, (a, b) in enumerate(edges()):
        if i in SEEN:
            side(m, i, a, b, origin)
        else:
            with m.inferred():
                side(m, i, a, b, origin)


def side(m, i, a, b, origin=(0.0, 0.0)):
    w = Wall(m, at(*a), at(*b), LOOK)
    tower = {a, b} <= {(e, n) for e in TOWER[:2] for n in TOWER[2:]}
    middles = bays_of(w.len, 3.9)[0] if w.len > 3.6 else []
    half = 1.3
    if i in GABLES:
        middles = [w.len / 2 - 1.55, w.len / 2 + 1.55]
    elif tower:
        middles, half = [w.len / 2] if w.len > 3 else [], SLIM
    door = i == STREET - 1
    s = DORMER[1] - a[1]  # the door's middle along its wall
    for z0, z1, foot, head in ((FOOT, DOOR, 38.6, 39.4), (DOOR, UPPER, *LOWER),
                               (UPPER, DECK + 0.1, *HIGH)):  # fmt: skip
        holes = [(q - half, q + half, foot, head) for q in middles]
        if z0 == FOOT:  # the basement shows only in the sunken area
            windows.row(w, z0, z1, holes if b == (6.9, 39.3) else [], (), (4, 1), False)
            continue
        if door:  # two double windows, one alone beside the tower
            holes = [(q - half, q + half, foot, head) for q in (4.9, 11.4)]
            one = [(s + 4.75, s + 5.95, foot, head)]
            front = [(s - 1.9, s + 1.9, DOOR + 0.02, 43.4)] if z0 == DOOR else []
            if z0 == UPPER:  # three wide ones over the portal
                holes += [(s + d - 0.95, s + d + 0.95, foot, head) for d in (-2.3, 0.0, 2.3)]
            windows.row(w, z0, z1, [*holes, *one], front, (4, 3), False,
                        way=(KEY, origin))
            pairs(w, holes)
            for a1, b1, *_ in front:  # the panes beside the doors are framed in green
                for p, q in ((a1, a1 + 0.93), (b1 - 0.93, b1)):
                    windows.frame(w, p, q, DOOR + 0.04, 43.4, -0.15, 0.11, 1, 3, "sash")
            continue
        windows.row(w, z0, z1, holes, (), (2 if tower else 4, 3), False)
        if not tower:
            pairs(w, holes)
        if i in GABLES and z0 == UPPER:
            framed(w, middles[0] - half, middles[1] + half, (LOWER, HIGH))
    line = lambda p, q: w.slab(p, q, UPPER - 0.1, UPPER + 0.1, 0.04, "stone")  # noqa: E731
    mid = w.len / 2
    if door:  # the band stops at the portal
        line(0, s - 3.65)
        line(s + 3.65, w.len)
    elif i in GABLES:
        line(0, middles[0] - half - 0.4)
        line(middles[1] + half + 0.4, w.len)
    elif tower and w.len > 3:  # one strip of stone from the foot to the cap round its windows
        for p, q in ((0, mid - SLIM - 0.45), (mid + SLIM + 0.45, w.len)):
            line(p, q)
        for k in (-1, 1):
            q = mid + k * (SLIM + 0.225)
            w.slab(q - 0.225, q + 0.225, DOOR - 0.35, CORNICE - 0.1, 0.06, "stone")
        for z0, z1 in ((DOOR - 0.35, LOWER[0]), (LOWER[1], HIGH[0]), (HIGH[1], CROWN[0]),
                       (CROWN[1], CORNICE - 0.1)):  # fmt: skip
            w.slab(mid - SLIM, mid + SLIM, z0, z1, 0.05, "stone")
        w.slab(0, w.len, FOOT, DOOR - 0.35, 0.05, "stone")
    else:
        line(0, w.len)
    w.flat(0, w.len, DOOR - 0.35, DOOR - 0.1, "stone", 0.02)
    if not tower:
        w.flat(0, w.len, DECK + 0.1, RIM, "wall")
        back = Wall(m, at(*b), at(*a), LOOK)
        back.flat(0, w.len, DECK, RIM, "wall", -0.3)
        parts = [(0, w.len)]
        if i in GABLES:
            parts = [(0, mid - HALF - 0.45), (mid + HALF + 0.45, w.len)]
        for p, q in parts:  # one thin pale line at the eave
            if q - p > 0.05:
                w.slab(p, q, RIM - 0.14, RIM + 0.03, 0.09, "stone", back=-0.34)


def slopes(m):
    """The flat roof and the ring of steep roof round it."""
    rim = Polygon(RING)
    for e0, e1, n0, n1 in ((-0.45, 22.8, -0.5, 38.3), (6.9, 15.5, 38.3, 39.3),
                           (14.0, 23.0, -1.75, -0.5), (22.8, 23.9, -0.5, 8.2)):  # fmt: skip
        assert rim.buffer(0.01).contains(box(e0, n0, e1, n1))
        face(m, [(*p, DECK) for p in flat(e0, e1, n0, n1)], BLACK)
    out, top = flat(*OUT), flat(*IN)
    for k in range(4):
        a, b, c, d = out[k], out[k - 3], top[k - 3], top[k]
        face(m, [(*a, DECK), (*b, DECK), (*c, RIDGE), (*d, RIDGE)], ROOF)
        face(m, [(*c, DECK), (*d, DECK), (*d, RIDGE), (*c, RIDGE)], ROOF)
    for e0, e1, n0, n1, top in MACHINES:
        machine(m, e0, e1, n0, n1, top)


def machine(m, e0, e1, n0, n1, top):
    """A long cream unit on a frame with red-orange braces, fans in its top at the north end."""
    solid(m, e0, e1, n0, n1, DECK + 0.45, top, CREAM, True)
    f, count = SimpleNamespace(m=m, at=at), max(2, round((n1 - n0) / 2.4))
    for e, out in ((e0, -0.06), (e1, 0.06)):
        for k in range(count + 1):
            n = n0 + 0.08 + (n1 - n0 - 0.16) * k / count
            m.box(at(e + out, n), E, (0.05, 0.05), DECK, top - 0.15, BRACE)
            if k < count:
                up = (DECK + 0.1, top - 0.3)[:: 1 if k % 2 else -1]
                rod(f, (e + out, n, up[0]), (e + out, n + (n1 - n0 - 0.16) / count, up[1]), 0.04,
                    BRACE)  # fmt: skip
    for a in (0.28, 0.72):
        for n in (n1 - 0.9, n1 - 2.1, n1 - 3.3):
            c = at(e0 + (e1 - e0) * a, n)
            m.prism(garden.ring_of(c, 0.42), top, top + 0.12, FAN)


def gable(m, foot, way, long):
    """A cross gable with its wall at `foot`, that runs back `long` along `way`."""
    side = (way[1], -way[0])

    def put(s, d, z):
        return (foot[0] + side[0] * s + way[0] * d, foot[1] + side[1] * s + way[1] * d, z)

    for s in (-HALF, HALF):
        f = [put(s, 0.3, DECK), put(s, long, DECK), put(0, long, RIDGE), put(0, 0.3, RIDGE)]
        face(m, f if s > 0 else f[::-1], ROOF)
    wide, high = HALF + 0.45, RIDGE + 0.55
    f = [(-wide, RIM - 0.1), (0, high), (wide, RIM - 0.1)]
    face(m, [put(s, 0.5, z) for s, z in f], BRICK)
    face(m, [put(s, 0.0, z) for s, z in f[::-1]], BRICK)
    for (s, z), (t, y) in zip(f, f[1:], strict=False):
        rim = [(s, z - 0.12), (t, y - 0.12), (t, y + 0.06), (s, z + 0.06)]
        face(m, [put(p, 0.56, q) for p, q in rim[::-1]], TRIM)
        face(m, [put(p, -0.06, q) for p, q in rim], TRIM)
        top = [(t, -0.06, y), (t, 0.56, y), (s, 0.56, z), (s, -0.06, z)]
        face(m, [put(p, d, q + 0.06) for p, d, q in top], TRIM)


def dormer(m):
    """The low wide dormer on the eave over the street door: a flat arch of glass with a thin dark
    edge, five fields of panes."""
    (e, n), sill, crown = DORMER, RIM + 0.02, 52.1
    rise = crown - sill - 0.25
    r = (WIDE**2 + rise**2) / (2 * rise)
    head = lambda t: crown - r + math.sqrt(max(0.0, r * r - t * t))  # noqa: E731
    back = lambda z: OUT[1] - (z - DECK) * (OUT[1] - IN[1]) / (RIDGE - DECK)  # noqa: E731
    steps = [WIDE * (k / 8 - 1) for k in range(17)]
    for a, b in zip(steps, steps[1:], strict=False):
        z, y, p, q = head(a), head(b), n + a, n + b
        face(m, [(e, p, DECK), (e, q, DECK), (e, q, sill), (e, p, sill)], GREEN)
        face(m, [(e, p, sill), (e, q, sill), (e, q, y), (e, p, z)], BLUE)
        face(m, [(e + 0.03, p, z - 0.12), (e + 0.03, q, y - 0.12), (e + 0.03, q, y),
                 (e + 0.03, p, z)], LEAF)  # fmt: skip
        face(m, [(e + 0.03, p, z), (e + 0.03, q, y), (back(y), q, y), (back(z), p, z)], ROOF)
    for k in range(1, 15):  # the bars between the panes, every third one thick
        t = WIDE * (k / 7.5 - 1)
        half = 0.05 if k % 3 == 0 else 0.018
        p, q, x, y = n + t - half, n + t + half, e + 0.025, head(abs(t) + half)
        face(m, [(x, p, sill), (x, q, sill), (x, q, y), (x, p, y)], GREEN)
    for z in (sill, sill + 0.75, sill + 1.5):
        long = math.sqrt(max(0.0, r * r - (z + 0.05 - crown + r) ** 2))
        long = min(long, WIDE)
        face(m, [(e + 0.025, n - long, z), (e + 0.025, n + long, z),
                 (e + 0.025, n + long, z + 0.045), (e + 0.025, n - long, z + 0.045)],
             GREEN)  # fmt: skip
    for s in (-WIDE, WIDE):
        z = head(s)
        f = [(e, n + s, DECK), (e, n + s, z), (back(z), n + s, z), (back(DECK), n + s, DECK)]
        face(m, f if s < 0 else f[::-1], ROOF)


def tower(m):
    """The tower's top storey and its light metal cap: a flared foot, steep sides, a flat top."""
    ring = flat(*TOWER)
    for i, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1], strict=True)):
        w = Wall(m, at(*a), at(*b), LOOK)
        mid = w.len / 2
        windows.row(w, DECK, CORNICE, [(mid - SLIM, mid + SLIM, *CROWN)], (), (2, 4), False)
        if i in (0, 3):  # the sides that begin over the roof
            for k in (-1, 1):
                q = mid + k * (SLIM + 0.225)
                w.slab(q - 0.225, q + 0.225, DECK, CORNICE - 0.1, 0.06, "stone")
        w.slab(0, w.len, CORNICE - 0.1, CORNICE + 0.03, 0.08, "stone")
    (e, n), foot = SPIRE, CORNICE + 0.03
    face(m, [(*p, foot) for p in flat(e - 3.12, e + 3.12, n - 3.12, n + 3.12)[::-1]], ROOF)
    lines = ((3.12, foot), (3.12, foot + 0.1), (2.55, foot + 0.35), (2.12, foot + 0.9),
             (1.8, foot + 1.8), (0.72, 60.6))  # fmt: skip
    for (p, z), (q, y) in zip(lines, lines[1:], strict=False):
        low, top = (flat(e - h, e + h, n - h, n + h) for h in (p, q))
        for k in range(4):
            face(m, [(*low[k], z), (*low[k - 3], z), (*top[k - 3], y), (*top[k], y)], ROOF)
    solid(m, e - 0.78, e + 0.78, n - 0.78, n + 0.78, 60.6, 60.75, ROOF, True)


def entrance(m, z):
    """The portal, the landing with its steps, the raised bed along the front, the sunken area."""
    e0, e1, n0, n1 = LANDING
    low, high, crown, front = 24.15, 28.65, 43.75, 23.72
    for a, b in ((22.75, low), (high, 30.05)):  # two broad piers of brick
        solid(m, 22.7, 23.85, a, b, FOOT, 45.5, BRICK)
        k = (a + b) / 2
        solid(m, 23.85, 24.0, k - 0.14, k + 0.14, 42.5, 43.25, WHITE, True)  # a lamp
        for h in (42.68, 42.9, 43.12):
            solid(m, 23.85, 24.01, k - 0.145, k + 0.145, h, h + 0.025, STEEL, True)
    half, mid, rise = (high - low) / 2, (low + high) / 2, 0.7
    arch = [(mid + half * t / 8, crown - rise * (t / 8) ** 2) for t in range(-8, 9)]
    for (a, x), (b, y) in zip(arch, arch[1:], strict=False):  # between them a shallow arch
        face(m, [(front, a, x), (front, b, y), (front, b, 45.5), (front, a, 45.5)], STONE)
        face(m, [(22.75, a, x), (22.75, b, y), (front, b, y), (front, a, x)], STONE)
        face(m, [(front + 0.03, a, x), (front + 0.03, b, y), (front + 0.03, b, y + 0.12),
                 (front + 0.03, a, x + 0.12)], TRIM)  # fmt: skip
    solid(m, 22.7, 23.9, 22.7, 30.1, 45.5, 45.62, STONE, True)
    mid = (n0 + n1) / 2
    for n in (n0 + 0.1, mid - 0.55, mid + 0.55, n1 - 0.1):  # light rails, a pair in the middle
        f = SimpleNamespace(m=m, at=at)
        low = z(*at(26.6, n))
        for up in (0.5, 0.95):
            rod(f, (e1 - 0.1, n, DOOR + up), (e1 + 1.3, n, low + up), 0.025, RAIL)
        for e, foot in ((e1 - 0.1, DOOR), (e1 + 1.3, low)):
            m.box(at(e, n), E, (0.03, 0.03), foot - 0.2, foot + 1.08, RAIL)
    solid(m, e0, e1, n0, n1, FOOT, DOOR, STEP)
    low = z(*at(26.6, (n0 + n1) / 2))
    count = 6
    for k in range(1, count):
        a = e1 + (k - 1) * 0.24
        solid(m, a, a + 0.24, n0, n1, FOOT, DOOR - k * (DOOR - low) / count, STEP)
    for a, b, c, d in BED:
        solid(m, a, b, c, d, FOOT, 40.2, TRIM)
        solid(m, a, b - 0.22, c + (0.22 if c < -2 else 0), d, 40.1, 40.24, LAWN)
    for (e, a), (_, b) in (((23.5, 8.8), (23.5, 22.2)), ((24.4, 0.4), (24.4, 7.8))):  # low hedges
        garden.hedge(m, at(e, a), at(e, b), lambda _x, _y: 40.2, 0.6, 0.65)
    a0, a1, b0, b1 = AREA
    face(m, [(*p, 37.55) for p in flat(*AREA)], STEP)
    for a, b in (((a0, b1), (a0, b0)), ((a1, b1), (a0, b1)), ((a1, b0), (a1, b1))):
        top = max(z(*at(*a)), z(*at(*b))) + 0.05
        face(m, [(*b, 37.5), (*a, 37.5), (*a, top), (*b, top)][::-1], TRIM)
        with m.inferred():
            count = max(1, round(math.dist(a, b) / 1.4))
            for k in range(count + 1):
                p = at(a[0] + (b[0] - a[0]) * k / count, a[1] + (b[1] - a[1]) * k / count)
                m.box(p, E, (0.03, 0.03), top - 0.1, top + 1.0, RAIL)
            bar(m, at(*a), at(*b), 0.03, top + 0.98, top + 1.04, RAIL)


def build(m, p):
    walls(m, p.d["origin"] if hasattr(p, "d") else (0.0, 0.0))
    slopes(m)
    gable(m, (18.55, -1.75), (0, 1), 5.75)
    gable(m, (23.9, 3.95), (-1, 0), 5.5)
    gable(m, (11.2, 39.3), (0, -1), 5.4)
    dormer(m)
    tower(m)
    entrance(m, p.z)


# e, n, height, crown, kind: small red-leaved trees on the south lawn, broad ones to Liberty Street
RED_TREES = [(29.4, 1.5, 4.8, 1.7), (30.6, 8.4, 5.2, 1.9), (29.2, 15.6, 4.6, 1.7)]
BROAD = [(0.5, 44.2, 13.5, 5.4, "PinOak"), (7.0, 45.2, 14.5, 5.8, "LondonPlane"),
         (13.6, 44.6, 13.0, 5.2, "SugarMaple"), (20.0, 45.4, 14.0, 5.6, "PinOak"),
         (26.6, 43.8, 12.5, 5.2, "LondonPlane")]  # fmt: skip
MULCH = [(-1.0, 41.4), (21.0, 41.4), (27.8, 42.0), (28.4, 45.6), (20.0, 47.0), (-1.0, 46.6)]


def surround(m, p):
    """The lawns: red-leaved trees and grasses on the south side of the steps, a bed of bark with
    broad trees and two wooden benches along Liberty Street."""
    kinds = p.d["kinds"]
    ours = Polygon([at(*q) for q in flat(-3.0, 37.5, 39.5, 49.0)])
    ours |= Polygon([at(*q) for q in flat(24.0, 37.5, -4.0, 40.0)])
    p.d["trees"] = [t for t in p.d["trees"] if not ours.contains(Point(t[:2]))]
    for e, n, high, r, kind in [*((*q, "RedMaple") for q in RED_TREES), *BROAD]:
        if kind in kinds:
            p.d["trees"].append([*at(e, n), high, r, kinds.index(kind)])
            if getattr(p, "props", None):
                p.props.hold(*at(e, n), 0.45)
    board(m, p.z)
    with m.inferred():
        garden.bed(m, [at(*q) for q in MULCH], p.z)
        for e, n in ((26.0, 21.6), (27.3, 21.9), (28.7, 21.6), (26.2, 19.4)):
            c = at(e, n)
            garden.grass(m, c, p.z(*c), 0.6, 0.85, *BLADES, 26)
        garden.hedge(m, at(26.0, 9.0), at(26.0, 18.4), p.z, 0.8, 0.6)
    for e in (8.4, 14.4):
        a, b = at(e - 0.9, 42.3), at(e + 0.9, 42.3)
        garden.bench(m, a, b, p.z(*a), WOOD, 1)
