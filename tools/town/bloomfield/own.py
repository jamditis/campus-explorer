"""What is particular to Bloomfield (tools/town/build.py `own`): its two stations
(station.py, glenridge.py), its towers (landmarks.py), nine college buildings (techcenter.py,
westminster.py, collegehall.py, library.py, halls.py,
talbott.py, hall225.py, gymnasium.py), St. John's church (stjohns.py) and what the viewer needs
to know of it."""

import json
from datetime import date
from pathlib import Path

import broadbridge
import broadstreet
import brook
import churchgreen
import cityhall
import civic
import collegehall
import drives
import esplanade
import glenridge
import grounds
import gymnasium
import hall225
import halls
import landmarks
import library
import monument
import names
import noticeboard
import oldlibrary
import parkavenue
import parkchurch
import parkway
import policehq
import quad
import rails
import sacredheart
import sixpoints
import stallrows
import station
import stjohns
import streetlines
import streetpark
import streetscape
import talbott
import techcenter
import towngreen
import westminster
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

__all__ = ["streetscape"]
OWN = (
    station.OWN
    | glenridge.OWN
    | {techcenter.ID, westminster.ID, westminster.PORCH, collegehall.ID, library.ID}
    | quad.IDS
    | civic.IDS
    | {cityhall.ID, cityhall.REAR_TOWER}
    | {gymnasium.ID, stjohns.ID, hall225.ID}
    | {churchgreen.ID, oldlibrary.ID, parkchurch.ID, sacredheart.ID}
)
GROUND = {
    **sixpoints.GROUND,
    **streetpark.GROUND,
    "yard": ("asphalt", "drive_worn", "#66656a"),  # drives and yards (UNVERIFIED)
    "pave": ("concrete", "walk_squares", "#b5aa99"),  # pale concrete on the campus's photographs
    # weathered concrete, a little darker than the walk: seen on five streets in December 2026
    "kerb": ("concrete", "kerb", "#a79f91"),
}
FAR = {
    "mats": {"town": ("grass", "far_lawn", "#4b5d2c")},
    "walls": ["#d8d5cc", "#c9c1ae", "#a9b0b2", "#8f9a95", "#beb49a", "#8a5f50", "#93705a"],
    "more": (broadbridge,),
    "near": 160,  # metres from the plan's edge: paler houses with windows
    "pale": ["#d8d5cc", "#c9c1ae", "#b9bdbb", "#d3c8ae", "#a9b0b2", "#c4bca8", "#b9a58c"],
}
ORIGIN = (0.0, -7040.0)  # place.json
START = (40.0, -168.0), (27.0, -193.0)  # the corner by Knox Hall, before the round tower
# Bloomfield station's west side, where trains to New York stop: south of the station house, looking
# north along the platform, with the house on the right and the stairs' end ahead
PLATFORM = (
    (-200.0, -515.1),
    (-208.2, -486.3),
)
SUNK = {"setts"}  # ground that lies as low as the roadway
NEAR = 240  # metres from the route within which bars of windows and rails are drawn
CENTRE = (-212.0, -425.0)  # Bloomfield station
STATIONS = [("Bloomfield station", -212.0, -425.0), ("Glen Ridge station", -606.0, 422.0)]
# the township's name for it (bloomfieldtwpnj.com/DocumentCenter/View/965)
CROSSINGS = [("Six Points", -21.0, -355.0)]
PARKS = [("Bloomfield Town Green", 49.0, 30.0), ("The Glen", -482.3, 346.2)]  # as on the map
# one outline on the map holds the town hall and the police headquarters (cityhall.py), and the
# pool has none for its name. The town's name for the first is on bloomfieldtwpnj.com/m/faq, the
# second's stands on its front. With the radius of each.
HALLS = [("Bloomfield Town Hall", "building", 157.8, -549.5, 21.0),
         ("Bloomfield Police Headquarters", "building", 201.2, -535.2, 18.0),
         ("Glen Ridge Community Pool", "sports", -388.0, 87.0, 20.0)]  # fmt: skip
ROUTE = [(-212.0, -425.0), (-60.0, -330.0), (60.0, -190.0), (108.0, -189.0), (60.0, 10.0)]

# the streets' own levels (grades.py)
GRADES = json.loads(Path(__file__).with_name("grades.json").read_text())["streets"]

# Toney's Brook between its walls, from the scan of 2023, and the pools of the map
WATER = json.loads(Path(__file__).with_name("water.json").read_text())

# those of the modules below that draw all of their footprint themselves (build.uncovered)
BUILT = (techcenter, westminster, hall225, stjohns, churchgreen, oldlibrary, parkchurch,
         sacredheart, civic, cityhall)  # fmt: skip


def holes():
    return (
        station.holes()
        | techcenter.footprint()
        | westminster.footprint()
        | collegehall.footprint()
        | library.footprint()
        | quad.footprint()
        | gymnasium.footprint()
        | stjohns.footprint()
        | hall225.footprint()
        | churchgreen.footprint()
        | oldlibrary.footprint()
        | parkchurch.footprint()
        | sacredheart.footprint()
        | civic.footprint()
        | cityhall.footprint()
        | policehq.footprint()
        | brook.footprint(WATER["brook"])
        | unary_union([Polygon(r) for r in WATER["pools"]])
    )


