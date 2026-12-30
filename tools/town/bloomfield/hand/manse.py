"""The Manse and the Parish House of the Church on the Green, from the drawings of the Historic
American Buildings Survey (NJ-370, NJ-371, measured in 1936, public domain, on Wikimedia Commons).
All measures are the sheets' feet. Places and what was built on since are from the plan and the 2023
scan. UNVERIFIED: the colours, today's shutters, and the walls of the later wings."""

import math

from civic import Site
from forms import column
from looks import material
from openings import Face, arch, bar, pane, slope
from shapely.geometry import LineString, Polygon, box
from shapes import cdt

MANSE, PARISH = "s103_195", "1075613363"
IDS = {MANSE, PARISH}
FT = 0.3048
WHITE = ("", "trim_eeebe0", "#eeebe0")
SIDING = material("siding", "#e9e6db")
BROWN = ("stone", "wall_stone_8b7a6e", "#8b7a6e")
LINTEL = ("", "stone_8a6d5f", "#8a6d5f")
BRICK = material("brick", "#875040")
GLASS = ("glass", "window", "#2b3640")
DARK = ("wood", "trim_27332d", "#27332d")
SHINGLE = ("shingle", "roof_857d72", "#857d72")
SLATE = ("shingle", "roof_5c5b60", "#5c5b60")
DOOR = ("wood", "door_3c4a42", "#3c4a42")
IRON = ("metal", "trim_1c1d1f", "#1c1d1f")
STEP = material("brick", "#86594a")
MATS = {"wall": SIDING, "trim": WHITE, "frame": WHITE, "glass": GLASS, "dark": DARK, "door": DOOR,
        "stone": BROWN, "lintel": LINTEL, "iron": IRON}  # fmt: skip
BRICKS = {**MATS, "wall": BRICK}

WIDE, DEEP = 44.33, 30.33  # the manse
SILL, FIRST, SECOND, ATTIC, CORNICE = 3.17, 3.87, 14.12, 23.62, 23.63
BREAK, RIDGE = CORNICE + 10.0, CORNICE + 13.5
BAYS = (5.67, 12.88, 22.17, 31.46, 38.67)

ADDED = [(120.55, 222.65), (128.86, 221.79), (129.48, 227.76), (135.45, 227.15), (136.56, 237.95),
         (122.7, 239.4), (121.6, 228.6)]  # fmt: skip


class Feet(Site):
    """A site whose metres along, behind and up are the sheets' feet."""

    def at(self, s, d):
        return super().at(s * FT, d * FT)

    def z(self, h):
        return self.low + h * FT

    def wall(self, a, b, mats=MATS):
        return Feet.Wall(self.m, self.at(*a), self.at(*b), mats)

    class Wall(Face):
        """A face that takes feet along it; heights stay the plan's metres."""

        def at(self, s, z, out=0.0):
            return super().at(s * FT, z, out)

        @property
        def feet(self):
            return self.len / FT


def manse_site(m):
    return Feet(m, (98.166, 202.334), (97.614, 188.835), 42.3)


def parish_site(m):
    return Feet(m, (108.17, 241.09), (107.066, 230.346), 42.15)


def footprint():
    a, p = manse_site(None), parish_site(None)
    parts = [a.rect(0, WIDE, 0, DEEP), a.rect(-19.5, 0, 6.4, 21.5),
             a.rect(WIDE, WIDE + 9.8, 0, DEEP), a.rect(16.0, 27.0, DEEP, DEEP + 3.6),
             p.rect(0, 35.25, 0, 47.83), p.rect(12.9, 22.35, -8.1, 0), ADDED]  # fmt: skip
    shape = Polygon()
    for q in parts:
        shape = shape.union(Polygon(q).buffer(0.02))
    return shape


