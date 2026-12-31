"""Houses that the kit builds from their looks (looks/-4_0.json), each with the few things that a
look cannot say. From photographs of 1978-79: a lattice of boards in a front gable (white in
October 2026), the finials on two towers, a tower with a dark ground floor and a round top storey
with diamond panes, and a house with round hoods over its windows, arched bargeboards and a
bracketed cornice on its porch. Seen in the street in October 2026: a small balcony behind two
round arches, a fan in an arched attic window, tan diamonds in the lattice, a copper finial.
UNVERIFIED: all sizes, the number of the lattice's boards, and where the tower's top windows are."""

import math
from pathlib import Path

import houses
import looks
import porches
import sides
from facade import Wall
from shapely.geometry import Point, Polygon

LATTICE, BALCONY = "s-509_59", "s-602_45"
FINIALS = {"s-576_90": "point", "s-494_16": "ball"}
TOWER, HOODS = "s-576_90", "s-554_117"
FAN = "s-618_29"
IDS = (LATTICE, BALCONY, *FINIALS, HOODS, FAN)
DARK, COPPER, TAN = (looks.paint(c) for c in ("#4a4d50", "#a8553a", "#d6bd84"))


class House(houses.House):
    """A house of the kit with the work in its front gable."""

    def attic(self, w, name, t0, z, eaves, peak, s):
        super().attic(w, name, t0, z, eaves, peak, s)
        if self.row["id"] == HOODS and peak - eaves > 1.3:
            bargeboard(w, z + eaves, peak - eaves)
        elif self.row["id"] == FAN and name == "front":
            fan(self, w, t0, z + eaves, s)
        if name != "front" or peak - eaves < 3:
            return
        if self.row["id"] == LATTICE:
            lattice(w, z + eaves, peak - eaves)
        elif self.row["id"] == BALCONY:
            balcony(self, w, z + eaves)

    def row_on(self, p, s, name, floor, t0, length):
        row = super().row_on(p, s, name, floor, t0, length)
        if self.row["id"] == HOODS and self.fine:
            hoods(self, p, s, floor, t0, row)
        return row

    def set_doors(self, among):
        super().set_doors(among)
        if self.row["id"] != HOODS:
            return
        back = {"s": "n", "n": "s", "e": "w", "w": "e"}[self.head]
        for p in among:  # its steps lie before the door, not before its longer side
            p.next = {s: [(a, b if s == back else a + 0.01, q) for a, b, q in n]
                      for s, n in p.next.items()}  # fmt: skip

    def draw(self, main, rest, among, detail):
        super().draw(main, rest, among, detail)
        if self.row["id"] == HOODS and detail:
            for p in (q for q in self.parts if q not in self.solids):
                cornice(self, p)

    def tower(self, q):
        if self.row["id"] == TOWER:
            round_top(self, q)
        else:
            super().tower(q)
        if self.row["id"] in FINIALS:
            finial(self, q)


def board(w, a, b, half=0.05, out=0.06, mat="trim"):
    """A flat board on the wall from `a` to `b` [(metres along it, height)]."""
    (s0, z0), (s1, z1) = a, b
    k = half / math.dist(a, b)
    ds, dz = -(z1 - z0) * k, (s1 - s0) * k
    ring = [(s0 - ds, z0 - dz), (s1 - ds, z1 - dz), (s1 + ds, z1 + dz), (s0 + ds, z0 + dz)]
    w.m.poly([w.at(s, z, out) for s, z in ring], w.mats[mat])


def lattice(w, z, high):
    """White boards in squares round the windows of a gable, a tan diamond in each square."""
    mid, half, step = w.len / 2, w.len / 2, 0.62
    lo, hi, free = z + 0.65, z + 2.2, 0.9  # the windows
    foot, r = z + 0.12, step / 2 - 0.08
    top = lambda s: z + high * (1 - abs(s - mid) / half) - 0.12  # noqa: E731
    for k in range(-9, 10):
        s = mid + k * step
        low = hi if abs(s - mid) < free else foot
        if top(s) - low > 0.15:
            board(w, (s, low), (s, top(s)), 0.035, 0.05)
    for n in range(9):
        up = foot + n * step
        reach = half * (1 - (up + 0.12 - z) / high)
        if reach < 0.15:
            break
        if not lo < up < hi:
            board(w, (mid - reach, up), (mid + reach, up), 0.035, 0.055)
        elif reach > free + 0.1:
            for way in (-1, 1):
                a, b = sorted((mid + way * free, mid + way * reach))
                board(w, (a, up), (b, up), 0.035, 0.055)
        for k in range(-9, 9):
            s, h = mid + (k + 0.5) * step, up + step / 2
            at_window = abs(s - mid) < free + r and lo < h + r and h - r < hi
            if at_window or min(top(s - step / 2), top(s + step / 2)) < up + step:
                continue
            ring = [(s, h - r), (s + r, h), (s, h + r), (s - r, h)]
            w.m.poly([w.at(a, b, 0.04) for a, b in ring], TAN)


