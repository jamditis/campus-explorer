"""The brownstone bank with a broad octagonal corner in Glen Ridge, a Fulton Bank on 30 December
2026: rough pink-brown stone, fans of red stone over the first-floor windows with iron grilles
before them, a thin belt round the corner, the porch with its hipped slate roof and the stair inside
it, the tall stone chimney, the roof that runs over the corner in one; toward the car park a band of
five windows over a wide triple one and a door under a flat roof on two posts; behind it plastered
boxes, a small porch on Darwin Place and the flat roof over the drive lane. All of it is measured by
eye on a drive round the house that day, the chimney's place on the aerial of 2020. The house itself
is the one of its look (looks/-4_2.json). UNVERIFIED: the sizes of the parts drawn here."""

import math
from pathlib import Path

import houses
import looks
import porches
import sides
from facade import Wall
from forms import turned
from letters import write

ID = "1427130138"
STONE = looks.paint("#7f6255")
PALE = looks.paint("#cdc3a8")
TILE = ("shingle", "roof_66625f", "#66625f")
PLASTER = ["stucco", "#dbd9d2"]
EDGE = looks.paint("#43372f", "metal")  # the flat roofs'
BLUE = looks.paint("#22386f", "metal")
WHITE = looks.paint("#f1f2f0")
HIGH = 0.82  # the lintels
PORCH = (1.6, 6.4, 2.7)  # from, to along the front, and how deep
FLUE = looks.paint("#2c2927")
KERB = 0.35  # the low stone wall under its posts
CHIMNEY = (21.7, 8.9, 12.0, 0.6, 0.55)  # its middle, its top, half its length and width
LAMP = ("glass", "window_lamp", "#d9d3bd")
UNSEEN = ("back",)
OPENINGS = ("trim", "window", "door", "garage")


def blocks(mat):
    """Brownstone as rough blocks; the kit's own is one smooth face."""
    return ("rubble", mat[1] + "_rubble", mat[2]) if "brownstone" in mat[1] else mat


def grille(w, s, z, wide, tall):
    """An iron grille with pointed bars before the lower part of a window."""
    a, b, n = s - wide / 2, s + wide / 2, max(4, round(wide / 0.16))
    for h in (0.06, tall * 0.5):
        w.flat(a, b, z + h, z + h + 0.035, "iron", 0.16)
    for k in range(n + 1):
        c = a + wide * k / n
        w.flat(c - 0.011, c + 0.011, z, z + tall * 0.62, "iron", 0.165)
    for c in (a, b):  # its stays to the wall
        w.slab(c - 0.015, c + 0.015, z + tall * 0.5, z + tall * 0.5 + 0.035, 0.16, "iron")


def splayed(w, s, z, wide):
    """A flat arch of smooth stone over an opening: narrower below than above."""
    a, b = wide / 2 + 0.06, wide / 2 + 0.34
    low = [w.at(s - a, z, 0.05), w.at(s + a, z, 0.05)]
    top = [w.at(s + b, z + HIGH, 0.05), w.at(s - b, z + HIGH, 0.05)]
    w.m.poly([*low, *top], STONE)
    w.m.poly([w.at(s - b, z + HIGH, 0.05), w.at(s + b, z + HIGH, 0.05), w.at(s + b, z + HIGH, 0),
              w.at(s - b, z + HIGH, 0)], STONE)  # fmt: skip


def corners(h, q):
    """The faces of the look's corner tower, as houses.py lays them out."""
    s = h.side_named(q["side"])
    (lo, hi), sign = h.extent[s], h.sign(s)
    t, way = lo + (hi - lo) * q["at"], sum(porches.OUT[s])
    d = h.wall_line(h.owner(s, min(max(t, lo), hi), 1), s) + way * q["out"]
    x, y = (sign * t, d) if s in "sn" else (d, sign * t)
    r = q["wide"] / 2 / math.cos(math.pi / 8)
    turn = [math.tau * (j + 0.5) / 8 for j in range(8)]
    return (x, y), [(x + r * math.cos(k), y + r * math.sin(k)) for k in turn]


