"""Houses that the kit builds from their looks (looks/-4_-4.json), each with the one thing that a
look cannot say: a porch let into the wall under a large gable, with rough stone beside it; two
garage doors in a high base and a low street wall with a brick top; windows round the upper floor
of a double porch; an upper floor that stands out a little. Seen in the street, view of 2024.
UNVERIFIED: all sizes."""

from pathlib import Path

import houses
import looks
import sides
from facade import Wall
from shapely.geometry import Point, Polygon

RECESS, GARAGES, JUT = "s-633_-527", "s-585_-502", "s-579_-487"
GLAZED = {"s-547_-540": None, "s-586_-549": ["stucco", "#cb9f8c"]}  # the colour under the panes
IDS = (RECESS, GARAGES, JUT, *GLAZED)
STONE = looks.material("fieldstone", "#7d6656")
BACK = {"s": "n", "n": "s", "e": "w", "w": "e"}


class House(houses.House):
    """A house of the kit; the one with the recess has the wall under its gable of its own."""

    def wall(self, p, s, ends, against, detail):
        gable = self.row["id"] == RECESS and s == self.head and p.kind == "ridge_x"
        if gable and not against:
            self.recess(p, s, ends, detail)
        else:
            super().wall(p, s, ends, against, detail)

    def recess(self, p, s, ends, detail, half=1.75, deep=1.9):
        """Rough stone at the left, the porch let in before the door, plaster at the right."""
        w, z = Wall(self.m, self.xy(*ends[0]), self.xy(*ends[1]), self.mats), self.low
        t0, z0, z1 = self.line(p, s)[0], z + self.base, z + p.low
        foot = min(self.ground(*q) for q in (w.at(0, 0)[:2], w.at(w.len, 0)[:2])) - 0.3
        top, mid = p.top(), p.ridge(*ends)
        paint = self.paint(self.look["walls"]["gable"])
        self.m.poly([w.at(0, z1), w.at(w.len, z1), (*self.xy(*mid), z + top)], paint)
        self.attic(w, "front", t0, z, p.low, top, s)
        w.flat(0, w.len, foot, z0, "base")
        door = min(self.doors.values()) - t0
        a, b, head = door - half, min(door + half, w.len - 0.25), z1 - 0.45
        row = self.row_on(p, s, "front", 1, t0, w.len)
        for c, d, mat in ((0, a, STONE), (b, w.len, self.mats["wall"])):
            v = Wall(self.m, w.at(c, 0)[:2], w.at(d, 0)[:2], self.mats | {"wall": mat})
            here = [(q - c, k, more) for q, k, more in row if c < q < d and k not in sides.DOORS]
            sides.strip(v, z0, z1, here, self.look, detail)
        w.flat(a, b, head, z1, "casing")
        self.m.poly([w.at(a, z0), w.at(b, z0), w.at(b, z0, -deep), w.at(a, z0, -deep)],
                    self.mats["floor"])  # fmt: skip
        self.m.poly([w.at(a, head, -deep), w.at(b, head, -deep), w.at(b, head), w.at(a, head)],
                    self.mats["casing"])  # fmt: skip
        cheek = [w.at(a, z0), w.at(a, z0, -deep), w.at(a, head, -deep), w.at(a, head)]
        self.m.poly(cheek, STONE)
        cheek = [w.at(b, z0, -deep), w.at(b, z0), w.at(b, head), w.at(b, head, -deep)]
        self.m.poly(cheek, self.mats["wall"])
        v = Wall(self.m, w.at(a, 0, -deep)[:2], w.at(b, 0, -deep)[:2], self.mats)
        sides.strip(v, z0, head, [(door - a, "door", {"light": 0.3})], self.look, detail)
        for t in (a + 0.12, b - 0.12):  # the white posts
            self.m.box(w.at(t, 0, -0.12)[:2], w.u, (0.1, 0.1), z0, head, self.mats["casing"])
        self.doorway = [w.at(t, 0)[:2] for t in (0, w.len, door)]


def front(h):
    p = h.main
    a, b = p.side(h.head)
    return Wall(h.m, h.xy(*a), h.xy(*b), h.mats)