def sash(w, z, s, half, foot, high, panes=(3, 4), shut=True, cap=True):
    """A window of small panes: its frame, the capped head, a pair of shutters."""
    hole = pane(s, half, z(foot), z(foot + high))
    a, b, c, d = s - half, s + half, z(foot), z(foot + high)
    lines = [[(a + (b - a) * k / panes[0], c), (a + (b - a) * k / panes[0], d)]
             for k in range(1, panes[0])]  # fmt: skip
    lines += [[(a, c + (d - c) * k / panes[1]), (b, c + (d - c) * k / panes[1])]
              for k in range(1, panes[1])]  # fmt: skip
    bars(w, hole, lines, 0.1)
    w.slab(a - 0.3, b + 0.3, c - 0.09, c, 0.07, "trim")
    if cap:
        w.slab(a - 0.35, b + 0.35, d, d + 0.14, 0.05, "trim")
        w.slab(a - 0.55, b + 0.55, d + 0.14, d + 0.22, 0.13, "trim")
    if shut:
        for x in (a - 0.12 - 1.25, b + 0.12):
            w.slab(x, x + 1.25, c, d, 0.05, "dark")
            for k in range(1, 3):
                mid = c + (d - c) * k / 3
                w.flat(x + 0.12, x + 1.13, mid - 0.02, mid + 0.02, "dark", 0.065)
    return hole


def bars(w, hole, lines, wide, mat="frame", depth=0.1):
    """Muntins `wide` feet across, in walls that count feet along and metres up."""
    parts = [LineString(q).buffer(wide * (1.0 if q[0][0] == q[1][0] else FT) / 2, cap_style="flat")
             for q in lines]  # fmt: skip
    shape = Polygon(hole)
    x0, z0, x1, z1 = shape.bounds
    parts += [box(x0, z0, x0 + 0.18, z1), box(x1 - 0.18, z0, x1, z1), box(x0, z0, x1, z0 + 0.055),
              box(x0, z1 - 0.055, x1, z1)]  # fmt: skip
    for q in parts:
        w.sheet(q.intersection(shape), mat, -depth + 0.04)


# --- the manse -------------------------------------------------------------------------------


def manse(m):
    site = manse_site(m)
    z = site.z
    w = site.wall((0, 0), (WIDE, 0))
    first = [sash(w, z, s, 1.5, FIRST + 2.67, 5.5) for s in BAYS if s != 22.17]
    second = [sash(w, z, s, 1.42, SECOND + 2.25, 4.5) for s in BAYS]
    holes = [*first, *second, entrance(site, w, z)]
    w.skin(pane(WIDE / 2, WIDE / 2, z(SILL), z(CORNICE)), holes, "wall", 0.1)
    back = site.wall((WIDE, DEEP), (0, DEEP))
    spots = [(5.2, 7.0), (8.4, 7.0), (11.6, 7.0), (32.0, 6.54), (38.0, 6.54)]
    holes = [sash(back, z, s, 1.42, f, 5.0, shut=False) for s, f in spots]
    holes += [sash(back, z, s, 1.42, SECOND + 2.25, 4.5) for s in (5.7, 13.6, 31.5, 38.6)]
    holes.append(sash(back, z, 22.2, 1.6, SECOND - 1.2, 5.0))
    back.skin(pane(WIDE / 2, WIDE / 2, z(SILL), z(CORNICE)), holes, "wall", 0.1)
    for a, b, k in (((WIDE, 0), (WIDE, DEEP), 0), ((0, DEEP), (0, 0), 1)):
        end = site.wall(a, b)
        low = (3.1, 17.0, 27.2) if k == 0 else (17.3, 27.3)
        holes = [sash(end, z, s, 1.3, FIRST + 2.67, 5.5, shut=False) for s in low]
        holes += [sash(end, z, s, 1.35, SECOND + 2.25, 4.5) for s in (3.2, DEEP - 3.2)]
        holes += [sash(end, z, s, 1.2, ATTIC + 1.25, 3.83, (3, 3)) for s in (9.6, DEEP - 9.6)]
        end.slab(DEEP / 2 - 1.45, DEEP / 2 + 1.45, z(SECOND + 2.25), z(SECOND + 6.75), 0.05, "dark")
        eave = z(CORNICE + 1.1)  # up into the roof, whose edge hangs out over the wall
        line = [(0, z(SILL)), (DEEP, z(SILL)), (DEEP, eave), (DEEP - 10.0, z(BREAK)),
                (DEEP / 2, z(RIDGE - 0.1)), (10.0, z(BREAK)), (0, eave)]  # fmt: skip
        end.skin(line, holes, "wall", 0.1)
        end.slab(0, DEEP, z(CORNICE - 1.6), z(CORNICE - 1.45), 0.05, "trim")
    for a, b in (((0, 0), (WIDE, 0)), ((WIDE, 0), (WIDE, DEEP)), ((WIDE, DEEP), (0, DEEP)),
                 ((0, DEEP), (0, 0))):  # fmt: skip
        foot = site.wall(a, b)
        n = foot.feet
        lights = (
            [pane(s, 1.6, z(0.35), z(2.95)) for s in (5.9, 13.3, 31.0, 38.4)] if a == (0, 0) else []
        )
        foot.skin(pane(n / 2, n / 2, z(-3.0), z(SILL)), lights, "stone", 0.12)
        for s in (0.25, n - 0.25):  # the corner boards
            foot.slab(s - 0.25, s + 0.25, z(SILL), z(CORNICE - 1.5), 0.03, "trim")
    roof(site)
    with m.inferred():
        wings(site)


