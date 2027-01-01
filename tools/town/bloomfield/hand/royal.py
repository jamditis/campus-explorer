"""The Royal, 620 Bloomfield Avenue: one new building on three outlines of the plan. Heights and
outline are the laser scan's; the avenue, the corner tower and Ward Street follow the photograph of
2025 (renj.com), measured on it with a camera fitted to the scan. The two floors of brick on Farrand
Street follow notes on the street of October 2026. Washington Street, the court and the side to the
neighbour are in no photograph: UNVERIFIED. Here are also the helpers of the other large
new blocks (thegreen, avalon, sixpointsfarrand, washington110): flat panes with frames on plain
walls, so that a block of 400 windows stays light."""

import build as kit
import letters
import looks
import shapely
from facade import Wall
from shapely.geometry import Polygon
from shapes import cdt

IDS = {"746837548", "s-173_-227", "786595790"}
GLASS = ("glass", "window", "#2b3640")


CARS = 4.0  # metres: a way in so deep is one for cars
GARAGE = [looks.paint(c) for c in ("#b0aea6", "#94928b", "#797771")]  # its concrete, inward
LAMP = looks.paint("#e9e6d6")


class Face(Wall):
    """A wall whose heights count from the building's foot, with windows as panes on it."""

    def __init__(self, mesh, a, b, low, mats):
        super().__init__(mesh, a, b, mats)
        self.low = low

    def at(self, s, z, out=0.0):
        return super().at(s, z + self.low, out)

    def part(self, s0, s1, out=0.0):
        """The same wall between two places, `out` metres in front."""
        a, b = self.at(s0, 0, out)[:2], self.at(s1, 0, out)[:2]
        return Face(self.m, a, b, self.low, self.mats)

    def win(self, s0, s1, z0, z1, cols=2, cut=0.42, frame="frame", out=0.03, edge=0.06):
        """A frame with its lights: `cols` side by side, each cut at a share of the height (0: not),
        or at several."""
        self.flat(s0, s1, z0, z1, frame, out)
        cuts = cut if isinstance(cut, tuple) else (cut,) if cut else ()
        lines = [0.0, *cuts, 1.0]
        wide, high = (s1 - s0 - edge) / cols, z1 - z0 - edge
        for k in range(cols):
            a = s0 + edge + wide * k
            for p, q in zip(lines, lines[1:], strict=False):
                self.flat(
                    a, a + wide - edge, z0 + edge + high * p, z0 + high * q, "glass", out + 0.025
                )

    def cased(self, s0, s1, z0, z1, cols=2, cut=0.42, case="pale", wide=0.1):
        """A window with a pale edge round its frame."""
        self.flat(s0 - wide, s1 + wide, z0 - wide, z1 + wide, case, 0.015)
        self.win(s0, s1, z0, z1, cols, cut, out=0.035)

    def hole(self, s0, s1, z0, z1, deep=1.2, inside="dark"):
        """A dark way in (a garage, a porch) drawn as a box behind the wall; the wall round it is
        the caller's."""
        at, put = self.at, lambda *p: self.m.poly([self.at(*q) for q in p], self.mats[inside])
        put((s0, z0), (s0, z0, -deep), (s0, z1, -deep), (s0, z1))
        put((s1, z0, -deep), (s1, z0), (s1, z1), (s1, z1, -deep))
        put((s0, z1, -deep), (s1, z1, -deep), (s1, z1), (s0, z1))
        put((s0, z0), (s1, z0), (s1, z0, -deep), (s0, z0, -deep))
        self.m.poly(
            [at(s0, z0, -deep), at(s1, z0, -deep), at(s1, z1, -deep), at(s0, z1, -deep)],
            self.mats[inside],
        )

    def garage(self, s0, s1, z0, z1, deep):
        """A way in for cars: concrete walls that grow darker inward, a floor that goes down, lamps
        under the ceiling, and a rolled-up grille behind the wall (UNVERIFIED)."""
        floor, half, grey = max(z0, 0.0), deep * 0.45, GARAGE
        put = lambda mat, *p: self.m.poly([self.at(*q) for q in p], mat)  # noqa: E731
        with self.m.inferred():
            for a, b, tone in ((0.0, half, 0), (half, deep, 1)):
                la, lb = (floor - 0.5 * q / deep for q in (a, b))
                put(grey[tone], (s0, la, -a), (s0, lb, -b), (s0, z1, -b), (s0, z1, -a))
                put(grey[tone], (s1, lb, -b), (s1, la, -a), (s1, z1, -a), (s1, z1, -b))
                put(grey[tone + 1], (s0, z1, -b), (s1, z1, -b), (s1, z1, -a), (s0, z1, -a))
                put(grey[tone], (s0, la, -a), (s1, la, -a), (s1, lb, -b), (s0, lb, -b))
            put(grey[2], *((s, z, -deep) for s, z in (
                (s0, floor - 0.5), (s1, floor - 0.5), (s1, z1), (s0, z1))))  # fmt: skip
            self.flat(s0, s1, z0, floor, "pale")
            mid = (s0 + s1) / 2
            put(LAMP, *((s, z1 - 0.03, o) for s, o in (
                (mid - 0.6, -half), (mid + 0.6, -half), (mid + 0.6, 0.25 - half),
                (mid - 0.6, 0.25 - half))))  # fmt: skip
            for k in range(5):  # the grille's last slats hang under its box
                z = z1 - 0.1 - 0.13 * k
                self.flat(s0, s1, z - 0.07, z, "iron" if "iron" in self.mats else "frame", -0.3)

    def pierced(self, z0, z1, holes, mat, deep=1.2, inside="dark"):
        """A strip of wall with ways in it [(s0, s1, z0, z1)] from left to right."""
        s = 0.0
        for a, b, h0, h1 in holes:
            self.flat(s, a, z0, z1, mat)
            self.flat(a, b, z0, h0, mat)
            self.flat(a, b, h1, z1, mat)
            (self.garage if deep >= CARS else self.hole)(a, b, h0, h1, deep, *(
                () if deep >= CARS else (inside,)))  # fmt: skip
            s = b
        self.flat(s, self.len, z0, z1, mat)

    def balcony(self, s0, s1, z, deep=1.3, slab="pale", rail="rail", step=0.3):
        """A slab with a rail of upright bars, wide enough for a phone."""
        self.slab(s0, s1, z - 0.18, z, deep, slab)
        self.slab(s0, s1, z + 0.98, z + 1.05, deep, rail, back=deep - 0.07)
        n = max(2, round((s1 - s0) / step))
        for k in range(n + 1):
            s = s0 + 0.03 + (s1 - s0 - 0.06) * k / n
            self.flat(s - 0.03, s + 0.03, z, z + 0.98, rail, deep - 0.03)
        for s in (s0, s1):
            for p, q in (((s, z + 0.1), (s, z + 1.05)),):
                face = [self.at(*p), self.at(*p, deep), self.at(*q, deep), self.at(*q)]
                self.m.poly(face, self.mats[rail])
                self.m.poly(face[::-1], self.mats[rail])

    def enter(self, s, ground, wide=1.8, mat="black", out=0.09, high=2.35, solid=False):
        """A door from the street, `ground(x, y)` its foot: two leaves of glass when it is wide."""
        a, b = s - wide / 2, s + wide / 2
        z = ground(*self.at(s, 0)[:2]) + 0.05 - self.low
        self.slab(a, b, z, z + high, out, mat)
        if solid:
            self.win(a + 0.2, b - 0.2, z + 1.35, z + high - 0.25, 1, 0, frame=mat, out=out)
            return
        n = 2 if wide > 1.4 else 1
        for k in range(n):
            p, q = a + (b - a) * k / n + 0.09, a + (b - a) * (k + 1) / n - 0.09
            self.flat(p, q, z + 0.25, z + high - 0.1, "glass", out + 0.02)
            h = q - 0.12 if k == 0 else p + 0.06
            self.flat(h, h + 0.05, z + 0.85, z + 1.45, "handle", out + 0.05)

    def doors(self, s0, s1, z, mat="rail"):
        """The glass doors behind a balcony."""
        self.win(s0, s1, z + 0.05, z + 2.25, 2, 0, frame=mat)


