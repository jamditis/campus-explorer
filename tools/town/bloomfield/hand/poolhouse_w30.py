"""The community pool's three shingled houses of 2015 round a raised deck under a cloth roof. After
the architects' two elevations and two photographs in a local paper; the place of each roof is
the 2020 aerial's and the scan's. The red-brown shingles, the pale edge boards and the row of
small dark windows under the eastern eaves are as seen in the street, view of 2024. The plan
holds all of it in one outline. UNVERIFIED: the sides that neither the drawings nor the
photographs show; the ramp stands as the architects drew it and ends where it meets the plan's
ground: neither a photograph nor the aerial shows it built."""

import build as kit
import houses
import looks
from facade import Wall
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

ID = "s-377_43"
DECK, RAIL = 1.0, 0.95
RAMP, FALL = (1.2, 2.8), 0.08  # from where to where it is wide, its slope
COURSE = 3.52  # the pointed shingles under the gables, over the ground
OLIVE, CEDAR = "#5c5a4f", "#8a5a48"
SAME = {"front": "n", "wall": ["shingles", CEDAR], "trim": "#d9d9d3", "casing": OLIVE,
        "frame": OLIVE, "door": OLIVE, "roof": "#5b6164",
        "base": ["stucco", "#2b2a26"], "base_high": DECK, "eaves": "rafters",
        "chimneys": [], "dormers": [], "porches": [{"kind": "none"}],
        "panes": [3, 1, 3, 1]}  # fmt: skip
THREE = {"w": 1.2, "h": 1.32, "sill": 0.92}
HIGH = {"w": 0.95, "h": 0.5, "sill": 1.72}  # the dark band under the eaves, view of 2024
OFFICE = SAME | {
    "parts": [[2.5, 14.5, 12.5, 18.0, "ridge_x", 3.46, 0.42]],
    "unverified": ["door"],
    "windows": {
        "front": {"1": [[0.2, "picture", THREE], [0.5, "picture", THREE], [0.8, "picture", THREE]],
                  "attic": []},
        "left": {"1": [*([k, "small", HIGH] for k in (0.12, 0.29, 0.46, 0.63, 0.8)),
                       [0.935, "picture", {"w": 1.05, "h": 1.32, "sill": 0.92}]]},
        "right": {"1": [[0.5, "door", {"light": 0.4}]]},
        "back": {"1": [], "attic": []},
    },
}  # fmt: skip
WEST = SAME | {
    "parts": [[2.5, 14.5, 0.4, 5.5, "ridge_x", 3.46, 0.42]],
    "unverified": ["door"],
    "windows": {
        "front": {"1": [], "attic": []},
        "left": {"1": [[0.3, "door"], [0.7, "door"]]},
        "right": {"1": [[0.2, "small"], [0.5, "small"], [0.8, "small"]]},
        "back": {"1": [], "attic": []},
    },
}  # fmt: skip
SOUTH = SAME | {
    "parts": [[11.8, 19.4, 6.0, 11.5, "ridge_x", 3.46, 0.42]],
    "windows": {
        "front": {"1": [[0.5, "double", {"w": 2.4, "h": 2.05}]], "attic": []},
        "left": {"1": [[0.8, "small", {"w": 0.8, "h": 0.5, "sill": 1.6}]]},
        "right": {"1": []},
        "back": {"1": [], "attic": []},
    },
}
MATS = {
    "olive": looks.paint(OLIVE, "wood"),
    "boards": looks.paint("#8d6a5c", "wood"),
    "cloth": looks.paint("#eceadf", "plaster"),
    "under": looks.paint("#d9bd8c", "plaster"),
    "iron": looks.paint("#1d1f20", "metal"),
    "stucco": looks.paint("#b8a48f", "plaster"),
    "dark": looks.paint("#2b2a26", "plaster"),
    "course": looks.paint("#9b6853", "wood"),
}


def frame(b):
    a, u = b["at"], b["turn"]
    return lambda x, y: (a[0] + u[0] * x - u[1] * y, a[1] + u[1] * x + u[0] * y)


