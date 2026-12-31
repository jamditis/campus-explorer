"""Low shops that reach back to Franklin Street: the high white panel over its front there with
a box sign, and the grey side wall that rises behind the corner. The rest is the kit's, as the
look says it (looks/0_-2.json). After photographs of August 2018, which show only the north corner.
The blue globe on the sign wall of the phone shop two doors south is here too: a look has no word
for it.
UNVERIFIED: every height, how far the high part of the side wall runs and how far the panel does."""

import math
from pathlib import Path

import build as kit
import looks
from facade import Wall
from shapely.geometry import LineString, Polygon

ID = "786603400"
CORNER = (67.49, -270.81)  # on Franklin Street, to the north
HIGH = 7.4  # the top of the panel and of the side wall beside it
MATS = {
    "panel": looks.paint("#e6e7e3", "metal"),
    "side": looks.material("stucco", "#c6c8c5"),
    "cap": looks.paint("#8b8e8d"),
    "box": looks.paint("#2a2a24", "metal"),
}


def build(m, p):
    known = looks.table(Path(__file__).parents[1])[ID]
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    me = Polygon(b["body"][0][0]).buffer(0)
    near = [(s, q["body"][0][1] or q["low"] + 7) for q in p.d["buildings"] if q["id"] != ID
            for s in [Polygon(q["body"][0][0]).buffer(0)] if s.distance(me) < 2]  # fmt: skip
    detail = 2 if me.distance(LineString(p.own.ROUTE)) < p.own.NEAR else 1
    kit.block(m, p, b, known, looks.of(b, known), near, p.shape("road"), detail)
    kit.units(m, me, kit.first_roof(b, known), ID, [])
    with m.inferred():
        street(m, b["low"], b["body"][0][1])
        side(m, b["low"], b["body"][0][1])
    globe(m, next(q for q in p.d["buildings"] if q["id"] == "786603397")["low"])


def globe(m, low):
    """The blue globe left of the letters, with its paler bands."""
    blue, pale = looks.paint("#1688c9", "metal"), looks.paint("#d8ecf6", "metal")
    w = Wall(m, (3.79, -305.26), (1.66, -319.06), {})
    s, z, r = w.len * 0.665 - 1.05, low + 3.55, 0.28
    turns = [2 * math.pi * k / 20 for k in range(20)]
    m.poly([w.at(s + r * math.cos(t), z + r * math.sin(t), 0.085) for t in turns], blue)
    for y, a, b in ((0.12, -0.17, 0.08), (0.02, -0.2, 0.13), (-0.08, -0.17, 0.12)):
        ring = [(a, y - 0.018), (b, y - 0.018), (b, y + 0.018), (a, y + 0.018)]
        m.poly([w.at(s + x, z + q, 0.092) for x, q in ring], pale)


def street(m, low, top):
    """The back of the panel, which stands free over the roof, and the sign before it."""
    w = Wall(m, (74.25, -284.14), CORNER, MATS)
    z = low + HIGH
    w.slab(0, w.len, top - 0.1, z, 0.0, "panel", back=-0.3)
    behind(w, [(0, top - 0.7), (w.len, top - 0.7), (w.len, z), (0, z)], "panel")
    s, z = w.len - 4.0, low + 3.4
    w.slab(s - 0.06, s + 0.06, z + 1.1, z + 1.22, 0.75, "box", back=0.45)
    w.slab(s - 0.06, s + 0.06, z + 0.25, z + 0.37, 0.75, "box", back=0.45)
    w.slab(s - 0.175, s + 0.175, z, z + 1.4, 1.85, "box", back=0.7)
    m.poly([w.at(s + 0.175, z, 0.7), w.at(s - 0.175, z, 0.7), w.at(s - 0.175, z + 1.4, 0.7),
            w.at(s + 0.175, z + 1.4, 0.7)], MATS["box"])  # fmt: skip


def behind(w, line, mat):
    w.m.poly([w.at(s, z, -0.3) for s, z in line[::-1]], w.mats[mat])


def side(m, low, top):
    """The side wall over the kit's: level for 2.7 m from the street, a steep rise, level again."""
    w, z = Wall(m, CORNER, (51.13, -278.24), MATS), low + HIGH
    line = [(0, z), (2.7, z), (4.7, z + 1.3), (w.len, z + 1.3)]
    for (a, y0), (b, y1) in zip(line, line[1:], strict=False):
        for foot, out in ((top - 0.1, 0.012), (top - 0.7, None)):
            ring = [(a, foot), (b, foot), (b, y1), (a, y0)]
            if out is None:
                behind(w, ring, "side")
            else:
                m.poly([w.at(*q, out) for q in ring], MATS["side"])
        cap = [(a, y0), (b, y1)]
        m.poly([w.at(a, y0, 0.06), w.at(b, y1, 0.06), w.at(b, y1, -0.34), w.at(a, y0, -0.34)],
               MATS["cap"])  # fmt: skip
        for out, way in ((0.06, 1), (-0.34, -1)):
            face = [(s, y - 0.12) for s, y in cap] + cap[::-1]
            m.poly([w.at(*q, out) for q in face][::way], MATS["cap"])
    s, y = line[-1]
    m.poly([w.at(s, top - 0.1, 0.012), w.at(s, top - 0.1, -0.3), w.at(s, y, -0.3),
            w.at(s, y, 0.012)], MATS["side"])  # fmt: skip