def entrance(site, w, z):
    """The door with its side lights under a fan light, and the porch on two pairs of columns."""
    m, c, floor = site.m, WIDE / 2, FIRST
    hole = [
        (c - 3.0, z(floor)),
        (c + 3.0, z(floor)),
        (c + 3.0, z(floor + 7.0)),
        *(
            (
                c + 2.9 * math.cos(math.pi * k / 12),
                z(floor + 7.1 + 1.95 * math.sin(math.pi * k / 12)),
            )
            for k in range(13)
        ),
        (c - 3.0, z(floor + 7.0)),
    ]
    w.flat(c - 1.5, c + 1.5, z(floor), z(floor + 6.4), "door", -0.05)
    for x in (-0.65, 0.65):
        for a, b in ((0.5, 2.0), (2.35, 2.9), (3.3, 4.8), (5.2, 5.9)):
            w.slab(
                c + x - 0.45, c + x + 0.45, z(floor + a), z(floor + b), -0.02, "door", back=-0.05
            )
    for k in (-1, 1):
        a, b = sorted((c + k * 1.5, c + k * 1.85))
        w.slab(a, b, z(floor), z(floor + 6.7), 0.03, "trim", back=-0.1)
        a, b = sorted((c + k * 2.6, c + k * 3.0))
        w.slab(a, b, z(floor), z(floor + 6.7), 0.03, "trim", back=-0.1)
        a, b = sorted((c + k * 1.85, c + k * 2.6))
        w.slab(a, b, z(floor), z(floor + 2.3), 0.0, "trim", back=-0.1)
        for h in (3.4, 4.5, 5.6):
            w.flat(a, b, z(floor + h), z(floor + h + 0.1), "trim", -0.06)
    w.slab(c - 3.0, c + 3.0, z(floor + 6.4), z(floor + 7.1), 0.05, "trim", back=-0.1)
    fan = [
        LineString(
            [(c, z(floor + 7.1)), (c + 2.9 * math.cos(t), z(floor + 7.1 + 1.95 * math.sin(t)))]
        )
        for t in (math.pi * k / 8 for k in range(1, 8))
    ]
    for q in fan:
        w.sheet(q.buffer(0.03), "frame", -0.06)
    # brick steps, columns, the open pediment
    site.m.prism(site.rect(c - 4.3, c + 4.3, -4.58, 0.0), z(-1.0), z(3.3), STEP)
    for k in range(5):
        site.m.prism(site.rect(c - 4.3, c + 4.3, -4.58 - (k + 1), -4.58 - k + 0.05), z(-1.0),
                     z(3.3 - 0.62 * (k + 1)), STEP)  # fmt: skip
    top = 3.3 + 7.5
    for x in (-3.45, 3.45):
        column(m, site.at(c + x, -3.5), 0.1, z(3.3), z(top), WHITE, 12)
        m.box(site.at(c + x, -3.5), site.u, (0.15, 0.15), z(3.3), z(3.45), WHITE)
        m.box(site.at(c + x, -3.5), site.u, (0.15, 0.15), z(top - 0.2), z(top), WHITE, True)
        m.prism(site.rect(c + x - 0.32, c + x + 0.32, -3.9, 0), z(top), z(top + 1.25), WHITE, True)
        side = 1 if x > 0 else -1
        q = [(*site.at(c + x + side * 1.0, d), z(top + 1.25)) for d in (-4.5, 0.0)]
        r = [(*site.at(c, d), z(top + 3.6)) for d in (-4.5, 0.0)]
        pts = [q[0], r[0], r[1], q[1]] if side < 0 else [r[0], q[0], q[1], r[1]]
        slope(m, pts, SHINGLE, 0.1, WHITE)
        rail = [
            (*site.at(c + x * 1.18, d), z(h)) for d, h in ((0, 5.85), (-4.6, 5.85), (-9.4, 2.75))
        ]
        for a, b in zip(rail, rail[1:], strict=False):
            bar(m, a, b, 0.016, IRON)
            for t in (0.1, 0.3, 0.5, 0.7, 0.9):
                p = [a[i] + (b[i] - a[i]) * t for i in range(3)]
                m.box(p[:2], site.u, (0.008, 0.008), p[2] - 0.8, p[2], IRON)
    front = site.wall((c - 4.4, -4.3), (c + 4.4, -4.3))
    tri = Polygon([(0.2, z(top + 1.25)), (8.6, z(top + 1.25)), (4.4, z(top + 3.45))])
    bow = Polygon(
        [
            (
                4.4 + 2.9 * math.cos(math.pi * k / 12),
                z(top + 0.7 + 1.7 * math.sin(math.pi * k / 12)),
            )
            for k in range(13)
        ]
    )
    front.sheet(tri.difference(bow), "trim")
    return hole


