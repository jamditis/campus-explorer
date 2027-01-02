"""Two areas with tiles of their own keep 0.1 m apart (layout.claims: each is built alone, so they
cannot share an edge). Left open, that gap shows as a slot in the road, with a strip of the older
ground standing in it. An area names the neighbours it closes the gap to (footprint.json supersede
`closes_gap_to`): its cut then takes the strip (supersede.py), the edge reads the neighbour's
ground across the gap (edge.py REACH) and its ground reaches under the neighbour's edge
(ground.py). Only one of two neighbours does this. A cut also spares the strip where a neighbour
closes the gap from its side (`closed`, `kept`): an older area's outline can lie on the same line,
and two cuts over one strip would leave the slot open. Pure, tested in tests/py/test_gaps.py."""

import math

import geom

REACH = 0.16  # metres: a neighbour's outline this near lies across a gap
CORNER = 0.2  # metres: a corner of the neighbour this near is what a corner here points at
CUT = -0.01  # metres past the neighbour's outline the cut goes: just short of its ground
UNDER = 0.03  # metres past it that this area's ground reaches under the neighbour's
SINK = 0.012  # metres it goes down on the way, so that the neighbour's surface lies on top
SHORT = 0.04  # metres: paving that ends this near to its own outline was meant to reach it
PAINT = 1.5  # metres: a painted line that ends this near to the outline may go on behind it
BESIDE = 0.2  # metres aside that the neighbour's line may lie to be the same line
ALONG = 0.95  # cosine: the lines run the same way
PAST = 0.02  # metres past the outline that it goes then: the triangulation ends at the outline


def _nearest(ring, x, y):
    best, at = math.inf, None
    for i, (ax, ay) in enumerate(ring):
        bx, by = ring[(i + 1) % len(ring)]
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / ((dx * dx + dy * dy) or 1e-12)))
        d = math.hypot(ax + t * dx - x, ay + t * dy - y)
        if d < best:
            best, at = d, (ax + t * dx, ay + t * dy)
    return best, at


def across(point, neighbours, over):
    """The place `over` metres past the outline of the neighbour that lies across the gap from
    `point` (short of it when negative); None where no neighbour lies within REACH."""
    x, y = point[:2]
    for ring in neighbours:
        ring = [(p[0], p[1]) for p in ring]
        d, at = _nearest(ring, x, y)
        if not 1e-6 < d <= REACH:
            continue
        far, corner = min((math.hypot(cx - x, cy - y), (cx, cy)) for cx, cy in ring)
        if far <= CORNER:
            d, at = far, corner
        k = (d + over) / d
        return x + k * (at[0] - x), y + k * (at[1] - y)
    return None


def _beside(outline):
    """The 1 m cells within SHORT of an outline: a quick test for the many corners far from it."""
    cells = set()
    for i, (ax, ay) in enumerate(outline):
        bx, by = outline[(i + 1) % len(outline)]
        n = max(1, math.ceil(math.hypot(bx - ax, by - ay) / 0.5))
        for k in range(n + 1):
            x, y = math.floor(ax + (bx - ax) * k / n), math.floor(ay + (by - ay) * k / n)
            cells.update((x + u, y + v) for u in (-1, 0, 1) for v in (-1, 0, 1))
    return cells


def to_outline(rings, outline):
    """The rings of an area's paving with each corner that ends up to SHORT inside the area's own
    outline moved PAST it. Otherwise a sliver of lawn lies along the outline: the face under the
    edge is lawn then, the site build lowers it beside the paving, and the sky shows through the
    joint."""
    flat = [(p[0], p[1]) for p in outline]
    near, out = _beside(flat), []
    for ring in rings:
        moved = []
        for p in ring:
            if (math.floor(p[0]), math.floor(p[1])) in near:
                d, (x, y) = _nearest(flat, *p[:2])
                if 1e-6 < d <= SHORT and geom.inside(flat, *p[:2]):
                    k = PAST / d
                    p = (x + k * (x - p[0]), y + k * (y - p[1]), *p[2:])
            moved.append(p)
        out.append(moved)
    return out


