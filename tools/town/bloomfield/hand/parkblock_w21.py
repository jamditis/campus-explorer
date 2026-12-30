"""Eight buildings west of the green with a part that no look can say (looks/-2_1.json): the white
rails of the steps at the side of the beige house, and the two-family house whose porches, one
over the other, have wide round arches on paired white columns (both seen in the street, view of
May 2018); the office house whose upper floor of upright ribbed boards leans out over a ground
floor of dark red brick, with a dark entry in a pale frame (street photographs of August 2018);
the yellow house over a shop whose shopfront runs on under a low wing at its left (street
photographs of August 2018, the wing's place and the chimney's from the 2020 aerial); the diamonds
of pale stone in the parapet of a five-storey apartment house, and the pale west court, the brick
stack and the black fire escapes of two others (aerial photograph of November 2019,
commons.wikimedia.org, "Christ Church in Bloomfield & Glen Ridge.jpg"); and the house whose
middle roof is brown between two dark grey ones (aerial of 2020).

UNVERIFIED: the rails of the porches and the rise of their arches; how far the ribbed floor leans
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
from facade import Wall
from shapely.geometry import Point, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

STEPS, ARCHES, OFFICE, SHOP, DIAMONDS, COURT, ESCAPE, ROOFS = (
    "s-187_167",
    "s-188_181",
    "1126027204",
    "1432273767",
    "1202455750",
    "1202455723",
    "1202455745",
    "s-193_233",
)
IDS = (STEPS, ARCHES, OFFICE, SHOP, DIAMONDS, COURT, ESCAPE, ROOFS)
LOOKS = Path(__file__).parent.parent / "looks"
# the wing's corners: at the street beside the house, at its far end, behind, and under the house
WING = [(-302.54, 192.91), (-295.4, 196.5), (-297.13, 199.65), (-304.27, 196.07)]
CREAM = looks.paint("#d8d0bd")


def footprint():
    rows = {b["id"]: b for b in json.loads((LOOKS.parent / "plan.json").read_text())["buildings"]}
    made = [Polygon(rows[k]["body"][0][0]).buffer(0) for k in IDS]
    return unary_union([*made, Polygon(WING)]).buffer(-0.25)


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
            spring = floor + 1.75
            for k in range(n):
                c, d = wide + step * k, step * (k + 1)
                arch(w, c, d, spring, top - 0.12, top)
                if not (s == h.head and k == n - 1 and z == h.base):
                    rail(w, c, d, floor)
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


def ribbed(h):
    """The upper floor's boards from the eaves out to an edge over the ground floor, cut in at each
    window; the pale frame round the entry."""
    p, m = h.main, h.m
    foot, top = h.base + h.storey(p) - 0.12, p.low - 0.16
    mats = h.mats | {"rib": looks.material("boards", "#85705f"), "dark": looks.paint("#4a3d34"),
                     "cream": CREAM}  # fmt: skip
    out = lambda z: 0.85 - 0.5 * (z - foot) / (top - foot)  # noqa: E731
    z0, z1 = foot + 0.88, foot + 2.5
    for s in "sew":
        a, b = p.side(s)
        w = Wall(m, h.xy(*a), h.xy(*b), mats)
        with m.inferred(lambda mat, s=s: s != h.head):
            row = h.look["windows"][h.name_of(s)]["2"]
            shares = [q[0] for q in row] if isinstance(row, list) else [
                (k + 0.5) / int(row.split()[0]) for k in range(int(row.split()[0]))]  # fmt: skip
            cuts = [(w.len * k - 1.08, w.len * k + 1.08) for k in shares]
            face = lambda c, d, e, f, w=w: quad(  # noqa: E731
                w, "rib", (c, e, out(e - h.low)), (d, e, out(e - h.low)),
                (d, f, out(f - h.low)), (c, f, out(f - h.low)))  # fmt: skip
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
        "wall": looks.material("brick", "#80594b")}  # fmt: skip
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


def court(m, p, b, known, road):
    """The apartment house whose west court is of pale, weathered brick between two wings of orange
    brick, with a fire escape at its paired windows and a broad stack beside them."""
    look = looks.of(b, known)
    wing, pale = looks.material(*known["walls"]["right"]), looks.material(*known["court"])
    with m.parted((0.0, 1.0), [233.47, 246.73], [{look["mats"]["wall"]: wing}, {wing: pale}, {}]):
        town.block(m, p, b, known, look, [], road, 2)
    low, top = b["low"], b["body"][0][1]
    fire_escape(m, (-262.24, 246.72), (-262.1, 233.48), 4.2,
                [low + z + 0.5 for z in known["levels"][2:]])  # fmt: skip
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


def build(m, p):
    table = json.loads((LOOKS / "-2_1.json").read_text())
    road, rows = p.shape("road"), {b["id"]: b for b in p.d["buildings"]}
    street = lambda x, y: road.distance(Point(x, y))  # noqa: E731
    for k, more in ((STEPS, handrails), (ARCHES, arcade), (OFFICE, ribbed), (ROOFS, None)):
        if k not in rows:
            continue
        b = looks.shaped(rows[k], table[k])
        kind = houses.House if more else TwoRoofs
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
    if ESCAPE in rows:
        b, known = rows[ESCAPE], table[ESCAPE]
        town.block(m, p, b, known, looks.of(b, known), [], road, 2)
        fire_escape(m, (-205.66, 290.1), (-209.32, 277.08), 1.75,
                    [b["low"] + z + 0.5 for z in known["levels"][1:]], up=-1)  # fmt: skip
    if DIAMONDS in rows:
        b, known = rows[DIAMONDS], table[DIAMONDS]
        town.block(m, p, b, known, looks.of(b, known), [], road, 2)
        diamonds(m, b, (-1.0, 0.0))
