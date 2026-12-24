"""The planks and slats of the arena's tables and ring bench as plain numbers (pure, tested)."""

import math

SEAT = 0.43  # metres, the bench's seat over the floor
INNER, OUTER = 0.5, 0.92  # the seat's edges from the middle of the column
BACK, TOP = 0.45, 0.8  # the back's top: its distance from the middle and its height
SLATS = 48


def ring_slats(n=SLATS):
    """The slats of the ring bench as strips (radius, height) from the seat's lip up the back, with
    the angle of each and its width there. The middle of the column is 0, 0."""
    side = [(OUTER, SEAT - 0.09), (OUTER, SEAT - 0.02), (OUTER - 0.04, SEAT + 0.02),
            (0.62, SEAT - 0.02), (0.54, SEAT + 0.03), (BACK + 0.02, TOP)]  # fmt: skip
    out = []
    for k in range(n):
        a = math.tau * k / n
        out.append([(a, r, z, 0.62 * math.tau * r / n) for r, z in side])
    return out


def picnic(long=2.4):
    """A long picnic table, all of it red, u along it and v across, z over the floor: (kind, foot,
    head, width, depth) of its planks and of the two frames' beams."""
    half, out = long / 2, []
    for v in (-0.29, -0.145, 0.0, 0.145, 0.29):
        out.append(("red", (-half, v, 0.735), (half, v, 0.735), 0.135, 0.04))
    for v in (-0.78, -0.64, 0.64, 0.78):
        out.append(("red", (-half, v, 0.44), (half, v, 0.44), 0.13, 0.04))
    for u in (-half + 0.32, half - 0.32):
        out.append(("red", (u, -0.34, 0.68), (u, 0.34, 0.68), 0.09, 0.07))
        out.append(("red", (u, -0.82, 0.35), (u, 0.82, 0.35), 0.05, 0.14))
        for s in (-1, 1):
            out.append(("red", (u, s * 0.6, -0.02), (u, s * 0.22, 0.66), 0.09, 0.08))
    return out


FLAT = 0.61  # the eight-sided table: half its width from side to side
SEATS = (0.7, 0.97)  # the benches' inner and outer edge, measured the same way
CORNER = math.pi / 8


def _across(a, reach):
    """The point at angle `a` on an eight-sided outline `reach` from the middle to each side, one
    side square to angle 0."""
    side = (a + CORNER) % (2 * CORNER) - CORNER
    r = reach / math.cos(side)
    return r * math.cos(a), r * math.sin(a)


def octagon():
    """The eight-sided walk-in table: (boards, beams). A board is (ring, low, high), red planks of
    the top cut to its outline and four benches, each round one corner, with gaps to walk in; the
    black beams are as in `picnic`."""
    boards, beams, n = [], [], 8
    wide = 2 * FLAT / n
    corner = FLAT * math.tan(CORNER)

    def reach(v):  # half the top's length at v across the planks
        return FLAT if abs(v) <= corner else FLAT - (abs(v) - corner)

    for k in range(n):
        a, b = -FLAT + k * wide + 0.004, -FLAT + (k + 1) * wide - 0.004
        cuts = [a, *(c for c in (-corner, corner) if a < c < b), b]
        ring = [(reach(v), v) for v in cuts] + [(-reach(v), v) for v in reversed(cuts)]
        boards.append((ring, 0.715, 0.755))
    for k in range(4):
        mid = CORNER + k * math.pi / 2  # each bench bends round a corner of the outline
        turn = [mid - math.radians(39), mid, mid + math.radians(39)]
        ring = [_across(a, SEATS[1]) for a in turn] + [_across(a, SEATS[0]) for a in turn[::-1]]
        boards.append((ring, 0.42, 0.46))
        feet = [mid - math.radians(28), mid + math.radians(28)]
        post = [(0.86 * math.cos(a), 0.86 * math.sin(a)) for a in feet]
        for x, y in post:
            beams.append(((x, y, -0.02), (x, y, 0.42), 0.08, 0.08))
        beams.append(((*post[0], 0.04), (*post[1], 0.04), 0.07, 0.08))
        beams.append(((*post[0], 0.37), (*post[1], 0.37), 0.05, 0.1))
        c, s = math.cos(mid), math.sin(mid)
        beams.append(((0.8 * c, 0.8 * s, 0.05), (0.36 * c, 0.36 * s, 0.7), 0.1, 0.08))
    for a in (CORNER, CORNER + math.pi / 2):
        c, s = math.cos(a), math.sin(a)
        for r, z in ((0.9, 0.36), (0.52, 0.665)):
            beams.append(((-r * c, -r * s, z), (r * c, r * s, z), 0.05, 0.1))
    return boards, beams


def blocks(path, long=0.4, gap=0.012):
    """Edging blocks in a row along `path` [(x, y), ...]: (middle, degrees, length) of each."""
    steps = [math.dist(a, b) for a, b in zip(path, path[1:], strict=False)]
    n = max(1, round(sum(steps) / long))

    def at(d):
        for (a, b), step in zip(zip(path, path[1:], strict=False), steps, strict=True):
            if d <= step + 1e-9:
                t = min(d / step, 1.0)
                return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            d -= step
        return path[-1]

    ends = [at(sum(steps) * k / n) for k in range(n + 1)]
    return [
        (
            ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2),
            math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])),
            math.dist(a, b) - gap,
        )
        for a, b in zip(ends, ends[1:], strict=False)
    ]
