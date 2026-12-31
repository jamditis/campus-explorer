"""Three neighbours on Bloomfield Avenue, each the kit's as its look says it (looks/-2_-1.json)
with what a look cannot say. The low brick hall (seen in the street, October 2026): the dark red
frame of its window and of the grey roller door, the two leaves of the red gate, a red and black
sign, a wooden axe on the gable, a bench and a table before it, its darker slope to the north-west
as that of the blue shed behind it (seen from above in Google Earth, by eye, December 2026), and
the blue strip on the rear wall (view of 2018). Its tall sign on a dark post in a low brick
planter at the walk, from street photographs of 2018, without its words. The house beside it: its
block at the avenue in beige-pink panels with their joints on three sides, the three wide windows
of its long sides, the two window bands, the glazing up the slope of the gable (dark: seen in the
street, October 2026), the open recess behind square columns at the left corner, the shop window,
the pale door and the sign line, from four street photographs of 2018. The house at the corner:
the bracketed cornice of the Glen Ridge nomination (1978-80, entry 308) up its two gables, where
the kit hangs no brackets (its ridge runs along the avenue: aerial of 2020).
UNVERIFIED: the strip's height, the size of the brackets, how far the tall sign stands from the
wall, the metres of the panels and of the openings between them, how deep the recess is and the
door in it, where the hall's sign, bench and table are."""

import math
from pathlib import Path

import build as kit
import garden
import houses
import letters
import looks
import sides
from facade import Wall
from shapely.geometry import Point

HALL, PORCH, CORNER, SHED = "1126027207", "1238417715", "s-233_-21", "1126027205"
IDS = {HALL: 1970, PORCH: 1890, CORNER: 1900, SHED: 1970}
DARK = {HALL: "#7d8a97", SHED: "#54585a"}  # the roof's slope to the north-west


