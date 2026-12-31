"""Three buildings by the Six Points whose bodies the plan's outlines do not tell: the old theatre
(front, hall and stage house), a shop house with a low side piece, and the corner house whose
notched back must stay plain. Their looks stand in looks/-1_-3.json; here are only the bodies.
UNVERIFIED: all that the looks do not know; the size of the chimney
on the shop house's right wall."""

from pathlib import Path

import build as kit
import fronts
import looks
import shapely
from facade import Wall
from shapely.geometry import Polygon

THEATRE, SHOPS = "786603421", "786603411"
CORNER = "1238417684"
THEATRE_FRONT = (5.97, -430.23), (-1.12, -417.16)  # from its left end
IDS = (THEATRE, SHOPS, CORNER)


def bodies(b):
    """[(ring, top, over what: None is the ground)]"""
    rows = {round(t, 2): r for r, t in b["body"]}
    if b["id"] == CORNER:
        return [(b["body"][0][0], b["body"][0][1], None)]
    if b["id"] == THEATRE:
        return [(rows[45.2], 45.2, None), (rows[47.69], 47.69, 45.2), (rows[50.07], 50.07, 45.2)]
    return [(rows[40.75], 40.75, None), (rows[48.61], 48.61, 40.75)]


def body_top(b):
    return max(top for _, top, _ in bodies(b))


def plain_notches(body):
    """The short walls in the notches of the back that look the same way as the end wall at the
    crossing count as back: no shop, bands or cornice on them."""
    end = max((w for w in body.walls if w[2] == "left"), key=lambda w: w[4] - w[3])
    body.walls = [w if w[2] != "left" or w is end else (*w[:2], "back", *w[3:]) for w in body.walls]
    body.extent["left"] = end[3:5]


def theatre_front(m, b, mats, ground):
    """The closed theatre's front as seen in the street in October 2026 and on photographs of 2018:
    a square panel of patterned brick in a frame of pale stone with one small window, a tall strip
    of blackened panels with thin metal ribs on each side, a plain tan wall under them, and the
    bare steel of the marquee. UNVERIFIED: the sizes."""
    dark, tile = looks.material("brick", "#8a6c4c"), looks.paint("#d9d0b4")
    more = {
        "dark": dark,
        "tile": tile,
        "light": looks.material("brick", "#a98d68"),
        "strip": looks.paint("#232426", "metal"),
        "mullion": looks.paint("#4a4d50", "metal"),
        # fmt: skip
        "door": looks.paint("#cfcfc2", "metal"),
        "rust": looks.paint("#38302d", "metal"),
        "ticket": looks.paint("#8e9092", "metal"),
        "dark_door": looks.paint("#33302e", "metal"),
    }
    (ax, ay), (bx, by) = THEATRE_FRONT
    w = Wall(m, (ax, ay), (bx, by), mats | more)
    n, z = w.len, b["low"]
    for mid, wide, fill in ((0.17, 1.9, "strip"), (0.5, 4.8, "light"), (0.83, 1.9, "strip")):
        s0, s1, z0, z1 = n * mid - wide / 2, n * mid + wide / 2, z + 5.0, z + 9.9
        if fill == "strip":  # from the plain wall nearly to the coping
            z0, z1 = z + 4.75, z + 10.9
            w.flat(s0, s1, z0, z1, fill, 0.03)
            for k in range(5):
                w.slab(s0 + (s1 - s0 - 0.08) * k / 4, s0 + (s1 - s0 - 0.08) * k / 4 + 0.08, z0, z1,
                       0.09, "mullion")  # fmt: skip
            continue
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
            w.flat(s - 0.5, s + 0.5, h - 0.95, h + 0.95, "tile", 0.07)
            w.flat(s - 0.36, s + 0.36, h - 0.8, h + 0.8, "glass", 0.09)
    w.slab(0, n, z + 4.45, z + 4.65, 0.12, "tile")
    for k in range(5):  # the boarded doors, from the pavement up
        s = n * (0.26 + 0.12 * k)
        foot = max(z, ground(*w.at(s, 0)[:2]) + 0.05)
        w.flat(s - 0.8, s + 0.8, foot, z + 3.0, "tile", 0.04)
        w.flat(s - 0.7, s - 0.02, foot, z + 2.9, "door", 0.06)
        w.flat(s + 0.02, s + 0.7, foot, z + 2.9, "door", 0.06)
    for mid, way in ((0.09, 1), (0.91, -1)):  # at each end a ticket window and a dark door
        for k, (s, wide, low, high) in enumerate(((-0.6, 0.9, 1.1, 2.4), (0.6, 0.95, 0.0, 2.3))):
            s = n * mid + s * way
            foot = max(z, ground(*w.at(s, 0)[:2]) + 0.05)
            a, e, h0, h1 = s - wide / 2, s + wide / 2, foot + low, foot + high
            w.flat(a - 0.08, e + 0.08, h0, h1 + 0.08, "tile", 0.04)
            w.flat(a, e, h0, h1, "dark_door" if k else "ticket", 0.06)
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
                    say = known if low else known | {"parapet": 0.5}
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
                # fmt: skip
                body.build(lambda s, e, k=against: kit.pieces(s, e, k), foot, 2, low is None)
                par = say.get("parapet", 0.6)
                kit.roof(m, r[:-1], top - par, top, look["roof"], look["mats"]["trim"])
                first = first or Polygon(ring)
        if key == SHOPS:  # the frame round the door to the flats
            wall = max((q for q in body.walls if q[2] == "front"), key=lambda q: q[4] - q[3])
            w = Wall(m, *wall[:2], {"green": looks.paint("#9aa646", "metal")})
            q = known["shops"][1]
            s = w.len * (q["from"] + (q["to"] - q["from"]) * q["stairs"][0])
            for a, e, h0, h1 in ((-0.56, -0.45, 0, 2.75), (0.45, 0.56, 0, 2.75),
                                 (-0.56, 0.56, 2.65, 2.75), (-0.45, 0.45, 2.1, 2.2)):  # fmt: skip
                w.slab(s + a, s + e, b["low"] + h0, b["low"] + h1, 0.05, "green", back=-0.1)
            # the chimney on the right wall, from photographs of 2018 and the scan
            side = max((q for q in body.walls if q[2] == "right"), key=lambda q: q[4] - q[3])
            w, top = Wall(m, *side[:2], {}), body_top(b)
            with m.inferred():
                for wide, z0, z1, mat in ((0.5, top - 1.0, top + 1.05, "#a88e66"),
                                          (0.56, top + 1.05, top + 1.17, "#6b5a43")):  # fmt: skip
                    s, o = 2.5, wide - 0.5
                    ring = [w.at(s + i, 0, j)[:2] for i, j in (
                            (-wide, 0.03 + o), (-wide, -0.7 - o),
                            (wide, -0.7 - o), (wide, 0.03 + o))]  # fmt: skip
                    m.prism(ring[::-1], z0, z1, looks.material("brick", mat))
        if key == THEATRE:
            with m.inferred():  # seen, not measured: every size is a guess
                theatre_front(m, b, look["mats"], p.z)
