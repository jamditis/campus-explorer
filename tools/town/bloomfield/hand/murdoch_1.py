"""Murdoch Shoes on Bloomfield Avenue. The street lies lower than the ground behind, from which the
plan measures: here the shop's floor and the stair's door stand at the pavement. In the parapet are
grey letters (seen in the street, October 2026). The billboard on the roof is in avenuesigns.py.
UNVERIFIED: the letters' size."""

from pathlib import Path

import build as kit
import letters
import looks
from facade import Wall
from looks import paint
from shapely.geometry import Polygon

ID = "1238417701"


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
        w = Wall(m, a, c, {"ink": paint("#a4a8a8", "metal")})
        letters.write(w, "MURDOCH SHOES", 0.3, w.len / 2, b["body"][-1][1] - 0.35, "ink", 0.05)
