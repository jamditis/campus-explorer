"""Nine buildings round the Six Points that one look cannot say, as each is of several bodies or
because the plan takes a flat-roofed shop for a house: First Baptist Church (firstbaptist.py), two
shop blocks on Broad Street and Bloomfield Avenue, five old shops, and a hall whose high windows
stand over a lower wing.

Where each body stands and how high it goes is from the 2023 scan and the 2020 aerial. The strips
that the scan's fit gave them from their taller neighbours are left out. The looks are in
looks/0_-3.json. UNVERIFIED for all but the church: every material, window and door, what no
photograph that their looks name shows."""

import json
import math
from pathlib import Path

import build as town
import firstbaptist
import fronts
import garden
import houses
import letters
import looks
from facade import Wall
from forms import ring
from letters import write
from openings import Face, circle
from shapely.geometry import LineString, Point, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

CHURCH, HALL, SHOP = "1238387530", "1238387535", "1238387532"
# an old house with a shop built out to the street: the parts of the house (None: the scan's), the
# shop's outline in the house's frame, its top
SHOPS = {
    SHOP: (None, (0.4, 9.0, 23.4, 30.0), 4.0),
    "1238387533": ([[0, 8.5, 0, 12.5, "gambrel_x", 7.2, 0.75]], (0.3, 8.0, 12.2, 17.2), 4.3),
    "1238387534": ([[0.3, 9.2, 3.0, 15.7, "ridge_x", 7.2, 0.8],
                    [0.3, 5.7, 9.4, 15.8, "ridge_y", 7.2, 1.2],
                    [3.8, 9.2, 0.3, 3.0, "flat", 4.0, 0]], (0.6, 9.2, 15.4, 19.0), 4.2),
}  # fmt: skip
BOOTH = "s57_-340"
IDS = (CHURCH, HALL, BOOTH, *SHOPS, "786603394", "786603395", "786603404", "786603405")
FILE = Path(__file__).parent.parent / "looks" / "0_-3.json"

# the flat bodies: building -> [(outline, top over its ground, what differs from its look)]
PLAIN = {"shops": [], "windows": {}, "cornices": [{"kind": "cap"}], "bands": [], "pilasters": [],
         "parapets": [], "floors": 1}  # fmt: skip
BARE = {k: [] for k in ("front", "right", "back", "left")}
FLATS = {
    "786603394": [
        ([(4.62, -360.93), (7.94, -338.2), (-0.95, -336.91), (-4.29, -359.63)], 8.46, {}),
        ([(4.62, -360.93), (26.1, -364.07), (29.45, -341.33), (7.94, -338.2)], 5.4,
         PLAIN | {"windows": BARE}),
    ],
    "786603395": [
        ([(-4.29, -359.65), (5.75, -377.96), (36.68, -388.45), (41.06, -375.13), (29.65, -371.97),
          (31.3, -364.9), (26.12, -364.09)], 6.15, {}),  # its parapet, the roof lies lower
        ([(29.65, -371.97), (41.06, -375.13), (49.67, -348.94), (37.13, -344.99)], 8.6,
         PLAIN | {"floors": 2, "windows": BARE}),
        ([(26.12, -364.09), (31.3, -364.9), (37.13, -344.99), (29.47, -341.31)], 4.82,
         PLAIN | {"windows": BARE}),
    ],
    "786603404": [  # to the party wall: the map lets it run into its neighbour
        ([(46.32, -453.0), (64.74, -443.21), (60.5, -435.49),
          (57.12, -437.35), (57.36, -437.79), (53.29, -440.02), (53.05, -439.59), (42.22, -445.54)],
         7.0, {"cornices": []}),
    ],
    "786603405": [(None, 7.4, {})],
}  # fmt: skip


def shop_ring(b):
    """The outline of the shop before an old house."""
    at, u = b["at"], b["turn"]
    x0, x1, y0, y1 = SHOPS[b["id"]][1]
    return [(at[0] + u[0] * x - u[1] * y, at[1] + u[1] * x + u[0] * y)
            for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]  # fmt: skip


