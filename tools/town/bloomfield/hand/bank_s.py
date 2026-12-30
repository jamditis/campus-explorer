"""The brownstone bank with an octagonal tower in Glen Ridge: the splayed lintels over its
first-floor windows and the belt course below the second-floor windows of the tower, from the
National Register. The house itself is the one of its look (looks/-4_2.json). UNVERIFIED: the sizes
of these stones."""

import math
from pathlib import Path

import houses
import looks
import porches
import sides
from facade import Wall

ID = "1427130138"
STONE = looks.paint("#b8a28e")
KEY = looks.paint("#c8b5a2")


def splayed(w, s, z, wide):
    """A flat arch of stone over an opening: narrower below than above, with a key stone."""
    a, b, high = wide / 2 + 0.08, wide / 2 + 0.3, 0.36
    w.m.poly(
        [
            w.at(s - a, z, 0.05),
            w.at(s + a, z, 0.05),
            w.at(s + b, z + high, 0.05),
            w.at(s - b, z + high, 0.05),
        ],
        STONE,
    )
    w.m.poly(
        [
            w.at(s - b, z + high, 0),
            w.at(s - b, z + high, 0.05),
            w.at(s + b, z + high, 0.05),
            w.at(s + b, z + high, 0),
        ][::-1],
        STONE,
    )
    w.m.poly(
        [
            w.at(s - 0.08, z - 0.03, 0.08),
            w.at(s + 0.08, z - 0.03, 0.08),
            w.at(s + 0.13, z + high + 0.05, 0.08),
            w.at(s - 0.13, z + high + 0.05, 0.08),
        ],
        KEY,
    )


def tower(h, q):
    """The faces of the look's tower, as houses.py lays them out: the band and the lintels."""
    s = h.side_named(q["side"])
    (lo, hi), sign = h.extent[s], h.sign(s)
    t, way = lo + (hi - lo) * q["at"], sum(porches.OUT[s])
    d = h.wall_line(h.owner(s, min(max(t, lo), hi), 1), s) + way * q["out"]
    x, y = (sign * t, d) if s in "sn" else (d, sign * t)
    r = q["wide"] / 2 / math.cos(math.pi / 8)
    pts = [
        (x + r * math.cos(k), y + r * math.sin(k))
        for k in (math.tau * (j + 0.5) / 8 for j in range(8))
    ]
    floor = h.low + h.base + (q["high"] - h.base) / 2
    wide, tall, sill, _ = sides.KINDS["sash"]
    for k, (a, b) in enumerate(zip(pts, [*pts[1:], pts[0]], strict=True)):
        w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats | {"stone": STONE})
        w.slab(-0.04, w.len + 0.04, floor + 0.36, floor + 0.66, 0.1, "stone")
        if k % 2 == 0:
            splayed(w, w.len / 2, h.low + h.base + sill + tall, min(wide, w.len - 0.3))


def lintels(h):
    for name, rows in h.look["windows"].items():
        s = h.side_named(name)
        lo, hi = h.extent[s]
        for at, kind, more in sides.items(rows["1"]):
            t = lo + (hi - lo) * at
            p = h.owner(s, t, 1)
            a, b = p.side(s)
            w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
            wide, tall, sill, _ = sides.size(kind, more)
            splayed(w, t - h.line(p, s)[0], h.low + h.base + sill + tall, wide)


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    known = looks.table(Path(__file__).parents[1])[ID]
    h = houses.House(m, b, looks.home_mats(b, known), p.z)
    with m.inferred(looks.guessed(b, known).__contains__):
        h.build(2)
    with m.inferred():
        lintels(h)
        for q in h.look["towers"]:
            tower(h, q)
    if h.doorway:
        p.homes.append((ID, *h.doorway))
    p.fronts += h.fronts
