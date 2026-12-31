"""Houses that the kit builds from their looks (looks/-4_-3.json), each with the one thing that a
look cannot say: a front door one floor over the garages at the head of a high masonry stair, a
porch closed in at its right two thirds, a porch that goes on over the drive, lattice in the top of
a gable, a dark band of shingles at a gable's foot, and the portico of the old stone homestead:
round columns two floors high, balusters at its balcony and on its roof, red brick toothed into the
stone beside its windows (a free photograph of 2006 on Wikimedia Commons); a chimney of pale brick;
a brick front room with one wide white window beside brick steps; porch steps wider than their
door; round and square stacks of metal; the wooden wing of the stone house; lattice under a porch
and between its paired posts, a rail of crosses, a line of teeth, small piers and black rails
beside the steps; a closed parapet round the roof of a box bay; doors and round-headed windows
with small panes; a closed porch with three bands
of glass; garage doors like lattices; a hood with a round arch, one on scrolled posts; a side stair
along the wall and a closed end of a porch of brick; a low wide chimney. The rest was
seen in the street, 2018 to 2026, and from the air, October 2026.
UNVERIFIED: all sizes, and what the stair under the right-hand hood is made of."""

import math
from pathlib import Path

import houses
import looks
import porches as fore
import sides
from facade import Wall
from shapely.geometry import Point, Polygon

HALF, STONE = "s-524_-414", "s-584_-459"
# chimneys of light brick
PALE = {
    "s-554_-413": "#c8bca6",
    "s-609_-396": "#d3c9b8",
    "s-621_-389": "#cfc6b6",
    "s-635_-382": "#a98764",
}
# id: a stack of metal in the house's own frame: x, y, its half width, its foot, its top, colour
STACKS = {
    "s-538_-416": (9.25, 5.25, 0.13, 8.9, 10.2, "#262729"),
}
ROOM = "s-601_-350"
CARPORT, LATTICE, BAND = "s-621_-389", "s-538_-416", "s-635_-382"
WIDE = {"s-494_-406": 1.3}  # half of what is free before the porch's door
# id: how wide and deep the landing is, the masonry under it, whether a gabled hood is over it
STAIRS = {
    "s-610_-361": {
        "wide": 1.7,
        "deep": 1.1,
        "wall": ("brick", "#74503f"),
        "hood": False,
        "awning": "#6a4c3a",
    },
    "s-627_-442": {"wide": 1.8, "deep": 1.2, "wall": ("brick", "#7c4f40"), "hood": True},
    "s-638_-459": {"wide": 1.7, "deep": 1.1, "wall": ("brick", "#7c4f40"), "hood": True},
}
DECK = "s-587_-331"
GLAZED, GARAGES, GREEN = "s-595_-407", "s-530_-474", "s-570_-411"
CROSSED, TOOTHED, CELLAR = "s-494_-406", "s-554_-413", "s-510_-410"
BESIDE = "s-481_-400"  # its side stair runs along the wall, so that the drive stays free
# id: the slats under its porch and the masonry of the piers between them
SKIRTS = {
    LATTICE: ("#f2efe6", ("brick", "#8b5145")),
    CROSSED: ("#f1efe8", None),
    GREEN: ("#5f7d66", None),
}
# id: small piers beside the steps of the porch: their masonry, on which sides
PIERS = {
    CARPORT: (("brick", "#83493b"), (-1, 1)),
    CELLAR: (("concrete", "#e2ddd1"), (1,)),
}
# id: the small panes of the front door's glass, across and up; the share of the leaf it takes
LIGHTS = {CROSSED: (3, 2, 0.3), HALF: (3, 3, 0.5), DECK: (3, 5, 0.85)}
ARCHES = {CROSSED: "fan", TOOTHED: "grid"}  # the panes of the round-headed windows
IDS = (*STAIRS, *WIDE, HALF, STONE, CARPORT, LATTICE, BAND, *PALE, *STACKS, ROOM, GLAZED, GARAGES,
       GREEN, CELLAR, DECK, BESIDE)  # fmt: skip


def slat(w, p, q, half, mat, out=0.0, both=False):
    """A flat bar on the wall `w` from p to q (s, z), `half` its half width."""
    k = half / max(math.dist(p, q), 0.01)
    a, b = -(q[1] - p[1]) * k, (q[0] - p[0]) * k
    ring = [(p[0] - a, p[1] - b), (q[0] - a, q[1] - b), (q[0] + a, q[1] + b), (p[0] + a, p[1] + b)]
    w.m.poly([w.at(s, z, out) for s, z in ring], mat)
    if both:
        w.m.poly([w.at(s, z, out) for s, z in ring[::-1]], mat)


def slats(w, a, b, z0, z1, step, half, mat, out=0.0, both=False):
    """Slanting slats both ways in the field from a to b and z0 to z1."""
    high = z1 - z0
    for k in range(1, int((b - a + high) / step) + 1):
        d = k * step  # the slat s - a = d - (z - z0), and its mirror
        lo, hi = max(0.0, d - (b - a)), min(high, d)
        if hi - lo < 0.04:
            continue
        slat(w, (a + d - lo, z0 + lo), (a + d - hi, z0 + hi), half, mat, out, both)
        slat(w, (b - d + lo, z0 + lo), (b - d + hi, z0 + hi), half, mat, out + 0.006, both)


