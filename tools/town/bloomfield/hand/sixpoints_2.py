"""Four buildings by the Six Points whose bodies the plan's outlines do not tell: the apartment
block round its parking deck (courts over a ground floor that fills the lot, read from the 2020
aerial), the old theatre (front, hall and stage house) a shop house with a low side piece, and the
corner house whose notched back must stay plain. Their
looks stand in looks/-1_-3.json; here are only the bodies. UNVERIFIED: how deep the courts lie, and
all that the looks do not know."""

import math
from pathlib import Path

import build as kit
import fronts
import looks
import porches
import shapely
from facade import Wall
from shapely.geometry import Polygon

BLOCK, THEATRE, SHOPS = "585960930", "786603421", "786603411"
CORNER = "1238417684"
IDS = (BLOCK, THEATRE, SHOPS, CORNER)
GROUND = 42.1  # the roof of the block's ground floor
THEATRE_FRONT = (5.97, -430.23), (-1.12, -417.16)  # from its left end
COURTS = [  # in the plan's metres
    [(-185, -345), (-170.3, -335), (-170.3, -352.4), (-164, -358.5), (-185, -362)],
    [(-147.6, -335), (-135.9, -335), (-135.9, -353.5), (-139, -355.8), (-147.6, -353)],
    [(-102.9, -350), (-102.1, -376.4), (-78.6, -367.3), (-76, -345)],
    [(-96.7, -393.1), (-79.0, -390.0), (-70, -386), (-80, -410), (-86.6, -407.9)],
    [(-121.1, -437.9), (-117.1, -437.1), (-108.0, -439.0), (-116, -450)],
    [(-153.6, -449.3), (-139.3, -450.0), (-137.1, -461.4), (-126, -466), (-138, -482),
     (-147.9, -475), (-149.3, -465.7)],
]  # fmt: skip


def bodies(b):
    """[(ring, top, over what: None is the ground)]"""
    rows = {round(t, 2): r for r, t in b["body"]}
    if b["id"] == BLOCK:
        whole, top = Polygon(b["body"][0][0]).buffer(0), b["body"][0][1]
        for c in COURTS:
            whole = whole.difference(Polygon(c))
        return [(b["body"][0][0], GROUND, None), (list(whole.exterior.coords)[:-1], top, GROUND)]
    if b["id"] == CORNER:
        return [(b["body"][0][0], b["body"][0][1], None)]
    if b["id"] == THEATRE:
        return [(rows[45.2], 45.2, None), (rows[47.69], 47.69, 45.2), (rows[50.07], 50.07, 45.2)]
    return [(rows[40.75], 40.75, None), (rows[48.61], 48.61, 40.75)]


def plain_notches(body):
    """The short walls in the notches of the back that look the same way as the end wall at the
    crossing count as back: no shop, bands or cornice on them."""
    end = max((w for w in body.walls if w[2] == "left"), key=lambda w: w[4] - w[3])
    body.walls = [w if w[2] != "left" or w is end else (*w[:2], "back", *w[3:]) for w in body.walls]
    body.extent["left"] = end[3:5]


SHADE = looks.paint("#8b9092", "metal")
PANEL = 9.0  # metres of front in one kind of wall
PANELS = [["brick", "#bf7d55"], ["siding", "#cfd1cc"], ["siding", "#ddd2b6"], ["brick", "#bf7d55"],
          ["siding", "#8496a3"], ["siding", "#ddd2b6"]]  # fmt: skip


