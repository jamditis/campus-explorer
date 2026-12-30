"""Five things west of the green that a look does not say (looks/-1_1.json, -2_0.json): the
apartment
house on Park Avenue at Jersey Street, which the plan joins with the brown-roofed house beside it;
the
house with hip-roofed dormers and a pediment on its porch, of 1906 on Clark Street; the canopy over
the pumps on Bloomfield Avenue;
and the apartment house of 2014 on Park Street, whose steep roof is only a rim round a flat
deck, with small gables to the street and balconies at its west end; and the shingled mansard
that leans out over the ground floor of the office house on Bloomfield Avenue (looks/-2_1.json).
The gables, the balconies, the canopy's colours and the mansard: street photographs of 2018 that
the looks name.

Outlines, heights and roofs: the 2023 scan and the 2020 aerial. The dormers: National Register
nomination of Glen Ridge (so too the porch's pediment over the steps). UNVERIFIED: the house beside
the apartments (walls, windows, porch), the
canopy's posts and pumps, and every colour."""

import json
from pathlib import Path

import build as town
import houses
import looks
from shapely.geometry import LineString, Point, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

FLATS, HIPS, CANOPY, RIM = "s-145_221", "s-253_34", "s-253_112", "1289202474"
LEAN = "1432273766"
IDS = (FLATS, HIPS, CANOPY, RIM, LEAN)
LOOKS = Path(__file__).parent.parent / "looks"
FLAT = [(-139.52, 234.53), (-152.62, 237.2), (-158.08, 210.39), (-145.08, 207.6)]
SHAPE = [
    (-216.0, 87.2),
    (-176.2, 89.9),
    (-177.9, 123.4),
    (-225.8, 121.9),
    (-224.2, 110.4),
    (-219.4, 107.6),
]


def footprint():
    """The ground under the three houses; under the canopy the pavement goes on."""
    rows = {b["id"]: b for b in json.loads((LOOKS.parent / "plan.json").read_text())["buildings"]}
    house = [(-133.73, 211.23), (-131.02, 224.56), (-138.27, 226.03), (-140.98, 212.71)]
    made = [Polygon(FLAT), Polygon(house), Polygon(SHAPE), Polygon(rows[LEAN]["body"][0][0])]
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
                for k in (0.3, 0.7):
                    z = self.low + foot[0] + 0.35
                    houses.sides.flat_window(
                        w, w.len * k, z, 0.75, self.low + eaves - 0.12 - z, self.look
                    )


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
    fascia, red, green = (looks.paint(c, "metal") for c in ("#303437", "#a8323c", "#6fae3c"))
    x, y = (sum(q[i] for q in ring) / 4 for i in (0, 1))
    d = ((ring[3][0] - ring[0][0]) / 7.85, (ring[3][1] - ring[0][1]) / 7.85)
    z = p.z(x, y)
    with m.inferred():
        m.prism(ring, z + 3.85, z + 4.6, fascia, bottom=True)
        for a, c in zip(ring, [*ring[1:], ring[0]], strict=True):  # red ends with a green stripe
            w = houses.Wall(m, a, c, {"red": red, "green": green})
            if (x - a[0]) * w.n[0] + (y - a[1]) * w.n[1] > 0:
                w = houses.Wall(m, c, a, {"red": red, "green": green})
            w.flat(0, 1.5, z + 3.85, z + 4.6, "red", 0.02)
            w.flat(1.5, 1.75, z + 3.85, z + 4.6, "green", 0.02)
        m.box((x, y), d, (2.9, 0.6), z - 0.2, z + 0.16, looks.paint("#b5b1a7"))
        for k in (-2.3, 2.3):
            m.box((x + d[0] * k, y + d[1] * k), d, (0.13, 0.13), z, z + 3.9, white)
        for k in (-1.0, 1.0):
            m.box((x + d[0] * k, y + d[1] * k), d, (0.45, 0.28), z + 0.16, z + 1.75, grey)
            m.box((x + d[0] * k, y + d[1] * k), d, (0.36, 0.29), z + 1.05, z + 1.5, dark)


def rim(m, low, eaves, mats):
    """Roof planes that climb from the eaves to the edge of a flat deck, 4.6 m in."""
    shape = orient(Polygon(SHAPE))
    ring, n = list(shape.exterior.coords)[:-1], len(SHAPE)

    def offset(d):
        out = []
        for k in range(n):
            a, b, c = (ring[(k + j) % n] for j in (-1, 0, 1))
            rows = []
            for q, r in ((a, b), (b, c)):
                far = Point(q).distance(Point(r))
                nx, ny = (r[1] - q[1]) / far, -(r[0] - q[0]) / far  # outward
                rows.append((nx, ny, nx * q[0] + ny * q[1] + d))
            (e, f, g), (h, i, j) = rows
            det = e * i - f * h
            out.append(((g * i - f * j) / det, (e * j - g * h) / det))
        return out

    o, i = offset(0.45), offset(-4.6)
    z0, z1 = low + eaves, low + eaves + 3.7
    for k in range(n):
        j = (k + 1) % n
        m.poly([(*o[k], z0), (*o[j], z0), (*i[j], z1), (*i[k], z1)], mats["shingle"])
        m.poly([(*o[k], z0 - 0.35), (*o[j], z0 - 0.35), (*o[j], z0), (*o[k], z0)], mats["trim"])
        m.poly(
            [(*i[j], z1), (*i[k], z1), (*i[k], z1 - 1.2), (*i[j], z1 - 1.2)][::-1], mats["shingle"]
        )
    m.poly([(*q, z1 - 1.2) for q in i], mats["shingle"])
    m.poly([(*q, z0 - 0.35) for q in o][::-1], mats["trim"])


