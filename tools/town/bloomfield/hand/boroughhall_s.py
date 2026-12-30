"""The borough hall of 1931 in Glen Ridge with its arched entrance and clock tower, from two
photographs (GRborohall.jpg, Glen_Ridge_Boro_Hall_jeh.JPG on Wikimedia Commons); the library of
1918 beside it with its pillared door and belt course, from the National Register, its photograph of
1978-79 and what was seen in the street in October 2026; and the annex, which the plan's edge cuts,
in the aerial's frame. UNVERIFIED: the library's sizes, the place of its pergola and its tables, the
annex."""

import json
import math
from pathlib import Path

import garden
import houses
import looks
import sides
from civic import flag
from facade import Wall
from forms import column, front, ring, turned
from shapely.geometry import Polygon, box

HALL, LIBRARY, ANNEX = "289099358", "289099356", "s-575_556"
IDS = {HALL, LIBRARY, ANNEX}
TABLE = looks.table(Path(__file__).parents[1])
FRAME = {"at": [-580.0, 550.5], "turn": [0.52008, 0.85412]}  # of the annex
WALK = 29.0  # from the hall to the sidewalk
MID = 13.0  # the middle of its entrance
STONE = looks.paint("#ddd3bb")
SHADE = looks.paint("#b9ad94")
RISER = looks.paint("#8f8570")
RELIEF = looks.paint("#cdc2a8")
LEAD = ("metal", "trim_b9bab4", "#b9bab4")
DIAL = looks.paint("#71889c")
WHITE = looks.paint("#f4f2ea")
DARK = ("concrete", "roof_3a3e41", "#3a3e41")  # the flat roofs behind the tiles
IRON = ("metal", "trim_26282a", "#26282a")
GREEN = looks.paint("#3f6b52")
DOWN = 0.8  # the library's floor under the plan's foot of it: its door is level with the path
PAVERS = looks.paint("#a2958a")
CASING = looks.paint("#fffdf4")
PALE = looks.paint("#fbf5e4")
REDSTONE = looks.material("fieldstone", "#937566")
EAVES = 0.9  # how far the library's roof stands out
PLAN = json.loads((Path(__file__).parents[1] / "plan.json").read_text())["buildings"]
ROWS = {b["id"]: b | (FRAME if b["id"] == ANNEX else {}) for b in PLAN if b["id"] in IDS}


def footprint():
    out = Polygon()
    for k, b in ROWS.items():
        (x, y), (ux, uy) = b["at"], b["turn"]
        for x0, x1, y0, y1, *_ in TABLE[k]["parts"]:
            r = box(x0, y0, x1, y1).buffer(-0.45, join_style="mitre").exterior.coords
            out |= Polygon([(x + ux * s - uy * t, y + uy * s + ux * t) for s, t in r])
    return out


def green():
    """What the annex leaves of its outline in the plan is lawn, and so are both sides of the
    hall's walk, where the plan has asphalt."""
    return Polygon(ROWS[ANNEX]["body"][0][0]).buffer(0.6) | area(HALL, 3.0, 23.0, -WALK, 0.0)


def area(key, x0, x1, y0, y1):
    (x, y), (ux, uy) = ROWS[key]["at"], ROWS[key]["turn"]
    r = box(x0, y0, x1, y1).exterior.coords
    return Polygon([(x + ux * s - uy * t, y + uy * s + ux * t) for s, t in r])


def plaza():
    """The straight walk to the hall with the forecourt round the flag, the library's terrace and
    its walk, from the aerial."""
    return (
        area(HALL, 10.0, 16.0, -WALK, 0.0)
        | area(HALL, 8.6, 17.4, -19.0, -9.5)
        | area(LIBRARY, 14.0, 21.0, 7.5, 19.0)
        | area(LIBRARY, 20.5, 32.0, 9.8, 11.9)
    )


class Hall(houses.House):
    """The hall: its flat roofs are dark, and its front wall is open where the niche lies."""

    def roof(self, p):
        mats = self.mats
        if p.kind == "flat":
            self.mats = mats | {"roof": DARK}
        super().roof(p)
        self.mats = mats

    def wall(self, p, s, ends, against, detail):
        if p is not self.main or s != "s":
            super().wall(p, s, ends, against, detail)
            return
        a, b = ends
        super().wall(p, s, (a, (MID - 2.9, a[1])), against, detail)
        super().wall(p, s, ((MID + 2.9, b[1]), b), against, detail)


class Library(houses.House):
    """The library: its roof stands far out, on scroll brackets, with a dark gutter at its edge."""

    def roof(self, p):
        old, more = (p.x0, p.x1, p.y0, p.y1, p.over), EAVES - houses.OVER
        p.x0, p.x1, p.y0, p.y1 = p.x0 - more, p.x1 + more, p.y0 - more, p.y1 + more
        p.over = dict.fromkeys(houses.SIDES, EAVES)
        super().roof(p)
        p.x0, p.x1, p.y0, p.y1, p.over = old

    def edge_work(self, p, s, a, b):
        w = Wall(self.m, self.xy(*a), self.xy(*b), self.mats | {"dark": DARK})
        z = self.low + p.low
        w.slab(-0.1, w.len + 0.1, z - 0.15, z + 0.03, 0.12, "dark")
        c, d = p.side(s)
        w = Wall(self.m, self.xy(*c), self.xy(*d), self.mats)
        n = round(w.len / 1.05)
        for k in range(n + 1):
            bracket(w, 0.12 + (w.len - 0.24) * k / n, z - houses.EDGE)