def tower(h, q):
    """The corner: a window on each of its faces on both floors, the band, the lintels, its roof
    and the ridge from there to the house's."""
    (x, y), pts = corners(h, q)
    foot = min(h.ground(*h.xy(*k)) for k in pts) - 0.4
    z, floor, top = h.low + h.base, h.low + h.base + (q["high"] - h.base) / 2, h.low + q["high"]
    look = h.look | {"heads": "none"}
    lower = {"w": 1.25, "h": 1.75, "sill": 0.6}
    upper = {"w": 1.25, "h": 1.5, "sill": 0.85, "panes": [2, 1, 2, 1]}
    for a, b in zip(pts, [*pts[1:], pts[0]], strict=True):
        w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats | {"stone": STONE})
        w.flat(0, w.len, foot, z, "base")
        sides.strip(w, z, floor, [(w.len / 2, "sash", lower)], look, 2)
        sides.strip(w, floor, top, [(w.len / 2, "sash", upper)], look, 2)
        w.slab(-0.02, w.len + 0.02, floor + 0.62, floor + 0.74, 0.07, "stone")
        splayed(w, w.len / 2, z + lower["sill"] + lower["h"], lower["w"] - 0.15)
        grille(w, w.len / 2, z + lower["sill"], lower["w"], lower["h"])
    out = [(x + (a - x) * 1.14, y + (b - y) * 1.14, q["high"]) for a, b in pts]
    h.m.prism([h.xy(*k[:2]) for k in out], top - 0.2, top, h.mats["trim"], bottom=True)
    p, peak = h.main, (x, y, q["high"] + q["peak"])
    for a, b in zip(out, [*out[1:], out[0]], strict=True):
        h.face([a, b, peak], "roof")
    half = (p.y1 - p.y0) / 2
    end = (p.x1 - half, p.y0 + half, p.top())
    h.face([(p.x1, y - 2.2, p.low), peak, end], "roof")
    h.face([peak, (x - 2.2, p.y1, p.low), end], "roof")


def lintels(h):
    for name, rows in h.look["windows"].items():
        s = h.side_named(name)
        lo, hi = h.extent[s]
        for at, kind, more in sides.items(rows["1"]):
            if kind in sides.DOORS or kind == "small":
                continue
            t = lo + (hi - lo) * at
            p = h.owner(s, t, 1)
            a, b = p.side(s)
            w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
            wide, tall, sill, _ = sides.size(kind, more)
            with h.m.inferred(lambda _, name=name: name in UNSEEN):
                splayed(w, t - h.line(p, s)[0], h.low + h.base + sill + tall, wide)
                if name == "right":
                    grille(w, t - h.line(p, s)[0], h.low + h.base + sill, wide, tall)


def lantern(h, c, z):
    """A small black lantern with a peaked top on the face of a post."""
    iron, turn = h.mats["iron"], math.atan2(h.u[1], h.u[0]) + math.pi / 4
    turned(h.m, c, [(0.0, z - 0.1), (0.06, z), (0.07, z + 0.03)], iron, 4, turn)
    turned(h.m, c, [(0.07, z + 0.03), (0.11, z + 0.27)], LAMP, 4, turn)
    turned(h.m, c, [(0.14, z + 0.27), (0.05, z + 0.38), (0.0, z + 0.46)], iron, 4, turn)


def rail(h, a, b):
    """An iron handrail with its bars from a to b, (x, y, z) at its foot in the house's frame."""
    iron = h.mats["iron"]
    for up in (0.12, 0.88):
        line = [h.pt(*a[:2], a[2] + up), h.pt(*b[:2], b[2] + up), h.pt(*b[:2], b[2] + up + 0.05),
                h.pt(*a[:2], a[2] + up + 0.05)]  # fmt: skip
        h.m.poly(line, iron)
        h.m.poly(line[::-1], iron)
    n = max(1, round(math.dist(a, b) / 0.14))
    for k in range(n + 1):
        x, y, z = (p + (q - p) * k / n for p, q in zip(a, b, strict=True))
        thick = 0.022 if k in (0, n) else 0.009
        h.m.box(h.xy(x, y), h.u, (thick, thick), h.low + z, h.low + z + 0.92, iron)


