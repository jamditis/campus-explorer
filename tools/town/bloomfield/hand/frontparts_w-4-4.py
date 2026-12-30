"""Houses that the kit builds from their looks (looks/-4_-4.json), each with the one thing that a
look cannot say: a porch let into the wall under a large gable, with rough stone beside it; two
garage doors in a high base and a low street wall with a brick top; windows round the upper floor
of a double porch; an upper floor that stands out a little; a wide eave; white lattice under a
porch; a striped awning as the roof of a porch; a screened porch; the wires of a chain fence;
evergreens and clipped trees before a front; shutters at an attic window. Seen in the
street, view of 2024.
UNVERIFIED: all sizes, the awning's second colour, and where each plant stands."""

import math
from pathlib import Path

import garden
import houses
import looks
import porches as fore
import sides
from facade import Wall
from shapely.geometry import Point, Polygon

RECESS, GARAGES, JUT = "s-633_-527", "s-585_-502", "s-579_-487"
GLAZED = {"s-547_-540": None, "s-586_-549": ["stucco", "#cb9f8c"]}  # the colour under the panes
AWNING, SCREENED, FENCED = "s-584_-539", "s-617_-501", "s-538_-484"
CONES, SHUTTERED = "s-547_-511", "s-542_-496"
LATTICED = ("s-548_-527", "s-605_-483")
IDS = (RECESS, GARAGES, JUT, *GLAZED, AWNING, SCREENED, FENCED, CONES, SHUTTERED, *LATTICED)
MORE_EAVE = 0.35  # metres beyond the usual eave
EVERGREEN = ("grass", "BF_shrub_mass", "#2f4a2c")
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
    # the low wall at the edge of the lawn, right of the stair
    out, white = 4.3, looks.paint("#eeede8")
    a, b = h.groups[0][0] - h.line(h.main, h.head)[0] + 1.6, w.len + 1.4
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


def open_sides(h):
    """The porch before the front, and its open sides {side: (from, to)} in the house's frame."""
    p, s = next(q for q in h.parts if q not in h.solids), h.head
    i = dict.fromkeys("senw", 0.25) | {BACK[s]: 0.0}
    x0, x1, y0, y1 = p.x0 + i["w"], p.x1 - i["e"], p.y0 + i["s"], p.y1 - i["n"]
    line = {"s": ((x0, y0), (x1, y0)), "e": ((x1, y0), (x1, y1)), "n": ((x1, y1), (x0, y1)),
            "w": ((x0, y1), (x0, y0))}  # fmt: skip
    return p, {k: v for k, v in line.items() if k != BACK[s]}


def glazed(h, detail):
    """Panes or screens between the posts of the upper floor of a double porch."""
    p, line = open_sides(h)
    z0, z1 = h.low + h.base + h.storey(None), h.low + p.low - 0.1
    own = GLAZED[h.row["id"]]
    under = h.paint(own) if own else h.mats["trim"]
    for a, b in line.values():
        w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats | {"wall": h.mats["trim"], "under": under})
        n = max(1, round(w.len / 1.5))
        each = w.len / n
        more = {"w": each - 0.34, "h": min(1.45, z1 - z0 - 1.05), "sill": 0.85}
        row = [(each * (k + 0.5), "sash", more) for k in range(n)]
        sides.strip(w, z0, z1, row, h.look | {"shut": False}, 1)
        w.flat(0, w.len, z0, z0 + 0.72, "under", 0.02)


def lattice(h, detail, step=0.3, wide=0.022):
    """Crossed white laths before the dark under a porch, in a white frame."""
    top, dark = h.low + h.base - 0.12, looks.paint("#34332f", "wood")
    for a, b in open_sides(h)[1].values():
        w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats | {"dark": dark})
        foot = min(h.ground(*w.at(t, 0)[:2]) for t in (0, w.len)) - 0.1
        high = top - foot
        w.flat(0, w.len, foot, top, "dark", 0.01)
        for lean in (1, -1):
            for k in range(int((w.len + high) / step) + 1):
                base = k * step - high if lean > 0 else w.len + high - k * step
                u, v = sorted(min(max((e - base) * lean, 0.0), high) for e in (0.0, w.len))
                if v - u < 0.1:
                    continue
                s, t, o = base + lean * u, base + lean * v, 0.016 if lean > 0 else 0.022
                ring = [(s - wide, u), (s + wide, u), (t + wide, v), (t - wide, v)]
                h.m.poly([w.at(min(max(q, 0.0), w.len), foot + z, o) for q, z in ring],
                         h.mats["trim"])  # fmt: skip
        w.flat(0, w.len, top - 0.09, top, "trim", 0.03)
        for s in (0.0, w.len - 0.1):
            w.flat(s, s + 0.1, foot, top, "trim", 0.03)


