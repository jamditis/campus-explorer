"""Knox Hall of Bloomfield's campus (1913): cream brick on a limestone base, six Ionic columns two
storeys high in a recess between two solid corners, a deep cornice that goes round, an attic storey
over it, and a low wing with a great window on the north side.

The outline is the plan's and the top the 2023 scan's. The front and the north side are read from
"Knox Hall BC jeh.jpg" of Wikimedia Commons (17 March 2010, CC0): its perspective is fixed by the
length of the front and the height of the roof. UNVERIFIED: the recess' depth, the south and east
sides, the low building behind (its height is from its shadow on the 2020 aerial), the roof's
machines, and the bushes, which are those of 2010.
"""

import math

import garden
import windows
from facade import Wall, bays_of
from forms import column
from looks import material
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from techcenter import GLASS

ID = "786595795"
# the main block, anticlockwise from its north-west corner; the wing to the north; the one behind
MAIN = [(66.45, -173.36), (64.29, -195.19), (79.47, -196.68), (81.03, -174.7)]
WING = [(77.24, -168.96), (70.63, -168.32), (70.1, -173.71), (76.71, -174.27)]
BEHIND = [(79.96, -191.62), (86.47, -192.27), (87.67, -180.2), (80.56, -179.51)]
BRICK = material("brick", "#d6cfb9")
STONE = ("concrete", "wall_d2cec3", "#d2cec3")
SHADE = ("concrete", "trim_a9a598", "#a9a598")
IRON = ("metal", "trim_2e3331", "#2e3331")
ROOF = ("roof", "roof_77756f", "#77756f")
UNIT = ("metal", "duct_c3cbc8", "#c3cbc8")
GLOBE = ("glass", "lamp_globe", "#f4f1e4")
MATS = {"wall": BRICK, "trim": STONE, "glass": GLASS, "iron": IRON, "shade": SHADE}
LOW, FLOOR, BEAM, CORNICE, ATTIC = 38.9, 41.67, 49.25, 50.2, 50.95
COPING, TOP, DECK = 53.05, 53.74, 53.2
CORNER, DEEP = 1.95, 1.15  # how long the solid corners are, how deep the recess
FIRST, PITCH = 2.47, 3.4  # the columns: the first from the corner, from one to the next
GROUND, UPPER, HIGH = (42.55, 45.15), (46.9, 48.9), (51.17, 52.75)  # the windows, foot and head


def footprint():
    f = Wall(None, *MAIN[:2], {})
    s = f.len / 2
    edge = [(-2.45, 0), (-2.45, 3.5)]
    steps = [f.at(s + a, 0, o)[:2] for a, o in [*edge, *((-a, o) for a, o in edge[::-1])]]
    return unary_union([Polygon(q) for q in (MAIN, WING, BEHIND, steps)]).buffer(0)


def plaza():
    return box(52.0, -185.4, 63.0, -183.2)


def pair(w, s, hole, wide=1.9, transom=None):
    """Two sash windows side by side in white wood; `transom`: the height of a bar under a row of
    panes. The wall leaves its hole."""
    z0, z1 = hole
    a, b, d = s - wide / 2, s + wide / 2, 0.14
    windows.reveal(w, a, b, z0, z1, d, "trim")
    w.flat(a, b, z0, z1, "glass", -d)
    out, top = 0.03 - d, transom or z1
    windows.frame(w, a, b, z0, z1, out, 0.07, 1, 1, "sash")
    w.flat(s - 0.08, s + 0.08, z0, z1, "sash", out + 0.02)
    w.flat(a, b, (z0 + top) / 2 - 0.03, (z0 + top) / 2 + 0.03, "sash", out)
    if transom:
        w.flat(a, b, transom - 0.07, transom + 0.07, "sash", out + 0.025)
    for q in (s - wide / 4, s + wide / 4):  # the thin bars of the upper sashes
        w.flat(q - 0.012, q + 0.012, (z0 + top) / 2, top, "sash", out)
    w.slab(a - 0.08, b + 0.08, z0 - 0.13, z0, 0.07, "trim")