def footprint():
    """The ground under the walls as they are drawn here, not under the map's outline."""
    rows = {
        b["id"]: b for b in json.loads((FILE.parent.parent / "plan.json").read_text())["buildings"]
    }
    table = json.loads(FILE.read_text())
    made = [
        firstbaptist.footprint(),
        *(
            town.footprint(
                rows[k] | {"parts": [[*q[:4], 9, 9, 0] for q in v[0]]} if v[0] else rows[k]
            )
            for k, v in SHOPS.items()
        ),
        *(Polygon(shop_ring(rows[k])).buffer(-0.1) for k in SHOPS),
        town.footprint(rows[HALL] | {"parts": table[HALL]["parts"]}),
        Polygon(rows[BOOTH]["body"][0][0]).buffer(-0.1),
    ]
    for k, bodies in FLATS.items():
        made.append(
            unary_union([Polygon(r or rows[k]["body"][0][0]).buffer(0) for r, *_ in bodies]).buffer(
                -0.1
            )
        )
    return unary_union(made)


def plaza():
    return firstbaptist.plaza()


def green():
    return firstbaptist.green()


def flat(m, p, b, ring, top, known, near, road, detail):
    """One body with a flat roof, from the ground up."""
    ring = [*ring, ring[0]]
    row = {k: v for k, v in b.items() if k not in ("parts", "body", "says")}
    row["body"] = [[ring, b["low"] + top]]
    town.block(m, p, row, known, looks.of(row, known), near, road, detail)


def home(m, p, b, parts, known, road, detail):
    """One body with sloping roofs, in the building's own frame."""
    row = {k: v for k, v in b.items() if k not in ("dormers", "chimneys", "says")}
    known = known | {"parts": parts, "porches": known.get("porches", [{"kind": "none"}])}
    row = looks.shaped(row, known)
    h = houses.House(
        m, row, looks.home_mats(row, known), p.z, lambda x, y: road.distance(Point(x, y))
    )
    with m.inferred():
        h.build(detail)
    return h


def hall(m, p, b, known, road, detail):
    """The temple: a white front without door or window that stands as a thick gable over the roof,
    two black boards on it and a third on its left side between the windows and the street, the
    entrance beside its right corner, a round ventilator behind, one tall grey panel high at the
    rear of its side. UNVERIFIED: the sizes."""
    h = home(m, p, b, known["parts"], known, road, detail)
    grey, white = looks.paint("#8f918e"), ("stucco", "wall_stucco_eceeee", "#eceeee")
    mats = h.mats | {
        "board": grey,
        "trim": white,
        "cap": white,
        "fascia": looks.paint("#2e3032", "metal"),
    }
    w = Wall(m, h.xy(32, 12.5), h.xy(18, 12.5), mats)
    with m.inferred():
        w.flat(12.0, 13.2, h.low + 6.8, h.low + 9.2, "trim", 0.03)
        w.flat(12.1, 13.1, h.low + 6.9, h.low + 9.1, "board", 0.045)
    x0, x1, y0, y1, _, eave, rise = known["parts"][0]
    side = Wall(m, h.xy(x0, y0), h.xy(x1, y0), mats | {
        "black": looks.paint("#1b1c1e"), "word": looks.paint("#f0efe9")})  # fmt: skip
    side.slab(17.5, 18.9, h.low + 2.15, h.low + 3.4, 0.14, "black")
    letters.write(side, "TEMPLE", 0.2, 18.2, h.low + 2.5, "word", 0.15, 0.95)
    with m.inferred():
        for s in (0.15, 4.9, 9.9, 15.7):  # the white rain pipes between the windows
            side.slab(s, s + 0.1, h.low, h.low + eave - 0.3, 0.12, "trim")
    f = Face(m, h.xy(x1 - 0.3, y0 + 0.3), h.xy(x1 - 0.3, y1 - 0.3), mats)
    n, eave, deep, up = f.len, h.low + eave, 2.0, 0.65
    peak, flat = eave + up + rise * n / 2, 0.9  # a small level shoulder at each end of the gable
    gable = Polygon([(0, eave - 0.6), (n, eave - 0.6), (n, eave + up), (n - flat, eave + up),
                     (n / 2, peak), (flat, eave + up), (0, eave + up)])  # fmt: skip
    f.raised(gable, "wall", 0.12, -deep)
    top = [(-0.12, eave + up), (flat, eave + up), (n / 2, peak), (n - flat, eave + up),
           (n + 0.12, eave + up)]  # fmt: skip
    for (s, z0), (e, z1) in zip(top, top[1:], strict=False):
        o, i = 0.2, -deep - 0.08
        m.poly([f.at(s, z0 + 0.12, o), f.at(e, z1 + 0.12, o), f.at(e, z1 + 0.12, i),
                f.at(s, z0 + 0.12, i)], mats["cap"])  # fmt: skip
        for q, way in ((o, 1), (i, -1)):
            m.poly([f.at(s, z0 - 0.4, q), f.at(e, z1 - 0.4, q), f.at(e, z1 + 0.12, q),
                    f.at(s, z0 + 0.12, q)][::way], mats["cap"])  # fmt: skip
    for s in (0.0, n - 0.7):
        f.slab(s, s + 0.7, h.low - 0.2, eave - 0.1, 0.14, "wall")
    f.slab(0.0, n, eave - 0.35, eave - 0.1, 0.22, "trim")
    x, y = f.at(n - 0.3, 0, -deep - 1.0)[:2]  # the ventilator at the eave
    with m.inferred():
        for r, z0, z1, mat in ((0.3, -0.3, 0.55, "fascia"), (0.4, 0.55, 0.7, "fascia")):
            m.prism([(x + r * math.cos(math.tau * k / 10), y + r * math.sin(math.tau * k / 10))
                     for k in range(10)], eave + z0, eave + z1, mats[mat], bottom=True)  # fmt: skip
        c, u = h.xy(x0 + 0.8, y0 - 0.42), (f.u[0], f.u[1])  # the chimney outside its left wall
        m.box(c, u, (0.42, 0.42), h.low - 0.3, eave + 2.9, white)
        m.box(c, u, (0.26, 0.26), eave + 2.9, eave + 3.4, looks.paint("#a5553c"))
        boards(f, h.low)
        porch(m, p, h)