class House(houses.House):
    """A house of the kit that keeps what openings its front has, the open sides of its porches and
    their steps."""

    def build(self, detail=2):
        self.rows, self.sides, self.flights = [], [], []
        super().build(detail)

    def draw(self, *args):
        key = self.row["id"]
        kept = fore.bay, fore.steps, fore.walls

        def bay(h, ends, s, cuts, gates, z, head, spec):
            self.sides.append((ends, s, cuts, gates, spec))
            kept[0](h, ends, s, cuts, gates, z, head, spec)

        def steps(h, mid, out, wide=0.75, foot=0.0, flight=None):
            if key == BESIDE and out != h.head:  # from the landing's front edge to the street
                q = next(q for q in h.look["porches"] if q.get("side") == "left")
                (ax, ay), (bx, by) = fore.OUT[h.head], fore.OUT[out]
                half, deep = q["wide"] / 2, q["deep"] / 2
                mid = (mid[0] + ax * half - bx * deep, mid[1] + ay * half - by * deep)
                out, wide, flight = h.head, deep, 1.5
            self.flights.append((mid, out, wide))
            kept[1](h, mid, out, wide, foot, flight)

        fore.bay, fore.steps = bay, steps
        fore.walls = {ROOM: room, GLAZED: glazed}.get(key, kept[2])
        try:
            super().draw(*args)
        finally:
            fore.bay, fore.steps, fore.walls = kept

    def attic(self, w, name, t0, z, eaves, peak, s):
        """The small panes of the round-headed windows in the gables."""
        super().attic(w, name, t0, z, eaves, peak, s)
        kind = ARCHES.get(self.row["id"])
        rows = (self.look.get("windows") or {}).get(name)
        row = rows.get("attic") if isinstance(rows, dict) else None
        if not kind or not self.fine or not row or peak - eaves < 1.3 or w.len < 2.5:
            return
        lo, hi = self.extent[s]
        for at, what, more in sides.items(row):
            wide, tall = more.get("w", 0.75), min(more.get("h", 1.15), peak - eaves - 0.5)
            m = lo + (hi - lo) * at - t0
            if what == "arch" and wide / 2 < m < w.len - wide / 2:
                arch_panes(w, m, z + eaves + more.get("sill", 0.4), wide / 2, tall, kind)

    def row_on(self, p, s, name, floor, t0, length):
        row = super().row_on(p, s, name, floor, t0, length)
        if name == "front":
            self.rows.append((p, s, floor, t0, row))
        return row

    def set_doors(self, porches):
        super().set_doors(porches)
        half = WIDE.get(self.row["id"])
        if half:
            self.groups = [(t, half) for t, _ in self.groups]


class Winged(House):
    """The stone house: its low wings are of white boards."""

    def walls(self, p, *args):
        kept = self.mats
        if p.low < 4:
            self.mats = kept | {"wall": looks.material("siding", "#e9e7df")}
        super().walls(p, *args)
        self.mats = kept


class Banded(House):
    """A dark band of shingles at the foot of the gable to the main street."""

    def attic(self, w, name, t0, z, eaves, *more):
        super().attic(w, name, t0, z, eaves, *more)
        if name == "right" and more[0] - eaves > 1.3:
            w.mats = w.mats | {"band": looks.material("shingles", "#5e332b")}
            w.flat(0.3, w.len - 0.3, z + eaves + 0.02, z + eaves + 0.3, "band", 0.02)
            lo, hi = self.extent[more[1]]
            for at, _, spec in sides.items(sides.row_of(self.look, name, "attic") or []):
                m, foot = lo + (hi - lo) * at - t0, z + eaves + spec.get("sill", 0.4)
                for a in (m - 0.95, m + 0.52):
                    w.slab(a, a + 0.43, foot - 0.05, foot + spec.get("h", 1.15) - 0.1, 0.05,
                           "shutter")  # fmt: skip

    def roof(self, p):
        """The low part behind has a dark brown roof of metal."""
        kept = self.mats
        if p in self.solids and p.low < 4:
            self.mats = kept | {"roof": ("metal", "roof_4a3a30", "#4a3a30")}
        super().roof(p)
        self.mats = kept


class Greened(House):
    """The wing at the left is pale grey-green on both floors, the rest is not."""

    def walls(self, p, *args):
        kept, own = (self.mats, self.look), self.look["walls"]
        if p.kind == "ridge_y":
            self.mats = self.mats | {"wall": looks.material(*own["left"])}
            self.look = self.look | {"walls": {}}
        else:
            self.look = self.look | {"walls": {k: v for k, v in own.items() if k != "left"}}
        super().walls(p, *args)
        self.mats, self.look = kept


class Roomed(House):
    """One whose closed porch is a room with a single window, and whose door has its own stoop."""

    def walls(self, p, *args):
        """The brick of the ground floor is the front's alone, not the cross gable's beside it."""
        kept = self.look
        if p.kind == "ridge_y":
            own = {k: v for k, v in kept["walls"].items() if k != "front.1"}
            self.look = kept | {"walls": own}
        super().walls(p, *args)
        self.look = kept

    def attic(self, w, name, t0, z, eaves, *more):
        """The window in the front's gable has shutters, too."""
        super().attic(w, name, t0, z, eaves, *more)
        if name == "front" and self.fine:
            m, foot = w.len / 2, z + eaves + 0.4
            for a in (m - 0.84, m + 0.49):
                w.slab(a, a + 0.35, foot - 0.05, foot + 1.2, 0.05, "shutter")

    def sill_steps(self, groups):
        """None: the kit puts these before a door outside a porch, here inside the stoop."""


def room(h, p, spec, line, open_, out, _ways, _cuts):
    """The walls of the front room (in place of porches.walls): one wide window with white boards
    round it to the street, none at the sides."""
    mats, z0, z1 = h.mats | {"wall": h.paint(spec["wall"])}, h.low + h.base, h.low + p.low
    wide, tall, sill = 3.0, 1.45, 0.75
    for s in open_:
        a, b = line[s]
        w = Wall(h.m, h.xy(*a), h.xy(*b), mats)
        more = {"w": wide, "h": tall, "sill": sill, "head": "none"}
        row = [(w.len / 2, "triple", more)] if s == out else []
        sides.strip(w, z0, z1, row, h.look, h.fine)
        if row and h.fine:
            c, d, m, e = z0 + sill, z0 + sill + tall, w.len / 2, wide / 2
            for q0, q1 in ((m - e - 0.12, m - e), (m + e, m + e + 0.12)):
                w.slab(q0, q1, c, d, 0.04, "trim")
            w.slab(m - e - 0.12, m + e + 0.12, d, d + 0.13, 0.05, "trim")
        za, zb = p.z(*a), p.z(*b)
        if max(za, zb) > p.low + 0.05:  # up to the roof that leans on the house
            h.m.poly([h.pt(*q) for q in ((*a, p.low), (*b, p.low), (*b, zb), (*a, za))],
                     mats["wall"])  # fmt: skip


