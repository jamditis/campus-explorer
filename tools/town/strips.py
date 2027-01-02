"""Drives as somebody lays them: strips with parallel edges, square to the house or the street. The
survey has them as patches of half-metre cells. Each patch is turned into the frame of a wall or a
walk near it, and its two edges are fitted with straight lines that step only where the paving gets
wider for good: at a court before a garage. Pure."""

import math

import numpy as np
import shapely
from shapely.affinity import rotate
from shapely.geometry import box
from shapely.ops import nearest_points, unary_union

CELL = 0.25  # metres
STEP = 5.0  # square metres that a step in an edge has to save
LAP = 0.35  # metres
AHEAD = 7.0  # metres: a strip that ends nearer to a walk or a street runs on to it
SLIM = 1.2  # metres: a spur or a notch that is narrower goes
LEAST = 2.6  # metres: the narrowest drive
MOST = 6000.0  # square metres: more is a motorway or a yard of works
SAME = 0.62  # the least share that the strips and the patch have in common


def parts(g):
    return [q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and q.area > 0.01]


def tiles(g, wide=40.0):
    """The parts of `g` cut along a square net: small shapes are quick to ask."""
    out = []
    for q in parts(g):
        x0, y0, x1, y1 = (math.floor(v / wide) for v in q.bounds)
        if x1 - x0 + y1 - y0 < 2:
            out.append(q)
            continue
        shapely.prepare(q)
        for i in range(x0, x1 + 1):
            for j in range(y0, y1 + 1):
                cell = box(i * wide, j * wide, (i + 1) * wide, (j + 1) * wide)
                if q.intersects(cell):
                    out += parts(q.intersection(cell))
    return out


def fitted(want, weight, step=STEP):
    """The values nearest to `want` that change seldom (each change costs `step`), and the cost."""
    low = want.min()
    grid = np.arange(low, want.max() + CELL / 2, CELL)
    cost, back = np.zeros(len(grid)), []
    for v, w in zip(want, weight, strict=True):
        k = int(cost.argmin())
        jump = cost[k] + step < cost
        back.append((jump, k))
        cost = np.where(jump, cost[k] + step, cost) + np.abs(grid - v) * w * CELL
    k = int(cost.argmin())
    out, least = [], float(cost[k])
    for jump, best in reversed(back):
        out.append(grid[k])
        if jump[k]:
            k = best
    return np.array(out[::-1]), least


def runs(row):
    """[(first, one past the last)] of the true cells."""
    edge = np.flatnonzero(np.diff(np.concatenate(([0], row.astype(np.int8), [0]))))
    return list(zip(edge[::2], edge[1::2], strict=True))


def chains(mask):
    """The patch in pieces that have one run in each row: [[(row, first, last)]]."""
    done, live = [], []
    for t, row in enumerate(mask):
        now, after = runs(row), []
        for a, b in now:
            over = [c for c in live if c[-1][1] < b and c[-1][2] > a]
            alone = len(over) == 1 and sum(q < over[0][-1][2] and r > over[0][-1][1]
                                           for q, r in now) == 1  # fmt: skip
            if alone:
                over[0].append((t, a, b))
                after.append(over[0])
            else:
                after.append([(t, a, b)])
                done.append(after[-1])
        live = after
    return done


def lapped(edge, weight):
    """How far each row of an edge runs on: LAP along a straight piece that is mostly at a wall."""
    out, first = np.zeros(len(edge)), 0
    for k in range(1, len(edge) + 1):
        if k == len(edge) or edge[k] != edge[first]:
            out[first:k] = LAP if weight[first:k].mean() < 0.65 else 0.0
            first = k
    return out


def laid(mask, free):
    """Boxes (x0, y0, x1, y1), in cells, for a patch, and what they cost. An edge counts in full
    where a lawn lies beside it (`free`); at a wall or a walk that edge is the wall's."""
    out, cost = [], 0.0
    wide = mask.shape[1]
    for c in chains(mask):
        t, a, b = np.array(c).T
        left = np.where((a > 0) & free[t, np.maximum(a - 1, 0)], 1.0, 0.3)
        right = np.where((b < wide) & free[t, np.minimum(b, wide - 1)], 1.0, 0.3)
        (lo, x), (hi, y) = fitted(a * CELL, left), fitted(b * CELL, right)
        cost += x + y + STEP
        # an edge at a wall or a walk runs on into it: no sliver of lawn stays there
        lo, hi = lo - lapped(lo, left), hi + lapped(hi, right)
        first = 0
        for k in range(1, len(t) + 1):
            if k == len(t) or lo[k] != lo[first] or hi[k] != hi[first]:
                if hi[first] > lo[first]:
                    p, q = max(round(lo[first] / CELL), 0), round(hi[first] / CELL)
                    low, top = t[first], t[k - 1] + 1
                    ends = free[max(low - 1, 0), p:q], free[min(top, len(free) - 1), p:q]
                    e = [LAP if len(v) and v.mean() < 0.5 else 0.0 for v in ends]
                    out.append((lo[first], low * CELL - e[0], hi[first], top * CELL + e[1]))
                first = k
    return out, cost


