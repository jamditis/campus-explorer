"""Two houses with a porch that runs round their front right corner under one roof: the nomination
of 1977
names the one of 1895 ("surrounding porch"), the aerial of 2020 and the scan show both. The kit's
house from
its look (looks/1_1.json), whose porches are drawn here in one piece, for the kit ends each at the
corner.
UNVERIFIED: the posts, the rails and the steps."""

import math
from pathlib import Path

import houses
import looks
import porches as fore
from shapely.geometry import Polygon

# the depth of the porch from the front wall and from the side wall, how far it goes back along
# the side,
# the height of its eaves over the ground and what its roof rises to the wall, the posts
IDS = {
    "s167_184": {"deep": 2.85, "side": 1.6, "back": 3.6, "low": 3.3, "rise": 0.7, "posts": "round"},
    "s209_263": {
        "deep": 2.8,
        "side": 2.8,
        "back": 11.1,
        "low": 3.05,
        "rise": 0.75,
        "posts": "turned",
    },
}
EDGE, IN = 0.18, 0.25


def porch(h, k):
    """The floor, the roof, the posts, the rails and the steps, in metres (r, f) from the
    corner of the
    walls: r to the right along the front, f out from it."""
    front, right = h.head, houses.SIDES[(houses.SIDES.index(h.head) + 1) % 4]
    F, R = fore.OUT[front], fore.OUT[right]
    main, low, mats, m = h.main, h.low, h.mats, h.m
    lines = {s: h.wall_line(main, s) for s in (front, right)}
    c = [lines[right], lines[front]] if front in "we" else [lines[front], lines[right]]
    c = (c[1], c[0]) if front in "we" else (c[1], c[0])
    at = lambda r, f: (c[0] + R[0] * r + F[0] * f, c[1] + R[1] * r + F[1] * f)  # noqa: E731
    (a, b) = main.side(front)
    A, D, S, B, z, up = math.dist(a, b), k["deep"], k["side"], k["back"], k["low"], k["rise"]

    def face(pts, mat):
        """A face on whose right-hand side (seen in r, f) the ring runs; both ways, for it
        is thin."""
        q = [(*at(r, f), e) for r, f, e in pts]
        h.face(q, mat)

    i, floor = IN, h.base
    for r0, r1, f0, f1 in ((-A + i, S - i, 0, D - i), (0, S - i, -B + i, 0)):
        ring = [h.xy(*at(*q)) for q in ((r0, f0), (r1, f0), (r1, f1), (r0, f1))]
        h.fronts.append(ring)
        m.prism(
            ring, min(h.ground(*q) for q in ring) - 0.3, low + floor - 0.12, mats["base"], top=False
        )
        m.prism(ring, low + floor - 0.12, low + floor, mats["floor"], bottom=True)
    # r to the right and f out of the front turn clockwise seen from above
    face([(-A, D, z), (-A, 0, z + up), (0, 0, z + up), (S, D, z)][::-1], "roof")
    face([(S, D, z), (0, 0, z + up), (0, -B, z + up), (S, -B, z)][::-1], "roof")
    e = z - EDGE
    for p, q in (((-A, 0), (-A, D)), ((-A, D), (S, D)), ((S, D), (S, -B)), ((S, -B), (0, -B))):
        face([(*p, e), (*q, e), (*q, z), (*p, z)], "trim")
    face([(-A, 0, z), (-A, D, z), (-A, 0, z + up)], "trim")
    face([(S, -B, z), (0, -B, z), (0, -B, z + up)], "trim")
    for r0, r1, f0, f1 in ((-A, S, 0, D), (0, S, -B, 0)):  # the ceiling
        face([(r0, f0, e), (r0, f1, e), (r1, f1, e), (r1, f0, e)][::-1], "trim")
    left = {"s": "w", "w": "n", "n": "e", "e": "s"}[front]
    back = {"s": "n", "n": "s", "w": "e", "e": "w"}[front]
    begin = h.sign(front) * at(-A + i, 0)[0 if front in "sn" else 1]
    long = A + S - 2 * i
    doors = [(t - begin, half) for t, half in h.groups]
    cuts, gates = fore.spaced(long, doors, doors, 2.5)
    spec = {"posts": k["posts"]}
    runs = [(front, (-A + i, D - i), (S - i, D - i), cuts, gates)]
    for s, p, q in (
        (right, (S - i, D - i), (S - i, -B + i)),
        (left, (-A + i, 0), (-A + i, D - i)),
        (back, (S - i, -B + i), (0, -B + i)),
    ):
        n = max(1, round(math.dist(p, q) / 2.6))
        runs.append((s, p, q, [math.dist(p, q) * j / n for j in range(n + 1)], ()))
    for s, p, q, where, open_ in runs:
        fore.bay(h, (at(*p), at(*q)), s, where, open_, floor, lambda *_: e, spec)
    for t, half in doors:
        fore.steps(h, at(-A + i + t, D - i), front, half - 0.1)


def build(m, p):
    table = looks.table(Path(__file__).parent.parent)
    for b in (q for q in p.d["buildings"] if q["id"] in IDS):
        row = b | {"says": b["says"] | {"porches": [{"kind": "none"}]}}
        h = houses.House(m, row, looks.home_mats(b, table[b["id"]]), p.z)
        h.sill_steps = lambda groups: None  # the porch has its own
        h.build(p.own.detail(Polygon(b["body"][0][0])))
        with m.inferred():
            porch(h, IDS[b["id"]])
        if h.doorway:  # the walk to its door, as for the kit's houses
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