def glazed(h, p, spec, line, open_, out, ways, _cuts):
    """The walls of the closed porch: a door at the far left, three bands of three dark panes
    between white posts, the door in the middle one, and a band at each side."""
    mats, z0, z1 = h.mats | {"wall": h.paint(spec["wall"])}, h.low + h.base, h.low + p.low
    sill, tall, gap = 0.7, 1.55, 0.3
    for s in open_:
        a, b = line[s]
        w = Wall(h.m, h.xy(*a), h.xy(*b), mats)
        leaf = lambda t: (t, "door", {"light": 0.68})  # noqa: E731
        if s == out:
            (first, _), (mid, _) = sorted(ways)
            begin = first + 0.7  # eight panes of one width
            c, d = mid - 0.6, mid + 0.6
            one, two = (c - gap - begin) / 4, (w.len - 0.14 - gap - d) / 4
            bands = [(begin, begin + 3 * one, 3), (c - one, c, 1), (d, d + two, 1),
                     (d + two + gap, w.len - 0.14, 3)]  # fmt: skip
            row = [leaf(first), leaf(mid)]
        else:
            bands, row = [(0.14, w.len - 0.14, 3)], []
        size = {"h": tall, "sill": sill}
        row += [((c + d) / 2, "picture", size | {"w": d - c}) for c, d, _ in bands]
        sides.strip(w, z0, z1, row, h.look, min(h.fine, 1))
        for c, d, n in bands if h.fine else ():
            for k in range(1, n):
                t = c + (d - c) * k / n
                w.slab(t - 0.05, t + 0.05, z0 + sill, z0 + sill + tall, 0.05, "trim")
        za, zb = p.z(*a), p.z(*b)
        if max(za, zb) > p.low + 0.05:  # up to the roof that leans on the house
            h.face([(*a, p.low), (*b, p.low), (*b, zb), (*a, za)], "wall")


def arch_panes(w, m, foot, r, tall, kind):
    """Thin bars in a round-headed window: a fan in its head, or small panes all over."""
    top, bar, white = foot + tall - r, 0.012, w.mats["frame"]
    if kind == "fan":
        for k in range(1, 5):
            t = math.pi * k / 5
            c, s = math.cos(t), math.sin(t)
            slat(w, (m, top), (m + r * c, top + r * s), bar, white, 0.034)
        sides.ring(w, m, top, r * 0.45, 0.025, "frame", out=0.036)
        w.flat(m - r, m + r, top - 0.02, top + 0.02, "frame", 0.034)
        return
    for q in (-0.5, 0.0, 0.5):
        slat(w, (m + r * q, foot), (m + r * q, top + r * math.sqrt(1 - q * q)), bar, white, 0.034)
    for k in range(1, 6):
        z = foot + tall * k / 6
        half = r if z <= top else math.sqrt(max(r * r - (z - top) ** 2, 0.0))
        slat(w, (m - half, z), (m + half, z), bar, white, 0.036)


def openings(h, kinds):
    """The openings of these kinds in the front's ground floor: (wall, middle, kind, more, z)."""
    for p, s, floor, t0, row in h.rows:
        if floor == 1:
            a, b = p.side(s)
            w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
            for t, kind, more in row:
                if kind in kinds:
                    yield w, t + t0 - h.line(p, s)[0], kind, more, h.low + h.base


def lights(h, across, up, share, detail):
    """Bars over the glass in the front door's upper part."""
    out = (0.08 if detail > 1 else -0.012) * -1 + 0.04
    for w, t, _, more, z in openings(h, ("door",)):
        wide, tall, sill, _ = sides.size("door", more)
        a, b = t - wide / 2 + 0.13, t + wide / 2 - 0.13
        d = z + sill + tall - 0.13
        c = z + sill + max(0.15, tall * (1 - share))
        for k in range(1, across):
            s = a + (b - a) * k / across
            w.flat(s - 0.018, s + 0.018, c, d, "door", out)
        for k in range(1, up):
            q = c + (d - c) * k / up
            w.flat(a, b, q - 0.018, q + 0.018, "door", out)


def transom(h):
    """A small pane over the front door, in a white frame."""
    for w, t, _, more, z in openings(h, ("door",)):
        wide, tall, _, _ = sides.size("door", more)
        c = z + tall + 0.12
        w.flat(t - wide / 2 - 0.11, t + wide / 2 + 0.11, c, c + 0.42, "trim", 0.045)
        w.flat(t - wide / 2, t + wide / 2, c + 0.04, c + 0.33, "glass", 0.055)


def dark_band(h, detail):
    """The wide window of the ground floor has dark frames; the others have white ones."""
    out, dark = (-0.08 if detail > 1 else 0.012) + 0.035, looks.paint("#3b3b3a")
    for w, t, kind, more, z in openings(h, ("ribbon",)):
        w.mats = w.mats | {"dark": dark}
        wide, tall, sill, n = sides.size(kind, more)
        a, c, d = t - wide / 2, z + sill, z + sill + tall
        for k in range(n + 1):
            s = a + wide * k / n
            lo, hi = max(a, s - 0.07), min(a + wide, s + 0.07)
            w.flat(lo, hi, c, d, "dark", out if k in (0, n) else 0.02)
        for lo, hi in ((c, c + 0.07), ((c + d) / 2 - 0.035, (c + d) / 2 + 0.035), (d - 0.07, d)):
            w.flat(a, a + wide, lo, hi, "dark", out)


