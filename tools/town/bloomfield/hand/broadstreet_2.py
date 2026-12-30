"""Four houses near Broad Street and Belleville Avenue: the kit's houses from their looks
(looks/0_2.json), with what a look cannot say: the two steep pointed dormers of the shop house,
the shutters of its attic window, its timber terrace, the panes and panels of its black doors and
the white brick round its shop (SPIRES); the sign board that stands on the pent roof (BOARD); the
black roof of the closed porch, the black dormers, the black chimney, the round bed and the white
flagpole on the lawn (LAWN); and a flat top of its own colour within a shingled mansard (BAND).
All of it was seen in the street in October 2026; the pale flat top is from New Jersey's aerial
photograph of 2020.
UNVERIFIED: the sizes, the words on the board, and where on the lawn the bed and the pole stand."""

import math
from pathlib import Path

import garden
import houses
import looks
import sides
from facade import Wall
from shapely.geometry import Point

SPIRES, LAWN, BAND, BOARD = "s44_408", "s40_456", "1316392825", "s37_423"
IDS = {SPIRES, LAWN, BAND, BOARD}
TOP = ("concrete", "roof_b1abae", "#b1abae")
WHITE = ("metal", "trim_eceae4", "#eceae4")
BLACK = ("shingle", "roof_2e2f32", "#2e2f32")
TIMBER = looks.paint("#4a3a2e", "wood")
STONE = ("concrete", "trim_b9b4a8", "#b9b4a8")
BED, POLE = (57.6, 454.4), (57.6, 450.6)


class Spires(houses.House):
    """Dormers under steep pointed hips, with a pair of windows between small shutters."""

    def dormer(self, d, spec=None):
        x0, x1, y0, y1, s, _ = d
        p = next(q for q in self.solids if q.kind.startswith("ridge"))
        face = {"e": x1, "w": x0, "n": y1, "s": y0}[s]
        out = 1 if s in "en" else -1
        a, b = (y0, y1) if s in "ew" else (x0, x1)
        spot = lambda t, f: (f, t) if s in "ew" else (t, f)  # noqa: E731
        mid, foot = (a + b) / 2, p.z(*spot((a + b) / 2, face)) - 0.1
        eaves, peak = foot + 1.45, foot + 1.45 + 1.1 * (b - a)
        edge = {"e": p.x1, "w": p.x0, "n": p.y1, "s": p.y0}[s]
        reach = lambda z: edge - out * min(p.run_to(min(z, p.top()) - p.low), 5.0)  # noqa: E731
        self.face([(*spot(a, face), foot), (*spot(b, face), foot), (*spot(b, face), eaves),
                   (*spot(a, face), eaves)][:: 1 if s in "es" else -1],
                  "wall")  # fmt: skip
        for t, way in ((a, 1), (b, -1)):
            cheek = [
                (*spot(t, face), foot),
                (*spot(t, face), eaves),
                (*spot(t, reach(eaves)), eaves),
            ]
            wide = t - way * 0.16  # the roof stands out over the cheeks and the front
            low = eaves - 0.16 * 2.1
            tip = (*spot(mid, face - out * (b - a) / 2), peak)
            slope = [(*spot(wide, face + out * 0.16), low), tip,
                     (*spot(mid, reach(peak)), peak), (*spot(wide, reach(low)), low)]  # fmt: skip
            hip = [slope[0], (*spot(mid, face + out * 0.16), low), tip]
            board = [(x, y, z - 0.18) for x, y, z in hip[:2]] + hip[1::-1]
            for ring, mat in ((cheek, "wall"), (slope, "roof"), (hip, "roof"), (board, "trim")):
                self.face(ring, mat)
                self.face(ring[::-1], mat)
        c = self.xy(*spot(mid, face - out * (b - a) / 2))  # the finial
        self.m.box(c, self.u, (0.04, 0.04), self.low + peak - 0.1, self.low + peak + 0.5,
                   self.mats["trim"])  # fmt: skip
        ends = [self.xy(*spot(t, face)) for t in ((a, b) if s in "es" else (b, a))]
        w = Wall(self.m, *ends, self.mats)
        z = self.low + foot + 0.35
        sides.flat_window(w, w.len / 2, z, 0.95, 0.95, self.look, "pair")
        for t in (w.len / 2 - 0.82, w.len / 2 + 0.6):
            w.slab(t, t + 0.22, z - 0.03, z + 0.98, 0.05, "shutter")


    def attic(self, w, name, t0, z, eaves, peak, s):
        super().attic(w, name, t0, z, eaves, peak, s)
        lo, hi = self.extent[s]
        row = sides.row_of(self.look, name, "attic") if name == "right" else None
        for at, kind, more in row or []:
            m, half = lo + (hi - lo) * at - t0, more.get("w", 2.2) / 2 + 0.13
            foot = z + eaves + more.get("sill", 0.4)
            if kind == "triple" and half + 0.3 < m < w.len - half - 0.3:
                for a in (m - half - 0.3, m + half):
                    w.slab(a, a + 0.3, foot - 0.04, foot + more.get("h", 1.15) + 0.04, 0.05,
                           "shutter")  # fmt: skip


