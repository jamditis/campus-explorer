"""The commercial garage of 1923 on Conger Street, drawn by the kit as its look says it
(looks/-1_-4.json), with what
a look cannot say: the small gabled canopy before the wing that is set back, and the skylights.
From the 2020
aerial: both, their places and the canopy's two greens. UNVERIFIED: the canopy's height and posts."""  # noqa: E501

import copy
from pathlib import Path

import build as town
import looks

ID = "1238387531"
AT, U, OUT = (
    (-51.05, -519.55),
    (0.91087, 0.4127),
    (0.4127, -0.91087),
)  # the foot of the wing's front
WIDE, DEEP, EAVES, RIDGE = 8.1, 5.6, 3.35, 4.0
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