def pierced(w, z0, z1, holes, mat="wall"):
    s = 0.0
    for a, b, foot, head in sorted(holes):
        w.flat(s, a, z0, z1, mat)
        w.flat(a, b, z0, foot, mat)
        w.flat(a, b, head, z1, mat)
        s = b
    w.flat(s, w.len, z0, z1, mat)


def hole(s, z, wide=1.9):
    return (s - wide / 2, s + wide / 2, *z)


def cornices(w):
    """The entablature, the cornice, the attic's coping and its parapet on one side."""
    for z0, z1, out in ((BEAM, 49.5, 0.1), (49.5, 49.75, 0.13), (49.75, 49.87, 0.2),
                        (49.87, CORNICE, 0.08)):  # fmt: skip
        w.slab(-out, w.len + out, z0, z1, out, "trim", ends=False)
    w.slab(-0.2, w.len + 0.2, CORNICE, 50.27, 0.2, "trim", ends=False)
    w.flat(-0.16, w.len + 0.16, 50.27, 50.49, "shade", 0.16)
    n = round(w.len / 0.3)
    for k in range(n):  # dentils
        s = w.len * (k + 0.5) / n
        w.slab(s - 0.085, s + 0.085, 50.29, 50.49, 0.28, "trim", back=0.16, under=False)
    w.slab(-0.45, w.len + 0.45, 50.49, 50.75, 0.45, "trim", ends=False)
    w.slab(-0.55, w.len + 0.55, 50.75, ATTIC, 0.55, "trim", ends=False)
    w.slab(-0.12, w.len + 0.12, COPING, COPING + 0.1, 0.12, "trim", ends=False)
    w.slab(-0.24, w.len + 0.24, COPING + 0.1, COPING + 0.25, 0.24, "trim", ends=False)
    w.slab(0, w.len, COPING + 0.25, TOP, 0.0, "trim", back=-0.35)
    for a, b in ((-0.08, 1.7), (w.len - 1.7, w.len + 0.08)):  # the corners stand a little higher
        w.slab(a, b, COPING + 0.25, TOP + 0.26, 0.08, "trim", back=-0.4)


def attic(w, columns, pairs=True):
    wide = 1.9 if pairs else 0.95
    pierced(w, ATTIC, COPING, [hole(s, HIGH, wide) for s in columns])
    for s in columns:
        if pairs:
            pair(w, s, HIGH)
        else:
            windows.window(w, hole(s, HIGH, 0.95), 1, 2, False)
    ends = [0.95, *((a + b) / 2 for a, b in zip(columns, columns[1:], strict=False)), w.len - 0.95]
    for s in ends if pairs else (0.95, w.len - 0.95):  # brick panels between them
        w.slab(s - 0.6, s + 0.6, ATTIC + 0.2, COPING - 0.12, 0.07, "wall")


def base(w):
    w.flat(-0.08, w.len + 0.08, LOW, FLOOR - 0.12, "trim", 0.08)
    w.slab(-0.14, w.len + 0.14, FLOOR - 0.12, FLOOR, 0.16, "trim", ends=False)


