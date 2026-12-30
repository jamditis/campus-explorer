"""Bloomfield's streets: which are for shopping, where cars stand and wires hang, the lamps of the
green, and in which order tools/town/props.py puts everything there. The kinds of lamp, bin and
tree are from photographs (tools/kit/CREDITS.md names the sources); UNVERIFIED is where each stands.
"""

import math
import sys

import furniture
import mesh
import props
import towngreen
from shapely.geometry import LineString, Point, Polygon

# the shopping streets: Broad Street to the green, Bloomfield Avenue, Washington Street, Glenwood
# Avenue and Franklin Street's new blocks
CENTER = Polygon([(-262, -480), (-235, -330), (-215, -205), (-160, -95), (-95, -95), (-20, -120),
                  (70, -165), (150, -225), (60, -330), (40, -470), (-60, -500)])  # fmt: skip
# slim young trees in the walks, as in the photographs of Franklin Street and Broad Street
YOUNG = [("RedMaple", 6.8, 1.5), ("RedMaple", 7.2, 1.6), ("HoneyLocust", 7.5, 2.1)]
# the street trees of Glen Ridge, the borough next door (2,952 trees, 2013), as no list of
# Bloomfield's own is public; the sugar maple also stands for the Norway maple, which the viewer
# cannot grow. Heights in metres that each kind is chosen for.
MIX = [
    ("PinOak", 20, 9, 99),
    ("RedMaple", 21, 0, 24),
    ("SugarMaple", 24, 8, 27),
    ("LondonPlane", 11, 12, 99),
    ("HoneyLocust", 7, 7, 24),
    ("Sweetgum", 3, 9, 27),
    ("TulipPoplar", 3, 16, 99),
    ("Cherry", 14, 0, 8.5),
    ("NorwaySpruce", 5, 8, 26),
    ("WhitePine", 2, 12, 26),
]
BUSY = {
    "Broad Street": 0.62,
    "Bloomfield Avenue": 0.6,
    "Washington Street": 0.7,
    "Glenwood Avenue": 0.6,
    "Franklin Street": 0.45,
    "Liberty Street": 0.5,
    "Belleville Avenue": 0.15,
    "Park Place": 0.5,
}
LIT = ("John F. Kennedy",)  # lamps of their own, no poles
BLACK = ("Bloomfield Avenue", "Glenwood Avenue")  # the signals there, by Street View of 2026
NO_PARKING = ("John F. Kennedy", "Municipal")


def parking(street, _q):
    """The share of the curb with a car at it (UNVERIFIED)."""
    if street["name"].startswith(NO_PARKING):
        return 0
    return BUSY.get(street["name"], 0.42)


def hydrant(street):
    return "hydrant_cream" if street == "Broad Street" else "hydrant"


def wired(name, q):
    """Whether a street has poles and wires: none round the green, whose photographs show none."""
    if name.startswith("John F. Kennedy"):
        return False
    return not (-30 < q[0] < 100 and -125 < q[1] < 300)


def green(x):
    """Lamps and bins beside the walks of the green."""
    n = 0
    for i, (wide, line) in enumerate(towngreen.WALKS):
        g = LineString(line)
        for k in range(int((g.length - 6) // 27) + 1):
            a, b = g.interpolate(6 + 27 * k), g.interpolate(6.5 + 27 * k)
            d = a.distance(b) or 1
            u, side = ((b.x - a.x) / d, (b.y - a.y) / d), 1 if (i + k) % 2 else -1
            off = (wide / 2 + 0.55) * side
            q = (a.x - u[1] * off, a.y + u[0] * off)
            turn = math.atan2(-u[0] * side, u[1] * side)
            if x.road.distance(Point(q)) < 0.5:  # a walk at the curb has its lamps on the lawn
                q = (a.x + u[1] * off, a.y - u[0] * off)
                turn += math.pi
                if x.road.distance(Point(q)) < 0.5:
                    continue
            n += x.put("lamp_walk", *q, turn, 0.4)
            if k % 3 == 1:
                n += x.put("bin_town", q[0] + u[0] * 1.6, q[1] + u[1] * 1.6, turn, 0.4)
    return n


def build(m, p, streets):
    x = p.props
    x.also(p.fronts)
    s = props.Streets(x, streets, sys.modules[__name__])
    count = {}
    for foot, to in furniture.corners(p):
        near = [
            r["name"] for r in streets["streets"] if LineString(r["line"]).distance(Point(to)) < 12
        ]
        kind = "signal_mast_black" if any(n.startswith(BLACK) for n in near) else "signal_mast"
        x.put(kind, *foot, math.atan2(to[1] - foot[1], to[0] - foot[0]), 0.4)
    for name, rule in (
        ("green", lambda: green(x)),
        ("bus stops", s.stops),
        ("corner signs", s.corner_signs),
        ("hydrants", s.hydrants),
        ("lamps", s.lamps),
        ("spots kept free", s.fronts),
        ("young trees", lambda: s.trees(YOUNG)),
        ("poles", s.poles),
        ("parkway lamps", s.parkway),
        ("shops", s.shops),
        ("small signs", s.small_signs),
        ("cars at the curb", s.parked),
        ("cars in lots", s.lots),
        ("drives", lambda: props.driveways(x, p)),
        (
            "yards",
            lambda: sum(props.yard(x, *h) for h in p.homes),
        ),
    ):
        count[name] = rule()
    count["yellow curb"] = s.paint(m, ("asphalt", "painted_street", mesh.ROAD["yellow"]))
    count["crossing plates"] = s.plates(m, ("concrete", "tactile_plate", "#8a3a2c"))
    s.string(m, props.kinds()["utility_pole"]["wires"], ("metal", "wire", "#25272a"))
    return count, len(x.rows)
