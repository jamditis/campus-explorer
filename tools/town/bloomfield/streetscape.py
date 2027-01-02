"""Bloomfield's streets: which are for shopping, where cars stand and wires hang, the lamps of the
green, and in which order tools/town/props.py puts everything there. The kinds of lamp, bin and
tree, and the spots named below, are from photographs (tools/kit/CREDITS.md names the sources);
UNVERIFIED is where each of the others stands.
"""

import json
import math
import sys
from pathlib import Path

import armnames
import avenuesigns
import broadstreet
import furniture
import glenridge
import mesh
import monument
import parkavenue
import props
import sixpoints
import streetpark
import towngreen
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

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
    ("AmericanBeech", 3, 12, 99),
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
# From photographs taken in the streets in 2018 and 2019 (tools/kit/CREDITS.md), places within 5 m:
# the heads and the masts of the signals, [(x, y, reach, kind)], the first that fits
SIGNALS = [
    (-165, -515, 30, "signal_mast_black"),
    (-371, 283, 30, "signal_mast_black"),  # dark green in truth
    (-545, 458, 30, "signal_mast_black"),  # the same
    (350, -480, 40, "signal_mast_black"),
    (0, -110, 30, "signal_mast_grey"),  # Liberty Street
    (17, -169, 40, "signal_mast_grey"),  # Franklin Street, at the round tower
    (210, -495, 30, "signal_mast_grey"),  # Montgomery Street
]
GOOSE = ["lamp_goose", "lamp_goose_banner", "lamp_goose_banner", "lamp_goose_basket"]
COBRA = ["lamp_cobra_banner", "lamp_cobra_banner", "lamp_cobra"]
POLES = {  # the side of a street with the wooden poles, as the way from the street to them
    "Franklin Street": (-0.8, -0.6),
    "Belleville Avenue": (0, -1),
    "Park Street": (0, -1),
    "State Street": (-1, 0),
}
# Austin Place: its poles from north to south, where the aerial of 2020 shows them at the west curb
AUSTIN = [
    ("utility_pole", (162.9, -133.4)),
    ("utility_pole_transformer", (160.3, -155.5)),
    ("utility_pole", (160.7, -184.2)),
    ("utility_pole_lamp", (160.9, -188.4)),  # at the drive, with three transformers
    ("utility_pole_lamp", (166.4, -228.4)),
    ("utility_pole_transformer", (168.6, -247.6)),
    ("utility_pole", (172.6, -273.4)),
]
THREE = 3  # the pole of the list with a row of three cans; before the front of Schweitzer Hall,
# between it and the next pole, no wires were seen
KNOWN = [  # kind, spot, metres from the curb, turn against the way to the street
    ("hydrant", (-6.0, -363.4), 0.65, 0),  # Six Points
    ("hydrant", (-15.6, -386.0), 0.65, 0),
    ("hydrant", (-51.5, -361.5), 0.65, 0),
    ("hydrant_cream", (22, 60), 0.65, 0),
    ("hydrant_cream", (35, 235), 0.65, 0),
    ("hydrant_cream", (63.5, -103), 0.65, 0),  # at the corner of Park Place and Liberty Street
    ("hydrant_cream", (-311, 202), 0.65, 0),  # at the drive of Christ Church
    ("hydrant", (88, -300), 0.65, 0),
    ("hydrant", (-119.5, -142), 0.65, 0),  # State Street at Bloomfield Avenue
    ("hydrant", (-160, 125), 0.65, 0),
    ("hydrant", (-38, 386), 0.65, 0),
    ("planter_town", (10, -415), 0.95, 0),
    ("flowerpot", (-305, 185), 0.95, 0),
    # before the Franklin Street Residence Hall, seen in the street in October 2026
    ("flowerpot", (8.5, -246.5), 0.95, 0),
    ("sign_crossing", (10.0, -236.0), 0.6, 0),
    ("bench", (12.0, -222.0), 0.95, 0),
    # before the parking deck on Lackawanna Place, as in street photographs of July 2018; how far
    # along the wall each one stands is UNVERIFIED by a few metres
    ("lamp_goose_banner", (-182.7, -428.5), 0.75, 0),
    ("hydrant", (-184.5, -422.7), 0.65, 0),
    ("lamp_goose_banner", (-187.2, -413.5), 0.75, 0),
    # the two at the corners of the passage to the court, which light its mouth
    ("lamp_goose", (-191.7, -398.6), 0.75, 0),
    ("lamp_goose", (-197.2, -380.3), 0.75, 0),
]
# that wall and the passage beside it, where no other lamp stands, and the two young trees on both
# sides of the wall's second lamp
DECK, CORNER = box(-200, -434, -178, -397), box(-212, -434, -178, -366)
DECK_TREES = [(-185.6, -418.9), (-188.9, -407.9)]
SHELTERS = [(16, -66), (160, -455), (85, -555)]
# stops whose shelter is drawn by hand; the last two have none (seen in October 2026)
OWN_SHELTERS = [streetpark.SHELTER, (-345, 262), (116, -538.7)]
PLAIN_CURBS = streetpark.CURBS  # grey stone, without the yellow paint
BARS = (-152, -90, 6)  # a crossing of bars beside the avenue: the round end of Venner Park
PADDLES = [(150, -510), (80, -285), (34, 235), (50, 350)]
# crossings of two lines and not of bars: beside Bloomfield Avenue, and round these spots
TWO_LINES = [(-114, -89, 8), (-165, -515, 30), (210, -495, 32), (27, 145, 10), (34, 219, 12)]
NO_PARKING = ("John F. Kennedy", "Municipal")
OWN_SIGNS = ("Park Avenue",)  # streets whose small signs are placed by hand


