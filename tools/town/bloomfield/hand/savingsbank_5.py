"""The old savings bank on Broad Street: large, of tan brick, its north side blank but for big
raised letters (seen in the street, October 2026). The kit draws it from its look
(looks/0_-3.json), here are the letters, which a look cannot say. UNVERIFIED: their size, place
and colour; the whole front."""

from pathlib import Path

import build as kit
import letters
import looks
from facade import Wall
from shapely.geometry import Polygon

ID = "786603396"


def build(m, p):
    known = looks.table(Path(__file__).parents[1])[ID]
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    me = Polygon(b["body"][0][0]).buffer(0)
    near = [(s, q["body"][0][1]) for q in p.d["buildings"] if q["id"] != ID
            for s in [Polygon(q["body"][0][0]).buffer(0)] if s.distance(me) < 2]  # fmt: skip
    kit.block(m, p, b, known, looks.of(b, known), near, p.shape("road"), 2)
    ring = b["body"][0][0]
    mats = {"face": looks.paint("#5a4a3a"), "edge": looks.paint("#3f342a")}
    w = Wall(m, ring[6], ring[0], mats)  # the north side, from its left end seen from outside
    with m.inferred():
        for mat, out in (("edge", 0.03), ("edge", 0.07), ("face", 0.12)):  # the letters' depth
            letters.write(w, "SAVINGS BANK", 1.3, w.len * 0.6, b["low"] + 8.6, mat, out)