def footprint():
    b = {"at": (-387.93, 50.11), "turn": (0.19325, -0.98115)}
    xy = frame(b)
    boxes = [q["parts"][0][:4] for q in (OFFICE, WEST, SOUTH)] + [[0.0, 11.9, 5.4, 12.6]]
    rows = [Polygon([xy(x0, y0), xy(x1, y0), xy(x1, y1), xy(x0, y1)]).buffer(-0.35)
            for x0, x1, y0, y1 in boxes]  # fmt: skip
    return unary_union(rows)


def rail(m, xy, p, q, drop=0.0):
    """A board rail from p to q, both its sides; `drop`: how far it comes down to q."""
    w = Wall(m, xy(*p), xy(*q), MATS)
    n = max(2, round(w.len / 0.16))
    fall = lambda s: drop * s / w.len  # noqa: E731
    for o in (0.03, -0.03):
        for k in range(n + 1):
            s = min(w.len * k / n, w.len - 0.05)
            r = [w.at(s, w.z - fall(s), o), w.at(s + 0.07, w.z - fall(s), o),
                 w.at(s + 0.07, w.z + RAIL - fall(s), o),
                 w.at(s, w.z + RAIL - fall(s), o)]  # fmt: skip
            m.poly(r if o > 0 else r[::-1], MATS["olive"])
    for lo, hi in ((RAIL, RAIL + 0.12), (0.06, 0.16)):
        a, b = [(w.at(0, w.z + z, o), w.at(w.len, w.z + z - drop, o))
                for z, o in ((lo, 0.06), (hi, 0.06))]  # fmt: skip
        c, d = [(w.at(0, w.z + z, o), w.at(w.len, w.z + z - drop, o))
                for z, o in ((hi, -0.06), (lo, -0.06))]  # fmt: skip
        for (e, f), (g, h) in ((a, b), (b, c), (c, d), (d, a)):
            m.poly([e, f, h, g], MATS["olive"])


class Wall(Wall):  # its deck's height goes with it
    z = 0.0


def terrace(m, b, ground):
    """The deck, its steps to the pool, the rails and the cloth roof on black posts."""
    xy, z = frame(b), b["low"] + DECK
    Wall.z = z
    ring = lambda x0, x1, y0, y1: [xy(x0, y0), xy(x1, y0), xy(x1, y1), xy(x0, y1)]  # noqa: E731
    m.prism(ring(0.0, 12.1, 5.45, 12.55), z - 1.4, z - 0.06, MATS["olive"], top=False)
    m.prism(ring(-0.04, 12.1, 5.45, 12.55), z - 0.06, z, MATS["boards"])
    foot = ground(*xy(-1.6, 9))
    n = max(2, round((z - foot) / 0.17))
    for k in range(1, n):
        top = z - (z - foot) * k / n
        m.prism(ring(-0.3 * k, -0.3 * (k - 1), 5.9, 12.1), foot - 0.2, top, MATS["boards"])
    run = 0.3 * (n - 1)
    for y in (5.7, 12.3):
        rail(m, xy, (0, y), (-run, y), z - foot)
    rail(m, xy, (2.6, 12.45), (0, 12.45))
    rail(m, xy, (RAMP[0], 5.55), (0, 5.55))  # the ramp goes off beside it
    top, peak = b["low"] + 3.75, b["low"] + 5.25
    x0, x1, y0, y1, ym = 0.0, 10.3, 5.6, 12.4, 9.0
    for x in (0.12, 3.4, 6.7, 10.0):
        for y in (y0 + 0.1, y1 - 0.1):
            m.box(xy(x, y), b["turn"], (0.045, 0.045), z, top, MATS["iron"])
    at = lambda x, y, h: (*xy(x, y), h)  # noqa: E731
    for y, way in ((y0, 1), (y1, -1)):
        slope = [at(x0, y, top), at(x1, y, top), at(x1, ym, peak), at(x0, ym, peak)][::way]
        m.poly(slope, MATS["cloth"])
        m.poly([(a, c, h - 0.03) for a, c, h in slope[::-1]], MATS["under"])
        flap = [at(x0, y, top - 0.28), at(x1, y, top - 0.28), at(x1, y, top), at(x0, y, top)]
        m.poly(flap, MATS["cloth"])
        m.poly(flap[::-1], MATS["cloth"])
    for x in (x0, x1):
        end = [at(x, y0, top - 0.28), at(x, y1, top - 0.28), at(x, y1, top), at(x, ym, peak),
               at(x, y0, top)]  # fmt: skip
        m.poly(end, MATS["cloth"])
        m.poly(end[::-1], MATS["cloth"])