# the signs of the drivers who come to a corner, as seen in the street (props.py corner_signs)
def name_sign(at):
    """Bloomfield's brown name signs; the green ones of 2018 in Glen Ridge (armnames.LINE)."""
    return "sign_street_name_green" if armnames.in_glen_ridge(at) else "sign_street_name"


CORNERS = json.loads((Path(__file__).parent / "signs.json").read_text())["corners"]
# flashing lights seen there: the middle of the crossing, the way to which it shows red (degrees
# clockwise from north), the form, the corners with a mast (the ways to them from the middle)
BEACONS = [
    ((-83.3, 232.3), 102, "beacon_head", (327, 147)),  # Park Avenue and State Street
    ((-91.7, 134.9), 91, "beacon_head_two", (315, 135)),  # Park Street and State Street
    ((394.6, -143.4), 5, "beacon_head", ()),  # Spruce Street and Liberty Street: on a wire
]
# other signs seen beside the road: kind, spot, the way the driver looks who reads it
SEEN = [
    ("sign_school", (-67.5, 238.5), 282),  # Park Avenue at State Street
    ("sign_hump", (-103.0, 243.5), 282),
    # the crossing before Glen Ridge station: flashing signs at both ends, posts beside it
    ("sign_crossing_lamps", (-600.4, 401.4), 225),
    ("sign_crossing_lamps", (-594.0, 387.8), 45),
    *(
        ("post_flex", at, 45)
        for at in ((-601.6, 400.2), (-604.8, 397.0), (-589.6, 392.2), (-592.8, 389.0))
    ),
    ("lamp_double", (-606.4, 395.4), 45),  # at the corner of Darwin Place
]
STREETS = json.loads((Path(__file__).parent / "streets.json").read_text())["streets"]
AVENUE = [s["line"] for s in STREETS if s["name"] == "Bloomfield Avenue"]
LEFT = [(-53.7, -313.4), (-63.3, -295.8)]  # its young trees before the shops by the Leo building


def at_deck(row):
    return DECK.contains(Point(row[1:3]))


def parking(street, q):
    """The share of the curb with a car at it (UNVERIFIED)."""
    if street["name"].startswith(NO_PARKING):
        return 0
    if q[0] < -300 and 195 < q[1] < 285:  # no lane for them beside Christ Church
        return 0
    return BUSY.get(street["name"], 0.42)


def hydrant(street):
    return "hydrant_cream" if street == "Broad Street" else "hydrant"