def boards(f, low):
    """The two boards with the temple's name under a small ledge, a round sign beside them."""
    f.mats = f.mats | {"black": looks.paint("#1b1c1e"), "word": looks.paint("#f0efe9")}
    for a, b, text in ((2.6, 5.7, "TEMPLE OF"), (5.85, 8.95, "RADIANT LIGHT")):
        f.slab(a, b, low + 2.75, low + 3.5, 0.18, "black")
        letters.write(f, text, 0.24, (a + b) / 2, low + 3.0, "word", 0.19, 0.95, bold=True)
    f.slab(2.4, 9.15, low + 3.62, low + 3.74, 0.34, "cap")
    f.sheet(Polygon(circle(9.85, low + 3.1, 0.3)), "black", 0.15)
    f.sheet(Polygon(circle(9.85, low + 3.1, 0.27)), "cap", 0.16)


def lion(m, at, u, z):
    """A dark statue of a sitting lion on a block; it looks along `u`."""
    dark, v = looks.paint("#4a4b4a"), (-u[1], u[0])
    spot = lambda a, b: (at[0] + u[0] * a + v[0] * b, at[1] + u[1] * a + v[1] * b)  # noqa: E731
    m.box(at, u, (0.42, 0.24), z - 0.1, z + 0.28, looks.paint("#b9b6ae"), True)
    z += 0.28
    for a, b, up, r, high in ((-0.16, 0.0, 0.0, 0.23, 0.5), (0.02, 0.0, 0.1, 0.19, 0.72),
                              (0.12, 0.0, 0.56, 0.23, 0.46), (0.2, 0.0, 0.62, 0.15, 0.32),
                              (0.32, 0.0, 0.64, 0.08, 0.15), (0.1, 0.13, 0.94, 0.05, 0.1),
                              (0.1, -0.13, 0.94, 0.05, 0.1)):  # fmt: skip
        garden.bush(m, spot(a, b), z + up, r, high, dark)
    for b in (-0.12, 0.12):
        m.box(spot(0.2, b), u, (0.055, 0.055), z, z + 0.55, dark, True)
        m.box(spot(0.27, b), u, (0.11, 0.065), z, z + 0.08, dark, True)


