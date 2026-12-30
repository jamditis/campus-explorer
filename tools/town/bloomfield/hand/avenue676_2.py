"""Three neighbours on Bloomfield Avenue, each the kit's as its look says it (looks/-2_-1.json)
with what a look cannot say. The low brick hall, from photographs in an application to the planning
board (June 2025): the board over the entrance, the box and the dark red frame of its shutter, the
frame of the large window, the two leaves of the red door, and the blue strip on the rear wall. The
board is left without its name. Its tall sign on a dark post in a low brick planter at the walk,
from street photographs of 2018, without its words. The house beside it: the close white balusters
of its porch, from the same photographs as the hall; its block at the avenue in cream panels with
their joints on three sides, the three wide windows of its long sides, the two window bands, the
glazing up the slope of the gable (dark: seen in the street, October 2026), the dark recessed
glazing between piers, the pale door and the sign line, from four street photographs of 2018. The
house at the corner: the bracketed cornice of the Glen Ridge nomination (1978-80, entry 308) up its
two gables, where the kit hangs no brackets (its ridge runs along the avenue: aerial of 2020).
UNVERIFIED: the strip's height, the size of the balusters and brackets, how far the tall sign
stands from the wall, the metres of the panels and of the openings between them."""

import math
from pathlib import Path

import build as kit
import houses
import looks
import sides
from facade import Wall
from shapely.geometry import Point

HALL, PORCH, CORNER = "1126027207", "1238417715", "s-233_-21"
IDS = {HALL: 1970, PORCH: 1890, CORNER: 1900}


class Panelled(houses.House):
    """A house whose block at the avenue has walls of cream panels with openings of its own."""

    def wall(self, p, s, ends, against, detail):
        if p.kind != "ridge_x":
            super().wall(p, s, ends, against, detail)
            return
        old = self.mats
        self.mats = old | {
            "wall": looks.material("stucco", "#dccfb4"), "joint": looks.paint("#a89b80"),
            "blind": looks.paint("#cdd6d2"), "sign": looks.paint("#a9615a"),
            "leaf": looks.paint("#dedbd0", "metal"), "dark": looks.paint("#343b40"),
            "green": ("grass", "hedge_4d6b3c", "#4d6b3c")}  # fmt: skip
        if against or s == "w":
            super().wall(p, s, ends, against, detail)
        else:
            self.panels(p, s, ends)
        self.mats = old

    def panels(self, p, s, ends):
        (a, b), z = ends, self.low
        w = Wall(self.m, self.xy(*a), self.xy(*b), self.mats)
        ground = [self.ground(*self.xy(*e)) for e in ends]
        foot, top, long = min(ground) - 0.3, z + p.z(*a), w.len
        step = max(ground) + 0.05
        if s == "e":  # to the avenue
            upper = [(0.4, 2.45), (2.95, 5.0)]
            lower = [(0.3, 1.25, step, z + 3.15), (1.95, 3.15, z + 0.6, z + 3.15),
                     (3.85, 4.8, step, z + 3.15)]  # fmt: skip
        else:  # from the corner at the avenue
            place = (lambda c, d: (long - d, long - c)) if s == "s" else (lambda c, d: (c, d))
            upper = sorted(place(c, d) for c, d in ((0.9, 2.7), (3.35, 5.15), (5.8, 7.6)))
            lower = sorted((*place(c, d), z + 0.5, z + 3.15) for c, d in
                           (((0.9, 2.7), (3.15, 4.7)) if s == "s" else ()))  # fmt: skip
        upper = [(c, d, z + 4.9, z + 6.3) for c, d in upper if c > 0.05 and d < long - 0.05]
        w.row(foot, z + 4.4, lower, 1, 0.45, "pane")
        w.row(z + 4.4, top, upper, 1, 0.12, "pane")
        self.joint_lines(w, foot, top, [*lower, *upper])
        for c, d, e, f in upper:
            mid = (c + d) / 2
            w.flat(c if s == "e" else mid, d, e, f, "blind", -0.11)
            for g, h in ((c, c + 0.06), (mid - 0.04, mid + 0.04), (d - 0.06, d)):
                w.flat(g, h, e, f, "trim", -0.09)
            for g, h in ((e, e + 0.06), (f - 0.06, f)):
                w.flat(c, d, g, h, "trim", -0.09)
        if s == "s":
            w.slab(long - 3.3, long - 0.9, foot, z + 0.65, 1.0, "green", back=0.35)
        if s != "e":
            return
        c, d, e, f = lower[2]
        w.flat(c, d, e, e + 2.15, "leaf", -0.4)
        w.flat(c + 0.2, d - 0.2, e + 0.9, e + 1.95, "glass", -0.39)
        w.slab(0.4, long - 0.5, z + 3.7, z + 3.95, 0.04, "sign")
        mid = long / 2
        peak = p.z(*p.ridge(a, b))
        w.m.poly([w.at(0, top), w.at(long, top), w.at(mid, z + peak)], self.mats["wall"])
        for way in (-1, 1):  # two lights that fall from the middle post with the roof
            for grow, mat, out in ((0.08, "trim", 0.02), (0.0, "dark", 0.035)):
                x0, x1, low = 0.12 - grow, 1.2 + grow, top + 0.15 - grow
                line = [(x0 + (x1 - x0) * math.sin(math.pi / 2 * k / 6),
                         low + 0.3 + (1.2 + 2 * grow) * math.cos(math.pi / 2 * k / 6))
                        for k in range(7)]  # fmt: skip
                line = [(x0, low), (x1, low), *line[::-1]][::way]
                w.m.poly([w.at(mid + way * x, h, out) for x, h in line], self.mats[mat])

    def joint_lines(self, w, foot, top, holes):
        """The joints of the panels, on the wall between its openings."""
        n = max(2, round(w.len / 1.3))
        lines = [(0.0, w.len, h - 0.012, h + 0.012) for h in
                 (self.low + 0.75 * k for k in range(1, 20)) if foot < h < top - 0.2]  # fmt: skip
        lines += [(w.len * k / n - 0.012, w.len * k / n + 0.012, foot, top) for k in range(1, n)]
        for a, b, c, d in lines:
            flat = b - a > d - c
            cuts = [(q[0], q[1]) if flat else (q[2], q[3]) for q in holes
                    if (q[2] < d and q[3] > c if flat else q[0] < b and q[1] > a)]  # fmt: skip
            at, end = (a, b) if flat else (c, d)
            for e, f in [*sorted(cuts), (end, end)]:
                if flat:
                    w.flat(at, e, c, d, "joint", 0.006)
                else:
                    w.flat(a, b, at, e, "joint", 0.006)
                at = f


