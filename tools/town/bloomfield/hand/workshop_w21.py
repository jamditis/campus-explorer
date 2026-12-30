"""The car workshop on Bloomfield Avenue: the kit's block as its look says it (looks/-2_-1.json),
and the long band over its front, blue on the left and orange on the right with a slanted white
stripe between them at a third of its length, under a thin white coping, without its words (seen
in the street, October 2026).
UNVERIFIED: the band's height and the slant of the stripe."""

from pathlib import Path

import build as kit
import fronts
import looks
from facade import Wall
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
    w = Wall(m, a, c, {"blue": looks.paint("#1f5fae", "metal"), "white": looks.paint("#f1f2f0"),
                       "orange": looks.paint("#d9622b", "metal")})  # fmt: skip
    z0, z1, out = b["low"] + 3.15, top + 0.6, 0.2
    mid, lean, half = w.len / 3, 0.55, 0.3
    cut = mid - lean - half  # the band is blue up to the stripe's foot
    w.slab(0, cut, z0, z1, out, "blue", under=True, back=-0.3)
    w.slab(cut, w.len, z0, z1, out, "orange", under=True, back=-0.3)
    w.slab(0, w.len, z1, z1 + 0.08, out + 0.04, "white", back=-0.34)
    with m.inferred():
        for s0, s1, mat, o in (
            (-half - 2 * lean, half, "blue", 0.01),
            (-half, half, "white", 0.02),
        ):
            line = [(s0 - lean, z0), (s1 - lean, z0), (s1 + lean, z1), (s0 + lean, z1)]
            m.poly([w.at(mid + s, z, out + o) for s, z in line], w.mats[mat])
