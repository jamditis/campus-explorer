"""The car park on Ward Street beside the two-storey shop. The plan has a low building here, but no
building stands there: it is a row of parked cars (seen in the street, October 2026). So nothing is
drawn, and the paved yard goes on to the shop's wall."""

from shapely.geometry import Polygon

ID = "s-194_-193"
YARD = [(-196.6, -186.0), (-200.2, -188.2), (-194.9, -203.0), (-187.2, -199.8), (-192.0, -190.8)]


def footprint():
    """Nothing: the ground goes on."""
    return Polygon()


def plaza():
    return Polygon(YARD)


def build(m, p):
    """Nothing to draw."""