def grids(h, detail):
    """Garage doors as lattices: small white squares between dark brown bars."""
    for w, t, kind, more, z in openings(h, ("garage",)):
        w.mats = w.mats | {"dark": looks.paint("#43342a")}
        wide, tall, sill, _ = sides.size(kind, more)
        a, c, n = t - wide / 2, z + sill, 8
        out = (-0.08 if detail > 1 else 0.012) + 0.055
        for k in range(n + 1):
            half = 0.05 if k in (0, n) else 0.028
            s, q = a + wide * k / n, c + tall * k / n
            w.flat(max(a, s - half), min(a + wide, s + half), c, c + tall, "dark", out)
            w.flat(a, a + wide, max(c, q - half), min(c + tall, q + half), "dark", out + 0.004)


def edge_wall(h, ends):
    return Wall(h.m, h.xy(*ends[0]), h.xy(*ends[1]), h.mats)


def skirt(h, colour, piers, detail):
    """Slats over the dark under the porch, a board over them, piers of masonry between them."""
    mat, top = looks.paint(colour), h.low + h.base - 0.14
    for ends, _, cuts, _, _ in h.sides:
        w = edge_wall(h, ends)
        foot = min(h.ground(*w.at(s, 0)[:2]) for s in (0.0, w.len / 2, w.len)) - 0.05
        slats(w, 0.0, w.len, foot, top, 0.2 if detail > 1 else 0.4, 0.024, mat, 0.015)
        w.m.poly([w.at(0, top - 0.09, 0.03), w.at(w.len, top - 0.09, 0.03),
                  w.at(w.len, top + 0.02, 0.03), w.at(0, top + 0.02, 0.03)], mat)  # fmt: skip
        if piers:
            w.mats = w.mats | {"stones": looks.material(*piers)}
            for t in cuts:
                a = min(max(t - 0.2, 0.0), w.len - 0.4)
                w.slab(a, a + 0.4, foot - 0.2, top + 0.02, 0.05, "stones")


def crosses(h):
    """A white rail whose fields are crosses."""
    white = h.mats["trim"]
    for ends, s, cuts, gates, _ in h.sides:
        w, along = edge_wall(h, ends), h.u if s in "sn" else h.v
        z = h.low + h.base
        for k, (a, b) in enumerate(zip(cuts, cuts[1:], strict=False)):
            if k in gates or b - a < 0.3:
                continue
            mid = w.at((a + b) / 2, 0, -0.12)[:2]
            for lo, hi in ((0.1, 0.17), (0.82, 0.9)):
                h.m.box(mid, along, ((b - a) / 2, 0.035), z + lo, z + hi, white, bottom=True)
            n = max(1, round((b - a) / 0.85))
            for j in range(n):
                c, d = a + (b - a) * j / n, a + (b - a) * (j + 1) / n
                slat(w, (c, z + 0.17), (d, z + 0.82), 0.024, white, -0.1, True)
                slat(w, (c, z + 0.82), (d, z + 0.17), 0.024, white, -0.106, True)
                if j:
                    h.m.box(w.at(c, 0, -0.12)[:2], along, (0.03, 0.03), z + 0.17, z + 0.82, white)


def panels(h):
    """Slats of white lattice between the two posts of each pair."""
    p, white = next(q for q in h.parts if q not in h.solids), h.mats["trim"]
    for ends, _, cuts, _, spec in h.sides:
        w = edge_wall(h, ends)
        for t in fore.middles(cuts, w.len, spec):
            slats(w, t - 0.13, t + 0.13, h.low + h.base + 0.08, h.low + p.low - 0.2, 0.13, 0.013,
                  white, -0.12, True)  # fmt: skip


def step_piers(h, stones, ways):
    """Low piers beside the steps of the porch, as high as its floor."""
    mat = looks.material(*stones)
    for mid, s, wide in h.flights[:1]:
        away, side = fore.OUT[s], (1, 0) if s in "sn" else (0, 1)
        turn = h.sign(s)
        for e in ways:
            q = e * turn * (wide + 0.2)
            c = h.xy(mid[0] + away[0] * 0.27 + side[0] * q, mid[1] + away[1] * 0.27 + side[1] * q)
            z = h.low + h.base
            h.m.box(c, h.u, (0.21, 0.21), h.ground(*c) - 0.3, z + 0.02, mat)
            h.m.box(c, h.u, (0.25, 0.25), z + 0.02, z + 0.1, h.mats["base"], bottom=True)


def side_walk(h):
    """From the steps of the second door through the gap in the hedge to the walk of the first."""
    (q, s, _), (r, _, _) = sorted(
        h.flights, key=lambda f: h.sign(f[1]) * f[0][0 if f[1] in "sn" else 1]
    )
    axis = 0 if s in "sn" else 1
    away, far, way = fore.OUT[s], abs(r[axis] - q[axis]), 1 if r[axis] > q[axis] else -1
    along = (way, 0) if s in "sn" else (0, way)
    turn, half = 3.4, 0.45  # how far before the porch it turns, half its width
    spot = lambda e, d: h.xy(q[0] + along[0] * e + away[0] * d,  # noqa: E731
                             q[1] + along[1] * e + away[1] * d)  # fmt: skip
    up = lambda c: (*c, h.ground(*c) + 0.04)  # noqa: E731
    n = max(1, round((far - half) / 0.8))
    runs = [[(spot(-half, d), spot(half, d)) for d in (1.4, 2.2, turn - half, turn + half)],
            [(spot(half + (far - half) * k / n, turn - half),
              spot(half + (far - half) * k / n, turn + half)) for k in range(n + 1)]]  # fmt: skip
    for run in runs:
        for (a, b), (c, d) in zip(run, run[1:], strict=False):
            for tri in ((a, b, c), (b, d, c)):
                h.m.poly(fore.outward([up(x) for x in tri], (0, 0, 1)), h.mats["floor"])


