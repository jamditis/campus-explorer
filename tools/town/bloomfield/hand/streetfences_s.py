"""The cemetery's gate house and a black house on Belleville Avenue: the kit's houses from their
looks (looks/-1_2.json), with the fences of those looks drawn with all their bars: white pickets,
black iron with iron gates (seen in the street, October 2026). The kit leaves the bars out at the
detail of these houses, and a post at the end of each run. UNVERIFIED: the sizes and places of the
fences, of the stone pier and of the gates."""

from pathlib import Path

import houses
import looks
import porches as fore
from shapely.geometry import Point

GATEHOUSE, BLACK = "s-121_466", "s-4_416"
IDS = (GATEHOUSE, BLACK)
COLOURS = {"iron": "#26282a", "picket": "#f0efea"}


def last_posts(h, q):
    """The posts where a fence ends at its gate and at its far end; the kit's runs begin with a
    post and end without one."""
    s = h.head
    lo, hi = h.extent[s]
    away, sign = fore.OUT[s], h.sign(s)
    part = h.owner(s, (lo + hi) / 2, 1)
    d = h.wall_line(part, s) + (away[0] + away[1]) * q["out"]
    ends = [lo + (hi - lo) * q["to"] if "to" in q else hi + q.get("over", 1.5)]
    if "gate" in q:
        ends.append(lo + (hi - lo) * q["gate"] - 0.7)
    mat = h.solid(q.get("color", COLOURS[q["kind"]]), q["kind"])
    for t in ends:
        c = h.xy(*((sign * t, d) if s in "sn" else (d, sign * t)))
        z = h.ground(*c)
        h.m.box(c, h.u, (0.04, 0.04), z - 0.2, z + q["high"], mat)


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        known = table[b["id"]]
        b = looks.shaped(b, known)
        mats = looks.home_mats(b, known)
        h = houses.House(m, b, mats, p.z, lambda x, y: road.distance(Point(x, y)))
        fences = h.look.pop("fences", [])
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(p.own.detail(Point(b["at"])))
        with m.inferred():
            h.fine = 2  # the bars of the fences show from the walk
            for q in fences:
                fore.fence(h, q, h.side_named(q["side"]))
                if q["kind"] in COLOURS:
                    last_posts(h, q)
        if h.doorway:
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