def gables(m, low, eaves, mats):
    """Small gables over the street front, and the balconies at its west end."""
    a, c = SHAPE[2], SHAPE[3]
    w = houses.Wall(m, a, c, mats)
    if w.n[1] < 0:
        w = houses.Wall(m, c, a, mats)
    z = low + eaves
    for at, half in ((1.5, 2.1), (3.5, 2.1), (6, 3.3), (8.5, 2.1), (10.5, 2.1)):
        s, rise = w.len * at / 12, half * 0.95
        tri = [w.at(s - half, z - 0.3, 0.12), w.at(s + half, z - 0.3, 0.12),
               w.at(s, z + rise, 0.12)]  # fmt: skip
        m.poly(tri, mats["wall"])
        for k in (-1, 1):
            foot, tip = (s + k * (half + 0.3), z - 0.35), (s, z + rise + 0.12)
            q = [w.at(*foot, 0.6), w.at(*tip, 0.6), w.at(*tip, -2.6), w.at(*foot, 0.1)]
            m.poly(q if k < 0 else q[::-1], mats["shingle"])
            m.poly(q[::-1] if k < 0 else q, mats["trim"])
            edge = [w.at(foot[0], foot[1] - 0.3, 0.6), w.at(s, tip[1] - 0.35, 0.6),
                    w.at(*tip, 0.6), w.at(*foot, 0.6)]  # fmt: skip
            m.poly(edge if k < 0 else edge[::-1], mats["trim"])
    dark = houses.Wall(m, w.at(0, 0)[:2], w.at(w.len, 0)[:2], {"s": looks.paint("#24272b")})
    for k in range(12):  # shutters beside each pair of sashes
        for f in (3.7, 6.6, 9.5, 12.4):
            out = 0.32 if f > 12 and k in (0, 2, 4, 7, 9, 11) else 0.03
            for d in () if out > 0.1 else (-1.18, 1.18):
                s = w.len * (k + 0.5) / 12 + d
                dark.flat(s - 0.2, s + 0.2, low + f + 0.8, low + f + 2.45, "s", out)
    end = houses.Wall(m, SHAPE[3], SHAPE[4], mats | {"cream": looks.paint("#d3bf9f")})
    if end.n[0] > 0:
        end = houses.Wall(m, SHAPE[4], SHAPE[3], end.mats)
    s0 = 0.4 if end.at(0, 0)[1] > end.at(end.len, 0)[1] else end.len - 4.0
    for k in (6.6, 9.5, 12.4):
        end.slab(s0, s0 + 3.6, low + k - 0.2, low + k + 1.0, 1.5, "cream")


def lean(m, p, b, known, near, road):
    """The upper floor's shingles lean out to a deep edge over the ground floor, with a deep cut at
    each window."""
    town.block(m, p, b, known, looks.of(b, known), near, road, 2)
    ring = orient(Polygon(b["body"][0][0]))
    mats = {"tile": looks.material("shingles", "#7f6251"), "dark": looks.paint("#5a3c2e")}
    pts, foot, top, out = list(ring.exterior.coords), b["low"] + 3.45, b["body"][0][1], 0.95
    for a, c in zip(pts, pts[1:], strict=False):
        w = houses.Wall(m, a, c, mats)
        if (w.n[0] + w.n[1]) > 0 and w.n[1] > 0.5 or w.len < 5:
            continue  # the back
        cuts = [(0.235, 1.0), (0.52, 0.62), (0.7, 0.62), (0.87, 0.62)] if w.n[0] < -0.7 else []
        if w.n[1] > 0:
            cuts = []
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
        z = foot + 0.62 * (top - foot)
        for q, half in cuts:  # the shingles run on over the windows
            s, o = w.len * q, out * 0.38
            m.poly([w.at(s - half, z, o), w.at(s + half, z, o), w.at(s + half, top, 0.03),
                    w.at(s - half, top, 0.03)], mats["tile"])  # fmt: skip
            m.poly([w.at(s - half, z, 0), w.at(s + half, z, 0), w.at(s + half, z, o),
                    w.at(s - half, z, o)], mats["dark"])  # fmt: skip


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
    if CANOPY in rows:
        canopy(m, p, rows[CANOPY])
    if RIM in rows:
        b, known = rows[RIM], table[RIM]
        near = LineString(p.own.ROUTE).distance(Polygon(SHAPE)) < 300
        with m.inferred():
            mats = flat(m, p, b, SHAPE, known["top"], known, [], road, 2 if near else 1)
            mats = mats | {"shingle": ("shingle", "roof_4a4d52", "#4a4d52")}
            rim(m, b["low"], known["top"], mats)
            gables(m, b["low"], known["top"], mats)
    if LEAN in rows:
        me = Polygon(rows[LEAN]["body"][0][0]).buffer(0)
        near = [(q, b["body"][0][1]) for k, b in rows.items() if k != LEAN
                for q in [Polygon(b["body"][0][0]).buffer(0)] if q.distance(me) < 2]  # fmt: skip
        lean(m, p, rows[LEAN], table[LEAN], near, road)
