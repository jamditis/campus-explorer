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
RIM = ("wood", "trim_8a3540", "#8a3540")
DARK = ("wood", "trim_4a4844", "#4a4844")
GOLD = ("metal", "trim_c9a545", "#c9a545")
STONE = ("concrete", "trim_7d625a", "#7d625a")  # brownstone
ROUGH = ("concrete", "trim_6c534c", "#6c534c")
MATS = {"red": RED, "gold": GOLD, "dark": DARK}


def plate(w, s, z, text, wide=1.5, high=0.5, letters=0.1):
    """The name of a hall on its wall: a cream board with a curved head and a dark red rim, its foot
    at z. `text`: one or two lines."""
    half = [(0.5, 0.0), (0.465, 0.52), (0.43, 0.54), (0.42, 0.62), (0.33, 0.66), (0.22, 0.8),
            (0.1, 0.96)]  # fmt: skip
    ring = [*half, (0.0, 1.0), *((-x, y) for x, y in reversed(half))]
    for grow, mat, out in ((0.03, RIM, 0.03), (0.0, CREAM, 0.04)):
        a, b = wide + 2 * grow, high + 2 * grow
        w.m.poly([w.at(s + x * a, z - grow + y * b, out) for x, y in ring], mat)
    c = (s, z + high * 0.78)
    w.m.poly([w.at(c[0] + 0.05 * math.cos(math.pi * k / 5), c[1] + 0.05 * math.sin(math.pi * k / 5),
                   0.045) for k in range(10)], RIM)  # fmt: skip
    ink = Wall(w.m, w.at(0, 0)[:2], w.at(w.len, 0)[:2], MATS)
    for k, line in enumerate(reversed(text)):
        foot = z + high * (0.2 if len(text) == 1 else 0.1) + k * letters * 1.35
        write(ink, line, letters, s, foot, "dark", 0.045, 0.8, bold=False, face="DejaVu Serif")


def sign(m, ground, at, along, pier=True, over=()):
    """The board with its middle at `at`; `along`: the unit vector from its left to its right end as
    one reads it; `over`: small lines over the college's name."""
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
    down = 0.09 if over else 0.0
    write(w, "BLOOMFIELD", 0.21 - down / 4, 0.95, base + 0.5 - down, "gold", 0.03, **font)
    write(w, "COLLEGE", 0.21 - down / 4, 0.95, base + 0.19 - down / 2, "gold", 0.03, **font)
    for k, line in enumerate(over):
        write(w, line, 0.07, 0.95, base + 0.75 - 0.1 * k, "gold", 0.03, 0.8)
    m.box(spot(0, 0.1), u, (1.56, 0.15), top, top + 0.05, CREAM, True)
    c = (2.3, base + 0.62)
    for r, mat, out in ((0.5, WHITE, 0.07), (0.45, RED, 0.08)):  # before the board's top edge
        ring = [(c[0] + r * math.cos(t), c[1] + r * math.sin(t))
                for t in (2 * math.pi * k / 24 for k in range(24))]  # fmt: skip
        m.poly([w.at(s, z, out) for s, z in ring], mat)
        m.poly([w.at(s, z, -0.02) for s, z in ring[::-1]], mat)
        for (a, b), (d, e) in zip(ring, ring[1:] + ring[:1], strict=True):
            m.poly([w.at(a, b, -0.02), w.at(d, e, -0.02), w.at(d, e, out), w.at(a, b, out)], WHITE)
    shapes = [([(-0.3, -0.2), (0.3, -0.2), (0.24, -0.1), (-0.24, -0.1)], GOLD),  # the lawn
              ([(-0.1, -0.1), (0.1, -0.1), (0.1, 0.1), (-0.1, 0.1)], GOLD),  # College Hall's tower
              ([(-0.13, 0.1), (0.13, 0.1), (0, 0.38)], GOLD),
              ([(-0.46, -0.3), (-0.3, -0.38), (0.3, -0.38), (0.46, -0.3), (0.46, -0.17),
                (0.3, -0.24), (-0.3, -0.24), (-0.46, -0.17)], WHITE)]  # fmt: skip
    for pts, mat in shapes[:3]:
        m.poly([w.at(c[0] + s, c[1] + z, 0.09) for s, z in pts], mat)
    ribbon = shapes[3][0]
    for a, b, d, e in ((0, 1, 6, 7), (1, 2, 5, 6), (2, 3, 4, 5)):
        m.poly([w.at(c[0] + ribbon[k][0], c[1] + ribbon[k][1], 0.1) for k in (a, b, d, e)], WHITE)
    write(w, "1868", 0.095, c[0], c[1] - 0.36, "dark", 0.11, face="DejaVu Serif")
    if not pier:
        return
    foot = spot(1.95, 0.45)
    for k in range(6):  # rough courses between flat joints
        z = low + 0.02 + k * 0.42
        half = (0.45 - 0.02 * (k % 2), 0.45)
        m.box(foot, u, half, z, z + 0.4, STONE if k % 2 else ROUGH)
    m.box(foot, u, (0.41, 0.41), low - 0.4, low + 2.5, ROUGH)
    m.box(foot, u, (0.48, 0.48), low + 2.54, low + 2.78, STONE, True)
