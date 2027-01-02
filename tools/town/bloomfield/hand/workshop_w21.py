"""The car workshop on Bloomfield Avenue: the kit's block as its look says it (looks/-2_-1.json) and
the band over its front as it was on 30 December 2026, in greys and plain letters in place of the
company's colours: dark with the name on the left, a white slash that leans right, lighter to the
right end, a thin white top edge that rises a little to the right,
and lamps on arms under it. No sign stands on the roof any more. The side toward the fuel station
has a narrow dark band. UNVERIFIED: the heights of the bands, the lamps' number and places."""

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
        "left": looks.paint("#4a4d50", "metal"),
        "right": looks.paint("#6d6f70", "metal"),
        "white": looks.paint("#f1f2f0"),
        "dark": looks.paint("#232527", "metal"),
        "steel": looks.paint("#4a4d50", "metal"),
    }
    w, low = Wall(m, a, c, mats), b["low"]
    foot, tops = low + 3.5, (top + 0.5, top + 0.8)

    def edge(s):
        return tops[0] + (tops[1] - tops[0]) * s / w.len

    # the slash: from its foot to the top edge it runs LEAN to the right
    s0, s1, lean = w.len * 0.24, w.len * 0.285, 0.9
    cut = [0, s0, s1, w.len]
    for k, mat in enumerate(("left", "white", "right")):
        l0, l1 = (lean if 0 < q < w.len else 0 for q in cut[k : k + 2])
        q0, q1 = cut[k], cut[k + 1]
        face = [(q0, foot), (q1, foot), (q1 + l1, edge(q1 + l1)), (q0 + l0, edge(q0 + l0))]
        m.poly([w.at(s, z, 0.2) for s, z in face], mats[mat])
        m.poly([w.at(q0, foot, 0), w.at(q1, foot, 0), w.at(q1, foot, 0.2), w.at(q0, foot, 0.2)],
               mats[mat])  # fmt: skip
    for s, mat in ((0, "left"), (w.len, "right")):  # its ends, down to the wall behind it
        ring = [w.at(s, foot, -0.3), w.at(s, foot, 0.2), w.at(s, edge(s), 0.2),
                w.at(s, edge(s), -0.3)]  # fmt: skip
        m.poly(ring if s == 0 else ring[::-1], mats[mat])
    m.poly([w.at(w.len, top - 0.3, -0.3), w.at(0, top - 0.3, -0.3), w.at(0, edge(0), -0.3),
            w.at(w.len, edge(w.len), -0.3)], mats["white"])  # fmt: skip
    trim = [(0, edge(0)), (w.len, edge(w.len))]
    for q in (
        [(s, z, 0.24) for s, z in trim] + [(s, z + 0.12, 0.24) for s, z in trim[::-1]],
        [(s, z + 0.12, 0.24) for s, z in trim] + [(s, z + 0.12, -0.3) for s, z in trim[::-1]],
        [(s, z, -0.3) for s, z in trim[::-1]] + [(s, z + 0.12, -0.3) for s, z in trim],
    ):
        m.poly([w.at(*v) for v in q], mats["white"])
    write(w, "AAMCO", 0.72, s0 * 0.5, foot + 0.42, "white", 0.22)
    write(w, "TRANSMISSIONS & TOTAL CAR CARE", 0.5, (s1 + w.len) / 2, foot + 0.55, "white", 0.22)
    for s in (0.335, 0.735):  # narrow dark sign panels beside the two bays
        w.slab(w.len * s - 0.35, w.len * s + 0.35, low + 0.5, low + 2.85, 0.05, "dark")
    bay = w.len * 0.635
    w.slab(bay - 1.7, bay + 1.7, low + 2.3, low + 3.0, 0.1, "left", back=0.02)
    write(w, "DIAGNOSTIC", 0.22, bay, low + 2.7, "white", 0.12)
    write(w, "EXPERTS", 0.22, bay, low + 2.39, "white", 0.12)
    with m.inferred():
        for k in range(6):
            s = w.len * (k + 0.5) / 6
            tip = w.at(s, foot + 0.05, 1.15)
            bar(m, w.at(s, foot - 0.08, 0.0), tip, 0.03, mats["steel"])
            m.box(tip[:2], w.u, (0.17, 0.1), tip[2] - 0.05, tip[2] + 0.2, mats["dark"], bottom=True)
    far = max((q for q in block.walls if q[2] == "left"), key=lambda q: q[4] - q[3])
    side = Wall(m, far[0], far[1], mats)
    side.slab(0, side.len, low + 3.3, low + 4.1, 0.08, "left")
    write(side, "TRANSMISSIONS & TOTAL CAR CARE", 0.45, side.len / 2, low + 3.48, "white", 0.1)
