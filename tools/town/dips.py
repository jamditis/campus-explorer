"""Where the kerb goes down to the roadway: before a drive and at both ends of a marked crossing.
There the walk slopes from its own height to the roadway's edge, with a flare on either side."""

import math

import shapely
import verges
from shapely import prepare
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree

DEEP, FLARE = 1.2, 0.9  # metres: of the slope away from the roadway, of a flare along the kerb
LIP = {"drive": 0.03, "crossing": 0.01}  # what is left of the kerb
STEP, FAR = 0.25, 7.0  # the search along the kerb and away from it
NARROW, BROAD = 2.0, 16.0  # metres: a front walk is narrower than a drive or two, a lot broader
OPEN = 7.0  # metres: a way into a lot or a forecourt (where along it is a guess, UNVERIFIED)
PLATE = 0.75  # half as wide as a plate for the feet
REACH, WALK = 6.0, 0.9  # how far a crossing's way goes to the walk; what is broad enough for one
DASH = 3.0  # metres: no line of paint is shorter


class Dips:
    """`spots`: [(middle, along, half as wide as the low part, how far down)]."""

    def __init__(self, spots, road, ends=()):
        self.spots, self.road = spots, road
        self.ends = ends  # of the crossings: [(middle, along, half)]
        prepare(road)
        self.tree = STRtree([Point(c).buffer(half + FLARE + DEEP) for c, _, half, _ in spots])

    def __call__(self, x, y):
        """How far the walk lies under its own height at a point."""
        at, down = Point(x, y), 0.0
        near = self.tree.query(at, predicate="intersects") if self.spots else ()
        away = self.road.distance(at) if len(near) else 0.0
        if away >= DEEP:
            return 0.0
        for i in near:
            c, u, half, drop = self.spots[i]
            s = abs((x - c[0]) * u[0] + (y - c[1]) * u[1])
            share = 1 - away / DEEP - max(0.0, s - half) / FLARE
            down = max(down, drop * min(1.0, share))
        return down

    def low(self, q, reach=0.0):
        """Whether the kerb goes down within `reach` metres along it."""
        return any(math.dist(q, c) < half + reach for c, _, half, _ in self.spots)

    def lines(self):
        """The creases of the slopes, for the net of the ground."""
        for c, u, half, _ in self.spots:
            n = (u[1], -u[0])

            def at(s, off, c=c, u=u, n=n):
                return c[0] + u[0] * s + n[0] * off, c[1] + u[1] * s + n[1] * off

            back = [at(-half, DEEP), at(half, DEEP)]
            yield LineString(back)
            for s, b in ((-half, back[0]), (half, back[1])):
                for e in (0.0, math.copysign(FLARE, s)):
                    yield LineString([at(s + e, -0.1), b])


class Net:
    """The triangles of the ground as they are drawn: between two corners they lie a little over or
    under the heights they come from, and an iron cover shows it."""

    def __init__(self, tris):
        self.tris = tris
        rings = [[q[:2] for q in (*t, t[0])] for t in tris]
        self.tree = STRtree(shapely.polygons(rings) if rings else [])

    def z(self, x, y, near):
        """The height at a point: of the triangle nearest to `near` in height, or None."""
        best = None
        for i in self.tree.query(Point(x, y), predicate="intersects"):
            (ax, ay, az), (bx, by, bz), (cx, cy, cz) = self.tris[i]
            d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(d) < 1e-9:
                continue
            a = ((by - cy) * (x - cx) + (cx - bx) * (y - cy)) / d
            b = ((cy - ay) * (x - cx) + (ax - cx) * (y - cy)) / d
            z = a * az + b * bz + (1 - a - b) * cz
            if best is None or abs(z - near) < abs(best - near):
                best = z
        return best

    def plate(self, x, y, turn, half, near):
        """(height, pitch, roll) of a flat plate, `half` its (length, width) / 2: it touches the
        highest ground under it."""
        c, s = math.cos(turn), math.sin(turn)
        at = [(i * half[0], j * half[1]) for i in (-1, 0, 1) for j in (-1, 0, 1)]
        up = [self.z(x + a * c - b * s, y + a * s + b * c, near) for a, b in at]
        if None in up or max(up) - min(up) > 0.4:
            return None
        mean = sum(up) / 9
        along, side = (sum(q[k] * z for q, z in zip(at, up, strict=True)) / (6 * half[k] ** 2)
                       for k in (0, 1))  # fmt: skip
        over = max(z - mean - a * along - b * side for (a, b), z in zip(at, up, strict=True))
        return mean + over + 0.002, -math.atan(along), math.atan(side)