def lamp(name, q, out):
    """(kinds, metres between them) of a street's lamps on the side `out`, or None."""
    if name == "Bloomfield Avenue" and -20 < q[1] < 65:  # plain before the Sacred Heart School
        return ["lamp_cobra"], 34
    if name == "Bloomfield Avenue" and 195 < q[1] < 285:  # plain grey ones beside Christ Church
        return ["lamp_cobra"], 34
    if name == "Bloomfield Avenue":  # dark posts with bell shades toward Glen Ridge
        return (["lamp_goose"], 30) if q[1] > 130 else (COBRA, 34)
    if name == "Municipal Plaza":
        return COBRA, 34
    if name == "Farrand Street":
        return ["lamp_cobra"], 36
    if name == "Lackawanna Place":
        return (GOOSE[:3], 20) if out[0] > 0.3 and not CORNER.contains(Point(q)) else None
    if name == "Broad Street" and broadstreet.lamp_here(q):
        return None
    if name == "Broad Street" and -90 < q[1] < 350:  # the side of the green
        return (["lamp_cobra"], 45) if out[0] > 0.3 else None
    if name == "Franklin Street":
        return (GOOSE[:3], 20) if q[1] > -235 and out[1] < 0 and CENTER.contains(Point(q)) else None
    return (GOOSE, 20) if CENTER.contains(Point(q)) else None


def crossings(p, d):
    """The crossings that are two white lines, with the stop line of the lane that comes to them, in
    place of the bars that the plan gives every crossing."""
    avenue = unary_union([LineString(s) for s in AVENUE])
    bars = [Polygon(r[0]) for r in p.d["white"]]
    groups = []
    for bar in bars:
        if not 1.3 < bar.area < 1.6:
            continue
        c, u = bar.centroid.coords[0], props.thin(bar)
        for g in groups:
            if any(math.dist(c, k) < 1.45 and abs(u[0] * v[0] + u[1] * v[1]) > 0.97 for k, v in g):
                g.append((c, u))
                break
        else:
            groups.append([(c, u)])
    away, lines = [], []
    lights = [Point(q) for q in p.d["signals"]]
    for g in groups:
        (x, y), u = g[0]
        at = [(c[0] - x) * u[0] + (c[1] - y) * u[1] for c, _ in g]
        mid = Point(sum(c[0] for c, _ in g) / len(g), sum(c[1] for c, _ in g) / len(g))
        if math.dist((mid.x, mid.y), BARS[:2]) < BARS[2]:
            continue
        if len(g) < 5 or (
            avenue.distance(mid) > 20
            and not any(math.dist((mid.x, mid.y), k[:2]) < k[2] for k in TWO_LINES)
        ):
            continue

        def flat(s0, s1, v0, v1, x=x, y=y, u=u):
            return Polygon(
                [
                    (x + u[0] * s - u[1] * v, y + u[1] * s + u[0] * v)
                    for s, v in ((s0, v0), (s1, v0), (s1, v1), (s0, v1))
                ]
            )

        a, b = min(at) - 1.6, max(at) + 1.6
        away.append(flat(a, b, -1.7, 1.7))
        lines += [flat(a, b, v - 0.15, v + 0.15) for v in (-1.4, 1.4)]
        light = min(lights, key=mid.distance)
        if light.distance(mid) < 25:
            out = lambda k: light.distance(Point(mid.x - u[1] * k, mid.y + u[0] * k))  # noqa: B023,E731
            way, half = (1 if out(9) > out(-9) else -1), (a + b) / 2
            # they drive on the right: on the +v side that is where u points away from
            ends = (a, half - 0.3) if way > 0 else (half + 0.3, b)
            lines.append(flat(*ends, *sorted((way * 2.7, way * 3.1))))
    asphalt = d["road"] | d["white"] | d["yellow"]
    d["white"] = d["white"].difference(unary_union(away))
    lines += lanes(d, unary_union([q.buffer(2.5) for q in away]), asphalt)
    d["white"] = d["white"].union(unary_union(lines).intersection(asphalt))
    return d


