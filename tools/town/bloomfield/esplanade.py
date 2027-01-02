"""The Library Esplanade on Broad Street between the Children's Library and the Civic Center as it
stands in October 2026: a court of pale slabs, the flat round lawn with the armillary sphere that
the town's school children gave in 1962 (Kenneth Lynch), the monument to the wars in Korea and
Vietnam, clock, flag, lamps, planters and the library's sign. Places and sizes in plan are from
the 2020 aerial. The hours on the library's sign are those of bplnj.org/hours-location (main
building, read January 2, 2027). UNVERIFIED: the sizes of what the aerial does not show, how the
hours stand on the sign."""

import math

import civic
import garden
import letters
from civic import laid
from forms import turned
from looks import material
from openings import Face
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

HOURS = (
    ("MONDAY, TUESDAY", "9 AM - 8 PM"),
    ("WEDNESDAY", "7 AM - 8 PM"),
    ("THURSDAY", "9 AM - 6 PM"),
    ("FRIDAY, SATURDAY", "9 AM - 5 PM"),
    ("SUNDAY", "CLOSED"),
)
PAVING = [
    [(-1.0, 31.0), (10.5, 31.0), (6.5, -16.0), (1.0, -15.5), (-5.0, -10.5), (-24.0, -10.5),
     (-26.0, -9.0), (-37.0, -7.5), (-39.0, -11.0), (-39.6, -31.5), (-43.0, -31.0), (-42.0, 9.0),
     (-41.0, 13.6), (-39.2, 13.4), (-38.6, 9.5), (-26.5, 6.0), (-23.0, 9.8), (-21.0, 9.6),
     (-19.0, 0.5), (-9.0, 0.6), (-4.2, 7.0), (-1.4, 9.0), (-1.4, 12.0)],
    [(-3.5, 16.0), (1.0, 15.6), (1.6, 21.6), (-3.0, 22.0)],  # the foot of the library's steps
]  # fmt: skip
BED, INNER, ROUND = (-9.3, -5.9), 2.1, 4.9
ISLAND = [(-33.5, -6.5), (-26.0, -7.5), (-24.2, -0.5), (-27.5, 0.0), (-33.0, -3.0)]  # a small tree
# the one field of coloured pavers, in the sidewalk near the lane: west, south, east, north
FIELDS = [(1.4, 26.6, 5.2, 30.0)]
PAVER = material("brick", "#8a6a58")
GRANITE = ("", "stone_8f8d8a", "#8f8d8a")
PALE = ("", "stone_b9b7b2", "#b9b7b2")
BRONZE = ("metal", "trim_3f6453", "#3f6453")  # green with age
MARBLE = ("", "stone_2f4a3f", "#2f4a3f")
VEIN = ("", "trim_a9bcb0", "#a9bcb0")
PLATE = ("metal", "trim_4a3a28", "#4a3a28")
GILT = ("", "trim_cfae62", "#cfae62")
BRICK = material("brick", "#a4604b")
CAP = ("", "stone_d3cdbf", "#d3cdbf")
WHITE = ("", "trim_f0eee8", "#f0eee8")
BLACK = ("metal", "trim_232425", "#232425")
CLOTH = ("", "trim_f4f3ef", "#f4f3ef")
IRON = ("metal", "trim_1c1d1f", "#1c1d1f")
WOOD = ("wood", "trim_6e4f38", "#6e4f38")
LIFT = 0.025
PLANTERS = [(-3.0, -11.6), (-2.8, 4.9)]


def plaza():
    holes = [Point(BED).buffer(ROUND, 12), Polygon(ISLAND)]
    return unary_union([Polygon(r) for r in PAVING]).difference(unary_union(holes))


def green():
    """The beds round it, which the plan has as yard."""
    beds = [Point(BED).buffer(ROUND, 12), Polygon(ISLAND),
            Polygon([(-39.0, 10.0), (-26.5, 6.4), (-22.8, 10.0), (-22.5, 13.0), (-38.8, 14.6)]),
            Polygon([(-21.0, 9.6), (-19.0, 0.5), (-9.0, 0.6), (-4.2, 7.0), (-4.0, 9.0)]),
            Polygon([(-38.8, -8.0), (-26.0, -9.5), (-24.5, -15.0), (-28.0, -44.0), (-39.4, -30.0)]),
            Polygon([(-24.0, -10.8), (-5.0, -10.8), (1.0, -16.0), (3.0, -34.0), (0.0, -45.0),
                     (-12.0, -45.0), (-26.0, -14.0)]),
            Polygon([(-6.0, 8.0), (-1.2, 9.0), (-1.0, 31.0), (-6.0, 37.0), (-22.0, 37.0),
                     (-22.0, 30.0), (-6.0, 30.0)])]  # fmt: skip
    return unary_union(beds)


