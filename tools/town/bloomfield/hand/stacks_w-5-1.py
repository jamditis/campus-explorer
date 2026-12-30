"""Nine houses of Glen Ridge and a garage that the kit builds from their looks (looks/-5_-1.json),
with what a look cannot say, seen in the street and from the air in October 2026: the colours of
their chimneys; three chimneys that stand outside an end wall, from the ground up; the white walls
of two glazed low wings, one on white lattice; the grey shutters of one side; the round-topped
triple and the half-round fan in two eyebrow dormers; a door with an arched light, one with a
classical frame and a wide transom; benches under a round hood; the small panes of a long dormer;
the grooves of a garage door; the lower front gable with its window, the shingled porch gable and
the brackets of a porch; and the half-timbered house: its jetty, the V braces in its gable, the
wall dormer with the little balcony, the pergola, the striped awning, the pots on one chimney.
UNVERIFIED: all sizes, the shades of the bricks, where the braces, posts and lamps stand, which
part of the porch the awning covers."""

import math
from pathlib import Path

import houses
import looks
import porches as fore
import sides
from facade import Wall
from shapely.geometry import Point

SAGE, WHITE, BLUE, TUDOR = "s-702_-54", "s-656_-30", "s-686_-67", "s-677_-130"
FAN, TRIPLE, FRAMED, GABLES = "s-715_-41", "s-686_-6", "s-689_-150", "s-644_-97"
GARAGE = "s-650_-16"
STACKS = {SAGE: "#a8683f", "s-686_-6": "#a5573f", "s-715_-41": "#7d5546", WHITE: "#964a38",
          BLUE: "#8a4a3a", "s-689_-150": "#8d4a3a", TUDOR: "#7a4c3c", "s-659_-113": "#86503f",
          "s-644_-97": "#8a7467"}  # fmt: skip
IDS = (*STACKS, GARAGE)
SUN_ROOMS = {(BLUE, "hip", 1.8), (FRAMED, "flat", 12.2)}  # low glazed wings, white
JETTY = 0.35  # how far the upper floor of the timbered gable stands out
PORCH = (16.35, 3.15, 0.78)  # that house's porch roof: its edge, its eaves, its slope


class Under:
    """What hides the lower part of a wall: houses.House.wall begins 0.3 m under its height."""

    def __init__(self, z):
        self.height = z + 0.3

    def z(self, x, y):
        return self.height


def bar(w, p, q, thick, mat, out):
    """A straight board on a wall from `p` to `q`, both (along, height)."""
    d = math.dist(p, q)
    s, z = (p[1] - q[1]) / d * thick / 2, (q[0] - p[0]) / d * thick / 2
    ring = [(p[0] - s, p[1] - z), (q[0] - s, q[1] - z), (q[0] + s, q[1] + z), (p[0] + s, p[1] + z)]
    w.m.poly(fore.outward([w.at(*e, out) for e in ring], (*w.n, 0)), w.mats[mat])


def lattice(w, z0, z1, step=0.3):
    """Crossed white laths between two boards."""
    high = z1 - z0
    for k in range(-int(high / step) - 1, int(w.len / step) + 1):
        a, b = max(k * step, 0.0), min(k * step + high, w.len)
        if b - a > 0.05:
            c, d = z0 + a - k * step, z0 + b - k * step
            bar(w, (a, c), (b, d), 0.05, "trim", 0.02)
            bar(w, (a, z0 + z1 - c), (b, z0 + z1 - d), 0.05, "trim", 0.025)
    w.flat(0, w.len, z1 - 0.12, z1, "trim", 0.035)
    for a in (0.0, w.len - 0.12):
        w.flat(a, a + 0.12, z0, z1, "trim", 0.035)


