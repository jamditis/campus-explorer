"""What is particular to Bloomfield (tools/town/build.py `own`): its two stations
(station.py, glenridge.py), its towers (landmarks.py) and what the viewer needs to know of it."""

import glenridge
import landmarks
import names
import rails
import station
from shapely.geometry import Polygon
from station import holes

__all__ = ["holes", "track"]
OWN = station.OWN | glenridge.OWN
track = glenridge.track
GROUND = {"yard": ("asphalt", "drive_worn", "#66656a")}  # drives and yards (UNVERIFIED)
FAR = {
    "mats": {"town": ("grass", "far_lawn", "#4b5d2c")},
    "walls": ["#d8d5cc", "#c9c1ae", "#a9b0b2", "#8f9a95", "#beb49a", "#8a5f50", "#93705a"],
}
ORIGIN = (0.0, -7040.0)  # place.json
START = (40.0, -168.0), (27.0, -193.0)  # the corner by Knox Hall, before the round tower
CENTRE = (-212.0, -425.0)  # Bloomfield station
STATIONS = [("Bloomfield station", -212.0, -425.0), ("Glen Ridge station", -606.0, 422.0)]
ROUTE = [(-212.0, -425.0), (-60.0, -330.0), (60.0, -190.0), (108.0, -189.0), (60.0, 10.0)]


def raised():
    return station.raised().union(glenridge.raised())


def level(x, y, z):
    return glenridge.level(x, y, station.level(x, y, z))


def plaza():
    return Polygon()


def build(m, p, _rail_z):
    landmarks.build(m, p)
    station.build(m, p)
    glenridge.build(m, p)


def detail(_shape):
    """How finely a house with a sloping roof is drawn (houses.py)."""
    return 2


def place(p, rail_z):
    """What the viewer needs to know of the place, in the frame of the campus (y up, z south)."""
    dx, dy = ORIGIN
    x0, x1, z0, z1 = p.x0 + dx, p.x1 + dx, -p.y1 - dy, -p.y0 - dy
    (x, y), (tx, ty) = START
    z = round(p.z(x, y), 2)
    return {
        "spawn": {"x": x + dx, "y": z, "z": -y - dy,
                  "lookAt": {"x": tx + dx, "y": z + 4, "z": -ty - dy}},
        "limit": {"x0": x0 + 5, "x1": x1 - 5, "z0": z0 + 5, "z1": z1 - 5, "y1": 420},
        "bounds": {"min": [x0, 0, z0], "max": [x1, 160, z1]},
        "places": names.places(p.d["buildings"], [(*s, round(p.z(*s[1:]), 1)) for s in STATIONS],
                               ORIGIN),
        "routes": rails.routes(p.d["rails"], rail_z, ORIGIN),
    }  # fmt: skip
