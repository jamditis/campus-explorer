"""Faults of a town's ground, each as a class: `faults` lists where they are, `mend` takes them out
of the surfaces before they are drawn. The survey tells ground by cells of half a metre and streets
by strips of four, so its drives have steps, its corners waves and its walks stop short; what stands
here in their place is what such a thing usually looks like (UNVERIFIED)."""

import math

import dips
import props
import shapely
import strips
import verges
from shapely import prepare
from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import nearest_points, polygonize, substring, unary_union
from shapely.strtree import STRtree

BROAD = 9.0  # metres: a drive's front, where a lot is broader
SLIT = 0.45  # metres: a strip of lawn between two pavings that is narrower is none
BLOT = 25.0  # square metres: a lawn with asphalt all round that is smaller is none
CRUMB = 2.0  # square metres: a lawn at a wall and a drive that is smaller is none
GAP = 6.0  # how far a drive may end from the walk or the street that it leads to
STRAIGHT, LONGEST = 6.0, 34.0  # metres: of a straight kerb, of the kerb round a corner
WAVE = 0.18  # how far a corner may lie off its arc
TIGHT, WIDE = 2.5, 14.0  # radii of a street's corner
JAG = 1.6  # metres: a drive's edge that is shorter and turns back is a step
SCRAP = 6.0  # square metres: paving that leads nowhere and is smaller is none
SHORT = 2.4  # metres: a dash of three metres that lost more than its corner


def polygons(g):
    return [q for q in shapely.get_parts(g) if q.geom_type == "Polygon" and q.area > 1e-4]


def whole(g):
    return unary_union(polygons(g))


def near(shape):
    """at(g): what of a town's shape lies round a small one, cut with a box."""
    parts = polygons(shape)
    tree = STRtree(parts)

    def at(g, more=0.5):
        a, b, c, e = g.bounds
        frame = box(a - more, b - more, c + more, e + more)
        return unary_union([parts[i].intersection(frame) for i in tree.query(frame)])

    return at


# ---- crossings


def groups(white):
    """The crossings: [[(middle of a bar, the way across the street, its ring)]]."""
    out = []
    for i, ring in enumerate(white):
        bar = Polygon(ring[0])
        if not 1.3 < bar.area < 1.6:
            continue
        c, u = bar.centroid.coords[0], props.thin(bar)
        for g in out:
            if any(math.dist(c, k) < 1.45 and abs(u[0] * v[0] + u[1] * v[1]) > 0.97
                   for k, v, _ in g):  # fmt: skip
                g.append((c, u, i))
                break
        else:
            out.append([(c, u, i)])
    return out


def field(g, spare=0.0):
    """The rectangle that a crossing takes."""
    (x, y), u, _ = g[0]
    at = [(c[0] - x) * u[0] + (c[1] - y) * u[1] for c, _, _ in g]
    a, b, w = min(at) - 0.25 - spare, max(at) + 0.25 + spare, 1.45 + spare
    return Polygon([(x + u[0] * s - u[1] * v, y + u[1] * s + u[0] * v)
                    for s, v in ((a, -w), (b, -w), (b, w), (a, w))])  # fmt: skip


TRACKS, TIRE = (1.0, 2.6), 0.45  # metres from a street's line to where the wheels of its lane go
LINE = 0.4  # metres: paint that is thinner is a line, no bar of a crossing (these are 0.5 or more)


def rolled(lines):
    """at(face): how much traffic rolls over a bar of a crossing, 0 to 1, by its distance from the
    line of the street that it lies along. UNVERIFIED: where the wheels go, seen nowhere."""
    lines = [LineString(q) for q in lines]
    tree = STRtree(lines)

    def at(face):
        if not lines or not 0.9 < face.area < 2.2:
            return 0.0
        c, across = face.centroid, props.thin(face)
        if face.area / length(face) < LINE:
            return 0.0  # a piece of a line across the street, no bar
        line = lines[tree.nearest(c)]
        s = line.project(c)
        a, b = line.interpolate(max(s - 1, 0)), line.interpolate(s + 1)
        if abs(across[0] * (b.x - a.x) + across[1] * (b.y - a.y)) > 0.5 * a.distance(b):
            return 0.0  # it lies across the street: a line to stop at
        return max(math.exp(-(((line.distance(c) - t) / TIRE) ** 2)) for t in TRACKS)

    return at