def front(m, ground):
    f = Wall(m, *MAIN[:2], {**windows.MATS, **MATS})
    inner = Wall(m, f.at(CORNER, 0, -DEEP)[:2], f.at(f.len - CORNER, 0, -DEEP)[:2], f.mats)
    base(f)
    for s0 in (0.0, f.len - CORNER):
        f.flat(s0, s0 + CORNER, FLOOR, BEAM, "wall")
        f.slab(s0 + 0.42, s0 + CORNER - 0.42, 47.0, 48.55, 0.06, "trim")
        f.flat(s0 + 0.52, s0 + CORNER - 0.52, 47.1, 48.45, "shade", 0.065)
        f.flat(s0 + 0.56, s0 + CORNER - 0.56, 47.14, 48.41, "trim", 0.07)
    for s, turn in ((CORNER, -1), (f.len - CORNER, 1)):
        q = [f.at(s, FLOOR, -DEEP), f.at(s, FLOOR), f.at(s, BEAM), f.at(s, BEAM, -DEEP)]
        m.poly(q[::turn], BRICK)
    a, b = CORNER, f.len - CORNER
    m.poly([f.at(a, FLOOR), f.at(b, FLOOR), f.at(b, FLOOR, -DEEP), f.at(a, FLOOR, -DEEP)], STONE)
    m.poly([f.at(a, BEAM, -DEEP), f.at(b, BEAM, -DEEP), f.at(b, BEAM), f.at(a, BEAM)], STONE)
    middles = [FIRST + PITCH * (k + 0.5) for k in range(5)]
    holes, over = [], []
    for k, s in enumerate(middles):
        q = s - CORNER
        over.append(hole(q, UPPER))
        holes.append((q - 0.8, q + 0.8, FLOOR, 44.95) if k == 2 else hole(q, GROUND))
    pierced(inner, FLOOR, 45.9, holes)
    pierced(inner, 45.9, BEAM, over)
    for k, s in enumerate(middles):
        q = s - CORNER
        pair(inner, q, UPPER)
        inner.slab(q - 1.05, q + 1.05, 45.9, 46.55, 0.05, "wall")  # the panel between the floors
        inner.slab(q - 0.14, q + 0.14, UPPER[1], UPPER[1] + 0.32, 0.07, "trim")
        if k != 2:
            pair(inner, q, GROUND, transom=44.35)
            inner.slab(q - 0.14, q + 0.14, GROUND[1], GROUND[1] + 0.5, 0.07, "trim")
            rail(f, s - PITCH / 2 + 0.42, s + PITCH / 2 - 0.42, FLOOR, -0.1)
            continue
        windows.entry(inner, (q - 0.8, q + 0.8, FLOOR + 0.02, 44.95), 0.12)
        for t in (-1.02, 0.8):
            inner.slab(q + t, q + t + 0.22, FLOOR, 45.1, 0.12, "trim")
        inner.slab(q - 1.2, q + 1.2, 45.1, 45.3, 0.3, "trim")
        peak = [(q - 1.2, 45.3), (q + 1.2, 45.3), (q, 45.62)]
        m.poly([inner.at(*c, 0.28) for c in peak], STONE)
        for t, turn in ((-1.2, 1), (1.2, -1)):
            top = [inner.at(q + t, 45.3, 0.28), inner.at(q, 45.62, 0.28), inner.at(q, 45.62, 0),
                   inner.at(q + t, 45.3, 0)]  # fmt: skip
            m.poly(top[::turn], STONE)
    for k in range(6):
        c = f.at(FIRST + PITCH * k, 0, -0.42)[:2]
        m.box(c, f.u, (0.5, 0.5), FLOOR, FLOOR + 0.16, STONE)
        column(m, c, 0.37, FLOOR + 0.16, BEAM - 0.14, STONE, 20)
        m.box(c, f.u, (0.5, 0.42), BEAM - 0.14, BEAM, STONE, True)
        for way in (-1, 1):  # the scrolls, round on the front
            scroll(m, f, FIRST + PITCH * k + way * 0.43, BEAM - 0.32, 0.19)
        m.box(c, f.u, (0.42, 0.38), BEAM - 0.3, BEAM - 0.14, STONE, True)
    cornices(f)
    attic(f, middles)
    stairs(f, ground)


def scroll(m, f, s, z, r):
    turns = [math.pi * k / 6 for k in range(12)]
    pts = [(s + r * math.cos(t), z + r * math.sin(t)) for t in turns]
    m.poly([f.at(a, b, 0.02) for a, b in pts], STONE)
    m.poly([f.at(s + (a - s) * 0.45, z + (b - z) * 0.45, 0.03) for a, b in pts], SHADE)
    for (a, b), (c, d) in zip(pts, pts[1:] + pts[:1], strict=True):
        m.poly([f.at(a, b, 0.02), f.at(c, d, 0.02), f.at(c, d, -0.84), f.at(a, b, -0.84)], STONE)