def cap(m, ring, z0, z1, out, mat):
    """A slab round an outline, `out` metres wider on every side: a cornice or the edge of a flat
    roof."""
    inner = Polygon(ring)
    outer = shapely.geometry.polygon.orient(inner.buffer(out, join_style="mitre"))
    pts = list(outer.exterior.coords)
    for a, b in zip(pts, pts[1:], strict=False):
        m.poly([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], mat)
    for t in cdt(outer.difference(inner.buffer(-0.35, join_style="mitre"))):
        m.poly([(*q, z1) for q in t], mat)
        m.poly([(*q, z0) for q in reversed(t)], mat)


def volume(m, low, ring, z0, z1, mats, roof, parapet=0.8, coping="cap", plain="wall"):
    """A body of the building: `ring` = [(point, what draws the wall that begins there)],
    anticlockwise. None: a plain wall from z0 to z1; False: no wall (another body covers it)."""
    pts = [tuple(p) for p, _ in ring]
    if not Polygon(pts).exterior.is_ccw:
        raise ValueError("the outline runs the wrong way")
    for k, (a, draw) in enumerate(ring):
        w = Face(m, a, pts[(k + 1) % len(pts)], low, mats)
        if draw is None:
            w.flat(0, w.len, z0, z1, plain)
        elif draw:
            draw(w)
    kit.roof(m, pts, low + z1 - parapet, low + z1, roof, mats[coping])
    return pts


def grid(w, z0, z1, floors, bay=4.2, wide=2.0, mat="wall", high=1.75, sill=0.85, cols=2, cut=0.42):
    """A plain wall with one window in each bay and floor: what no photograph shows."""
    w.flat(0, w.len, z0, z1, mat)
    n = int((w.len - 0.8) / bay + 0.3)
    for k in range(n):
        s = w.len * (k + 0.5) / n
        for z in floors:
            w.win(s - wide / 2, s + wide / 2, z + sill, z + sill + high, cols, cut)