class Stacked(houses.House):
    """A house whose chimney stands before an end wall, wide at its foot."""

    def chimney(self, x, y, top, mat=None):
        name = self.row["id"]
        if name in (SAGE, WHITE, BLUE):
            c, mat = self.xy(x, y), mat or self.mats["chimney"]
            foot = self.ground(*c) - 0.3
            self.m.box(c, self.u, (0.3, 0.7), foot, self.low + 4.4, mat)
            self.m.box(c, self.u, (0.28, 0.45), foot, self.low + top, mat)
            return
        super().chimney(x, y, top, mat)
        if name == TUDOR and y > 9:
            clay = looks.paint("#a8623f")
            for d in (-0.27, 0.0, 0.27):
                self.m.box(self.xy(x, y + d), self.u, (0.09, 0.09), self.low + top - 0.05,
                           self.low + top + 0.45, clay)  # fmt: skip

    def walls(self, p, rest, detail, porches):
        old, name = self.mats, self.row["id"]
        glazed = (name, p.kind, p.y0) in SUN_ROOMS
        if glazed:
            self.mats = old | {"wall": looks.material("siding", "#eeeee8")}
            if name == BLUE:
                self.mats["base"] = looks.material("concrete", "#4b4a46")
        super().walls(p, rest, detail, porches)
        if glazed and name == BLUE and detail:
            for s in "wsn":
                w = self.on(p, s)
                foot = min(self.ground(*w.at(t, 0)[:2]) for t in (0, w.len))
                lattice(w, foot - 0.1, self.low + self.base)
        self.mats = old

    def wall(self, p, s, ends, against, detail):
        old, look, name = self.mats, self.look, self.row["id"]
        self.drawn = p
        if name == WHITE and self.name_of(s) == "right":
            self.mats = old | {"shutter": ("wood", "trim_8a9094", "#8a9094")}
        if name == TUDOR and s == self.head:
            if p is self.gable():  # its upper floor stands out over the ground floor
                super().wall(p, s, ends, against, detail)
                if not against:
                    self.jetty(p, s, ends, detail)
                return
            only = {k: v for k, v in look["walls"].items() if not k.startswith("front")}
            self.look = look | {"walls": only}  # white is the big gable alone
        super().wall(p, s, ends, against, detail)
        self.mats, self.look = old, look

    def on(self, p, s, out=0.0):
        """The wall of a part on a side."""
        (dx, dy), (a, b) = fore.OUT[s], p.side(s)
        return Wall(self.m, *(self.xy(q[0] + dx * out, q[1] + dy * out) for q in (a, b)),
                    self.mats)  # fmt: skip

    def at_front(self, t):
        """The wall of the front at `t`, and the metres from its left end."""
        p = self.owner(self.head, t, 1)
        return self.on(p, self.head), t - self.line(p, self.head)[0]

    def gable(self):
        return max(self.solids, key=lambda q: q.x1)

    def roof(self, p):
        old = p.x1
        if self.row["id"] == TUDOR and p is self.gable():
            p.x1 += JETTY
        super().roof(p)
        p.x1 = old

    def jetty(self, p, s, ends, detail):
        """The upper floor of the timbered gable, its underside and its two cheeks."""
        eaves = min(p.z(*e) for e in ends)
        z = self.base + (eaves - self.base) / self.floors(p)
        out = [(x + JETTY, y) for x, y in ends]
        p.x1 += JETTY
        super().wall(p, s, out, Under(z), detail)
        p.x1 -= JETTY
        beam = looks.paint(self.look["timbers"]["color"], "wood")
        (a, b), (c, d) = ends, out
        self.m.poly([self.pt(*q, z) for q in (a, b, d, c)], beam)
        for e, f, way in ((a, c, -1), (b, d, 1)):
            face = [self.pt(*e, z), self.pt(*f, z), self.pt(*f, eaves), self.pt(*e, eaves)]
            self.m.poly(fore.outward(face, (self.v[0] * way, self.v[1] * way, 0)),
                        self.mats["wall"])  # fmt: skip

    def attic(self, w, name, t0, z, eaves, peak, s):
        """The wide window belongs to the lower front gable; the higher one, which that cuts in
        two, gets its arched window whole (porch_work)."""
        look = self.look
        if self.row["id"] == GABLES and name == "front":
            low = eaves < 6 and w.len < 6 and self.drawn is not self.main
            row = [q for q in look["windows"]["front"]["attic"] if low and q[1] == "triple"]
            front = look["windows"]["front"] | {"attic": row}
            self.look = look | {"windows": look["windows"] | {"front": front}}
        super().attic(w, name, t0, z, eaves, peak, s)
        self.look = look

    def eyebrow(self, p, d):
        """The window under the wave: three lights under one curve, or a half-round fan."""
        old = self.mats
        self.mats = old | {"glass": old["trim"]}
        super().eyebrow(p, d)
        self.mats = old
        x0, x1, y0, y1, s, _ = d
        w = self.on(houses.Part([x0, x1, y0, y1, "flat", 0, 0]), s, 0.12)
        edge = {"s": y0 - p.y0, "n": p.y1 - y1, "w": x0 - p.x0, "e": p.x1 - x1}[s]
        foot, m = self.low + p.low + p.climb(edge) + 0.08, w.len / 2
        fan = self.row["id"] == FAN
        half, spring, rise = (0.62, 0.0, 0.62) if fan else (0.85, 0.42, 0.68)
        turn = [math.pi * k / 16 for k in range(17)]
        arc = [(m + half * math.cos(k), foot + spring + rise * math.sin(k)) for k in turn]
        far = [(m + (half + 0.09) * math.cos(k), foot + spring + (rise + 0.09) * math.sin(k))
               for k in turn]  # fmt: skip
        feet = [(m - half, foot), (m + half, foot)] if spring else []
        self.m.poly([w.at(*q, 0.04) for q in (*feet, *arc)], self.mats["glass"])
        for q, r, t, u in zip(arc, far, far[1:], arc[1:], strict=False):
            self.m.poly([w.at(*e, 0.07) for e in (q, r, t, u)], self.mats["trim"])
        w.slab(m - half - 0.12, m + half + 0.12, foot - 0.08, foot, 0.1, "trim")
        if fan:
            for k in range(1, 6):
                t = math.pi * k / 6
                tip = (m + half * math.cos(t), foot + rise * math.sin(t))
                bar(w, (m, foot), tip, 0.04, "trim", 0.055)
            return
        for e in (-1, 1):
            t = m + e * (half + 0.045)
            w.flat(t - 0.045, t + 0.045, foot, foot + spring, "trim", 0.07)
            t = m + e * 0.3
            w.flat(t - 0.04, t + 0.04, foot, foot + spring + rise * 0.94, "trim", 0.065)
        w.flat(m - half, m + half, foot + 0.5, foot + 0.54, "trim", 0.055)

    def dormer(self, d, spec=None):
        """The windows of the long front dormer have four small panes side by side, in two rows."""
        super().dormer(d, spec)
        if self.row["id"] != TRIPLE or (spec or {}).get("side") != "front":
            return
        x0, x1, y0, y1, s, top = d
        w = self.on(houses.Part([x0, x1, y0, y1, "flat", 0, 0]), s, 0.12)
        p = max((q for q in self.solids if s in houses.RISES[q.kind]), key=houses.Part.top)
        edge = {"s": y0 - p.y0, "n": p.y1 - y1, "w": x0 - p.x0, "e": p.x1 - x1}[s]
        head = self.low + top - 0.35 - 0.12  # as houses.House.dormer lays them
        foot = max(self.low + p.low + p.climb(edge) + 0.2, head - 1.3)
        n = spec["windows"]
        each = min(0.9, (w.len - 0.4) / n - 0.2)
        for k in range(n):
            a = w.len / 2 + (k - (n - 1) / 2) * (each + 0.25) - each / 2
            for i in (1, 2, 3):
                t = a + each * i / 4
                w.flat(t - 0.015, t + 0.015, foot, head, "frame", 0.032)

    def braces(self):
        """Uprights beside the window of the front gable, and on each side a V: two timbers from
        one foot on the beam, up to the upright and up to the rake."""
        p, beam = self.gable(), looks.paint(self.look["timbers"]["color"], "wood")
        w = self.on(p, "e", JETTY)
        w.mats = self.mats | {"beam": beam}
        mid, half = w.len / 2, (p.y1 - p.y0) / 2
        z = self.low + p.z(p.x1, p.y0 + p.over["s"])
        rake = lambda d: self.low + p.low + p.rise * (half - d)  # noqa: E731
        for e in (-1, 1):
            t = mid + e * 0.95
            w.flat(t - 0.07, t + 0.07, z, rake(1.02) - 0.12, "beam", 0.03)
            foot = (mid + e * 2.1, z)
            bar(w, foot, (mid + e * 1.0, z + 1.75), 0.15, "beam", 0.035)
            bar(w, foot, (mid + e * 2.95, rake(2.95) - 0.17), 0.15, "beam", 0.035)

    def wall_dormer(self):
        """The small gable of the upper floor: its face before the main wall, over the porch, a
        pair with a strip of small panes over it, a low rail of timber on a board."""
        y0, y1, x1, eaves = 10.45, 13.25, 15.4, 5.6
        edge, low, slope = PORCH
        white, dark = looks.material("stucco", "#ece9df"), self.mats["trim"]
        p = houses.Part([11.7, x1 + 0.25, y0 - 0.2, y1 + 0.2, "ridge_x", eaves - 0.18, 0.9])
        p.over = {"s": 0.2, "n": 0.2, "e": 0.25, "w": 0.0}
        self.roof(p)
        foot, back = low + slope * (edge - x1) - 0.05, edge - (eaves - low) / slope - 0.1
        for y, way in ((y0, -1), (y1, 1)):
            face = [self.pt(x1, y, foot), self.pt(x1, y, eaves), self.pt(back, y, eaves)]
            self.m.poly(fore.outward(face, (self.v[0] * way, self.v[1] * way, 0)),
                        self.mats["wall"])  # fmt: skip
        w, z, m = self.on(p, "e"), self.low + foot, (y1 - y0) / 2
        w.mats = self.mats | {"wall": white}
        peak = self.low + p.top()
        self.m.poly([w.at(0, z), w.at(w.len, z), w.at(w.len, self.low + eaves), w.at(m, peak),
                     w.at(0, self.low + eaves)], white)  # fmt: skip
        sill, high = z + 0.25, 1.35
        sides.flat_window(w, m, sill, 1.6, high, self.look, "pair", panes=False)
        w.flat(m - 0.8, m + 0.8, sill + 0.97, sill + 1.03, "trim", 0.036)
        for k in range(1, 8):
            t = m - 0.8 + 0.2 * k
            w.flat(t - 0.015, t + 0.015, sill + 1.0, sill + high, "trim", 0.032)
        for t in (0.07, w.len - 0.07):
            w.flat(t - 0.07, t + 0.07, z, self.low + eaves, "trim", 0.03)
        w.flat(0, w.len, self.low + eaves - 0.08, self.low + eaves + 0.08, "trim", 0.045)
        half, c = m - 0.05, y0 + m
        self.m.box(self.xy(x1 + 0.25, c), self.u, (0.3, half), z - 0.35, z + 0.08, dark,
                   bottom=True)  # fmt: skip
        for a, b in ((0.16, 0.22), (0.62, 0.7)):
            self.m.box(self.xy(x1 + 0.5, c), self.u, (0.03, half), z + a, z + b, dark, bottom=True)
            for y in (c - half, c + half):
                self.m.box(self.xy(x1 + 0.25, y), self.u, (0.25, 0.03), z + a, z + b, dark,
                           bottom=True)  # fmt: skip
        n = math.ceil(2 * half / 0.2)
        for k in range(n + 1):
            q = self.xy(x1 + 0.5, c - half + 2 * half * k / n)
            self.m.box(q, self.u, (0.025, 0.025), z + 0.06, z + 0.64, dark)

    def pergola(self):
        """Dark posts, a beam and rafters before the ground floor, with green on top."""
        dark, leaf = self.mats["trim"], self.solid("#3c4a2f", "hedge")
        x0, x1, y0, y1 = 16.15, 17.75, 0.8, 11.2
        z = self.low + 2.5
        door = self.groups[0][0]
        for y in (y0 + 0.1, 2.5, door - 1.15, door + 1.15, 9.0, y1 - 0.1):
            c = self.xy(x1 - 0.12, y)
            self.m.box(c, self.u, (0.07, 0.07), self.ground(*c) - 0.2, z, dark)
        self.m.box(self.xy(x1 - 0.12, (y0 + y1) / 2), self.u, (0.06, (y1 - y0) / 2), z, z + 0.16,
                   dark, bottom=True)  # fmt: skip
        n = round((y1 - y0) / 0.55)
        for k in range(n + 1):
            y = y0 + 0.05 + (y1 - y0 - 0.1) * k / n
            self.m.box(self.xy((x0 + x1) / 2 + 0.1, y), self.u, ((x1 - x0) / 2 + 0.1, 0.035),
                       z + 0.16, z + 0.28, dark, bottom=True)  # fmt: skip
        for k in range(n):  # leaves, each heap a little different
            y, d = y0 + (y1 - y0) * (k + 0.5) / n, 0.12 * ((k * 5) % 4) / 3
            self.m.box(self.xy((x0 + x1) / 2 + 0.15, y), self.u, (0.7 + d, 0.3 + d / 2),
                       z + 0.08 - 2 * d, z + 0.36 + d / 2, leaf, bottom=True)  # fmt: skip

    def awning(self):
        """Black and white stripes at the edge of the porch, at the front corner."""
        w = Wall(self.m, self.xy(PORCH[0], 11.4), self.xy(PORCH[0], 14.55), self.mats)
        top, low, out = self.low + 3.1, self.low + 2.62, 1.05
        n = 11
        for k in range(n):
            mat = looks.paint(("#222222", "#eeeeea")[k % 2])
            a, b = w.len * k / n, w.len * (k + 1) / n
            slope = [w.at(a, low, out), w.at(b, low, out), w.at(b, top, 0.02), w.at(a, top, 0.02)]
            hem = [w.at(a, low - 0.2, out), w.at(b, low - 0.2, out), w.at(b, low, out),
                   w.at(a, low, out)]  # fmt: skip
            for face in (slope, hem):
                self.m.poly(face, mat)
                self.m.poly(face[::-1], mat)
        iron = self.mats["iron"]
        for t in (0.04, w.len - 0.04):  # the arms that hold it
            for way in (1, -1):
                face = [w.at(t, low - 0.06, 0.0), w.at(t, low - 0.06, out), w.at(t, low, out),
                        w.at(t, low, 0.0)]  # fmt: skip
                self.m.poly(face[::way], iron)

    def arched_door(self):
        """The light of the white door: small panes with a round head."""
        w, t = self.at_front(self.groups[0][0])
        z, r = self.low + self.base, 0.33
        foot, spring, o = z + 1.2, z + 1.57, -0.04
        arc = [(t + r * math.cos(math.pi * k / 12), spring + r * math.sin(math.pi * k / 12))
               for k in range(13)]  # fmt: skip
        ring = [(t - r, foot), (t + r, foot), *arc]
        self.m.poly([w.at(*q, o) for q in ring], self.mats["glass"])
        for e in (-1, 0, 1):
            top = spring + math.sqrt(r * r - (e * 0.13) ** 2) - 0.01
            w.flat(t + e * 0.13 - 0.012, t + e * 0.13 + 0.012, foot, top, "frame", o + 0.01)
        for h in (foot + 0.18, spring):
            w.flat(t - r, t + r, h - 0.012, h + 0.012, "frame", o + 0.01)
        for a, b, c, d in ((-0.38, -0.05, 0.2, 1.0), (0.05, 0.38, 0.2, 1.0)):  # its panels
            line = looks.paint("#c9c9c3")
            for q in ((a, b, c, c + 0.02), (a, b, d - 0.02, d), (a, a + 0.02, c, d),
                      (b - 0.02, b, c, d)):  # fmt: skip
                self.m.poly([w.at(t + s, z + h, o) for s, h in
                             ((q[0], q[2]), (q[1], q[2]), (q[1], q[3]), (q[0], q[3]))],
                            line)  # fmt: skip

    def classical_door(self):
        """Pilasters, a wide glazed transom over door and side lights, a beam with a cornice, and
        a lamp on each side; the white boards at the corners of the front gable."""
        w, t = self.at_front(self.groups[0][0])
        z = self.low + self.base
        half = 1.12
        for e in (-1, 1):
            a = t + e * (half + 0.12)
            w.slab(a - 0.12, a + 0.12, z - 0.02, z + 2.72, 0.09, "trim")
            w.slab(a - 0.16, a + 0.16, z - 0.02, z + 0.2, 0.13, "trim")
            w.slab(a - 0.16, a + 0.16, z + 2.62, z + 2.72, 0.13, "trim")
            c = t + e * (half + 0.48)
            iron = self.mats["iron"]
            self.m.box(w.at(c, 0, 0.09)[:2], w.u, (0.07, 0.07), z + 1.72, z + 1.98, iron,
                       bottom=True)  # fmt: skip
            self.m.box(w.at(c, 0, 0.09)[:2], w.u, (0.03, 0.08), z + 1.98, z + 2.06, iron)
        w.flat(t - half, t + half, z + 2.12, z + 2.72, "trim", 0.04)
        w.flat(t - half + 0.08, t + half - 0.08, z + 2.24, z + 2.62, "glass", 0.05)
        for k in range(1, 8):
            s = t - half + 0.08 + (2 * half - 0.16) * k / 8
            w.flat(s - 0.015, s + 0.015, z + 2.24, z + 2.62, "frame", 0.055)
        w.slab(t - half - 0.28, t + half + 0.28, z + 2.72, z + 2.95, 0.12, "trim")
        w.slab(t - half - 0.38, t + half + 0.38, z + 2.95, z + 3.03, 0.26, "trim")
        p = next(q for q in self.solids if q.kind == "ridge_x" and q.x0 < 0.1)
        top = self.low + p.low
        f = self.on(p, "w")
        for a in (-0.03, f.len - 0.21):
            f.slab(a, a + 0.24, z, top + 0.1, 0.03, "trim")
        for s, a in (("n", None), ("s", 0.0)):
            f = self.on(p, s)
            a = f.len - 0.21 if a is None else a
            f.flat(a, a + 0.21, z, top + 0.1, "trim", 0.03)

    def benches(self):
        """Two white seats that face each other on the landing, a back to each."""
        w, t = self.at_front(self.groups[0][0])
        z, mat = self.low + self.base - 0.02, self.mats["trim"]
        for e in (-1, 1):
            c = w.at(t + e * 0.95, 0, 0.55)[:2]
            self.m.box(c, w.u, (0.18, 0.45), z + 0.38, z + 0.44, mat, bottom=True)
            back = w.at(t + e * 1.11, 0, 0.55)[:2]
            self.m.box(back, w.u, (0.025, 0.45), z, z + 0.95, mat)
            for d in (0.14, 0.96):
                self.m.box(w.at(t + e * 0.95, 0, d)[:2], w.u, (0.18, 0.03), z, z + 0.4, mat)

    def grooves(self):
        """Upright grooves in the white door of the garage, over the kit's level joints."""
        s = self.head
        w, t = self.at_front(sum(self.extent[s]) / 2)
        z0, wide = self.low + self.base, sides.KINDS["garage"][0]
        z1 = z0 + sides.KINDS["garage"][1]
        w.mats = self.mats | {"groove": looks.paint("#a9aaa6")}
        w.flat(t - wide / 2, t + wide / 2, z0, z1, "garage", -0.03)
        for k in range(1, 13):
            a = t - wide / 2 + wide * k / 13
            w.flat(a - 0.012, a + 0.012, z0, z1, "groove", -0.022)

    def before_a_door(self, q):
        """The kit asks this for each post of a porch: where they stand, for their brackets."""
        hidden = super().before_a_door(q)
        if not hidden:
            self.posts = [*getattr(self, "posts", []), q]
        return hidden

    def porch_work(self):
        """Shingles in the triangle over the steps, and brackets at the heads of the posts."""
        at, kind, more = next(q for q in self.look["windows"]["front"]["attic"] if q[1] == "arch")
        w, (lo, hi) = self.on(self.main, "w"), self.extent["w"]
        z = self.low + self.main.z(self.main.x0, self.main.y0 + self.main.over["s"])
        sides.flat_window(w, lo + (hi - lo) * at - self.line(self.main, "w")[0],
                          z + more["sill"], more["w"], more["h"], self.look, kind)  # fmt: skip
        porches = [p for p in self.parts if p not in self.solids]
        for p in (q for q in porches if q.kind == "ridge_y" or q.kind == "ridge_x"):
            x, (y0, y1) = p.x0 + 0.25 - 0.03, (p.y0 + 0.25, p.y1 - 0.25)
            ring = [(x, y1, p.low - 0.02), (x, y0, p.low - 0.02), (x, y0, p.z(x, y0) - 0.05),
                    (x, (y0 + y1) / 2, p.top() - 0.05), (x, y1, p.z(x, y1) - 0.05)]  # fmt: skip
            face = [self.pt(*q) for q in ring]
            self.m.poly(fore.outward(face, (-self.u[0], -self.u[1], 0)), self.mats["wall"])
        for x, y in self.posts:
            for p in porches:
                if not (p.x0 < x < p.x1 and p.y0 < y < p.y1):
                    continue
                level = p.kind.startswith("ridge")
                z = (p.low if level else p.z(x, y)) - 0.32
                front, side = abs(x - p.x0 - 0.37) < 0.03, abs(p.y1 - y - 0.37) < 0.03
                ways = [(0, 1), (0, -1)] * front + [(1, 0), (-1, 0)] * (side and not level)
                for a, b in ways:
                    if p.x0 + 0.2 < x + a * 0.4 < p.x1 and p.y0 + 0.2 < y + b * 0.4 < p.y1 - 0.2:
                        self.knee(x, y, z, a, b)

    def knee(self, x, y, z, a, b):
        """A thin curved bracket from a post out under the beam."""
        ring = [(0.05, z), (0.05, z - 0.42), (0.13, z - 0.24), (0.27, z - 0.1), (0.42, z)]
        n = self.v if a else self.u
        for way in (1, -1):
            k = 0.02 * way
            face = [self.pt(x + a * d + (0 if a else k), y + b * d + (k if a else 0), h)
                    for d, h in ring]  # fmt: skip
            self.m.poly(fore.outward(face, (n[0] * way, n[1] * way, 0)), self.mats["trim"])


WORKS = {TUDOR: (Stacked.braces, Stacked.wall_dormer, Stacked.pergola, Stacked.awning),
         FAN: (Stacked.arched_door,), FRAMED: (Stacked.classical_door,),
         WHITE: (Stacked.benches,), GARAGE: (Stacked.grooves,),
         GABLES: (Stacked.porch_work,)}  # fmt: skip


def build(m, p):
    road, table = p.shape("road"), looks.table(Path(__file__).parent.parent)
    for b in [q for q in p.d["buildings"] if q["id"] in IDS]:
        name = b["id"]
        known = table[name]
        b = looks.shaped(b, known, known.get("year"))
        mats = looks.home_mats(b, known)
        if name in STACKS:
            mats["chimney"] = looks.material("brick", STACKS[name])
        h = Stacked(m, b, mats, p.z, lambda x, y: road.distance(Point(x, y)))
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(2)
        with m.inferred():
            for work in WORKS.get(name, ()):
                work(h)
        if h.doorway:
            p.homes.append((name, *h.doorway))
        p.fronts += h.fronts