def balcony(h, w, z, wide=3.0, deep=0.8):
    """A floor on brackets, a rail, and two round arches between three posts; two windows behind."""
    m, mats, mid = w.m, w.mats, w.len / 2
    a, b, foot, spring = mid - wide / 2, mid + wide / 2, z + 0.05, z + 1.6
    for t in (a + wide * 0.26, a + wide * 0.74):
        sides.flat_window(w, t, foot + 0.55, 0.8, 1.35, h.look)
    w.slab(a - 0.1, b + 0.1, foot - 0.16, foot, deep, "trim", under=True)
    for t in (a + 0.1, b - 0.1):
        for k in range(3):  # a bracket in steps under the floor
            w.slab(t - 0.05, t + 0.05, foot - 0.3 - 0.14 * k, foot - 0.16 - 0.14 * k,
                   deep * (0.8 - 0.25 * k), "trim", under=True)  # fmt: skip
    for s, e, side in ((a, b, "front"), (a, a, "left"), (b, b, "right")):
        ends = {"front": ((s, deep), (e, deep)), "left": ((s, 0), (s, deep)),
                "right": ((s, deep), (s, 0))}[side]  # fmt: skip
        f = Wall(m, *(w.at(t, 0, o)[:2] for t, o in ends), mats)
        n = max(2, round(f.len / 0.14))
        for k in range(1, n):
            c = f.at(f.len * k / n, 0, -0.03)[:2]
            m.box(c, h.u, (0.018, 0.018), foot, foot + 0.76, mats["trim"], top=False)
        f.slab(0, f.len, foot + 0.75, foot + 0.83, 0.03, "trim", back=-0.06, under=True)
        arches(f, foot, spring, 2 if side == "front" else 1)
    lid = [w.at(a - 0.1, spring + 0.8, deep + 0.1), w.at(b + 0.1, spring + 0.8, deep + 0.1),
           w.at(b + 0.1, spring + 1.1, 0), w.at(a - 0.1, spring + 1.1, 0)]  # fmt: skip
    m.poly(lid, mats["roof"])
    m.poly(lid[::-1], mats["trim"])


def arches(f, foot, spring, n):
    """`n` round arches between posts, seen from both sides, up to 0.8 m over their spring."""
    post, steps = 0.07, 12
    line = [(0.0, spring)]
    for k in range(n):
        c, r = f.len * (k + 0.5) / n, f.len / n / 2 - post
        high = min(r, 0.65)
        turn = [math.pi * j / steps for j in range(steps + 1)]
        line += [(c - r * math.cos(t), spring + high * math.sin(t)) for t in turn]
    line.append((f.len, spring))
    for (s, zs), (t, zt) in zip(line, line[1:], strict=False):
        if t - s > 1e-3:
            ring = [(s, zs), (t, zt), (t, spring + 0.8), (s, spring + 0.8)]
            for out, face in ((0.0, ring), (-0.02, ring[::-1])):
                f.m.poly([f.at(q, h, out) for q, h in face], f.mats["trim"])
    for k in range(n + 1):
        t = min(max(f.len * k / n, post), f.len - post)
        for out, way in ((0.0, 1), (-0.02, -1)):
            ring = [(t - post, foot), (t + post, foot), (t + post, spring), (t - post, spring)]
            f.m.poly([f.at(q, h, out) for q, h in ring[::way]], f.mats["trim"])


def fan(h, w, t0, z, s):
    """The bars in the round head of the attic's window: a small half ring and three rays."""
    lo, hi = h.extent[s]
    at, _, more = sides.items(h.look["windows"]["front"]["attic"])[0]
    mid, r = lo + (hi - lo) * at - t0, more["w"] / 2
    foot = z + more["sill"] + more["h"] - r
    board(w, (mid - r, foot), (mid + r, foot), 0.025, 0.035, "frame")
    sides.ring(w, mid, foot, r * 0.3, 0.05, "frame", n=8, out=0.035)
    for k in (1, 2, 3):
        c, v = math.cos(math.pi * k / 4), math.sin(math.pi * k / 4)
        near = (mid + r * 0.33 * c, foot + r * 0.33 * v)
        board(w, near, (mid + r * c, foot + r * v), 0.02, 0.035, "frame")


