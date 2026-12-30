"""The post office of 1936 in Glen Ridge: the frieze with its letters, the arched doorway and the
cupola, measured on a photograph (Glen_Ridge_PO_jeh.JPG on Wikimedia Commons). The house itself is
the one of its look (looks/-4_2.json)."""

import math
from pathlib import Path

import houses
import letters
import looks
import sides
from facade import Wall
from forms import ring, turned

ID = "s-594_351"
WHITE = looks.paint("#f3f2ed")
COPPER = ("metal", "trim_6f8f82", "#6f8f82")
GREEN = looks.paint("#34453e")
ARCH = looks.material("brick", "#8a5444")
INK = looks.paint("#2c2d2e", "metal")


def lights(w, a, b, c, d, cols, rows, out, wide=0.03):
    """The bars of a window from a to b and from c to d."""
    for k in range(1, cols):
        s = a + (b - a) * k / cols
        w.flat(s - wide / 2, s + wide / 2, c, d, "trim", out)
    for k in range(1, rows):
        z = c + (d - c) * k / rows
        half = wide if 2 * k == rows else wide / 2
        w.flat(a, b, z - half, z + half, "trim", out)


def windows(h, w):
    """The wide white frames flush with the brick, the small panes, a stone lintel and sill."""
    for at, kind, more in h.look["windows"]["front"]["1"]:
        if kind != "tall":
            continue
        s, c = w.len * at, h.low + h.base + more["sill"]
        a, b, d, k = s - more["w"] / 2, s + more["w"] / 2, c + more["h"], 0.13
        for r in (
            (a - k, a, c - k, d + k),
            (b, b + k, c - k, d + k),
            (a, b, d, d + k),
            (a, b, c - k, c),
        ):
            w.slab(*r, 0.05, "trim", back=-0.12)
        lights(w, a, b, c, d, 4, 6, -0.12)
        w.slab(a - 0.28, b + 0.28, d + k, d + k + 0.2, 0.06, "sill")
        w.slab(a - 0.18, b + 0.18, c - k - 0.12, c - k, 0.09, "sill")


# one half of the eagle (its body, its wing in three pieces), the other half is its mirror
EAGLE = [
    [(0, 0.07), (0.11, 0.07), (0.17, 0.3), (0.1, 0.5), (0, 0.52)],
    [(0.1, 0.24), (0.25, 0.2), (0.31, 0.62), (0.1, 0.48)],
    [(0.25, 0.2), (0.41, 0.15), (0.48, 0.6), (0.31, 0.62)],
    [(0.41, 0.15), (0.53, 0.11), (0.59, 0.46), (0.48, 0.6)],
    [(0, 0), (0.62, 0), (0.62, 0.05), (0, 0.05)],
]
HEAD = [
    [(-0.06, 0.5), (0.06, 0.5), (0.08, 0.64), (0.02, 0.7), (-0.06, 0.69), (-0.09, 0.62)],
    [(-0.17, 0.59), (-0.08, 0.6), (-0.06, 0.68)],
]