def stair(h, x, mid, floor):
    """From the porch's floor to the door, under the roof: a landing, steps, an iron rail on each
    side."""
    n, half, land = max(1, math.ceil((h.base - floor) / 0.18) - 1), 0.95, 1.0
    rise = (h.base - floor) / (n + 1)
    for k in range(n + 1):  # the landing, then the steps before it
        at, deep = (x + land / 2, land / 2) if k == 0 else (x + land + 0.28 * k - 0.14, 0.14)
        h.m.box(h.xy(at, mid), h.u, (deep, half), h.low + floor - 0.1, h.low + h.base - rise * k,
                h.mats["floor"])  # fmt: skip
    for y in (mid - half + 0.05, mid + half - 0.05):
        rail(h, (x + 0.05, y, h.base), (x + land, y, h.base))
        rail(h, (x + land, y, h.base), (x + land + 0.28 * n, y, h.base - rise * n))


def porch(h):
    """A floor one step over the walk, two posts at each corner on a low stone kerb, a pale beam,
    and a steep roof with hips."""
    a, b, deep = PORCH
    x = h.wall_line(h.main, "e")
    out, mid = x + deep, (a + b) / 2
    ring = [h.xy(*q) for q in ((x, a), (out, a), (out, b), (x, b))]
    h.fronts.append(ring)
    floor = h.ground(*h.xy(out + 0.2, mid)) - h.low + 0.16
    foot = min(h.ground(*q) for q in ring) - 0.3
    h.m.prism(ring, foot, h.low + floor, h.mats["floor"])
    kerb = floor + KERB
    for r in ((x, out, a, a + 0.32), (x, out, b - 0.32, b),
              (out - 0.32, out, a + 0.32, a + 1.2),
              (out - 0.32, out, b - 1.2, b - 0.32)):  # fmt: skip
        h.m.prism([h.xy(*q) for q in ((r[0], r[2]), (r[1], r[2]), (r[1], r[3]), (r[0], r[3]))],
                  foot, h.low + kerb, h.mats["base"])  # fmt: skip
    head, high = h.base + 2.3, h.base + 2.65
    for r in ((out - 0.3, out, a, b), (x, out, a, a + 0.3), (x, out, b - 0.3, b)):
        box = [h.xy(*q) for q in ((r[0], r[2]), (r[1], r[2]), (r[1], r[3]), (r[0], r[3]))]
        h.m.prism(box, h.low + head, h.low + high, PALE, bottom=True)
    e, up = 0.35, h.main.low - 0.55  # the roof meets the wall under the second-floor eaves
    p, q, r, s = (x, a - e, high), (out + e, a - e, high), (out + e, b + e, high), (x, b + e, high)
    c, d = (x, a + 1.55, up), (x, b - 1.55, up)
    for f in ([q, r, d, c], [p, q, c], [r, s, d]):
        h.m.poly([h.pt(*k) for k in f], TILE)
    for k, j in ((p, q), (q, r), (r, s)):
        h.face([(*k[:2], high - 0.16), (*j[:2], high - 0.16), j, k], "trim")
    h.m.poly([h.pt(k[0], k[1], high - 0.16) for k in (s, r, q, p)], PALE)
    with h.m.inferred():
        for y in (a + 0.16, a + 1.04, b - 1.04, b - 0.16):
            h.m.box(h.xy(out - 0.16, y), h.u, (0.12, 0.12), h.low + kerb, h.low + head, PALE)
        for y in (a + 0.16, b - 0.16):
            h.m.box(h.xy(x + 0.12, y), h.u, (0.1, 0.12), h.low + kerb, h.low + head, PALE)
            rail(h, (x + 0.25, y, kerb), (out - 0.3, y, kerb))
        stair(h, x, mid, floor)
        for y in (a + 1.04, b - 1.04):
            lantern(h, h.xy(out + 0.08, y), h.low + head - 0.75)


def chimney(h):
    """The tall stone chimney on the north-east slope, just behind the corner."""
    x, y, top, long, wide = CHIMNEY
    foot = h.low + h.main.z(x, y) - 0.9
    h.m.box(h.xy(x, y), h.u, (long, wide), foot, h.low + top, h.mats["wall"])
    h.m.box(h.xy(x, y), h.u, (long - 0.25, wide - 0.25), h.low + top, h.low + top + 0.02, FLUE)