def crossed(white):
    """[(crossing, crossing)] whose paint lies in each other."""
    g = groups(white)
    f = [field(k) for k in g]
    tree = STRtree(f)
    return [(g[i], g[j]) for i, q in enumerate(f) for j in tree.query(q, predicate="intersects")
            if i < j and q.intersection(f[j]).area > 0.02]  # fmt: skip


def apart(white):
    """Moves crossings that lie in each other away from the corner, each along its own street."""
    for _ in range(12):
        pairs = crossed(white)
        if not pairs:
            break
        for a, b in pairs:
            for one, two in ((a, b), (b, a)):
                f, (_, u, _) = field(one), one[0]
                other = field(two).centroid
                v = (-u[1], u[0])
                side = (f.centroid.x - other.x) * v[0] + (f.centroid.y - other.y) * v[1]
                step = math.copysign(0.3, side)
                for _, _, i in one:
                    white[i] = [[(q[0] + v[0] * step, q[1] + v[1] * step) for q in r]
                                for r in white[i]]  # fmt: skip
    return white


# ---- corners


def turn(a, b):
    return math.remainder(b - a, math.tau)


def corners(road, loose=0.22):
    """[(the kerb round the corner, its arc)] of every corner of the streets between two straight
    kerbs."""
    out = []
    for poly in polygons(road):
        for ring in (poly.exterior, *poly.interiors):
            if Polygon(ring).area < 400:
                continue  # an island
            c = list(ring.simplify(loose).coords)[:-1]
            n, full = len(c), LineString([*ring.coords, *ring.coords[1:]])  # twice round
            seg = [(c[i], c[(i + 1) % n]) for i in range(n)]
            long = [i for i in range(n) if math.dist(*seg[i]) > STRAIGHT]
            for k, i in enumerate(long):
                j = long[(k + 1) % len(long)]
                if len(long) < 2 or i == j:
                    continue
                (p, q), (r, s) = seg[i], seg[j]
                h, g = (math.atan2(b[1] - a[1], b[0] - a[0]) for a, b in ((p, q), (r, s)))
                bend = turn(h, g)
                if not 0.6 < abs(bend) < 2.5:
                    continue
                s0, s1 = full.project(Point(q)), full.project(Point(r))
                s1 += ring.length * (s1 < s0)
                if not 0.1 < s1 - s0 < LONGEST:
                    if s1 - s0 > 0.1:
                        continue
                    m = [q, r]
                else:
                    m = [(e[0], e[1]) for e in substring(full, s0, s1).coords]
                old = LineString([p, *m, s])
                new = rounded(p, q, r, s, bend, m)
                if new is not None:
                    out.append((old, new))
    return out


def rounded(p, q, r, s, bend, m):
    """The line from p to s with one arc between the kerbs p q and r s, as near to the points `m`
    of the old kerb as such an arc comes."""
    u, w = ((b[0] - a[0], b[1] - a[1]) for a, b in ((p, q), (r, s)))
    k = u[0] * w[1] - u[1] * w[0]
    if abs(k) < 1e-6:
        return None
    t = ((r[0] - p[0]) * w[1] - (r[1] - p[1]) * w[0]) / k
    x = p[0] + u[0] * t, p[1] + u[1] * t
    a, b = math.dist(p, x) - 1.0, math.dist(s, x) - 1.0  # what of the kerbs there is
    if t <= 0 or (s[0] - x[0]) * w[0] + (s[1] - x[1]) * w[1] <= 0 or max(
            math.dist(q, x), math.dist(r, x)) > 18:  # fmt: skip
        return None
    half, best = abs(math.tan(bend / 2)), None
    h = math.atan2(u[1], u[0])
    for e in range(round((WIDE - TIGHT) / 0.25) + 1):
        rad = TIGHT + e * 0.25
        reach = rad * half
        if reach > min(a, b):
            break
        side = math.copysign(1, bend)
        o = (x[0] - math.cos(h) * reach - math.sin(h) * rad * side,
             x[1] - math.sin(h) * reach + math.cos(h) * rad * side)  # fmt: skip
        steps = max(4, math.ceil(abs(bend) / math.radians(10)))
        arc = [(o[0] + rad * math.sin(h + bend * i / steps) * side,
                o[1] - rad * math.cos(h + bend * i / steps) * side)
               for i in range(steps + 1)]  # fmt: skip
        line = LineString([p, *arc, s])
        off = max(line.distance(Point(z)) for z in m)
        if best is None or off < best[0]:
            best = off, line
    return best and best[1]


