"""Six wooden houses that the kit builds from their looks, each with the one recorded part that no
look can say (Glen Ridge nomination, 1978-80): a fieldstone porch with round arched openings and
ashlar voussoirs, an L-shaped porch with turned posts, a porch with paired columns and a closed
railing, a round arched hood on consoles, an eyebrow dormer. The sixth has its porch round a
corner from the scan alone; no record names it.
Three outlines of the plan hold two houses each: `PAIRS` gives one of the two colours of its own.
UNVERIFIED: the colours in `PAIRS`, the sizes of all six, and where the nomination does not place them."""

import math
from pathlib import Path

import houses
import looks
import porches as fore
from facade import Wall
from openings import Face, arch
from shapely.geometry import Point, Polygon

STONE, LSHAPE, PAIRED, HOOD, EYEBROW = (
    "s-506_-34",
    "s-631_-80",
    "s-573_-130",
    "s-606_-52",
    "s-532_-95",
)
CORNER = "s-568_-14"
# id: (from where to where along x the house stands, what it has for itself)
PAIRS = {
    EYEBROW: ((16.5, 99), {"door": "#2b3a4a", "shutters": "#5b6f80"}),
    "s-589_-118": ((-9, 14.5), {"wall": ["siding", "#d9d2bb"], "door": "#5a2a26"}),
    "s-575_-74": ((12.5, 99), {"wall": ["siding", "#c5ccc0"], "door": "#5a2a26"}),
}
IDS = tuple(dict.fromkeys((STONE, LSHAPE, PAIRED, HOOD, EYEBROW, CORNER, *PAIRS)))


def own_mats(own):
    """The materials that a house of a pair has for itself."""
    out = {}
    if "wall" in own:
        out["wall"] = looks.material(*own["wall"])
    if "door" in own:
        out["door"] = ("metal", "trim_" + own["door"][1:], own["door"])
    if "shutters" in own:
        out["shutter"] = ("wood", "trim_" + own["shutters"][1:], own["shutters"])
    return out


class House(houses.House):
    """A house, or two that the plan holds as one: each part in the colours of its own house."""

    def dress(self, x):
        (lo, hi), own = PAIRS.get(self.row["id"], ((0, 0), {}))
        self.plain = getattr(self, "plain", self.mats)
        self.mats = self.plain | (own_mats(own) if lo < x < hi else {})

    def walls(self, p, *more):
        self.dress((p.x0 + p.x1) / 2)
        super().walls(p, *more)

    def joints(self, p, *more):
        self.dress((p.x0 + p.x1) / 2)
        super().joints(p, *more)
        self.mats = self.plain

    def dormer(self, d, spec=None):
        self.dress((d[0] + d[1]) / 2)
        super().dormer(d, spec)
        self.mats = self.plain