def roof(site):
    """The gambrel of wood shingles, 12 in 12 and 8 in 12, its dormers and the two stacks."""
    m, z = site.m, site.z
    out, over = 1.45, 1.3
    prof = [(-out, CORNICE + 0.05), (10.0, BREAK + 0.15), (DEEP / 2, RIDGE + 0.1)]
    for k in (0, 1):
        for (d0, h0), (d1, h1) in zip(prof, prof[1:], strict=False):
            q = [(-over, d0, h0), (WIDE + over, d0, h0), (WIDE + over, d1, h1), (-over, d1, h1)]
            pts = [(*site.at(s, d if k == 0 else DEEP - d), z(h)) for s, d, h in q]
            slope(m, pts if k == 0 else pts[::-1], SHINGLE, 0.09, WHITE)
        a, b = (-out, 0.0) if k == 0 else (DEEP, DEEP + out)
        m.prism(
            site.rect(-over, WIDE + over, a, b), z(CORNICE - 0.75), z(CORNICE - 0.05), WHITE, True
        )
        w = site.wall((0, 0), (WIDE, 0)) if k == 0 else site.wall((WIDE, DEEP), (0, DEEP))
        w.slab(0, WIDE, z(CORNICE - 1.55), z(CORNICE - 0.75), 0.06, "trim")
        n = 34
        for i in range(n + 1):  # the dentils
            s = 0.4 + (WIDE - 0.8) * i / n
            w.slab(s - 0.2, s + 0.2, z(CORNICE - 1.0), z(CORNICE - 0.75), 0.2, "trim")
        for s in (9.5, WIDE / 2, WIDE - 9.5):
            dormer(site, s, k)
    for s0, s1 in ((0.2, 2.1), (WIDE - 2.1, WIDE - 0.2)):
        m.prism(site.rect(s0, s1, DEEP / 2 - 2.6, DEEP / 2 + 2.6), z(BREAK), z(RIDGE + 3.7), BRICK)
        m.prism(site.rect(s0 - 0.2, s1 + 0.2, DEEP / 2 - 2.8, DEEP / 2 + 2.8), z(RIDGE + 3.7),
                z(RIDGE + 4.1), LINTEL, True)  # fmt: skip


def dormer(site, s, k):
    m, z = site.m, site.z
    d, foot, eave, peak, half = 1.0, ATTIC + 1.3, 30.3, 32.1, 1.95
    at = (lambda x, y: (s + x, y)) if k == 0 else (lambda x, y: (WIDE - s - x, DEEP - y))
    w = site.wall(at(-half, d), at(half, d))
    head = z(ATTIC + 1.92 + 4.75)
    hole = arch(half, 1.25 * FT, z(ATTIC + 1.92), head, 6)
    c = half
    hole = [(c + (x - c) / FT if abs(x - c) < 0.5 else x, h) for x, h in hole]
    bars(
        w,
        hole,
        [[(c, z(ATTIC)), (c, head)], [(c - 2, z(ATTIC + 4.3)), (c + 2, z(ATTIC + 4.3))]],
        0.09,
    )
    face = [(0, z(foot)), (2 * c, z(foot)), (2 * c, z(eave)), (c, z(peak - 0.1)), (0, z(eave))]
    w.skin(face, [hole], "trim", 0.1)
    for x in (0.2, 2 * c - 0.2):
        w.slab(x - 0.2, x + 0.2, z(foot), z(eave - 0.2), 0.06, "trim")
    for x in (-half, half):  # the cheeks, down to the shingles
        a, b = at(x, d), at(x, 9.0)
        side = site.wall(b, a) if x < 0 else site.wall(a, b)
        run = 8.0
        pts = [(0, z(foot - 0.6)), (run, z(BREAK - 0.8)), (run, z(eave)), (0, z(eave))]
        pts = pts if x > 0 else [(run - q, h) for q, h in pts][::-1]
        side.sheet(Polygon(pts).buffer(0), "wall")
    for x in (-1, 1):
        q = [(*site.at(*at(x * (half + 0.5), y)), z(eave - 0.35)) for y in (d - 0.5, 8.5)]
        r = [(*site.at(*at(0, y)), z(peak)) for y in (d - 0.5, 10.0)]
        pts = [q[0], r[0], r[1], q[1]] if x < 0 else [r[0], q[0], q[1], r[1]]
        slope(m, pts, SHINGLE, 0.08, WHITE)