def footprint_of(*rings):
    return shapely.ops.unary_union([Polygon(r).buffer(0.02) for r in rings])


# ---------------------------------------------------------------- The Royal
LOW = 38.0
CORNER, ALONG = (-125.06, -189.08), (0.469, -0.883)
FLOORS = [7.5, 10.9, 14.25, 17.6, 20.95, 24.3]  # the floors over the two of the base
TOP, HIGH, WING = 29.0, 30.4, 21.7


def spot(s, d):
    """`s` metres from the corner down the avenue, `d` metres into the block along Ward Street."""
    return (
        CORNER[0] + ALONG[0] * s + ALONG[1] * d,
        CORNER[1] + ALONG[1] * s - ALONG[0] * d,
    )


MATS = {
    "wall": looks.material("siding", "#a9adaf"),
    "white": looks.material("metal", "#dedbd2"),
    "red": looks.material("siding", "#7a3b36"),
    "board": looks.material("siding", "#c6c6c1"),
    "black": looks.material("brick", "#5d6975"),
    "brown": looks.material("brick", "#8c6252"),
    "navy": looks.material("siding", "#626d79"),
    "grey": looks.material("siding", "#c6c8c7"),
    "smoke": looks.material("siding", "#8a8f93"),
    "cream": looks.paint("#d6cbb2"),
    "pale": looks.paint("#dcd8cd"),
    "cap": looks.paint("#d9d5ca"),
    "orange": looks.paint("#b5503f"),
    "boards": looks.material("siding", "#d9d2bf"),
    "oak": looks.paint("#5f4130"),
    "band": looks.paint("#5d6066"),
    "frame": looks.paint("#202327", "metal"),
    "rail": looks.paint("#d3d5d4", "metal"),
    "iron": looks.paint("#26282b", "metal"),
    "dark": looks.paint("#1d1e20"),
    "banner": looks.paint("#1d2f45", "metal"),
    "ink": looks.paint("#e6e2d8", "metal"),
    "clear": looks.paint("#a9c3c8", "metal"),
    "handle": looks.paint("#b9bcbe", "metal"),
    "glass": GLASS,
}
ROOF = ("plaster", "roof_c9c8c4", "#c9c8c4")
DECK = ("concrete", "roof_b3b0a8", "#b3b0a8")
# the window columns of the avenue's upper wall, measured from the corner: (from, to, lights)
SIXTH = [(50.4, 51.9, 2), (46.0, 47.4, 2), (42.2, 43.9, 2), (34.4, 36.1, 2), (31.8, 32.7, 1),
         (28.4, 31.2, 4), (27.0, 27.9, 1), (22.3, 24.9, 3), (17.4, 19.9, 3)]  # fmt: skip
FIFTH = [(46.0, 47.4, 2), (42.2, 43.9, 2), (35.8, 38.3, 3), (33.3, 34.8, 2), (28.4, 31.1, 3),
         (24.7, 27.2, 3), (21.2, 22.6, 2), (17.4, 19.9, 3)]  # fmt: skip
BAYS = [(5.0, 16.4), (21.8, 33.2), (39.7, 50.2)]
PANES = [[(10.9, 13.6, 3), (7.6, 9.2, 2)], [(28.3, 30.9, 3), (24.6, 27.2, 3)],
         [(45.8, 47.4, 2), (42.0, 43.8, 2)]]  # fmt: skip


def avenue_red(w):
    """Red panels with pale lines, and the glass end by the garage; runs from s 59.6 to 16.8."""
    at = lambda s: 59.6 - s  # noqa: E731
    w.flat(at(53.7), w.len, 7.5, TOP, "red")
    w.flat(0, at(53.7), 7.5, TOP, "white")
    for k, z in enumerate(FLOORS):
        w.flat(at(53.7), w.len, z - 0.28, z + 0.02, "pale", 0.02)
        head = z + (3.2 if k == 5 else 2.95)
        for a, b, n in ((57.7, 59.2, 1), (54.1, 57.3, 3)):
            w.win(at(b), at(a), z + 0.35, head, n, 0.26)
        for a, b, n in SIXTH if k == 5 else FIFTH:
            if k < 4 and any(p - 0.3 < (a + b) / 2 < q + 0.3 for p, q in BAYS):
                continue
            w.cased(at(b), at(a), z + 0.65, z + (2.85 if k == 5 else 2.45), n, 0.3)
    w.slab(0, w.len, 27.95, 28.25, 0.12, "cap")
    w.slab(0, w.len, 28.25, TOP + 0.1, 0.35, "cap")


