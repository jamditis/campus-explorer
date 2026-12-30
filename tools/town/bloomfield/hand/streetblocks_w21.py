"""Two flat blocks, each the kit's as its look says it (looks/-2_-1.json), with what a look cannot
say. The four stores on Bloomfield Avenue: the open dark passage at the left end of the front (seen
in the street, October 2026). The office block on Farrand Street: three honey locusts and low bushes
on its street side (seen in the street, view of 2018); the trees stand at its south corner, where
the aerial of 2020 has their crowns in one dark patch.
UNVERIFIED: how deep the passage is and the door at its end; the place and the size of each tree and
of each bush."""

from pathlib import Path

import build as kit
import fronts
import garden
import looks
import sides
from facade import Wall
from shapely.geometry import Polygon

STORES, OFFICES = IDS = ("1238417709", "s-221_-131")
A, B = (-251.22, -122.84), (-239.87, -144.4)  # the offices' wall to the street
DOOR = 19.2  # metres along it
TREES = [(-241.3, -146.4), (-238.7, -149.3), (-236.2, -147.3)]


def build(m, p):
    all_, known = {b["id"]: b for b in p.d["buildings"]}, looks.table(Path(__file__).parents[1])
    for key in IDS:
        if key not in all_:
            continue
        look = known[key]
        b = all_[key] | {"look": looks.of(all_[key], look)}
        ground = Polygon(b["body"][0][0]).buffer(0)
        near = [(Polygon(q["body"][0][0]).buffer(0), q["body"][0][1])
                for k, q in all_.items() if k != key]  # fmt: skip
        near = [q for q in near if q[0].distance(ground) < 2]
        kit.block(m, p, b, look, b["look"], near, p.shape("road"), 2)
        if key == STORES:
            passage(m, b, ground, look)
        else:
            planting(m, p)


def passage(m, b, ground, look):
    """Dark linings over the glass that the kit gives the sides of a recessed door."""
    ring = list(ground.exterior.coords)
    if not ground.exterior.is_ccw:
        ring = ring[::-1]
    front = fronts.Block(m, ring, b["low"], b["body"][0][1], look, {},
                         sides.compass(look["front"]))  # fmt: skip
    s, e, *_ = max((q for q in front.walls if q[2] == "front"), key=lambda q: q[4] - q[3])
    w, shop = Wall(m, s, e, {}), look["shops"][0]
    dark, pier = looks.paint("#1b1b1c"), shop["pier"]
    mid, z = w.len * shop["to"] / 2, b["low"]
    deep, high = shop["recess"] + 0.12, z + shop["head"]
    half = 0.49
    assert mid - pier > half - 0.02, "the passage is narrower than its door"
    with m.inferred():
        for t, way in ((mid - half, 1), (mid + half, -1)):
            line = [w.at(t, z, 0), w.at(t, z, -deep), w.at(t, high, -deep), w.at(t, high, 0)]
            m.poly(line[::way], dark)
        t0, t1, top = mid - half, mid + half, high - 0.01
        m.poly([w.at(t0, top, -deep), w.at(t1, top, -deep), w.at(t1, top, 0), w.at(t0, top, 0)],
               dark)  # fmt: skip


def planting(m, p):
    kind = p.d["kinds"].index("HoneyLocust")
    have = {tuple(t[:2]) for t in p.d["trees"]}
    p.d["trees"] += [[*q, h, 2.6, kind] for q, h in zip(TREES, (7.6, 8.2, 7.2), strict=True)
                     if q not in have]  # fmt: skip
    w, n = Wall(m, A, B, {}), 12
    with m.inferred():
        for k in range(n):
            t = w.len * (k + 0.5) / n
            if abs(t - DOOR) < 1.9:
                continue
            at = w.at(t, 0, 1.1)[:2]
            garden.bush(m, at, p.z(*at) - 0.05, 0.62 + 0.08 * (k % 3), 0.7 + 0.12 * (k * 5 % 4))