def hoods(h, p, s, floor, t0, row):
    """A thick curved board with ears over each window of a floor."""
    a, b = p.side(s)
    w, eaves = houses.Wall(h.m, h.xy(*a), h.xy(*b), h.mats), min(p.z(*a), p.z(*b))
    high = (eaves - h.base) / max(1, h.floors(p))
    for t, kind, more in row:
        if kind in sides.DOORS:
            continue
        wide, tall, sill, _ = sides.size(kind, more)
        mid = t + t0 - h.line(p, s)[0]
        z = h.low + h.base + high * (floor - 1) + min(sill + tall, high - 0.16)
        half, n = wide / 2 + 0.24, 8
        if z + 0.55 > h.low + h.base + high * floor or not half < mid < w.len - half:
            continue
        w.flat(mid - half, mid - half + 0.14, z - 0.22, z + 0.12, "trim", 0.06)
        w.flat(mid + half - 0.14, mid + half, z - 0.22, z + 0.12, "trim", 0.06)
        line = [(mid - half + 2 * half * k / n, z + 0.14 + 0.24 * math.sin(math.pi * k / n))
                for k in range(n + 1)]  # fmt: skip
        for (u, c), (v, d) in zip(line, line[1:], strict=False):
            put, at, trim = h.m.poly, w.at, h.mats["trim"]
            put([at(u, z + 0.02, 0.05), at(v, z + 0.02, 0.05), at(v, d, 0.05), at(u, c, 0.05)],
                trim)  # fmt: skip
            put([at(u, c, 0.17), at(v, d, 0.17), at(v, d + 0.1, 0.17), at(u, c + 0.1, 0.17)], trim)
            put([at(u, c + 0.1, 0.17), at(v, d + 0.1, 0.17), at(v, d + 0.1), at(u, c + 0.1)], trim)
            put([at(u, c), at(v, d), at(v, d, 0.17), at(u, c, 0.17)], trim)


def bargeboard(w, z, high):
    """Boards under both slopes of a gable whose lower edges make an arch, out under its eaves."""
    n, mid = 8, w.len / 2
    for way in (-1, 1):
        rows = []
        for k in range(n + 1):
            u = k / n  # from the foot to the peak
            top = z + high * u - 0.14
            rows.append((mid + way * mid * (1 - u), top, top - 0.28 - 0.5 * (2 * u - 1) ** 2))
        for (s, a, b), (t, c, d) in zip(rows, rows[1:], strict=False):
            face = [(s, b), (t, d), (t, c), (s, a)]
            for out, ring in ((0.34, face), (0.28, face[::-1])):
                ring = ring if way < 0 else ring[::-1]
                w.m.poly([w.at(q, v, out) for q, v in ring], w.mats["trim"])


def cornice(h, p):
    """Small brackets under the level eaves of the porch `p`."""
    z = h.low + p.low - houses.EDGE
    for s in "senw":
        if p.next[s]:
            continue
        a, b = p.side(s, inset=False)
        away, along, long = porches.OUT[s], h.u if s in "sn" else h.v, math.dist(a, b)
        n = round((long - 0.6) / 0.6)
        for k in range(n + 1):
            t = (0.3 + (long - 0.6) * k / n) / long
            c = h.xy(*(a[i] + (b[i] - a[i]) * t - away[i] * 0.14 for i in (0, 1)))
            h.m.box(c, along, (0.05, 0.1), z - 0.2, z, h.mats["trim"], bottom=True)


def middle(h, q):
    """The middle of the tower `q` in the house's own frame."""
    s = h.side_named(q.get("side", "front"))
    (lo, hi), way = h.extent[s], houses.fore.OUT[s]
    t = lo + (hi - lo) * q["at"]
    d = h.wall_line(h.owner(s, t, 1), s) + sum(way) * q.get("out", 0.0)
    return (h.sign(s) * t, d) if s in "sn" else (d, h.sign(s) * t)