def tower_avenue(w):
    """The white corner tower to the avenue: from s 16.8 to -1.2."""
    at = lambda s: 16.8 - s  # noqa: E731
    w.flat(0, w.len, 7.5, HIGH, "white")
    for k, z in enumerate(FLOORS):
        w.win(at(3.0), at(0.1), z + (0.35 if k < 5 else 0.1), z + (3.15 if k == 5 else 2.95), 2,
              0.24 if k < 5 else 0.8)  # fmt: skip
        if k == 5:
            w.flat(at(3.0), at(0.1), z - 0.5, z + 0.12, "frame", 0.03)
            for a, b in ((8.1, 9.8), (5.9, 7.6), (3.5, 5.5)):
                w.win(at(b), at(a), z + 0.2, z + 3.05, 2 if b < 5.6 else 1, 0.8)
        if k > 3:
            w.win(at(14.4), at(11.6), z + 0.7, z + 2.65, 3, 0)
        if k == 4:
            w.win(at(9.8), at(8.0), z + 0.6, z + 2.6, 2, 0.35)


def tower_ward(w):
    """Its face to Ward Street, 11.3 m, with the corner's wide glass and the sign."""
    w.flat(0, w.len, 7.5, HIGH, "white")
    d = -0.8
    for k, z in enumerate(FLOORS):
        top = z + (3.15 if k == 5 else 2.95)
        for a, b, n in ((1.05, 3.0, 2), (3.4, 6.7, 3)):
            w.win(a, b, z + (0.35 if k < 5 else 0.1), top, n, 0.24 if k < 5 else 0.8)
        if k == 5:
            w.flat(1.05, 6.7, z - 0.5, z + 0.12, "frame", 0.03)
        w.win(8.6 + d + 0.7, 10.2 + d + 0.7, z + 0.55, z + 2.55, 2, 0.35)
    w.slab(0.25, w.len - 0.25, 28.35, 29.85, 0.08, "banner")
    letters.write(w, "THE ROYAL", 0.85, w.len / 2, 28.65, "ink", 0.11)


def ward_red(w):
    w.flat(0, w.len, 7.5, TOP, "red")
    for k, z in enumerate(FLOORS):
        w.flat(0, w.len, z - 0.28, z + 0.02, "pale", 0.02)
        head = z + (2.85 if k == 5 else 2.45)
        rows = [(1.2, 2.5, 2), (6.3, 8.9, 3)]
        if k == 5:
            rows += [(10.3, 15.6, 4)]
        elif k == 4:
            rows += [(10.2, 11.7, 2), (13.0, 15.6, 3)]
        for a, b, n in rows:
            w.cased(a, b, z + 0.55, head, n, 0.3)
    w.slab(0, w.len, 27.95, 28.25, 0.12, "cap")
    w.slab(0, w.len, 28.25, TOP + 0.1, 0.35, "cap")


def wing(w, plan, z1=WING, floors=FLOORS[:4]):
    """Grey and white panels between dark stripes: `plan` = [(from, to, wall, [windows],
    balcony)]"""
    for a, b, wall, panes, out in plan:
        w.flat(a, b, floors[0], floors[1] - 0.2, "navy" if wall == "navy" else "smoke")
        w.flat(a, b, floors[1] - 0.2, z1, wall)
        for z in floors:
            for p, q, n in panes:
                w.win(p, q, z + 0.65, z + 2.6, n, 0.32)
            if out:
                w.doors(out[0] + 0.3, out[1] - 0.3, z)
                if z > floors[0]:
                    w.balcony(*out, z, 1.2, "pale", "rail", 0.34)
        if wall != "navy":
            for z in floors[1:]:
                w.flat(a, b, z - 0.25, z, "pale", 0.02)
    w.slab(0, w.len, z1 - 0.35, z1 + 0.05, 0.22, "cap")


def ward_wing(w):  # from d 20.4 to 77.2
    d = 20.4
    q = lambda *v: tuple(x - d for x in v)  # noqa: E731
    wing(w, [
        (*q(20.4, 26.6), "navy", [], q(22.4, 26.0)),
        (*q(26.6, 35.6), "grey", [(*q(26.9, 28.4), 2), (*q(29.0, 31.6), 3), (*q(33.3, 34.9), 2)],
         None),
        (*q(35.6, 41.8), "navy", [], q(37.8, 41.2)),
        (*q(41.8, 57.0), "grey", [(*q(42.8, 45.0), 3), (*q(47.6, 49.4), 2), (*q(51.4, 53.3), 2),
                                  (*q(54.4, 56.4), 2)], None),
        (*q(57.0, 62.0), "navy", [], q(58.2, 61.6)),
        (*q(62.0, 70.4), "grey", [(*q(64.0, 65.8), 2)], None),
        # the slate corner to Farrand Street; its width read off the photograph's far end
        (*q(70.4, 77.2), "navy", [(*q(71.3, 73.0), 2)], None),
    ])  # fmt: skip