def off_arc(pair):
    old, new = pair
    return old.hausdorff_distance(new)


def smooth(road):
    """The streets with one arc round every corner, and how many corners that changed. Kerbs that
    are bent just before the corner need a second look, with a coarser eye for what is straight."""
    n = 0
    for loose in (0.22, 0.5):
        add, cut = [], []
        for old, new in corners(road, loose):
            if off_arc((old, new)) < WAVE:
                continue
            n += 1
            for g in polygonize(unary_union([old, new])):  # what lies between the two
                (cut if road.contains(g.representative_point()) else add).append(g)
        road = whole(road.union(unary_union(add)).difference(unary_union(cut)))
    return road, n


# ---- drives, lots and lawns


def jags(shape, lawn):
    """The steps in the edges of drives where they meet a lawn: [(x, y)]."""
    out, soft = [], lawn.buffer(0.05)
    free = (shape | lawn).buffer(0.05).buffer(-0.35)  # a step in a wall or a walk is theirs
    prepare(soft)
    prepare(free)
    for poly in polygons(shape):
        for ring in (poly.exterior, *poly.interiors):
            c = list(ring.coords)[:-1]
            n = len(c)
            h = [math.atan2(c[(i + 1) % n][1] - c[i][1], c[(i + 1) % n][0] - c[i][0])
                 for i in range(n)]  # fmt: skip
            for i in range(n):
                a, b = turn(h[i - 1], h[i]), turn(h[i], h[(i + 1) % n])
                if (0.02 < math.dist(c[i], c[(i + 1) % n]) < JAG and a * b < 0
                        and min(abs(a), abs(b)) > 0.35 and soft.contains(Point(c[i]))
                        and free.contains(Point(c[i]))):  # fmt: skip
                    out.append(c[i])
    return out


def crumbs(d):
    """[(kind, scrap)] of paving that is too small to be any."""
    return [(k, g) for k in ("pave", "yard", "lot") for g in polygons(d[k]) if g.area < CRUMB]


def share_out(d, rows):
    """Gives scraps to the ground that they border on most. `rows`: [(own kind, scrap)]."""
    sides, got = {k: near(d[k]) for k in ("yard", "lot", "pave", "lawn")}, {}
    for own, g in rows:
        share = {k: g.buffer(0.05).intersection(at(g)).area for k, at in sides.items() if k != own}
        got.setdefault((own, max(share, key=share.get)), []).append(g)
    for (own, k), gs in got.items():
        gs = unary_union(gs)
        d[own] = whole(d[own].difference(gs))
        d[k] = whole(d[k] | gs.buffer(0.01).difference(
            unary_union([d[e] for e in sides if e != k])))  # fmt: skip


WIDEST = 3.7  # metres between the lines of a stall


def lone(stalls):
    """The lines of stalls that stand alone or in twos: a row of stalls has more, or is one large
    shape where a line between the cars joins them."""
    parts = polygons(stalls)
    tree, seen, out = STRtree(parts), set(), []
    for i in range(len(parts)):
        if i in seen:
            continue
        group, todo = [], [i]
        while todo:
            k = todo.pop()
            if k in seen:
                continue
            seen.add(k)
            group.append(k)
            todo += tree.query(parts[k], predicate="dwithin", distance=WIDEST).tolist()
        if len(group) < 3 and all(parts[k].area < 1.5 for k in group):
            out += [parts[k] for k in group]
    return out


def slits(lawn, hard):
    """The strips of lawn between two pavings that are too narrow to be one."""
    thin = lawn.difference(lawn.buffer(-SLIT / 2).buffer(SLIT / 2 + 0.02, join_style="mitre"))
    out, hard = [], near(hard)
    for g in polygons(thin):
        if g.area < 0.02:
            continue
        q = g.buffer(0.03).intersection(hard(g))
        if len(polygons(q)) > 1 or q.area > 0.03 * 0.6 * g.length:
            out.append(g)
    return out


