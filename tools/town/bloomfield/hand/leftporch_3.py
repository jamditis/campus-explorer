"""A house whose porch runs round its front left corner under one roof, as the scan and the aerial
of 2020 show it: the kit ends each porch at the corner. The kit's house from its look
(looks/-4_-4.json), the porch drawn here in one piece with one flight of steps at its far left,
and the bands of its gable with the small squares along its rakes. Its posts, the bands and the
squares: seen in the street, view of 2024. UNVERIFIED: rails, steps, all sizes."""

import math
from pathlib import Path

import houses
import looks
import porches as fore
from facade import Wall
from shapely.geometry import Polygon

# `wide`: how far the porch goes along the front from the corner; `deep` before the front wall,
# `side` before
# the side wall, `back` along it; the height of its eaves over the ground, what its roof rises
# to the wall; `steps`: their middle, metres from the left end of the porch
IDS = {"s-625_-514": {"wide": 5.0, "deep": 2.7, "side": 2.6, "back": 2.25, "low": 4.0, "rise": 0.6,
                      "posts": "square", "steps": 0.95}}  # fmt: skip
EDGE, IN = 0.18, 0.25


def porch(h, k):
    """All in metres (r, f) from the corner of the walls: r to the left along the front, f out
    from it."""
    n = houses.SIDES.index(h.head)
    front, right, back, left = (houses.SIDES[(n + j) % 4] for j in range(4))
    F, R, low, mats, m, floor = fore.OUT[front], fore.OUT[left], h.low, h.mats, h.m, h.base
    f0, r0 = h.wall_line(h.main, front), h.wall_line(h.main, left)
    c = (f0, r0) if front in "we" else (r0, f0)
    at = lambda r, f: (c[0] + R[0] * r + F[0] * f, c[1] + R[1] * r + F[1] * f)  # noqa: E731
    A, D, S, B, z, up = (k[q] for q in ("wide", "deep", "side", "back", "low", "rise"))
    i, e = IN, z - EDGE

    def face(pts, mat):
        h.face([(*at(r, f), t) for r, f, t in pts], mat)

    for a, b, p, q in ((-A + i, S - i, 0, D - i), (0, S - i, -B + i, 0)):
        ring = [h.xy(*at(*t)) for t in ((a, p), (a, q), (b, q), (b, p))]
        h.fronts.append(ring)
        m.prism(
            ring, min(h.ground(*t) for t in ring) - 0.3, low + floor - 0.12, mats["base"], top=False
        )
        m.prism(ring, low + floor - 0.12, low + floor, mats["floor"], bottom=True)
    # seen from above r (left) and f (out) turn anticlockwise
    face([(-A, D, z), (-A, 0, z + up), (0, 0, z + up), (S, D, z)], "roof")
    face([(S, D, z), (0, 0, z + up), (0, -B, z + up), (S, -B, z)], "roof")
    for p, q in (((-A, 0), (-A, D)), ((-A, D), (S, D)), ((S, D), (S, -B)), ((S, -B), (0, -B))):
        face([(*p, z), (*q, z), (*q, e), (*p, e)], "trim")
    face([(-A, 0, z + up), (-A, D, z), (-A, 0, z)], "trim")
    face([(0, -B, z + up), (0, -B, z), (S, -B, z)][::-1], "trim")
    for a, b, p, q in ((-A, S, 0, D), (0, S, -B, 0)):  # the ceiling
        face([(a, p, e), (a, q, e), (b, q, e), (b, p, e)], "trim")
    doors = [(k["steps"], 0.85)]
    cuts, gates = fore.spaced(A + S - 2 * i, doors, doors, 2.5)
    runs = [(front, (S - i, D - i), (-A + i, D - i), cuts, gates)]
    for s, p, q in ((left, (S - i, -B + i), (S - i, D - i)), (right, (-A + i, D - i), (-A + i, 0)),
                    (back, (0, -B + i), (S - i, -B + i))):  # fmt: skip
        n = max(1, round(math.dist(p, q) / 2.6))
        runs.append((s, p, q, [math.dist(p, q) * j / n for j in range(n + 1)], ()))
    for s, p, q, where, open_ in runs:
        fore.bay(
            h,
            (at(*p), at(*q)),
            s,
            where,
            open_,
            floor,
            lambda *_: e,
            {"posts": k["posts"], "rail": "wall"},
        )
    mats["steps"] = looks.paint("#55524e", "plaster")  # dark ones
    for t, half in doors:
        fore.steps(h, at(S - i - t, D - i), front, half - 0.1)
    if h.doorway:  # the front walk goes to the steps
        h.doorway = [h.xy(*at(S, 0)), h.doorway[1], h.xy(*at(S - i - k["steps"], 0))]