def bay(m, k):
    """One of the three bays of six floors on the avenue: boards between piers of black brick."""
    s0, s1 = BAYS[k]
    f, b = -0.15, 1.2
    ring = [spot(s1, f), spot(s0, f), spot(s0, b), spot(s1, b)][::1]
    w = Face(m, ring[0], ring[1], LOW, MATS)
    at = lambda s: s1 - s  # noqa: E731
    pier = 1.75
    for a, c in ((0, pier), (w.len - pier, w.len)):
        w.flat(a, c, -1, 20.0, "black", 0.2)
        w.slab(a, c, 20.0, 21.25, 0.24, "cream")
        for s in (a, c):
            face = [w.at(s, -1), w.at(s, -1, 0.2), w.at(s, 20, 0.2), w.at(s, 20)]
            m.poly(face if s == a else face[::-1], MATS["black"])
    w.flat(pier, w.len - pier, 3.9, 21.0, "board")
    w.flat(pier, w.len - pier, -1, 3.9, "black")
    w.slab(pier, w.len - pier, 3.7, 4.1, 0.1, "band")
    for a, c, n in PANES[k]:
        for z in (3.95, *FLOORS[:4]):
            w.win(at(c), at(a), z + 0.85, z + 2.75, n, 0.3)
    mid = w.len / 2
    for a, c in ((pier + 0.3, mid - 0.25), (mid + 0.25, w.len - pier - 0.3)):
        w.win(a, c, 0.95 if k == 0 else 1.15, 3.5, 3, 0.75)
    for p, q in ((1, 2), (3, 0)):
        side = Face(m, ring[p], ring[q], LOW, MATS)
        side.flat(-0.2 if p == 1 else 0, side.len + (0.2 if p == 3 else 0), -1, 20.0, "black")
        side.flat(-0.2 if p == 1 else 0, side.len + (0.2 if p == 3 else 0), 20.0, 21.2, "cream")
    cap(m, ring, LOW + 21.2, LOW + 21.65, 0.4, MATS["cap"])
    m.poly([(*q, LOW + 21.6) for q in ring], ROOF)


def link(w, z=1.0, sign=None):
    """The base between two bays: black brick, a cream cap, a canopy over the way in."""
    n = w.len
    w.flat(0, n, -1, 7.7, "black")
    w.slab(0, n, 7.7, 9.0, 0.12, "cream")
    w.slab(0, n, 8.8, 9.05, 0.2, "cap")
    half = n * 0.44
    w.win(0.35, half, 4.75, 6.85, 2, 0.3)
    w.win(half + 0.45, n - 0.35, 4.75, 6.85, 3, 0.3)
    w.win(0.4, n - 0.4, z, 3.55, 5, 0.78)
    w.slab(0.1, n - 0.1, 3.7, 4.05, 1.5, "iron")
    if sign:
        letters.write(w, sign, 0.42, n / 2, 4.1, "ink", 1.45)


def base_end(w):
    """The end by the neighbour: narrow windows over the garage gate; from s 61.7 to 50.2."""
    n = w.len
    w.pierced(-1, 7.7, [(3.0, 9.4, -1, 4.0)], "black", 4.0)
    w.slab(0, n, 7.7, 9.0, 0.12, "cream")
    w.slab(0, n, 8.8, 9.05, 0.2, "cap")
    for s in (2.1, 5.6, 9.0):
        w.win(s, s + 1.5, 4.95, 6.9, 2, 0.3)


def shopface(w, rows):
    """The two floors of the corner: panes in black brick with red panels over them."""
    w.flat(0, w.len, -1, 7.7, "black")
    w.slab(0, w.len, 3.6, 3.85, 0.05, "band")
    w.slab(0, w.len, 7.6, 9.05, 0.12, "cream")
    w.slab(0, w.len, 8.85, 9.15, 0.22, "cap")
    for a, b, n in rows:
        w.win(a, b, 4.0, 6.65, n, 0.22)
        w.flat(a, b, 6.65, 7.45, "orange", 0.03)
        w.win(a, b, 0.9, 3.4, n, 0.8)


def house_row(w):
    """The row houses of two floors along Ward Street, a garage between them; from d 14.1 on."""
    d = 14.1
    fronts = [(14.1, 21.0), (21.8, 28.2), (29.0, 36.6), (46.8, 55.6), (56.4, 64.4), (65.2, 72.4),
              (73.2, d + w.len)]  # fmt: skip
    w.flat(0, 36.6 - d, -1.2, 7.6, "grey", -0.7)
    w.flat(46.8 - d, w.len, -1.2, 7.6, "grey", -0.7)
    ends = [(0, 36.6 - d), (46.8 - d, w.len)]
    for a, b in ends:
        w.slab(a, b, 7.6, 8.4, 0.0, "pale", back=-0.75)
    for k, (a, b) in enumerate(fronts):
        a, b = a - d, b - d
        w.slab(a, b, -1.2, 8.1, 0.0, "brown", back=-0.7, under=False)
        w.slab(a - 0.1, b + 0.1, 8.0, 8.8, 0.22, "cap", back=-0.75)
        half = (b - a) / 2
        for s in (a + half * 0.55, a + half * 1.45):
            for z0, z1 in ((0.55, 3.0), (4.5, 6.65)):
                w.flat(s - 0.85, s + 0.85, z1, z1 + 0.22, "pale", 0.03)
                w.flat(s - 0.85, s + 0.85, z0 - 0.15, z0, "pale", 0.03)
                w.win(s - 0.75, s + 0.75, z0, z1, 2, 0.4)
        if k not in (2, 6):  # the doors stand in the joints
            w.flat(b + 0.02, b + 0.78, -0.4, 2.2, "frame", -0.66)
    g = w.part(36.6 - d, 46.8 - d, -0.35)
    mid = g.len / 2
    ways = [(0.5, mid - 0.35, -1.2, 3.1), (mid + 0.35, g.len - 0.5, -1.2, 3.1)]
    g.pierced(-1.2, 7.9, ways, "black", 5.0)
    g.slab(0, g.len, 6.85, 7.95, 0.08, "cream")
    g.slab(0, g.len, 7.95, 8.15, 0.16, "cap")
    for k in range(4):
        s = g.len * (k + 0.5) / 4
        g.win(s - 0.7, s + 0.7, 4.5, 6.75, 2, 0)
    g.slab(0, g.len, 8.85, 8.93, -0.05, "rail", back=-0.12)