class Panelled(houses.House):
    """A house whose block at the avenue has walls of cream panels with openings of its own."""

    def wall(self, p, s, ends, against, detail):
        if p.kind != "ridge_x":
            super().wall(p, s, ends, against, detail)
            return
        old = self.mats
        self.mats = old | {
            "wall": looks.material("stucco", "#dcc6b4"), "joint": looks.paint("#a8947f"),
            "blind": looks.paint("#cdd6d2"), "sign": looks.paint("#a9615a"),
            "leaf": looks.paint("#c3c6c5", "metal"), "dark": looks.paint("#343b40"),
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
        step = max(self.ground(*self.xy(*e)) for e in p.side("e")) + 0.05  # the avenue's walk
        if s == "e":  # to the avenue
            upper = [(0.4, 2.45), (2.95, 5.0)]
            lower = [(0.3, 1.25, step, z + 3.15), (1.95, 3.15, z + 0.6, z + 3.15),
                     (3.85, 4.8, step, z + 3.15)]  # fmt: skip
        else:  # from the corner at the avenue
            place = (lambda c, d: (long - d, long - c)) if s == "s" else (lambda c, d: (c, d))
            upper = sorted(place(c, d) for c, d in ((0.9, 2.7), (3.35, 5.15), (5.8, 7.6)))
            lower = [(*place(3.15, 4.7), z + 0.5, z + 3.15),
                     (*place(0.9, 2.7), step, z + 3.15)] if s == "s" else []  # fmt: skip
        upper = [(c, d, z + 4.9, z + 6.3) for c, d in upper if c > 0.05 and d < long - 0.05]
        open_ = {"e": lower[:1], "s": lower[1:]}.get(s, [])  # the recess: no glass in these two
        w.row(
            foot, z + 4.4, [q for q in lower if q not in open_], 1, 0.45, "pane"
        ) if not open_ else self.pierced(w, foot, z + 4.4, lower, open_[0])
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
            w.slab(long - 5.0, long - 2.8, foot, z + 0.65, 1.0, "green", back=0.35)
        if s != "e":
            return
        self.recess(w, step, z + 3.15)
        c, d, e, f = lower[2]
        w.flat(c, d, e, e + 2.15, "leaf", -0.4)
        w.flat(c + 0.2, d - 0.2, e + 0.9, e + 1.95, "glass", -0.39)
        w.flat(c, d, e + 2.15, e + 2.25, "leaf", -0.39)  # a square light over the door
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

    def pierced(self, w, z0, z1, holes, gap):
        """The strip of wall from z0 to z1 with its `holes`, of which `gap` has no glass."""
        a, b, low, high = gap
        w.flat(a, b, z0, low, "wall")
        w.flat(a, b, high, z1, "wall")
        for c, d in ((0.0, a), (b, w.len)):
            part = Wall(w.m, w.at(c, 0)[:2], w.at(d, 0)[:2], w.mats)
            part.row(z0, z1, [(e - c, f - c, *q) for e, f, *q in holes if c <= e and f <= d], 1,
                     0.45, "pane")  # fmt: skip

    def recess(self, w, low, high):
        """The open entrance behind the column at the left corner, in the frame of the wall at the
        avenue: s from that corner, `out` negative into the house. Its openings are those of the
        front (0.3 to 1.25) and of the side wall (0.9 to 2.7)."""
        wide, deep, thick = 1.6, 3.0, 0.3
        mats = self.mats | {"shade": looks.paint("#5b574c"), "floor": looks.paint("#77746a")}
        w = Wall(w.m, w.at(0, 0)[:2], w.at(w.len, 0)[:2], mats)

        def upright(a, b, mat):
            """Seen from both sides, from (s, out) to (s, out)."""
            for c, d in ((a, b), (b, a)):
                w.m.poly([w.at(c[0], low, c[1]), w.at(d[0], low, d[1]), w.at(d[0], high, d[1]),
                          w.at(c[0], high, c[1])], mats[mat])  # fmt: skip

        for s in (0.3, 1.25):
            upright((s, 0), (s, -thick), "wall")
        for out in (-0.9, -2.7):
            upright((0, out), (thick, out), "wall")
        upright((thick, -thick), (thick, -0.9), "wall")  # the column's inner faces
        upright((1.25, -thick), (wide, -thick), "shade")
        ring = [(0, 0), (wide, 0), (wide, -deep), (0, -deep)]
        w.m.poly([w.at(s, low, o) for s, o in ring], mats["floor"])
        w.m.poly([w.at(s, high, o) for s, o in ring[::-1]], mats["shade"])
        with w.m.inferred():
            upright((thick, -2.7), (thick, -deep), "wall")
            upright((wide, -thick), (wide, -deep), "shade")
            upright((thick, -deep), (wide, -deep), "shade")
            w.flat(0.45, 1.43, low, low + 2.15, "dark", 0.02 - deep)
            w.flat(0.6, 1.28, low + 0.3, low + 2.0, "glass", 0.03 - deep)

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
        if b["id"] in DARK:
            dark_slope(home, looks.material("shingles", DARK[b["id"]]))
        if b["id"] == HALL:
            hall(m, home, look, p.z)
        elif b["id"] == CORNER:
            brackets(m, home)
            c = home.xy(12.0, 7.6)  # the pale flue behind the ridge
            m.box(c, home.u, (0.13, 0.13), home.low + 6.0, home.low + 9.2,
                  looks.paint("#c9ccca", "metal"))  # fmt: skip


def dark_slope(home, mat):
    """The slope of the roof to the north-west in its darker colour."""
    p = home.main
    mid = (p.y0 + p.y1) / 2
    for ring in p.planes():
        if sum(y for _, y in ring) / len(ring) > mid:
            home.m.poly([home.pt(x, y, p.z(x, y) + 0.04) for x, y in ring], mat)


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
            "black": looks.paint("#26272a"), "blue": looks.paint("#36639a")}  # fmt: skip
    part = home.main
    side = lambda s: Wall(m, *(home.xy(*q) for q in part.side(s)), mats)  # noqa: E731
    z, w, rows = home.low + home.base, side(home.head), look["windows"]["front"]["1"]
    (door, _, d), (gate, _, g), (pane, _, q) = rows
    with m.inferred():  # where they are along the front, and their size
        s = w.len * door
        w.flat(s - 0.03, s + 0.03, z, z + d["h"], "joint", -0.08)
        w.slab(s - 1.3, s + 1.3, z + d["h"] + 0.15, z + d["h"] + 0.8, 0.1, "red")
        w.flat(s - 1.22, s + 1.22, z + d["h"] + 0.23, z + d["h"] + 0.72, "black", 0.11)
        s, half = w.len * gate, g["w"] / 2
        frame(w, s - half, s + half, z, z + g["h"], "red", foot=False)
        s, half = w.len * pane, q["w"] / 2
        frame(w, s - half, s + half, z + q["sill"], z + q["sill"] + q["h"], "red")
        seat(m, w, p_z, w.len * 0.7)
        axe(m, w, z + 5.1)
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


def axe(m, w, z):
    """The large wooden axe on the gable."""
    wood, s = looks.paint("#8a6440"), w.len / 2
    w.mats = w.mats | {"wood": wood}
    w.slab(s - 1.3, s + 1.3, z, z + 0.14, 0.14, "wood", back=0.04)
    line = [(0.75, -0.05), (1.15, -0.05), (1.35, -0.6), (0.55, -0.6)]
    m.poly([w.at(s + a, z + h, 0.16) for a, h in line[::-1]], looks.paint("#9a7850"))


def seat(m, w, ground, s):
    """A bench against the wall and a small table before it."""
    wood = looks.paint("#7d5a3c")
    a, b, c = (w.at(t, 0, out)[:2] for t, out in ((s - 0.85, 0.4), (s + 0.85, 0.4), (s, 1.05)))
    garden.bench(m, a, b, ground(*c), wood, 1)
    m.box(c, w.u, (0.6, 0.3), ground(*c) + 0.68, ground(*c) + 0.73, wood, bottom=True)
    for t in (-0.45, 0.45):
        m.box(w.at(s + t, 0, 1.05)[:2], w.u, (0.03, 0.22), ground(*c) - 0.1, ground(*c) + 0.68,
              garden.IRON)  # fmt: skip


def pole_sign(m, w, ground, s):
    """The tall sign, its two faces along the avenue: tan, a dark oval with strokes for its word."""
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
        letters.fill(face, mid - 0.62, mid + 0.62, foot + 3.5, foot + 4.0, "board", 0.035)
        face.flat(0.1, face.len - 0.1, foot + 2.4, foot + 2.68, "red", 0.02)