def sheets():
    return unary_union([box(*f) for f in FIELDS])


def field(m, p, x0, y0, x1, y1):
    xs, ys = (
        [a + (b - a) * k / n for k in range(n + 1)]
        for a, b, n in ((a, b, max(1, round(b - a))) for a, b in ((x0, x1), (y0, y1)))
    )
    at = lambda x, y: (x, y, p.z(x, y) + LIFT)  # noqa: E731
    for a, b in zip(xs, xs[1:], strict=False):
        for c, d in zip(ys, ys[1:], strict=False):
            m.poly([at(a, c), at(b, c), at(b, d), at(a, d)], PAVER)


def hoop(m, c, r, tilt, turn, wide, mat, n=28):
    """A flat band `wide` metres broad bent to a ring of radius r round c; `tilt` leans its axis
    from the upright, `turn` is the way it leans."""
    ax = (math.sin(tilt) * math.cos(turn), math.sin(tilt) * math.sin(turn), math.cos(tilt))
    u = (-math.sin(turn), math.cos(turn), 0.0)
    v = (ax[1] * u[2] - ax[2] * u[1], ax[2] * u[0] - ax[0] * u[2], ax[0] * u[1] - ax[1] * u[0])

    def p(t, rad, side):
        ca, sa, o = rad * math.cos(t), rad * math.sin(t), side * wide / 2
        return tuple(c[k] + u[k] * ca + v[k] * sa + ax[k] * o for k in range(3))

    q = r - 0.025
    rim = ((r, -1), (r, 1), (q, 1), (q, -1))
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        for j in range(4):
            (r0, s0), (r1, s1) = rim[j], rim[(j + 1) % 4]
            m.poly([p(a, r0, s0), p(b, r0, s0), p(b, r1, s1), p(a, r1, s1)], mat)


def armillary(m, p):
    """The open sphere of green bronze, two metres wide, on a block of dark green marble over two
    round steps in the middle of the flat round lawn."""
    x, y = BED
    z = p.z(x, y)
    turned(m, BED, [(1.7, z - 0.2), (1.7, z + 0.17), (1.2, z + 0.171), (1.2, z + 0.34),
                    (0.0, z + 0.341)], GRANITE, 28)  # fmt: skip
    u = (0.996, -0.09)
    m.box(BED, u, (0.42, 0.42), z + 0.34, z + 1.3, MARBLE)
    m.box(BED, u, (0.48, 0.48), z + 1.3, z + 1.4, MARBLE, True)
    for k, (a, n) in enumerate(((u, (-u[1], u[0])), ((-u[1], u[0]), (-u[0], -u[1])),
                                ((-u[0], -u[1]), (u[1], -u[0])), ((u[1], -u[0]), u))):
        for i in range(3):  # its white veins
            s0, h0 = -0.36 + 0.22 * i + 0.05 * k, 0.42 + 0.12 * i
            pts = [(s0, h0), (s0 + 0.2, h0 + 0.3), (s0 + 0.24, h0 + 0.6)]
            for (s1, h1), (s2, h2) in zip(pts, pts[1:], strict=False):
                q = [(x + a[0] * s - n[0] * 0.424, y + a[1] * s - n[1] * 0.424, z + h)
                     for s, h in ((s1, h1), (s1 + 0.025, h1), (s2 + 0.025, h2), (s2, h2))]
                m.poly(q, VEIN)
                m.poly(q[::-1], VEIN)
    r, up = 1.0, z + 1.4 + 1.08
    c, lean = (x, y, up), math.radians(90 - 40.8)  # the axis points to the pole star
    north = math.pi / 2
    hoop(m, c, r, 0.0, north, 0.07, BRONZE)  # horizon
    hoop(m, c, r - 0.03, math.pi / 2, 0.0, 0.07, BRONZE)  # meridian
    hoop(m, c, r - 0.09, math.pi / 2, north, 0.05, BRONZE)
    hoop(m, c, r - 0.06, lean, north, 0.3, BRONZE)  # the broad slanted band
    a = (0.0, math.sin(lean), math.cos(lean))
    tip, tail = ([c[k] + s * a[k] for k in range(3)] for s in (1.45, -1.3))
    for w in ((0.022, 0, 0), (0, 0, 0.022)):  # the arrow through it
        for s in (1, -1):
            quad = [[tail[k] - w[k] for k in range(3)], [tip[k] - w[k] for k in range(3)],
                    [tip[k] + w[k] for k in range(3)], [tail[k] + w[k] for k in range(3)]]
            m.poly(quad[::s], BRONZE)
    for s0, s1, half in ((1.2, 1.5, 0.12), (-1.35, -1.05, 0.12)):  # its head and its feathers
        e, f = ([c[k] + s * a[k] for k in range(3)] for s in (s0, s1))
        tri = [(e[0] - half, e[1], e[2]), (e[0] + half, e[1], e[2]), tuple(f)]
        m.poly(tri, BRONZE)
        m.poly(tri[::-1], BRONZE)
    m.box((x, y), (1, 0), (0.05, 0.05), z + 1.4, z + 1.55, BRONZE)