def porch(m, p, h):
    """The entrance beside the right corner: a red double door in field stone, seven steps with a
    green carpet, a black round canopy on slim posts, two lions; the bushes and the hedge."""
    red, black = looks.paint("#6d2422", "wood"), looks.paint("#1d1e20", "metal")
    white, step = looks.paint("#e6e8e8"), looks.paint("#aaa59b")
    carpet, cloth = looks.paint("#2c4a37"), looks.paint("#1c1d1f")
    mid, half = 14.35, 1.1
    a, b = h.xy(27, 0), h.xy(28, 0)
    u = (b[0] - a[0], b[1] - a[1])
    floor = h.low + 1.2
    mats = {"stone": ("stone", "wall_fieldstone_8e8b84", "#8e8b84"), "red": red, "white": white,
            "dark": black}  # fmt: skip
    f = Face(m, h.xy(27, 12.5), h.xy(27, 16.2), mats)
    f.slab(0.0, 3.7, h.low - 0.2, h.low + 4.6, 0.14, "stone")
    s = mid - 12.5
    f.slab(s - 0.95, s + 0.95, floor, floor + 2.4, 0.17, "white")
    for k in (-1, 1):
        f.slab(s + 0.43 * k - 0.4, s + 0.43 * k + 0.4, floor, floor + 2.28, 0.2, "red")
        f.slab(s + 0.1 * k - 0.02, s + 0.1 * k + 0.02, floor + 0.95, floor + 1.25, 0.25, "dark")
    side = Wall(m, h.xy(27, 16.2), h.xy(18, 16.2), mats)  # the annex's narrow black slits
    for q in (1.6, 3.6, 5.6, 7.6):
        side.flat(q - 0.14, q + 0.14, h.low + 2.0, h.low + 4.2, "dark", 0.03)
    for k in range(7):  # the landing, then the steps
        x0, x1 = (27.1, 28.4) if k == 0 else (28.4 + 0.31 * (k - 1), 28.4 + 0.31 * k)
        top = floor - 0.171 * k
        c = h.xy((x0 + x1) / 2, mid)
        m.box(c, u, ((x1 - x0) / 2, half), h.low - 0.6, top, step)
        m.box(c, u, ((x1 - x0) / 2 + 0.01, 0.75), top - 0.17, top + 0.015, carpet)
    ends, spring = (27.2, 34.0), h.low + 3.75
    arc = [(half * math.cos(math.pi * k / 10), half * math.sin(math.pi * k / 10))
           for k in range(11)]  # fmt: skip
    at = lambda x, q: (*h.xy(x, mid - q[0]), spring + q[1])  # noqa: E731
    for q, r in zip(arc, arc[1:], strict=False):
        face = [at(ends[0], q), at(ends[1], q), at(ends[1], r), at(ends[0], r)]
        m.poly(face, cloth)
        m.poly(face[::-1], cloth)
    m.poly([at(ends[1], q) for q in arc], cloth)
    m.poly([at(ends[1], q) for q in arc][::-1], cloth)
    for n in (-half, half):
        c = h.xy(sum(ends) / 2, mid + n)
        m.box(c, u, ((ends[1] - ends[0]) / 2, 0.02), spring - 0.28, spring, cloth, True)
        for x in (30.6, 33.9):
            c = h.xy(x, mid + n)
            m.box(c, u, (0.03, 0.03), p.z(*c) - 0.1, spring, black)
        c = h.xy(34.45, mid + n * 1.1)
        lion(m, c, u, p.z(*c))
    for y, r, high in ((1.4, 1.05, 1.9), (3.7, 1.15, 2.1), (6.1, 1.1, 1.95), (8.5, 1.15, 2.1),
                       (10.8, 1.0, 1.8)):  # fmt: skip
        c = h.xy(33.35, y)
        garden.bush(m, c, p.z(*c), r, high)
        if getattr(p, "props", None):
            p.props.hold(*c, 1.4)
    if getattr(p, "props", None):
        for y in (2.0, 9.5):  # the parking meters
            p.props.put("meter_station", *h.xy(38.3, y), math.atan2(u[1], u[0]))
    garden.hedge(m, h.xy(33.0, 17.4), h.xy(18.5, 17.4), p.z, 0.8, 1.15)


