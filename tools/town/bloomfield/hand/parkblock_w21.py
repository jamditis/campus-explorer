"""Twelve buildings west of the green with a part that no look can say (looks/-2_1.json): the
white rails of the steps at the side of the cream house and the balcony over them, and the two-
family house whose porches, one over the other, have wide arches on paired white columns
(both seen in the street, view of May 2018); the office house whose upper floor of bronze metal
panels, the right third darker, leans out over a ground floor of red brick, with a glass entry in
a pale frame, a pale panel with a door and a box over the roof at the left (street photographs of
August 2018; seen in the street, October 2026); the pale corner stones round the windows of a
brick apartment house and the small stone diamonds in its parapet (seen in the street, view of
2018); the yellow house over a shop whose shopfront runs on under a low wing at its left (street
photographs of August 2018, the wing's place and the chimney's from the 2020 aerial); the
diamonds of pale stone in the parapet of a five-storey apartment house, and the pale west court,
the brick stack and the black fire escape of another (aerial photograph of November 2019,
commons.wikimedia.org, "Christ Church in Bloomfield & Glen Ridge.jpg"); and the house whose
middle roof is brown between two dark grey ones (aerial of 2020).

The two steep narrow gables over the front of the low row, one window each, are here too (seen in
the street, view of 2018; their places from the 2020 aerial). So are the stone band of three
apartment houses, which stops at the frame of the door (`door_band`), the grey paved court of one
of them with its low stone planters (seen in the street, October 2026), the pent roof that runs
all round a white house at a corner (`pent_ring`; seen in the street, view of October 2025), and
the white house whose eaves have brackets only beside its front gable.

Later looks (seen in the street, October 2026) gave the terrace with its rail before the cream
house, the flat arches and closed rails of the two porches with the half round over the attic
windows, the dark right third, the sign board and notice case of the office, the vent pipes of the
low row and the diamond over the door of the brick apartment house. The darker cross roof of the
cream house and the air units on the office: seen from above in Google Earth, by eye, December 2026.

UNVERIFIED: the size of that terrace, of the sign board and of the air units; the places of the
vent pipes, downpipes and coloured panels on the office's long side; the size and places of the
planters; the size of these gables; the posts and size of the balcony; the size of the box on the
office's roof and of its panels; the places of the small
diamonds; the rise of the arches of the porches; how far the ribbed floor leans
out, its windows on the long sides, the size of the entry; the depth of the shop's wing; the size
of the diamonds; the rails and treads of the fire escapes, and their lowest landing."""

import json
import math
from pathlib import Path

import build as town
import fronts
import houses
import looks
import porches
import sides
from facade import Wall
from shapely.geometry import Point, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

STEPS, ARCHES, OFFICE, SHOP, DIAMONDS, COURT, ROOFS, STONES, ROW, PENT, GABLE, PARISH = (
    "s-187_167",
    "s-188_181",
    "1126027204",
    "1432273767",
    "1202455750",
    "1202455723",
    "s-193_233",
    "1202455751",
    "s-179_201",
    "s-260_289",
    "s-272_248",
    "s-289_251",
)
IDS = (STEPS, ARCHES, OFFICE, SHOP, DIAMONDS, COURT, ROOFS, STONES, ROW, PENT, GABLE, PARISH)
LOOKS = Path(__file__).parent.parent / "looks"
# the wing's corners: at the street beside the house, at its far end, behind, and under the house
WING = [(-302.54, 192.91), (-295.4, 196.5), (-297.13, 199.65), (-304.27, 196.07)]
# the paved court between two wings, from the wall with the entrance to the sidewalk
PAVED = [(-252.96, 243.3), (-247.31, 243.36), (-247.29, 257.3), (-253.08, 258.2)]
CREAM = looks.paint("#d8d0bd")


def footprint():
    rows = {b["id"]: b for b in json.loads((LOOKS.parent / "plan.json").read_text())["buildings"]}
    made = [Polygon(rows[k]["body"][0][0]).buffer(0) for k in IDS]
    return unary_union([*made, Polygon(WING)]).buffer(-0.25)


def plaza():
    return Polygon(PAVED)


def quad(w, mat, *pts, both=False):
    p = [w.at(*q) for q in pts]
    w.m.poly(p, w.mats[mat])
    if both:
        w.m.poly(p[::-1], w.mats[mat])


