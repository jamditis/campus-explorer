"""The brownstone bank with a broad octagonal corner in Glen Ridge: the high splayed lintels over
its first-floor windows, the belt course under the second-floor windows of the corner, the porch
with its steep hipped roof and the stair inside it, the tall stone chimney and the roof that runs
over the corner in one, from a photograph of 1978-79 and the aerial of 2020 (which shows the
chimney's top and its shadow on the side road). The house itself is the one of its look
(looks/-4_2.json). UNVERIFIED: the sizes and the colours of these stones, the posts and the steps of
the porch, the windows of the south-west side and the one beside the door."""

import math
from pathlib import Path

import houses
import looks
import porches
import sides
from facade import Wall
from forms import turned

ID = "1427130138"
STONE = looks.paint("#68564d")
PALE = looks.paint("#e4dfd2")
TILE = ("shingle", "roof_7d5d50", "#7d5d50")  # reddish on the aerial, unlike the slate
BRICK = ["brick", "#8a5241"]
HIGH = 0.82  # the lintels
PORCH = (1.6, 6.4, 2.7)  # from, to along the front, and how deep
FLUE = looks.paint("#2c2927")
KERB = 0.35  # the low stone wall under its posts
CHIMNEY = (21.7, 8.9, 12.0, 0.6, 0.55)  # its middle, its top, half its length and width
LAMP = ("glass", "window_lamp", "#d9d3bd")
UNSEEN = ("front", "left")
OPENINGS = ("trim", "window", "door", "garage")


def blocks(mat):
    """Brownstone as squared blocks in courses; the kit's own is one smooth face."""
    return ("square_block", mat[1] + "_square_block", mat[2]) if "brownstone" in mat[1] else mat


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
        w.slab(-0.04, w.len + 0.04, floor + 0.55, floor + 0.73, 0.12, "stone")
        splayed(w, w.len / 2, z + lower["sill"] + lower["h"], lower["w"] - 0.15)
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
            if kind in sides.DOORS:
                continue
            t = lo + (hi - lo) * at
            p = h.owner(s, t, 1)
            a, b = p.side(s)
            w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
            wide, tall, sill, _ = sides.size(kind, more)
            with h.m.inferred(lambda _, name=name: name in UNSEEN):
                splayed(w, t - h.line(p, s)[0], h.low + h.base + sill + tall, wide)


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


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    known = looks.table(Path(__file__).parents[1])[ID]
    says = {k: v for k, v in b["says"].items() if k != "towers"}  # tower() draws it
    mats = {k: blocks(v) for k, v in looks.home_mats(b, known).items()}
    h = houses.House(m, b | {"says": says, "chimneys": []}, mats, p.z)
    guess, walls = {blocks(q) for q in looks.guessed(b, known)} | {STONE, PALE}, h.walls

    def low(q, *more):  # the low addition behind it is of brick
        with h.painted({"colors": {"wall": BRICK, "base": BRICK}} if q.kind == "flat" else {}):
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
    if h.doorway:
        p.homes.append((ID, *h.doorway))
    p.fronts += h.fronts