def beside(line, s):
    """The point at `s` metres of a kerb, and the direction along it, the roadway on the left."""
    a, b = (line.interpolate(min(max(s + e, 0), line.length)) for e in (-0.4, 0.4))
    d = a.distance(b) or 1.0
    q = line.interpolate(s)
    return (q.x, q.y), ((b.x - a.x) / d, (b.y - a.y) / d)


def drives(road, pave, lawn, yard):
    """[(middle, along, half)]: where paving leads over the walk to a yard or a lot, or crosses the
    lawn between the kerb and the walk."""
    for g in (pave, lawn, yard):
        prepare(g)
    out = []
    for line in verges.runs(road):
        n = int(line.length / STEP)
        if line.length < 6:
            continue
        row = []
        for k in range(n + 1):
            (x, y), u = beside(line, k * STEP)
            kind, bare = "", 0
            for off in (0.5 + STEP * i for i in range(int(FAR / STEP))):
                q = Point(x + u[1] * off, y - u[0] * off)
                if pave.contains(q):
                    continue
                green = lawn.contains(q)
                kind = "yard" if yard.contains(q) else "verge" if green and off < 1 else ""
                bare += 1
                if kind or green or bare > 1:  # one point may fall on the seam of two outlines
                    break
            row.append(kind)
        for want in ("yard", "gap"):
            low = [k == "yard" if want == "yard" else k != "verge" for k in row]
            start = None
            for k, v in enumerate([*low, False]):
                if v and start is None:
                    start = k
                if v or start is None:
                    continue
                a, b, start = start, k - 1, None
                ends = a > 0 and b < n and row[a - 1] == row[b + 1] == "verge"
                broad = (b - a) * STEP
                if broad > BROAD and want == "yard":
                    for share in (0.5,) if broad < 2 * BROAD else (0.25, 0.75):
                        c, u = beside(line, (a + (b - a) * share) * STEP)
                        out.append((c, u, OPEN / 2))
                if NARROW <= (b - a) * STEP <= BROAD and (want == "yard" or ends):
                    c, u = beside(line, (a + b) / 2 * STEP)
                    half = (b - a) * STEP / 2
                    if all(math.dist(c, o[0]) > half + o[2] for o in out):
                        out.append((c, u, half))
    return out


def ways(ends, pave, lawn, other):
    """The paving that is missing between a crossing and the walk behind the lawn, and the number of
    ends that lead to no walk. `other`: yards and lots, which one walks on too."""
    hard, out, lost = pave | other, [], 0
    prepare(hard)
    for c, u, half in ends:
        n = (u[1], -u[0])
        row = [hard.contains(Point(c[0] + n[0] * k / 10, c[1] + n[1] * k / 10))
               for k in range(1, round(REACH * 10))]  # fmt: skip
        long = round(WALK * 10)
        start = next((k for k in range(len(row) - long) if all(row[k : k + long])), None)
        if start is None:
            lost += 1
        elif start > 1:
            far = start / 10 + 0.3
            line = LineString([c, (c[0] + n[0] * far, c[1] + n[1] * far)])
            out.append(line.buffer(half + FLARE / 2, cap_style="flat"))
    return unary_union(out), len(out), lost