def arch(w, a, b, spring, crown, head, n=14):
    """The shingled wall over a wide arch from `a` to `b`, its white edge and its underside."""
    mid, half, deep = (a + b) / 2, (b - a) / 2, 0.22
    turn, rise = [math.pi * k / n for k in range(n + 1)], crown - spring
    line = [(mid - half * math.cos(t), spring + rise * math.sin(t)) for t in turn]
    for (s, z), (t, y) in zip(line, line[1:], strict=False):
        quad(w, "wall", (s, z), (t, y), (t, head), (s, head))
        quad(w, "wall", (t, y, -deep), (s, z, -deep), (s, head, -deep), (t, head, -deep))
        quad(w, "trim", (s, z, -deep), (t, y, -deep), (t, y, 0.03), (s, z, 0.03), both=True)
        quad(w, "trim", (s, z, 0.03), (t, y, 0.03), (t, min(y + 0.13, head), 0.03),
             (s, min(z + 0.13, head), 0.03))  # fmt: skip


def rail(w, a, b, z):
    for z0, z1 in ((0.82, 0.9), (0.1, 0.16)):
        w.slab(a, b, z + z0, z + z1, 0.0, "trim", back=-0.06)
    n = max(2, round((b - a) / 0.17))
    for k in range(1, n):
        s = a + (b - a) * k / n
        quad(w, "trim", (s - 0.02, z + 0.16, -0.03), (s + 0.02, z + 0.16, -0.03),
             (s + 0.02, z + 0.82, -0.03), (s - 0.02, z + 0.82, -0.03), both=True)  # fmt: skip


def arcade(h):
    """Two arches to the street and one at each end, on both floors; the right one below is the
    way to the door."""
    spec = next(q for q in h.look["porches"] if q["kind"] == "two")
    x0, x1, y0, y1, *_ = porches.rect(h, spec, h.head)
    p = houses.Part([x0, x1, y0, y1, "flat", 0, 0])
    i = dict.fromkeys("senw", 0.25) | {{"s": "n", "n": "s", "e": "w", "w": "e"}[h.head]: 0.0}
    p.over = i
    high = porches.rect(h, spec, h.head)[5]
    deck = h.base + h.storey(None)
    back = {"s": "n", "n": "s", "e": "w", "w": "e"}[h.head]
    for s in (k for k in "senw" if k != back):
        a, b = p.side(s)
        w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
        n, wide = (2, 0.62) if s == h.head else (1, 0.3)
        step = (w.len - wide) / n
        for z, head in ((h.base, deck - 0.25), (deck, high - 0.1)):
            floor, top = h.low + z, h.low + head
            spring = top - 0.5  # wide flat arches
            for k in range(n):
                c, d = wide + step * k, step * (k + 1)
                arch(w, c, d, spring, top - 0.12, top)
                if not (s == h.head and k == n - 1 and z == h.base):
                    # shingles over a low wall of white boards below
                    w.slab(
                        c, d, floor, floor + 0.9, 0.0, "wall" if z == deck else "trim", back=-0.12
                    )
                    w.slab(c, d, floor + 0.86, floor + 0.94, 0.03, "trim", back=-0.15)
            for k in range(n + 1):
                m = wide / 2 + step * k
                w.slab(m - wide / 2, m + wide / 2, spring, top, 0.0, "wall", back=-0.22)
                w.slab(m - wide / 2 - 0.03, m + wide / 2 + 0.03, spring - 0.12, spring, 0.04,
                       "trim", back=-0.26, under=True)  # fmt: skip
                if s != h.head:
                    continue
                for t in (m - 0.16, m + 0.16):  # two columns side by side
                    c = w.at(t, 0, -0.11)
                    for r, lo, up in ((0.11, floor, spring - 0.1), (0.15, floor, floor + 0.12)):
                        turn = [math.tau * j / 10 for j in range(10)]
                        ring = [(c[0] + r * math.cos(q), c[1] + r * math.sin(q)) for q in turn]
                        h.m.prism(ring, lo, up, h.mats["trim"])


def half_round(h):
    """The white half round over the pair of windows in the street gable."""
    a, b = (h.xy(*e) for e in h.main.side(h.head))
    w, z = Wall(h.m, a, b, h.mats), h.low + h.main.low + 2.32
    turn = [math.pi * k / 12 for k in range(13)]
    for t, u in zip(turn, turn[1:], strict=False):
        line = [(w.len / 2 + q * math.cos(e), z + 0.7 * q * math.sin(e), 0.06)
                for q, e in ((0.85, t), (1.0, t), (1.0, u), (0.85, u))]  # fmt: skip
        quad(w, "trim", *line)