def lanes(d, away, asphalt):
    """The dashes between the two lanes each way of the avenue where the plan has one lane each way:
    3 m long and 12 m apart, not on crossings nor inside junctions."""
    out, core = [], asphalt.buffer(-5.9)  # where the roadway is wide enough
    other = [
        LineString(s["line"]).buffer(5)
        for s in STREETS
        if s["name"] and s["name"] != "Bloomfield Avenue"
    ]
    away = unary_union([away, *other])
    for row in AVENUE:
        line = LineString(row)
        if min(q[1] for q in row) > 0:
            continue  # the plan has its lanes
        for k in range(int(line.length // 12)):
            a, b = line.interpolate(12 * k + 3), line.interpolate(12 * k + 6)
            u = ((b.x - a.x) / 3, (b.y - a.y) / 3)
            for v in (-3.4, 3.4):
                dash = LineString([(q.x - u[1] * v, q.y + u[0] * v) for q in (a, b)]).buffer(
                    0.06, cap_style="flat"
                )
                if core.contains(a) and not dash.intersects(away):
                    out.append(dash)
    return out


def wired(name, q):
    """Whether a street has poles and wires by the rule: none on Austin Place, whose poles are
    listed (AUSTIN), none round the green, whose photographs show none."""
    if name.startswith(
        ("John F. Kennedy", "Bloomfield Avenue", "Municipal", "Farrand", "Lacka", "Austin Place")
    ):
        return False
    # the poles of the one are known (parkavenue.py), the other has steel lamps (broadstreet.py)
    if name in ("Park Avenue", "Broad Street"):
        return False
    if name == "Franklin Street" and q[1] > -262:  # nor before the residence hall
        return False
    if q[0] < -370 and 340 < q[1] < 530:  # nor before the two schools of Glen Ridge
        return False
    return not (-30 < q[0] < 100 and -125 < q[1] < 300)


def austin(s, m):
    """The poles of AUSTIN with their wires; the street gets no others (wired)."""
    row = []
    for k, (kind, q) in enumerate(AUSTIN):
        a, b = AUSTIN[max(k - 1, 0)][1], AUSTIN[min(k + 1, len(AUSTIN) - 1)][1]
        turn = math.atan2(b[1] - a[1], b[0] - a[0])
        if s.x.put(kind, *q, turn, 0.3):
            row.append((q, turn))
        if k == THREE:  # "wire": it hangs on the pole, which is no part of this mesh
            u, z = (math.cos(turn), math.sin(turn)), s.p.z(*q)
            grey = ("metal", "wire", "#9a9f9f")
            m.box((q[0] - u[1] * 0.3, q[1] + u[0] * 0.3), u, (0.95, 0.06), z + 9.05, z + 9.17,
                  grey, True)  # fmt: skip
            for way in (-0.68, 0, 0.68):
                c = (q[0] + u[0] * way - u[1] * 0.42, q[1] + u[1] * way + u[0] * 0.42)
                ring = Point(c).buffer(0.27, 3).exterior.coords[-2::-1]
                m.prism(ring, z + 9.17, z + 10.2, grey, True)
    s.wires += [q for q in zip(row, row[1:], strict=False) if q[0][0] != AUSTIN[THREE][1]]
    return len(row)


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


def young(s, x, p):
    """The young trees, but for Bloomfield Avenue, whose walks had none but two in December 2026,
    and the DECK."""
    n = sum(s.tree(*at, YOUNG) for q in DECK_TREES if (at := s.nearest(q, 14)))
    rows, trees = len(x.rows), len(p.d["trees"])
    n += s.trees(YOUNG)
    way = unary_union([LineString(q) for q in AVENUE]).buffer(16)
    way = way | DECK
    bare = lambda q: way.contains(Point(q)) and all(math.dist(q, k) > 4 for k in LEFT)  # noqa: E731
    keep = [r for r in x.rows[rows:] if r[0] != "grate_tree" or not bare(r[1:3])]
    gone = len(x.rows) - rows - len(keep)
    x.rows[rows:] = keep
    p.d["trees"][trees:] = [q for q in p.d["trees"][trees:] if not bare(q[:2])]
    return n - gone


def beacons(x, m):
    """The flashing lights over three crossings: a mast at each of two corners, its head over the
    middle of the road; the third hangs on a wire between two poles. They are lit, they do
    not flash."""
    n, soft = 0, x.walk.union(x.lawn)  # once: the whole town's
    for (cx, cy), red, kind, masts in BEACONS:
        turn = math.radians(90 - red)
        spots = [
            (math.sin(math.radians(a)), math.cos(math.radians(a))) for a in masts or (320, 140)
        ]
        feet = []
        for u in spots:
            far = next((k / 4 for k in range(16, 80)
                        if soft.contains(Point(cx + u[0] * k / 4, cy + u[1] * k / 4)
                                         .buffer(0.3))), None)  # fmt: skip
            if far is None:  # a crossing outside the squares that are built
                break
            foot = (cx + u[0] * (far + 0.3), cy + u[1] * (far + 0.3))
            feet.append(foot)
            if masts:
                x.put("beacon_mast", *foot, math.atan2(-u[1], -u[0]), 0.35, always=True)
                head = foot[0] - u[0] * 7, foot[1] - u[1] * 7
                x.put(kind, *head, turn, 0.0, always=True, on=foot)
                n += 2
            else:
                x.put("utility_pole", *foot, math.atan2(-u[1], -u[0]), 0.35, always=True)
        if not masts and len(feet) == 2:
            x.put(kind, cx, cy, turn, 0.0, always=True)
            n += 1
            top = x.p.z(cx, cy) + 6.62
            for foot in feet:
                a = (*foot, x.p.z(*foot) + 7.2)
                d = math.dist(foot, (cx, cy))
                v = ((cy - foot[1]) / d * 0.015, -(cx - foot[0]) / d * 0.015)
                for s in (1, -1):
                    m.poly([(a[0] + v[0] * s, a[1] + v[1] * s, a[2] - 0.015),
                            (cx + v[0] * s, cy + v[1] * s, top - 0.015),
                            (cx, cy, top + 0.015), (a[0], a[1], a[2] + 0.015)][::s],
                           ("metal", "wire", "#25272a"))  # fmt: skip
    return n


def build(m, p, streets):
    x = p.props
    x.also(p.fronts)
    for spot in streetpark.spots() + sixpoints.spots():
        x.hold(*spot)
    s = props.Streets(x, streets, sys.modules[__name__])
    count = {}
    for foot, to in furniture.corners(p):
        if (monument.AREA | sixpoints.AREA).contains(Point(foot)):
            continue  # their masts stand where they were seen
        if math.dist(to, broadstreet.JUNCTION) < 15:
            continue  # its masts are known (broadstreet.py)
        if math.dist(foot, streetpark.MAST[0]) < 3:
            continue
        kind = next((k for x0, y0, r, k in SIGNALS if math.dist(to, (x0, y0)) < r), "signal_mast")
        if x.put(kind, *foot, math.atan2(to[1] - foot[1], to[0] - foot[0]), 0.4):
            armnames.hang(m, p, foot, to)
    x.put("lamp_cobra", 27.2, -138.3, math.radians(190), 0.5)  # beside the way past the column
    for name, rule in (
        ("green", lambda: green(x)),
        (
            "Park Avenue",
            lambda: parkavenue.plant(s, m, p, ("asphalt", "painted_street", mesh.ROAD["yellow"])),
        ),
        ("Broad Street", lambda: broadstreet.plant(s, m, p)),
        ("Bloomfield Avenue's signs", lambda: avenuesigns.plant(m, p)),
        ("park at State Street", lambda: streetpark.plant(p)),
        ("six points", lambda: sixpoints.furnish(x)),
        ("Glen Ridge station", lambda: glenridge.plant(p)),
        ("bus stops", s.stops),
        ("flashing lights", lambda: beacons(x, m)),
        ("corner signs", s.corner_signs),
        ("signs seen", lambda: s.signs(SEEN)),
        ("known spots", lambda: s.known(KNOWN)),
        ("paddles", lambda: s.middle(PADDLES)),
        (
            "cemetery fence",
            lambda: s.border(
                "Belleville Avenue",
                (-250, 440, -120, 540),
                (0, 1),
                [("fence_iron", 2.4, 0.3), ("hedge", 2.0, 1.1)],
            ),
        ),
        ("park kept free", lambda: streetpark.keep(x)),
        ("hydrants", s.hydrants),
        ("lamps", s.lamps),
        ("spots kept free", s.fronts),
        ("young trees", lambda: young(s, x, p)),
        ("poles of Austin Place", lambda: austin(s, m)),
        ("poles", s.poles),
        ("parkway lamps", s.parkway),
        ("shops", s.shops),
        ("small signs", lambda: broadstreet.without(x, s.small_signs)),
        ("cars at the curb", s.parked),
        ("cars in lots", lambda: s.lots(0.23)),  # about 190 cars: a phone draws each one
        ("drives", lambda: props.driveways(x, p)),
        (
            "yards",
            lambda: sum(props.yard(x, *h) for h in p.homes),
        ),
    ):
        count[name] = rule()
    x.keep(lambda row: row[0] != "cafe_set" or not at_deck(row))  # no table before its blank wall
    count["yellow curb"] = s.paint(m, ("asphalt", "painted_street", mesh.ROAD["yellow"]))
    count["crossing plates"] = s.plates(m, ("concrete", "tactile_plate", "#8a3a2c"))
    s.string(m, props.kinds()["utility_pole"]["wires"], ("metal", "wire", "#25272a"))
    if s.lost:
        print("signs without a spot:", s.lost)
    return count, len(x.rows)
