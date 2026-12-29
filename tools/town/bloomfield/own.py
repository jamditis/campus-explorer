"""What is particular to Bloomfield. Its own buildings come here as they are drawn from photographs
(tools/town/build.py `own`)."""

from shapely.geometry import Polygon

OWN = set()
GROUND = {"yard": ("asphalt", "drive_worn", "#66656a")}  # drives and yards (UNVERIFIED)
FAR = {
    "mats": {"town": ("grass", "far_lawn", "#4b5d2c")},
    "walls": ["#d8d5cc", "#c9c1ae", "#a9b0b2", "#8f9a95", "#beb49a", "#8a5f50", "#93705a"],
}
CENTRE = (-212.0, -425.0)  # Bloomfield station
ROUTE = [(-212.0, -425.0), (-60.0, -330.0), (60.0, -190.0), (108.0, -189.0), (60.0, 10.0)]


def holes():
    return Polygon()


def plaza():
    return Polygon()


def raised():
    return Polygon()


def build(_m, _p, _rail_z):
    return None


def detail(_shape):
    """How finely a house with a sloping roof is drawn (houses.py)."""
    return 2


def place(p, _rail_z):
    """What the viewer needs to know of the place."""
    return {"bounds": {"min": [p.x0, 0, -p.y1], "max": [p.x1, 160, -p.y0]}}