def rail(f, a, b, z, out):
    """A low iron rail with thin bars, seen from both sides."""
    for z0, z1 in ((z + 0.08, z + 0.12), (z + 0.72, z + 0.77)):
        f.slab(a, b, z0, z1, out + 0.02, "iron", back=out - 0.02)
    n = round((b - a) / 0.14)
    for k in range(n + 1):
        s = a + (b - a) * k / n
        f.slab(s - 0.01, s + 0.01, z + 0.1, z + 0.74, out + 0.01, "iron", out - 0.01, under=False)


def stairs(f, ground):
    """Broad steps to the door between two blocks with globe lamps, and their rails."""
    m, s = f.m, f.len / 2
    low = ground(*f.at(s, 0, 3.6)[:2])
    count, tread = 9, 0.33

    def solid(a, b, o, q, z0, z1, mat, under=False):
        c = f.at((a + b) / 2, 0, (o + q) / 2)[:2]
        m.box(c, f.u, ((b - a) / 2, (q - o) / 2), z0, z1, mat, under)

    solid(s - 1.5, s + 1.5, 0, 0.9, LOW, FLOOR, STONE)
    for k in range(1, count):
        o = 0.9 + (k - 1) * tread
        half = 1.5 if o < 1.5 else 2.4  # below the blocks they are broader
        solid(s - half, s + half, o - 0.02, o + tread, LOW, FLOOR - k * (FLOOR - low) / count,
              STONE)  # fmt: skip
    for way in (-1, 1):
        a, b = sorted((s + way * 1.5, s + way * 2.15))
        solid(a, b, 0, 1.56, LOW, FLOOR - 0.05, STONE)
        c = f.at((a + b) / 2, 0, 1.0)[:2]
        m.prism(garden.ring_of(c, 0.15), FLOOR - 0.05, FLOOR + 0.35, IRON)
        m.prism(garden.ring_of(c, 0.05), FLOOR + 0.35, FLOOR + 1.95, IRON)
        for (r, z), (q, y) in zip(BALL, BALL[1:], strict=False):
            low_, high = garden.ring_of(c, max(r, 0.001)), garden.ring_of(c, max(q, 0.001))
            z, y = FLOOR + 1.95 + z, FLOOR + 1.95 + y
            for k in range(8):
                quad = [(*low_[k - 1], z), (*low_[k], z), (*high[k], y), (*high[k - 1], y)]
                m.poly(quad, GLOBE)
    end = 0.9 + (count - 1) * tread
    for t in (-1.35, 1.35):
        for up in (0.45, 0.9):
            q = [f.at(s + t, FLOOR + up, 0.9), f.at(s + t, low + up, end),
                 f.at(s + t, low + up - 0.045, end),
                 f.at(s + t, FLOOR + up - 0.045, 0.9)]  # fmt: skip
            m.poly(q, IRON)
            m.poly(q[::-1], IRON)
        for o, z in ((0.9, FLOOR), ((0.9 + end) / 2, (FLOOR + low) / 2), (end, low)):
            solid(s + t - 0.02, s + t + 0.02, o - 0.02, o + 0.02, z - 0.2, z + 0.9, IRON)


BALL = [(0.08, 0.0), (0.17, 0.06), (0.2, 0.2), (0.17, 0.33), (0.08, 0.4), (0.0, 0.41)]


def side(m, a, b, blind=None):
    """A plain side: single windows, a wide one in the middle, the cornices of the front.
    `blind`: the stretch (s0, s1) of the ground floor that a wing covers."""
    w = Wall(m, a, b, {**windows.MATS, **MATS})
    base(w)
    mid = w.len / 2
    singles = [mid - 5.4, mid - 2.75, mid + 2.75, mid + 5.4]
    for z0, z1, z in ((FLOOR, 45.9, GROUND), (45.9, BEAM, UPPER)):
        ground = z0 == FLOOR and blind
        free = [s for s in singles if not ground or not blind[0] - 0.6 < s < blind[1] + 0.6]
        wide = [] if ground else [mid]
        pierced(w, z0, z1, [hole(s, z, 0.95) for s in free] + [hole(s, z, 2.0) for s in wide])
        for s in free:
            windows.window(w, hole(s, z, 0.95), 2, 2, False)
            w.slab(s - 0.12, s + 0.12, z[1], z[1] + 0.3, 0.06, "trim")
        for s in wide:
            pair(w, s, z, 2.0)
    cornices(w)
    attic(w, [*singles[:2], mid - 0.7, mid + 0.7, *singles[2:]], False)