def lawn_sign(h):
    """The blue and white sign of the school on two posts before the parish house, no words read."""
    a, b = (h.xy(*e) for e in h.main.side(h.head))
    w = Wall(h.m, a, b, {"white": looks.paint("#eeeeea"), "blue": looks.paint("#2f5f9e")})
    s, out = w.len * 0.72, 4.2
    z = h.ground(*w.at(s, 0, out)[:2])
    for t in (s - 0.7, s + 0.7):
        h.m.box(w.at(t, 0, out)[:2], w.u, (0.05, 0.05), z - 0.2, z + 1.5, w.mats["white"])
    h.m.box(w.at(s, 0, out)[:2], w.u, (0.65, 0.03), z + 0.55, z + 1.4, w.mats["white"], bottom=True)
    w.slab(s - 0.6, s + 0.6, z + 1.05, z + 1.35, out + 0.045, "blue", back=out + 0.03)


def open_porches(h):
    arcade(h)
    half_round(h)


def terrace(h):
    """The low concrete wall with a white rail along the street front."""
    a, b = (h.xy(*e) for e in h.main.side(h.head))
    w = Wall(h.m, a, b, h.mats | {"stone": looks.paint("#b5b0a5", "concrete")})
    top, out = h.low + h.base - 0.05, 1.3
    w.slab(0, w.len, h.low - 0.4, top, out, "stone")
    rail(Wall(h.m, w.at(0, 0, out)[:2], w.at(w.len, 0, out)[:2], h.mats), 0, w.len, top)


def handrails(h):
    """White rails on both sides of the landing at the side door and down its steps."""
    spec = next(q for q in h.look["porches"] if q["kind"] == "stoop")
    s = h.side_named(spec["side"])
    lo, hi = h.extent[s]
    t, half, deep = lo + (hi - lo) * spec["at"], spec["wide"] / 2, spec["deep"]
    t = min(max(t, lo + half), hi - half)
    face, (ox, oy), sign = h.wall_line(h.owner(s, t, 1), s), porches.OUT[s], h.sign(s)
    spot = lambda k, d: h.xy(sign * k, face + oy * d) if s in "sn" else (  # noqa: E731
        h.xy(face + ox * d, sign * k))  # fmt: skip
    top, run = h.low + h.base, 0.9
    for side in (-1, 1):
        a, b = (spot(t + side * (half - 0.08), d) for d in (0.0, deep - 0.08))
        c = spot(t + side * (min(half, 0.75) + 0.05), deep + run)
        foot = h.ground(*c)
        rail(Wall(h.m, a, b, h.mats), 0.0, deep - 0.1, top)
        w = Wall(h.m, b, c, h.mats)
        for up in (0.45, 0.85):
            quad(w, "trim", (0, top + up), (w.len, foot + up), (w.len, foot + up + 0.07),
                 (0, top + up + 0.07), both=True)  # fmt: skip
        for q, z in ((b, top - 0.3), (c, foot - 0.1)):
            h.m.box(q, h.u, (0.05, 0.05), z, (top if q == b else foot) + 1.0, h.mats["trim"])


def balcony(h):
    """The balcony over the side doors: a white deck on two posts, with a rail."""
    spec = next(q for q in h.look["porches"] if q["kind"] == "stoop")
    s = h.side_named(spec["side"])
    lo, hi = h.extent[s]
    t, half, deep = lo + (hi - lo) * spec["at"], spec["wide"] / 2, spec["deep"]
    face, (_, oy), sign = h.wall_line(h.owner(s, t, 1), s), porches.OUT[s], h.sign(s)
    spot = lambda k, d: h.xy(sign * k, face + oy * d)  # noqa: E731
    deck, foot = h.low + h.base + h.storey(h.main), h.low + h.base
    a, b, c, e = (spot(t + k * half, d) for k, d in ((-1, 0), (-1, deep), (1, deep), (1, 0)))
    front = Wall(h.m, b, c, h.mats)
    front.slab(0, 2 * half, deck - 0.22, deck, 0.0, "trim", back=-deep)
    for w in (Wall(h.m, a, b, h.mats), front, Wall(h.m, c, e, h.mats)):
        rail(w, 0.0, w.len, deck)
    for k in (-1, 1):
        q = spot(t + k * (half - 0.08), deep - 0.08)
        h.m.box(q, h.u, (0.07, 0.07), foot - 0.05, deck - 0.2, h.mats["trim"])
        h.m.box(q, h.u, (0.05, 0.05), deck, deck + 0.95, h.mats["trim"])