def junction(m, low):
    """The sign of 786603394: yellow words and lines on the navy band."""
    mats = {"gold": looks.paint("#e3b23a"), "navy": looks.paint("#25346b", "metal")}
    w = Wall(m, (-0.95, -336.91), (-4.29, -359.63), mats)
    n = w.len
    w.slab(0.1, n - 0.1, low + 3.45, low + 4.85, 0.12, "navy")
    for z in (3.45, 4.73):
        w.slab(0.1, n - 0.1, low + z, low + z + 0.12, 0.16, "gold")
    write(w, "DOLLAR JUNCTION", 0.6, n * 0.745, low + 3.86, "gold", 0.15)
    mats["iron"] = looks.paint("#232426", "metal")
    for k in (0.1, 0.33, 0.56, 0.79):  # the small lamps on the brick over the band
        w.slab(n * k - 0.02, n * k + 0.02, low + 5.17, low + 5.21, 0.34, "iron")
        w.slab(n * k - 0.11, n * k + 0.11, low + 5.02, low + 5.17, 0.42, "iron", back=0.24)
    for a, b in ((0.012, 0.085), (0.955, 0.99)):
        for z in (3.85, 4.1, 4.35):
            w.flat(n * a, n * b, low + z, low + z + 0.08, "gold", 0.14)


def corner_shop(m, p, low):
    """What the look of 786603395 cannot say: its raised letters, and the wide hipped canopy of blue
    ribbed metal round its corner, on two posts."""
    mats = {"blue": looks.paint("#3a4a78", "metal"), "red": looks.paint("#c8552f"),
            "tin": looks.paint("#35568a", "metal"), "rib": looks.paint("#5f83b5", "metal"),
            "copper": looks.paint("#9a5f3c", "metal"), "pale": looks.paint("#d8d2c4"),
            "post": looks.paint("#7f7c76")}  # fmt: skip
    w = Wall(m, (-4.29, -359.65), (5.75, -377.96), mats)
    v = Wall(m, (5.75, -377.96), (36.68, -388.45), mats)
    write(w, "VALUE ZONE", 0.62, w.len * 0.55, low + 4.75, "blue", 0.1, raised=0.1)
    write(w, "DEPARTMENT STORE", 0.3, w.len * 0.55, low + 4.25, "red", 0.1, raised=0.1)
    side = Wall(m, (36.68, -388.45), (49.67, -348.94), mats | {
        "frame": looks.paint("#3c4658", "metal"), "board": looks.paint("#c9ccc8"),
        "box": looks.paint("#b3262a", "metal")})  # fmt: skip
    with m.inferred():  # the painted panel high up, its words unknown, and the fire box
        side.slab(3.0, 10.6, low + 3.6, low + 5.4, 0.05, "frame")
        side.flat(3.15, 10.45, low + 3.75, low + 5.25, "board", 0.06)
        side.slab(6.3, 6.75, low + 1.2, low + 1.85, 0.16, "box")
    deep, foot, top = 2.0, low + 3.05, low + 4.45
    k = deep * math.tan((math.atan2(v.u[1], v.u[0]) - math.atan2(w.u[1], w.u[0])) / 2)
    n = w.len
    low_ = [w.at(n - 4.4, foot), w.at(n - 4.4, foot, deep), w.at(n + k, foot, deep),
            v.at(3.6, foot, deep), v.at(3.6, foot)]  # fmt: skip
    high = [w.at(n - 3.2, top), w.at(n - 3.2, top, 0.05), w.at(n, top, 0.05), v.at(2.4, top, 0.05),
            v.at(2.4, top)]  # fmt: skip
    for a, b, c, d in zip(low_, low_[1:], high[1:], high, strict=False):
        m.poly([a, b, c, d], mats["tin"])
        steps = max(2, round(math.dist(a, b) / 0.42))
        for i in range(steps + 1):  # the ribs
            q, r = (tuple(e[j] + (f[j] - e[j]) * i / steps for j in range(3))
                    for e, f in ((a, b), (d, c)))  # fmt: skip
            u = ((b[0] - a[0]) / math.dist(a, b) * 0.03, (b[1] - a[1]) / math.dist(a, b) * 0.03)
            rib = ((q, -1), (q, 1), (r, 1), (r, -1))
            m.poly([(e[0] + u[0] * s, e[1] + u[1] * s, e[2] + 0.04) for e, s in rib], mats["rib"])
        drop = [(x, y, z - 0.38) for x, y, z in (a, b)]
        m.poly([*drop, b, a], mats["pale"])
    under = [(x, y, z - 0.38) for x, y, z in low_]
    corner = w.at(n, foot - 0.38)
    m.poly([under[2], under[1], under[0], corner], mats["pale"])
    m.poly([under[4], under[3], under[2], corner], mats["pale"])
    w.slab(n - 3.3, n, top - 0.03, top + 0.12, 0.14, "copper")
    v.slab(0, 2.5, top - 0.03, top + 0.12, 0.14, "copper")
    for q, r in ((w.at(n + k * 0.75, 0, deep * 0.75), 0.24), (v.at(3.35, 0, deep - 0.25), 0.08)):
        z = p.z(*q[:2])
        m.prism(ring(q[:2], r, 12), z - 0.2, foot - 0.37, mats["post"])