def blots(lawn, asphalt):
    """Small lawns with asphalt round them."""
    out, asphalt = [], near(asphalt)
    for g in polygons(lawn):
        if g.area > BLOT:
            continue
        share = g.exterior.intersection(asphalt(g).buffer(0.05)).length / g.exterior.length
        if share > 0.85 or (g.area < CRUMB and share > 0.2):
            out.append(g)
    return out


def tufts(lawn, pave, least=1.5):
    """Lawns of less than `least` m2 that lie in a walk: what the mending has left of a drive."""
    out, pave = [], near(pave)
    for g in polygons(lawn):
        if g.area < least:
            at = g.exterior.intersection(pave(g).buffer(0.05)).length
            if at > 0.6 * g.exterior.length:
                out.append(g)
    return out


def straight(yard, lawn):
    """(drives, lawn) with straight edges between them; walls, walks and streets keep theirs."""
    spots = jags(yard, lawn)
    if not spots:
        return yard, lawn
    # a wall, a walk or a street beside a drive counts as part of it, so that its edge runs up to
    # them and leaves no wedge of lawn between
    ground = (yard | lawn).buffer(0.05).buffer(-0.05)
    solid = yard.buffer(3.0).difference(ground)
    q = (yard | solid).buffer(1.0, join_style="mitre").buffer(-2.0, join_style="mitre")
    q = q.buffer(1.0, join_style="mitre").simplify(1.1)
    both = whole(q.intersection(yard | lawn))
    rough = shapely.union_all(shapely.buffer(shapely.points(spots), 3.0))
    prepare(rough)
    beside = near(yard)
    borders = lambda g: g.buffer(0.1).intersection(beside(g)).area > 0.02 * g.exterior.length  # noqa: E731
    more = [g for g in polygons(both.difference(yard)) if rough.intersects(g) and borders(g)]
    less = [g for g in polygons(yard.difference(both)) if rough.intersects(g)]
    more, less = unary_union(more), unary_union(less)
    return whole(yard.difference(less) | more), whole(lawn.difference(more) | less)


def hard_ground(d):
    """Streets, yards, and the walks that lie at one of them."""
    out = whole(unary_union([d[k] for k in ("road", "white", "yellow", "yard", "lot")]))
    at = near(out)
    return out | unary_union([g for g in polygons(d["pave"]) if g.distance(at(g)) < 0.05])


def reach_out(yard, lawn, to, slim=1.2):
    """The paving that is missing between the drives and the walk or the street they lead to, and
    the scraps among them that are no drive: (new, scraps, not reached)."""
    new, away, lost, round_, green = [], [], 0, near(to), near(lawn)
    for g, gap in adrift(yard, to):
        if g.area < SCRAP:
            away.append(g)
            continue
        if gap >= GAP:
            continue
        aim, soft = round_(g, GAP + 1), green(g, GAP + 1)
        a, b = nearest_points(g, aim)
        side = g.boundary.intersection(aim.buffer(gap + 0.5))
        c = side.centroid
        u = (b.x - a.x) / gap, (b.y - a.y) / gap
        half = min(max(side.length / 2, slim), slim * 1.4)
        line = LineString([(c.x - u[0], c.y - u[1]),
                           (c.x + u[0] * (gap + 0.8), c.y + u[1] * (gap + 0.8))])  # fmt: skip
        q = line.buffer(half, cap_style="flat").difference(g)
        free = q.intersection(soft)
        if q.difference(aim).difference(soft).area > 0.4 or free.is_empty:
            lost += 1
            continue
        new.append(free)
    return unary_union(new), unary_union(away), lost


def paint(lines, short):
    return [g for g in polygons(lines) if length(g) < short]


def length(g):
    r = list(g.minimum_rotated_rectangle.exterior.coords)
    return max(math.dist(r[0], r[1]), math.dist(r[1], r[2]))


def adrift(yard, to):
    """The drives that end before the walk or the street: [(drive, gap)]."""
    out = []
    for g in polygons(yard):
        gap = g.distance(to)
        if gap > 0.05:
            out.append((g, gap))
    return out