def wall_gables(h):
    """Steep narrow gables at the eaves of the front, each with one window."""
    spec, p, s = h.look["wall_gables"], h.main, h.head
    a, b = (h.xy(*e) for e in p.side(s))
    w = Wall(h.m, a, b, h.mats)
    half, out, foot = spec["wide"] / 2, 0.36, h.low + p.low - 0.22
    eaves, back = h.low + p.low + 0.3, lambda z: -(z - h.low - p.low) / p.rise
    peak = eaves + half * spec["rise"]
    for at in spec["at"]:
        m = w.len * at
        quad(w, "wall", (m - half, foot, out), (m + half, foot, out), (m + half, eaves, out),
             (m, peak, out), (m - half, eaves, out))  # fmt: skip
        quad(w, "trim", (m - half, foot, 0), (m + half, foot, 0), (m + half, foot, out),
             (m - half, foot, out), both=True)  # fmt: skip
        for k in (-1, 1):
            e = m + k * half
            quad(w, "wall", (e, foot, 0), (e, foot, out), (e, eaves, out), (e, eaves, back(eaves)),
                 both=True)  # fmt: skip
            c, y = e + 0.12 * k, eaves - 0.12 * spec["rise"]  # the roof runs over the wall
            quad(w, "roof", (c, y, out + 0.14), (m, peak + 0.04, out + 0.14),
                 (m, peak + 0.04, back(peak)), (c, y, back(y)), both=True)  # fmt: skip
            quad(w, "trim", (c, y - 0.2, out + 0.15), (c, y, out + 0.15),
                 (m, peak + 0.04, out + 0.15), (m, peak - 0.2, out + 0.15), both=True)  # fmt: skip
        front = Wall(h.m, w.at(0, 0, out)[:2], w.at(w.len, 0, out)[:2], h.mats)
        sides.flat_window(front, m, foot + 0.2, 0.8, 1.15, h.look)


def low_row(h):
    wall_gables(h)
    metal = looks.paint("#8d9092", "metal")
    with h.m.inferred():  # vent pipes on the roof: seen, their places not
        for x in (3.0, 9.5, 16.5):
            z = h.low + h.main.z(x, 5.2)
            h.m.box(h.xy(x, 5.2), h.u, (0.05, 0.05), z - 0.1, z + 0.55, metal)


def side_entry(h):
    handrails(h)
    terrace(h)
    with h.m.inferred():
        balcony(h)


def ribbed(h):
    """The upper floor's boards from the eaves out to an edge over the ground floor, cut in at each
    window; the pale frame round the entry."""
    p, m = h.main, h.m
    foot, top = h.base + h.storey(p) - 0.12, p.low - 0.16
    mats = h.mats | {"rib": looks.material("boards", "#6f5a42"), "dark": looks.paint("#3f3026"),
                     "rib2": looks.material("boards", "#474b45"), "cream": CREAM,
                     "gray": looks.material("boards", "#85878a"),
                     "red": looks.material("boards", "#6d3530"),
                     "white": looks.paint("#eeeeea"), "blue": looks.paint("#3f6ea5"),
                     "unit": looks.paint("#d5d6d2", "metal")}  # fmt: skip
    out = lambda z: 0.85 - 0.5 * (z - foot) / (top - foot)  # noqa: E731
    z0, z1 = foot + 0.88, foot + 2.5
    for s in "sew":
        a, b = p.side(s)
        w = Wall(m, h.xy(*a), h.xy(*b), mats)
        with m.inferred(lambda mat, s=s: s != h.head):
            row = h.look["windows"][h.name_of(s)]["2"]
            cuts = [(w.len * k - sides.size(kind, more)[0] / 2 - 0.15,
                     w.len * k + sides.size(kind, more)[0] / 2 + 0.15)
                    for k, kind, more in sides.items(row)]  # fmt: skip

            def face(c, d, e, f, w=w, s=s):
                # the right third of the front is dark; panels of other colours on the long side
                ends = {h.head: ((0.667, "rib"), (9, "rib2")),
                        "w": ((0.3, "rib"), (0.45, "gray"), (0.6, "red"), (9, "rib"))}  # fmt: skip
                at = -9.0
                for share, mat in ends.get(s, ((9, "rib"),)):
                    x0, x1, at = max(c, at), min(d, w.len * share), w.len * share
                    if x1 - x0 > 0.01:
                        quad(w, mat, (x0, e, out(e - h.low)), (x1, e, out(e - h.low)),
                             (x1, f, out(f - h.low)), (x0, f, out(f - h.low)))  # fmt: skip

            low = h.low
            face(-0.8, w.len + 0.8, low + foot, low + z0)
            face(-0.6, w.len + 0.6, low + z1, low + top)
            e, z = w.len + 0.8, low + foot
            quad(w, "dark", (-0.8, z, 0), (e, z, 0), (e, z, out(foot)), (-0.8, z, out(foot)),
                 both=True)  # fmt: skip
            at = -0.7
            for c, d in [*cuts, (w.len + 0.7, None)]:
                face(at, c, low + z0, low + z1)
                if d is None:
                    break
                for e in (c, d):
                    quad(w, "dark", (e, low + z0, 0), (e, low + z0, out(z0)),
                         (e, low + z1, out(z1)), (e, low + z1, 0), both=True)  # fmt: skip
                for z in (z0, z1):
                    quad(w, "dark", (c, low + z, 0), (d, low + z, 0), (d, low + z, out(z)),
                         (c, low + z, out(z)), both=True)  # fmt: skip
                at = d
        if s == h.head:
            mid = w.len * next(q[0] for q in h.look["windows"]["front"]["1"] if q[1] == "glass")
            g = low + h.base
            for t in (mid - 1.95, mid + 1.95):
                w.slab(t - 0.12, t + 0.12, g - 0.4, g + 2.95, 0.45, "cream")
            w.slab(mid - 2.07, mid + 2.07, g + 2.7, g + 3.1, 0.6, "cream", under=True)
            t = w.len * next(q[0] for q in h.look["windows"]["front"]["1"] if q[1] == "door")
            for c, d, z in (
                (t - 1.3, t - 0.55, 0),
                (t + 0.55, t + 1.3, 0),
                (t - 0.55, t + 0.55, 2.2),
            ):
                w.slab(c, d, g + z, g + 2.65, 0.05, "cream")
            w.m.box(w.at(2.2, 0, -2.4)[:2], w.u, (1.9, 1.7), low + top - 0.2, low + top + 1.5,
                    mats["rib"])  # fmt: skip
            # a blue and white sign board at the right, a small notice case beside the entry
            w.slab(w.len * 0.72, w.len * 0.92, g + 1.5, g + 2.3, 0.08, "white")
            w.slab(w.len * 0.735, w.len * 0.905, g + 1.6, g + 1.9, 0.1, "blue")
            w.slab(w.len * 0.56, w.len * 0.6, g + 1.1, g + 1.8, 0.08, "dark")
        if s == "w":
            with m.inferred():
                for t in (0.17, 0.48, 0.86):
                    w.slab(w.len * t, w.len * t + 0.1, low, low + foot, 0.1, "white")
    for y in (15.0, 25.0):  # the two air units on the ridge
        z = h.low + p.z(8.0, y)
        m.box(h.xy(8.0, y), h.u, (1.1, 1.5), z - 0.4, z + 1.2, mats["unit"])


