"""Which module makes which plan of University Hall. Pure, so that the tests read the same list."""

from . import belfry, composed, tower

PARTS = {
    "tower": tower,
    "belfry": belfry,
    "wings": composed,
    "arcade": composed,
    "gables": composed,
    "entrance": composed,
    "upper": composed,
    "west": composed,
    "court": composed,
}