def black_rails(h):
    """Rails of black iron beside the steps of the porch."""
    mid, s, wide = h.flights[0]
    away = fore.OUT[s]
    far = h.xy(mid[0] + away[0] * 0.9, mid[1] + away[1] * 0.9)
    drop = h.low + h.base - h.ground(*far)
    n = max(0, min(9, math.ceil(drop / 0.19) - 1))
    kept, h.mats = h.mats, h.mats | {"rail": looks.paint("#242526", "metal")}
    for e in (-1, 1) if n > 1 else ():
        fore.hand_rail(h, mid, s, e * (wide - 0.05), (0.05, 0.28 * n - 0.05), drop, n)
    h.mats = kept


def closed_end(h):
    """The right end of the porch is closed with brick as high as its rail."""
    s = h.side_named("right")
    ends = next(e for e, q, *_ in h.sides if q == s)
    w, z = edge_wall(h, ends), h.low + h.base
    c, long = w.at(w.len / 2, 0, -0.12)[:2], w.len / 2
    h.m.box(c, w.u, (long, 0.12), z, z + 0.86, h.mats["pier"])
    h.m.box(c, w.u, (long, 0.15), z + 0.86, z + 0.94, h.mats["trim"], bottom=True)


def wide_chimney(h):
    """The low chimney of the stone house, wide to the street (the photograph of 2006)."""
    c, stones = h.xy(4.4, 3.9), looks.material("brick", "#5d4437")
    h.m.box(c, h.v, (0.62, 0.36), h.low + 6.4, h.low + 9.1, stones)
    h.m.box(c, h.v, (0.68, 0.42), h.low + 9.1, h.low + 9.24, stones, bottom=True)


def teeth(h):
    """The line of teeth under the eaves of the porch."""
    p = next(q for q in h.parts if q not in h.solids)
    top = h.low + p.low - 0.2
    for ends, _, _, _, _ in h.sides:
        w = edge_wall(h, ends)
        w.slab(0, w.len, top - 0.1, top, 0.03, "trim", back=-0.1)
        n = round(w.len / 0.26)
        for k in range(n):
            s = w.len * (k + 0.5) / n
            w.slab(s - 0.06, s + 0.06, top - 0.24, top - 0.1, 0.03, "trim", back=-0.05)


def cellar_lights(h):
    """Two small windows in the base of the porch."""
    ends = next(e for e, s, *_ in h.sides if s == h.head)
    w, z = edge_wall(h, ends), h.low + h.base - 0.62
    for t in (w.len * 0.1, w.len * 0.78):
        w.flat(t - 0.42, t + 0.42, z - 0.07, z + 0.42, "trim", 0.015)
        w.flat(t - 0.35, t + 0.35, z, z + 0.35, "glass", 0.025)


def hood_of(h):
    """The hood of the front's stoop as porches.stoop draws it: its wall, its ends, how deep, its
    height over the floor."""
    q = next(q for q in h.look["porches"] if q["kind"] == "stoop" and q.get("hood"))
    lo, hi = h.extent[h.head]
    t = lo + (hi - lo) * q["at"]
    t, half = min(h.groups, key=lambda g: abs(g[0] - t))
    half = max(half, q["wide"] / 2)
    w = before(h, h.wall_line(h.owner(h.head, t, 1), h.head))
    return w, t - lo - half, t - lo + half, min(q["deep"], 1.0), h.low + h.base + 2.45


def hood_posts(h, w, a, b, deep, z):
    """Two white posts at the front of a hood."""
    for s in (a + 0.09, b - 0.09):
        c = w.at(s, 0, deep - 0.09)[:2]
        h.m.box(c, w.u, (0.055, 0.055), h.low + h.base - 0.05, z - 0.1, h.mats["trim"])


def scrolls(h):
    """Posts under the hood with a scroll at each side of their heads."""
    w, a, b, deep, z = hood_of(h)
    hood_posts(h, w, a, b, deep, z)
    for s, way in ((a + 0.09, 1), (b - 0.09, -1)):
        for r, x, y in ((0.12, 0.2, 0.27), (0.06, 0.12, 0.5)):
            sides.ring(w, s + way * x, z - y, r, 0.04, "trim", math.tau, 12, deep - 0.06)


def bay_rail(h):
    """The low rail on the flat roof of the two-storey bay at the right side."""
    q = next(q for q in h.look["bays"] if q["side"] == "right")
    s = h.side_named("right")
    lo, hi = h.extent[s]
    p = h.owner(s, lo + (hi - lo) * q["at"], 2)
    a, b = p.side(s)
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
    t = lo + (hi - lo) * q["at"] - h.line(p, s)[0]
    z = h.low + min(h.base + 2 * h.storey(p) - 0.1, p.low - (0.05 if p.kind == "flat" else 0))
    line = [(t + a, o) for a, o in fore.outline(q["shape"], q["wide"], q["deep"])]
    for (c, oc), (d, od) in zip(line, line[1:], strict=False):
        f = Wall(h.m, w.at(c, 0, oc)[:2], w.at(d, 0, od)[:2], h.mats)
        for z0, z1 in ((0.08, 0.14), (0.68, 0.76)):
            f.slab(0, f.len, z + z0, z + z1, 0.03, "trim", back=-0.03)
        n = max(2, round(f.len / 0.16))
        for k in range(n + 1):
            e = 0.03 if k in (0, n) else 0.015
            spot = f.at(min(max(f.len * k / n, e), f.len - e), 0)[:2]
            h.m.box(spot, f.u, (e, e), z, z + 0.7, h.mats["trim"])