def flat(m, p, b, ring, top, known, road):
    row = {k: v for k, v in b.items() if k not in ("parts", "body", "chimneys", "dormers")}
    row["body"] = [[[*map(list, ring), list(ring[0])], top]]
    town.block(m, p, row, known, looks.of(row, known), [], road, 2)


def diamonds(m, b, side):
    """Pale stones set on their corners in the parapet: four together at both ends, pairs one over
    the other between them, a pale band under them, and the steps of the coping. The places along
    the wall are measured on the photograph of 2019."""
    ring = list(orient(Polygon(b["body"][0][0])).exterior.coords)
    top, mats = b["body"][0][1], {
        "stone": looks.paint("#d9d2c2"), "trim": looks.paint("#d5ccb8"),
        "wall": looks.material("brick", "#74473c")}  # fmt: skip
    for a, c in zip(ring, ring[1:], strict=False):
        w = Wall(m, a, c, mats)
        if w.len < 2 or w.n[0] * side[0] + w.n[1] * side[1] < 0.9:
            continue
        steps = [(0, 0.28), (0.06, 0.28), (0.06, 0.03)] if w.len > 20 else [(0, 0.03)]
        for lo, hi in ((0.227, 0.285), (0.455, 0.519), (0.697, 0.758)) if w.len > 20 else ():
            steps += [(lo, 0.03), (lo + 0.001, 0.28), (hi, 0.28), (hi + 0.001, 0.03)]
        steps += [(0.94, 0.03), (0.941, 0.28), (1, 0.28)] if w.len > 20 else [(1, 0.03)]
        fronts.gable(w, {"line": steps}, 0, w.len, top)
        w.slab(0, w.len, top - 1.65, top - 1.45, 0.05, "stone", ends=False)
        if w.len < 20:
            continue
        pairs = (0.064, 0.21, 0.292, 0.443, 0.525, 0.679, 0.765, 0.923)
        spots = [(w.len * k, top - z, 0.17) for k in pairs for z in (0.45, 1.0)]
        for k in (0.024, 0.968):
            spots += [(w.len * k + 0.27 * i, top - 0.72 + 0.27 * j, 0.17)
                      for i, j in ((1, 1), (-1, 1), (1, -1), (-1, -1))]  # fmt: skip
        for s, z, r in spots:
            quad(w, "stone", (s, z - r, 0.02), (s + r, z, 0.02), (s, z + r, 0.02), (s - r, z, 0.02))


