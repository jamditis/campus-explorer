"""Four things west of the green that a look does not say (looks/-1_1.json, -2_0.json): the
apartment
house on Park Avenue at Jersey Street, which the plan joins with the brown-roofed house beside it;
the
house with hip-roofed dormers and a pediment on its porch, of 1906 on Clark Street; the canopy over
the pumps on Bloomfield Avenue with the price board beside it; and the shingled mansard
that leans out over the ground floor of the office house on Bloomfield Avenue (looks/-2_1.json).
The canopy's colours: seen in the street, October 2026. The price board and the mansard: street
photographs of 2018 that the looks name. The apartment house on Park Street is in parkflats_w20.py.

Outlines, heights and roofs: the 2023 scan and the 2020 aerial. The dormers: National Register
nomination of Glen Ridge (so too the porch's pediment over the steps). UNVERIFIED: the house beside
the apartments (walls, windows, porch), the
places of the canopy's posts, its pumps and the two edges away from the avenue, and every colour."""

import json
import math
from pathlib import Path

import build as town
import houses
import letters
import looks
from shapely.geometry import Point, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

FLATS, HIPS, CANOPY = "s-145_221", "s-253_34", "s-253_112"
LEAN = "1432273766"
IDS = (FLATS, HIPS, CANOPY, LEAN)
LOOKS = Path(__file__).parent.parent / "looks"
FLAT = [(-139.52, 234.53), (-152.62, 237.2), (-158.08, 210.39), (-145.08, 207.6)]


def footprint():
    """The ground under the three houses; under the canopy the pavement goes on."""
    rows = {b["id"]: b for b in json.loads((LOOKS.parent / "plan.json").read_text())["buildings"]}
    house = [(-133.73, 211.23), (-131.02, 224.56), (-138.27, 226.03), (-140.98, 212.71)]
    made = [Polygon(FLAT), Polygon(house), Polygon(rows[LEAN]["body"][0][0])]
    return unary_union([*made, Polygon(rows[HIPS]["body"][0][0]).buffer(0)]).buffer(-0.25)


class Hips(houses.House):
    """A house whose dormers have hip roofs."""

    def dormer(self, d, spec=None):
        x0, x1, y0, y1, s, top = d
        p = next(
            q for q in self.parts if q.x0 <= (x0 + x1) / 2 <= q.x1 and q.y0 <= (y0 + y1) / 2 <= q.y1
        )
        wide, eaves = x1 - x0, top - 0.75
        far = p.run_to(top - p.low) + wide / 2
        box = (x0, x1, y0, p.y0 + far) if s == "s" else (x0, x1, p.y1 - far, y1)
        o = 0.18
        roof = houses.Part((box[0] - o, box[1] + o, box[2] - o * (s == "s"), box[3] + o *
        (s == "n"), "hip", eaves,
                            0.75 / (wide / 2 + o)))  # fmt: skip
        for f in roof.planes():
            self.face([(x, y, roof.z(x, y)) for x, y in f], "roof")
            self.face([(x, y, eaves - 0.02) for x, y in f][::-1], "trim")
        body = houses.Part((*box, "flat", eaves, 0))
        body.over = dict.fromkeys(houses.SIDES, 0.0)
        for side in houses.SIDES:
            if side == {"s": "n", "n": "s"}[s]:
                continue
            a, b = body.side(side)
            foot = [p.z(*q) - 0.1 for q in (a, b)]
            self.face(
                [(*a, min(foot[0], eaves)), (*b, min(foot[1], eaves)), (*b, eaves), (*a, eaves)],
                "wall",
            )
            if side == s:
                w = houses.Wall(self.m, self.xy(*a), self.xy(*b), self.mats)
                for k in (0.38, 0.62):
                    # half as high as the face, white above and below (photographs, August 2018)
                    tall = (eaves - foot[0]) * 0.48
                    z = self.low + foot[0] + (eaves - foot[0]) * 0.3
                    houses.sides.flat_window(w, w.len * k, z, 0.62, tall, self.look)


