"""Murdoch Shoes on Bloomfield Avenue. The street lies lower than the ground behind, from which the
plan measures: here the shop's floor and the stair's door stand at the pavement. On the roof stands
the frame of a billboard (seen in the street, October 2026). UNVERIFIED: the frame's measures."""

import math
from pathlib import Path

import build as kit
import looks
from looks import paint
from shapely.geometry import LineString, Polygon

ID = "1238417701"
STEEL = paint("#4b4d4f", "metal")


def build(m, p):
    known = looks.table(Path(__file__).parents[1])[ID]
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    a, c = b["body"][0][0][:2]  # the two ends of its front
    b = b | {"low": min(p.z(*a), p.z(*c)) + 0.02}
    me = Polygon(b["body"][0][0]).buffer(0)
    near = [(s, q["body"][0][1]) for q in p.d["buildings"] if q["id"] != ID
            for s in [Polygon(q["body"][0][0]).buffer(0)] if s.distance(me) < 2]  # fmt: skip
    kit.block(m, p, b, known, looks.of(b, known), near, p.shape("road"), 2)
    with m.inferred():
        billboard(m, a, c, b["body"][-1][1] - known.get("parapet", 0.6))


def billboard(m, a, c, z):
    """Posts with their struts and the rails between them, no board."""
    d = math.dist(a, c)
    u = ((c[0] - a[0]) / d, (c[1] - a[1]) / d)
    v = (-u[1], u[0])  # into the roof
    if LineString([a, c]).parallel_offset(1, "left").centroid.x < (a[0] + c[0]) / 2:
        v = (u[1], -u[0])
    at = lambda s, t: (a[0] + u[0] * s + v[0] * t, a[1] + u[1] * s + v[1] * t)  # noqa: E731
    for s in (0.7, d / 2, d - 0.7):
        m.box(at(s, 1.6), u, (0.06, 0.06), z, z + 3.6, STEEL)
        m.box(at(s, 3.2), u, (0.05, 0.05), z, z + 1.8, STEEL)
        m.box(at(s, 2.4), v, (0.8, 0.04), z + 1.7, z + 1.8, STEEL, bottom=True)
    for h in (0.9, 1.8, 2.7, 3.5):
        m.box(at(d / 2, 1.6), u, (d / 2 - 0.6, 0.04), z + h, z + h + 0.1, STEEL, bottom=True)