def front_wall(m, ring, way, colour):
    """The longest wall that looks along `way`."""
    walls = [
        Wall(m, a, c, {"stone": looks.paint(colour)}) for a, c in zip(ring, ring[1:], strict=False)
    ]
    return max((w for w in walls if w.n[0] * way[0] + w.n[1] * way[1] > 0.9), key=lambda w: w.len)


def diamond(w, s, z, r):
    quad(w, "stone", (s, z - r, 0.07), (s + r, z, 0.07), (s, z + r, 0.07), (s - r, z, 0.07))


def corner_stones(m, b, known):
    """Pale blocks at the four corners of each window of the front, small diamonds between them."""
    ring, low = list(orient(Polygon(b["body"][0][0])).exterior.coords), b["low"]
    w = front_wall(m, ring, sides.compass(known["front"]), "#ddd5c0")
    gems = front_wall(m, ring, sides.compass(known["front"]), "#e8e2d2")
    for k, z in enumerate(known["levels"]):
        for at, kind, more in sides.row_of(known, "front", k + 1):
            if kind == "double":
                continue
            wide, high, sill, _ = sides.size(kind, more)
            s, c, d = w.len * at, wide / 2, low + z + sill
            for e in (d - 0.14, d + high - 0.2):
                w.slab(s - c - 0.3, s - c, e, e + 0.34, 0.03, "stone")
                w.slab(s + c, s + c + 0.3, e, e + 0.34, 0.03, "stone")
    for at in (0.11, 0.25, 0.41, 0.54, 0.665, 0.785, 0.895):
        diamond(gems, w.len * at, b["body"][0][1] - 0.6, 0.3)
    diamond(gems, w.len * 0.33, low + known["levels"][1] - 0.45, 0.25)  # over the door
    side = front_wall(m, ring, (-0.1, -1.0), "#eeeeea")
    side.slab(side.len - 0.5, side.len - 0.4, low, b["body"][0][1], 0.1, "stone")  # a downpipe


def fire_escape(m, a, c, s, floors, half=1.35, up=1):
    """Black iron landings at the heights `floors` on the wall from a to c, `s` metres along it,
    with their rails, and slanting ladders between them (`up`: 1 where they rise to the right)."""
    w = Wall(m, a, c, {"trim": looks.paint("#26282a", "metal")})
    for z in floors:
        w.slab(s - half, s + half, z - 0.07, z, 1.0, "trim")
        for h in (0.45, 0.95):
            quad(w, "trim", (s - half, z + h, 1.0), (s + half, z + h, 1.0),
                 (s + half, z + h + 0.05, 1.0), (s - half, z + h + 0.05, 1.0),
                 both=True)  # fmt: skip
            for e in (s - half, s + half):
                quad(w, "trim", (e, z + h, 0), (e, z + h, 1.0), (e, z + h + 0.05, 1.0),
                     (e, z + h + 0.05, 0), both=True)  # fmt: skip
        for k in range(9):
            t = s - half + 0.02 + (2 * half - 0.04) * k / 8
            quad(w, "trim", (t - 0.02, z, 1.0), (t + 0.02, z, 1.0), (t + 0.02, z + 0.95, 1.0),
                 (t - 0.02, z + 0.95, 1.0), both=True)  # fmt: skip
    for z, y in zip(floors, floors[1:], strict=False):
        p, q = s - up * (half - 0.3), s + up * (half - 0.5)
        for o in (0.45, 0.95):
            quad(w, "trim", (p, z, o), (p + 0.16, z, o), (q + 0.16, y, o), (q, y, o), both=True)
        for k in range(1, 10):
            t, h = p + (q - p) * k / 10, z + (y - z) * k / 10
            quad(w, "trim", (t, h, 0.45), (t + 0.16, h, 0.45), (t + 0.16, h, 0.95),
                 (t, h, 0.95), both=True)  # fmt: skip


def door_band(m, b, known, road):
    """The stone band over the basement on each wall of the front, open at the door's frame."""
    q, front = known["door_band"], town.heading(b, known, road)
    ring = list(orient(Polygon(b["body"][0][0])).exterior.coords)
    k = fronts.Block(m, ring, b["low"], b["body"][0][1], known, {"band": looks.paint(q["color"])},
                     front)  # fmt: skip
    lo, hi = k.extent["front"]
    row = sides.row_of(known, "front", 1)
    at, kind, more = next(r for r in row if r[1] in sides.DOORS)
    door, half = lo + (hi - lo) * at, sides.size(kind, more)[0] / 2 + 0.24
    z = b["low"] + known["levels"][0]
    for wall in (w for w in k.walls if w[2] == "front"):
        w = Wall(m, wall[0], wall[1], k.mats)
        s = door - wall[3]
        cut = k.seen(door, "front", wall)
        for c, d in ((0, s - half), (s + half, w.len)) if cut else ((0, w.len),):
            if d - c > 0.05:
                w.slab(c, d, z, z + q["high"], 0.05, "band")


