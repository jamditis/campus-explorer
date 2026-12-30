"""The college's signs at its corners: a red board with gold letters and the round seal on a low
brownstone wall, beside a pier of rough brownstone.

Measured on "Bloomfield Historic District - Bloomfield College 1 Park Place 01.jpg" of Wikimedia
Commons: the board is 3 metres long, the pier 2.8 metres high.
"""

import math

from facade import Wall
from letters import write

CREAM = ("wood", "trim_ebe7d5", "#ebe7d5")
WHITE = ("plaster", "trim_f1efe6", "#f1efe6")
RED = ("wood", "trim_9c2a35", "#9c2a35")
DARK = ("wood", "trim_4a4844", "#4a4844")
GOLD = ("metal", "trim_c9a545", "#c9a545")
STONE = ("concrete", "trim_7d625a", "#7d625a")  # brownstone
ROUGH = ("concrete", "trim_6c534c", "#6c534c")
MATS = {"red": RED, "gold": GOLD, "dark": DARK}


def sign(m, ground, at, along, pier=True):
    """The board with its middle at `at`; `along`: the unit vector from its left to its right end as
    one reads it."""
    u, back = along, (-along[1], along[0])
    spot = lambda s, t: (at[0] + u[0] * s + back[0] * t, at[1] + u[1] * s + back[1] * t)  # noqa: E731
    low = ground(*at)
    base, top = low + 0.62, low + 1.52
    m.box(spot(0, 0.12), u, (1.55, 0.24), low - 0.4, base - 0.08, ROUGH)
    m.box(spot(0, 0.12), u, (1.6, 0.3), base - 0.08, base, STONE)
    m.box(spot(0, 0.1), u, (1.5, 0.09), base, top, WHITE)
    w = Wall(m, spot(-1.5, 0), spot(1.5, 0), MATS)
    w.flat(0.06, 2.94, base + 0.06, top - 0.06, "red", 0.01)
    font = {"wide": 0.66, "face": "DejaVu Serif"}
    write(w, "BLOOMFIELD", 0.21, 0.95, base + 0.5, "gold", 0.03, **font)
    write(w, "COLLEGE", 0.21, 0.95, base + 0.19, "gold", 0.03, **font)
    c = (2.3, base + 0.62)
    for r, mat, out in ((0.5, WHITE, 0.03), (0.45, RED, 0.04)):
        ring = [(c[0] + r * math.cos(t), c[1] + r * math.sin(t))
                for t in (2 * math.pi * k / 24 for k in range(24))]  # fmt: skip
        m.poly([w.at(s, z, out) for s, z in ring], mat)
        m.poly([w.at(s, z, -0.02) for s, z in ring[::-1]], mat)
    shapes = [([(-0.3, -0.2), (0.3, -0.2), (0.24, -0.1), (-0.24, -0.1)], GOLD),  # the lawn
              ([(-0.1, -0.1), (0.1, -0.1), (0.1, 0.1), (-0.1, 0.1)], GOLD),  # College Hall's tower
              ([(-0.13, 0.1), (0.13, 0.1), (0, 0.38)], GOLD),
              ([(-0.46, -0.3), (-0.3, -0.38), (0.3, -0.38), (0.46, -0.3), (0.46, -0.17),
                (0.3, -0.24), (-0.3, -0.24), (-0.46, -0.17)], WHITE)]  # fmt: skip
    for pts, mat in shapes[:3]:
        m.poly([w.at(c[0] + s, c[1] + z, 0.05) for s, z in pts], mat)
    ribbon = shapes[3][0]
    for a, b, d, e in ((0, 1, 6, 7), (1, 2, 5, 6), (2, 3, 4, 5)):
        m.poly([w.at(c[0] + ribbon[k][0], c[1] + ribbon[k][1], 0.06) for k in (a, b, d, e)], WHITE)
    write(w, "1868", 0.095, c[0], c[1] - 0.36, "dark", 0.07, face="DejaVu Serif")
    if not pier:
        return
    foot = spot(1.95, 0.45)
    for k in range(6):  # rough courses between flat joints
        z = low + 0.02 + k * 0.42
        half = (0.45 - 0.02 * (k % 2), 0.45)
        m.box(foot, u, half, z, z + 0.4, STONE if k % 2 else ROUGH)
    m.box(foot, u, (0.41, 0.41), low - 0.4, low + 2.5, ROUGH)
    m.box(foot, u, (0.48, 0.48), low + 2.54, low + 2.78, STONE, True)