def awning(h, detail, step=0.27):
    """The sloping roof of the porch is the awning: stripes on it and on its valance, plain ends."""
    lattice(h, detail)
    p = open_sides(h)[0]
    a, b = p.side(h.head, inset=False)
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
    deep = p.x1 - p.x0 if h.head in "ew" else p.y1 - p.y0
    z, rise = h.low + p.low + 0.015, p.rise * deep
    cloth, stripe = looks.paint("#f4f3ee", "plaster"), looks.paint("#a9bfb0", "plaster")
    n = 2 * round(w.len / step / 2) + 1
    for k in range(n):
        c, d, mat = w.len * k / n, w.len * (k + 1) / n, stripe if k % 2 else cloth
        h.m.poly([w.at(c, z, 0.02), w.at(d, z, 0.02), w.at(d, z + rise, -deep),
                  w.at(c, z + rise, -deep)], mat)  # fmt: skip
        hem = [w.at(c, z - 0.32, 0.02), w.at(d, z - 0.32, 0.02), w.at(d, z, 0.02), w.at(c, z, 0.02)]
        h.m.poly(hem, mat)
        h.m.poly(hem[::-1], mat)
    for s in (-0.015, w.len + 0.015):
        end = [w.at(s, z - 0.25, 0.02), w.at(s, z, 0.02), w.at(s, z + rise, -deep),
               w.at(s, z - 0.25, -deep)]  # fmt: skip
        h.m.poly(end, cloth)
        h.m.poly(end[::-1], cloth)


def screened(h, detail):
    """Fly screens in slender white frames between the posts, and a glazed white door."""
    lattice(h, detail)
    p, line = open_sides(h)
    wire = looks.paint("#5b605f", "metal")
    z0 = h.low + h.base
    for s, (a, b) in line.items():
        w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats | {"wire": wire})
        heads = [h.low + p.z(*q) - 0.32 for q in (a, b)]
        head, back = min(heads), 0.14
        door = None
        if s == h.head:
            door = h.groups[0][0] - h.sign(s) * a[0 if s in "sn" else 1]
            v = Wall(h.m, w.at(door - 0.6, 0, -0.1)[:2], w.at(door + 0.6, 0, -0.1)[:2], h.mats)
            v.slab(0.08, 1.12, z0, z0 + 2.2, 0.05, "trim", back=-0.03)
            v.flat(0.15, 1.05, z0 + 0.03, z0 + 2.1, "door", 0.06)
            v.flat(0.28, 0.92, z0 + 0.65, z0 + 1.95, "glass", 0.07)
        n = round(w.len / 0.9)
        for k in range(1, n):  # upright frames
            t = w.len * k / n
            if door is None or abs(t - door) > 0.95:
                w.slab(
                    t - 0.025, t + 0.025, z0 + 0.72, head, 0.02 - back, "trim", back=-0.03 - back
                )
        for k in range(1, 12):  # the screen itself: wires so thin that the porch stays light
            y = z0 + 0.75 + (head - z0 - 0.75) * k / 12
            runs = [(0.0, w.len)] if door is None else [(0.0, door - 0.55), (door + 0.55, w.len)]
            for c, d in runs:
                if d - c > 0.1:
                    w.slab(c, d, y, y + 0.008, -back, "wire", back=-0.01 - back)


