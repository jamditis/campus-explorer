"""The house on Montgomery Street with a closed porch of white boards: the kit's house from its look
in looks/2_-3.json, and the walls of the porch, which a look cannot say, after the street photograph
of 2018 that the look names: clapboard up to the sills, three lights under one wide fan on the west,
a fan over the door and over the narrow light on each side of it. UNVERIFIED: its east side."""

import math

import looks
import sides
from facade import Wall

ID = "1289132307"
WHITE = "#f0efe9"


def fans(h):
    """The walls of the porch: boards of the house's clapboard up to the sills, over them white wood
    with three lights under a wide fan, and a fan over the door and the light on each side of it."""
    from hand_franklinhouses_3 import arch

    p = next(q for q in h.parts if q is not h.main and q.kind == "hip")
    i, z, head = 0.25, h.low + h.base, h.low + p.low - 0.02
    sill, top = z + 0.78, z + 1.95
    x0, x1, y0, y1 = p.x0 + i, p.x1 - i, p.y0 + i, p.y1
    mats = h.mats | {"white": looks.paint(WHITE, "wood")}

    def light(w, s, wide, low, bars):
        w.flat(s - wide / 2, s + wide / 2, low, top, "glass", 0.02)
        for k in range(1, bars + 1):
            q = low + (top - low) * k / (bars + 1)
            w.flat(s - wide / 2, s + wide / 2, q - 0.02, q + 0.02, "white", 0.03)

    def fan(w, s, z, half, high, mat="glass"):
        arch(w, s, z, half, high, mat, 0.02)
        arch(w, s, z, half, high, "white", 0.035, 0.06)
        for t in (0.25, 0.5, 0.75):
            c, d = half * math.cos(math.pi * t), high * math.sin(math.pi * t)
            line = [(s - 0.012, z), (s + 0.012, z), (s + c + 0.012, z + d), (s + c - 0.012, z + d)]
            w.m.poly([w.at(*q, 0.03) for q in line], w.mats["white"])

    def side(a, b):
        w = Wall(h.m, h.xy(*a), h.xy(*b), mats)
        w.flat(0, w.len, z, sill, "wall")
        w.flat(0, w.len, sill, head, "white")
        w.slab(0, w.len, sill - 0.1, sill, 0.06, "white")
        return w

    w = side((x0, y0), (x1, y0))
    t = min(max(h.groups[0][0] - x0, 0.6), w.len - 0.6)
    w.flat(t - 0.56, t + 0.56, z, sill, "white", 0.065)
    sides.door(w, t - 0.46, t + 0.46, z, z + 2.0, "door", {}, 0.0, 2)
    w.flat(t - 0.33, t + 0.33, z + 0.95, z + 1.85, "glass", 0.04)
    fan(w, t, z + 2.08, 0.42, 0.36)
    for s in (t - 0.95, t + 0.95):
        light(w, s, 0.42, sill, 2)
        fan(w, s, z + 2.08, 0.2, 0.3)
    each = 0.62
    for a, b, guess in (((x0, y1), (x0, y0), False), ((x1, y0), (x1, y1), True)):
        with h.m.inferred(lambda mat, guess=guess: guess):  # no picture shows the east side
            w = side(a, b)
            c = w.len / 2
            for k in (-1, 0, 1):
                light(w, c + k * (each + 0.1), each, sill, 1)
            fan(w, c, z + 2.08, 0.95, 0.42)


def build(m, p):
    from hand_franklinhouses_3 import raised  # byhand.py has loaded every module by now

    # to the kit an open porch without posts: its floor, steps, ceiling and roof
    h = raised(m, p, ID, porch={"kind": "open", "posts": "none", "rail": False})
    if h:
        fans(h)