def front(h, more):
    """The outermost wall of the front, and where the look's shop lies on it."""
    s, q = h.head, h.look["shops"][0]
    lo, hi = h.extent[s]
    p = h.owner(s, lo + 0.3 * (hi - lo), 1)
    a, b = p.side(s)
    w, t0 = Wall(h.m, h.xy(*a), h.xy(*b), h.mats | more), h.line(p, s)[0]
    ends = [lo + (hi - lo) * q.get(k, d) - t0 for k, d in (("from", 0), ("to", 1))]
    return p, w, max(ends[0], 0.0), min(ends[1], w.len)


def shop(h):
    """The front of the shop house: white brick round the corners, bars and panels on its black
    doors, and a dark timber terrace with a gap before the middle one."""
    black = looks.paint("#1f2122", "metal")
    p, w, a, b = front(h, {"black": black, "panel": looks.paint("#33363a", "metal")})
    q = h.look["shops"][0]
    floor, recess = h.low + h.base, 0.12 + q["recess"]
    for name in ("left", "right"):
        c, d = p.side(h.side_named(name))
        v = Wall(h.m, h.xy(*c), h.xy(*d), {"brick": looks.material("brick", "#eceae3")})
        v.flat(0, v.len, floor, h.low + p.low - 0.05, "brick", 0.012)
    mid, last = a + (b - a) * q["doors"][0], a + (b - a) * q["stairs"][0]
    last = min(last, b - 0.75)
    z0, z1, out = floor + 0.25, floor + 2.06, 0.03 - recess
    w.flat(mid - 0.015, mid + 0.015, z0, z1, "black", out)
    for k in (1, 2, 3):
        z = z0 + (z1 - z0) * k / 4
        w.flat(mid - 0.41, mid + 0.41, z - 0.015, z + 0.015, "black", out)
    for s in (last - 0.37, last + 0.05):
        for low, high in ((0.2, 0.9), (1.05, 1.95)):
            w.slab(s, s + 0.32, floor + low, floor + high, 0.0 - q.get("deep", 0.19), "panel",
                   back=-0.22)  # fmt: skip
    deep, first, end, gap = 1.2, a + 0.12, last - 0.62, 0.58
    deck = floor - 0.03

    def beam(s0, s1, o0, o1, low, high):
        c = w.at((s0 + s1) / 2, 0, (o0 + o1) / 2)[:2]
        h.m.box(c, w.u, ((s1 - s0) / 2, (o1 - o0) / 2), low, high, TIMBER, bottom=True)

    foot = min(h.ground(*w.at(s, 0, deep)[:2]) for s in (first, mid, end)) - 0.1
    beam(first, end, 0.0, deep, foot, deck)
    step = h.ground(*w.at(mid, 0, deep + 0.15)[:2])
    if deck - step > 0.2:
        beam(mid - gap, mid + gap, deep, deep + 0.3, step - 0.1, (deck + step) / 2)
    boards = [(k * 0.17 + 0.1, k * 0.17 + 0.25) for k in range(5)]
    for s0, s1 in ((first, mid - gap), (mid + gap, end)):
        n = max(1, round((s1 - s0) / 1.5))
        for k in range(n + 1):
            s = s0 + 0.04 + (s1 - s0 - 0.08) * k / n
            beam(s - 0.04, s + 0.04, deep - 0.08, deep, deck, deck + 0.98)
        for low, high in boards:
            beam(s0 + 0.08, s1 - 0.08, deep - 0.055, deep - 0.025, deck + low, deck + high)
        beam(s0, s1, deep - 0.1, deep + 0.02, deck + 0.95, deck + 1.0)
    for s in (first, end - 0.08):  # back to the wall at both ends
        for low, high in boards:
            beam(s + 0.025, s + 0.055, 0.02, deep - 0.08, deck + low, deck + high)
        beam(s - 0.02, s + 0.1, 0.02, deep - 0.08, deck + 0.95, deck + 1.0)