def home(kind, m, p, b, known, road):
    b = looks.shaped(b, known)
    h = kind(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
    with m.inferred(looks.guessed(b, known).__contains__):
        h.build(2)
    return h


def flat(m, p, b, ring, top, known, near, road, detail):
    row = {k: v for k, v in b.items() if k not in ("parts", "body", "chimneys", "dormers")}
    row["body"] = [[[*ring, ring[0]], b["low"] + top]]
    town.block(m, p, row, known, looks.of(row, known), near, road, detail)
    return looks.of(row, known)["mats"]


def canopy(m, p, b):
    """A flat roof on two posts over an island with two pumps."""
    ring = b["body"][0][0][:4]
    white, grey, dark = (
        looks.paint("#dedcd6", "metal"),
        looks.paint("#8d9092", "metal"),
        looks.paint("#3c4043", "metal"),
    )
    fascia, red, green = (looks.paint(c, "metal") for c in ("#1f2b48", "#a8323c", "#6fae3c"))
    x, y = (sum(q[i] for q in ring) / 4 for i in (0, 1))
    d = ((ring[3][0] - ring[0][0]) / 7.85, (ring[3][1] - ring[0][1]) / 7.85)
    z = p.z(x, y)
    m.prism(ring, z + 3.85, z + 4.6, fascia, bottom=True)
    m.poly([(*q, z + 4.61) for q in orient(Polygon(ring)).exterior.coords[:-1]], white)
    m.poly([(*q, z + 3.84) for q in orient(Polygon(ring)).exterior.coords[:-1]][::-1], white)
    price_board(m, p, looks.paint("#303437", "metal"))
    for k, (a, c) in enumerate(zip(ring, [*ring[1:], ring[0]], strict=True)):
        w = houses.Wall(m, a, c, {"red": red, "green": green})
        if (x - a[0]) * w.n[0] + (y - a[1]) * w.n[1] > 0:
            w = houses.Wall(m, c, a, {"red": red, "green": green})
        with m.inferred(lambda mat, k=k: k in (0, 1)):  # seen: the avenue's and the north-west end
            sweep(w, z + 3.85, z + 4.6, k % 2 == 1)
    for k in (-2.3, 2.3):  # one row of grey posts, seen in the street, October 2026
        m.box((x + d[0] * k, y + d[1] * k), d, (0.13, 0.13), z, z + 3.9, grey)
    with m.inferred():
        m.box((x, y), d, (2.9, 0.6), z - 0.2, z + 0.16, looks.paint("#b5b1a7"))
        for k in (-1.0, 1.0):
            m.box((x + d[0] * k, y + d[1] * k), d, (0.45, 0.28), z + 0.16, z + 1.75, grey)
            m.box((x + d[0] * k, y + d[1] * k), d, (0.36, 0.29), z + 1.05, z + 1.5, dark)


def sweep(w, z0, z1, right):
    """The red corner of the canopy's edge with a green arc along it: at the right end of the wall
    (the avenue's face), narrow at the foot, or at the left one, where it runs out longer."""
    foot, head, band = (0.13, 0.41, 0.065) if right else (0.1, 0.42, 0.08)
    at = lambda s: w.len * ((1 - s) if right else s)  # noqa: E731
    rows = [(z0 + (z1 - z0) * k / 10, foot + (head - foot) * (k / 10) ** 0.5) for k in range(11)]
    for (za, a), (zb, b) in zip(rows, rows[1:], strict=False):
        for lo, hi, mat in (((0, 0), (a, b), "red"), ((a, b), (a + band, b + band), "green")):
            q = [w.at(at(lo[0]), za, 0.02), w.at(at(hi[0]), za, 0.02),
                 w.at(at(hi[1]), zb, 0.02), w.at(at(lo[1]), zb, 0.02)]  # fmt: skip
            w.m.poly(q[::-1] if right else q, w.mats[mat])


def price_board(m, p, black):
    """The tall black board with green figures at the corner, square to the avenue."""
    u, (x, y) = (0.85, 0.53), (-258.0, 122.0)
    z = p.z(x, y)
    m.box((x, y), u, (0.16, 0.16), z - 0.2, z + 4.5, looks.paint("#7d8287", "metal"))
    m.box((x, y), u, (1.2, 0.2), z + 4.4, z + 8.3, black, bottom=True)
    ink = {"ink": looks.paint("#35e06a", "metal"), "red": looks.paint("#a8323c", "metal")}
    for k in (1, -1):
        a, b = ((x + u[0] * d * k, y + u[1] * d * k) for d in (-1.2, 1.2))
        w = houses.Wall(m, a, b, ink)
        w.flat(0.3, 2.1, z + 7.3, z + 7.4, "red", 0.22)
        w.flat(0.3, 2.1, z + 7.85, z + 7.95, "red", 0.22)
        for h in (4.75, 6.0):
            letters.write(w, "281" if h > 5 else "287", 0.75, 1.2, z + h, "ink", 0.22)


def lean(m, p, b, known, near, road):
    """The upper floor's shingles lean out to a deep edge over the ground floor, with a deep cut at
    each window; the open corner toward the parking lot; the glass of the entrance, two floors high
    (street photographs of August 2018; the recess's depth is measured on them, roughly)."""
    ring = orient(Polygon(b["body"][0][0]))
    cut = known["recess"]
    line = list(ring.exterior.coords)[:-1]
    k = min(range(len(line)), key=lambda i: line[i][1])  # the corner at the parking lot
    c, to = line[k], lambda e, d: tuple(
        c[i] + (e[i] - c[i]) * d / math.dist(c, e) for i in (0, 1))  # fmt: skip
    f, s = to(line[k - 1], cut["front"]), to(line[(k + 1) % len(line)], cut["right"])
    inner, high = (f[0] + s[0] - c[0], f[1] + s[1] - c[1]), b["low"] + cut["high"]
    notched = [*line[:k], f, inner, s, *line[k + 1 :]]
    body = [[[*notched, notched[0]], high], [[*line, line[0]], b["body"][0][1]]]
    whole = known | {"plant": False}
    town.block(m, p, b | {"body": body}, whole, looks.of(b, known), near, road, 2)
    corner(m, p, f, c, s, inner, high)
    on_roof(m, b)
    mats = {"tile": looks.material("shingles", "#7f6251"), "dark": looks.paint("#5a3c2e")}
    pts, foot, top, out = list(ring.exterior.coords), b["low"] + 3.45, b["body"][0][1], 0.95
    for a, c in zip(pts, pts[1:], strict=False):
        w = houses.Wall(m, a, c, mats)
        if (w.n[0] + w.n[1]) > 0 and w.n[1] > 0.5 or w.len < 5:
            continue  # the back
        cuts = [(0.21, 1.6), (0.52, 0.85), (0.7, 0.85), (0.87, 0.85)] if w.n[0] < -0.7 else []
        if w.n[1] > 0:
            cuts = []
        if w.n[1] < -0.7:  # the wide window toward the parking lot
            cuts = [(0.282, 1.95)]
        at, spans = 0.0, []
        for q, half in cuts:
            spans.append((at, w.len * q - half))
            at = w.len * q + half
        for s0, s1 in [*spans, (at, w.len)]:
            head = [(s0, s1, top)]
            for x0, x1, z1 in head:
                m.poly([w.at(x0, foot, out), w.at(x1, foot, out), w.at(x1, z1, 0.03),
                        w.at(x0, z1, 0.03)], mats["tile"])  # fmt: skip
                m.poly([w.at(x0, foot, 0), w.at(x1, foot, 0), w.at(x1, foot, out),
                        w.at(x0, foot, out)], mats["dark"])  # fmt: skip
                m.poly([w.at(x0, foot, 0), w.at(x0, foot, out), w.at(x0, z1, 0.03)], mats["dark"])
                m.poly([w.at(x1, foot, out), w.at(x1, foot, 0), w.at(x1, z1, 0.03)], mats["dark"])
        if w.n[0] < -0.7:  # the small shingled hood over the window of the ground floor
            c, d, h = w.len * 0.64 - 1.0, w.len * 0.64 + 1.0, b["low"] + 2.25
            m.poly([w.at(c, h, 0.6), w.at(d, h, 0.6), w.at(d, h + 0.6, 0.02),
                    w.at(c, h + 0.6, 0.02)], mats["tile"])  # fmt: skip
            for e in (c, d):
                side = [w.at(e, h, 0), w.at(e, h, 0.6), w.at(e, h + 0.6, 0.02)]
                m.poly(side, mats["tile"])
                m.poly(side[::-1], mats["tile"])
            m.poly([w.at(c, h, 0), w.at(d, h, 0), w.at(d, h, 0.6), w.at(c, h, 0.6)],
                   mats["dark"])  # fmt: skip
            entrance(w, known["entrance"], b["low"])
        share = 0.62 if w.n[0] < -0.7 else 0.45
        z = foot + share * (top - foot)
        for q, half in cuts:  # the shingles run on over the windows
            s, o = w.len * q, out * (1 - share)
            m.poly([w.at(s - half, z, o), w.at(s + half, z, o), w.at(s + half, top, 0.03),
                    w.at(s - half, top, 0.03)], mats["tile"])  # fmt: skip
            m.poly([w.at(s - half, z, 0), w.at(s + half, z, 0), w.at(s + half, z, o),
                    w.at(s - half, z, o)], mats["dark"])  # fmt: skip


def on_roof(m, b):
    """A raised square part at the back corner with three vents, three pale units, a red-topped and
    a dark box (seen from above in Google Earth, by eye, December 2026). UNVERIFIED: sizes and
    places."""
    top, u = b["body"][0][1], (0.942, 0.335)
    pale, dark, red = (looks.paint(c) for c in ("#d2d3cf", "#3b4046", "#9a4336"))
    with m.inferred():
        m.box((-270.9, 187.2), u, (2.4, 2.4), top - 0.1, top + 1.1, dark)
        for k in (-1.2, 0.0, 1.2):
            m.box((-270.9 + k, 187.2), u, (0.12, 0.12), top + 1.1, top + 1.5, pale)
        for x, y in ((-291.0, 181.5), (-286.5, 183.0), (-282.0, 184.5)):
            m.box((x, y), u, (0.8, 0.6), top - 0.1, top + 0.8, pale)
        m.box((-283.0, 179.5), u, (0.6, 0.6), top - 0.1, top + 0.7, pale)
        m.box((-283.0, 179.5), u, (0.65, 0.65), top + 0.7, top + 0.8, red)
        m.box((-278.5, 180.5), u, (0.7, 0.6), top - 0.1, top + 0.8, dark)


def corner(m, p, f, c, s, inner, high):
    """The open recess under the upper floor: dark within, the stucco over its side opening cut on
    a slant from the corner down to the wall."""
    mats = {"dark": looks.paint("#38322d"), "floor": looks.paint("#8f8a80"),
            "wall": looks.material("stucco", "#d3d1ca")}  # fmt: skip
    for a, e in ((f, inner), (inner, s)):
        w = houses.Wall(m, a, e, mats)
        w.flat(0, w.len, min(p.z(*a), p.z(*e)) - 0.2, high, "dark", 0.01)
    ring = [f, c, s, inner]
    m.poly([(*q, high - 0.01) for q in ring[::-1]], mats["dark"])
    m.poly([(*q, p.z(*q) + 0.03) for q in ring], mats["floor"])
    w = houses.Wall(m, c, s, mats)
    edge = [w.at(0, high - 0.55), w.at(w.len, high - 1.3), w.at(w.len, high), w.at(0, high)]
    m.poly(edge, mats["wall"])
    m.poly(edge[::-1], mats["wall"])


def entrance(w, q, low):
    """One upright strip of glass from the pavement to the top of the cut over it: dark frame and
    mullions, a black panel across it at the first floor."""
    w = houses.Wall(w.m, w.at(0, 0)[:2], w.at(w.len, 0)[:2],
                    {"glass": ("glass", "window", "#2b3640"),
                     "frame": looks.paint("#26282a", "metal")})  # fmt: skip
    a, b = w.len * q["at"] - q["wide"] / 2, w.len * q["at"] + q["wide"] / 2
    foot, top, (z0, z1) = low - 0.1, low + q["top"], (low + z for z in q["panel"])
    w.flat(a, b, foot, top, "glass", 0.03)
    for k in range(4):
        s = a + 0.05 + (b - a - 0.1) * k / 3
        w.slab(s - 0.05, s + 0.05, foot, top, 0.08, "frame")
    for z in (low + 0.06, low + 2.1, top - 0.05):
        w.slab(a, b, z - 0.05, z + 0.05, 0.07, "frame")
    w.slab(a, b, z0, z1, 0.14, "frame")


def balconies(m, low, known):
    """Small iron ones on FLATS, before the middle windows of its upper floors: a floor and bars.
    Seen in the street, view of 2025; which windows have them is a guess."""
    iron = {"iron": looks.paint("#2b2c2e", "metal")}
    w = houses.Wall(m, FLAT[0], FLAT[1], iron)
    s0, s1, out = w.len / 2 - 1.15, w.len / 2 + 1.15, 0.75
    for level in known["levels"][1:]:
        z = low + level + 0.55
        w.slab(s0, s1, z, z + 0.06, out, "iron")
        for h in (0.12, 0.92):
            w.slab(s0, s1, z + h, z + h + 0.05, out, "iron", back=out - 0.04)
        for k in range(16):
            s = s0 + (s1 - s0) * k / 15
            w.slab(s - 0.012, s + 0.012, z, z + 0.95, out, "iron", back=out - 0.03)
        for e in (s0, s1 - 0.04):
            w.slab(e, e + 0.04, z + 0.92, z + 0.97, out, "iron")
            for k in range(1, 5):
                o = out * k / 5
                w.slab(e, e + 0.03, z, z + 0.95, o + 0.012, "iron", back=o - 0.012)


def build(m, p):
    table = {k: v for n in ("-1_1", "-2_0", "-2_1") if (LOOKS / f"{n}.json").exists()
             for k, v in json.loads((LOOKS / f"{n}.json").read_text()).items()}  # fmt: skip
    road, rows = p.shape("road"), {b["id"]: b for b in p.d["buildings"]}
    if FLATS in rows:
        b, known = rows[FLATS], table[FLATS]
        house = {k: v for k, v in known["house_beside"].items()}
        flat(
            m,
            p,
            b,
            FLAT,
            12.5,
            {k: v for k, v in known.items() if k != "house_beside"},
            [],
            road,
            2,
        )
        with m.inferred():
            balconies(m, b["low"], known)
        home(
            houses.House,
            m,
            p,
            {k: v for k, v in b.items() if k not in ("chimneys", "dormers")} | {"use": "house"},
            house,
            road,
        )
    if HIPS in rows:
        h = home(Hips, m, p, rows[HIPS], table[HIPS], road)
        # the pediment of its porch, over the steps
        y, front = h.sign("w") * h.groups[0][0], h.main.x0 - table[HIPS]["porches"][0]["deep"]
        ped = houses.Part((front - 0.12, front + 1.7, y - 1.15, y + 1.15, "ridge_x", 3.22, 0.62))
        for f in ped.planes():
            h.face([(a, b, ped.z(a, b)) for a, b in f], "roof")
        a, b, c = (
            (front - 0.06, y + k, z) for k, z in ((1.15, 3.2), (-1.15, 3.2), (0, ped.top() - 0.03))
        )
        h.face([a, b, c], "wall")
        w = houses.Wall(m, h.xy(front - 0.06, y + 1.15), h.xy(front - 0.06, y - 1.15), h.mats)
        w.slab(0, 2.3, h.low + 3.05, h.low + 3.25, 0.08, "trim")
        for s0, s1, z0, z1 in (
            (-0.05, 1.15, 3.2, ped.top()),
            (1.15, 2.35, ped.top(), 3.2),
        ):  # the raking boards
            q = [w.at(s0, h.low + z0 - 0.14, 0.07), w.at(s1, h.low + z1 - 0.14, 0.07),
            w.at(s1, h.low + z1 + 0.03, 0.07),
                 w.at(s0, h.low + z0 + 0.03, 0.07)]  # fmt: skip
            m.poly(q, h.mats["trim"])
        # cream shutters beside the pair in the gable: seen in the street, October 2026
        x, mid = h.wall_line(h.main, "w"), sum(h.extent["w"]) / 2 * h.sign("w")
        w = houses.Wall(m, h.xy(x, mid + 2), h.xy(x, mid - 2), h.mats | {
            "cream": looks.paint("#e6dfc8", "wood")})  # fmt: skip
        z = h.low + h.main.z(x, h.main.y0 + 0.35) + 0.7
        for s in (0.75, 2.87):
            w.slab(s, s + 0.38, z - 0.05, z + 1.2, 0.05, "cream")
    if CANOPY in rows:
        canopy(m, p, rows[CANOPY])
    if LEAN in rows:
        me = Polygon(rows[LEAN]["body"][0][0]).buffer(0)
        near = [(q, b["body"][0][1]) for k, b in rows.items() if k != LEAN
                for q in [Polygon(b["body"][0][0]).buffer(0)] if q.distance(me) < 2]  # fmt: skip
        lean(m, p, rows[LEAN], table[LEAN], near, road)