def frame(w, a, b, z0, z1, mat, k=0.12, foot=True):
    for r in ((a - k, a, z0, z1), (b, b + k, z0, z1), (a - k, b + k, z1, z1 + k)):
        w.slab(*r, 0.05, mat)
    if foot:
        w.slab(a - k, b + k, z0 - k, z0, 0.05, mat)


def build(m, p):
    road, known = p.shape("road"), looks.table(Path(__file__).parents[1])
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        look = known[b["id"]]
        bare = {k: v for k, v in b.items() if k not in ("says", "usual", "given", "dormers")}
        row = looks.shaped(bare, look, IDS[b["id"]])
        kind = Panelled if b["id"] == PORCH else houses.House
        home = kind(m, row, looks.home_mats(row, look), p.z,
                    lambda x, y: road.distance(Point(x, y)))  # fmt: skip
        fine = 2 if b["id"] == PORCH else p.own.detail(kit.Polygon(b["body"][0][0]))
        with m.inferred(looks.guessed(row, look).__contains__):
            home.build(fine)
        if b["id"] == HALL:
            hall(m, home, look, p.z)
        elif b["id"] == CORNER:
            brackets(m, home)


def brackets(m, home):
    """Under both slopes of the two side gables."""
    p, s, trim = home.main, home.head, home.mats["trim"]
    for turn in (1, 3):
        k = "senw"[("senw".index(s) + turn) % 4]
        a, b = p.side(k)
        w = Wall(m, home.xy(*a), home.xy(*b), {"trim": trim})
        n = round(w.len / 0.8)
        for i in range(n + 1):
            t = 0.12 + (w.len - 0.24) * i / n
            q = (a[0] + (b[0] - a[0]) * t / w.len, a[1] + (b[1] - a[1]) * t / w.len)
            top = home.low + p.z(*q) - 0.12
            if abs(t - w.len / 2) < 0.3:
                continue
            w.slab(t - 0.07, t + 0.07, top - 0.42, top, 0.27, "trim")