def doorway(h, w):
    """White pilasters, narrow panes beside the door, a fan over it, an entablature with the name of
    the town and a wide half round with the eagle."""
    z, s = h.low + h.base, w.len * 0.52
    door, tall = 0.52, 2.1
    for a, b in ((s - 1.38, s - door), (s + door, s + 1.38)):
        w.flat(a, b, z, z + 2.8, "trim", 0.05)
    w.flat(s - door, s + door, z + tall, z + 2.8, "trim", 0.05)
    for a in (s - door, s + door - 0.015):  # the sides of the opening
        w.slab(a, a + 0.015, z, z + tall, 0.05, "trim", back=-0.16)
    lights(w, s - door + 0.13, s + door - 0.13, z + 1.05, z + tall - 0.13, 3, 3, -0.11, 0.035)
    for a in (s - 0.85, s + 0.62):
        w.flat(a, a + 0.23, z + 1.05, z + tall - 0.1, "glass", 0.065)
        lights(w, a, a + 0.23, z + 1.05, z + tall - 0.1, 1, 4, 0.08)
    for k in (-1, 1):
        c = s + k * 1.12
        w.slab(c - 0.21, c + 0.21, z, z + 0.25, 0.24, "trim")
        w.slab(c - 0.17, c + 0.17, z + 0.25, z + 2.66, 0.18, "trim")
        w.slab(c - 0.21, c + 0.21, z + 2.66, z + 2.78, 0.24, "trim")
    a, b, c, d = s - 0.76, s + 0.76, z + 2.24, z + 2.68
    w.flat(a, b, c, d, "glass", 0.065)
    for k in range(1, 8):  # the rays of the fan, as far as the edge of its pane
        t, e = math.pi * k / 8, 0.016
        x, y = math.cos(t), math.sin(t)
        r = min(0.76 / max(abs(x), 1e-6), 0.44 / y)
        q = [
            (s + y * e, c - x * e),
            (s + r * x + y * e, c + r * y - x * e),
            (s + r * x - y * e, c + r * y + x * e),
            (s - y * e, c + x * e),
        ]
        w.m.poly([w.at(*p, 0.085) for p in q], WHITE)
    for r in (0.2, 0.4):
        sides.ring(w, s, c, r, 0.03, "trim", out=0.09)
    w.slab(s - 1.4, s + 1.4, z + 2.78, z + 3.1, 0.22, "trim")
    letters.write(w, "GLEN RIDGE, NEW JERSEY", 0.11, s, z + 2.89, "ink", 0.235)
    w.slab(s - 1.5, s + 1.5, z + 3.1, z + 3.2, 0.34, "trim")
    foot, n = z + 3.2, 16
    turn = [math.pi * k / n for k in range(n + 1)]
    oval = lambda k, q: (s + 1.36 * k * math.cos(q), foot + 0.86 * k * math.sin(q))  # noqa: E731
    w.m.poly([w.at(*oval(1, q), 0.03) for q in turn], WHITE)
    for p, q in zip(turn, turn[1:], strict=False):  # its brick arch
        w.m.poly(
            [w.at(*r, 0.035) for r in (oval(1, p), oval(1.13, p), oval(1.13, q), oval(1, q))], ARCH
        )
    for piece in EAGLE:
        w.m.poly([w.at(s + x, foot + 0.03 + y, 0.07) for x, y in piece], GREEN)
        w.m.poly([w.at(s - x, foot + 0.03 + y, 0.07) for x, y in piece[::-1]], GREEN)
    for piece in HEAD:
        w.m.poly([w.at(s + x, foot + 0.03 + y, 0.075) for x, y in piece], GREEN)
    for t in (s - 1.95, s + 1.95):  # lanterns
        w.slab(t - 0.1, t + 0.1, z + 1.95, z + 2.45, 0.24, "iron")


def cupola(h):
    m, low = h.m, h.low
    p = h.parts[0]
    c, top = h.xy((p.x0 + p.x1) / 2, p.y0 + (p.y1 - p.y0) * 0.5), low + p.top()
    turn = math.atan2(h.u[1], h.u[0]) + math.pi / 4
    k = math.sqrt(2)
    turned(
        m,
        c,
        [
            (0.85 * k, top - 0.6),
            (0.85 * k, top + 0.55),
            (0.72 * k, top + 0.6),
            (0.72 * k, top + 2.35),
            (0.86 * k, top + 2.45),
            (0.86 * k, top + 2.6),
        ],
        WHITE,
        4,
        turn,
    )
    turned(
        m,
        c,
        [
            (0.88 * k, top + 2.6),
            (0.4 * k, top + 2.95),
            (0.16 * k, top + 3.4),
            (0.05, top + 3.8),
            (0.025, top + 4.9),
            (0, top + 4.95),
        ],
        COPPER,
        4,
        turn,
    )
    m.box((c[0], c[1]), h.v, (0.32, 0.015), top + 4.45, top + 4.5, COPPER, bottom=True)
    pts = ring(c, 0.72 * k, 4, turn)
    for i in range(4):
        w = Wall(m, pts[i], pts[(i + 1) % 4], h.mats | {"glass": GREEN})
        sides.flat_window(w, w.len / 2, top + 0.85, 0.55, 1.25, h.look, "arch", panes=False)


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    known = looks.table(Path(__file__).parents[1])[ID]
    rows = b["says"]["windows"]  # the kit's bars are left out: windows() draws broader ones
    bare = [[at, kind, more | {"panes": [1, 1, 1, 1]}] for at, kind, more in rows["front"]["1"]]
    b = b | {"says": b["says"] | {"windows": rows | {"front": {"1": bare}}}}
    h = houses.House(m, b, looks.home_mats(b, known), p.z)
    with m.inferred(looks.guessed(b, known).__contains__):
        h.build(2)
    front = h.parts[0].side("w")
    w = Wall(m, h.xy(*front[0]), h.xy(*front[1]), h.mats | {"ink": INK})
    z = h.low + h.parts[0].low
    w.slab(-0.05, w.len + 0.05, z - 0.95, z - 0.2, 0.07, "trim")
    letters.write(w, "UNITED STATES POST OFFICE", 0.24, w.len * 0.52, z - 0.75, "ink", 0.09)
    windows(h, w)
    doorway(h, w)
    cupola(h)
    if h.doorway:
        p.homes.append((ID, *h.doorway))
    p.fronts += h.fronts
