"""Three houses near Broad Street and Belleville Avenue: the kit's houses from their looks
(looks/0_2.json), with what a look cannot say: the two steep pointed dormers of the shop house
(SPIRES); the black roof of the closed porch, the black chimney, the round bed and the white
flagpole on the lawn (LAWN); and a flat top of its own colour within a shingled mansard (BAND).
All of it was seen in the street in October 2026; the pale flat top is from New Jersey's aerial
photograph of 2020.
UNVERIFIED: the sizes, and where on the lawn the bed and the pole stand."""

import math
from pathlib import Path

import garden
import houses
import looks
import sides
from facade import Wall
from shapely.geometry import Point

SPIRES, LAWN, BAND = "s44_408", "s40_456", "1316392825"
IDS = {SPIRES, LAWN, BAND}
TOP = ("concrete", "roof_b1abae", "#b1abae")
WHITE = ("metal", "trim_eceae4", "#eceae4")
BLACK = ("shingle", "roof_2e2f32", "#2e2f32")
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
    """A closed porch, a low room before the front, of which the roof is darker than the house's."""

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
        known, kind = table[b["id"]], {SPIRES: Spires, BAND: Band, LAWN: Porch}[b["id"]]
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
        if b["id"] == LAWN:
            with m.inferred():
                lawn(m, p)
