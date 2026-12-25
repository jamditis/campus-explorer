"""The parts of the Feliciano School of Business: each has a plan file and a module of its own with
the same name. Pure."""

from . import eastfront, fittings, groundfloor, lowbuilding, porch, portals, roofs, rooftop, walls

PARTS = {
    "walls": walls,
    "groundfloor": groundfloor,
    "portals": portals,
    "eastfront": eastfront,
    "porch": porch,
    "lowbuilding": lowbuilding,
    "fittings": fittings,
    "roofs": roofs,
    "rooftop": rooftop,
}
