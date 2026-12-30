"""Two flat blocks, each the kit's as its look says it (looks/-2_-1.json), with what a look cannot
say. The stores on Bloomfield Avenue: the roof edge of slanted boards that stands out over the
walk along their glazed left side, on thin dark posts (seen in the street, October 2026). The
office block on Farrand Street: three honey locusts and low bushes on its street side (seen in the
street, view of 2018); the trees stand at its south corner, where the aerial of 2020 has their
crowns in one dark patch.
UNVERIFIED: how far the roof edge stands out, the number of its posts; the place and the size of
each tree and of each bush."""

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
            walk(m, b, look)
        else:
            planting(m, p)


def walk(m, b, look):
    """The roof edge of slanted boards over the walk along the left side, its thin posts, and the
    slanting joints of the boards over the front."""
    ground = Polygon(b["body"][0][0]).buffer(0)
    ring, top = list(ground.exterior.coords), b["body"][0][1]
    if not ground.exterior.is_ccw:
        ring = ring[::-1]
    block = fronts.Block(m, ring, b["low"], top, look, {}, sides.compass(look["front"]))
    mats = {"board": looks.paint("#75604f"), "dark": looks.paint("#1f1f20"),
            "joint": looks.paint("#4f4036"), "under": looks.paint("#5f4e41"),
            "paving": looks.material("concrete", "#a9a59c")}  # fmt: skip
    longest = lambda name: max((q for q in block.walls if q[2] == name),  # noqa: E731
                               key=lambda q: q[4] - q[3])  # fmt: skip
    w, z = Wall(m, *longest("left")[:2], mats), b["low"]
    deep, low, high = 1.5, z + 3.05, z + 4.5
    line = [(0.0, low), (deep, low), (deep, low + 0.2), (0.12, high), (0.0, high)]
    for (o0, h0), (o1, h1) in zip(line, line[1:], strict=False):
        m.poly([w.at(0, h0, o0), w.at(w.len, h0, o0), w.at(w.len, h1, o1), w.at(0, h1, o1)],
               mats["under" if h0 == h1 == low else "board"])  # fmt: skip
    m.poly([w.at(0, h, o) for o, h in line[::-1]], mats["board"])
    m.poly([w.at(w.len, h, o) for o, h in line], mats["board"])
    n = 10
    with m.inferred():
        for k in range(n + 1):
            s = 0.1 + (w.len - 0.2) * k / n
            w.slab(s - 0.05, s + 0.05, z - 0.3, low, deep - 0.08, "dark", back=deep - 0.18)
        w.slab(0, w.len, z - 0.3, z + 0.03, deep, "paving")
        w = Wall(m, *longest("front")[:2], mats)
        n, rise = round(w.len / 0.36), high - low
        for k in range(1, n):  # the boards lean to the middle from both ends
            s = w.len * k / n
            way = 1 if s < w.len / 2 else -1
            e = min(max(s + way * 0.6, 0.0), w.len)
            if (e - w.len / 2) * way > 0:
                continue
            m.poly([w.at(s - 0.012, low, 0.15), w.at(s + 0.012, low, 0.15),
                    w.at(e + 0.012, low + rise, 0.15), w.at(e - 0.012, low + rise, 0.15)],
                   mats["joint"])  # fmt: skip


def planting(m, p):
    kind = p.d["kinds"].index("HoneyLocust")
    have = {tuple(t[:2]) for t in p.d["trees"]}
    p.d["trees"] += [[*q, h, 2.6, kind] for q, h in zip(TREES, (7.6, 8.2, 7.2), strict=True)
                     if q not in have]  # fmt: skip
    w, n = Wall(m, A, B, {}), 12
    with m.inferred():
        for k in range(n):
            t = w.len * (k + 0.5) / n
            at = w.at(t, 0, 1.1)[:2]
            garden.bush(m, at, p.z(*at) - 0.05, 0.62 + 0.08 * (k % 3), 0.7 + 0.12 * (k * 5 % 4))
