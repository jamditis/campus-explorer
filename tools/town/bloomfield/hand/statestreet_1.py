"""Two low buildings by the park at State Street, built by the kit from their looks
(looks/-1_-1.json), each with one thing that no look can say: the State Street Building's name in
two lines of dark letters on the raised middle of its parapet (photographs of August 2018), and the
low white gable over the door of the brick building at the corner of Liberty Street (picture in a
letting flyer; white since it was seen in the street in 2026).
UNVERIFIED: the sizes of both."""

from pathlib import Path

import build as kit
import letters
import looks
from facade import Wall
from shapely.geometry import Polygon

SHOPS, BRICK = "1238417702", "1126027209"
IDS = (SHOPS, BRICK)


def build(m, p):
    table = looks.table(Path(__file__).parents[1])
    for b in [q for q in p.d["buildings"] if q["id"] in IDS]:
        known, ring = table[b["id"]], b["body"][0][0]
        me = Polygon(ring).buffer(0)
        near = [(s, q["body"][0][1]) for q in p.d["buildings"] if q["id"] != b["id"]
                for s in [Polygon(q["body"][0][0]).buffer(0)] if s.distance(me) < 2]  # fmt: skip
        kit.block(m, p, b, known, looks.of(b, known), near, p.shape("road"), 2)
        if b["id"] == SHOPS:
            name(Wall(m, ring[0], ring[1], {"ink": looks.paint("#3a3532")}), b["low"])
        else:
            white = {"white": looks.material("stucco", "#efeee9")}
            gable(Wall(m, ring[3], ring[0], white), b["low"] + 2.95)


def name(w, low):
    for text, z, wide in (("STATE STREET", 4.4, 4.9), ("BUILDING", 3.8, 3.1)):
        high = 0.46
        _, usual = letters.word(text, high, face="DejaVu Serif")
        letters.write(w, text, high, 0.535 * w.len, low + z, "ink", 0.04, wide / usual,
                      face="DejaVu Serif")  # fmt: skip


def gable(w, z):
    """A flat triangle as deep as the lintel under it."""
    s, half, high, out = 0.83 * w.len, 1.08, 0.42, 0.38
    a, b, c = (s - half, z), (s + half, z), (s, z + high)
    put = lambda *q: w.m.poly([w.at(*k) for k in q], w.mats["white"])  # noqa: E731
    put((*a, out), (*b, out), (*c, out))
    put((*b, out), (*b, 0), (*c, 0), (*c, out))
    put((*c, out), (*c, 0), (*a, 0), (*a, out))
    put((*a, 0), (*b, 0), (*b, out), (*a, out))