def wings(site):
    """Later than 1800: the study at the north end, the porch at the south one, the back porch."""
    m, z = site.m, site.z
    ring = [(-19.5, 0.4 + 6.0), (0, 0.4 + 6.0), (0, 21.5), (-19.5, 21.5)]
    for i in (0, 2, 3):
        w = site.wall(ring[i], ring[(i + 1) % 4])
        n = w.feet
        spots = (n * 0.22, n * 0.78) if i != 3 else (n * 0.3, n * 0.7)
        holes = [sash(w, z, s, 1.6, FIRST + 2.4, 5.6, shut=False) for s in spots]
        w.skin(pane(n / 2, n / 2, z(SILL), z(13.6)), holes, "wall", 0.1)
        w.slab(-0.3, n + 0.3, z(12.9), z(13.9), 0.2, "trim")
        w.flat(0, n, z(-3.0), z(SILL), "stone")
        if i == 0:
            w.slab(n / 2 - 1.6, n / 2 + 1.6, z(FIRST), z(FIRST + 7.4), 0.04, "door")
            w.slab(n / 2 - 2.2, n / 2 + 2.2, z(FIRST + 7.4), z(FIRST + 8.0), 0.25, "trim")
    m.poly([(*site.at(*q), z(13.8)) for q in ring], ("roof", "roof_4a4c4d", "#4a4c4d"))
    c = -9.75
    for k in range(5):
        m.prism(site.rect(c - 2.6, c + 2.6, 6.4 - 1.0 * (k + 1), 6.4 - 1.0 * k + 0.05), z(-1),
                z(FIRST - 0.68 * (k + 1)), STEP)  # fmt: skip
    a, b = WIDE, WIDE + 9.8
    m.prism(site.rect(a, b, 0, DEEP), z(-3), z(SILL), BROWN)
    m.prism(site.rect(a, b + 0.6, -0.6, DEEP + 0.6), z(12.2), z(13.5), WHITE, True)
    for d in (0.9, 10.6, 19.8, DEEP - 0.9):
        column(m, site.at(b - 0.7, d), 0.13, z(SILL), z(12.2), WHITE, 12)
    rail = [((a, 0.6), (b - 0.7, 0.6)), ((b - 0.7, 0.6), (b - 0.7, DEEP - 0.6)),
            ((b - 0.7, DEEP - 0.6), (a, DEEP - 0.6))]  # fmt: skip
    for p, q in rail:
        for h in (SILL + 0.4, SILL + 2.7):
            bar(m, (*site.at(*p), z(h)), (*site.at(*q), z(h)), 0.03, WHITE)
        n = int(math.dist(p, q) / 0.5)
        for k in range(1, n):
            c = [p[i] + (q[i] - p[i]) * k / n for i in (0, 1)]
            m.box(
                site.at(*c), site.u, (0.018, 0.018), z(SILL + 0.4), z(SILL + 2.7), WHITE, top=False
            )
    m.prism(site.rect(16.0, 27.0, DEEP, DEEP + 3.6), z(-2.0), z(13.0), SIDING)
    m.prism(site.rect(15.6, 27.4, DEEP, DEEP + 4.2), z(13.0), z(13.5), SHINGLE, True)


# --- the parish house -------------------------------------------------------------------------


