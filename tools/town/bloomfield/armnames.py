"""The green blades with street names that hang from the arms of the traffic signals, and the line
between Bloomfield and Glen Ridge, whose corners have other name signs.

Seen in photographs of 2018 (tools/kit/CREDITS.md), of Broad Street in March 2024, and in the street
in October 2026 (Municipal Plaza, Ridgewood Avenue). A signal that is not here showed no blade or
was not seen. The blades of Six Points are in sixpoints.py. UNVERIFIED: how far out on its arm each
blade hangs, and its size."""

import math

from sixpoints import name_plate

# the place of the signal on the map: the blades on its arm, the longer one first
NAMES = {
    (-160.3, -520.3): ("\u2190 Lackawanna Pl", "Conger St \u2192"),
    (2.8, -106.1): ("Liberty St",),
    (-1.1, -172.8): ("Broad St",),
    (-371.2, 282.5): ("Hillside Ave", "Park Ave"),
    (-544.9, 458.1): ("Bloomfield Ave",),
    (80.6, -545.8): ("Municipal Plaza", "Bloomfield Ave"),
    (380.4, -478.5): ("Spruce St",),
}
SPOTS = ((1.65, 0.17), (4.45, 0.13))  # metres out on the arm between its lights, the capitals
# The line between the towns, from the towns of the lots in the state's list of parcels: (x, y)
LINE = [(-760, -700), (-697, -475), (-665, -425), (-647, -375), (-615, -325), (-575, -275),
        (-530, -225), (-454, -175), (-415, -125), (-290, -75), (-240, -25), (-215, 25),
        (-240, 75), (-295, 125), (-335, 175), (-350, 225), (-360, 275), (-255, 325), (-240, 375),
        (-220, 425), (-200, 475), (-185, 525), (-140, 700)]  # fmt: skip


def in_glen_ridge(at):
    """Whether a spot is west of the line."""
    x, y = at
    for (a, b), (c, d) in zip(LINE, LINE[1:], strict=False):
        if b <= y < d:
            return x < a + (c - a) * (y - b) / (d - b)
    return False


def hang(m, p, foot, to):
    """The blades on the arm of the mast of the kit at `foot` that reaches toward `to`."""
    names = next((v for q, v in NAMES.items() if math.dist(q, to) < 1), ())
    d = math.dist(foot, to)
    u = (to[0] - foot[0]) / d, (to[1] - foot[1]) / d
    for name, (out, letters) in zip(names, SPOTS, strict=False):
        at = foot[0] + u[0] * out, foot[1] + u[1] * out
        top = p.z(*foot) + 5.88 + 0.035 * out
        name_plate(m, at, (-u[1], u[0]), top, name, True, letters)
    return len(names[: len(SPOTS)])