def panelled(m, body, known):
    """The upper floors of the block in changing panels, as seen in the street in October 2026
    (UNVERIFIED: which panel stands where). Returns how a wall is cut into them; the dark glass
    over the gate keeps a piece of its own."""
    draw, glass = body.piece, known["bays"][0]
    lo, hi = body.extent["front"]
    mid, half = lo + (hi - lo) * glass["at"], glass["wide"] / 2 + 0.3
    ax, ay = body.along("front")

    def piece(w, wall, s0, *rest):
        k = int((wall[3] + s0 + w.len / 2) // PANEL)
        body.look = known | {"walls": known["walls"] | {"2+": PANELS[k % len(PANELS)]},
                             "bays": [], "pilasters": []}  # fmt: skip
        draw(w, wall, s0, *rest)
        t = wall[3] + s0
        if wall[2] == "front" and abs(t + w.len / 2 - mid) < 0.5 and w.len < 2 * half + 0.1:
            dark = looks.paint("#2b3033")
            v = Wall(
                m,
                w.at(0, 0)[:2],
                w.at(w.len, 0)[:2],
                w.mats | {"trim": dark, "wall": dark, "frame": dark, "sill": dark, "shade": SHADE},
            )
            z0, z1 = (body.low + z for z in (body.levels(body.top - 0.6)[k] for k in (1, 3)))
            porches.bay_window(v, w.len / 2, z0, z1 - 0.1, glass, body.look, 2, 2, None)
            for j in range(6):  # the slats of the sun shade
                o = 0.35 + 0.2 * j
                v.slab(0, v.len, z1 - 0.05, z1 + 0.05, o + 0.1, "shade", back=o)
            for q in (0.0, v.len / 2, v.len - 0.1):
                v.slab(q, q + 0.1, z1 - 0.16, z1 - 0.05, 1.45, "shade")

    def cut(a, b, against):
        for s, e, party in kit.pieces(a, b, against):
            d = math.dist(s, e)
            u = ((e[0] - s[0]) / d, (e[1] - s[1]) / d) if d else (0, 0)
            t = s[0] * ax + s[1] * ay
            cuts = {0.0, d}
            if u[0] * ax + u[1] * ay > 0.9 and t < mid - half and t + d > mid + half:
                cuts |= {mid - half - t, mid + half - t}
            ends = sorted(cuts)
            for c0, c1 in zip(ends, ends[1:], strict=False):
                n = 1 if abs(c1 - c0 - 2 * half) < 0.01 else max(1, round((c1 - c0) / PANEL))
                for i in range(n):
                    q = [c0 + (c1 - c0) * j / n for j in (i, i + 1)]
                    yield (*((s[0] + u[0] * v, s[1] + u[1] * v) for v in q), party)

    body.piece = piece
    return cut


def theatre_front(m, b, mats):
    """The closed theatre's front as seen in the street in October 2026: a panel of patterned
    brick in glazed white tile, a narrow one on each side, and the bare steel of the marquee.
    UNVERIFIED: the sizes."""
    dark, tile = looks.material("brick", "#5d4538"), looks.paint("#e3e0d4")
    more = {"dark": dark, "tile": tile, "light": looks.material("brick", "#c2a27c"),
            "rust": looks.paint("#7a4a30", "metal")}  # fmt: skip
    (ax, ay), (bx, by) = THEATRE_FRONT
    w = Wall(m, (ax, ay), (bx, by), mats | more)
    n, z = w.len, b["low"]
    for mid, wide, fill in ((0.14, 1.5, "dark"), (0.5, 5.0, "light"), (0.86, 1.5, "dark")):
        s0, s1, z0, z1 = n * mid - wide / 2, n * mid + wide / 2, z + 5.0, z + 9.9
        w.flat(s0 - 0.25, s1 + 0.25, z0 - 0.25, z1 + 0.25, "tile", 0.03)
        w.flat(s0, s1, z0, z1, fill, 0.05)
        if fill == "light":
            for k in range(5):  # lozenges of dark brick, the window in the middle one's place
                for j in range(5):
                    s, h = s0 + (k + 0.5) * wide / 5, z0 + (j + 0.5) * (z1 - z0) / 5
                    if (k + j) % 2 == 0 and (k, j) != (2, 2):
                        pts = ((s - 0.4, h), (s, h - 0.4), (s + 0.4, h), (s, h + 0.4))
                        m.poly([w.at(*q, 0.065) for q in pts], w.mats["dark"])
            s, h = (s0 + s1) / 2, (z0 + z1) / 2
            w.flat(s - 0.5, s + 0.5, h - 0.65, h + 0.65, "tile", 0.07)
            w.flat(s - 0.4, s + 0.4, h - 0.55, h + 0.55, "glass", 0.09)
    a, e = n * 0.2, n * 0.8
    for h in (3.35, 4.15):  # the frame of the marquee: two rings, posts, cross bars
        w.slab(a, e, z + h, z + h + 0.12, 2.3, "rust", back=2.18)
        for k in range(7):
            s = a + (e - a - 0.1) * k / 6
            w.slab(s, s + 0.1, z + h, z + h + 0.12, 2.2, "rust")
    for k in range(7):
        s = a + (e - a - 0.1) * k / 6
        w.slab(s, s + 0.1, z + 3.35, z + 4.27, 2.3, "rust", back=2.2)


def build(m, p):
    table, road = looks.table(Path(__file__).parents[1]), p.shape("road")
    all_ = {b["id"]: b for b in p.d["buildings"]}
    for key in IDS:
        if key not in all_:
            continue
        b, known = all_[key], table[key]
        look, front, first = looks.of(b, known), kit.heading(b, known, road), None
        ground = Polygon(b["body"][0][0]).buffer(0)
        near = [(Polygon(q["body"][0][0]).buffer(0), q["body"][0][1])
                for k, q in all_.items() if k != key]  # fmt: skip
        near = [q for q in near if q[0].distance(ground) < 2]
        names = {"wall": "wall", "walls": "wall", "windows": "window", "trim": "trim"}
        guess = tuple(names[k] for k in looks.unsure(known, ()) if k in names)
        every = known.get("unverified") is True
        with m.inferred(lambda mat, every=every, guess=guess: every or mat[1].startswith(guess)):
            for ring, top, low in bodies(b):
                r = list(shapely.geometry.polygon.orient(Polygon(ring)).exterior.coords)
                say = known
                if low is None and key != CORNER:
                    say = known | {"cornices": [], "parapet": 0.1, "bays": []}
                if key == THEATRE:
                    say = known | {"parapet": 0.5, "windows": {}} if low is None else known
                    if top > 50:  # the stage house is bare
                        say = {
                            "unverified": True,
                            "levels": [0],
                            "cornices": [],
                            "windows": {k: [] for k in ("front", "right", "back", "left")},
                        }
                    elif low is None:
                        say = known | {"cornices": [], "parapets": [], "pilasters": []}
                whole = max(t for _, t, _ in bodies(b)) if key != THEATRE else max(top, 47.69)
                body = fronts.Block(m, r, b["low"], top, say, look["mats"], front, whole)
                if key == CORNER:
                    plain_notches(body)
                foot = lambda s, e, low=low: low if low is not None else (  # noqa: E731
                    min(p.z(*s), p.z(*e)) - 0.3)  # fmt: skip
                against = near if low is None else [q for q in near if q[1] > low]
                cut = panelled(m, body, known) if key == BLOCK and low is not None else kit.pieces
                body.build(lambda s, e, k=against, cut=cut: cut(s, e, k), foot, 1 if key == BLOCK
                           else 2, low is None)  # fmt: skip
                par = say.get("parapet", 0.6)
                kit.roof(m, r[:-1], top - par, top, look["roof"], look["mats"]["trim"])
                first = first or Polygon(ring)
        if key == THEATRE:
            theatre_front(m, b, look["mats"])
        if key == BLOCK:
            kit.units(m, Polygon(bodies(b)[1][0]), b["body"][0][1] - 0.6, key, [])