def stubs(paint):
    """The pieces of double line that are shorter than a dash: what a crossing or another street
    left of a line."""
    out = []
    for g in shapely.get_parts(paint.buffer(0.35)):
        r = list(g.minimum_rotated_rectangle.exterior.coords)
        if max(math.dist(r[0], r[1]), math.dist(r[1], r[2])) < DASH + 0.7:
            out.append(g)
    return unary_union(out), len(out)


def joints(face, runs, tree):
    """How the joints of a piece of walk run (viewer/walk-math.js): the way of the nearest kerb in
    whole degrees, 0 to 179, and 180 more where the paving is broad and has joints along the kerb
    too; as a share of 360."""
    q = face.representative_point()
    line = runs[tree.nearest(q)]
    _, u = beside(line, line.project(q))
    turn = round(math.degrees(math.atan2(u[1], u[0]))) % 180
    return (turn + 180 * (not face.buffer(-1.2).is_empty)) / 360


def crossings(bars, road, thin):
    """[(middle, along, half)]: the ends of the marked crossings. `thin`: the way across a bar."""
    ends, parts = [], [g for g in shapely.get_parts(road) if g.geom_type == "Polygon"]
    tree = STRtree(parts)
    for ring in bars:
        bar = Polygon(ring[0])
        if not 1.3 < bar.area < 1.6:
            continue
        c, u = bar.centroid, thin(bar)
        for d in (u, (-u[0], -u[1])):
            past = LineString([(c.x, c.y), (c.x + d[0] * 3.4, c.y + d[1] * 3.4)])
            past = past.difference(unary_union([parts[i] for i in tree.query(past)]))
            if past.is_empty:
                continue
            s = c.distance(past)
            q = (c.x + d[0] * s, c.y + d[1] * s)
            if all(math.dist(q, e[0]) >= 1.6 for e in ends):
                ends.append((q, (-d[1], d[0]), PLATE))
    return ends


def before(gates, road, hard):
    """[(middle, along, half)]: where the kerb is low before a way in for cars that stands right at
    the walk. `gates`: [(middle, the way out, width)]; `hard`: what one drives over on the way."""
    out, hard = [], hard.buffer(0.05)
    prepare(hard)
    for q, n, wide in gates:
        ray = LineString([(q[0] + n[0] * k, q[1] + n[1] * k) for k in (0.3, FAR)])
        past = ray.intersection(road)
        far = past.distance(Point(ray.coords[0])) + 0.3 if not past.is_empty else 0
        if far < 1:  # no street there, or the roadway itself goes in
            continue
        end = (q[0] + n[0] * far, q[1] + n[1] * far)
        if hard.contains(LineString([ray.coords[0], (end[0] - n[0] * 0.1, end[1] - n[1] * 0.1)])):
            edge = road.boundary
            s = edge.project(Point(end))
            a, b = edge.interpolate(s - 0.4), edge.interpolate(min(s + 0.4, edge.length))
            d = a.distance(b) or 1.0
            out.append((end, ((b.x - a.x) / d, (b.y - a.y) / d), max(wide / 2, NARROW / 2)))
    return out


def find(road, pave, lawn, yard, bars, thin, high, gates=()):
    """The Dips of a town whose kerb is `high`; `gates`: its ways in for cars (`before`)."""
    ends = crossings(bars, road, thin)
    spots = [(*e, high - LIP["crossing"]) for e in ends]
    known = [e[0] for e in spots]
    for c, u, half in drives(road, pave, lawn, yard):
        if all(math.dist(c, k) > half + PLATE for k in known):
            spots.append((c, u, half, high - LIP["drive"]))
    for c, u, half in before(gates, road, pave | yard):
        if all(math.dist(c, s[0]) > half + s[2] for s in spots):  # no drive has it low already
            spots.append((c, u, half, high - LIP["drive"]))
    return Dips(spots, road, ends)
