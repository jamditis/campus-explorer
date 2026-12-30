"""The old savings bank on Broad Street: large, of tan brick, its north side blank but for big
raised letters, its front a field of green glass in a wide grey frame (seen in the street, October
2026). The kit draws it from its look (looks/0_-3.json), here are the letters and the green of the
glass, which a look cannot say. UNVERIFIED: the letters' size, place and colour."""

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
    tinted(Wall(m, ring[0], ring[1], {"glass": ("glass", "window", "#4f7a6c")}), b["low"])
    mats = {"face": looks.paint("#5a4a3a"), "edge": looks.paint("#3f342a")}
    w = Wall(m, ring[6], ring[0], mats)  # the north side, from its left end seen from outside
    with m.inferred():
        for mat, out in (("edge", 0.03), ("edge", 0.07), ("face", 0.12)):  # the letters' depth
            letters.write(w, "SAVINGS BANK", 1.3, w.len * 0.6, b["low"] + 8.6, mat, out)


def tinted(w, z):
    """The tint of the front's glass, just before the kit's panes and behind their frames."""
    mid, half = w.len / 2, 6.45
    w.flat(w.len * 0.31 + 0.08, w.len * 0.8583 - 0.08, z + 0.15, z + 2.95, "glass", -0.112)
    for low, high in ((4.5, 7.0), (7.6, 10.55)):
        w.flat(mid - half, mid + half, z + low, z + high, "glass", -0.15)
