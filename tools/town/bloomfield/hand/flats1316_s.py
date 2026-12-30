"""The brick apartment house on Broad Street with what its look (looks/0_3.json) cannot say: the
white chimneys, the round vent and the stair head on its flat roof, and the entry.

The roof: seen over the north wall in the photograph of 25 September 2021 that the look names; the
places from the marks on the aerial of 2020. The entry's transom, sidelights and metal scrollwork:
the NJDEP survey names them; the white arch over it was seen in the street in October 2026.
UNVERIFIED: their sizes, the pattern, the objects' depth, how flat the arch is."""

import math
from pathlib import Path

import build as town
import looks
import sides
from facade import Wall
from shapely.geometry import LineString, Polygon

ID = "1316392823"
WHITE, CAP = looks.paint("#e4e3de"), looks.paint("#7d7e7c", "metal")
# x, y, half its length and width, metres over the parapet
STACKS = [(60.6, 491.0, 0.4, 0.4, 1.4), (58.6, 491.3, 0.5, 0.5, 1.9), (59.0, 499.4, 0.3, 0.3, 1.2)]
VENTS = [(60.4, 499.0, 0.6, 1.6), (53.0, 497.6, 0.6, 1.5)]
HEAD = (57.0, 498.0)  # the stair's, with a sloping roof


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    known = looks.table(Path(__file__).parent.parent)[ID]
    look, ground = looks.of(b, known), Polygon(b["body"][0][0])
    near = [
        (Polygon(q["body"][0][0]).buffer(0), q["body"][0][1] or q["low"] + 7.0)
        for q in p.d["buildings"]
        if q["id"] != ID
    ]
    near = [q for q in near if q[0].distance(ground) < 2]
    far = ground.distance(LineString(p.own.ROUTE))
    town.block(m, p, b, known, look, near, p.shape("road"), 2 if far < p.own.NEAR else 1)
    ring = b["body"][0][0]
    a, c = ring[10], ring[11]  # the front, from its left end
    d = math.dist(a, c)
    u = ((c[0] - a[0]) / d, (c[1] - a[1]) / d)
    top = b["body"][0][1]
    along = town.fronts.Block(
        m, ring, b["low"], top, known, look["mats"], town.heading(b, known, p.shape("road"))
    )
    lo, hi = along.extent["front"]
    way = along.along("front")
    mid = (lo + hi) / 2 - a[0] * way[0] - a[1] * way[1]  # where the look puts its door
    with m.inferred():
        roof(m, u, top - known["parapet"], top)
        entry(
            Wall(m, a, c, look["mats"] | {"iron": looks.paint("#2b2d2e", "metal")}),
            b["low"] + known["levels"][1],
            mid,
        )


def roof(m, u, z, top):
    for x, y, h, w, high in STACKS:
        m.box((x, y), u, (h, w), z, top + high, WHITE)
        m.box((x, y), u, (h * 0.6, w * 0.6), top + high, top + high + 0.2, CAP)
    for x, y, r, high in VENTS:
        turn = [math.tau * k / 10 for k in range(10)]
        for r1, z0, z1, mat in (
            (r, z, top + high, WHITE),
            (r + 0.06, top + high, top + high + 0.12, CAP),
        ):
            pts = [(x + r1 * math.cos(t), y + r1 * math.sin(t)) for t in turn]
            m.prism(pts, z0, z1, mat, bottom=True)
    v = (u[1], -u[0])  # out of the front

    # noqa: E731
    def at(s, o, h):
        return (HEAD[0] + u[0] * s + v[0] * o, HEAD[1] + u[1] * s + v[1] * o, h)

    low, high = top + 0.3, top + 1.5
    m.poly([at(-1, 1.2, z), at(1, 1.2, z), at(1, 1.2, high), at(-1, 1.2, high)], WHITE)
    m.poly([at(1, -1.2, z), at(-1, -1.2, z), at(-1, -1.2, low), at(1, -1.2, low)], WHITE)
    m.poly([at(1, 1.2, z), at(1, -1.2, z), at(1, -1.2, low), at(1, 1.2, high)], WHITE)
    m.poly([at(-1, -1.2, z), at(-1, 1.2, z), at(-1, 1.2, high), at(-1, -1.2, low)], WHITE)
    m.poly([at(-1, 1.2, high), at(1, 1.2, high), at(1, -1.2, low), at(-1, -1.2, low)], CAP)


def entry(w, z, s):
    """Beside and over the double door of the look (1.7 by 2.4 m): sidelights, and a flat arch of
    white stone round a glazed one."""
    half, side, head = 0.85, 0.42, 2.4
    out = half + side + 0.1
    w.flat(s - out - 0.12, s - half, z, z + head, "trim", 0.03)
    w.flat(s + half, s + out + 0.12, z, z + head, "trim", 0.03)
    for way in (-1, 1):
        a, c = sorted((s + way * (half + 0.1), s + way * (half + 0.1 + side)))
        w.flat(a, c, z + 0.5, z + head, "glass", 0.04)
        for k in range(5):
            sides.ring(w, (a + c) / 2, z + 0.7 + 0.38 * k, 0.15, 0.03, "iron", math.tau, 10, 0.05)
    foot = z + head + 0.02
    turn = [math.pi * k / 16 for k in range(17)]
    curve = lambda r, h: [(s + r * math.cos(t), foot + h * math.sin(t)) for t in turn]  # noqa: E731
    outer, inner = curve(out + 0.5, 1.12), curve(out, 0.72)
    white = looks.paint("#eeeade")
    w.m.poly([w.at(*q, 0.04) for q in inner], w.mats["glass"])
    for a, b, c, d in zip(inner, outer, outer[1:], inner[1:], strict=False):
        w.m.poly([w.at(*q, 0.2) for q in (a, b, c, d)], white)
        w.m.poly([w.at(*b), w.at(*c), w.at(*c, 0.2), w.at(*b, 0.2)], white)
        w.m.poly([w.at(*a, 0.2), w.at(*d, 0.2), w.at(*d, 0.04), w.at(*a, 0.04)], white)
    w.slab(s - 0.16, s + 0.16, foot + 0.66, foot + 1.22, 0.26, "trim")  # the keystone
    w.flat(s - out, s + out, foot - 0.04, foot + 0.05, "trim", 0.06)
    for t in (0.25, 0.5, 0.75):  # the bars of the fan
        x, y = out * math.cos(math.pi * t), 0.72 * math.sin(math.pi * t)
        w.m.poly([w.at(s - 0.03, foot, 0.06), w.at(s + 0.03, foot, 0.06),
                  w.at(s + x + 0.03, foot + y, 0.06), w.at(s + x - 0.03, foot + y, 0.06)],
                 w.mats["iron"])  # fmt: skip
    for k in (-1, 1):  # on the glass of both leaves
        for h in (1.0, 1.45, 1.9):
            sides.ring(w, s + k * half / 2, z + h, 0.17, 0.03, "iron", math.tau, 10, -0.1)