def planters(m, p):
    """Low stone planters along both sides of the paved court."""
    stone, soil = looks.material("limestone", "#a9a59a"), looks.paint("#4a4034")
    for x, y in ((-251.9, 247.2), (-251.95, 251.6), (-248.45, 247.2), (-248.45, 251.0)):
        z = p.z(x, y)
        m.box((x, y), (0.0, 1.0), (1.3, 0.45), z - 0.2, z + 0.45, stone)
        m.box((x, y), (0.0, 1.0), (1.18, 0.33), z + 0.4, z + 0.455, soil)


def pent_ring(h):
    """One pent roof round the whole house over its ground floor, mitred at every corner."""
    q = h.look["pent_ring"]
    boxes = [Polygon([p.side(s)[0] for s in "senw"]) for p in h.parts]
    shape = unary_union([g.buffer(0.4, join_style=2) for g in boxes]).buffer(-0.4, join_style=2)
    ring = [e for e in orient(shape.simplify(0.02)).exterior.coords][:-1]
    n, edges = len(ring), []
    for a, b in zip(ring, [*ring[1:], ring[0]], strict=True):
        d = math.dist(a, b)
        edges.append(((b[1] - a[1]) / d, (a[0] - b[0]) / d))
    far = []  # each corner moved out along both of its walls
    for k, (x, y) in enumerate(ring):
        (ax, ay), (bx, by) = edges[k - 1], edges[k]
        t = q["deep"] / (1 + ax * bx + ay * by)
        far.append((x + (ax + bx) * t, y + (ay + by) * t))
    z = q["z"]
    with h.painted(q):
        for k in range(n):
            a, b, c, d = ring[k], ring[(k + 1) % n], far[(k + 1) % n], far[k]
            h.face([(*d, z), (*c, z), (*b, z + q["rise"]), (*a, z + q["rise"])], "roof")
            h.face([(*d, z - 0.12), (*c, z - 0.12), (*c, z), (*d, z)], "trim")
            h.face([(*a, z - 0.12), (*b, z - 0.12), (*c, z - 0.12), (*d, z - 0.12)], "trim")


def court(m, p, b, known, road):
    """The apartment house whose west court is of pale, weathered brick between two wings of orange
    brick, with a fire escape at its paired windows and a broad stack beside them."""
    look = looks.of(b, known)
    wing, pale = looks.material(*known["walls"]["right"]), looks.material(*known["court"])
    with m.parted((0.0, 1.0), [233.47, 246.73], [{look["mats"]["wall"]: wing}, {wing: pale}, {}]):
        town.block(m, p, b, known, look, [], road, 2)
    low, top = b["low"], b["body"][0][1]
    fire_escape(m, (-262.24, 246.72), (-262.1, 233.48), 4.2,
                [low + z + 0.5 for z in known["levels"][1:]])  # fmt: skip
    m.box((-262.03, 240.6), (0.0, 1.0), (0.55, 0.45), low, top + 1.7, pale)
    m.box((-262.03, 240.6), (0.0, 1.0), (0.6, 0.5), top + 1.55, top + 1.72, pale, bottom=True)


class TwoRoofs(houses.House):
    """A house whose main roof has one colour and the lower ones another (`roof_low`)."""

    def roof(self, p):
        mats = self.mats
        if p is not self.main:
            c = self.look["roof_low"]
            self.mats = mats | {"roof": (mats["roof"][0], "roof_" + c[1:], c)}
        super().roof(p)
        self.mats = mats


class CrossRoof(houses.House):
    """A house whose gable across the others has a darker roof (`roof_cross`)."""

    def roof(self, p):
        mats = self.mats
        if p.kind == "ridge_y":
            c = self.look["roof_cross"]
            self.mats = mats | {"roof": (mats["roof"][0], "roof_" + c[1:], c)}
        super().roof(p)
        self.mats = mats


class GableFront(houses.House):
    """A house whose front gable rises from its wall: no brackets between the gable's feet."""

    def edge_work(self, p, s, a, b):
        cross = [q for q in self.solids if q is not self.main and q.kind == "ridge_x"
                 and q.y0 > self.main.y0 and q.y1 < self.main.y1]  # fmt: skip
        if p is not self.main or s != self.head or not cross:
            return super().edge_work(p, s, a, b)
        (x, y0), (_, y1) = sorted((a, b), key=lambda e: e[1])
        for c, d in ((y0, cross[0].y0), (cross[0].y1, y1)):
            super().edge_work(p, s, (x, c), (x, d))


