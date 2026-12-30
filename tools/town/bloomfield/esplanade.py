"""The Library Esplanade on Broad Street between the Children's Library and the Civic Center: its
paving with the fields of brown pavers, the round bed with the armillary sphere that the town's
school children gave in 1962 (Kenneth Lynch), and the granite monument before it. Places and sizes
in plan are from the 2020 aerial; the walking tour of the Historical Society names the sphere.
UNVERIFIED: the form and height of the sphere, the monument and the benches."""

import math

from forms import turned
from looks import material
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

PAVING = [
    [(-1.0, 31.0), (10.5, 31.0), (6.5, -16.0), (1.0, -15.5), (-5.0, -10.5), (-24.0, -10.5),
     (-26.0, -9.0), (-37.0, -7.5), (-39.0, -11.0), (-39.6, -31.5), (-43.0, -31.0), (-42.0, 9.0),
     (-41.0, 13.6), (-39.2, 13.4), (-38.6, 9.5), (-26.5, 6.0), (-23.0, 9.8), (-21.0, 9.6),
     (-19.0, 0.5), (-9.0, 0.6), (-4.2, 7.0), (-1.4, 9.0), (-1.4, 12.0)],
    [(-3.5, 16.0), (1.0, 15.6), (1.6, 21.6), (-3.0, 22.0)],  # the foot of the library's steps
]  # fmt: skip
BED, INNER, ROUND = (-9.3, -5.9), 2.1, 4.9
ISLAND = [(-33.5, -6.5), (-26.0, -7.5), (-24.2, -0.5), (-27.5, 0.0), (-33.0, -3.0)]  # a small tree
# fields of brown pavers: west, south, east, north
FIELDS = [
    (1.2, 26.4, 5.0, 29.6), (2.2, 20.0, 6.0, 24.6), (1.6, 12.0, 5.0, 16.8), (-2.4, 7.0, 1.2, 10.2),
    (1.2, 4.0, 4.2, 8.6), (-4.0, 3.2, -2.2, 4.6), (1.6, -10.8, 3.2, -2.4), (-1.0, -8.0, 1.6, -4.2),
    (-39.0, 2.0, -37.0, 5.4), (-34.0, 3.2, -29.4, 4.6),
]  # fmt: skip
PAVER = material("brick", "#6a5548")
GRANITE = ("", "stone_8f8d8a", "#8f8d8a")
BRONZE = ("metal", "trim_4f5a4a", "#4f5a4a")
LEAF = ("grass", "hedge_33452a", "#33452a")
WOOD = ("wood", "trim_6e4f38", "#6e4f38")
IRON = ("metal", "trim_1c1d1f", "#1c1d1f")
LIFT = 0.025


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
    x, y = BED
    z = p.z(x, y)
    # the low evergreen ring round the middle
    turned(m, BED, [(INNER + 2.5, z - 0.1), (INNER + 2.55, z + 0.32), (INNER + 2.3, z + 0.45),
                    (INNER + 0.3, z + 0.45), (INNER + 0.1, z + 0.3), (INNER + 0.1, z - 0.1)],
           LEAF, 32)  # fmt: skip
    turned(m, BED, [(INNER, z - 0.1), (INNER, z + 0.1), (0.0, z + 0.1)], GRANITE, 24)
    turned(m, BED, [(0.62, z), (0.62, z + 0.3), (0.42, z + 0.36), (0.36, z + 1.15), (0.5, z + 1.25),
                    (0.5, z + 1.4), (0.0, z + 1.4)], GRANITE, 16)  # fmt: skip
    r, up = 0.95, z + 1.4 + 1.05
    c, lean = (x, y, up), math.radians(90 - 40.8)  # the axis points to the pole star
    north = math.pi / 2
    hoop(m, c, r, 0.0, north, 0.1, BRONZE)  # horizon
    hoop(m, c, r - 0.03, math.pi / 2, 0.0, 0.1, BRONZE)  # meridian
    hoop(m, c, r - 0.06, lean, north, 0.16, BRONZE)  # equator
    hoop(m, c, r - 0.09, math.pi / 2, north, 0.06, BRONZE)
    hoop(m, c, r - 0.09, lean + math.radians(23.4), north, 0.08, BRONZE)  # ecliptic
    a = (0.0, math.sin(lean), math.cos(lean))
    tip, tail = ([c[k] + s * a[k] for k in range(3)] for s in (1.35, -1.25))
    for w in ((0.022, 0, 0), (0, 0, 0.022)):  # the arrow through it
        for s in (1, -1):
            quad = [
                [tail[k] - w[k] for k in range(3)],
                [tip[k] - w[k] for k in range(3)],
                [tip[k] + w[k] for k in range(3)],
                [tail[k] + w[k] for k in range(3)],
            ]
            m.poly(quad[::s], BRONZE)
    m.box((x, y), (1, 0), (0.05, 0.05), z + 1.4, z + 1.55, BRONZE)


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


def build(m, p):
    for f in FIELDS:
        field(m, p, *f)
    with m.inferred():
        armillary(m, p)
        z = p.z(-1.3, -1.0)  # the granite monument
        m.box((-1.3, -1.0), (0.996, -0.09), (1.5, 0.6), z - 0.2, z + 0.3, GRANITE)
        m.box((-1.3, -1.0), (0.996, -0.09), (1.15, 0.28), z + 0.3, z + 1.25, GRANITE)
        for x, y, way in ((-9.3, 0.0, 0), (-15.6, -5.0, math.pi / 2), (-24.0, 3.0, 0)):
            bench(m, p, (x, y), (math.cos(way), math.sin(way)))
