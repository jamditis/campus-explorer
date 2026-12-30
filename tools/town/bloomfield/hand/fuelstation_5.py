"""The roof over the pumps of the fuel station on Bloomfield Avenue: what the plan has as a low
building is on the 2020 aerial a white canopy of panels. Seen in the street in October 2026: red and
white, flat, on four grey columns, and a tall narrow price pylon at the corner. Outline and height
are the scan's, the pylon's place is the aerial's. UNVERIFIED: how deep the edge is and where its
red runs, the columns' places, the pumps, the pylon's height and fields."""

import looks
from shapely.geometry import Polygon

ID = "s-152_-160"
FOOT, U = (-157.38, -168.36), (0.8802, 0.4746)  # the south-west corner, along the long side
LONG, WIDE, TOP, EDGE = 17.4, 9.4, 4.5, 0.75
PYLON = (-137.4, -170.2)
MATS = {
    "white": looks.paint("#e6e5e0", "metal"),
    "red": looks.paint("#a5332e", "metal"),
    "grey": looks.paint("#8b8f92", "metal"),
    "dark": looks.paint("#2b2e31", "metal"),
    "curb": looks.material("concrete", "#b9b5ab"),
}


def spot(s, t):
    return FOOT[0] + U[0] * s - U[1] * t, FOOT[1] + U[1] * s + U[0] * t


def footprint():
    """Nothing: the yard goes on under the canopy."""
    return Polygon()


def build(m, p):
    low = next(b["low"] for b in p.d["buildings"] if b["id"] == ID)
    mid, half, top = spot(LONG / 2, WIDE / 2), (LONG / 2, WIDE / 2), low + TOP
    m.box(mid, U, half, top - EDGE, top, MATS["white"], bottom=True)
    with m.inferred():
        for s, t, along, across in ((LONG / 2, -0.02, half[0] + 0.04, 0.02),
                                    (LONG / 2, WIDE + 0.02, half[0] + 0.04, 0.02),
                                    (-0.02, WIDE / 2, 0.02, half[1] + 0.04),
                                    (LONG + 0.02, WIDE / 2, 0.02, half[1] + 0.04)):  # fmt: skip
            m.box(spot(s, t), U, (along, across), top - 0.52, top - 0.16, MATS["red"], bottom=True)
        for s in (4.4, 13.0):
            for t in (2.4, 7.0):
                ground = p.z(*spot(s, t))
                m.box(spot(s, t), U, (0.17, 0.17), ground - 0.2, top - EDGE, MATS["grey"])
        for t in (2.4, 7.0):  # an island with two pumps between the columns
            at = spot(8.7, t)
            ground = p.z(*at)
            m.box(at, U, (3.6, 0.55), ground - 0.2, ground + 0.16, MATS["curb"])
            for s in (7.0, 10.4):
                c = spot(s, t)
                m.box(c, U, (0.42, 0.26), ground + 0.1, ground + 1.75, MATS["white"])
                m.box(c, U, (0.3, 0.275), ground + 1.05, ground + 1.55, MATS["dark"], bottom=True)
                m.box(c, U, (0.46, 0.29), ground + 1.75, ground + 2.0, MATS["red"], bottom=True)
        ground = p.z(*PYLON)
        m.box(PYLON, U, (0.75, 0.16), ground - 0.2, ground + 6.8, MATS["white"])
        m.box(PYLON, U, (0.77, 0.18), ground + 5.5, ground + 6.8, MATS["red"], bottom=True)
        for k in range(3):  # its fields, without prices
            z = ground + 2.4 + 1.0 * k
            m.box(PYLON, U, (0.62, 0.18), z, z + 0.75, MATS["dark"], bottom=True)