def bracket(w, s, z):
    """A scroll bracket from the wall out to the edge of the eaves, its top at `z`."""
    line = [(0.0, 0.42), (0.1, 0.4), (0.2, 0.26), (0.42, 0.2), (0.58, 0.22), (0.7, 0.14)]
    line += [(0.72, 0.0)]
    for (p, q), (r, t) in zip(line, line[1:], strict=False):
        a, b = s - 0.075, s + 0.075
        w.m.poly([w.at(a, z - q, p), w.at(b, z - q, p), w.at(b, z - t, r), w.at(a, z - t, r)],
                 CASING)  # fmt: skip
        for e, way in ((a, 1), (b, -1)):
            face = [w.at(e, z, p), w.at(e, z - q, p), w.at(e, z - t, r), w.at(e, z, r)]
            w.m.poly(face[::way], CASING)


def sloped(h, a, b, half, high, mat):
    """A low wall or an edging stone from `a` to `b` (the house's metres) that follows the ground,
    its top `high` over it."""
    m, n = h.m, max(1, round(math.dist(a, b)))
    u = ((b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b))
    row = []
    for k in range(n + 1):
        x, y = (a[i] + (b[i] - a[i]) * k / n for i in (0, 1))
        z = h.ground(*h.xy(x, y))
        row.append([(*h.xy(x + u[1] * half * t, y - u[0] * half * t), z) for t in (1, -1)])
    up = lambda q, d: (q[0], q[1], q[2] + d)  # noqa: E731
    for (r0, l0), (r1, l1) in zip(row, row[1:], strict=False):
        m.poly([up(r0, high), up(r1, high), up(l1, high), up(l0, high)], mat)
        m.poly([up(r0, -0.3), up(r1, -0.3), up(r1, high), up(r0, high)], mat)
        m.poly([up(l1, -0.3), up(l0, -0.3), up(l0, high), up(l1, high)], mat)
    for r, q in (row[0], row[-1][::-1]):
        m.poly([up(q, -0.3), up(r, -0.3), up(r, high), up(q, high)], mat)


def entrance(h):
    """The stone front of the entrance: a niche in the wall, a wide arch between two narrow bays
    with a column each, and in front of it the stairs in two flights."""
    m, z = h.m, h.low + h.base
    a, b = h.main.side("s")
    out, mid, back = 0.12, MID, 1.6
    w = Wall(
        m,
        h.xy(mid - 3.1, a[1] - out),
        h.xy(mid + 3.1, b[1] - out),
        h.mats | {"stone": STONE, "shade": SHADE, "wall": STONE, "relief": RELIEF},
    )
    top, spring, r, c = h.low + h.main.low - 0.15, z + 4.4, 1.5, 3.1
    w.flat(0, 0.55, z - 0.02, z + 3.9, "stone")
    w.flat(5.65, 6.2, z - 0.02, z + 3.9, "stone")
    w.flat(0, c - r, z + 3.9, top, "stone")
    w.flat(c + r, 6.2, z + 3.9, top, "stone")

    def jambs(s0, s1, z0, z1):  # the two sides of an opening, back to the wall behind it
        m.poly([w.at(s0, z0), w.at(s0, z0, -back), w.at(s0, z1, -back), w.at(s0, z1)], STONE)
        m.poly([w.at(s1, z0, -back), w.at(s1, z0), w.at(s1, z1), w.at(s1, z1, -back)], STONE)

    jambs(0.55, 5.65, z, z + 3.8)
    jambs(c - r, c + r, z + 3.75, spring)
    turn = [math.pi * k / 12 for k in range(13)]
    for p, q in zip(turn, turn[1:], strict=False):  # the wall over the arch, and its vault
        s0, s1 = c + r * math.cos(q), c + r * math.cos(p)
        z0, z1 = spring + r * math.sin(q), spring + r * math.sin(p)
        m.poly([w.at(s0, z0), w.at(s1, z1), w.at(s1, top), w.at(s0, top)], STONE)
        m.poly([w.at(s1, z1, -back), w.at(s1, z1), w.at(s0, z0), w.at(s0, z0, -back)], STONE)
    for s0, s1 in ((0.0, c - r), (c + r, 6.2)):  # the beam over the side bays, a relief over it
        w.slab(s0, s1, z + 3.75, z + 4.35, 0.1, "stone", back=-back)
        relief(w, (s0 + s1) / 2 + (0.05 if s0 else -0.05), z + 4.75, s0 > 0)
    sides.ring(w, c, spring, r, 0.24, "stone", out=0.05, n=12)
    sides.ring(w, c, spring, r + 0.24, 0.05, "shade", out=0.04, n=12)
    w.slab(c - 0.17, c + 0.17, spring + r - 0.05, spring + r + 0.5, 0.16, "stone")
    w.slab(-0.05, 6.25, top - 0.25, top, 0.18, "stone")
    for t in (0.0, 6.2):
        k = (0, 1) if t else (1, 0)
        e = [w.at(t, 0, -out * j)[:2] for j in k]
        Wall(m, *e, h.mats | {"wall": STONE}).flat(0, out, z - 0.5, top, "wall")
    # what stands behind the arch, on the wall at the back of the niche
    w.flat(0.5, 5.7, z, z + 3.8, "stone", -back)
    w.flat(c - r, c + r, z + 3.7, spring + r, "stone", -back)
    for s0, s1 in ((c - 1.02, c - 0.75), (c + 0.75, c + 1.02)):
        w.slab(s0, s1, z, z + 3.0, -back + 0.12, "stone", back=-back)
    w.flat(c - 0.75, c + 0.75, z, z + 2.8, "glass", -back + 0.03)
    for k in (-1, 0):
        s = c + 0.75 * k
        sides.leaves(w, s + 0.02, s + 0.73, z, z + 2.15, 1, -back + 0.05, "door", 0.1, 0.2)
    w.flat(c - 0.75, c + 0.75, z + 2.15, z + 2.27, "door", -back + 0.05)
    w.slab(c - 1.02, c + 1.02, z + 2.8, z + 3.05, -back + 0.12, "stone", back=-back)
    w.slab(c - 1.15, c + 1.15, z + 3.05, z + 3.25, -back + 0.25, "stone", back=-back)
    w.slab(c - 1.5, c + 1.5, z + 3.75, z + 4.2, -back + 0.1, "stone", back=-back)
    w.flat(c - 0.82, c + 0.82, z + 4.2, z + 5.8, "shade", -back + 0.02)
    w.flat(c - 0.72, c + 0.72, z + 4.25, z + 5.7, "glass", -back + 0.04)
    for k in range(5):
        s = c - 0.72 + 0.36 * k
        w.flat(s - 0.02, s + 0.02, z + 4.25, z + 5.7, "frame", -back + 0.06)
    for k in range(1, 4):
        w.flat(c - 0.72, c + 0.72, z + 4.23 + 0.36 * k, z + 4.27 + 0.36 * k, "frame", -back + 0.06)
    for s in (c - r - 0.24, c + r + 0.24):
        x = w.at(s, 0, -0.3)[:2]
        column(m, x, 0.2, z, z + 3.6, STONE)
        m.box(x, h.u, (0.32, 0.17), z + 3.5, z + 3.75, STONE)  # its scrolls
    stairs(h, z, a[1] - out, back)