def low_part(m, ring, skip, floor_top, great):
    """A low wing: brick on the base, an entablature, a parapet. `great`: its great windows."""
    band = floor_top - 1.5
    for i, a in enumerate(ring):
        if i == skip:
            continue
        w = Wall(m, a, ring[(i + 1) % 4], {**windows.MATS, **MATS})
        base(w)
        mid = w.len / 2
        if great:
            sizes = ((mid, 2.3), (mid - 1.7, 0.3), (mid + 1.7, 0.3))
            holes = [hole(s, (42.0, 44.45), wide) for s, wide in sizes]
            pierced(w, FLOOR, band, holes)
            for h, n in zip(holes, (6, 1, 1), strict=True):
                windows.window(w, h, n, 6, False)
        else:
            singles = [hole(s, (42.6, 44.4), 1.0) for s in bays_of(w.len, 3.0)[0]]
            pierced(w, FLOOR, band, singles)
            for h in singles:
                windows.window(w, h, 2, 2, False)
        w.slab(0, w.len, band, band + 0.25, 0.08, "trim")
        w.flat(0, w.len, band + 0.25, floor_top - 0.55, "trim", 0.03)
        w.slab(-0.3, w.len + 0.3, floor_top - 0.55, floor_top - 0.35, 0.3, "trim")
        w.slab(0, w.len, floor_top - 0.35, floor_top, 0.02, "wall", back=-0.3)
        w.slab(-0.05, w.len + 0.05, floor_top, floor_top + 0.06, 0.06, "shade", back=-0.35)
    m.poly([(*p, floor_top - 0.35) for p in ring], ROOF)


def building(m, ground):
    front(m, ground)
    side(m, MAIN[3], MAIN[0], (3.8, 11.0))
    low_part(m, WING, 2, 46.35, True)
    with m.inferred():
        side(m, MAIN[1], MAIN[2])
        w = Wall(m, MAIN[2], MAIN[3], {**windows.MATS, **MATS})
        base(w)
        columns = bays_of(w.len, 3.4)[0]
        for z0, z1, z in ((FLOOR, 45.9, GROUND), (45.9, BEAM, UPPER)):
            free = [s for s in columns if z0 > FLOOR or not 4.4 < s < 18.0]
            windows.row(w, z0, z1, [hole(s, z, 1.1) for s in free])
        cornices(w)
        attic(w, columns, False)
        low_part(m, BEHIND, 3, 45.9, False)
        for x, y in ((68.2, -190.1), (70.9, -189.2), (71.4, -185.5), (69.0, -181.7), (71.7, -182.3),
                     (71.9, -179.1), (78.1, -191.8), (75.0, -193.5)):  # fmt: skip
            m.box((x, y), (1.0, 0.0), (0.6, 0.6), DECK - 0.1, DECK + 0.9, UNIT)
    m.poly([(*p, DECK) for p in MAIN], ROOF)


def build(m, p):
    building(m, p.z)
    f = Wall(None, *MAIN[:2], {})
    for a, b in ((0.2, f.len / 2 - 2.7), (f.len / 2 + 2.7, f.len - 0.2)):
        garden.bed(m, [f.at(*q)[:2] for q in ((a, 0, 0), (a, 0, 2.3), (b, 0, 2.3), (b, 0, 0))], p.z)
    with m.inferred():
        for s, high in ((1.2, 1.3), (3.0, 1.1), (5.0, 1.2), (6.8, 1.4), (15.2, 1.3), (17.2, 1.0),
                        (19.2, 1.2), (21.0, 1.3)):  # fmt: skip
            at = f.at(s, 0, 1.3)[:2]
            garden.bush(m, at, p.z(*at) - 0.05, 0.5, high)
