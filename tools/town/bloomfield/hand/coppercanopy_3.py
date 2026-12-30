"""The auction house in the old warehouse beside the freeway: the kit's flat building from its look
(looks/3_0.json) and at its slanting north end the main entrance: an open porch on thick tan columns
under a hipped roof of green metal, up behind a low garden wall with a purple sign (seen in the
street, October 2026). Places and heights of the roof, the terrace and the wall: the scan of 2023.
UNVERIFIED: the number of the columns, the doors, the steps, the words of the sign."""

import math
from pathlib import Path

import build as town
import houseparts
import letters
import looks
from facade import Wall
from forms import column
from quad import Frame
from shapely.geometry import Polygon

ID = "751425019"
CORNER, TURN = (484.94, 108.73), math.degrees(math.atan2(-0.629, 0.777))
FLOOR, EAVE, TOP = 1.6, 5.9, 7.25  # over the plan's foot of the building
ROOF = (5.1, 14.3, 0.0, 3.4)
TAN, PALE = looks.material("stucco", "#c0ad8c"), looks.paint("#cfc6b3")
PAVE = looks.paint("#aaa69c")
COPPER = ("metal", "roof_6b9c8c", "#6b9c8c")
MATS = {"glass": ("glass", "glass_33393c", "#33393c"), "frame": looks.paint("#e4e1d8"),
        "sign": looks.paint("#4b3566", "metal"),
        "ink": looks.paint("#c9a24a", "metal")}  # fmt: skip


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    known = looks.table(Path(__file__).parent.parent)[ID]
    done = town.block(m, p, b, known, looks.of(b, known), [], p.shape("road"), 2)
    town.units(m, Polygon(b["body"][0][0]), town.first_roof(b, known), ID, [s for s, _ in done[1:]])
    f, low = Frame(m, CORNER, TURN), b["low"]
    foot = min(p.z(*f.at(e, n)) for e in (0, 14.3) for n in (0, 4.5)) - 0.4
    f.solid(0.0, 14.3, 0.0, 4.3, foot, low + FLOOR, PAVE)
    f.solid(0.0, 14.5, 4.3, 4.6, foot, low + 2.5, TAN)  # the garden wall and its cap
    f.solid(-0.05, 14.55, 4.25, 4.65, low + 2.5, low + 2.58, PALE, True)
    f.solid(14.3, 14.5, 0.0, 4.3, foot, low + 2.5, TAN)
    ground = p.z(*f.at(-2.6, 2.0))
    n = max(1, math.ceil((low + FLOOR - ground) / 0.17) - 1)
    for k in range(n):  # the steps at the terrace's street end
        top = low + FLOOR - (k + 1) * (low + FLOOR - ground) / (n + 1)
        f.solid(-0.3 * (k + 1), -0.3 * k, 1.0, 3.2, min(foot, ground - 0.4), top, PAVE)
    e0, e1, n0, n1 = ROOF
    for k in range(4):
        e = e0 + 0.6 + (e1 - e0 - 1.2) * k / 3
        c = f.at(e, n1 - 0.55)
        m.box(c, f.E, (0.42, 0.42), low + FLOOR, low + FLOOR + 0.25, TAN)
        column(m, c, 0.32, low + FLOOR + 0.25, low + EAVE - 0.6, TAN, 16)
        m.box(c, f.E, (0.42, 0.42), low + EAVE - 0.6, low + EAVE - 0.4, TAN, True)
    f.solid(e0 + 0.15, e1 - 0.15, n0, n1 - 0.15, low + EAVE - 0.4, low + EAVE - 0.15, TAN, True)
    houseparts.hipped(f, (e0 + 0.1, e1 - 0.1, n0 + 0.1, n1 - 0.1), 0.1, low + EAVE, low + TOP,
                      COPPER, COPPER)  # fmt: skip
    with m.inferred():
        w = Wall(m, f.at(e1, 0.0), f.at(e0, 0.0), MATS)
        for s in (2.3, w.len / 2, w.len - 2.3):
            half, z0 = (1.0 if s == w.len / 2 else 0.8), low + FLOOR
            w.slab(s - half - 0.12, s + half + 0.12, z0, z0 + 2.65, 0.05, "frame")
            for a, c in ((s - half, s - 0.04), (s + 0.04, s + half)):
                w.flat(a, c, z0 + 0.12, z0 + 2.5, "glass", 0.06)
        w = Wall(m, f.at(5.2, 4.6), f.at(1.8, 4.6), MATS)
        w.slab(0.0, w.len, low + 1.45, low + 2.35, 0.06, "sign")
        letters.write(w, "NYE & COMPANY", 0.26, w.len / 2, low + 1.77, "ink", 0.075)