def parish(m):
    """Red brick with brick pilasters under a broad white entablature and a low front gable."""
    site = parish_site(m)
    z, f, deep = site.z, 35.25, 47.83
    cap, eave, top = 14.17, 17.9, 26.2  # over the ground: the sheet's feet and one of plinth
    half = f / 2
    for k, (a, b) in enumerate((((0, 0), (f, 0)), ((f, 0), (f, deep)), ((f, deep), (0, deep)),
                                ((0, deep), (0, 0)))):  # fmt: skip
        w = site.wall(a, b, BRICKS)
        n = w.feet
        if k == 0:
            spots = (6.4, f - 6.4)
        elif k == 2:
            spots = (29.0,)
        else:
            spots = [8.9 + 10.05 * i for i in range(4)] if k == 1 else [
                n - 8.9 - 10.05 * i for i in range(4)]  # fmt: skip
        holes = [sash(w, z, s, 1.95, 3.92, 8.1, (4, 6), False, False) for s in spots]
        for s in spots:
            w.slab(s - 2.4, s + 2.4, z(12.05), z(12.9), 0.03, "lintel")
            w.slab(s - 2.4, s + 2.4, z(3.5), z(3.92), 0.08, "lintel")
        line = [(0, z(0.9)), (n, z(0.9)), (n, z(eave)), (0, z(eave))]
        if k in (0, 2):
            line = [*line[:3], (half, z(top - 0.3)), line[3]]
        w.skin(line, holes, "wall", 0.12)
        w.slab(0, n, z(-3.0), z(1.0), 0.05, "stone")
        posts = (1.0, 11.9, f - 11.9, f - 1.0) if k == 0 else (1.0, n - 1.0)
        for s in posts:
            w.slab(s - 1.0, s + 1.0, z(1.0), z(cap - 0.9), 0.08, "wall")
            w.slab(s - 1.12, s + 1.12, z(cap - 0.9), z(cap), 0.13, "trim")
        w.slab(-0.35, n + 0.35, z(cap), z(16.0), 0.1, "trim")
        w.slab(-0.45, n + 0.45, z(16.0), z(eave - 0.45), 0.14, "trim")
        w.slab(-1.1, n + 1.1, z(eave - 0.45), z(eave), 0.33, "trim")
        if k in (0, 2):  # the sloping boards of the gable
            rake = LineString(
                [(-0.6, z(eave + 0.05)), (half, z(top - 0.15)), (n + 0.6, z(eave + 0.05))]
            )
            edge = Polygon([*rake.coords, *[(s, h - 0.32) for s, h in rake.coords][::-1]])
            w.raised(edge.intersection(box(-1, z(eave), n + 1, z(99))), "trim", 0.22)
    for k in (0, 1):
        q = [
            (-1.2, -1.1, eave),
            (half, -1.1, top),
            (half, deep + 1.1, top),
            (-1.2, deep + 1.1, eave),
        ]
        pts = [(*site.at(s if k == 0 else f - s, d), z(h + 0.1)) for s, d, h in q]
        slope(m, pts if k == 0 else pts[::-1], SLATE, 0.1, WHITE)
    m.prism(site.rect(half - 1.5, half + 1.5, deep - 3.4, deep - 1.2), z(24), z(32.0), BRICK)
    m.prism(
        site.rect(half - 1.7, half + 1.7, deep - 3.6, deep - 1.0), z(31.6), z(32.2), BRICK, True
    )
    vestibule(site, half, z)
    with m.inferred():
        added(m)