def brick_front(w, a, b, rows):
    """One brick front of two floors: a pale foot, pale heads and sills, a cream cornice."""
    w.slab(a, b, -1.6, 8.1, 0.0, "brown", back=-0.9, under=False)
    w.slab(a, b, -1.6, 0.25, 0.06, "pale")
    w.slab(a - 0.1, b + 0.1, 8.0, 8.8, 0.22, "cream", back=-0.95)
    for s in rows:
        for z0, z1 in ((0.75, 2.95), (4.5, 6.65)):
            w.flat(s - 1.05, s + 1.05, z1, z1 + 0.22, "pale", 0.03)
            w.flat(s - 1.05, s + 1.05, z0 - 0.15, z0, "pale", 0.03)
            w.win(s - 0.95, s + 0.95, z0, z1, 2, 0.4)


def farrand_row(w, ground):
    """The houses of Farrand Street: brick fronts with two windows a floor, and between two of them
    a narrow strip of cream boards, set back, with the door. How many there are is UNVERIFIED."""
    n = max(1, round(w.len / 8.6))
    each, gap = w.len / n, 1.9
    w.flat(0, w.len, -1.6, 7.6, "boards", -0.85)
    w.slab(0, w.len, 7.6, 8.4, -0.2, "cream", back=-0.95)
    for k in range(n):
        a, b = each * k + gap / 2, each * (k + 1) - gap / 2
        a, b = (0.0 if k == 0 else a), (w.len if k == n - 1 else b)
        brick_front(w, a, b, (a + (b - a) * 0.27, a + (b - a) * 0.73))
        if k == n - 1:
            continue
        s = each * (k + 1)
        foot = ground(*w.at(s, 0)[:2]) - w.low
        w.win(s - 0.5, s + 0.5, 4.5, 6.4, 1, 0.4, out=-0.8)
        w.flat(s - 0.8, s + 0.8, foot + 0.8, foot + 3.3, "rail", -0.8)
        w.flat(s - 0.5, s + 0.5, foot + 0.8, foot + 3.0, "oak", -0.77)
        for q in range(4):
            top = foot + 0.8 - 0.2 * q
            w.slab(s - 0.8, s + 0.8, foot - 0.3, top, 0.3 * q - 0.05, "pale", back=-0.9)
        for e in (s - 0.86, s + 0.86):
            w.slab(e - 0.03, e + 0.03, foot + 1.0, foot + 1.06, 0.95, "iron", back=0.0)
            w.slab(e - 0.03, e + 0.03, foot + 0.55, foot + 0.6, 0.95, "iron", back=0.0)
            w.slab(e - 0.15, e + 0.15, foot - 0.3, foot + 1.0, 1.2, "pale", back=0.9)


def cut_corner(w):
    """The slanted corner to Ward Street: brick, with a box bay of pale stone on the upper floor."""
    n = w.len
    brick_front(w, 0, n, ())
    a, b = n * 0.14, n * 0.86
    w.win(a + 0.2, b - 0.2, 0.75, 2.95, 3, 0.4)
    w.slab(a, b, 3.9, 7.3, 0.6, "cream")
    w.win(a + 0.3, b - 0.3, 4.5, 6.65, 3, 0.4, out=0.63)


def low_row(w, ground):
    """Washington Street (UNVERIFIED): the houses' rhythm goes on, a door in every
    third joint."""
    w.flat(0, w.len, -1.6, 8.0, "brown")
    w.slab(0, w.len, 8.0, 8.8, 0.2, "cap")
    n = max(1, round(w.len / 3.6))
    for k in range(n):
        s = w.len * (k + 0.5) / n
        for z0, z1 in ((0.5, 2.9), (4.5, 6.6)):
            w.win(s - 0.8, s + 0.8, z0, z1, 2, 0.4)
            w.flat(s - 0.9, s + 0.9, z1, z1 + 0.22, "pale", 0.03)
        if k % 3 == 1 and k < n - 1:
            s = w.len * (k + 1) / n
            w.enter(s, ground, 1.05, "frame", solid=True)
            w.slab(s - 0.75, s + 0.75, 3.05, 3.2, 0.8, "iron")