def relief(w, s, z, left):
    """A carved picture beside the arch: a standing figure and a plant, a little lighter and darker
    than the stone round them."""
    w.flat(s - 0.52, s + 0.52, z, z + 1.7, "shade", 0.012)
    w.flat(s - 0.47, s + 0.47, z + 0.05, z + 1.65, "stone", 0.02)
    k = -1 if left else 1
    body = [(-0.2, 0.1), (0.2, 0.1), (0.16, 0.7), (0.2, 1.1), (0.08, 1.24), (-0.08, 1.24)]
    body += [(-0.2, 1.1), (-0.14, 0.7)]
    put = lambda pts, o: w.m.poly([w.at(s + x, z + y, o) for x, y in pts], w.mats["relief"])  # noqa: E731
    for q in ([body[0], body[1], body[2], body[7]], [body[7], body[2], body[3], body[6]]):
        put([(x + 0.12 * k, y) for x, y in q], 0.035)
    put([(x + 0.12 * k, y) for x, y in body[3:7]], 0.035)
    head = [(math.tau * n / 8) for n in range(8)]
    put([(0.12 * k + 0.09 * math.cos(q), 1.36 + 0.11 * math.sin(q)) for q in head], 0.035)
    for y, d in ((0.35, 0.1), (0.65, 0.13), (0.95, 0.11)):  # the leaves
        x = -0.27 * k
        put([(x - d, y), (x, y - 0.14), (x + d, y), (x, y + 0.2)], 0.03)


def rail(m, w0, w1, half=0.022):
    """A black rail from one point (x, y, z of the step) to another, with a post at each end."""
    (x0, y0, z0), (x1, y1, z1) = w0, w1
    d = math.dist((x0, y0), (x1, y1))
    u = ((x1 - x0) / d, (y1 - y0) / d)
    v = (-u[1] * half, u[0] * half)
    for x, y, z in (w0, w1):
        m.box((x, y), u, (half, half), z - 0.1, z + 0.92, IRON)
    for lo, hi in ((0.88, 0.94), (0.45, 0.49)):
        for t in (1, -1):
            q = [(x0 + v[0] * t, y0 + v[1] * t), (x1 + v[0] * t, y1 + v[1] * t)]
            face = [(*q[0], z0 + lo), (*q[1], z1 + lo), (*q[1], z1 + hi), (*q[0], z0 + hi)]
            m.poly(face if t < 0 else face[::-1], IRON)
        a, b = (x0 + v[0], y0 + v[1]), (x1 + v[0], y1 + v[1])
        c, e = (x1 - v[0], y1 - v[1]), (x0 - v[0], y0 - v[1])
        m.poly([(*e, z0 + hi), (*c, z1 + hi), (*b, z1 + hi), (*a, z0 + hi)], IRON)


def vase(m, c, z):
    """A big stone vase on its foot."""
    line = [(0.2, 0), (0.2, 0.08), (0.09, 0.16), (0.12, 0.26), (0.3, 0.42), (0.33, 0.6)]
    line += [(0.27, 0.74), (0.4, 0.84), (0.4, 0.88), (0.0, 0.84)]
    turned(m, c, [(r, z + q) for r, q in line], STONE, 12)


