"""Two houses with a porch that runs round their front right corner under one roof: the nomination
of 1977
names the one of 1895 ("surrounding porch"), the aerial of 2020 and the scan show both. The kit's
house from
its look (looks/1_1.json), whose porches are drawn here in one piece, for the kit ends each at the
corner.
Seen in the street: a small gable over the entrance and flowers before the porch of the one of
1895 (2026); red bars on the white rails, white lattice under the floor and steps to the side street
of the other (2025, 2026). UNVERIFIED: the posts, the sizes, where the steps to the
side street lie, which bars are red, where its chimney stands on the left side, the
foot of its garage door."""

import math
from pathlib import Path

import garden
import houses
import looks
import porches as fore
from facade import Wall
from shapely.geometry import Polygon

# the depth of the porch from the front wall and from the side wall, how far it goes back along
# the side,
# the height of its eaves over the ground and what its roof rises to the wall, the posts
IDS = {
    "s167_184": {"deep": 2.85, "side": 1.6, "back": 3.6, "low": 3.3, "rise": 0.7, "posts": "round",
                 "gable": 1.5},
    "s209_263": {
        "deep": 2.8,
        "side": 2.8,
        "back": 11.1,
        "low": 3.05,
        "rise": 0.75,
        "posts": "turned",
        "red": True,
        "way": 6.9,
        "chimney": (1.0, 10.4),
        "roof": "#3f4246",
        "garage": (0.5, 4.4),
    },
}
EDGE, IN = 0.18, 0.25
RED, DARK = looks.paint("#96423c"), looks.paint("#3a3935")
FLOWERS = [looks.paint(c) for c in ("#8b96b8", "#c09aac", "#d8d5c8")]


def lattice(h, p, q, top):
    """Crossed white laths before the dark under the floor, from p to q."""
    w = Wall(h.m, p, q, h.mats | {"dark": DARK})
    foot = min(h.ground(*p), h.ground(*q)) - 0.05
    high, step = top - foot, 0.2
    if high < 0.15:
        return
    w.flat(0, w.len, foot, top, "dark", 0.015)
    for k in range(-int(high / step) - 1, int(w.len / step) + 1):
        s = k * step
        t0, t1 = max(0.0, -s), min(high, w.len - s)
        if t1 - t0 < 0.05:
            continue
        ring = [(s + t0, t0), (s + t0 + 0.05, t0), (s + t1 + 0.05, t1), (s + t1, t1)]
        for up in (True, False):
            r = [w.at(min(e, w.len), foot + z if up else top - z, 0.03) for e, z in ring]
            w.m.poly(r if up else r[::-1], h.mats["trim"])
    w.flat(0, w.len, top - 0.07, top, "trim", 0.035)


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
    if "roof" in k:  # darker than the main roof, which stands already
        h.mats = looks.recolored(h.mats, {"roof": k["roof"]})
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
    if "way" in k:  # steps to the side street
        s, p, q, where, _ = runs[1]
        j = min(range(len(where) - 1), key=lambda j: abs((where[j] + where[j + 1]) / 2 - k["way"]))
        runs[1] = (s, p, q, where, (j,))
        fore.steps(h, at(S - i, D - i - (where[j] + where[j + 1]) / 2), right, 0.85)
    for s, p, q, where, open_ in runs:
        if k.get("red"):
            a, b = h.xy(*at(*p)), h.xy(*at(*q))
            lattice(h, a, b, low + floor - 0.12)
            w = Wall(m, a, b, h.mats | {"red": RED})
            for j, (t0, t1) in enumerate(zip(where, where[1:], strict=False)):
                if j not in open_:
                    w.slab(t0 + 0.1, t1 - 0.1, low + floor + 0.9, low + floor + 0.96, -0.06, "red",
                           back=-0.18)  # fmt: skip
        fore.bay(h, (at(*p), at(*q)), s, where, open_, floor, lambda *_: e, spec)
    for t, half in doors:
        fore.steps(h, at(-A + i + t, D - i), front, half - 0.1)
        if "gable" in k:  # a small gable over the entrance
            r, g, f = -A + i + t, k["gable"], D + 0.08
            peak, far = z + g * 0.55, D - g * 0.55 * D / up
            tops = [[(r - g, f, e), (r + g, f, e), (r + g, f, z), (r, f, peak), (r - g, f, z)]]
            for d in (-g, g):
                tops.append([(r + d, f, z), (r, f, peak), (r, far, peak), (r + d, D, z)])
            for ring, mat in zip(tops, ("trim", "roof", "roof"), strict=True):
                face(ring, mat)
                face(ring[::-1], mat)
            n = 12
            for j in range(n):
                r = -A + 0.4 + (A + S - 0.8) * j / (n - 1)
                if abs(r + A - i - t) > 1.3:
                    q = h.xy(*at(r, D + 0.75 + 0.25 * (j % 2)))
                    wide, high = 0.5 + 0.08 * (j % 3), 0.8 + 0.12 * (j % 2)
                    foot = h.ground(*q) - 0.05
                    garden.bush(m, q, foot, wide, high)
                    for b in range(14):  # its blossoms
                        turn, up_ = b * 2.4, 0.25 + 0.6 * ((b * 5) % 14) / 14
                        out = wide * math.sqrt(1 - ((up_ - 0.42) / 0.58) ** 2)
                        spot = (q[0] + out * math.cos(turn), q[1] + out * math.sin(turn))
                        garden.bush(m, spot, foot + high * up_ - 0.06, 0.085, 0.14, FLOWERS[j % 3])


def leaf(h, at, wide):
    """The garage door of the back goes on down over the base to the drive."""
    w = Wall(h.m, *(h.xy(*q) for q in h.main.side(h.side_named("back"))), h.mats)
    a, b, top = w.len * at - wide / 2, w.len * at + wide / 2, h.low + h.base + 0.02
    foot = min(h.ground(*w.at(s, 0)[:2]) for s in (a, b))
    w.flat(a, b, foot, top, "garage", 0.03)
    for s in (a - 0.11, b):
        w.flat(s, s + 0.11, foot, top, "trim", 0.035)


def build(m, p):
    table = looks.table(Path(__file__).parent.parent)
    for b in (q for q in p.d["buildings"] if q["id"] in IDS):
        row = b | {"says": b["says"] | {"porches": [{"kind": "none"}]}}
        h = houses.House(m, row, looks.home_mats(b, table[b["id"]]), p.z)
        h.sill_steps = lambda groups: None  # the porch has its own
        h.build(p.own.detail(Polygon(b["body"][0][0])))
        with m.inferred():
            porch(h, IDS[b["id"]])
            if "garage" in IDS[b["id"]]:
                leaf(h, *IDS[b["id"]]["garage"])
            if "chimney" in IDS[b["id"]]:  # outside the left wall, from the ground
                back, top = IDS[b["id"]]["chimney"]
                f = Wall(m, *(h.xy(*q) for q in h.main.side("s")), h.mats)
                c = f.at(f.len - back, 0, 0.24)[:2]
                m.box(c, h.u, (0.5, 0.28), h.ground(*c) - 0.3, h.low + top, h.mats["chimney"])
        if h.doorway:  # the walk to its door, as for the kit's houses
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
