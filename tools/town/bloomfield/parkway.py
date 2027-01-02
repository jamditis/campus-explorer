"""The Garden State Parkway through the plan: lane lines, edge lines and the barrier in its middle.
The middle, the lanes (3.7 m) and the edges are measured on the 2020 aerial, every 12 m;
north of the bridge at y -150 there is a lane more on the west side. UNVERIFIED: the barrier's
height and section, and the lines north of y 105, which the railway bridge and its trees hide.

Montgomery Street crosses it on a bridge that is not in the scan's ground: its place and width are
the map's, its heights those of the scan's points that have no class."""

import math

import cuttings
import numpy as np
from looks import material
from shapely.geometry import LineString, Point
from shapely.ops import substring, unary_union

MIDDLE = [  # from south to north, in the plan's metres
    (373.0, -577.0), (377.5, -567.0), (382.9, -556.3), (388.1, -545.2), (392.8, -534.2),
    (397.4, -523.0), (401.6, -512.0), (405.5, -500.7), (409.4, -489.3), (413.3, -478.0),
    (418.9, -454.7), (421.7, -443.0), (427.0, -419.6), (431.9, -396.1), (436.4, -372.5),
    (440.9, -349.0), (445.3, -325.4), (449.8, -301.8), (454.3, -278.2), (458.9, -254.7),
    (463.4, -231.1), (467.9, -207.5), (472.4, -184.0), (477.0, -160.4), (484.0, -125.2),
    (488.5, -101.6), (493.1, -78.1), (498.0, -54.6), (503.0, -31.1), (508.7, -7.8),
    (514.9, 15.2), (522.2, 38.1), (530.4, 60.6), (540.0, 82.6), (550.6, 104.2), (568.5, 135.6),
]  # fmt: skip
EAST, WEST = 13.35, 13.2  # the white edge lines, from the middle
YELLOW = 1.95
LANES = (5.75, 9.55)  # between them, on both sides
MORE = -150.0  # north of this y the west side has a fourth lane, its edge further out
FOURTH = 16.6
DASH, GAP = 3.0, 9.1  # metres
CONCRETE = material("concrete", "#b7b2a6")
# The streets' bridges that the scan files under no ground: the ends of the middle line, half the
# width with both walks, and the height of the walks at metres from the first end
BRIDGES = (
    # Montgomery Street
    (((384.0, -477.5), (450.0, -471.15)), 8.8,
     ((0, 10, 20, 30, 38, 46, 54, 62, 66.3),
      (39.73, 39.76, 39.9, 39.95, 39.91, 39.73, 39.48, 39.13, 38.97))),
    # the next one north: the deck's own points in the scan, the roadway's with a curb's height
    (((453.0, -147.44), (502.0, -143.94)), 8.3,
     ((0, 5, 9, 13, 17, 25, 33, 37, 41, 45, 49.1),
      (40.16, 40.34, 40.45, 40.51, 40.52, 40.53, 40.42, 40.34, 40.25, 40.1, 39.98))),
)  # fmt: skip


def on_bridge(x, y, ends):
    """(metres along a bridge from its first end, metres beside its middle, its length)."""
    (ax, ay), (bx, by) = ends
    long = math.dist((ax, ay), (bx, by))
    u = ((bx - ax) / long, (by - ay) / long)
    return (x - ax) * u[0] + (y - ay) * u[1], (y - ay) * u[0] - (x - ax) * u[1], long


def bridges():
    """What the scan of the ground does not know as a bridge."""
    return unary_union([LineString(ends).buffer(half, cap_style="flat")
                        for ends, half, _ in BRIDGES])  # fmt: skip


def level(x, y, z):
    """The street's height on a bridge in place of the ground's, which dips to the freeway."""
    for ends, half, crown in BRIDGES:
        s, v, long = on_bridge(x, y, ends)
        t = min(1.0, s / 6, (long - s) / 6, 1 - (abs(v) - half) / 4)
        if t > 0:
            return z + (float(np.interp(s, *crown)) - z) * t
    return z


def beside(line, off):
    """The line `off` metres to the right of the middle (to the left where it is negative)."""
    return line.parallel_offset(abs(off), "right" if off > 0 else "left", join_style="round")


def dashes(line):
    n = int(line.length // (DASH + GAP)) + 1
    return [substring(line, k * (DASH + GAP), k * (DASH + GAP) + DASH) for k in range(n)]


def paint():
    """{white, yellow}: the lines as faces."""
    line = LineString(MIDDLE)
    cut = min(range(len(MIDDLE)), key=lambda k: abs(MIDDLE[k][1] - MORE))
    south, north = LineString(MIDDLE[: cut + 1]), LineString(MIDDLE[cut:])
    broken = [beside(line, s * q) for s in (-1, 1) for q in LANES] + [beside(north, -WEST)]
    white = [beside(line, EAST), beside(south, -WEST), beside(north, -FOURTH)]
    white += [d for b in broken for d in dashes(b)]
    yellow = [beside(line, s * YELLOW) for s in (-1, 1)]
    return {k: unary_union([q.buffer(0.1, cap_style="flat") for q in v])
            for k, v in (("white", white), ("yellow", yellow))}  # fmt: skip


def build(m, p):
    """The barrier: a concrete wall, wide at its foot, on the freeway's own surface."""
    deck = p.d["decks"]["freeway"]
    area, z = p.shape("area", deck), cuttings.deck_heights(cuttings.lowered(deck["z"])[0])
    line = LineString(MIDDLE)
    n = round(line.length / 6)
    pts = [line.interpolate(line.length * k / n) for k in range(n + 1)]
    with m.inferred():
        for a, b in zip(pts, pts[1:], strict=False):
            mid = Point((a.x + b.x) / 2, (a.y + b.y) / 2)
            if not area.contains(mid):
                continue
            d = a.distance(b)
            v = (-(b.y - a.y) / d, (b.x - a.x) / d)
            for s in (-1, 1):
                foot, knee, top = (
                    [(q.x + v[0] * s * w, q.y + v[1] * s * w, z(q.x, q.y) + h) for q in (a, b)]
                    for w, h in ((0.32, -0.3), (0.32, 0.3), (0.1, 0.85))
                )
                for lo, hi in ((foot, knee), (knee, top)):
                    face = [lo[0], lo[1], hi[1], hi[0]]
                    m.poly(face if s < 0 else face[::-1], CONCRETE)
            c = [(q.x + v[0] * w, q.y + v[1] * w, z(q.x, q.y) + 0.85)
                 for q, w in ((a, -0.1), (b, -0.1), (b, 0.1), (a, 0.1))]  # fmt: skip
            m.poly(c, CONCRETE)