def build(m, p):
    table = json.loads((LOOKS / "-2_1.json").read_text())
    road, rows = p.shape("road"), {b["id"]: b for b in p.d["buildings"]}
    street = lambda x, y: road.distance(Point(x, y))  # noqa: E731
    for k, more in (
        (STEPS, side_entry),
        (ARCHES, open_porches),
        (OFFICE, ribbed),
        (ROW, low_row),
        (PENT, pent_ring),
        (GABLE, None),
        (ROOFS, None),
        (PARISH, lawn_sign),
    ):
        if k not in rows:
            continue
        b = looks.shaped(rows[k], table[k])
        kind = (
            GableFront
            if k == GABLE
            else CrossRoof
            if k == STEPS
            else TwoRoofs
            if k == ROOFS
            else houses.House
        )
        h = kind(m, b, looks.home_mats(b, table[k]), p.z, street)
        with m.inferred(looks.guessed(b, table[k]).__contains__):
            h.build(2)
        if more:
            more(h)
    if SHOP in rows:
        b, known = rows[SHOP], table[SHOP]
        ring, top = b["body"][0]
        body = Polygon(ring).buffer(0)
        flat(m, p, b, list(orient(body).exterior.coords)[:-1], top,
             {k: v for k, v in known.items() if k != "wing"}, road)  # fmt: skip
        w = Wall(m, WING[0], (-298.61, 185.73), {"tile": looks.material("shingles", "#6b4d42"),
                                                 "trim": looks.paint("#ecebdf")})  # fmt: skip
        z = b["low"] + 5.42  # the pent roof over the four windows, to the street only
        w.slab(0, w.len, z - 0.12, z, 0.8, "trim", under=True)
        quad(w, "tile", (0, z, 0.82), (w.len, z, 0.82), (w.len, z + 0.5, 0.02), (0, z + 0.5, 0.02))
        for e in (0, w.len):
            quad(w, "tile", (e, z, 0), (e, z, 0.82), (e, z + 0.5, 0.02), both=True)
        wing = max(getattr(q := orient(Polygon(WING)).difference(body), "geoms", [q]),
                   key=lambda g: g.area)  # fmt: skip
        flat(m, p, b, list(orient(wing).exterior.coords)[:-1], b["low"] + known["wing"]["top"],
             {k: v for k, v in known["wing"].items() if k != "top"}, road)  # fmt: skip
        # one thin strip of an awning over the shopfronts of wing and house
        w = Wall(m, WING[3], (-298.61, 185.73), {"cloth": looks.paint("#624842")})
        z = b["low"] + 2.98
        quad(w, "cloth", (0, z - 0.16, 0.4), (w.len, z - 0.16, 0.4), (w.len, z, 0.07), (0, z, 0.07))
        w.slab(0, w.len, z - 0.24, z - 0.16, 0.4, "cloth")
        for e in (0, w.len):
            quad(w, "cloth", (e, z - 0.24, 0), (e, z - 0.24, 0.4), (e, z - 0.16, 0.4), (e, z, 0.07),
                 (e, z, 0), both=True)  # fmt: skip
        brick, u = looks.material("brick", "#7d6a5e"), (0.877, 0.48)
        m.box((-296.3, 192.1), u, (0.42, 0.42), top - 1, top + 1.3, brick)
        m.box((-296.3, 192.1), u, (0.5, 0.5), top + 1.0, top + 1.15, brick, bottom=True)
    if COURT in rows:
        court(m, p, rows[COURT], table[COURT], road)
        door_band(m, rows[COURT], table[COURT], road)
        with m.inferred():
            planters(m, p)
    if DIAMONDS in rows:
        b, known = rows[DIAMONDS], table[DIAMONDS]
        town.block(m, p, b, known, looks.of(b, known), [], road, 2)
        diamonds(m, b, (-1.0, 0.0))
        ring, top = list(orient(Polygon(b["body"][0][0])).exterior.coords), b["body"][0][1]
        w = front_wall(m, ring, (0.19, 0.98), "#ddd5c0")
        with m.inferred():
            for at in (0.18, 0.31, 0.42, 0.58, 0.69, 0.82):
                diamond(w, w.len * at, top - 0.42, 0.2)
        spots = [(w.len * 0.5, top + 0.6), *((w.len * at + 0.3 * i, top - 0.42 + 0.3 * j)
                 for at in (0.05, 0.95) for i, j in ((1, 1), (-1, 1), (1, -1), (-1, -1), (0, 0)))]
        for s, z in spots:  # seen in the street, December 2026
            w.slab(s - 0.14, s + 0.14, z - 0.14, z + 0.14, 0.03, "stone")
    if STONES in rows:
        b, known = rows[STONES], table[STONES]
        town.block(m, p, b, known, looks.of(b, known), [], road, 2)
        corner_stones(m, b, known)