def raised():
    return station.raised().union(glenridge.raised())


def creases():
    return station.creases()


def level(x, y, z):
    return parkway.level(x, y, glenridge.level(x, y, station.level(x, y, z)))


def bridges():
    return parkway.bridges()


def plaza():
    decks = unary_union([Polygon(r) for r in WATER["decks"]])  # round a pool, from the aerial
    return (
        techcenter.plaza()
        | collegehall.plaza()
        | library.plaza()
        | gymnasium.plaza()
        | grounds.plaza()
        | halls.plaza()
        | hall225.plaza()
        | sacredheart.plaza()
        | esplanade.plaza()
        | glenridge.plaza()
        | decks
    )


def mend(d):
    """The plan before anything is built on it: roadways as wide as the aerial shows them."""
    streetlines.mend(d)
    stallrows.mend(d)
    streetpark.mend(d)
    glenridge.mend(d)
    d["rails"] = rails.curves(d["rails"])


def redraw(p, d):
    d = grounds.redraw(d)
    d = streetlines.redraw(streetscape.crossings(p, towngreen.redraw(p, d)))
    d = sixpoints.redraw(broadstreet.redraw(parkavenue.redraw(d)), streetscape.CENTER)
    return drives.redraw(monument.paint(streetpark.redraw(d)))


def drawn():
    return drives.drawn()


def forecourts():
    return drives.forecourts()


def grown(d):
    parkavenue.grown(d)
    broadstreet.grown(d)


def paint(kind):
    return parkway.paint() if kind == "freeway" else {}


def stalls():
    return collegehall.stalls()


def green():
    return grounds.green() | esplanade.green() | library.green()


NET = 40  # metres between the heights of the plain ground (plain)


def build(m, p, _rail_z):
    landmarks.build(m, p)
    station.build(m, p)
    glenridge.build(m, p)
    drives.build(m, p)
    techcenter.build(m, p)
    westminster.build(m, p)
    collegehall.build(m, p)
    collegehall.surround(m, p)
    library.build(m, p)
    library.surround(m, p)
    talbott.build(m, p)
    halls.build(m, p)
    hall225.build(m, p)
    gymnasium.build(m, p)
    gymnasium.surround(m, p)
    stjohns.build(m, p)
    churchgreen.build(m, p)
    oldlibrary.build(m, p)
    parkchurch.build(m, p)
    sacredheart.build(m, p)
    civic.build(m, p)
    cityhall.build(m, p)
    policehq.build(m, p)
    grounds.build(m, p)
    esplanade.build(m, p)
    towngreen.build(m, p)
    monument.build(m, p)
    noticeboard.build(m, p)
    parkway.build(m, p)
    streetpark.build(m, p)
    sixpoints.build(m, p)
    brook.build(m, p, WATER["brook"])
    for way in WATER["footbridges"]:
        brook.footbridge(m, p, WATER["brook"], way)
    for ring in WATER["pools"]:
        brook.basin(m, p, ring)


def detail(shape):
    """How finely a house with a sloping roof is drawn (houses.py)."""
    return 2 if shape.distance(LineString(ROUTE)) < NEAR else 1


def plain(p, x0, z0):
    """The town's ground as a coarse net: what shows of a square until its file is there."""
    wide = range(p.x0, p.x1 + 1, NET)
    y = [round(p.z(x, y), 1) for y in range(p.y1, p.y0 - 1, -NET) for x in wide]
    origin = [ORIGIN[0], -ORIGIN[1]]
    return {"origin": origin, "x0": x0, "z0": z0, "step": NET, "wide": len(wide), "y": y}


def place(p, rail_z):
    """What the viewer needs to know of the place, in the frame of the campus (y up, z south)."""
    dx, dy = ORIGIN
    built = date.today()
    x0, x1, z0, z1 = p.x0 + dx, p.x1 + dx, -p.y1 - dy, -p.y0 - dy

    def stand(at, to, z, up):
        return {
            "x": at[0] + dx,
            "y": z,
            "z": round(-at[1] - dy, 2),
            "lookAt": {"x": to[0] + dx, "y": round(z + up, 2), "z": round(-to[1] - dy, 2)},
        }

    return {
        "spawn": stand(*START, round(p.z(*START[0]), 2), 4),
        "platform": stand(*PLATFORM, station.FLOOR, 2.5),
        "modelDate": f"{built:%B} {built.day}, {built.year}",  # About shows it in Bloomfield
        "limit": {"x0": x0 + 5, "x1": x1 - 5, "z0": z0 + 5, "z1": z1 - 5},
        "bounds": {"min": [x0, 0, z0], "max": [x1, 160, z1]},
        "places": names.places(
            p.d["buildings"],
            [(*s, round(p.z(*s[1:]), 1)) for s in STATIONS],
            ORIGIN,
            [(*s, round(p.z(*s[1:]), 1)) for s in CROSSINGS],
            [(*s, round(p.z(*s[1:]), 1)) for s in PARKS],
            [(*s[:4], round(p.z(*s[2:4]), 1), s[4]) for s in HALLS],
        ),
        "ground": plain(p, x0, z0),
        "routes": rails.routes(p.d["rails"], rail_z, ORIGIN),
    }  # fmt: skip