def round_top(h, q):
    """A tower with eight sides on two floors, the lower one in the house's dark boards, a flared
    belt of shingles, and a round top storey under a cone that flares at its foot."""
    (x, y), wide, m = middle(h, q), q["wide"], h.m

    def ring(n, r):
        turn = [math.tau * (k + 0.5) / n for k in range(n)]
        return [(x + r * math.cos(t), y + r * math.sin(t)) for t in turn]

    r8, z0 = wide / 2 / math.cos(math.pi / 8), h.low + h.base
    step = (q["high"] - h.base) / 3
    foot, own = h.ground(*h.xy(x, y)), sides.wall_of(h.look, "front", 1)
    low = h.mats | ({"wall": h.paint(own)} if own else {})

    def storey(pts, floor, mats, kind, more, shown):
        a_z = z0 + step * floor
        for k, (a, b) in enumerate(zip(pts, [*pts[1:], pts[0]], strict=True)):
            w = houses.Wall(m, h.xy(*a), h.xy(*b), mats)
            if not floor:
                w.flat(0, w.len, foot - 0.4, z0, "base")
            free = not any(h.within(e, h.base + step * (floor + 0.5)) for e in (a, b))
            row = [(w.len / 2, kind, more)] if free and shown(k) else []
            sides.strip(w, a_z, a_z + step, row, h.look | {"heads": "none"}, h.fine)
            if row and floor == 2 and h.fine:
                panes(w, a_z + more["sill"], more, -0.05 if h.fine > 1 else 0.03)

    eight = ring(8, r8)
    storey(eight, 0, low, "sash", {}, lambda k: True)
    storey(eight, 1, h.mats, "sash", {}, lambda k: True)
    n = 16
    half = {"s": 12, "e": 0, "n": 4, "w": 8}[h.side_named(q.get("side", "front"))]
    near = {(half + d - 1) % n for d in (-6, -2, 2, 6)}
    top = {"w": 0.56, "h": 1.45, "sill": 0.75}
    storey(ring(n, wide / 2 * 1.02), 2, h.mats, "sash", top, near.__contains__)
    z = z0 + 2 * step
    outer, inner = [h.xy(*e) for e in ring(n, r8 * 1.09)], [h.xy(*e) for e in ring(n, wide / 2)]
    for k in range(n):  # the belt
        j = (k + 1) % n
        m.poly([(*outer[k], z - 0.1), (*outer[j], z - 0.1), (*inner[j], z + 0.45),
                (*inner[k], z + 0.45)], h.mats["wall"])  # fmt: skip
        m.poly([(*inner[k], z - 0.1), (*inner[j], z - 0.1), (*outer[j], z - 0.1),
                (*outer[k], z - 0.1)], h.mats["wall"])  # fmt: skip
    z = h.low + q["high"]
    m.prism([h.xy(*e) for e in ring(n, wide / 2 * 1.12)], z - 0.16, z + 0.02, h.mats["trim"],
            bottom=True)  # fmt: skip
    for k in range(48 if h.fine else 0):  # its dentils
        c, v = math.cos(math.tau * k / 48), math.sin(math.tau * k / 48)
        spot = h.xy(x + wide / 2 * 1.06 * c, y + wide / 2 * 1.06 * v)
        along = (h.u[0] * c + h.v[0] * v, h.u[1] * c + h.v[1] * v)
        m.box(spot, along, (0.07, 0.06), z - 0.28, z - 0.16, h.mats["trim"], bottom=True)
    cone = [(1.2, 0.0), (1.0, 0.35), (0.82, 0.95), (0.42, 2.8)]
    rings = [[(*h.xy(*e), z + up * q["peak"] / 4.9) for e in ring(n, wide / 2 * k)]
             for k, up in cone]  # fmt: skip
    m.poly(rings[0][::-1], h.mats["trim"])
    for a, b in zip(rings, rings[1:], strict=False):
        for k in range(n):
            j = (k + 1) % n
            m.poly([a[k], a[j], b[j], b[k]], h.mats["roof"])
    for k in range(n):
        m.poly([rings[-1][k], rings[-1][(k + 1) % n], (*h.xy(x, y), z + q["peak"])],
               h.mats["roof"])  # fmt: skip


def panes(w, z, more, out):
    """The bars of a narrow window: a diamond in its upper sash, a post in the lower one."""
    mid, half, tall = w.len / 2, more["w"] / 2, more["h"] / 2
    foot, head, side = (mid, z + tall), (mid, z + 2 * tall), z + 1.5 * tall
    for s in (-half, half):
        for end in (foot, head):
            board(w, (mid + s, side), end, 0.02, out, "frame")
    w.flat(mid - 0.02, mid + 0.02, z, z + tall, "frame", out)


def finial(h, q):
    """A thin mast on the peak of the tower `q`, with a ball or a small cross piece."""
    x, y = middle(h, q)
    c, z = h.xy(x, y), h.low + q["high"] + q["peak"]
    high = 0.75 if FINIALS[h.row["id"]] == "point" else 0.45
    mat = DARK if high > 0.5 else COPPER
    h.m.box(c, h.u, (0.035, 0.035), z - 0.2, z + high, mat)
    size, at = (0.13, 0.35) if high > 0.5 else (0.09, 0.2)
    ring = [(c[0] + size * math.cos(math.tau * k / 8), c[1] + size * math.sin(math.tau * k / 8))
            for k in range(8)]  # fmt: skip
    h.m.prism(ring, z + at, z + at + (0.07 if high > 0.5 else 0.18), mat, bottom=True)


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in (q for q in p.d["buildings"] if q["id"] in IDS):
        known = table[b["id"]]
        mats = looks.home_mats(b, known)
        h = House(m, b, mats, p.z, lambda x, y: road.distance(Point(x, y)))
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(p.own.detail(Polygon(b["body"][0][0])))
        if h.doorway:  # the walk to its door, as for the kit's houses
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