def stairs(h, z, face, back):
    """The floor of the niche and two flights with a landing down to the forecourt."""
    m, u, mid = h.m, h.u, MID
    foot = h.ground(*h.xy(mid, face - 4.7))
    box = lambda x, y0, y1, half, z1, mat=STONE: m.box(  # noqa: E731
        h.xy(x, (y0 + y1) / 2), u, (half, abs(y1 - y0) / 2), foot - 0.5, z1, mat
    )
    box(mid, face, face + back, 2.7, z)
    box(mid, face - 0.8, face, 3.1, z)
    n = max(6, min(12, math.ceil((z - foot) / 0.165)))
    rise, half = (z - foot) / n, n // 2
    y, k, marks = face - 0.8, 0, []
    for count, wide in ((half, 2.9), (n - half, 3.3)):
        marks.append((y, z - rise * k))
        for step in range(count):
            k += 1
            deep = 1.3 if step == count - 1 and k < n else 0.31
            if k == n:
                break
            top = z - rise * k
            box(mid, y - deep, y, wide, top - 0.045, RISER)
            box(mid, y - deep - 0.02, y, wide, top)
            y -= deep
        marks.append((y if k == n else y + 1.0, z - rise * k))
    for s in (-1, 1):
        box(mid + s * 3.1, marks[1][0] - 0.2, face - 0.8, 0.2, z - 0.2)  # the blocks at the ends
        box(mid + s * 3.55, marks[3][0], marks[2][0] + 0.3, 0.25, marks[2][1] + 0.12)
        vase(m, h.xy(mid + s * 3.55, marks[2][0]), marks[2][1] + 0.12)
        for (y0, z0), (y1, z1) in (marks[:2], marks[2:]):
            rail(m, (*h.xy(mid + s * 0.95, y0), z0), (*h.xy(mid + s * 0.95, y1), z1))


def court(h):
    """The height of the level forecourt."""
    return max(h.ground(*h.xy(x, -9.6)) for x in (8.6, MID, 17.4)) + 0.03


def forecourt_of_hall(h):
    """The paved forecourt round the flag, three low steps with black rails down to the walk, and
    the stone edges of the walk (photographs of 2010 and 2013)."""
    m, z, mid = h.m, court(h), MID
    low = h.ground(*h.xy(mid, -19.8))
    m.box(h.xy(mid, -14.3), h.u, (4.4, 4.7), low - 0.4, z - 0.12, STONE)
    m.box(h.xy(mid, -14.3), h.u, (4.4, 4.7), z - 0.12, z, PAVERS)
    m.box(h.xy(mid, -18.85), h.u, (3.4, 0.2), z - 0.15, z + 0.012, STONE)
    rise = (z - low) / 3
    for k in (1, 2):
        top = z - rise * k
        m.box(h.xy(mid, -18.8 - 0.2 * k), h.u, (3.4, 0.2 * k), low - 0.4, top - 0.05, RISER)
        m.box(h.xy(mid, -18.81 - 0.2 * k), h.u, (3.4, 0.2 * k), top - 0.05, top, STONE)
    for s in (-1, 1):
        x = mid + s * 2.9
        rail(m, (*h.xy(x, -18.8), z), (*h.xy(x, -20.0), low))
        sloped(
            h,
            (mid + s * 3.15, -28.0 if s > 0 else -26.2),
            (mid + s * 3.15, -19.8),
            0.15,
            0.14,
            STONE,
        )


def planting(h):
    """The evergreens before the foot and on both sides of the stairs, the beds with round clipped
    shrubs along the walk and the forecourt, the box for notices. Seen in October 2026 and on the
    photographs; the place of each is a guess."""
    m = h.m
    put = lambda x, y, r, high: garden.bush(  # noqa: E731
        m, h.xy(x, y), h.ground(*h.xy(x, y)) - 0.05, r, high
    )
    for x, y, r, high in (
        (7.7, -1.5, 1.25, 3.3), (5.4, -1.3, 1.2, 2.3), (3.2, -1.2, 1.1, 1.8), (1.2, -1.1, 1.0, 1.6),
        (18.3, -1.5, 1.25, 4.1), (20.5, -1.3, 1.3, 2.5), (22.8, -1.2, 1.1, 1.9),
        (25.0, -1.2, 1.0, 1.6), (29.3, -1.0, 1.0, 1.7), (31.3, -1.0, 0.9, 1.5),
        (6.9, -3.4, 0.9, 1.3), (19.2, -3.5, 0.95, 1.4),
        (17.9, -20.9, 1.2, 1.35), (8.1, -20.9, 1.15, 1.2),
    ):  # fmt: skip
        put(x, y, r, high)
    for x0, x1, y0, y1 in (
        (7.4, 8.5, -17.6, -7.0),
        (17.5, 18.6, -17.0, -7.0),
        (8.4, 9.6, -25.4, -22.4),
        (16.4, 17.6, -27.3, -22.4),
    ):
        garden.bed(m, [h.xy(*q) for q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], h.ground)
        n = round((y1 - y0) / 1.35)
        for k in range(n):
            put((x0 + x1) / 2, y0 + (y1 - y0) * (k + 0.5) / n, 0.5, 0.72 + 0.1 * (k % 2))
    c = h.xy(8.9, -7.6)
    g = h.ground(*c)
    m.box(c, h.u, (0.05, 0.05), g - 0.2, g + 0.9, IRON)
    m.box(c, h.u, (0.3, 0.2), g + 0.9, g + 1.35, garden.BLUE, bottom=True)
    m.box(c, h.u, (0.32, 0.22), g + 1.35, g + 1.6, garden.RED, bottom=True)