def garages(h, detail, wide=2.35, high=1.95):
    w = front(h)
    w.mats = w.mats | {"line": looks.paint("#8f918f", "metal")}
    for s in (1.55, 4.25):
        a, b = s - wide / 2, s + wide / 2
        z = max(h.ground(*w.at(t, 0, 0.3)[:2]) for t in (a, b)) + 0.02
        top = min(z + high, h.low + h.base - 0.06)
        w.slab(a - 0.1, b + 0.1, z - 0.3, top + 0.1, 0.06, "trim")
        w.flat(a, b, z, top, "garage", 0.075)
        for k in (1, 2, 3):
            y = z + (top - z) * k / 4
            w.flat(a, b, y - 0.012, y + 0.012, "line", 0.08)
    out, white = 6.6, looks.paint("#eeede8")  # the low wall at the street, right of the drive
    for a, b in ((7.9, w.len + 1.0),):
        n = max(1, round((b - a) / 1.5))
        for k in range(n):
            c, d = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
            q = w.at((c + d) / 2, 0, out)[:2]
            z = h.ground(*q)
            h.m.box(q, w.u, ((d - c) / 2, 0.12), z - 0.3, z + 0.5, white)
            h.m.box(q, w.u, ((d - c) / 2, 0.15), z + 0.5, z + 0.6, h.mats["base"])


def jut(h, detail, out=0.26):
    """The upper floor before the lower one, up under the eaves."""
    w, p = front(h), h.main
    z0, z1 = h.low + h.base + h.storey(p), h.low + p.low - houses.EDGE
    v = Wall(h.m, w.at(0, 0, out)[:2], w.at(w.len, 0, out)[:2], h.mats)
    row = h.row_on(p, h.head, "front", 2, h.line(p, h.head)[0], w.len)
    sides.strip(v, z0, z1, row, h.look, detail)
    for t, far in ((0, 0), (w.len, 1)):
        ring = [w.at(t, z0), w.at(t, z0, out), w.at(t, z1, out), w.at(t, z1)]
        h.m.poly(ring if far == 0 else ring[::-1], h.mats["wall"])
    h.m.poly([w.at(0, z0), w.at(w.len, z0), w.at(w.len, z0, out), w.at(0, z0, out)],
             h.mats["trim"])  # fmt: skip


def glazed(h, detail):
    """Panes or screens between the posts of the upper floor of a double porch."""
    p, s = next(q for q in h.parts if q not in h.solids), h.head
    i = dict.fromkeys("senw", 0.25) | {BACK[s]: 0.0}
    x0, x1, y0, y1 = p.x0 + i["w"], p.x1 - i["e"], p.y0 + i["s"], p.y1 - i["n"]
    line = {"s": ((x0, y0), (x1, y0)), "e": ((x1, y0), (x1, y1)), "n": ((x1, y1), (x0, y1)),
            "w": ((x0, y1), (x0, y0))}  # fmt: skip
    z0, z1 = h.low + h.base + h.storey(None), h.low + p.low - 0.1
    own = GLAZED[h.row["id"]]
    under = h.paint(own) if own else h.mats["trim"]
    for side in "senw":
        if side == BACK[s]:
            continue
        a, b = line[side]
        w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats | {"wall": h.mats["trim"], "under": under})
        n = max(1, round(w.len / 1.5))
        each = w.len / n
        more = {"w": each - 0.34, "h": min(1.45, z1 - z0 - 1.05), "sill": 0.85}
        row = [(each * (k + 0.5), "sash", more) for k in range(n)]
        sides.strip(w, z0, z1, row, h.look | {"shut": False}, 1)
        w.flat(0, w.len, z0, z0 + 0.72, "under", 0.02)


MADE = {GARAGES: garages, JUT: jut} | dict.fromkeys(GLAZED, glazed)


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        known = table[b["id"]]
        h = House(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
        detail = p.own.detail(Polygon(b["body"][0][0]))
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(detail)
        if detail and b["id"] in MADE:
            with m.inferred():
                MADE[b["id"]](h, detail)
        if h.doorway:
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
