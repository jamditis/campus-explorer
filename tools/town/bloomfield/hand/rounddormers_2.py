"""A house on Belleville Avenue: the kit's house from its look (looks/2_1.json), its dormers at the
front and at both sides with round tops, as they were seen in the street in 2025, which a look
cannot say; the one at the back has a gable (seen from the air).
UNVERIFIED: the sizes and the places of the dormers."""

import math
from pathlib import Path

import houses
import looks
import sides
from facade import Wall
from shapely.geometry import Point

ID = "s465_316"
STEPS, OVER = 10, 0.12  # the faces of a round roof, and how far it stands out


def dormer(h, d):
    """A dormer (the row of houses.House.dormer) under a half-round roof."""
    x0, x1, y0, y1, s, top = d
    axis, sign, way = (0 if s in "sn" else 1), h.sign(s), 1 if s in "sw" else -1
    a, b = sorted(sign * k for k in ((x0, x1) if axis == 0 else (y0, y1)))
    front = {"s": y0, "n": y1, "w": x0, "e": x1}[s]
    p = next(q for q in h.solids if q.x0 <= (x0 + x1) / 2 <= q.x1 and q.y0 <= (y0 + y1) / 2 <= q.y1)
    edge = h.face_of(p, s)
    foot, far = p.low + p.climb(abs(front - edge)) - 0.1, edge + way * p.run_to(top - p.low)
    mid, half = (a + b) / 2, (b - a) / 2
    spring = top - half
    spot = lambda t, q: (sign * t, q) if axis == 0 else (q, sign * t)  # noqa: E731
    turns = [(math.cos(math.pi * k / STEPS), math.sin(math.pi * k / STEPS))
             for k in range(STEPS + 1)]  # fmt: skip
    arch = lambda r, q: [(*spot(mid + r * c, q), spring + r * n) for c, n in turns]  # noqa: E731
    h.face([(*spot(a, front), foot), (*spot(b, front), foot), *arch(half, front)], "wall")
    for t, ends in ((a, (far, front)), (b, (front, far))):
        q, r = (spot(t, e) for e in ends)
        h.face([(*q, foot), (*r, foot), (*r, spring), (*q, spring)], "wall")
    near = front - way * OVER
    out, inner = arch(half + OVER, near), arch(half, near)
    back, wall = arch(half + OVER, far), arch(half, front)
    for k in range(STEPS):
        h.face([out[k], back[k], back[k + 1], out[k + 1]], "roof")
        h.face([inner[k], out[k], out[k + 1], inner[k + 1]], "trim")
        h.face([wall[k], inner[k], inner[k + 1], wall[k + 1]], "trim")
    w = Wall(h.m, h.xy(*spot(a, front)), h.xy(*spot(b, front)), h.mats)
    sill, wide = foot + 0.4, 2 * half - 0.75
    sides.flat_window(w, half, h.low + sill, wide, spring + wide / 2 - sill, h.look, "arch")


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    road, known = p.shape("road"), looks.table(Path(__file__).parents[1])[ID]
    b = looks.shaped(b, known)
    h = houses.House(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
    rows = h.look["dormers"]
    h.look["dormers"] = [d for d in rows if d["side"] == "back"]
    with m.inferred(looks.guessed(b, known).__contains__):
        h.build(p.own.detail(Point(b["at"])))
        for d in rows:
            if d["side"] != "back":
                dormer(h, h.dormer_row(d))
    if h.doorway:
        p.homes.append((ID, *h.doorway))
    p.fronts += h.fronts
