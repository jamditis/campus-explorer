"""The car workshop on Bloomfield Avenue: the kit's block as its look says it (looks/-2_-1.json),
the blue band over its front with a raised middle, and the big sign on a steel frame on its roof,
red, white and blue (seen in the street, October 2026). UNVERIFIED: the heights of the band, the
size of the roof sign and how far behind the front it stands."""

from pathlib import Path

import build as kit
import fronts
import looks
from facade import Wall
from letters import write
from openings import bar
from shapely.geometry import Polygon

ID = "1238417707"


def build(m, p):
    all_, known = {b["id"]: b for b in p.d["buildings"]}, looks.table(Path(__file__).parents[1])[ID]
    b = all_[ID] | {"look": looks.of(all_[ID], known)}
    ground = Polygon(b["body"][0][0]).buffer(0)
    near = [(Polygon(q["body"][0][0]).buffer(0), q["body"][0][1])
            for k, q in all_.items() if k != ID]  # fmt: skip
    near = [q for q in near if q[0].distance(ground) < 2]
    kit.block(m, p, b, known, b["look"], near, p.shape("road"), 2)
    ring, top = list(ground.exterior.coords), b["body"][0][1]
    if not ground.exterior.is_ccw:
        ring = ring[::-1]
    block = fronts.Block(m, ring, b["low"], top, known, {}, fronts.sides.compass(known["front"]))
    a, c, *_ = max((q for q in block.walls if q[2] == "front"), key=lambda q: q[4] - q[3])
    mats = {
        "blue": looks.paint("#1f5fae", "metal"),
        "white": looks.paint("#f1f2f0"),
        "red": looks.paint("#c4262e", "metal"),
        "steel": looks.paint("#4a4d50", "metal"),
    }
    w = Wall(m, a, c, mats)
    z0, z1, mid = b["low"] + 3.15, top + 0.6, w.len / 2
    for s0, s1 in ((0, mid - 3.2), (mid + 3.2, w.len)):
        w.slab(s0, s1, z0, z1, 0.2, "blue", under=True, back=-0.3)
        write(w, "TOTAL CAR CARE", 0.55, (s0 + s1) / 2, (z0 + z1) / 2 - 0.27, "white", 0.22)
    w.slab(mid - 3.2, mid + 3.2, z0 - 0.1, z1 + 0.7, 0.32, "blue", under=True, back=-0.3)
    write(w, "AAMCO", 1.0, mid, (z0 + z1) / 2 - 0.2, "white", 0.34)
    with m.inferred():
        roof_sign(m, w, mid, top, mats)


def roof_sign(m, w, mid, roof, mats):
    """Three rows on a frame, to be read from both ways of the avenue."""
    wide, back, foot = 7.6, 2.6, roof + 2.3
    ends = [w.at(mid + s, 0, -back)[:2] for s in (-wide / 2, wide / 2)]
    u = tuple((ends[1][i] - ends[0][i]) / wide for i in (0, 1))
    rows = [("TOTAL CAR CARE", 0.85, "blue", "white", 0.45), ("AAMCO", 1.5, "white", "red", 1.05),
            ("TRANSMISSIONS", 0.85, "red", "white", 0.45)]  # fmt: skip
    high = sum(r[1] for r in rows)
    for s in (-3.2, -1.07, 1.07, 3.2):
        q, brace = (w.at(mid + s, 0, -back - e)[:2] for e in (0, 1.4))
        m.box(q, u, (0.07, 0.07), roof - 0.6, foot + high, mats["steel"])
        bar(m, (*brace, roof - 0.55), (*q, foot + high * 0.6), 0.05, mats["steel"])
    for h in (0.5, 1.2):
        bar(m, (*ends[0], roof + h), (*ends[1], roof + h), 0.05, mats["steel"])
    for a, b in (ends, ends[::-1]):
        face, z = Wall(m, a, b, mats), foot
        for text, tall, field, ink, letters in rows:
            face.slab(0, wide, z, z + tall, 0.12, field, under=True)
            write(face, text, letters, wide / 2, z + (tall - letters) / 2, ink, 0.14)
            z += tall