def panels(w):
    """The wing where no photograph shows it (UNVERIFIED): grey fields and dark stripes by turns."""
    n = max(1, round(w.len / 9.0))
    each, plan = w.len / n, []
    if w.len < 5:
        w.flat(0, w.len, 7.4, WING, "navy")
        return
    for k in range(n):
        a = each * k
        plan.append(
            (
                a,
                a + each * 0.68,
                "grey",
                [
                    (a + each * 0.12, a + each * 0.32, 2),
                    (a + each * 0.42, a + each * 0.6, 2),
                ],
                None,
            )
        )
        plan.append((a + each * 0.68, a + each, "navy", [(a + each * 0.76, a + each * 0.93, 2)],
                     None))  # fmt: skip
    wing(w, plan)


def farrand_wing(w):
    """Farrand Street from Ward Street on, as the notes on a picture from the air have it: a slate
    corner with one narrow column of windows, then pale panels with double
    windows, slate again and a stack of balconies at the far end (the places UNVERIFIED)."""
    first = w.len > 25
    n = 6 if first else 4
    a, b = (3.8, w.len) if first else (0.0, w.len - 6.6)
    each = (b - a) / n
    panes = [(a + each * (k + 0.5) - 0.95, a + each * (k + 0.5) + 0.95, 2) for k in range(n)]
    plan = [(a, b, "grey", panes, None)]
    if first:
        plan.insert(0, (0, a, "navy", [(1.25, 2.55, 2)], None))
    else:
        plan += [(b, b + 2.4, "navy", [(b + 0.6, b + 1.9, 2)], None),
                 (b + 2.4, w.len, "navy", [], (b + 2.9, w.len - 0.3))]  # fmt: skip
    wing(w, plan)


def court(top, z0=11.3):
    floors = [z for z in (*FLOORS[1:], 99) if z >= z0 - 0.6 and z + 2.6 < top]

    def draw(w):
        grid(w, z0 - 0.2, top, floors, 5.0, 1.9, "wall")

    return draw


FARRAND = [(-182.6, -252.6), (-177.85, -295.0), (-174.3, -318.6), (-157.0, -324.4)]
CUT = [spot(-3.8, 78.0), (-196.41, -225.43)]  # the slanted corner to Ward Street
BASE = [spot(61.7, 0.3), spot(-3.8, 0.3), *CUT, *FARRAND, (-153.4, -306.6),
        (-143.7, -280.0), (-125.5, -270.6), (-126.6, -262.0), spot(61.7, 33.0)]  # fmt: skip


def footprint():
    return footprint_of(BASE)