def wires(h, detail):
    """The wires of the chain fence at the street."""
    for q in h.look["fences"]:
        if q["kind"] != "chain":
            continue
        s = h.side_named(q["side"])
        (lo, hi), over, high = h.extent[s], q.get("over", 1.5), q["high"]
        wall = h.wall_line(h.owner(s, (lo + hi) / 2, 1), s) + sum(fore.OUT[s]) * q["out"]
        a = lo + (hi - lo) * q["from"] if "from" in q else lo - over
        b = lo + (hi - lo) * q["to"] if "to" in q else hi + over
        gate = lo + (hi - lo) * q["gate"] if "gate" in q else None
        runs = [(a, b)] if gate is None else [(a, gate - 0.7), (gate + 0.7, b)]
        mat = h.solid("#8f9496", "chain")
        for c, d in runs:
            ends = [(h.sign(s) * t, wall) if s in "sn" else (wall, h.sign(s) * t) for t in (c, d)]
            w = Wall(h.m, h.xy(*ends[0]), h.xy(*ends[1]), h.mats | {"fence": mat})
            floor = lambda t, w=w: h.ground(*w.at(t, 0)[:2])  # noqa: E731
            tall = high - 0.12
            for lean in (1, -1):
                for k in range(int((w.len + tall) / 0.17) + 1):
                    base = k * 0.17 - tall if lean > 0 else w.len + tall - k * 0.17
                    u, v = sorted(min(max((e - base) * lean, 0.0), tall) for e in (0.0, w.len))
                    if v - u < 0.05:
                        continue
                    e, f = base + lean * u, base + lean * v
                    ring = [
                        w.at(e - 0.006, floor(e) + 0.05 + u),
                        w.at(e + 0.006, floor(e) + 0.05 + u),
                        w.at(f + 0.006, floor(f) + 0.05 + v),
                        w.at(f - 0.006, floor(f) + 0.05 + v),
                    ]
                    h.m.poly(ring, mat)
                    h.m.poly(ring[::-1], mat)


def planted(h, share, out):
    """A place before the front, `share` of its width from the left, and the ground there."""
    w = front(h)
    q = w.at(w.len * share, 0, out)[:2]
    return q, h.ground(*q)


def cones(h, detail):
    """Four evergreens cut as cones between the hedge and the house."""
    for share in (0.0, 0.17, 0.34, 0.98):
        q, z = planted(h, share, 3.35)
        garden.cypress(h.m, q, z - 0.05, 0.45, 1.6, EVERGREEN, 12, 14)


def clipped(h, detail):
    """The upper floor that stands out, two round clipped trees left of the door, low bushes."""
    jut(h, detail)
    trunk = looks.paint("#5d4a3a", "wood")
    for share in (0.05, 0.38):
        q, z = planted(h, share, 1.6)
        h.m.box(q, h.u, (0.05, 0.05), z - 0.2, z + 1.1, trunk)
        garden.bush(h.m, q, z + 0.75, 0.62, 1.2, EVERGREEN)
    for share in (0.13, 0.21, 0.29, 0.7, 0.79, 0.88):
        q, z = planted(h, share, 0.95)
        garden.bush(h.m, q, z - 0.05, 0.42, 0.65 + 0.1 * math.sin(share * 40))


def attic_shutters(h, detail, wide=0.34):
    """Shutters beside the small window in the gable, which the kit draws bare."""
    w = front(h)
    at, _, more = h.look["windows"]["front"]["attic"][0]
    z = h.low + h.main.low + more["sill"]
    for side in (-1, 1):
        c = w.len * at + side * (more["w"] / 2 + 0.1 + wide / 2)
        w.slab(c - wide / 2, c + wide / 2, z - 0.05, z + more["h"] + 0.05, 0.05, "shutter")


MADE = {
    GARAGES: garages,
    JUT: clipped,
    AWNING: awning,
    SCREENED: screened,
    FENCED: wires,
    CONES: cones,
    SHUTTERED: attic_shutters,
    **dict.fromkeys(LATTICED, lattice),
    **dict.fromkeys(GLAZED, glazed),
}


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        known = table[b["id"]]
        h = House(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
        detail = p.own.detail(Polygon(b["body"][0][0]))
        if b["id"] == GARAGES:
            for q in h.parts:
                q.over = {s: q.over[s] + MORE_EAVE for s in "senw"}
                q.x0, q.y0 = q.x0 - MORE_EAVE, q.y0 - MORE_EAVE  # the walls stay where they are
                q.x1, q.y1 = q.x1 + MORE_EAVE, q.y1 + MORE_EAVE
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(detail)
        if detail and b["id"] in MADE:
            with m.inferred():
                MADE[b["id"]](h, detail)
        if h.doorway:
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