def vestibule(site, half, z):
    """The white porch before the door, panelled, with its own slate gable."""
    m, a, b, d = site.m, half - 4.7, half + 4.7, -8.0
    for k, (p, q) in enumerate((((a, 0), (a, d)), ((a, d), (b, d)), ((b, d), (b, 0)))):
        w = site.wall(p, q)
        n = w.feet
        line = [(0, z(0.8)), (n, z(0.8)), (n, z(9.6)), (0, z(9.6))]
        holes = []
        if k == 1:
            line = [*line[:3], (n / 2, z(13.2)), line[3]]
            for x in (-1.1, 1.1):
                w.slab(n / 2 + x - 1.02, n / 2 + x + 1.02, z(1.0), z(8.9), 0.02, "door")
                light = arch(n / 2, 0.3, z(4.3), z(8.2), 5)
                light = [(n / 2 + x + (s - n / 2) * 2.1, h) for s, h in light]
                w.sheet(Polygon(light), "glass", 0.03)
                w.slab(n / 2 + x - 0.65, n / 2 + x + 0.65, z(1.5), z(3.8), 0.04, "door")
            cols = (1.15, n - 1.15)
        else:
            holes = [sash(w, z, n / 2, 1.3, 3.9, 4.8, (3, 4), False, False)]
            cols = (1.0, n - 1.0)
        for s in cols:
            for h0, h1 in ((1.5, 3.4), (4.0, 7.2), (7.6, 9.0)):
                w.slab(s - 0.6, s + 0.6, z(h0), z(h1), 0.03, "trim")
        w.skin(line, holes, "trim", 0.1)
        w.slab(0, n, z(-3.0), z(0.85), 0.04, "stone")
    for k in (0, 1):
        q = [(a - 1.0, d - 0.8, 9.5), (half, d - 0.8, 13.6), (half, 0, 13.6), (a - 1.0, 0, 9.5)]
        pts = [(*site.at(s if k == 0 else 2 * half - s, y), z(h)) for s, y, h in q]
        slope(m, pts if k == 0 else pts[::-1], SLATE, 0.12, WHITE)


def added(m):
    """The low brick wing behind, in the plan's outline, under two crossed roofs."""
    low, eave, pitch = 42.04, 3.55, 0.43
    z = lambda h: low + h  # noqa: E731
    ring = ADDED
    for a, b in zip(ring, [*ring[1:], ring[0]], strict=True):
        w = Face(m, a, b, BRICKS)
        n = max(1, int(w.len / 2.9))
        holes = []
        for k in range(n):
            s = w.len * (k + 0.5) / n
            hole = pane(s, 0.5, z(1.1), z(2.9))
            w.bars(
                hole,
                [[(s, z(1)), (s, z(3))], [(s - 1, z(2.0)), (s + 1, z(2.0))]],
                0.05,
                "frame",
                0.12,
                0.06,
            )
            w.slab(s - 0.6, s + 0.6, z(1.0), z(1.1), 0.05, "lintel")
            holes.append(hole)
        w.skin(pane(w.len / 2, w.len / 2, z(-0.6), z(eave)), holes, "wall", 0.12)
        w.slab(-0.1, w.len + 0.1, z(eave - 0.25), z(eave), 0.15, "trim")
    # ridge along the wing, and the cross gable toward the lawn
    a, b, c, d = (122.7, 239.4), (121.6, 228.6), (135.45, 227.15), (136.56, 237.95)
    mid = lambda p, q: ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)  # noqa: E731
    top = eave + pitch * math.dist(a, b) / 2
    r, e = mid(a, b), mid(c, d)
    m.poly([(*b, z(eave)), (*c, z(eave)), (*e, z(top)), (*r, z(top))], SLATE)
    m.poly([(*d, z(eave)), (*a, z(eave)), (*r, z(top)), (*e, z(top))], SLATE)
    m.poly([(*c, z(eave)), (*d, z(eave)), (*e, z(top))], BRICK)
    p, q = ADDED[0], ADDED[1]
    g = mid(p, q)
    u = (r[0] - b[0], r[1] - b[1])
    size = math.hypot(*u)
    u = (u[0] / size, u[1] / size)
    peak = eave + 0.51 * math.dist(p, q) / 2
    far = (g[0] + u[0] * 10.0, g[1] + u[1] * 10.0)
    back = [(x + u[0] * 6.0, y + u[1] * 6.0) for x, y in (p, q)]
    m.poly([(*p, z(eave)), (*g, z(peak)), (*far, z(peak)), (*back[0], z(eave))], SLATE)
    m.poly([(*g, z(peak)), (*q, z(eave)), (*back[1], z(eave)), (*far, z(peak))], SLATE)
    m.poly([(*p, z(eave)), (*q, z(eave)), (*g, z(peak))], BRICK)


def walk(m, p):
    """The short walk from the green's path to the steps."""
    a = manse_site(None)
    steps = [a.at(19.6, -4.3), a.at(24.8, -4.3)]
    ring = [*steps, (90.2, 197.2), (90.2, 195.6)]
    ring = ring if Polygon(ring).is_valid else [*steps, ring[3], ring[2]]
    for t in cdt(Polygon(ring).segmentize(2.0)):
        m.poly([(x, y, p.z(x, y) + 0.035) for x, y in t], ("concrete", "sidewalk", "#8d8982"))


def build(m, p):
    walk(m, p)
    manse(m)
    parish(m)
