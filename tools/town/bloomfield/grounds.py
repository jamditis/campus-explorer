"""The ground round Bloomfield's campus halls that the map lacks, read from the 2020 aerial: walks,
landings, the arched drive before Westminster Arts Center, and lawn where shadows were asphalt.
"""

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
    box(118.6, -183.9, 125.7, -173.6),  # Talbott Hall
    Polygon([(97.5, -287.2), (103.5, -286.3), (103.8, -290.0), (109.0, -294.8), (103.4, -299.0),
             (99.0, -297.0)]),
]  # fmt: skip
SHADOWS = [box(96.0, -226.0, 158.5, -131.0), box(78.0, -198.0, 88.0, -169.0),
           box(53.0, -190.0, 66.0, -179.0),
           box(90.0, -300.0, 173.5, -250.0)]  # fmt: skip


def plaza():
    middle, outer, inner = Point(DRIVE[0]), *DRIVE[1:]
    arch = middle.buffer(outer, 24).difference(middle.buffer(inner, 24))
    arch = arch.intersection(box(118, -295.5, 145, -280))
    lines = [LineString(c).buffer(w / 2, cap_style="flat", join_style="round") for w, c in WALKS]
    return unary_union([arch, *lines, *LANDINGS])


def green():
    """Where the plan has shadows of trees and halls as asphalt: it is lawn."""
    return unary_union(SHADOWS)