def frames(patch, edges):
    """The directions to try: those of the walls and walks near the patch, and its own."""
    long = {}
    for line in edges:
        (a, b), (x, y) = line.coords
        way = round(math.degrees(math.atan2(y - b, x - a))) % 90
        long[way] = long.get(way, 0) + line.length
    out = set(sorted(long, key=long.get)[-8:])
    c = list(patch.minimum_rotated_rectangle.exterior.coords)
    out.add(round(math.degrees(math.atan2(c[1][1] - c[0][1], c[1][0] - c[0][0]))) % 90)
    return sorted(out)


def onward(q, street, lawn):
    """The ground between the ends of a strip and a street that lies straight ahead."""
    c = [np.array(v) for v in q.exterior.coords[:4]]
    out = []
    for a, b, d in ((c[0], c[1], c[2]), (c[1], c[2], c[3]), (c[2], c[3], c[0]), (c[3], c[0], c[1])):
        wide, long = math.dist(a, b), math.dist(b, d)
        if not 2.0 < wide < 8 or long < wide:  # a-b: an end
            continue
        way = (b - d) / long
        ahead = shapely.Polygon([a, b, b + way * AHEAD, a + way * AHEAD])
        gap = ahead.difference(street)
        near = [g for g in parts(gap) if g.distance(shapely.LineString((a, b))) < 0.05]
        gap = unary_union(near)
        if (0.05 < gap.area < 0.9 * ahead.area and gap.intersection(lawn).area > 0.97 * gap.area
                and gap.boundary.intersection(street.buffer(0.02)).length > 0.8 * wide
        ):  # fmt: skip
            out.append(gap)
    return out


def strip(patch, lawn, edges, street=None):
    """The patch as strips, or None where strips do not describe it. `lawn`: the free ground about
    it, `edges`: lines of the walls and walks, `street`: streets and walks near it."""
    best = None
    at = patch.centroid
    for way in frames(patch, edges):
        p, q = (rotate(g, -way, origin=at) for g in (patch, lawn))
        x0, y0, x1, y1 = p.bounds
        x0, y0 = x0 - 1, y0 - 1
        x = x0 + (np.arange(math.ceil((x1 + 1 - x0) / CELL)) + 0.5) * CELL
        y = y0 + (np.arange(math.ceil((y1 + 1 - y0) / CELL)) + 0.5) * CELL
        gx, gy = np.meshgrid(x, y)
        smooth = p.buffer(SLIM / 2, join_style="mitre").buffer(-SLIM, join_style="mitre")
        smooth = smooth.buffer(SLIM / 2, join_style="mitre")
        for g in (smooth, q):
            shapely.prepare(g)
        mask, free = shapely.contains_xy(smooth, gx, gy), shapely.contains_xy(q, gx, gy)
        for m, f, swap in ((mask, free, False), (mask.T, free.T, True)):
            rows, cost = laid(m, f)
            if best is None or cost < best[0]:
                rows = [(b, a, d, c) for a, b, c, d in rows] if swap else rows
                best = cost, way, [box(x0 + a, y0 + b, x0 + c, y0 + d) for a, b, c, d in rows]
    if not best or not best[2]:
        return None
    rows = [rotate(q, best[1], origin=at) for q in best[2]]
    new = unary_union(rows).intersection(patch | lawn)
    both = new.intersection(patch).area / max(new.union(patch).area, 0.01)
    if both <= SAME:
        return None
    if street:
        new = unary_union([new, *(g for q in rows for g in onward(q, street, lawn | patch))])
    return new


def sides(shapes, least=3.0):
    """The straight pieces of the outlines, those longer than `least` metres."""
    out = []
    for g in shapes:
        for q in parts(g):
            for ring in (q.exterior, *q.interiors):
                c = np.asarray(ring.coords)
                for k in np.flatnonzero(np.hypot(*(c[1:] - c[:-1]).T) > least):
                    out.append(shapely.LineString(c[k : k + 2]))
    return out


