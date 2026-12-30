"""What is particular to Newark: Broad Street Station, in the place of the kit's own building there
(tools/town/build.py `own`)."""

from station import build, holes, place, plaza, raised
from stationkit import CENTRE, OWN, ROUTE

NEAR = 260  # metres from the route within which a storefront is drawn finely
__all__ = ["CENTRE", "NEAR", "OWN", "ROUTE", "build", "detail", "holes", "place", "plaza", "raised"]


def detail(_shape):
    """How finely a house with a sloping roof is drawn (houses.py)."""
    return 1
