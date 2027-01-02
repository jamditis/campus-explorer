"""Two areas with tiles of their own keep 0.1 m apart (layout.claims: each is built alone, so they
cannot share an edge). Left open, that gap shows as a slot in the road, with a strip of the older
ground standing in it. An area names the neighbours it closes the gap to (footprint.json supersede
`closes_gap_to`): its cut then takes the strip (supersede.py), the edge reads the neighbour's
ground across the gap (edge.py REACH) and its ground reaches under the neighbour's edge
(ground.py). Only one of two neighbours does this. A cut also spares the strip where a neighbour
closes the gap from its side (`closed`, `kept`): an older area's outline can lie on the same line,
and two cuts over one strip would leave the slot open. Pure, tested in tests/py/test_gaps.py."""

import math

REACH = 0.16  # metres: a neighbour's outline this near lies across a gap
CORNER = 0.2  # metres: a corner of the neighbour this near is what a corner here points at
CUT = -0.01  # metres past the neighbour's outline the cut goes: just short of its ground
UNDER = 0.03  # metres past it that this area's ground reaches under the neighbour's
SINK = 0.012  # metres it goes down on the way, so that the neighbour's surface lies on top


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
