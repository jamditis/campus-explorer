"""The ground round Bloomfield's campus halls that the map lacks, read from the 2020 aerial: walks,
landings, fields of brick, a drive, the arched drive before Westminster Arts Center, and lawn where
shadows were asphalt."""

from looks import material
from shapely import set_precision
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

# walks: (width, corners)
WALKS = [
    (1.8, [(123.4, -131.0), (123.4, -194.5)]),  # along the east side of the lawn
    (1.8, [(123.0, -159.6), (158.8, -160.0)]),  # before Clee Hall, to the sidewalk
    (1.6, [(58.0, -121.0), (55.6, -161.5)]),  # west of Seibert Hall
    (2.2, [(52.0, -184.2), (64.5, -184.4)]),  # to Knox Hall
    (1.5, [(84.2, -221.0), (87.2, -227.0)]),
    (1.4, [(83.0, -258.8), (92.0, -253.6)]),
    (1.2, [(109.0, -245.0), (115.0, -258.0)]),
    # round Westminster Arts Center
    (2.2, [(86.0, -277.8), (101.0, -271.4)]),
    (2.0, [(133.6, -271.0), (136.0, -273.0), (138.3, -275.4), (139.3, -278.7), (139.3, -282.0),
           (140.4, -284.6), (142.4, -286.3), (145.2, -286.4), (145.4, -293.5)]),
    (2.0, [(139.2, -281.8), (132.0, -285.5), (131.5, -287.5)]),
    (1.6, [(173.0, -278.2), (168.3, -279.3), (165.7, -281.2), (163.3, -283.8), (161.6, -285.2),
           (162.2, -291.5)]),
    # across the street
    (2.2, [(270.8, -113.0), (270.8, -126.0)]),
    (2.0, [(320.4, -119.0), (320.4, -128.5)]),
    (3.4, [(339.5, -143.0), (339.5, -152.0)]),  # to the gymnasium's steps
]  # fmt: skip
DRIVE = (131.5, -295.1), 9.4, 6.0  # the arched drive: middle, outer and inner radius
LANDINGS = [
    box(57.5, -163.5, 75.0, -160.0),  # Seibert Hall
    Point(64.5, -184.5).buffer(3.2),  # Knox Hall
    box(118.6, -184.5, 131.6, -173.4),  # Talbott Hall
    box(73.0, -166.0, 78.8, -163.6),  # between Seibert and Knox Halls
    Polygon([(145.0, -239.9), (169.0, -238.9), (170.3, -247.5), (147.5, -248.0), (145.5, -246.5)]),
    Polygon([(114.0, -206.2), (119.2, -207.4), (119.0, -213.2), (116.4, -213.0)]),  # library
    Polygon([(97.5, -287.2), (103.5, -286.3), (103.8, -290.0), (109.0, -294.8), (103.4, -299.0),
             (99.0, -297.0)]),
]  # fmt: skip
# flat fields of brick before Talbott Hall: west, south, east, north
BRICKS = [(119.0, -178.4, 121.7, -174.7), (119.0, -183.2, 121.7, -180.0),
          (124.5, -171.5, 127.2, -167.8)]  # fmt: skip
# the car park north of Seibert Hall and the drive along its quad side, up to the red wall
LOT = Polygon([(80.0, -121.6), (86.2, -121.9), (84.6, -126.0), (84.35, -131.0), (82.4, -156.0),
               (78.9, -157.0), (78.7, -153.4), (75.4, -153.4), (76.4, -139.1), (61.2, -137.7),
               (61.4, -126.6),
               (63.0, -125.4), (79.6, -126.0)])  # fmt: skip
PAVER = material("brick", "#8f6352")
LIFT = 0.025  # metres over the ground round them
SHADOWS = [
    box(53.0, -190.0, 66.0, -179.0),
    box(90.0, -300.0, 173.5, -262.0),
    box(122.6, -203.6, 128.8, -196.4),  # two trees
    # scraps of asphalt beside the walks: south of Seibert Hall, at the Center for Student Success
    box(55.0, -170.0, 80.0, -153.3),
    box(108.0, -218.0, 121.0, -204.0),
]


def plaza():
    middle, outer, inner = Point(DRIVE[0]), *DRIVE[1:]
    arch = middle.buffer(outer, 24).difference(middle.buffer(inner, 24))
    arch = arch.intersection(box(118, -295.5, 145, -280))
    lines = [LineString(c).buffer(w / 2, cap_style="flat", join_style="round") for w, c in WALKS]
    return unary_union([arch, *lines, *LANDINGS])


def green():
    """Where the plan still has beds, trees and shadows beside a hall as asphalt: it is lawn."""
    return unary_union(SHADOWS)


def redraw(d):
    """The car park in place of the survey's lawn and scraps."""
    new = LOT.difference(d["road"])
    for k in ("lawn", "yard", "pave", "stall"):
        d[k] = d[k].difference(new)
    d["lot"] = d["lot"].union(new)
    # on a grid of a millimetre: GEOS fails on the slivers that the cut leaves
    return {k: set_precision(v, 0.001) for k, v in d.items()}


def build(m, p):
    """The fields of brick, in pieces of about a metre so that they follow the ground."""
    for x0, y0, x1, y1 in BRICKS:
        xs, ys = (
            [a + (b - a) * k / round(b - a) for k in range(round(b - a) + 1)]
            for a, b in ((x0, x1), (y0, y1))
        )

        def at(x, y, z=LIFT):
            return x, y, p.z(x, y) + z

        for a, b in zip(xs, xs[1:], strict=False):
            for c, d in zip(ys, ys[1:], strict=False):
                m.poly([at(a, c), at(b, c), at(b, d), at(a, d)], PAVER)
        round_ = [(x, y0) for x in xs] + [(x1, y) for y in ys[1:]]
        round_ += [(x, y1) for x in xs[-2::-1]] + [(x0, y) for y in ys[-2::-1]]
        for a, b in zip(round_, round_[1:], strict=False):
            m.poly([at(*a, -0.1), at(*b, -0.1), at(*b), at(*a)], PAVER)