def foot(h):
    """The low course of smooth pale stone along the foot of the walls; the brick begins on it."""
    top = h.low + 0.32
    for p in h.parts:
        for s in houses.SIDES:
            w = Wall(h.m, h.xy(*p.side(s)[0]), h.xy(*p.side(s)[1]), h.mats)
            gap = MID - h.line(p, "s")[0]
            split = p is h.main and s == "s"
            for a, b in (
                ((-0.05, gap - 3.1), (gap + 3.1, w.len + 0.05))
                if split
                else ((-0.05, w.len + 0.05),)
            ):
                w.slab(a, b, h.low - 0.9, top, 0.06, "trim")


def pole(h):
    """The white flagpole on its round stone foot in the middle of the forecourt."""
    m, c = h.m, h.xy(MID, -15.0)
    z = court(h)
    line = [
        (1.45, -0.4),
        (1.45, 0.18),
        (1.0, 0.2),
        (1.0, 0.42),
        (0.6, 0.45),
        (0.5, 0.95),
        (0.0, 0.95),
    ]
    turned(m, c, [(r, z + q) for r, q in line], STONE, 20)
    line = [(0.2, 0.95), (0.2, 1.1), (0.11, 1.3), (0.06, 11.0), (0.0, 11.0)]
    turned(m, c, [(r, z + q) for r, q in line], WHITE, 10)
    ball = [(0.0, 11.0), (0.12, 11.1), (0.12, 11.18), (0.0, 11.28)]
    turned(m, c, [(r, z + q) for r, q in ball], ("metal", "trim_c79a3a", "#c79a3a"), 10)
    flag(m, c, z + 10.8, math.radians(200), 2.4)
    u = (math.cos(math.radians(200)), math.sin(math.radians(200)))
    at = lambda s, q: (c[0] + u[0] * s, c[1] + u[1] * s, z + q)  # noqa: E731
    cloth = [at(0.07, 7.9), at(1.7, 7.6), at(1.7, 8.7), at(0.07, 9.0)]
    for q in (cloth, cloth[::-1]):
        m.poly(q, ("", "flag_1e2126", "#1e2126"))


def dressed(h):
    """The stone frames of the hall's ground floor windows and the band over them."""
    look, (lo, hi) = h.look["windows"]["front"], h.extent["s"]
    for at, kind, more in sides.items(look["1"]):
        t = lo + (hi - lo) * at
        p = h.owner("s", t, 1)
        w = Wall(h.m, h.xy(*p.side("s")[0]), h.xy(*p.side("s")[1]), h.mats)
        wide, tall, sill, _ = sides.size(kind, more)
        s, z = t - h.line(p, "s")[0], h.low + h.base + sill
        for q in ((s - wide / 2 - 0.2, s - wide / 2), (s + wide / 2, s + wide / 2 + 0.2)):
            w.slab(*q, z - 0.1, z + tall + 0.2, 0.05, "trim")
        half, top = wide / 2 + 0.2, z + tall
        w.slab(s - half, s + half, top, top + 0.2, 0.05, "trim")
        w.slab(s - half, s + half, top + 0.2, top + 0.45, 0.025, "trim")
        w.slab(s - half - 0.04, s + half + 0.04, top + 0.38, top + 0.45, 0.09, "trim")
        w.slab(s - half - 0.12, s + half + 0.12, top + 0.45, top + 0.57, 0.17, "trim")
    for p in (h.main, h.parts[1]):
        w = Wall(h.m, h.xy(*p.side("s")[0]), h.xy(*p.side("s")[1]), h.mats)
        z = h.low + h.base + (p.low - h.base) / 2 + 0.45
        gap = MID - h.line(p, "s")[0]
        for s0, s1 in ((-0.05, gap - 3.1), (gap + 3.1, w.len)) if p is h.main else ((0, w.len),):
            w.slab(s0, s1, z, z + 0.22, 0.08, "trim")
            w.slab(s0, s1, h.low + p.low - 0.62, h.low + p.low - 0.32, 0.06, "trim")


def back_roofs(h):
    """What lies behind the ridge: the flat dark roof with its pale edge that reaches forward into
    the tiles, the chimney at its corner, and the round lights on both flat roofs."""
    m, low = h.m, h.low
    m.box(h.xy(13.0, 13.0), h.u, (6.3, 2.2), low + 8.0, low + 10.08, h.mats["trim"])
    m.box(h.xy(13.0, 13.0), h.u, (6.05, 2.1), low + 10.0, low + 10.1, DARK)
    c = h.xy(6.7, 20.2)
    m.box(c, h.u, (0.5, 0.5), h.ground(*c) - 0.4, low + 12.0, h.mats["wall"])
    m.box(c, h.u, (0.58, 0.58), low + 12.0, low + 12.2, STONE)
    for x, y, r, z in (
        (12.2, 14.6, 0.6, 10.1), (10.0, 15.2, 0.35, 10.1), (14.8, 14.8, 0.35, 10.1),
        (30.6, 7.6, 0.6, 8.85), (29.0, 7.9, 0.3, 8.85), (32.2, 8.6, 0.35, 8.85),
        (31.8, 5.4, 0.3, 8.85), (27.2, 6.2, 0.3, 8.85),
    ):  # fmt: skip
        line = [(r, 0.0), (r, 0.18), (r * 0.7, 0.34), (0.0, 0.4)]
        turned(m, h.xy(x, y), [(a, low + z + b) for a, b in line], WHITE, 10)