U, V = (0.996, -0.09), (0.09, 0.996)  # toward Broad Street, and north along it
MATS = {"wall": BRICK, "cap": CAP, "plate": PLATE, "gilt": GILT, "dark": BLACK, "white": WHITE,
        "ink": BLACK, "glass": ("glass", "window", "#2b3640")}  # fmt: skip


def on(c, out, along):
    return (c[0] + U[0] * out + V[0] * along, c[1] + U[1] * out + V[1] * along)


def toward_street(m, c, half, out):
    """A wall that faces Broad Street, `half` its length each way of c."""
    return Face(m, on(c, out, -half), on(c, out, half), MATS)


def monument(m, p):
    """The granite block of the wars in Korea and Vietnam with its tall bronze plate, on a small
    floor of brick between tufts of tall grass, clipped bushes and pale stones."""
    c = (-1.4, -4.6)
    z = p.z(*c)
    floor = [on(c, a, b) for a, b in ((-1.2, -2.0), (1.6, -2.0), (1.6, 2.0), (-1.2, 2.0))]
    laid(m, p, floor, material("brick", "#a4604b"), 0.03)
    m.box(c, U, (0.36, 0.85), z - 0.2, z + 0.18, GRANITE)
    m.box(c, U, (0.26, 0.7), z + 0.18, z + 1.85, PALE)
    w = toward_street(m, c, 0.7, 0.26)
    w.slab(0.17, 1.23, z + 0.38, z + 1.7, 0.03, "plate")
    letters.write(w, "KOREAN AND", 0.085, 0.7, z + 1.55, "gilt", 0.035)
    letters.write(w, "VIETNAM WARS", 0.085, 0.7, z + 1.42, "gilt", 0.035)
    for k in range(12):  # the rows of names, not to be read
        for s in (0.45, 0.95):
            w.flat(s - 0.17, s + 0.17, z + 0.46 + 0.075 * k, z + 0.48 + 0.075 * k, "gilt", 0.034)
    straw, plume = ("grass", "BF_shrub_grass", "#7d8a4a"), ("grass", "BF_plume", "#c9b98c")
    for a, b in ((-0.6, -2.7), (-0.4, 2.7)):
        q = on(c, a, b)
        garden.grass(m, q, p.z(*q), 0.85, 1.7, straw, plume, 60)
    for b in (-1.65, 1.65):
        q = on(c, -0.5, b)
        garden.bush(m, q, p.z(*q), 0.42, 0.75, garden.HEDGE)
    for k in range(9):
        q = on(c, 1.0 + 0.25 * (k % 2), -2.9 + 0.72 * k)
        if abs(q[1] - c[1]) > 1.9:
            turned(m, q, [(0.24, p.z(*q) - 0.05), (0.2, p.z(*q) + 0.14), (0.0, p.z(*q) + 0.22)],
                   CAP, 6, k)  # fmt: skip


def street_clock(m, p):
    """The black iron clock on its fluted post: a square head with white dials."""
    c = (-30.5, 4.0)
    z = p.z(*c)
    turned(m, c, [(0.3, z - 0.1), (0.3, z + 0.35), (0.2, z + 0.45), (0.17, z + 0.95),
                  (0.1, z + 1.05), (0.075, z + 2.9), (0.13, z + 3.0),
                  (0.0, z + 3.01)], BLACK, 10)  # fmt: skip
    m.box(c, U, (0.36, 0.36), z + 3.0, z + 3.75, BLACK, True)
    m.box(c, U, (0.42, 0.42), z + 3.72, z + 3.8, BLACK, True)
    turned(m, c, [(0.42, z + 3.8), (0.12, z + 4.0), (0.05, z + 4.15), (0.0, z + 4.3)], BLACK, 4,
           math.atan2(U[1], U[0]) + math.pi / 4)  # fmt: skip
    dial = {"cut": BLACK, "pale": BLACK, "bronze": BLACK, "black": BLACK}
    for name, a in (("e", U), ("n", V), ("w", (-U[0], -U[1])), ("s", (-V[0], -V[1]))):
        t = (-a[1], a[0])
        o = (c[0] + a[0] * 0.36, c[1] + a[1] * 0.36)
        e, f = ((o[0] + t[0] * k, o[1] + t[1] * k) for k in (-0.36, 0.36))
        civic.dial(Face(m, e, f, dial), z + 3.37, name, 0.29, "esplanade")