def build(m, p):
    def go(ring, z0, z1, roof=ROOF, **more):
        return volume(m, LOW, ring, z0, z1, MATS, roof, **more)

    # the base: its walls to the streets, each with its own rhythm
    ends = [61.7, 50.2, 39.7, 33.2, 21.8, 16.4, 5.0, -3.8]
    front = [Face(m, spot(a, 0.3), spot(b, 0.3), LOW, MATS)
             for a, b in zip(ends, ends[1:], strict=False)]  # fmt: skip
    base_end(front[0])
    link(front[2], 0.8, "THE ROYAL")
    link(front[4], 0.95)
    shopface(front[6], [(2.0, 3.2, 1), (4.7, 7.5, 3)])
    for k, s, wide in ((2, 0.5, 2.1), (4, 0.5, 2.1), (6, 6.1 / front[6].len, 1.8)):
        front[k].enter(front[k].len * s, p.z, wide, "iron")  # UNVERIFIED: which pane opens
    for k in range(3):
        bay(m, k)
    ward = Face(m, spot(-3.8, 0.3), CUT[0], LOW, MATS)
    shopface(ward.part(0, 13.8), [(0.9, 3.4, 3), (4.3, 7.0, 3), (8.2, 9.4, 1)])
    ward.enter(11.6, p.z, 1.3, "iron")
    house_row(ward.part(13.8, ward.len))
    walls = [*CUT, *FARRAND, (-153.4, -306.6)]
    cut_corner(Face(m, *walls[:2], LOW, MATS))
    for a, b in zip(walls[1:4], walls[2:5], strict=True):
        farrand_row(Face(m, a, b, LOW, MATS), p.z)
    with m.inferred():
        for a, b in zip(walls[4:], walls[5:], strict=False):
            low_row(Face(m, a, b, LOW, MATS), p.z)
        for a, b in zip(BASE[8:], [*BASE[9:], BASE[0]], strict=False):
            w = Face(m, a, b, LOW, MATS)
            w.flat(0, w.len, -1, 12.3, "smoke")
        # the way between the terrace on the base and the court's deck
        for ring, z in (
            (BASE[:9], 7.5),
            (
                [
                    spot(22, 23),
                    spot(22, 57),
                    (-143.7, -280.0),
                    # fmt: skip
                    (-125.5, -270.6),
                    (-126.6, -262.0),
                    spot(61.7, 33),
                    spot(61.7, 9),
                ],
                11.4,
            ),
        ):
            for t in cdt(Polygon(ring)):
                m.poly([(*q, LOW + z) for q in t], DECK)
        # the hall of 19 m in the court
        go([(spot(52.6, 37.0), None), (spot(52.6, 54.5), False), (spot(68.4, 54.5), None),
            (spot(68.4, 37.0), None)], 11.3, 19.0)  # fmt: skip

    # the high part: tower, red wall on the avenue and on Ward Street, the court behind
    go([(spot(59.6, 1.2), avenue_red), (spot(16.8, 1.2), False), (spot(16.8, 6.0), False),
        (spot(0.0, 6.0), False), (spot(0.0, 12.1), ward_red), (spot(0.0, 28.5), False),
        (spot(22.5, 28.5), False), (spot(22.5, 24.0), False), (spot(36.5, 24.0), False),
        (spot(36.5, 34.0), False), (spot(59.6, 34.0), False)], 7.5, TOP, parapet=0.5)  # fmt: skip
    tower = go(
        [
            (spot(16.8, 0.9), tower_avenue),
            (spot(-1.2, 0.9), tower_ward),
            # fmt: skip
            (spot(-1.2, 12.1), False),
            (spot(16.8, 12.1), False),
        ],
        7.5,
        HIGH,
        parapet=1.2,
    )
    Face(m, spot(-1.2, 12.1), spot(0.0, 12.1), LOW, MATS).flat(0, 1.2, 7.5, HIGH, "white")
    for a, b in ((spot(0, 12.1), spot(16.8, 12.1)), (spot(16.8, 12.1), spot(16.8, 0.9))):
        w = Face(m, a, b, LOW, MATS)
        w.flat(0, w.len, 28.2, HIGH, "white")
    cap(m, tower, LOW + HIGH - 0.45, LOW + HIGH + 0.05, 0.75, MATS["cap"])
    back = [spot(0, 28.5), spot(22.5, 28.5), spot(22.5, 24), spot(36.5, 24), spot(36.5, 34),
            spot(59.6, 34), spot(59.6, 1.2)]  # fmt: skip
    with m.inferred():
        for k, (a, b) in enumerate(zip(back, back[1:], strict=False)):
            w = Face(m, a, b, LOW, MATS)
            if k == 0:
                w.flat(0, w.len, 21, TOP, "red")
            elif k == 5:  # the plain grey side to the neighbour (seen in the street, October 2026)
                w.flat(0, w.len, 7.8, TOP, "wall")
            else:
                court(TOP, 11.4)(w)
    # the wing of six floors
    wing_ring = [
        (spot(-1.0, 20.4), ward_wing), (spot(-1.0, 77.2), farrand_wing),
        (spot(26.0, 77.2), farrand_wing),
        ((-169.0, -268.0), panels), ((-170.7, -278.6), panels), ((-175.6, -281.9), panels),
        ((-174.3, -297.0), panels), ((-172.9, -316.0), panels), ((-159.4, -320.4), panels),
        ((-154.0, -306.6), court(WING, 7.6)), ((-153.3, -290.3), court(WING, 0)),
        ((-143.6, -284.8), court(WING, 0)), ((-145.8, -278.4), None),
        (spot(68.5, 60.0), None), (spot(68.5, 54.5), court(WING)), (spot(22.5, 54.5), court(WING)),
        (spot(22.5, 28.0), False), (spot(1.0, 28.0), False), (spot(1.0, 20.4), False),
    ]  # fmt: skip
    photo, rest = wing_ring[:1], wing_ring[1:]
    for (a, draw), (b, _) in zip(photo, rest, strict=False):
        draw(Face(m, a, b, LOW, MATS))
    Face(m, spot(1.0, 20.4), spot(-1.0, 20.4), LOW, MATS).flat(0, 2.0, 7.5, WING, "navy")
    with m.inferred():
        go([(photo[0][0], False), *rest], 7.4, WING, parapet=0.4)
        # stairs and plant on the roofs, from the scan
        u = ALONG
        m.box(spot(9, 15.5), u, (1.8, 3.6), LOW + 28.5, LOW + 32.8, MATS["grey"])
        m.box(spot(44.7, 8.0), u, (4.7, 3.3), LOW + 28.5, LOW + 32.6, MATS["grey"])
        m.box((-166.5, -274.0), u, (2.6, 2.4), LOW + 21.4, LOW + 23.4, MATS["grey"])
        for k in range(9):
            m.box(spot(9 + k * 6.3, 66), u, (1.0, 0.7), LOW + 21.3, LOW + 22.6, MATS["smoke"])
    # the glass rail of the terrace on the roof
    w = Face(m, spot(57, 2.6), spot(17.2, 2.6), LOW, MATS)
    w.flat(0, w.len, TOP, TOP + 0.75, "clear")
    w.slab(0, w.len, TOP + 0.75, TOP + 0.82, 0.05, "rail")