def ragged(yard, lawn):
    """The drives and yards whose edges at a lawn run in more than two directions, square to each
    other: [patch]. A tenth of the edge may."""
    out, tree = [], shapely.STRtree(green := tiles(lawn))
    for g in parts(yard):
        if not 6 < g.area < MOST:
            continue
        here = unary_union([green[i].buffer(0.05) for i in tree.query(g, "dwithin", 0.05)])
        way, size = [], []
        for ring in (g.exterior, *g.interiors):
            for a, b in zip(ring.coords, ring.coords[1:], strict=False):
                free = shapely.LineString((a, b)).intersection(here).length
                if free > 0.1:
                    way.append(math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) % 90)
                    size.append(free)
        if not size:
            continue
        way, size = np.array(way), np.array(size)
        off = np.abs((way[:, None] - way[None, :] + 45) % 90 - 45)
        if ((off < 4) * size).sum(1).max() < 0.9 * size.sum():
            out.append(g)
    return out


def spurs(yard, street, gates, least=2.4):
    """The parts of yards that hang on them by a neck narrower than a drive and lead neither to a
    street nor to a garage: a pool or a terrace that the scan took for a drive."""
    out = []
    doors = shapely.MultiPoint([q[:2] for q, *_ in gates])
    for g in parts(yard):
        lobes = parts(g.buffer(-least / 2, join_style="mitre"))
        if len(lobes) < 2 or g.area > MOST:
            continue
        lobes = [q.buffer(least / 2 + 0.05, join_style="mitre").intersection(g) for q in lobes]
        led = [q for q in lobes if q.distance(street) < 1.5 or q.distance(doors) < 3]
        if led:
            other = unary_union([q for q in lobes if q not in led])
            out += [
                q
                for q in parts(g.difference(unary_union(led)))
                if q.intersection(other).area > 1  # not a neck between two that lead somewhere
                and sum(q.distance(k) < 0.02 for k in led) < 2
            ]
    return out


def redraw(yard, lawn, fixed, street=None, drawn=None, most=MOST):
    """(yard, lawn, how many patches became strips, how many did not). `fixed`: the sides of the
    walls and the walks; `street`: streets and walks, to which a strip runs on;
    `drawn`: where the ground stays as it is."""
    lawns, lines = shapely.STRtree(green := tiles(lawn)), shapely.STRtree(fixed)
    roads = shapely.STRtree(paving := tiles(street) if street else [])
    more, less, n, kept = [], [], 0, 0
    for g in parts(yard):
        if not 6 < g.area < most or (drawn and g.intersection(drawn).area > 1):
            continue
        about = box(*g.bounds).buffer(AHEAD + 1, join_style="mitre")
        free = unary_union([green[i].intersection(about) for i in lawns.query(about)])
        ahead = unary_union([paving[i].intersection(about) for i in roads.query(about)])
        new = strip(g, free, [fixed[i] for i in lines.query(g, "dwithin", 3)], ahead)
        if new is None:
            kept += 1
            continue
        n += 1
        more.append(new.difference(g))
        less.append(g.difference(new))
    more, less = unary_union(more), unary_union(less)
    yard, lawn = yard.difference(less) | more, lawn.difference(more) | less
    return unary_union(parts(yard)), unary_union(parts(lawn)), n, kept


# ---- from a garage door to the street

COURT = 5.5  # metres before a garage door in which a car turns
FAR = 45.0  # how far to look for the street
SKEW = math.radians(14)  # how far a drive may lie off square where it is longer than NEAR
NEAR = 9.0
HALF = 1.4  # half the width of a drive
SILL = 4.0  # grass before a way in for cars, in the gap of a house smaller than its outline


def bar(q, n, half, far, near=0.0):
    """A box from `near` to `far` along `n` from `q`, `half` to each side."""
    u = -n[1], n[0]

    def at(s, t):
        return q[0] + u[0] * s + n[0] * t, q[1] + u[1] * s + n[1] * t

    return shapely.Polygon([at(-half, near), at(half, near), at(half, far), at(-half, far)])


def paired(gates):
    """The doors side by side in one wall as one: [(middle, way out, width)]."""
    out = []
    for (x, y, *_), n, wide in gates:
        for k, (q, m, w) in enumerate(out):
            apart = math.dist((x, y), q)
            flush = abs((x - q[0]) * n[0] + (y - q[1]) * n[1]) < 0.3
            if m[0] * n[0] + m[1] * n[1] > 0.99 and flush and apart < (w + wide) / 2 + 1.5:
                share = apart * wide / (w + wide) / max(apart, 1e-6)
                mid = q[0] + (x - q[0]) * share, q[1] + (y - q[1]) * share
                out[k] = mid, m, (w + wide) / 2 + apart
                break
        else:
            out.append(((x, y), n, wide))
    return out