def deck(m, w, z):
    """The black rail with four pale posts along the edge of a flat shop's roof."""
    black, pale = looks.paint("#26282a", "metal"), looks.paint("#d5d2c8")
    u = ((w.at(1, 0)[0] - w.at(0, 0)[0]), (w.at(1, 0)[1] - w.at(0, 0)[1]))
    mid = w.at(w.len / 2, 0, -0.45)[:2]
    with m.inferred():
        for up in (0.25, 0.55, 0.85):
            m.box(mid, u, (w.len / 2 - 0.3, 0.02), z + up, z + up + 0.05, black, True)
        for k in range(4):
            at = w.at(0.3 + (w.len - 0.6) * k / 3, 0, -0.45)[:2]
            m.box(at, u, (0.06, 0.06), z - 0.5, z + 1.0, pale)


def booth(m, p, b):
    """The small drive-up booth behind the bank: a flat dark roof that reaches far over pale block
    posts, a low house under it, open to the lane on one side. UNVERIFIED: which side is open, the
    sizes under the roof."""
    ring_, top = b["body"][0]
    ring_ = [tuple(q[:2]) for q in ring_[:4]]
    pale, dark = looks.material("block", "#b9b4a8"), looks.paint("#474b53")
    glass, edge = looks.paint("#3a4046", "metal"), looks.paint("#5a5e64", "metal")
    x, y = (sum(q[k] for q in ring_) / 4 for k in (0, 1))
    d = math.dist(ring_[0], ring_[1])
    u = ((ring_[1][0] - ring_[0][0]) / d, (ring_[1][1] - ring_[0][1]) / d)
    v, half = (-u[1], u[0]), d / 2
    spot = lambda s, t: (x + u[0] * s + v[0] * t, y + u[1] * s + v[1] * t)  # noqa: E731
    low = min(p.z(*q) for q in ring_)
    with m.inferred():
        m.box((x, y), u, (half - 0.02, half - 0.02), low - 0.4, max(p.z(*q) for q in ring_) + 0.05,
              looks.material("concrete", "#aaa69c"))  # fmt: skip
        m.box((x, y), u, (half, half), top - 0.5, top, edge, True)
        m.box((x, y), u, (half - 0.15, half - 0.15), top - 0.02, top + 0.03, dark)
        for s in (-1, 0, 1):
            for t in (-1, 0, 1):
                if (s, t) != (0, 0) and (s, t) != (1, 0):  # the lane's side has no middle post
                    m.box(spot(s * (half - 0.6), t * (half - 0.6)), u, (0.2, 0.2), low - 0.3,
                          top - 0.48, pale)  # fmt: skip
        m.box(spot(-1.0, 0), u, (1.2, 1.7), low - 0.3, top - 0.49, pale)
        a, e = spot(0.2, -1.7), spot(0.2, 1.7)
        w = Wall(m, a, e, {"glass": glass, "edge": edge})
        w.slab(0.5, 2.9, low + 1.0, low + 2.3, 0.05, "edge")
        w.flat(0.6, 2.8, low + 1.1, low + 2.2, "glass", 0.06)