def ramp(m, b, ground):
    """The ramp before the right-hand house, from the deck down to where the ground meets it: its
    floor, the rail and the skirt of boards on the side to the pool."""
    xy, z, (x0, x1), y0 = frame(b), b["low"] + DECK, RAMP, 5.45
    y = y0
    while z - FALL * (y0 - y) > ground(*xy(x0, y)) + 0.04 and y0 - y < 9:
        y -= 0.1
    drop = FALL * (y0 - y)
    m.poly([(*xy(x0, y), z - drop), (*xy(x1, y), z - drop), (*xy(x1, y0), z), (*xy(x0, y0), z)],
           MATS["boards"])  # fmt: skip
    rail(m, xy, (x0, y0), (x0, y), drop)
    w = Wall(m, xy(x0, y0), xy(x0, y), MATS)
    line = lambda s, h: z - drop * s / w.len + h  # noqa: E731
    foot = lambda s: ground(*w.at(s, 0)[:2]) - 0.15  # noqa: E731

    def strip(s0, s1, low, high, mat, out):
        m.poly([w.at(s0, low(s0), out), w.at(s1, low(s1), out), w.at(s1, high(s1), out),
                w.at(s0, high(s0), out)], MATS[mat])  # fmt: skip

    top = lambda s: max(line(s, 0.0), foot(s))  # noqa: E731
    under = lambda s: max(line(s, -0.2), foot(s))  # noqa: E731
    n = 3
    for k in range(n):
        s0, s1 = w.len * k / n, w.len * (k + 1) / n
        strip(s0, s1, foot, top, "dark", 0.0)
        strip(s0, s1, under, top, "olive", 0.03)
        strip(s0, s0 + 0.14, foot, top, "olive", 0.03)
        for j in range(1, int((s1 - s0 - 0.14) / 0.16) + 1):
            strip(s0 + j * 0.16, s0 + j * 0.16 + 0.1, foot, under, "olive", 0.02)


def lattice(w, s0, s1, z0, z1):
    """A panel of crossed laths in a frame."""
    if s1 - s0 < 0.3 or z1 - z0 < 0.25:
        return
    for a, b, c, d in ((s0, s1, z1 - 0.1, z1), (s0, s1, z0, z0 + 0.08), (s0, s0 + 0.1, z0, z1),
                       (s1 - 0.1, s1, z0, z1)):  # fmt: skip
        w.flat(a, b, c, d, "olive", 0.03)
    wide, high, half = s1 - s0, z1 - z0, 0.028
    for k in range(1, int((wide + high) / 0.17) + 1):
        c = k * 0.17
        a, b = max(0.0, c - high), min(wide, c)  # along one lath: s from a to b, z from c - s
        if b - a < 0.08:
            continue
        for way, out in ((1, 0.015), (-1, 0.02)):
            ends = [(a if way > 0 else wide - a, c - a), (b if way > 0 else wide - b, c - b)]
            ends.sort()
            (p, h), (q, i) = ends
            w.m.poly([w.at(s0 + p, z0 + h - half, out), w.at(s0 + q, z0 + i - half, out),
                      w.at(s0 + q, z0 + i + half, out), w.at(s0 + p, z0 + h + half, out)],
                     w.mats["olive"])  # fmt: skip