def doors_down(h):
    """The vehicle doors and the entrance of the annex, through the base down to the pavement."""
    row = h.look["windows"]["front"]["1"]
    lo, hi = h.extent[h.head]
    for at, kind, more in sides.items(row):
        if kind not in ("garage", "door"):
            continue
        t = lo + (hi - lo) * at
        p = h.owner(h.head, t, 1)
        a, b = p.side(h.head)
        w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
        s, half = t - h.line(p, h.head)[0], sides.size(kind, more)[0] / 2
        foot, top = h.low - 0.7, h.low + h.base + sides.size(kind, more)[1]
        for r in ((s - half - 0.14, s - half), (s + half, s + half + 0.14)):
            w.slab(*r, foot, top, 0.07, "trim")
        w.flat(s - half, s + half, foot, top, "garage" if kind == "garage" else "door", 0.03)
        ground = h.ground(*w.at(s, 0, 0.3)[:2])
        for k in range(1, 5) if kind == "garage" else ():
            z = ground + (top - ground) * k / 5
            w.flat(s - half, s + half, z - 0.015, z + 0.015, "iron", 0.04)
        if kind == "garage":
            z = ground + (top - ground) * 0.6
            for k in range(4):
                q = s - half + 2 * half * (k + 0.5) / 4
                w.flat(q - 0.3, q + 0.3, z + 0.08, z + 0.42, "glass", 0.045)
        else:
            w.flat(s - half + 0.15, s + half - 0.15, ground + 1.1, top - 0.15, "glass", 0.045)


def numerals(w, s, z, r):
    """A clock's dial."""
    for q, mat, out in ((r + 0.14, "stone", 0.03), (r, "dial", 0.05)):
        w.m.poly(
            [
                w.at(s + q * math.cos(t), z + q * math.sin(t), out)
                for t in (math.tau * k / 20 for k in range(20))
            ],
            w.mats[mat],
        )
    hands = [(math.pi / 6 * k, 0.72, 0.9, 0.035) for k in range(12)]
    hands += [(math.radians(35), 0, 0.72, 0.03), (math.radians(50), 0, 0.5, 0.045)]
    for t, r0, r1, half in hands:
        c, d = math.cos(t), math.sin(t)
        w.m.poly(
            [
                w.at(s + r * r0 * c + half * d, z + r * r0 * d - half * c, 0.07),
                w.at(s + r * r1 * c + half * d, z + r * r1 * d - half * c, 0.07),
                w.at(s + r * r1 * c - half * d, z + r * r1 * d + half * c, 0.07),
                w.at(s + r * r0 * c - half * d, z + r * r0 * d + half * c, 0.07),
            ],
            w.mats["mark"],
        )


def tower(h):
    """The octagon with the clock, its skirt of tiles, a balustrade and a lantern with a dome."""
    m, low, c = h.m, h.low, h.xy(13.0, 6.6)
    turn = math.atan2(h.u[1], h.u[0]) + math.pi / 8
    brick, tile = h.mats["wall"], h.mats["roof"]
    r = 2.75
    turned(m, c, [(r, low + 9.4), (r, low + 12.55)], brick, 8, turn)
    turned(
        m,
        c,
        [(r + 0.05, low + 12.35), (r + 0.3, low + 12.55), (r + 0.3, low + 12.7)],
        STONE,
        8,
        turn,
    )
    turned(m, c, [(r + 0.32, low + 12.7), (1.7, low + 13.5)], tile, 8, turn)
    turned(m, c, [(1.75, low + 13.4), (1.75, low + 13.65), (0, low + 13.65)], STONE, 8, turn)
    for k in range(8):  # the balustrade
        a, b = ring(c, 1.68, 8, turn)[k], ring(c, 1.68, 8, turn)[(k + 1) % 8]
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        d = math.dist(a, b)
        u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
        m.box(a, u, (0.11, 0.11), low + 13.65, low + 14.5, STONE)
        m.box(mid, u, (d / 2, 0.08), low + 14.33, low + 14.47, STONE, bottom=True)
        for j in (-0.36, -0.12, 0.12, 0.36):
            m.box(
                (mid[0] + u[0] * j, mid[1] + u[1] * j),
                u,
                (0.05, 0.05),
                low + 13.65,
                low + 14.33,
                STONE,
            )
    r2 = 1.12
    turned(
        m,
        c,
        [
            (r2 + 0.1, low + 13.65),
            (r2 + 0.1, low + 14.4),
            (r2, low + 14.45),
            (r2, low + 17.2),
            (r2 + 0.2, low + 17.3),
            (r2 + 0.2, low + 17.55),
            (r2 - 0.15, low + 17.6),
            (r2 - 0.15, low + 18.0),
            (0.8, low + 18.0),
        ],
        STONE,
        8,
        turn,
    )
    dome = [
        (0.86 * math.cos(t), low + 18.0 + 0.9 * math.sin(t)) for t in (0, 0.35, 0.7, 1.05, 1.35)
    ]
    turned(m, c, [*dome, (0.06, low + 18.95), (0.03, low + 20.0), (0, low + 20.1)], LEAD, 16)
    for k in range(12):  # its ribs
        t = math.tau * k / 12
        u, v = (math.cos(t), math.sin(t)), (-math.sin(t) * 0.035, math.cos(t) * 0.035)
        for (r0, z0), (r1, z1) in zip(dome, dome[1:], strict=False):
            q = [
                (c[0] + u[0] * (r + 0.03) + v[0] * s, c[1] + u[1] * (r + 0.03) + v[1] * s, z)
                for r, z, s in ((r0, z0, -1), (r0, z0, 1), (r1, z1, 1), (r1, z1, -1))
            ]
            m.poly(q, STONE)
    pts = ring(c, r2, 8, turn)
    big = ring(c, r, 8, turn)
    for k in range(8):
        w = Wall(m, pts[k], pts[(k + 1) % 8], h.mats | {"stone": STONE})
        if k % 2:
            sides.flat_window(w, w.len / 2, low + 14.75, 0.5, 1.95, h.look, "arch")
        w = Wall(
            m, big[k], big[(k + 1) % 8], h.mats | {"dial": DIAL, "stone": STONE, "mark": WHITE}
        )
        if k % 2:
            numerals(w, w.len / 2, low + 11.55, 0.78)