def extras(m, p, key, low):
    """What pictures from the road show beside the looks: the signs of 786603394 and 786603395, the
    round tile on 786603404, the small hipped roof behind 786603394."""
    if key == "786603394":
        junction(m, low)
    if key == "786603395":
        corner_shop(m, p, low)
    if key == "786603404":
        ring = FLATS[key][0][0]
        w = Wall(m, ring[-1], ring[0], {"red": looks.paint("#8a3b33")})
        spot = [(w.len / 2 + 0.3 * math.cos(math.tau * k / 14),
                 low + 6.35 + 0.19 * math.sin(math.tau * k / 14)) for k in range(14)]  # fmt: skip
        m.poly([w.at(*q, 0.05) for q in spot], w.mats["red"])
    if key == "786603394":
        roof = ("shingle", "roof_4b4a48", "#4b4a48")
        (ax, ay), (bx, by) = (4.3, -354.5), (5.4, -347.0)
        ux, uy = 0.99, -0.145
        base = [(ax, ay), (ax - 6 * ux, ay - 6 * uy), (bx - 6 * ux, by - 6 * uy), (bx, by)]
        cx, cy = (sum(q[k] for q in base) / 4 for k in (0, 1))
        ring = list(orient(Polygon(base)).exterior.coords)[:-1]
        top = [(cx + (x - cx) * 0.3, cy + (y - cy) * 0.3, low + 9.7) for x, y in ring]
        for k in range(4):
            j = (k + 1) % 4
            m.poly([(*ring[k], low + 7.9), (*ring[j], low + 7.9), top[j], top[k]], roof)
        m.poly(top, roof)


def roof_sign(m, b):
    """The white and blue board on steel legs on the roof of 786603406, at the right end of its
    front, without its words. UNVERIFIED: its size, how the colours lie."""
    ring, top = b["body"][0]
    x, y = min(ring, key=lambda q: q[0] * 0.887 + q[1] * 0.462)[:2]  # the corner by the avenue
    c = Polygon(ring).centroid
    d = math.dist((x, y), (c.x, c.y))
    u = ((c.x - x) / d, (c.y - y) / d)
    a, e = ((x + u[0] * t, y + u[1] * t) for t in (1.2, 7.2))
    w = Wall(m, a, e, {"board": looks.paint("#e9ebe8", "metal"), "edge": looks.paint("#8f9496"),
                       "iron": looks.paint("#2b2c2e", "metal"),
                       "blue": looks.paint("#2f5a94", "metal")})  # fmt: skip
    n = w.len
    for s in (0.4, n / 2, n - 0.4):
        w.slab(s - 0.06, s + 0.06, top - 0.8, top + 1.0, 0.06, "iron", back=-0.06)
    w.slab(0, n, top + 0.9, top + 2.9, 0.15, "edge", back=-0.15)
    r = Wall(m, e, a, w.mats)
    for q in (w, r):
        q.flat(0.1, n - 0.1, top + 1.0, top + 2.8, "board", 0.17)
        q.flat(0.1, n - 0.1, top + 1.0, top + 1.6, "blue", 0.18)


def blue_sign(m, ring, low):
    """The blue sign over the middle of the shop before 1238387534."""
    w = Wall(m, ring[2], ring[3], {"blue": looks.paint("#2f5a94", "metal"),
                                   "pale": looks.paint("#e8e8e2")})  # fmt: skip
    a, b = w.len * 0.27, w.len * 0.73
    w.slab(a, b, low + 2.92, low + 3.5, 0.12, "blue")
    w.flat(a + 0.3, b - 0.3, low + 3.16, low + 3.24, "pale", 0.13)