def dressed(home, ground, feet):
    """The course of pointed shingles round a house under its eaves; on the sides `feet` {side: how
    many bays between posts} the stucco posts and the lattice under the floor."""
    for s in "senw":
        a, b = home.main.side(s)
        w, z = Wall(home.m, home.xy(*a), home.xy(*b), MATS), home.low + COURSE
        w.flat(0, w.len, z, z + 0.1, "course", 0.05)
        w.flat(0, w.len, z - 0.12, z, "dark", 0.046)  # their shadow on the wall
        n = round(w.len / 0.2)
        for k in range(n):
            s0, s1 = w.len * k / n, w.len * (k + 1) / n
            w.m.poly([w.at((s0 + s1) / 2, z - 0.1, 0.05), w.at(s1, z, 0.05), w.at(s0, z, 0.05)],
                     MATS["course"])  # fmt: skip
        if s not in feet:
            continue
        bays, post, floor = feet[s], 0.42, home.low + DECK
        for k in range(bays + 1):
            c = post / 2 + (w.len - post) * k / bays
            foot = ground(*w.at(c, 0)[:2]) - 0.3
            w.slab(c - post / 2, c + post / 2, foot, floor, 0.03, "stucco")
        for k in range(bays):
            s0 = post + (w.len - post) * k / bays
            s1 = s0 + (w.len - post) / bays - post
            m_ = max(1, round((s1 - s0) / 1.7))
            for j in range(m_):
                c, d = (s0 + (s1 - s0) * (j + i) / m_ for i in (0, 1))
                low = max(ground(*w.at(t, 0)[:2]) for t in (c, d)) + 0.02
                lattice(w, c, d, low, floor)


def band(home):
    """The three windows in one broad frame of boards, and the bars of their nine panes."""
    a, b = home.main.side("w")[::-1] if home.head == "w" else home.main.side(home.head)
    w = Wall(home.m, home.xy(*b), home.xy(*a), home.mats)
    if w.n[1] < 0:
        w = Wall(home.m, home.xy(*a), home.xy(*b), home.mats)
    w.mats = w.mats | MATS
    z0 = home.low + DECK + THREE["sill"]
    z1, mids, half = z0 + THREE["h"], [w.len * k for k in (0.2, 0.5, 0.8)], THREE["w"] / 2
    w.slab(0, w.len, z0 - 0.17, z0 - 0.02, 0.07, "olive")
    w.flat(0, w.len, z1 + 0.02, z1 + 0.2, "olive", 0.045)
    edges = [0, *(m + s * half for m in mids for s in (-1, 1)), w.len]
    for c, d in zip(edges[::2], edges[1::2], strict=True):
        w.flat(c, d, z0 - 0.02, z1 + 0.02, "olive", 0.045)
    for s in mids:
        for k in (1, 2):
            c, z = s - half + THREE["w"] * k / 3, z0 + THREE["h"] * k / 3
            w.flat(c - 0.018, c + 0.018, z0, z1, "olive", 0.02)
            w.flat(s - half, s + half, z - 0.018, z + 0.018, "olive", 0.02)


def build(m, p):
    b, road = next(q for q in p.d["buildings"] if q["id"] == ID), p.shape("road")
    terrace(m, b, p.z)
    ramp(m, b, p.z)
    bare = {k: v for k, v in b.items() if k not in ("says", "usual", "given", "dormers",
                                                   "chimneys")}  # fmt: skip
    for look in (OFFICE, WEST, SOUTH):
        look = {"src": ["architects' drawings"]} | look
        row = looks.shaped(bare, look, 2015)
        home = houses.House(m, row, looks.home_mats(row, look), p.z,
                            lambda x, y: road.distance(Point(x, y)))  # fmt: skip
        with m.inferred(looks.guessed(row, look).__contains__):
            home.build(p.own.detail(kit.Polygon(b["body"][0][0])))
        dressed(home, p.z, {tuple(OFFICE["parts"][0]): {"w": 1, "n": 3},
                            tuple(WEST["parts"][0]): {"w": 1, "s": 3}}.get(
                                tuple(look["parts"][0]), {}))  # fmt: skip
        if look["parts"] == OFFICE["parts"]:
            band(home)