def library(h):
    """The belt course, the row of fine teeth, the fans of the arched windows with a panel under
    each, and the pillared door."""
    m, a, low = h.m, h.main, h.low
    z, floor = low + h.base, (a.low - h.base) / 2
    more = {"stone": STONE, "shade": SHADE, "ring": looks.material("brick", "#c2ad82"),
            "casing": CASING, "pale": PALE}  # fmt: skip
    for s in houses.SIDES:
        w = Wall(m, h.xy(*a.side(s)[0]), h.xy(*a.side(s)[1]), h.mats | more)
        w.slab(-0.06, w.len + 0.06, z + 2.78, z + 2.98, 0.07, "trim")
        w.flat(0, w.len, z + 2.6, z + 2.65, "shade", 0.012)
        top = low + a.low - 0.62
        w.slab(-0.05, w.len + 0.05, top - 0.12, top, 0.06, "trim")
        for k in range(n := round(w.len / 0.3)) if s in "es" else ():
            q = w.len * (k + 0.5) / n
            w.slab(q - 0.075, q + 0.075, top - 0.26, top - 0.12, 0.06, "trim")
        rows = h.look["windows"].get(h.name_of(s)) or {}
        for at, kind, spec in sides.items(rows.get("1", [])):
            wide, tall, sill, _ = sides.size(kind, spec)
            if kind == "square":
                for q in (at * w.len - wide / 2 - 0.14, at * w.len + wide / 2):
                    w.slab(q, q + 0.14, z + sill - 0.05, z + sill + tall + 0.1, 0.04, "trim")
        for at, kind, spec in sides.items(rows.get("2", [])):
            wide, tall, sill, _ = sides.size(kind, spec)
            c, r, foot = at * w.len, wide / 2, z + floor + sill
            spring = foot + tall - r
            if r < 0.7:  # a small window in a blind arch
                sides.ring(w, c, spring, 0.95, 0.22, "ring", out=0.03, n=12)
                for q in (c - 1.17, c + 0.95):
                    w.flat(q, q + 0.22, foot - 0.1, spring, "ring", 0.03)
                continue
            cased(w, c, foot, spring, r)
            fan(w, c, spring, r)
            w.flat(c - 0.78, c + 0.78, foot - 0.74, foot - 0.2, "pale", 0.012)
            w.flat(c - 0.72, c + 0.72, foot - 0.68, foot - 0.66, "shade", 0.018)
            w.flat(c - 0.72, c + 0.72, foot - 0.28, foot - 0.26, "shade", 0.018)
            for q in (c - 0.72, c + 0.7):
                w.flat(q, q + 0.02, foot - 0.68, foot - 0.26, "shade", 0.018)
    mid, face = 10.75, a.side("e")[0][0]
    # seen from the street its left end is the southern one
    c = h.xy(face + 0.95, mid)
    m.box(c, h.v, (1.8, 0.95), h.ground(*h.xy(face + 1.9, mid)) - 0.3, z - 0.01, STONE)
    front(
        m,
        h.xy(face, mid - 1.65),
        h.xy(face, mid + 1.65),
        1.6,
        z,
        z + 3.05,
        0.75,
        2,
        0.19,
        (STONE, STONE, STONE, PALE),
    )
    w = Wall(m, h.xy(face, mid - 1.65), h.xy(face, mid + 1.65), h.mats | more)
    for s0, s1 in ((0.05, 0.4), (2.9, 3.25)):
        w.slab(s0, s1, z, z + 2.75, 0.1, "stone")
    m.box(w.at(0.62, 0, 0.12)[:2], w.u, (0.09, 0.09), z + 1.85, z + 2.2, IRON, bottom=True)


def cased(w, c, foot, z, r):
    """The broad pale casing round an arched window from the sill to the crown, the raised ring of
    brick outside it, the frame in the opening and the rail where its two sashes meet."""
    wide, out = 0.18, -0.16 + 0.035
    sides.ring(w, c, z, r + wide, 0.12, "ring", out=0.075, n=16)
    sides.ring(w, c, z, r - 0.01, wide + 0.01, "casing", out=0.055, n=16)
    for q in (c - r - wide, c + r):
        w.slab(q, q + wide, foot, z, 0.055, "casing")
    for q in (c - r - wide - 0.12, c + r + wide):
        w.flat(q, q + 0.12, foot - 0.1, z, "ring", 0.03)
    w.slab(c - r - wide - 0.06, c + r + wide + 0.06, foot - 0.14, foot, 0.1, "trim")
    sides.ring(w, c, z, r - 0.09, 0.09, "frame", out=out, n=16)
    for q in (c - r, c + r - 0.09):
        w.flat(q, q + 0.09, foot, z, "frame", out)
    w.flat(c - r, c + r, foot, foot + 0.1, "frame", out)
    mid = (foot + z) / 2
    w.flat(c - r, c + r, mid - 0.06, mid + 0.06, "frame", out + 0.01)