def shut(d):
    """Where a drive or a lot meets the walk, but lawn lies between the walk and the roadway:
    [(middle, way along, breadth, how far in)]. Of a yard as broad as a car park
    only when no way leads in."""
    street = whole(d["road"] | d["white"] | d["yellow"])
    hard = polygons(whole(d["yard"] | d["lot"]))
    tree = STRtree(hard)
    lawn, pave = whole(d["lawn"]), whole(d["pave"])
    for g in (street, lawn, pave):
        prepare(g)
    spans, open_ = [], set()
    for line in verges.runs(street):
        row = []  # (the yard behind the walk, lawn before it or not, how far in)
        for k in range(int(line.length / 0.5) + 1):
            (x, y), u = dips.beside(line, k * 0.5)
            green, end = False, None
            for off in (0.3 + 0.25 * i for i in range(30)):
                q = Point(x + u[1] * off, y - u[0] * off)
                if pave.contains(q):
                    continue
                if lawn.contains(q):
                    green = True
                    continue
                if not street.contains(q):
                    end = next(iter(tree.query(q, predicate="intersects")), None)
                break
            if end is not None and not green:
                open_.add(end)
            row.append((end, green, off))
        start = 0
        for k in range(1, len(row) + 1):
            if k < len(row) and row[k][:2] == row[start][:2]:
                continue
            i, green, _ = row[start]
            long = (k - 1 - start) * 0.5
            if i is not None and green and long >= 2.0:
                c, u = dips.beside(line, (start + k - 1) / 4)
                deep = sorted(e[2] for e in row[start:k])[(k - start) // 2]
                a, b = start, k  # the whole front of this yard, open or not
                while a > 0 and row[a - 1][0] == i:
                    a -= 1
                while b < len(row) and row[b][0] == i:
                    b += 1
                half = (a, b) != (start, k) and (b - a) * 0.5 <= BROAD
                spans.append((i, c, u, long, deep, half))
            start = k
    # a drive with no way in, or one that is open on a part of its breadth alone
    out = [e[1:5] for e in spans if e[5] or (e[3] <= BROAD and e[0] not in open_)]
    for i in {e[0] for e in spans if e[3] > BROAD} - open_:
        if hard[i].area > 60:
            out.append(max((e for e in spans if e[0] == i), key=lambda e: e[3])[1:5])
    return out


def ends(lines):
    """[((x, y), the way out)] of the ends of painted lines."""
    out = []
    for g in polygons(lines):
        r = list(orient(g).exterior.coords)[:-1]
        for k, a in enumerate(r):
            b, before, after = r[(k + 1) % len(r)], r[k - 1], r[(k + 2) % len(r)]
            broad = math.dist(a, b)
            if 0.07 < broad < 0.2 and min(math.dist(before, a), math.dist(b, after)) > 0.5:
                out.append((((a[0] + b[0]) / 2, (a[1] + b[1]) / 2),
                            ((b[1] - a[1]) / broad, (a[0] - b[0]) / broad)))  # fmt: skip
    return out


def leaps(lines):
    """Where a line goes on beside itself: [[(end, end)]], the lines of a pair together."""
    e = ends(lines)
    tree, spots, used = STRtree([Point(q) for q, _ in e]), [], set()
    for i, (q, u) in enumerate(e):
        if i in used:
            continue
        side = [(e[j], (e[j][0][0] - q[0]) * u[0] + (e[j][0][1] - q[1]) * u[1],
                 (e[j][0][1] - q[1]) * u[0] - (e[j][0][0] - q[0]) * u[1], j)
                for j in tree.query(Point(q), predicate="dwithin", distance=3.0)]  # fmt: skip
        with_ = lambda k, u=u: k[0][1][0] * u[0] + k[0][1][1] * u[1]  # noqa: E731
        here = sorted((k for k in side if with_(k) > 0.9 and abs(k[1]) < 0.5), key=lambda k: k[2])
        there = sorted((k for k in side if with_(k) < -0.9), key=lambda k: k[2])
        if len(here) != len(there) or not 0 < len(here) < 3:
            continue
        by = [b[2] - a[2] for a, b in zip(here, there, strict=True)]
        if max(map(abs, by)) < 0.08 or max(map(abs, by)) > 1.3:
            continue
        used |= {k[3] for k in here + there}
        spots.append([(a[0], b[0]) for a, b in zip(here, there, strict=True)])
    return spots


def splice(lines, back=6.0):
    """The lines, led over from one to the next where they leap."""
    n = 0
    for spot in leaps(lines):
        new, old = [], []
        for (p, u), (q, w) in spot:
            a = p[0] - u[0] * back, p[1] - u[1] * back
            b = q[0] - w[0] * back, q[1] - w[1] * back
            new.append(LineString([a, b]).buffer(0.055, cap_style="flat"))
            old += [LineString([a, p]), LineString([b, q])]
        lines = lines.difference(unary_union(old).buffer(0.09)) | unary_union(new)
        n += 1
    return whole(lines), n


def faults(d, white):
    """{class: [(x, y)]}: the sweep of a whole town takes a quarter of a minute."""
    street = whole(d["road"] | d["white"] | d["yellow"])
    asphalt, pave = whole(d["yard"] | d["lot"]), whole(d["pave"])
    lawn = whole(d["lawn"])
    at = lambda gs: [g.representative_point().coords[0] for g in gs]  # noqa: E731
    loose = adrift(asphalt, unary_union([street, pave]))
    return {
        "crossings in each other": [field(a).centroid.coords[0] for a, _ in crossed(white)],
        "corners that are no arc": [o.interpolate(0.5, True).coords[0] for o, n in corners(street)
                                    if off_arc((o, n)) > WAVE],
        "steps in the edge of a drive": jags(whole(d["yard"]), lawn),
        "drives with ragged edges": at(strips.ragged(whole(d["yard"]), lawn)),
        "slits of lawn between pavings": at(slits(lawn, unary_union([street, asphalt, pave]))),
        "blots of lawn in asphalt": at(
            [g for g in blots(lawn, unary_union([street, asphalt])) if no_island(g)]),
        "drives that end before the walk": at([g for g, gap in loose if gap < GAP]),
        "walks that end in the lawn": at(
            [g for g, gap in adrift(d["pave"], hard_ground(d)) if gap < GAP and g.area >= SCRAP]
        ),
        "yards that no way leads to": at([g for g, gap in loose if gap >= GAP]),
        "drives with lawn at the kerb": [c for c, *_ in shut(d)],
        "short pieces of centre line": at(paint(d["yellow"].buffer(0.35), dips.DASH + 0.7)),
        "leaps of a centre line": [k[0][0][0] for k in leaps(d["yellow"])],
        "scraps of paving": at([g for _, g in crumbs(d)]),
        "lines of stalls alone": at(lone(d["stall"])),
        "short dashes": at(short_dashes(d["white"])),
    }  # fmt: skip


def mend(p, d, walls=(), gates=(), civic=()):
    """Takes the faults out of the surfaces `d`; tells what it did, a line each. `walls`: the
    outlines of the buildings; `gates`: the garage doors (strips.to_gates); `civic`: outlines whose
    courts are no drives."""
    say = []
    for k in d:  # without a net of millimetres, which puts a jog into every slanting edge
        d[k] = whole(shapely.set_precision(d[k], 0))
    # the streets: one arc round each corner
    street = d["road"] | d["white"] | d["yellow"]
    new, n = smooth(street)
    say.append(f"corners drawn as one arc: {n}")
    left = street.difference(new)
    beside_walk = [g for g in polygons(left) if g.distance(d["pave"]) < 0.05]
    beside_walk = unary_union(beside_walk)
    d["pave"] = d["pave"] | beside_walk
    d["lawn"] = d["lawn"] | left.difference(beside_walk)
    d["road"] = whole(d["road"].intersection(new) | new.difference(street))
    for k in d:
        if k in ("white", "yellow"):
            d[k] = whole(d[k].intersection(new))
        elif k in ("pave", "lawn", "yard", "lot", "stall"):
            d[k] = whole(d[k].difference(new)) if d[k].intersects(new) else d[k]
    street = new
    # a filling station is paved from wall to walk
    court = getattr(p, "own", None) and getattr(p.own, "forecourts", None)
    if court:
        court = court()
        green = court.intersection(d["lawn"])
        d["yard"], d["lawn"] = whole(d["yard"] | green), whole(d["lawn"].difference(green))
        say.append(f"lawn on the forecourts of filling stations: {green.area:.0f} m2")
    # the drives: straight edges, a way out, no scraps
    drawn = getattr(getattr(p, "own", None), "drawn", None)
    courts = [w.buffer(4) for w in civic] + ([drawn()] if drawn else [])
    courts = unary_union([*courts, *([court] if court else [])])
    kept = {k: d[k].intersection(courts) for k in ("yard", "lawn")}
    n = len(jags(d["yard"], d["lawn"]))
    for _ in range(2):
        d["yard"], d["lawn"] = straight(d["yard"], d["lawn"])
    for k, g in kept.items():
        d[k] = whole(d[k].difference(courts) | g)
    say.append(f"steps in the edges of drives: {n}, now {len(jags(d['yard'], d['lawn']))}")
    n = len(strips.ragged(d["yard"], d["lawn"]))
    d["yard"], d["lawn"], made, kept = strips.redraw(
        d["yard"],
        d["lawn"],
        strips.sides([*walls, d["pave"]]),
        street | d["pave"],
        courts,
    )
    gone = unary_union(strips.spurs(d["yard"], street | d["pave"] | d["lot"], gates))
    d["yard"], d["lawn"] = whole(d["yard"].difference(gone)), whole(d["lawn"] | gone)
    say.append(f"drives laid as strips: {made}, left as they were {kept}; ragged ones: {n}, "
               f"now {len(strips.ragged(d['yard'], d['lawn']))}")  # fmt: skip
    more, less, lost = reach_out(d["yard"], d["lawn"], unary_union([street, d["pave"], d["lot"]]))
    d["yard"] = whole(d["yard"].difference(less) | more)
    d["lawn"] = whole(d["lawn"].difference(more) | less)
    say.append(f"drives led to the walk: {len(polygons(more))}, something in the way of {lost}")
    if gates:
        at = unary_union([street, d["pave"]])
        led = [g for g in polygons(d["yard"] | d["lot"]) if g.distance(at) < 0.3]
        solid = [q for w in walls for q in polygons(w.buffer(-0.3))]
        more, fine, n, lost = strips.to_gates(
            gates, unary_union([at, *led]), d["lawn"], solid, p.d["trees"]
        )
        d["yard"], d["lawn"] = whole(d["yard"] | more), whole(d["lawn"].difference(more))
        say.append(f"garage doors: {fine} on paving, {n} got a drive, {len(lost)} have none")
    more, _, lost = reach_out(d["pave"], d["lawn"], hard_ground(d), slim=0.6)
    d["pave"], d["lawn"] = whole(d["pave"] | more), whole(d["lawn"].difference(more))
    say.append(f"walks led on: {len(polygons(more))}, something in the way of {lost}")
    aprons = []
    for c, u, broad, deep in shut(d):
        far, half = deep + 0.4, min(broad, 6.0) / 2
        line = LineString([c, (c[0] + u[1] * far, c[1] - u[0] * far)])
        aprons.append(line.buffer(half, cap_style="flat").intersection(d["lawn"]))
    aprons = unary_union(aprons)
    d["pave"], d["lawn"] = whole(d["pave"] | aprons), whole(d["lawn"].difference(aprons))
    rows = crumbs(d)
    share_out(d, rows)
    say.append(f"scraps of paving: {len(rows)}")
    # the lawns: none in the middle of asphalt, none as narrow as a joint
    asphalt = unary_union([street, d["yard"], d["lot"]])
    spots = [g for g in blots(d["lawn"], asphalt) if no_island(g)]
    thin = slits(d["lawn"], unary_union([asphalt, d["pave"]]))
    say.append(f"blots of lawn in asphalt: {len(spots)}, slits between pavings: {len(thin)}")
    tuft = tufts(d["lawn"], d["pave"])
    say.append(f"tufts of lawn in walks: {len(tuft)}")
    share_out(d, [("lawn", g) for g in [*spots, *thin, *tuft]])
    alone = unary_union(lone(d["stall"]))
    d["stall"] = whole(d["stall"].difference(alone))
    d["lot"] = whole(d["lot"] | alone)
    say.append(f"lines of stalls that stood alone: {len(polygons(alone))}")
    # the crossings and the paint
    window = getattr(p, "window", None)
    here = [r for r in p.d["white"] if window is None or window.contains(Point(r[0][0]))]
    ends = dips.crossings(here, street, props.thin)
    new, n, lost = dips.ways(ends, d["pave"], d["lawn"], d["yard"] | d["lot"])
    new = new.difference(unary_union([street, d["yard"], d["lot"]]))
    d["pave"], d["lawn"] = d["pave"] | new, d["lawn"].difference(new)
    say.append(f"crossings: {len(ends)} ends, {n} got a paved way, {lost} meet no walk")
    line, leapt = splice(d["yellow"])
    bars = unary_union([field(g, 1.0) for g in groups(p.d["white"])])
    line = line.intersection(street).difference(bars)
    d["road"], d["yellow"] = whole(d["road"] | d["yellow"]), line
    stubs, n = dips.stubs(d["yellow"])
    dash = unary_union(short_dashes(d["white"]))
    for k, gone in (("yellow", stubs), ("white", dash)):
        d["road"] = whole(d["road"] | d[k].intersection(gone))
        d[k] = whole(d[k].difference(gone))
    say.append(f"leaps of a centre line: {leapt}, short pieces left out: {n}")
    say.append(f"short dashes left out: {len(polygons(dash))}")
    for k in d:  # the net again, for the overlays that follow
        d[k] = whole(shapely.set_precision(d[k], 0.001))
    return say


def fill(d, gap, reach=0.8):
    """Gives the ground that the survey has no kind for to its neighbours in `d`: most of it lies
    where a house is drawn smaller than its outline. Beside paving a strip `reach` metres wide goes
    on as that, so that a drive meets its garage; the rest is lawn, or what it borders on most."""
    hard = [(k, near(d[k])) for k in ("lot", "yard", "pave")]
    green, got = near(d["lawn"]), {k: [] for k in ("lot", "yard", "pave", "lawn")}
    for g in polygons(gap):
        rim = g.buffer(0.05)
        at = {k: f(g, 1).intersection(rim).area for k, f in [*hard, ("lawn", green)]}
        most, rest = max(at, key=at.get), g
        if most == "lawn":
            for k, f in hard:
                if at[k]:
                    wide = f(g, 1).buffer(reach, join_style="mitre")
                    got[k].append(rest.intersection(wide))
                    rest = rest.difference(wide)
        got[most if at[most] else "yard"].append(rest)
    for k, more in got.items():
        d[k] = whole(unary_union([d[k], *more]))


CAR = 10.0  # m2 that a car needs to stand


def no_yards(d, cover, window):
    """Gives asphalt that is too small for a car and touches no street to the walk or the lawn
    that it borders on most: slips between a walk and a wall, what the survey took for a drive.
    `cover`: what hides the ground. What the edge of `window` cuts stays: the rest of it lies
    outside. Returns how many."""
    street = whole(d["road"] | d["white"] | d["yellow"])
    seen = whole(unary_union([d["yard"], d["lot"]]).difference(
        unary_union([cover, street, d["pave"], d["lawn"]])))  # fmt: skip
    sides = {k: near(d[k]) for k in ("pave", "lawn")}
    got, away = {"pave": [], "lawn": []}, near(street)
    for g in polygons(seen):
        rim = g.buffer(0.05)
        if (g.area >= CAR or rim.intersects(window.boundary)
                or not away(g).intersection(rim).is_empty):  # fmt: skip
            continue
        at = {k: f(g).intersection(rim).area for k, f in sides.items()}
        if max(at.values()) > 0:
            got[max(at, key=at.get)].append(g.buffer(0.01))
    gone = unary_union([*got["pave"], *got["lawn"]])
    for k in ("yard", "lot"):
        d[k] = whole(d[k].difference(gone))
    d["pave"] = whole(unary_union([d["pave"], *got["pave"]]))
    d["lawn"] = whole(unary_union([d["lawn"], *got["lawn"]]))
    return sum(map(len, got.values()))


def no_island(g):
    """Whether a small lawn in asphalt is no bed of a car park: too small or too slim for one."""
    return g.area < 8 or g.buffer(-0.6).is_empty


def short_dashes(white):
    return [g for g in paint(white, SHORT) if 0.05 < g.area < 0.35 and g.area / length(g) < 0.13]