def hood(m, h):
    """The small hood over the door in the side of the house of 1238387534."""
    w = Wall(m, h.xy(9.2, 0.3), h.xy(9.2, 15.7), {"hood": looks.paint("#eceae4")})
    with m.inferred():
        w.slab(11.3, 12.8, h.low + 2.85, h.low + 3.0, 0.75, "hood")


def bars(m, low):
    """The bars before the two shop windows of 1385595544, one window on each side of the door."""
    w = Wall(m, (50.8, -461.5), (53.7, -467.0), {"bar": looks.paint("#1f2022", "metal")})
    for a, b in ((0.66, 2.5), (w.len - 2.5, w.len - 0.66)):
        for k in range(1, round((b - a) / 0.2)):
            s = a + 0.2 * k
            w.slab(s - 0.012, s + 0.012, low + 0.92, low + 2.38, -0.04, "bar", back=-0.07)
        for z in (1.25, 2.05):
            w.slab(a, b, low + z, low + z + 0.025, -0.035, "bar", back=-0.075)


def build(m, p):
    table, road = json.loads(FILE.read_text()), p.shape("road")
    rows = {b["id"]: b for b in p.d["buildings"]}
    solid = [(Polygon(b["body"][0][0]).buffer(0), b["body"][0][1], k) for k, b in rows.items()]
    route = LineString(p.own.ROUTE)
    if "786603406" in rows:
        with m.inferred():
            roof_sign(m, rows["786603406"])
    if "1385595544" in rows:
        bars(m, rows["1385595544"]["low"])
    for key in IDS:
        b = rows.get(key)
        if not b:
            continue
        known = table[key]
        if key == CHURCH:
            firstbaptist.build(m, p)
            continue
        if key == BOOTH:
            booth(m, p, b)
            continue
        whole = Polygon(b["body"][0][0]).buffer(0)
        near = [
            (s, t) for s, t, k in solid if k != key and k not in FLATS and s.distance(whole) < 2
        ]
        for k in FLATS:  # the neighbours that stand here, as high as they are drawn
            if k in rows and k != key and Polygon(rows[k]["body"][0][0]).distance(whole) < 2:
                near += [
                    (Polygon(r or rows[k]["body"][0][0][:-1]), rows[k]["low"] + t)
                    for r, t, _ in FLATS[k]
                ]
        detail = 2 if whole.distance(route) < p.own.NEAR else 1
        if key == HALL:
            hall(m, p, b, known, road, p.own.detail(whole))
            continue
        if key in SHOPS:
            house = known["house"] | {"unverified": True}
            parts = SHOPS[key][0] or b["parts"][:1] + b["parts"][2:]
            h = home(m, p, b, parts, house, road, detail)
            ring = shop_ring(b)
            flat(m, p, b, ring, SHOPS[key][2], known, [], road, detail)
            if key == "1238387533":
                deck(m, Wall(m, ring[2], ring[3], {}), b["low"] + SHOPS[key][2])
            if key == "1238387534":
                blue_sign(m, ring, b["low"])
                hood(m, h)
            continue
        bodies = [(r or b["body"][0][0], t, q) for r, t, q in FLATS[key]]
        bodies = [(r[:-1] if r[0] == r[-1] else r, t, q) for r, t, q in bodies]
        for n, (ring, top, more) in enumerate(bodies):
            beside = [(Polygon(r), b["low"] + t) for k, (r, t, _) in enumerate(bodies) if k != n]
            flat(m, p, b, ring, top, known | more, near + beside, road, detail)
        extras(m, p, key, b["low"])
        if (
            key == "786603404" and known["cornices"][0]["kind"] != "cap"
        ):  # its cornice ends at the party wall, under the neighbour's
            q = known["cornices"][0]
            (ax, ay), (bx, by) = FLATS[key][0][0][-1], FLATS[key][0][0][0]
            far = ((ax - bx) ** 2 + (ay - by) ** 2) ** 0.5
            k = 1 - 0.6 * q["deep"] / far  # a cornice stands out by that much at its ends
            w = Wall(
                m, (ax, ay), (ax + (bx - ax) * k, ay + (by - ay) * k), looks.of(b, known)["mats"]
            )
            with m.inferred():
                fronts.cornice(w, q, b["low"] + 7.0, detail)