def fan(w, c, z, r):
    """The bars in the round head of a window: a small half circle and the rays round it."""
    out = -0.16 + 0.03
    sides.ring(w, c, z, r * 0.42, 0.03, "frame", out=out)
    w.flat(c - r, c + r, z - 0.02, z + 0.02, "frame", out)
    for k in range(1, 6):
        t = math.pi * k / 6
        u, v = (math.cos(t), math.sin(t)), (-math.sin(t) * 0.014, math.cos(t) * 0.014)
        q = [(r * 0.42, -1), (r - 0.02, -1), (r - 0.02, 1), (r * 0.42, 1)]
        w.m.poly([w.at(c + u[0] * d + v[0] * s, z + u[1] * d + v[1] * s, out) for d, s in q],
                 w.mats["frame"])  # fmt: skip


def forecourt(h):
    """The pergola of thick white piers on a low brick wall at the right corner, tables under green
    umbrellas on the terrace, the two boxes for books. Seen in October 2026; where each of them
    stands is a guess."""
    m = h.m
    x0, x1, y0, y1 = 10.7, 14.2, 21.4, 23.9
    top = h.ground(*h.xy((x0 + x1) / 2, y1)) + 2.75
    for x, y in ((x0, y1), ((x0 + x1) / 2, y1), (x1, y1), (x1, y0 + 0.25)):
        g = h.ground(*h.xy(x, y))
        m.box(h.xy(x, y), h.u, (0.26, 0.26), g - 0.4, g + 0.6, h.mats["wall"])
        m.box(h.xy(x, y), h.u, (0.21, 0.21), g + 0.6, top, WHITE)
    for c, half in ((((x0 + x1) / 2, y1), ((x1 - x0) / 2, 0.12)),):
        g = h.ground(*h.xy(*c))
        m.box(h.xy(*c), h.u, half, g - 0.4, g + 0.5, h.mats["wall"])
        m.box(h.xy(*c), h.u, (half[0] + 0.4, 0.15), top, top + 0.25, WHITE, bottom=True)
    m.box(h.xy(x1, (y0 + y1) / 2), h.v, ((y1 - y0) / 2, 0.15), top, top + 0.25, WHITE, bottom=True)
    for k in range(6):
        x = x0 + (x1 - x0) * k / 5
        m.box(h.xy(x, (y0 + y1) / 2), h.v, ((y1 - y0) / 2 + 0.2, 0.05), top + 0.25, top + 0.4,
              WHITE, bottom=True)  # fmt: skip
    for x, y in ((17.0, 15.0), (19.4, 16.0), (17.6, 17.8)):
        c = h.xy(x, y)
        g = h.ground(*c)
        turned(
            m, c, [(0.25, g - 0.1), (0.25, g + 0.06), (0.03, g + 0.08), (0.03, g + 2.4)], IRON, 8
        )
        turned(
            m, c, [(0.0, g + 0.7), (0.45, g + 0.7), (0.45, g + 0.74), (0.0, g + 0.74)], WHITE, 12
        )
        turned(m, c, [(0.0, g + 2.32), (1.25, g + 2.1), (1.25, g + 2.14), (0.0, g + 2.6)], GREEN, 8)
        for t in (0.4, 2.5, 4.6):
            q = (c[0] + 0.8 * math.cos(t), c[1] + 0.8 * math.sin(t))
            m.box(q, (math.cos(t), math.sin(t)), (0.2, 0.2), g - 0.1, g + 0.45, IRON)
    # the wall of brown-red stone along the slope, the bed with the white memorial stone
    sloped(h, (28.9, 13.2), (28.9, 29.0), 0.2, 0.7, REDSTONE)
    garden.bed(
        m, [h.xy(*q) for q in ((26.6, 3.4), (29.6, 3.4), (29.6, 8.6), (26.6, 8.6))], h.ground
    )
    c = h.xy(28.6, 6.0)
    m.box(c, h.v, (0.5, 0.22), h.ground(*c) - 0.3, h.ground(*c) + 0.85, WHITE)
    for x, y, r in ((27.3, 4.3, 0.6), (27.2, 5.6, 0.7), (27.3, 7.0, 0.65), (28.3, 7.8, 0.55),
                    (28.6, 4.2, 0.5)):  # fmt: skip
        garden.bush(m, h.xy(x, y), h.ground(*h.xy(x, y)) - 0.05, r, 0.5 + 0.7 * r)
    for y in (8.0, 8.9):
        c = h.xy(19.6, y)
        g = h.ground(*c)
        m.box(c, h.u, (0.38, 0.36), g - 0.2, g + 1.3, looks.paint("#c9ccca"))
        m.box(h.xy(19.99, y), h.u, (0.01, 0.24), g + 0.95, g + 1.1, IRON, bottom=True)


def build(m, p):
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        known = TABLE[b["id"]]
        b = b | (FRAME if b["id"] == ANNEX else {})
        if b["id"] == LIBRARY:
            b = b | {"low": b["low"] - DOWN}
        kind = {HALL: Hall, LIBRARY: Library}.get(b["id"], houses.House)
        h = kind(m, b, looks.home_mats(b, known), p.z)
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(1 if b["id"] == ANNEX else 2)
        if b["id"] == HALL:
            entrance(h)
            foot(h)
            dressed(h)
            forecourt_of_hall(h)
            back_roofs(h)
            tower(h)
            pole(h)
            with m.inferred():
                planting(h)
        elif b["id"] == LIBRARY:
            library(h)
            with m.inferred():
                forecourt(h)
        else:
            with m.inferred():
                doors_down(h)
        if h.doorway:
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
