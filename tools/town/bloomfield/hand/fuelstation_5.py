"""The roof over the pumps of the fuel station on Bloomfield Avenue: what the plan has as a low
building is on the 2020 aerial a white canopy of panels. Seen in the street in December 2026: a
flat canopy on four grey columns, white on its long sides with a red triangle and blue letters, red
on its end by the avenue with white letters, and a tall narrow pylon at the corner. Outline and
height are the scan's, the pylon's place is the aerial's. The name CITGO stands on the canopy and
on the pylon in frames of December 30, 2026; a resident believes that the station is a Valero now,
with the 7-Eleven attached: UNVERIFIED. UNVERIFIED too: how deep the edge is, the canopy's end away
from the avenue, the columns' places, the pumps, the pylon's height. Its prices are left out."""

import letters
import looks
from facade import Wall
from shapely.geometry import Polygon

ID = "s-152_-160"
FOOT, U = (-157.38, -168.36), (0.8802, 0.4746)  # the south-west corner, along the long side
LONG, WIDE, TOP, EDGE = 17.4, 9.4, 4.5, 0.75
PYLON = (-137.4, -170.2)
MATS = {
    "white": looks.paint("#e6e5e0", "metal"),
    "red": looks.paint("#b3302c", "metal"),
    "blue": looks.paint("#2b3a78", "metal"),
    "green": looks.paint("#1f6a45", "metal"),
    "seven": looks.paint("#d9532c", "metal"),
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
        ends = [spot(*q) for q in ((LONG, 0), (LONG, WIDE), (0, WIDE), (0, 0))]
        for k, colour in ((0, "red"), (1, "white"), (2, "red"), (3, "white")):
            w = Wall(m, ends[k], ends[(k + 1) % 4], MATS)
            w.slab(-0.04, w.len + 0.04, top - EDGE, top, 0.04, colour)
            if colour == "white":
                mark(w, w.len * 0.5, top - 0.68, 0.62)
                letters.write(w, "CITGO", 0.38, w.len * 0.5 + 1.75, top - 0.56, "blue", 0.08)
            else:
                letters.write(w, "CITGO", 0.38, w.len * 0.5, top - 0.56, "white", 0.08)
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
        pylon(m, p.z(*PYLON))


def mark(w, s, z, high):
    """The red triangle."""
    half = high * 0.62
    w.m.poly([w.at(s - half, z, 0.08), w.at(s + half, z, 0.08), w.at(s, z + high, 0.08)],
             w.mats["red"])  # fmt: skip


def pylon(m, z):
    """Two posts with a white board, the small shop's board, and two fields for the prices, which
    are left dark."""
    for s in (-0.5, 0.5):
        m.box((PYLON[0] + U[0] * s, PYLON[1] + U[1] * s), U, (0.07, 0.07), z - 0.2, z + 2.1,
              MATS["grey"])  # fmt: skip
    m.box(PYLON, U, (0.85, 0.2), z + 2.0, z + 6.8, MATS["grey"], bottom=True)
    for way in (1, -1):
        a, b = ((PYLON[0] - U[1] * 0.2 * way + U[0] * k * way,
                 PYLON[1] + U[0] * 0.2 * way + U[1] * k * way) for k in (0.85, -0.85))  # fmt: skip
        w = Wall(m, a, b, MATS)
        w.flat(0.06, 1.64, z + 5.0, z + 6.74, "white", 0.03)
        mark(w, 0.85, z + 5.6, 0.95)
        letters.write(w, "CITGO", 0.25, 0.85, z + 5.18, "blue", 0.06)
        w.flat(0.06, 1.64, z + 3.5, z + 4.94, "green", 0.03)
        w.flat(0.22, 1.48, z + 3.62, z + 4.82, "white", 0.06)
        letters.write(w, "7", 0.95, 0.85, z + 3.74, "seven", 0.09)
        w.flat(0.4, 1.3, z + 4.03, z + 4.27, "white", 0.12)
        letters.write(w, "ELEVEN", 0.17, 0.85, z + 4.065, "green", 0.15)
        for up, colour in ((2.76, "blue"), (2.06, "green")):
            w.flat(0.06, 1.64, z + up, z + up + 0.66, colour, 0.03)
            for k in (0.06, 0.36):
                w.flat(0.16, 0.86, z + up + k, z + up + k + 0.25, "dark", 0.06)