def deck(h, x0, x1, y0, y1):
    """The floor of a porch on its foundation."""
    ring = [h.xy(*q) for q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    foot, top = min(h.ground(*q) for q in ring) - 0.3, h.low + h.base
    h.m.prism(ring, foot, top - 0.12, h.mats["base"], top=False)
    h.m.prism(ring, top - 0.12, top, h.mats["floor"], bottom=True)
    h.fronts.append(ring)


def stone(h):
    """Fieldstone up to the roof: three arches to the street, one at each end."""
    m, wall = h.m, h.wall_line(h.main, "e")
    mid, x1, half, thick, head = h.groups[0][0], wall + 2.2, 2.2, 0.32, 3.12
    mid = min(mid, h.extent["e"][1] - half)
    y0, y1 = mid - half, mid + half
    deck(h, wall, x1, y0, y1)
    mats = h.mats | {"wall": h.mats["pier"], "ring": looks.material("limestone", "#cdc6b4")}
    fronts_ = ((mid - h.groups[0][0], 0.72, 0.0), (1.38, 0.42, 0.72), (-1.38, 0.42, 0.72))
    sides_ = {
        "e": ((x1, y0), (x1, y1), [(half + (s if s else 0.0), r, k) for s, r, k in fronts_]),
        "s": ((wall, y0), (x1, y0), [(1.05, 0.66, 0.72)]),
        "n": ((x1, y1), (wall, y1), [(1.15, 0.66, 0.72)]),
    }
    for s, (a, b, holes) in sides_.items():
        long, out = math.dist(a, b), fore.OUT[s]
        z = h.low + h.base
        cuts = [arch(t, r, z + sill, z + 1.62 + r) for t, r, sill in holes]
        cuts = [[(t, max(q, z + 0.001)) for t, q in c] for c in cuts]
        shape = Polygon([(0, z), (long, z), (long, h.low + head), (0, h.low + head)])
        for c in cuts:
            shape = shape.difference(Polygon(c))
        w = Face(m, h.xy(*a), h.xy(*b), mats)
        w.sheet(shape, "wall")
        for c in cuts:
            w.rim(Polygon(c), "wall", -thick, 0.0)
        back = [(q[0] - out[0] * thick, q[1] - out[1] * thick) for q in (b, a)]
        Face(m, h.xy(*back[0]), h.xy(*back[1]), mats).sheet(
            Polygon(
                [(long - t, q) for t, q in shape.exterior.coords],
                [[(long - t, q) for t, q in i.coords] for i in shape.interiors],
            ),
            "wall",
        )
        for t, r, sill in holes:  # the ring of dressed stones, with their joints
            n = 11 if r > 0.6 else 7
            for k in range(n):
                c, d = (math.pi * (k + e) / n for e in (0.06, 0.94))
                deep = r + (0.27 if k == n // 2 else 0.22)
                pts = [(r, c), (deep, c), (deep, d), (r, d)]
                m.poly(
                    [w.at(t + q * math.cos(v), z + 1.62 + q * math.sin(v), 0.04) for q, v in pts],
                    mats["ring"],
                )
            if sill:
                w.slab(t - r - 0.08, t + r + 0.08, z + sill - 0.1, z + sill, 0.06, "ring")
    roof = houses.Part([wall, x1 + 0.35, y0 - 0.35, y1 + 0.35, "shed_w", head, 0.17])
    roof.over["w"] = 0.0
    h.roof(roof)
    for a, b in (((wall, y0), (x1, y0)), ((x1, y1), (wall, y1))):  # up to the roof that leans
        h.face([(*a, head), (*b, head), (*b, roof.z(*b)), (*a, roof.z(*a))], "pier")
    h.face(
        [
            (wall, y1, head - 0.06),
            (x1, y1, head - 0.06),
            (x1, y0, head - 0.06),
            (wall, y0, head - 0.06),
        ],
        "trim",
    )
    fore.steps(h, (x1, h.groups[0][0]), "e", 0.8)


def lshape(h):
    """One deck, one roof and one railing round the corner, and steps only before the door. Drawn
    for
    a front to the east with the other arm on the south; `k` = -1 turns it half round, to the west
    and the north. The arms end where the scan has them."""
    k = 1 if h.head == "e" else -1
    name = dict(zip("esnw", "esnw" if k > 0 else "wnse", strict=True))
    turn = lambda *q: (k * q[0], k * q[1], *q[2:])  # noqa: E731
    line = lambda s: k * h.wall_line(h.main, name[s])  # noqa: E731
    face = lambda pts, mat: h.face([turn(*q) for q in pts], mat)  # noqa: E731

    # noqa: E731
    def floor(a, b, c, d):
        return deck(h, *(sorted((k * a, k * b)) + sorted((k * c, k * d))))

    xw, yw = line("e"), line("s")
    if h.row["id"] == LSHAPE:
        run, low, up, x0, y1, gable = 2.35, 3.3, 0.23, 8.0, line("n") + 0.25, True
    else:
        run, low, up, x0, y1, gable = 3.0, 3.6, 0.25, -9.0, -4.2, False
    x1, y0 = xw + run, yw - run
    xf, yf, xb, ye = x1 - 0.25, y0 + 0.25, x0 + 0.25, y1 - 0.25
    floor(xw, xf, yf, ye)
    floor(xb, xw, yf, yw)
    top, door = low + up * run, k * h.sign(h.head) * h.groups[0][0]
    face([(x1, y0, low), (x1, y1, low), (xw, y1, top), (xw, yw, top)], "roof")
    face([(x0, y0, low), (x1, y0, low), (xw, yw, top), (x0, yw, top)], "roof")
    foot = low - 0.2
    edge = [(x0, y0), (x1, y0), (x1, y1)]
    for a, b in zip(edge, edge[1:], strict=False):
        face([(*a, foot), (*b, foot), (*b, low), (*a, low)], "trim")
    # both ends closed from the beam up to the roof
    face([(x0, yw, foot), (x0, y0, foot), (x0, y0, low), (x0, yw, top)], "trim")
    face([(x1, y1, foot), (xw, y1, foot), (xw, y1, top), (x1, y1, low)], "trim")
    z = low - 0.12
    face([(xw, y1, z), (x1, y1, z), (x1, y0, z), (xw, y0, z)], "trim")
    face([(x0, yw, z), (xw, yw, z), (xw, y0, z), (x0, y0, z)], "trim")
    if gable:
        a, b, peak, x = door - 1.45, door + 1.45, low + 0.74, x1 + 0.06
        face([(x, a, foot), (x, b, foot), (x, b, low), (x, door, peak), (x, a, low)], "trim")
        face([(x, door, peak), (xw, door, peak), (xw, a, low), (x, a, low)], "roof")
        face([(x, b, low), (xw, b, low), (xw, door, peak), (x, door, peak)], "roof")
    head, spec = (lambda *q: low - 0.1), {"posts": "turned"}
    way = [(door - yf, 1.1)]
    cuts, gates = fore.spaced(ye - yf, way, way, 2.5)
    even = lambda n, j: [n * i / j for i in range(j + 1)]  # noqa: E731
    side = lambda a, b, s, c, g: fore.bay(  # noqa: E731
        h, (turn(*a), turn(*b)), name[s], c, g, h.base, head, spec
    )
    side((xf, yf), (xf, ye), "e", cuts, gates)
    side((xb, yf), (xf, yf), "s", even(xf - xb, 4), ())
    side((xf, ye), (xw, ye), "n", even(xf - xw, 1), ())
    side((xb, yw), (xb, yf), "w", even(yw - yf, 1), ())
    fore.steps(h, turn(xf, door), h.head, 0.95)


def paired(h):
    """Two columns side by side at each place of the kit's porch, and boards for its railing."""
    spec, s = h.row["porch"], h.head
    p = houses.Part(fore.rect(h, spec, s))
    axis, way, sign = (0, 1) if s in "sn" else (1, 0), fore.OUT[s], h.sign(s)
    lo, hi = sorted(sign * k for k in ((p.x0, p.x1) if s in "sn" else (p.y0, p.y1)))
    lo, hi = lo + 0.25, hi - 0.25
    face, wall = h.face_of(p, s) - sum(way) * 0.37, h.wall_line(h.main, s)
    spot = lambda t, d: (sign * t, d) if s in "sn" else (d, sign * t)  # noqa: E731
    ways = [(t - lo, half) for t, half in h.groups]
    cuts, gates = fore.spaced(hi - lo, ways, ways, 3.4)
    along, across = (h.u, h.v) if axis[0] == 0 else (h.v, h.u)
    for t in cuts:
        t = min(max(t, 0.42), hi - lo - 0.42)
        # beside the steps the pair stands on the far side, so the way in stays free
        for d in (-0.2, 0.2):
            fore.post(
                h, spot(lo + t + d, face), "round", h.base + 0.8, p.z(*spot(lo + t, face)) - 0.1
            )
    z0, z1 = h.low + h.base, h.low + h.base + 0.8

    def closed(c, line, half):
        h.m.box(h.xy(*c), line, (half, 0.17), z0, z1 - 0.06, h.mats["wall"])
        h.m.box(h.xy(*c), line, (half + 0.03, 0.22), z1 - 0.06, z1, h.mats["trim"], bottom=True)

    for k, (a, b) in enumerate(zip(cuts, cuts[1:], strict=False)):
        if k not in gates:
            closed(spot(lo + (a + b) / 2, face), along, (b - a) / 2)
    for t in (lo + 0.17, hi - 0.17):
        closed(spot(t, (face + wall) / 2), across, abs(face - wall) / 2)


def hood(h):
    """A half round roof on two consoles over the door."""
    s, (t, _) = h.head, h.groups[0]
    lo, hi = h.extent[s]
    p = h.owner(s, t, 1)
    line, sign = h.wall_line(p, s), h.sign(s)
    spot = lambda q: (sign * q, line) if s in "sn" else (line, sign * q)  # noqa: E731
    w = Wall(h.m, h.xy(*spot(lo)), h.xy(*spot(hi)), h.mats)
    t, z, deep, r = t - lo, h.low + h.base + 2.3, 0.95, 0.88
    at, put, trim, n = w.at, h.m.poly, h.mats["trim"], 12
    arc = [(math.cos(math.pi * k / n), math.sin(math.pi * k / n)) for k in range(n + 1)]
    for (a, c), (b, d) in zip(arc, arc[1:], strict=False):
        o = [at(t + a * r, z + c * r, deep), at(t + b * r, z + d * r, deep)]
        i = [
            at(t + a * (r - 0.13), z + c * (r - 0.13), deep),
            at(t + b * (r - 0.13), z + d * (r - 0.13), deep),
        ]
        back = [at(t + a * r, z + c * r), at(t + b * r, z + d * r)]
        deepin = [
            at(t + a * (r - 0.13), z + c * (r - 0.13)),
            at(t + b * (r - 0.13), z + d * (r - 0.13)),
        ]
        put([o[0], back[0], back[1], o[1]], h.mats["roof"])
        put([o[0], o[1], i[1], i[0]], trim)
        put([i[0], i[1], deepin[1], deepin[0]], trim)
        put(
            [
                at(t, z, 0.03),
                at(t + a * (r - 0.13), z + c * (r - 0.13), 0.03),
                at(t + b * (r - 0.13), z + d * (r - 0.13), 0.03),
            ],
            trim,
        )
    for e in (-1, 1):
        q = t + e * (r - 0.09)
        w.slab(q - 0.09, q + 0.09, z - 0.13, z, deep, "trim")
        w.slab(q - 0.07, q + 0.07, z - 0.42, z - 0.13, 0.55, "trim")
        w.slab(q - 0.07, q + 0.07, z - 0.72, z - 0.42, 0.25, "trim")


def eyebrow(h):
    """A low curved dormer: the roof lifts over a window like a brow."""
    s = h.head
    a, b, *_ = h.dormer_row(h.row["brow"])
    sign, mid, wide, high, back, n = h.sign(s), (a + b) / 2, 3.4, 0.8, 1.5, 16
    p = max(
        (q for q in h.solids if q.x0 < mid < q.x1 and s in houses.RISES[q.kind]),
        key=houses.Part.top,
    )
    line = h.face_of(p, s) + sign * back
    z = p.z(mid, line)
    # t to the right seen from outside, d metres in from the front of the dormer
    at = lambda t, d, up: (mid + sign * t, line + sign * d, z + up)  # noqa: E731
    rows = [
        (wide * (k / n - 0.5), high * (0.5 - 0.5 * math.cos(math.tau * k / n)))
        for k in range(n + 1)
    ]
    for (e, f), (g, i) in zip(rows, rows[1:], strict=False):
        h.face(
            [
                at(e, -0.12, f + 0.05),
                at(g, -0.12, i + 0.05),
                at(g, (i + 0.06) / p.rise, i + 0.05),
                at(e, (f + 0.06) / p.rise, f + 0.05),
            ],
            "roof",
        )
        h.face(
            [
                at(e, -0.12, f - 0.06),
                at(g, -0.12, i - 0.06),
                at(g, -0.12, i + 0.05),
                at(e, -0.12, f + 0.05),
            ],
            "trim",
        )
        h.face([at(e, 0, -0.1), at(g, 0, -0.1), at(g, 0, i), at(e, 0, f)], "trim")
        if min(f, i) > 0.28:
            h.face(
                [
                    at(e, -0.02, 0.08),
                    at(g, -0.02, 0.08),
                    at(g, -0.02, i - 0.12),
                    at(e, -0.02, f - 0.12),
                ],
                "glass",
            )
    for t in (-0.35, 0.35):
        h.face(
            [
                at(t - 0.03, -0.04, 0.08),
                at(t + 0.03, -0.04, 0.08),
                at(t + 0.03, -0.04, 0.6),
                at(t - 0.03, -0.04, 0.6),
            ],
            "trim",
        )


def prepared(b):
    """The row of a house without the part that is made here."""
    says, more = dict(b["says"]), {}
    if b["id"] == STONE:
        says["porches"] = [q for q in says["porches"] if q.get("side", "front") != "front"]
    elif b["id"] in (LSHAPE, CORNER):
        says["porches"] = [{"kind": "none"}]
    elif b["id"] == PAIRED:
        more["porch"] = says["porches"][0]
        says["porches"] = [more["porch"] | {"posts": "none", "rail": False}]
    elif b["id"] == HOOD:
        says["porches"] = [q | {"hood": False} for q in says["porches"]]
    elif b["id"] == EYEBROW:
        more["brow"] = says["dormers"][0]
        says["dormers"] = says["dormers"][1:]
    return b | more | {"says": says}


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    made = {
        STONE: stone,
        LSHAPE: lshape,
        PAIRED: paired,
        HOOD: hood,
        EYEBROW: eyebrow,
        CORNER: lshape,
    }
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        known = table[b["id"]]
        h = House(
            m, prepared(b), looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y))
        )
        if b["id"] in (STONE, LSHAPE, CORNER):
            h.sill_steps = lambda groups: None  # the steps lie before the porch made here
        guess = looks.guessed(b, known) | set(own_mats(PAIRS.get(b["id"], (0, {}))[1]).values())
        with m.inferred(guess.__contains__):
            h.build(p.own.detail(Polygon(b["body"][0][0])))
        if b["id"] in made:
            with m.inferred():
                made[b["id"]](h)
        if h.doorway:
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
