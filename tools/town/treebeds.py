"""A street tree whose trunk the survey has in the paving: it stands on the lawn beside the walk
where there is one, else in a bed of soil at the kerb, so that one can walk past it."""

import math

from shapely import prepare
from shapely.geometry import Point, box
from shapely.ops import nearest_points

SOIL = ("mulch", "tree_soil", "#5a4a3b")
STONE = 0.15  # of the kerb
BED, SLIM = 1.2, 0.8  # metres: a bed's side, and its depth where the walk is narrow
FREE = 1.2  # what is left to walk on
DRIVE = 6.0  # how far a tree is moved out of a drive or a yard
LAWN, KERB = 2.5, 4.5  # how far a tree is moved to the lawn, and how far from the kerb it may be
ASIDE = (0, 1.5, -1.5, 3, -3, 4.5, -4.5)  # along the kerb, past a drive or a crossing


def onto(lawn, spot, ways, most=LAWN):
    """The nearest place on a lawn, 0.45 m from its edge, or None."""
    if lawn.is_empty:
        return None
    q = nearest_points(lawn, spot)[0]
    d = q.distance(spot)
    if not 0 < d < most:
        return None
    u = ((q.x - spot.x) / d, (q.y - spot.y) / d)
    at = Point(q.x + u[0] * 0.45, q.y + u[1] * 0.45)
    return at if lawn.contains(at.buffer(0.3)) and ways.distance(at) > 0.6 else None


def broad(pave, q, n):
    """How broad the paving is from a point of the kerb inward."""
    k = 1
    while k < 80 and pave.contains(Point(q[0] + n[0] * k / 10, q[1] + n[1] * k / 10)):
        k += 1
    return (k - 1) / 10


def place(spot, pave, road, dip, taken):
    """((x, y), the way inward, the bed's depth) at the kerb before a tree, or None."""
    edge = nearest_points(road, spot)[0]
    d = edge.distance(spot)
    if not 0.05 < d < KERB:
        return None
    n = ((spot.x - edge.x) / d, (spot.y - edge.y) / d)
    for k in ASIDE:
        q = nearest_points(road, Point(spot.x - n[1] * k, spot.y + n[0] * k))[0]
        wide = broad(pave, (q.x, q.y), n)
        deep = BED if wide >= STONE + BED + FREE else SLIM
        if wide < STONE + deep + FREE - 0.05:
            continue
        at = q.x + n[0] * (STONE + deep / 2), q.y + n[1] * (STONE + deep / 2)
        low = dip and dip.low((q.x, q.y), 2.4)
        if not low and all(math.dist(at, t) > 2.4 for t in taken):
            return at, n, deep
    return None


def plant(m, p, built):
    """Moves the trees of the plan and draws their beds. Returns what it did, in numbers."""
    pave, lawn, road = (p.laid[k] for k in ("pave", "lawn", "road"))
    drives = p.laid.get("yard", Point()) | p.laid.get("lot", Point())
    prepare(drives)
    for g in (pave, lawn, road, built):
        prepare(g)
    count = {"in all": 0, "to the lawn": 0, "to a bed at the kerb": 0, "a bed where it stands": 0}
    count |= {"taken out": 0, "out of a drive to the lawn": 0, "taken out of a drive": 0}
    rows, taken = [], [t[:2] for t in p.d["trees"] if not pave.contains(Point(t[:2]))]
    for t in p.d["trees"]:
        spot = Point(t[:2])
        if drives.contains(spot):
            green = onto(lawn, spot, road, DRIVE)
            if green:
                rows.append([green.x, green.y, *t[2:]])
            count["out of a drive to the lawn" if green else "taken out of a drive"] += 1
            continue
        if not pave.contains(spot):
            rows.append(t)
            continue
        count["in all"] += 1
        green = onto(lawn, spot, road)
        if green:
            count["to the lawn"] += 1
            rows.append([green.x, green.y, *t[2:]])
            continue
        bed = place(spot, pave, road, p.dip, taken)
        if bed is None:
            if road.distance(spot) < STONE + FREE or not pave.contains(spot.buffer(BED * 0.75)):
                count["taken out"] += 1  # no room for a tree and a walk
                continue
            count["a bed where it stands"] += 1
            bed = (spot.x, spot.y), (0.0, 1.0), BED
        else:
            count["to a bed at the kerb"] += 1
        (x, y), n, deep = bed
        taken.append((x, y))
        rows.append([x, y, *t[2:]])
        four = list(box(-BED / 2, -deep / 2, BED / 2, deep / 2).exterior.coords)[:4]
        ring = [(x + n[1] * a + n[0] * b, y - n[0] * a + n[1] * b) for a, b in four]
        with m.inferred():
            m.poly([(*q, p.drawn(*q) + 0.015) for q in up(ring)], SOIL)
    p.d["trees"] = rows
    return count


def up(ring):
    """A ring seen from above, anticlockwise."""
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, [*ring[1:], ring[0]], strict=True))
    return ring if area > 0 else ring[::-1]