def planter(m, p, c):
    z = p.z(*c)
    m.box(c, V, (1.7, 0.75), z - 0.2, z + 0.5, BRICK)
    m.box(c, V, (1.8, 0.85), z + 0.5, z + 0.6, CAP, True)
    m.box(c, V, (1.45, 0.5), z + 0.6, z + 0.62, garden.MULCH)


def sign(m, p):
    """The library's sign: a wall of brick with a low peaked top, a dark strip with white letters,
    a white board with the hours."""
    c = (-2.7, 9.0)
    z = p.z(*c)
    for way in (1, -1):
        a, b = on(c, 0.16 * way, -1.3 * way), on(c, 0.16 * way, 1.3 * way)
        w = Face(m, a, b, MATS)
        w.sheet(Polygon([(0, z - 0.2), (2.6, z - 0.2), (2.6, z + 1.65), (1.3, z + 1.95),
                         (0, z + 1.65)]), "wall")  # fmt: skip
        w.slab(0.2, 2.4, z + 1.22, z + 1.52, 0.03, "dark")
        letters.write(w, "BLOOMFIELD PUBLIC LIBRARY", 0.082, 1.3, z + 1.32, "white", 0.036)
        w.slab(0.35, 2.25, z + 0.35, z + 1.12, 0.03, "white")
        with m.inferred():
            letters.write(w, "LIBRARY HOURS", 0.075, 1.3, z + 0.99, "ink", 0.036)
            for k, (days, hours) in enumerate(HOURS):
                for text, end, way in ((days, 0.43, 1), (hours, 2.17, -1)):
                    s = end + way * letters.word(text, 0.058)[1] / 2
                    letters.write(w, text, 0.058, s, z + 0.87 - 0.11 * k, "ink", 0.036)
    for b in (-1.3, 1.3):
        k = 1 if b > 0 else -1
        w = Face(m, on(c, 0.16 * k, b), on(c, -0.16 * k, b), MATS)
        w.flat(0, 0.32, z - 0.2, z + 1.65, "wall")
    for b0, b1, h0, h1 in ((-1.38, 0, 1.63, 1.95), (0, 1.38, 1.95, 1.63)):
        for lift, turn in ((0.08, 1), (0.0, -1)):
            r = [(*on(c, -0.22, b0), z + h0 + lift), (*on(c, 0.22, b0), z + h0 + lift),
                 (*on(c, 0.22, b1), z + h1 + lift), (*on(c, -0.22, b1), z + h1 + lift)]
            m.poly(r[::turn], CAP)
        for o in (0.22, -0.22):
            r = [(*on(c, o, b0), z + h0), (*on(c, o, b1), z + h1), (*on(c, o, b1), z + h1 + 0.08),
                 (*on(c, o, b0), z + h0 + 0.08)]  # fmt: skip
            m.poly(r if o > 0 else r[::-1], CAP)