def arched_hood(h):
    """The front of the hood over the side door: a white board with a round arch, a moulding along
    it, a keystone and a carved disc in the gable."""
    w, a, b, deep, z = hood_of(h)
    hood_posts(h, w, a, b, deep, z)
    m, r, n = (a + b) / 2, (b - a) / 2 - 0.2, 12
    spring, top = z - 0.24 - r * 0.85, z - 0.1
    arc = [(m - r * math.cos(math.pi * k / n), spring + 0.85 * r * math.sin(math.pi * k / n))
           for k in range(n + 1)]  # fmt: skip
    line, white = [(a, spring), *arc, (b, spring)], h.mats["trim"]
    for (s, zs), (t, zt) in zip(line, line[1:], strict=False):
        front = [(s, zs), (t, zt), (t, top), (s, top)]
        w.m.poly([w.at(*q, deep) for q in front], white)
        w.m.poly([w.at(*q, deep - 0.08) for q in front[::-1]], white)
        w.m.poly([w.at(s, zs, deep - 0.08), w.at(t, zt, deep - 0.08), w.at(t, zt, deep),
                  w.at(s, zs, deep)], white)  # fmt: skip
    shade = looks.paint("#cfcabd")
    for p, q in zip(arc, arc[1:], strict=False):
        slat(w, (p[0], p[1] + 0.05), (q[0], q[1] + 0.05), 0.02, shade, deep + 0.012)
    w.slab(m - 0.07, m + 0.07, arc[n // 2][1] - 0.03, top + 0.02, deep + 0.04, "trim", back=deep)
    w.mats = w.mats | {"shade": shade}
    sides.ring(w, m, z + 0.2, 0.08, 0.035, "shade", math.tau, 12, deep + 0.012)
    for e in (a, b - 0.18):  # the feet of the board on the posts
        w.slab(e, e + 0.18, spring - 0.12, spring, deep + 0.03, "trim", back=deep - 0.1)


def parapet(h):
    """Closed boards of the house's own siding round the deck on the box bay, a white cap on them.
    The bay is the flat part of this house, which looks along x."""
    p = next(q for q in h.solids if q.kind == "flat")
    z, cap = h.low + p.low, h.mats["trim"]
    x0, x1, y0, y1 = p.x0, p.x1 - 0.06, p.y0 + 0.06, p.y1 - 0.06
    for c, along, long in (((x1, (y0 + y1) / 2), h.v, (y1 - y0) / 2),
                           (((x0 + x1) / 2, y0), h.u, (x1 - x0) / 2),
                           (((x0 + x1) / 2, y1), h.u, (x1 - x0) / 2)):  # fmt: skip
        h.m.box(h.xy(*c), along, (long + 0.06, 0.06), z - 0.02, z + 0.85, h.mats["wall"])
        h.m.box(h.xy(*c), along, (long + 0.1, 0.1), z + 0.85, z + 0.93, cap, bottom=True)


def before(h, line):
    """A wall along the whole front at the coordinate `line`, for what hangs on it."""
    s = h.head
    lo, hi = h.extent[s]
    spot = lambda t: (h.sign(s) * t, line) if s in "sn" else (line, h.sign(s) * t)  # noqa: E731
    return Wall(h.m, h.xy(*spot(lo)), h.xy(*spot(hi)), h.mats)


def stair(h, q, detail):
    """A solid flight straight out from the door on the second floor, with rails."""
    s, (lo, hi) = h.head, h.extent[h.head]
    row = sides.row_of(h.look, "front", 2)
    t = lo + (hi - lo) * next(at for at, kind, _ in row if kind == "door")
    part = h.owner(s, t, 2)
    z, face = h.base + h.storey(part), h.wall_line(part, s)
    away, along = fore.OUT[s], h.u if s in "sn" else h.v
    mid = (h.sign(s) * t, face) if s in "sn" else (face, h.sign(s) * t)
    side = (1, 0) if s in "sn" else (0, 1)
    spot = lambda d, e=0.0: h.xy(mid[0] + away[0] * d + side[0] * e,  # noqa: E731
                                 mid[1] + away[1] * d + side[1] * e)  # fmt: skip
    half, deep, tread = q["wide"] / 2, q["deep"], 0.24
    wall, top = looks.material(*q["wall"]), h.low + z - 0.02
    drop = h.low + z - h.ground(*spot(deep + 3.6))
    n = max(1, math.ceil(drop / 0.2) - 1)
    tops = [(0.0, deep, top)]
    tops += [(deep + tread * k, deep + tread * (k + 1), top - drop * (k + 1) / (n + 1))
             for k in range(n)]  # fmt: skip
    for a, b, up in tops:
        c = spot((a + b) / 2)
        h.m.box(c, along, (half, (b - a) / 2), h.ground(*c) - 0.3, up - 0.05, wall)
        h.m.box(c, along, (half + 0.02, (b - a) / 2), up - 0.05, up, h.mats["floor"])
    rail, old = h.mats.get("rail", h.mats["trim"]), h.base
    h.base = z  # the rail begins at the landing, not at the ground floor
    for e in (-half + 0.06, half - 0.06):
        run = (deep + 0.05, deep + tread * n - 0.05)
        fore.hand_rail(h, mid, s, e, run, drop, n)
        for z0, z1 in ((0.12, 0.18), (0.84, 0.92)):
            h.m.box(
                spot(deep / 2, e), along, (0.03, deep / 2), top + z0, top + z1, rail, bottom=True
            )
        for k in range(1, 6 if detail > 1 else 1):
            h.m.box(spot(deep * k / 6, e), along, (0.015, 0.015), top + 0.18, top + 0.84, rail)
    h.base = old
    w = before(h, face)
    if q["hood"]:
        fore.house_roof(w, t - lo - half, t - lo + half, deep, top + 2.3, "gable", 0.5)
        for e in (-half + 0.08, half - 0.08):
            h.m.box(spot(deep - 0.08, e), along, (0.07, 0.07), top, top + 2.2, h.mats["trim"])
    if q.get("awning"):
        brown = looks.paint(q["awning"], "wood")
        w.mats = w.mats | {"roof": brown, "trim": brown}
        fore.house_roof(w, t - lo - 0.75, t - lo + 0.75, 0.8, top + 2.2, "shed", 0.35)
    h.doorway = [w.at(e, 0)[:2] for e in (0, w.len, t - lo)]


def half_closed(h):
    """The right two thirds of the porch closed in, with one wide window of four panes in dark
    frames, and the brick stack outside the right wall. This house looks along -x."""
    p = next(q for q in h.parts if q not in h.solids)
    x, y0, y1 = p.x0 + 0.24, p.y0 + 0.24, p.y1 - 0.25
    mid, back = y1 - (y1 - y0) / 3, h.wall_line(h.main, "w")
    z0, z1 = h.low + h.base, h.low + p.low
    dark = h.mats | {"frame": looks.paint("#2d2b2a"), "casing": looks.paint("#3a3836")}
    more = {"w": 3.3, "h": 1.45, "sill": 0.75, "leaves": 4}
    for a, b in (((x, mid), (x, y0)), ((x, y0), (back, y0)), ((back, mid), (x, mid))):
        w = Wall(h.m, h.xy(*a), h.xy(*b), dark)
        row = [(w.len / 2, "ribbon", more)] if a[0] == b[0] else []
        sides.strip(w, z0, z1, row, h.look, h.fine)
    red = looks.material("brick", "#7a4334")
    c = (4.2, h.main.y0 + 0.1)
    h.m.box(h.xy(*c), h.u, (0.27, 0.22), h.ground(*h.xy(*c)) - 0.3, h.low + 9.2, red)


def carport(h, detail):
    """The roof of the porch goes on over the drive at the right, on two white posts with lattice
    between them. This house looks along -x."""
    p = next(q for q in h.parts if q not in h.solids)
    y0, y1, trim = p.y0 - 2.9, p.y0, h.mats["trim"]
    x0, x1 = p.x0, p.x1
    top = [(x, y, p.z(x, y1)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    under = [(x, y, z - 0.2) for x, y, z in top]
    h.face(top, "roof")
    h.face(under[::-1], "trim")
    for k in (0, 1, 3):
        a, b = k, (k + 1) % 4
        h.face([under[a], under[b], top[b], top[a]], "trim")
    y = y0 + 0.25
    for x in (x0 + 0.3, x0 + 0.85, x1 - 0.3):
        c = h.xy(x, y)
        h.m.box(c, h.u, (0.07, 0.07), h.ground(*c) - 0.2, h.low + p.z(x, y1) - 0.2, trim)
    if detail:
        c, foot = h.xy(x0 + 0.575, y), h.ground(*h.xy(x0 + 0.575, y))
        for k in range(1, 12):
            z = foot + 0.2 * k
            h.m.box(c, h.u, (0.21, 0.015), z, z + 0.05, trim, bottom=True)


def lattice(h):
    """White slats over a shade in the top of the front's gable. This house looks along -x."""
    p = min((q for q in h.solids if q.kind == "ridge_x"), key=lambda q: q.x0)
    w = Wall(h.m, h.xy(p.x0, p.y1), h.xy(p.x0, p.y0), h.mats | {"shade": looks.paint("#8d8f8e")})
    face, m = -(h.wall_line(p, "w") - p.x0), w.len / 2
    peak, foot = h.low + p.top() - 0.14, h.low + p.top() - 1.0
    half = lambda z: (peak - z) / p.rise  # noqa: E731
    w.m.poly([w.at(m - half(foot), foot, face + 0.015), w.at(m + half(foot), foot, face + 0.015),
              w.at(m, peak, face + 0.015)], w.mats["shade"])  # fmt: skip
    w.flat(m - half(foot), m + half(foot), foot - 0.08, foot, "trim", face + 0.04)
    n = int(half(foot) / 0.16)
    for k in range(-n, n + 1):
        high = peak - abs(k) * 0.16 * p.rise
        if high - foot > 0.05:
            w.flat(m + k * 0.16 - 0.025, m + k * 0.16 + 0.025, foot, high, "trim", face + 0.03)
    for k in range(1, 5):
        z = foot + 0.16 * k
        if half(z) > 0.1:
            w.flat(m - half(z), m + half(z), z - 0.025, z + 0.025, "trim", face + 0.035)


def stack(h, x, y, half, foot, top, colour):
    """A chimney or pipe of metal, on the roof or up the outside of a wall."""
    dark = ("metal", "trim_" + colour[1:], colour)
    h.m.box(h.xy(x, y), h.u, (half, half), h.low + foot, h.low + top, dark)
    h.m.box(h.xy(x, y), h.u, (half + 0.06, half + 0.06), h.low + top, h.low + top + 0.08, dark,
            bottom=True)  # fmt: skip


def column(h, q, z0, z1, r, detail):
    c, n = h.xy(*q), 16 if detail > 1 else 8
    for r1, a, b in ((r * 1.3, z0, z0 + 0.22), (r, z0 + 0.22, z1 - 0.2), (r * 1.25, z1 - 0.2, z1)):
        ring = [(c[0] + r1 * math.cos(math.tau * k / n), c[1] + r1 * math.sin(math.tau * k / n))
                for k in range(n)]  # fmt: skip
        h.m.prism(ring, h.low + a, h.low + b, h.mats["trim"])


def balusters(h, a, b, along, z, high):
    """A white rail with close balusters from `a` to `b` on the height `z`."""
    long, c = math.dist(a, b), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    z, white = h.low + z, h.mats["trim"]
    for z0, z1 in ((0.08, 0.16), (high - 0.1, high)):
        h.m.box(h.xy(*c), along, (long / 2, 0.05), z + z0, z + z1, white, bottom=True)
    n = round(long / 0.14)
    for j in range(1, n):
        q = (a[0] + (b[0] - a[0]) * j / n, a[1] + (b[1] - a[1]) * j / n)
        h.m.box(h.xy(*q), along, (0.03, 0.025), z + 0.16, z + high - 0.1, white, top=False)


def portico(h, detail):
    """Two columns through both floors at the corners of the porch, balusters between them at its
    balcony and on its roof, at the front and at both returns."""
    s = h.head
    p = max((q for q in h.parts if q not in h.solids), key=lambda q: q.low)
    way, back = fore.OUT[s], {"s": "n", "n": "s", "e": "w", "w": "e"}[s]

    def lines(inset):
        """The edge of the porch, `inset` metres in from its roof's, but whole up to the house."""
        i = {k: 0.0 if k == back else inset for k in "senw"}
        x0, x1, y0, y1 = p.x0 + i["w"], p.x1 - i["e"], p.y0 + i["s"], p.y1 - i["n"]
        return {"s": ((x0, y0), (x1, y0)), "e": ((x1, y0), (x1, y1)), "n": ((x1, y1), (x0, y1)),
                "w": ((x0, y1), (x0, y0))}  # fmt: skip

    for q in lines(0.4)[s]:
        column(h, q, h.base, p.low - 0.2, 0.3, detail)
    for inset, z, high in ((0.4, h.base + h.storey(None), 0.85), (0.25, p.low, 0.82)):
        for k, ends in lines(inset).items():
            if k != back:
                balusters(h, *ends, h.u if k in "sn" else h.v, z, high)
    for x, y in lines(0.25)[s]:
        spot = (x - way[0] * 0.12, y - way[1] * 0.12)
        h.m.box(h.xy(*spot), h.u, (0.16, 0.16), h.low + p.low, h.low + p.low + 0.95, h.mats["trim"])


def brick(h):
    """Red brick round the front's windows and doors, toothed into the stone: from the floor to
    over the head on the ground floor, beside the opening alone on the floor over it."""
    red, course = looks.material("brick", "#8d4a3a"), 0.23
    for p, s, floor, t0, row in h.rows:
        a, b = p.side(s)
        w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats | {"red": red})
        z = h.low + h.base + h.storey(p) * (floor - 1)
        shift = t0 - h.line(p, s)[0]
        spans = [(t + shift, *sides.size(kind, more)[:3]) for t, kind, more in row]
        spans.sort()
        for k, (t, wide, tall, sill) in enumerate(spans):
            lo, hi = t - wide / 2, t + wide / 2
            least = (spans[k - 1][0] + spans[k - 1][1] / 2 + lo) / 2 if k else 0.0
            most = (spans[k + 1][0] - spans[k + 1][1] / 2 + hi) / 2 if k + 1 < len(spans) else w.len
            foot = 0.0 if floor == 1 else sill
            head = sill + tall + (course if floor == 1 else 0.0)
            n = round((head - foot) / course)
            for j in range(n):
                z0, z1 = (z + foot + (head - foot) * e / n for e in (j, j + 1))
                out = 0.4 if j % 2 else 0.52
                w.flat(max(lo - out, least), lo, z0, z1, "red", 0.012)
                w.flat(hi, min(hi + out, most), z0, z1, "red", 0.012)
            if floor == 1:
                w.flat(lo, hi, z + sill + tall, z + head, "red", 0.012)


def fitted(h, key, detail):
    """What is small, for those near the eye."""
    if key in SKIRTS:
        skirt(h, *SKIRTS[key], detail)
    if key in PIERS:
        step_piers(h, *PIERS[key])
    if key in LIGHTS:
        lights(h, *LIGHTS[key], detail)
    if key == LATTICE:
        dark_band(h, detail)
        black_rails(h)
    elif key == CARPORT:
        panels(h)
    elif key == ROOM:
        with h.painted(next(q for q in h.look["porches"] if q["kind"] == "stoop")):
            scrolls(h)
        with h.painted(h.look["bays"][0]):
            bay_rail(h)
    elif key == GARAGES:
        grids(h, detail)
    for one, draw in ((GREEN, transom), (CROSSED, crosses), (TOOTHED, teeth),
                      (CELLAR, cellar_lights), (BAND, arched_hood),
                      (GLAZED, side_walk), (DECK, parapet), (BESIDE, closed_end)):  # fmt: skip
        if key == one:
            draw(h)


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in p.d["buildings"]:
        key = b["id"]
        if key not in IDS:
            continue
        known = table[key]
        mats = looks.home_mats(b, known)
        if key in PALE:
            mats = mats | {"chimney": looks.material("brick", PALE[key])}
        h = {ROOM: Roomed, STONE: Winged, BAND: Banded, GREEN: Greened}.get(key, House)(
            m, b, mats, p.z, lambda x, y: road.distance(Point(x, y))
        )
        detail = p.own.detail(Polygon(b["body"][0][0]))
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(detail)
        if key in STAIRS:
            with m.inferred():
                stair(h, STAIRS[key], detail)
        if key in STACKS:
            stack(h, *STACKS[key])
        if detail:
            fitted(h, key, detail)
        if key == HALF:
            half_closed(h)
        elif key == CARPORT:
            carport(h, detail)
        elif key == LATTICE and detail:
            lattice(h)
        elif key == STONE:
            wide_chimney(h)
            if detail:
                portico(h, detail)
                brick(h)
        if h.doorway:
            p.homes.append((key, *h.doorway))
        p.fronts += h.fronts