def ways_out(q, n, wide, street):
    """The drives to try from a garage door: [(court or None, the drive's foot, its way, half its
    width)]. `street`: the nearest place of a walk, or None."""
    u, half = (-n[1], n[0]), min(max(wide / 2 + 0.3, HALF), 3.2)
    yield None, q, n, half
    for k in range(1, 27):
        for aside in (0.5 * k, -0.5 * k):
            lo, hi = min(-half, aside - HALF), max(half, aside + HALF)
            mid = (lo + hi) / 2
            court = bar((q[0] + u[0] * mid, q[1] + u[1] * mid), n, (hi - lo) / 2, COURT)
            yield court, (q[0] + u[0] * aside, q[1] + u[1] * aside), n, HALF
    court = bar(q, n, half, COURT)
    foot = q[0] + n[0] * (COURT - HALF), q[1] + n[1] * (COURT - HALF)
    for sign in (1, -1):  # past the garage's side
        yield court, foot, (u[0] * sign, u[1] * sign), HALF
    if street and (far := math.dist(street, foot)) > 0.5:
        yield court, foot, ((street[0] - foot[0]) / far, (street[1] - foot[1]) / far), HALF


def square_to(edge, way):
    """How far, in radians, `way` lies off square to a line."""
    (a, b), (x, y) = edge.coords
    off = (math.atan2(y - b, x - a) - math.atan2(way[1], way[0])) % (math.pi / 2)
    return min(off, math.pi / 2 - off)


def to_gates(gates, hard, lawn, walls, trunks):
    """The drives that garage doors lack: (area, doors on paving, doors that got a drive, [doors
    that no drive reaches]). `hard`: paving that leads to a street."""
    ground, built = shapely.STRtree(rows := tiles(hard)), shapely.STRtree(walls)
    trees = shapely.STRtree([shapely.Point(t[0], t[1]) for t in trunks])
    rims = shapely.STRtree(edges := sides([hard], 1.5))
    new, fine, lost = [], 0, []
    for q, n, wide in paired(gates):
        apron = bar(q, n, wide / 2, 2.5, 0.3)
        here = unary_union([rows[i] for i in ground.query(apron)]).intersection(apron)
        if here.area > 0.5 * apron.area or any(g.intersects(apron) for g in new):
            fine += 1
            continue
        best, close = None, rims.query_nearest(shapely.Point(q), max_distance=FAR)
        spot = nearest_points(edges[close[0]], shapely.Point(q))[0] if len(close) else None
        for court, foot, way, half in ways_out(q, n, wide, spot and (spot.x, spot.y)):
            ray = shapely.LineString([foot, (foot[0] + way[0] * FAR, foot[1] + way[1] * FAR)])
            hits = ground.query(ray, "intersects")
            if not len(hits):
                continue
            start = shapely.Point(foot)
            far = min(start.distance(rows[i].intersection(ray)) for i in hits)
            if best and far * half * 2 >= best[0]:
                continue
            end = shapely.Point(foot[0] + way[0] * far, foot[1] + way[1] * far)
            rim = [edges[i] for i in rims.query(end, "dwithin", 0.3)]
            if far > NEAR and not any(square_to(e, way) < SKEW for e in rim):
                continue
            drive = bar(foot, way, half, far + 0.5)
            shape = drive if court is None else drive | court
            cost = shape.area + 12 * len(trees.query(shape, "intersects"))
            if best and cost >= best[0]:
                continue
            if sum(walls[i].intersection(shape).area for i in built.query(shape)) > 0.4:
                continue
            best = cost, shape
        if best:
            new.append(best[1])
        else:
            lost.append(q)
    return unary_union(new).intersection(lawn), fine, len(new), lost


def sills(gates, hard, lawn):
    """The grass between the ways in for cars and the paving right before them (`hard`)."""
    out, ground = [], shapely.STRtree(rows := tiles(hard))
    for q, n, wide in gates:
        far = []
        for aside in (-0.4 * wide, 0.0, 0.4 * wide):
            x, y = q[0] - n[1] * aside, q[1] + n[0] * aside
            ray = shapely.LineString([(x, y), (x + n[0] * SILL, y + n[1] * SILL)])
            hits = ground.query(ray, "intersects")
            if len(hits):
                at = shapely.Point(x, y)
                far.append(min(at.distance(rows[i].intersection(ray)) for i in hits))
        if far:
            out.append(bar(q, n, wide / 2, max(far) + 0.5, -0.4))  # and to the back of a recess
    return unary_union(out).intersection(lawn)