def board(h):
    """The long white sign board, upright on the slope of the pent roof; its words are not drawn."""
    _, w, a, b = front(h, {})
    q = h.look["pents"][0]
    z = h.low + q["z"] + q["rise"] * (1 - 0.48 / q["deep"])
    h.m.box(w.at((a + b) / 2, 0, 0.45)[:2], w.u, ((b - a) / 2 - 0.2, 0.03), z - 0.02, z + 0.5,
            looks.paint("#eceae3"), bottom=True)  # fmt: skip


class Band(houses.House):
    """A mansard whose flat top has not the colour of its slopes."""

    def roof(self, p):
        super().roof(p)
        if p.kind == "mansard":
            z = p.top() + 0.03
            k = 1.0
            self.face([(p.x0 + k, p.y0 + k, z), (p.x1 - k, p.y0 + k, z), (p.x1 - k, p.y1 - k, z),
                       (p.x0 + k, p.y1 - k, z)], "top")  # fmt: skip


class Porch(houses.House):
    """A closed porch, a low room before the front, of which the roof is darker than the house's,
    and black dormers on the left slope."""

    def dormer(self, d, spec=None):
        old = self.mats
        if d[4] == self.side_named("left"):
            self.mats = old | {"wall": looks.material("siding", "#26272a"), "roof": BLACK}
        super().dormer(d, spec)
        self.mats = old

    def roof(self, p):
        old = self.mats
        if p.kind == "shed_w":
            self.mats = old | {"roof": BLACK}
        super().roof(p)
        self.mats = old


def lawn(m, p):
    ring = lambda r: garden.ring_of(BED, r)  # noqa: E731
    z = p.z(*BED)
    m.prism(ring(1.35), z - 0.2, z + 0.14, STONE)
    m.prism(ring(1.2), z - 0.2, z + 0.18, garden.MULCH)
    for k in range(7):
        t = math.tau * k / 6
        r = 0.78 if k < 6 else 0.0
        garden.bush(m, (BED[0] + r * math.cos(t), BED[1] + r * math.sin(t)), z + 0.15, 0.26, 0.4)
    z = p.z(*POLE)
    for r, z0, z1 in ((0.14, -0.2, 0.25), (0.055, 0.25, 8.0), (0.1, 8.0, 8.14)):
        m.prism(garden.ring_of(POLE, r), z + z0, z + z1, WHITE)


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        known = table[b["id"]]
        kind = {SPIRES: Spires, BAND: Band, LAWN: Porch}.get(b["id"], houses.House)
        b = looks.shaped(b, known)
        mats = looks.home_mats(b, known) | {"top": TOP}
        if b["id"] == LAWN:
            mats["chimney"] = looks.material("brick", "#303134")
        if b["id"] == BAND:  # its slopes are a whole storey high, more than the kit's form has
            b = b | {"parts": [[*b["parts"][0][:4], "mansard", 3.75, 3.6]]}
        h = kind(m, b, mats, p.z, lambda x, y: road.distance(Point(x, y)))
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(p.own.detail(Point(b["at"])))
        if h.doorway:
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
        if b["id"] in (SPIRES, BOARD):
            {SPIRES: shop, BOARD: board}[b["id"]](h)
        if b["id"] == LAWN:
            with m.inferred():
                lawn(m, p)
