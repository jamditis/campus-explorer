"""The office house on Glenwood Avenue in two blocks: the kit's flat building from its look
(looks/-1_-3.json) on an outline with what the plan leaves out, a narrow recess with the glass door
between the blocks and the right block a step behind the left one. Seen in the street, October 2026
and view of 2025. UNVERIFIED: how deep the recess and the step are."""

import copy
from pathlib import Path

import build as town
import looks
from shapely.geometry import Polygon

ID = "786603413"
LEFT, RIGHT, DEEP = (-74.69, -426.26), (-88.03, -443.81), (0.798, -0.602)  # its front, seen
BACK = [(-60.55, -464.54), (-47.22, -446.99)]
STEPS = [(0.0, 0.0), (0.43, 0.0), (0.43, 1.3), (0.53, 1.3), (0.53, 0.6), (1.0, 0.6)]


def spot(share, deep):
    return tuple(a + (b - a) * share + d * deep
                 for a, b, d in zip(LEFT, RIGHT, DEEP, strict=True))  # fmt: skip


def footprint():
    return Polygon([*(spot(*q) for q in STEPS), *BACK]).buffer(-0.1)


def build(m, p):
    b = next((q for q in p.d["buildings"] if q["id"] == ID), None)
    if not b:
        return
    known, road = looks.table(Path(__file__).parents[1])[ID], p.shape("road")
    ring = [*(spot(*q) for q in STEPS), *BACK]
    whole = Polygon(ring)
    near = [(Polygon(q["body"][0][0]).buffer(0), q["body"][0][1])
            for q in p.d["buildings"] if q["id"] != ID]  # fmt: skip
    near = [q for q in near if q[0].distance(whole) < 2]
    one = copy.deepcopy(b) | {"body": [[ring, b["body"][0][1]]]}
    town.block(m, p, one, known, looks.of(one, known), near, road, 2)
    z = max(p.z(*spot(s, 0)) for s in (0.43, 0.53)) + 0.03
    floor = [(*spot(*q), z) for q in ((0.43, 0.0), (0.43, 1.3), (0.53, 1.3), (0.53, 0.0))]
    with m.inferred():  # how deep the recess is
        m.poly(floor, looks.material("concrete", "#aaa69c"))