def _leaves(outline, p, q):
    """Metres from `p`, an end inside the outline, on the way from `q` to the outline, if PAINT
    or less."""
    far = math.dist(p, q)
    if far < 1e-6 or not geom.inside(outline, *p):
        return None
    u, v, best = (p[0] - q[0]) / far, (p[1] - q[1]) / far, None
    for i, (ax, ay) in enumerate(outline):
        bx, by = outline[(i + 1) % len(outline)]
        dx, dy = bx - ax, by - ay
        det = dx * v - dy * u
        if abs(det) < 1e-9:
            continue
        t = ((dx * (ay - p[1])) - dy * (ax - p[0])) / det
        s = (u * (ay - p[1]) - v * (ax - p[0])) / det
        if 0 <= t <= PAINT and 0 <= s <= 1 and (best is None or t < best):
            best = t
    return None if best is None else (best, u, v)


def lines_meet(marks, outline, others):
    """An area's painted lines, each run up to the area's outline where a line of the same colour
    among `others`, the marks of its neighbours, goes on behind it. Each plan ends its lines where
    its author stopped, and a joint had up to 1.3 m of road without paint."""
    flat = [(p[0], p[1]) for p in outline]
    there = [m for m in others if len(m.get("line") or ()) > 1]
    out = []
    for m in marks:
        line = [tuple(p[:2]) for p in m.get("line") or ()]
        if len(line) < 2:
            out.append(m)
            continue
        for _ in (0, 1):  # the first end, then the other one
            line.reverse()
            go = _leaves(flat, line[-1], line[-2])
            if go is None:
                continue
            t, u, v = go
            x, y = line[-1]
            at = (x + u * t, y + v * t)
            if any(o["colour"] == m["colour"] and _goes_on(o["line"], at, u, v) for o in there):
                line.append((x + u * (t + PAST), y + v * (t + PAST)))
        out.append(dict(m, line=line))
    return out


def _goes_on(line, at, u, v):
    """Whether `line` runs through `at`, or ends up to PAINT short of it, along (`u`, `v`)."""
    ends = [q[:2] for q in line]
    for i, ((ax, ay), (bx, by)) in enumerate(zip(ends, ends[1:], strict=False)):
        long = math.dist((ax, ay), (bx, by))
        if long < 1e-6:
            continue
        dx, dy = (bx - ax) / long, (by - ay) / long
        t = (at[0] - ax) * dx + (at[1] - ay) * dy
        first, last = -PAINT if i == 0 else 0, long + (PAINT if i == len(ends) - 2 else 0)
        aside = abs((at[0] - ax) * dy - (at[1] - ay) * dx)
        if first <= t <= last and aside <= BESIDE and abs(dx * u + dy * v) >= ALONG:
            return True
    return False


def _spare(ring, there, kept):
    """`ring` and `there` (where the cut moves each corner) without the strips that the outlines
    `kept` close from their side: a run beside one gets a corner where that outline begins or ends,
    and the corners along it stay where they are."""
    pts, to = [], []
    for i, p in enumerate(ring):
        j = (i + 1) % len(ring)
        (ax, ay), (bx, by) = p[:2], ring[j][:2]
        long = math.hypot(bx - ax, by - ay)
        run = [(p, there[i], True)]
        if there[i] and there[j] and long > 1e-9:
            at = set()
            for x, y in (q[:2] for other in kept for q in other):
                t = ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / long
                off = abs((x - ax) * (by - ay) - (y - ay) * (bx - ax)) / long
                if off <= REACH:
                    at.update(round(t + d, 3) for d in (-CORNER, 0.0, CORNER))
            for t in (t / long for t in sorted(at) if 1e-3 < t < long - 1e-3):
                along = [
                    (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
                    for a, b in ((p, ring[j]), (there[i], there[j]))
                ]
                run.append((*along, False))
        for here, q, own in run:
            pts.append((here, own))
            to.append(None if q is None or across(here, kept, 0.0) else q)
    n = len(pts)
    need = [
        i
        for i in range(n)
        if pts[i][1] or not (to[i] is None) == (to[i - 1] is None) == (to[(i + 1) % n] is None)
    ]
    return [pts[i][0] for i in need], [to[i] for i in need]


def closed(ring, neighbours, over=CUT, kept=()):
    """The outline `ring` with its corners beside a gap moved across it. Where a gap begins or ends
    the outline steps straight across, so that nothing inside `ring` is lost. It stays where one of
    the outlines `kept` lies across the gap: those neighbours close it themselves."""
    there = [across(p, neighbours, over) for p in ring]
    if kept:
        ring, there = _spare(ring, there, kept)
    out = []
    for i, p in enumerate(ring):
        here, q = (p[0], p[1]), there[i]
        if q is None:
            out.append(here)
            continue
        before, after = there[i - 1], there[(i + 1) % len(ring)]
        out += ([here] if before is None else []) + [q] + ([here] if after is None else [])
    return out