def hall(m, home, look, p_z):
    mats = {"red": looks.paint("#7a2c2f"), "joint": looks.paint("#4a1c1f"),
            "cream": looks.paint("#26272a"), "edge": looks.paint("#8a3436"),
            "blue": looks.paint("#36639a")}  # fmt: skip
    part = home.main
    side = lambda s: Wall(m, *(home.xy(*q) for q in part.side(s)), mats)  # noqa: E731
    z, w, rows = home.low + home.base, side(home.head), look["windows"]["front"]["1"]
    (door, _, d), (shut, _, g), (pane, _, q) = rows
    s = w.len * door
    w.flat(s - 0.03, s + 0.03, z, z + d["h"], "joint", -0.08)
    s, half = w.len * shut, g["w"] / 2
    frame(w, s - half, s + half, z, z + g["h"], "red", foot=False)
    w.slab(s - half - 0.16, s + half + 0.16, z + g["h"], z + g["h"] + 0.34, 0.26, "red")
    low = z + g["h"] + 0.38
    top = min(low + 1.7, home.low + part.low + 0.75)
    w.slab(s - 0.72, s + 0.72, low, top, 0.08, "edge")
    w.flat(s - 0.67, s + 0.67, low + 0.05, top - 0.05, "cream", 0.09)
    s, half = w.len * pane, q["w"] / 2
    frame(w, s - half, s + half, z + q["sill"], z + q["sill"] + q["h"], "red")
    pole_sign(m, w, p_z, w.len * 0.9)
    w = side({"s": "n", "n": "s", "e": "w", "w": "e"}[home.head])
    spots = [
        (w.len * at, kind, more) for at, kind, more in sides.items(look["windows"]["back"]["1"])
    ]
    a, kinds = 0.0, {"sash": 0.65, "door": 0.6}
    for t, kind, more in [*spots, (w.len, None, {"w": 0})]:
        half = more["w"] / 2 + 0.05 if "w" in more else kinds[kind]
        w.flat(a, t - half, z + 0.8, z + 1.3, "blue", 0.015)
        a = t + half
    s = spots[1][0]
    for a, c in ((s - 1.9, s - 0.6), (s + 0.6, s + 1.3)):  # beside the door down to the ground
        w.flat(a, c, z, z + 0.8, "blue", 0.015)


def pole_sign(m, w, ground, s):
    """The tall sign, its two faces along the avenue: a tan board with a dark oval, no words."""
    mats = {"post": looks.paint("#25272a", "metal"), "board": looks.paint("#b98f60"),
            "oval": looks.paint("#26262a"), "red": looks.paint("#7a2c2f"),
            "brick": looks.material("brick", "#8a4b3c")}  # fmt: skip
    near, far = 0.75, 2.35  # metres before the wall
    spot, foot = w.at(s, 0, (near + far) / 2)[:2], ground(*w.at(s, 0, (near + far) / 2)[:2])
    m.box(spot, w.n, (0.95, 0.5), foot - 0.3, foot + 0.55, mats["brick"])
    for out in (near + 0.1, far - 0.1):
        m.box(w.at(s, 0, out)[:2], w.n, (0.07, 0.07), foot + 0.5, foot + 4.9, mats["post"])
    m.box(spot, w.n, (0.8, 0.15), foot + 2.3, foot + 4.9, mats["board"], bottom=True)
    for way in (-1, 1):
        a, b = (w.at(s + way * 0.15, 0, k)[:2] for k in ((far, near) if way > 0 else (near, far)))
        face = Wall(m, a, b, mats)
        mid = face.len / 2
        m.poly([face.at(mid + 0.72 * math.cos(t), foot + 3.75 + 0.85 * math.sin(t), 0.02)
                for t in (math.tau * k / 24 for k in range(24))], mats["oval"])  # fmt: skip
        face.flat(0.1, face.len - 0.1, foot + 2.4, foot + 2.68, "red", 0.02)
