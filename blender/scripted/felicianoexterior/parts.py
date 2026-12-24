"""The parts of the Feliciano School of Business: each has a plan file and a module of its own with
the same name. Pure."""

from . import roofs, rooftop, walls

PARTS = {
    "walls": walls,
    "roofs": roofs,
    "rooftop": rooftop,
}