def flat_roof(h, x0, x1, y0, y1, z, deep=0.5):
    """A flat roof with a broad dark edge, pale from below; z its underside over h.low."""
    ring = [h.xy(*q) for q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    h.m.prism(ring, h.low + z, h.low + z + 0.12, PALE, bottom=True)
    h.m.prism(ring, h.low + z + 0.12, h.low + z + deep, EDGE)


def post(h, x, y, half, top):
    c = h.xy(x, y)
    h.m.box(c, h.u, half, h.ground(*c) - 0.2, h.low + top, PALE)


def car_park_door(h):
    """A glazed double door and a side light, level with the walk, under a flat roof."""
    x0, x1, y = 21.8, 26.1, h.wall_line(h.main, "s")
    g = h.ground(*h.xy((x0 + x1) / 2, y - 0.9)) - h.low
    flat_roof(h, x0 - 0.25, x1 + 0.25, y - 2.0, y, g + 2.65, 0.45)
    for x in (x0, x1):
        post(h, x, y - 1.75, (0.13, 0.13), g + 2.65)
    h.m.prism([h.xy(*q) for q in ((x0 - 0.2, y - 2.0), (x1 + 0.2, y - 2.0), (x1 + 0.2, y),
                                  (x0 - 0.2, y))], h.low + g - 0.3, h.low + g + 0.07,
              h.mats["floor"])  # fmt: skip
    w, z = Wall(h.m, h.xy(x0, y), h.xy(x1, y), h.mats | {"pale": PALE, "blue": BLUE}), h.low + g
    w.slab(0.1, 2.85, z, z + 2.6, 0.06, "pale", back=0.0)
    for a, b in ((0.22, 0.98), (1.08, 1.84), (2.0, 2.72)):
        w.flat(a + 0.1, b - 0.1, z + 0.35, z + 2.05, "glass", 0.08)
        w.flat(a, b, z + 2.18, z + 2.5, "glass", 0.08)
    w.flat(2.2, 2.52, z + 1.3, z + 1.62, "blue", 0.09)


def side_porch(h):
    """The small porch on Darwin Place: a hipped dark metal roof on one post, a door behind it."""
    x0, x1, y0, y1 = 6.1, 9.5, 11.1, 13.2
    g = h.ground(*h.xy((x0 + x1) / 2, y1)) - h.low
    z = g + 2.6
    post(h, x0 + 0.2, y1 - 0.2, (0.13, 0.13), z)
    post(h, x1 - 0.2, y1 - 0.2, (0.13, 0.13), z)
    h.m.prism([h.xy(*q) for q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], h.low + g - 0.3,
              h.low + g + 0.1, h.mats["floor"])  # fmt: skip
    ring = [(x0 - 0.2, y0), (x1 + 0.2, y0), (x1 + 0.2, y1 + 0.2), (x0 - 0.2, y1 + 0.2)]
    h.m.prism([h.xy(*q) for q in ring], h.low + z, h.low + z + 0.2, PALE, bottom=True)
    a, b, c, d = ((*q, z + 0.2) for q in ring)
    e, f = (x0 + 1.2, y0, z + 1.35), (x1 - 1.2, y0, z + 1.35)
    for face in ([b, c, f], [c, d, e, f], [d, a, e]):
        h.m.poly([h.pt(*q) for q in face], EDGE)
    w = Wall(h.m, h.xy(x1, y0), h.xy(x0, y0), h.mats | {"pale": PALE})
    with h.m.inferred():
        w.slab(1.1, 2.3, h.low + g, h.low + g + 2.35, 0.05, "pale", back=0.0)
        w.flat(1.25, 2.15, h.low + g + 0.3, h.low + g + 2.15, "glass", 0.07)


def drive_lane(h):
    """The flat roof over the bank machine's lane behind the house, and what hangs on the wall."""
    x0, y0, y1 = -4.3, 0.3, 6.7
    g = h.ground(*h.xy(x0 / 2, 3.5)) - h.low
    flat_roof(h, x0, 0.0, y0, y1, g + 3.0, 0.55)
    for y in (y0 + 0.4, y0 + 1.1, y1 - 0.4):
        post(h, x0 + 0.5, y, (0.3, 0.18), g + 3.0)
    w = Wall(h.m, h.xy(0, 7.0), h.xy(0, 0), h.mats | {"steel": looks.paint("#7d8184", "metal")})
    with h.m.inferred():
        w.slab(4.3, 5.2, h.low + g + 0.7, h.low + g + 2.0, 0.12, "steel")
        w.flat(4.42, 5.08, h.low + g + 1.3, h.low + g + 1.85, "glass", 0.13)
        w.slab(5.7, 6.1, h.low + g + 1.0, h.low + g + 1.45, 0.08, "steel")
    for x, y, half in ((8.8, 0.0, (0.75, 0.18)), (0.9, 0.0, (0.9, 0.18))):  # plinths of old stone
        c = h.xy(x, y)
        z = h.ground(*h.xy(x, y - 0.4))
        h.m.box(c, h.u, half, z - 0.3, z + 0.8, h.mats["wall"])
        h.m.box(c, h.u, (half[0] + 0.04, half[1] + 0.04), z + 0.8, z + 0.92, PALE)


def signs(h):
    """The bank's name in white on blue: a board at the corner and a panel beside the door."""
    c = h.xy(24.6, 14.0)
    z = h.ground(*c)
    for k in (-0.55, 0.55):
        q = c[0] + h.v[0] * k, c[1] + h.v[1] * k
        h.m.box(q, h.u, (0.04, 0.04), z - 0.2, z + 1.9, h.mats["iron"])
    h.m.box(c, h.v, (0.62, 0.05), z + 0.95, z + 1.85, BLUE, bottom=True)
    for way in (1, -1):
        ends = [(c[0] + h.v[0] * k * way + h.u[0] * 0.06 * way,
                 c[1] + h.v[1] * k * way + h.u[1] * 0.06 * way) for k in (-0.62, 0.62)]  # fmt: skip
        w = Wall(h.m, *ends, {"white": WHITE})
        write(w, "Fulton", 0.22, w.len / 2, z + 1.45, "white", 0.01, face="DejaVu Serif")
        write(w, "Bank", 0.22, w.len / 2, z + 1.1, "white", 0.01, face="DejaVu Serif")
    x = h.wall_line(h.main, "e")
    w = Wall(h.m, h.xy(x, PORCH[0]), h.xy(x, PORCH[1]), {"white": WHITE, "blue": BLUE})
    z = h.low + h.base
    w.slab(0.55, 1.2, z + 0.75, z + 2.0, 0.06, "blue")
    write(w, "Fulton", 0.13, 0.875, z + 1.42, "white", 0.07, face="DejaVu Serif")
    write(w, "Bank", 0.13, 0.875, z + 1.2, "white", 0.07, face="DejaVu Serif")


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    known = looks.table(Path(__file__).parents[1])[ID]
    says = {k: v for k, v in b["says"].items() if k != "towers"}  # tower() draws it
    mats = {k: blocks(v) for k, v in looks.home_mats(b, known).items()}
    h = houses.House(m, b | {"says": says, "chimneys": []}, mats, p.z)
    guess, walls = {blocks(q) for q in looks.guessed(b, known)} | {STONE, PALE}, h.walls

    def low(q, *more):  # the boxes behind it are plastered
        with h.painted({"colors": {"wall": PLASTER, "base": PLASTER}} if q.kind == "flat" else {}):
            walls(q, *more)

    h.walls = low
    h.sill_steps = lambda _: None  # stair() draws them
    wall = h.wall

    def side(part, s, *more):  # which openings no source shows
        some = h.name_of(s) in UNSEEN
        with m.inferred(lambda mat: some and mat[1].startswith(OPENINGS)):
            wall(part, s, *more)

    h.wall = side
    with m.inferred(guess.__contains__):
        h.build(2)
        for q in known["towers"]:
            tower(h, q)
        lintels(h)
        porch(h)
        chimney(h)
        car_park_door(h)
        side_porch(h)
        drive_lane(h)
        signs(h)
    if h.doorway:
        p.homes.append((ID, *h.doorway))
    p.fronts += h.fronts