def tent(m, p):
    """The white tent with its pointed roof before the library, a blue barrel at each leg."""
    c = (-20.0, -4.6)
    z = p.z(*c)
    blue = ("", "trim_2c5da0", "#2c5da0")
    half = 1.55
    legs = [on(c, a * half, b * half) for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    for q in legs:
        m.box(q, U, (0.025, 0.025), z - 0.05, z + 2.3, WHITE)
        barrel = (c[0] + (q[0] - c[0]) * 1.2, c[1] + (q[1] - c[1]) * 1.2)
        turned(m, barrel,
               [(0.27, z), (0.29, z + 0.4), (0.27, z + 0.8), (0.0, z + 0.81)], blue, 10)
    for i in range(4):
        a, b = legs[i], legs[(i + 1) % 4]
        for r in ([(*a, z + 2.3), (*b, z + 2.3), (*c, z + 3.5)],
                  [(*a, z + 2.02), (*b, z + 2.02), (*b, z + 2.3), (*a, z + 2.3)]):  # fmt: skip
            m.poly(r, CLOTH)
            m.poly(r[::-1], CLOTH)


def bench(m, p, at, u):
    """A park bench of wooden slats on iron ends; `u` runs along it, its back is on the left."""
    p.props.hold(*at, 1.0)  # no lamp of the streetscape in its place
    z, n = p.z(*at), (-u[1], u[0])
    c = lambda s, t: (at[0] + u[0] * s + n[0] * t, at[1] + u[1] * s + n[1] * t)  # noqa: E731
    for t in (-0.2, -0.07, 0.06):
        m.box(c(0, t), u, (0.9, 0.055), z + 0.42, z + 0.46, WOOD, True)
    for k in range(3):
        m.box(c(0, 0.2 + 0.025 * k), u, (0.9, 0.018), z + 0.54 + 0.13 * k, z + 0.64 + 0.13 * k,
              WOOD, True)  # fmt: skip
    for s in (-0.82, 0.82):
        m.box(c(s, -0.2), u, (0.025, 0.025), z, z + 0.62, IRON)
        m.box(c(s, 0.2), u, (0.025, 0.025), z, z + 0.92, IRON)
        m.box(c(s, 0.0), u, (0.025, 0.22), z + 0.6, z + 0.64, IRON, True)


def trees(p):
    """One big tree of many stems right of the court, a very big maple at the brick building, a low
    red-leaved one in the left planter; none in the court itself."""
    d = p.d
    if "trees" not in d or getattr(p, "_esplanade", False):
        return
    p._esplanade = True
    court = Polygon([(-44.0, 7.0), (-24.0, 6.0), (-19.0, 0.6), (-9.0, 0.6), (3.0, 12.0),
                     (6.0, 30.0), (6.0, -15.0), (-24.0, -10.4), (-44.0, -9.0)])  # fmt: skip
    keep = [t for t in d["trees"] if not court.contains(Point(t[0], t[1]))
            and math.dist(t[:2], (-17.0, 4.9)) > 4 and math.dist(t[:2], (-28.1, -17.5)) > 6]
    kinds = d["kinds"]
    plane, maple = kinds.index("LondonPlane"), kinds.index("RedMaple")
    d["trees"] = [*keep, [-19.8, 5.6, 13.0, 5.4, plane], [-28.0, -14.5, 20.0, 8.0, maple],
                  [-3.0, -11.6, 3.6, 1.7, maple], [-29.0, -4.0, 5.4, 2.7, maple]]  # fmt: skip


def build(m, p):
    trees(p)
    for f in FIELDS:
        field(m, p, *f)
    with m.inferred():
        armillary(m, p)
        monument(m, p)
    street_clock(m, p)
    c = (-15.4, -5.4)  # the flag behind the sphere
    z = p.z(*c)
    turned(m, c, [(0.25, z - 0.1), (0.2, z + 0.2), (0.09, z + 0.25), (0.05, z + 9.5),
                  (0.0, z + 9.6)], WHITE, 10)  # fmt: skip
    civic.flag(m, c, z + 9.3, math.radians(35))
    for q in ((-23.0, -8.6), (-37.5, -6.2), (-37.0, 4.6), (-20.6, 0.4), (0.9, 3.4)):
        lamp(m, p, q)
    for q in PLANTERS:
        planter(m, p, q)
    sign(m, p)
    tent(m, p)
    q = (-24.6, -8.9)
    z = p.z(*q)
    turned(m, q, [(0.27, z), (0.3, z + 0.85), (0.24, z + 0.95), (0.0, z + 0.96)],
           ("metal", "trim_27493a", "#27493a"), 12)  # fmt: skip


def lamp(m, p, c):
    """A garden lamp with a round top on a slim black post."""
    if getattr(p, "props", None):
        p.props.hold(*c, 0.5)
    z = p.z(*c)
    turned(m, c, [(0.12, z - 0.1), (0.1, z + 0.25), (0.045, z + 0.32), (0.04, z + 3.0),
                  (0.1, z + 3.08), (0.0, z + 3.09)], BLACK, 8)  # fmt: skip
    turned(m, c, [(0.12, z + 3.08), (0.2, z + 3.25), (0.21, z + 3.4), (0.0, z + 3.41)],
           ("glass", "lamp_globe", "#f3eedf"), 10)  # fmt: skip
    turned(m, c, [(0.23, z + 3.4), (0.17, z + 3.52), (0.0, z + 3.58)], BLACK, 10)
