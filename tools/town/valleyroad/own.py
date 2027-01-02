"""Valley Road beside the campus and north of it: houses alone (tools/town/neighbours.py)."""

OWN = {"s93_113", "s96_129"}  # parts of the Speech Building, which the campus has
REACH = 120.0  # metres from the road to a house that is drawn here: the two or three rows one sees
NEAR = 45.0  # and to one whose windows, porch and eaves have all their parts
# the road's middle on the map (OpenStreetMap), from the cemetery to the overpass
ROUTE = [
    *(
        (75, -77),
        (122, 15),
        (169, 107),
        (208, 181),
        (240, 258),
        (289, 369),
        (336, 480),
        (380, 589),
        (404, 646),
        (445, 746),
    ),
    *((471, 809), (487, 848), (512, 909), (545, 989), (589, 1087), (632, 1182), (671, 1291)),
]


def detail(shape):
    """How finely a house with a sloping roof is drawn (houses.py)."""
    from shapely.geometry import LineString

    return 2 if shape.distance(LineString(ROUTE)) < NEAR else 1
