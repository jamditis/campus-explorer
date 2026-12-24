"""The parts of the Feliciano School of Business: each has a plan file and a module of its own with
the same name. Pure."""

from . import groundfloor, portals, roofs, rooftop, walls

PARTS = {
    "walls": walls,
    "groundfloor": groundfloor,
    "portals": portals,
    "roofs": roofs,
    "rooftop": rooftop,
}
