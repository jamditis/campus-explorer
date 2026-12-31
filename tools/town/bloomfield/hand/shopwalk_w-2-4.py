"""A row of shops that the kit draws from its look (looks/-2_-4.json), and the pale concrete walk
before its doors, which the plan has as a strip of lawn: along the whole front and on past its
north-east corner, level with the car park (aerial of 2020). UNVERIFIED: the walk's width and how
far it goes on, read on the aerial to about half a metre."""

import math
from pathlib import Path

import build as town
import looks
from shapely.geometry import Polygon

ID = "1202455564"
FRONT = ((-247.94, -555.94), (-227.51, -530.81))  # from its south corner to its north-east one
WIDE, ON = 2.5, 5.0


def plaza():
    """The walk; it reaches a little under the front."""
    (ax, ay), (bx, by) = FRONT
    long = math.dist(*FRONT)
    ux, uy = (bx - ax) / long, (by - ay) / long
    spot = lambda s, out: (ax + ux * s + uy * out, ay + uy * s - ux * out)  # noqa: E731
    return Polygon([spot(0, -0.1), spot(0, WIDE), spot(long + ON, WIDE), spot(long + ON, -0.1)])


def build(m, p):
    b = next((q for q in p.d["buildings"] if q["id"] == ID), None)
    if b is None:
        return
    known = looks.table(Path(__file__).parent.parent)[ID]
    shape = Polygon(b["body"][0][0])
    look, detail = looks.of(b, known), max(1, p.own.detail(shape))
    town.block(m, p, b, known, look, [], p.shape("road"), detail)
    town.units(m, shape, town.first_roof(b, known), ID, [])  # as the kit has them on this roof