def bands(h):
    """Two dark green bands across the front gable, at its foot and under its peak."""
    p = h.main
    a, b = p.side(h.head)
    green = h.mats | {"band": looks.paint("#38503f")}
    w, slope = Wall(h.m, h.xy(*a), h.xy(*b), green), p.rise
    for z, high in ((p.low + 0.05, 0.22), (p.low + 2.75, 0.18)):
        d = max(0.0, (z + high - p.z(*a)) / slope)
        w.slab(d, w.len - d, h.low + z, h.low + z + high, 0.05, "band")

    checker(h, w)


def checker(h, w, step=0.32):
    """Under both rakes a dark board with a row of small pale squares."""
    p, half, long = h.main, w.len / 2, math.hypot(1, h.main.rise)
    foot = h.low + p.z(*p.side(h.head)[0])
    w.mats = w.mats | {"dark": looks.paint("#2f3a35")}

    def strip(way, a, b, down, up, mat, out):
        ring = [(a, foot + a * p.rise - q) for q in (up, down)]
        ring += [(b, foot + b * p.rise - q) for q in (down, up)]
        ring = [w.at(half + way * (half - s), z, out) for s, z in ring]
        w.m.poly(ring if way < 0 else ring[::-1], mat)

    for way in (-1, 1):  # the left rake, the right one
        strip(way, 0.0, half - 0.02, 0.42, 0.02, w.mats["dark"], 0.06)
        n = int(half * long / step)
        for k in range(n):
            a = half * (k + 0.25) / n
            strip(way, a, a + 0.5 * half / n, 0.32, 0.14, w.mats["trim"], 0.075)


def bars(h):
    """The many panes of the large arched window in the gable: thin bars before its glass."""
    p = h.main
    a, b = p.side(h.head)
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
    at, _, more = h.look["windows"]["front"]["attic"][0]
    w.mats = w.mats | {"pale": looks.paint("#dfe3e2")}
    c, half, z = w.len * at, more["w"] / 2, h.low + p.z(*a) + more["sill"]
    spring = z + more["h"] - half
    for k in (-1, 0, 1):
        s = half * k / 2
        w.flat(c + s - 0.018, c + s + 0.018, z, spring + math.sqrt(half**2 - s**2), "pale", 0.055)
    for k in range(1, 6):
        y = z + more["h"] * k / 6
        reach = math.sqrt(half**2 - max(0.0, y - spring) ** 2)
        w.flat(c - reach, c + reach, y - 0.018, y + 0.018, "pale", 0.055)


def skylight(h, x=10.6, y=6.6):
    """A small one on the left slope, behind the dormer (seen in Google Earth, December 2026)."""
    for half, up, mat in ((0.4, 0.07, "trim"), (0.32, 0.09, "glass")):
        ring = [
            (x - half, y - half),
            (x + half, y - half),
            (x + half, y + half),
            (x - half, y + half),
        ]
        h.face([(*q, h.main.z(*q) + up) for q in ring], mat)


def build(m, p):
    table = looks.table(Path(__file__).parent.parent)
    for b in (q for q in p.d["buildings"] if q["id"] in IDS):
        row = b | {"says": b["says"] | {"porches": [{"kind": "none"}]}}
        h = houses.House(m, row, looks.home_mats(b, table[b["id"]]), p.z)
        h.sill_steps = lambda groups: None  # the porch has its own
        h.build(p.own.detail(Polygon(b["body"][0][0])))
        with m.inferred():
            porch(h, IDS[b["id"]])
            bands(h)
            bars(h)
            skylight(h)
            x, y = 8.8, 2.6  # a metal pipe on the right slope
            z = h.low + h.main.z(x, y)
            m.box(h.xy(x, y), h.u, (0.09, 0.09), z - 0.3, z + 1.8, looks.paint("#9a9e9f", "metal"))
        if h.doorway:  # the walk to its door, as for the kit's houses
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
