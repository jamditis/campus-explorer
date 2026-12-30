"""The commercial garage of 1923 on Conger Street, drawn by the kit as its look says it
(looks/-1_-4.json), with what
a look cannot say: the small gabled canopy before the wing that is set back, and the skylights.
From the 2020
aerial: both, their places and the canopy's two greens. Seen in the street in October 2026: the
black edge and the thin green line of the stepped front, its round green emblem, the yellow arrows
on the white wall by the wing. UNVERIFIED: the canopy's height and posts, the sizes and places of
the emblem and the arrows."""  # noqa: E501

import copy
from pathlib import Path

import build as town
import looks
from openings import Face, circle
from shapely.geometry import Polygon

ID = "1238387531"
AT, U, OUT = (
    (-51.05, -519.55),
    (0.91087, 0.4127),
    (0.4127, -0.91087),
)  # the foot of the wing's front
WIDE, DEEP, EAVES, RIDGE = 8.1, 5.6, 3.35, 4.0
FRONT, WHOLE = ((-63.56, -534.01), (-47.75, -526.84)), 25.9  # the stepped front; with the wing
LIGHTS = [(-61.4, -528.0), (-65.2, -518.6), (-57.6, -515.4), (-61.3, -506.6), (-53.4, -523.6)]


def build(m, p):
    b = copy.deepcopy(next(q for q in p.d["buildings"] if q["id"] == ID))
    known = looks.table(Path(__file__).parents[1])[ID]
    b["body"][0][1] = b["low"] + known["top"]
    look, road = looks.of(b, known), p.shape("road")
    town.block(m, p, b, known, look, [], road, 2)
    roof = b["body"][0][1] - known["parapet"]
    with m.inferred():
        for c in LIGHTS:
            m.box(c, U, (0.85, 0.75), roof, roof + 0.35, looks.paint("#9aa3a4", "metal"))
    canopy(m, p, b["low"])
    painted(m, b["low"], roof, known["parapets"][0]["line"])


def painted(m, low, roof, line):
    """What is painted on the front, along its steps, and on the side of the drive."""
    mats = {"edge": looks.paint("#1f2123"), "green": looks.paint("#3fa650"),
            "white": looks.paint("#eae8e1"), "yellow": looks.paint("#d9b32c")}  # fmt: skip
    w = Face(m, FRONT[0], FRONT[1], mats)
    ends = [(min(at * WHOLE, w.len), h) for at, h in line] + [(w.len, line[-1][1])]
    for (a, h), (b, k) in zip(ends, ends[1:], strict=False):
        if h == k and b - a > 0.2:  # the slab covers the coping of the kit
            w.slab(a - 0.04, b + 0.04, roof + h + 0.08, roof + h + 0.37, 0.12, "edge", back=-0.36)
            w.flat(a, b, roof + h - 0.36, roof + h - 0.28, "green", 0.03)
    mid = 0.334 * WHOLE
    w.sheet(Polygon(circle(mid, roof + 0.32, 0.46)), "green", 0.035)
    w.sheet(Polygon(circle(mid, roof + 0.32, 0.3)), "white", 0.045)
    w.sheet(Polygon(circle(mid, roof + 0.32, 0.2)), "green", 0.055)
    side = Face(m, FRONT[1], AT, mats)
    for s in (side.len * 0.3, side.len * 0.7):  # they point into the yard
        z = low + 1.7
        side.sheet(Polygon([(s - 0.8, z - 0.14), (s + 0.2, z - 0.14), (s + 0.2, z - 0.4),
                            (s + 0.8, z), (s + 0.2, z + 0.4), (s + 0.2, z + 0.14),
                            (s - 0.8, z + 0.14)]), "yellow", 0.03)  # fmt: skip


def canopy(m, p, low):
    at = lambda s, d, z: (AT[0] + U[0] * s + OUT[0] * d, AT[1] + U[1] * s + OUT[1] * d, low + z)  # noqa: E731
    edge, post = looks.paint("#d9d8cf"), looks.paint("#7b8080", "metal")
    mid, a, b = WIDE / 2, 0.02, DEEP
    for s0, z0, s1, z1, colour in (
        (0.0, EAVES, mid, RIDGE, "#a9b8a0"),
        (mid, RIDGE, WIDE, EAVES, "#6f8577"),
    ):
        up = [at(s0, b, z0), at(s1, b, z1), at(s1, a, z1), at(s0, a, z0)]
        m.poly(up, looks.paint(colour, "metal"))
        m.poly(up[::-1], looks.paint(colour, "metal"))
    with m.inferred():
        front = [at(0, b, EAVES - 0.25), at(WIDE, b, EAVES - 0.25), at(WIDE, b, EAVES),
        at(mid, b, RIDGE),
                 at(0, b, EAVES)]  # fmt: skip
        m.poly(front, edge)
        m.poly(front[::-1], edge)
        for s in (0.0, WIDE):
            side = [
                at(s, a, EAVES - 0.25),
                at(s, b, EAVES - 0.25),
                at(s, b, EAVES),
                at(s, a, EAVES),
            ]
            m.poly(side, edge)
            m.poly(side[::-1], edge)
        for s in (0.12, WIDE - 0.12):
            for d in (0.5, DEEP - 0.12):
                x, y, _ = at(s, d, 0)
                m.box((x, y), U, (0.07, 0.07), p.z(x, y) - 0.2, low + EAVES - 0.2, post)
