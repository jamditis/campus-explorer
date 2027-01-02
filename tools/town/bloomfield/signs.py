"""The college's signs at its corners: a red board with gold letters and the round seal on a low
wall, at most of them beside a pier of rough pale pink-grey stone with a flat cap.

Measured on "Bloomfield Historic District - Bloomfield College 1 Park Place 01.jpg" of Wikimedia
Commons: the board is 3 metres long, the pier there 2.8 metres high. From the street in 2020, 2021
and 2026: only the sign at Park Place has the seal at the right end, beside its pier; the others
have it at the left. The pier of College Hall's sign stands at the left, that of Seibert Hall's at
the end of the hedge, about 2 metres high; the arts center's sign has none. UNVERIFIED: the size of
the pier at College Hall, an estimate against the board.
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
STONE = ("concrete", "trim_b7a29b", "#b7a29b")  # pale pink-grey, as are the blocks of a pier
BLOCKS = tuple(("concrete", f"trim_{c}", f"#{c}") for c in ("ab958e", "bca79f", "9f8982", "c4b2aa"))
JOINT = ("concrete", "trim_86746e", "#86746e")
BRICK = ("brick", "wall_8a5a4a", "#8a5a4a")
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


def pillar(m, c, u, low, high):
    """A square pier of rough blocks, two in each course, with a flat cap."""
    v, count = (-u[1], u[0]), round((high - 0.2) / 0.36)
    step = (high - 0.2) / count
    m.box(c, u, (0.4, 0.4), low - 0.4, low + high - 0.2, JOINT)
    for k in range(count):
        z, way = low + k * step, (u, v)[k % 2]
        cut = 0.12 * math.sin(k * 2.3)
        for j, (a, b) in enumerate(((-0.45, cut - 0.012), (cut + 0.012, 0.45))):
            half = 0.45 - 0.025 * (0.5 + 0.5 * math.sin(k * 3.1 + 2 * j))
            mid = ((a + b) / 2 * way[0] + c[0], (a + b) / 2 * way[1] + c[1])
            m.box(mid, way, ((b - a) / 2, half), z + 0.012, z + step - 0.012,
                  BLOCKS[(3 * k + 2 * j + k // 3) % 4], True)  # fmt: skip
    m.box(c, u, (0.52, 0.52), low + high - 0.2, low + high, STONE, True)


def sign(m, ground, at, along, pier="right", over=(), seal=None, tall=2.78, both=False):
    """The board with its middle at `at`; `along`: the unit vector from its left to its right end as
    one reads it; `over`: small lines over the college's name; `pier`: the end with the pier, or
    False; `seal`: the end with the round seal, else that of the pier, or the left; `tall`: the
    height of the pier; `both`: the words stand on the back too, the seal at the same post.
    """
    seal = seal or pier or "left"
    u, back = along, (-along[1], along[0])
    spot = lambda s, t: (at[0] + u[0] * s + back[0] * t, at[1] + u[1] * s + back[1] * t)  # noqa: E731
    low = ground(*at)
    base, top = low + 0.62, low + 1.52
    m.box(spot(0, 0.12), u, (1.55, 0.24), low - 0.4, base - 0.08,
          BRICK if pier == "left" else BLOCKS[0])  # fmt: skip
    m.box(spot(0, 0.12), u, (1.6, 0.3), base - 0.08, base, STONE)
    m.box(spot(0, 0.1), u, (1.5, 0.09), base, top, WHITE)
    board(Wall(m, spot(-1.5, 0), spot(1.5, 0), MATS), base, over, seal)
    if both:
        other = "left" if seal == "right" else "right"
        board(Wall(m, spot(1.5, 0.2), spot(-1.5, 0.2), MATS), base, over, other)
    m.box(spot(0, 0.1), u, (1.56, 0.15), top, top + 0.05, CREAM, True)
    if pier:
        side = 1.95 if pier == "right" else -1.95
        pillar(m, spot(side, 0.45 if seal == pier == "right" else 0.12), u, low, tall)


def board(w, base, over, seal):
    """One face of the college's sign: the red board, the words and the round seal."""
    m, top = w.m, base + 0.9
    w.flat(0.06, 2.94, base + 0.06, top - 0.06, "red", 0.01)
    name, middle = (0.95, 2.3) if seal == "right" else (2.05, 0.7)
    font = {"wide": 0.66, "face": "DejaVu Serif"}
    down = 0.09 if over else 0.0
    write(w, "BLOOMFIELD", 0.21 - down / 4, name, base + 0.5 - down, "gold", 0.03, **font)
    write(w, "COLLEGE", 0.21 - down / 4, name, base + 0.19 - down / 2, "gold", 0.03, **font)
    for k, line in enumerate(over):
        write(w, line, 0.07, name, base + 0.75 - 0.1 * k, "gold", 0.03, 0.8)
    c = (middle, base + 0.62)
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
