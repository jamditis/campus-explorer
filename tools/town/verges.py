"""Where a street's sidewalk really lies: most streets of a town have a strip of lawn between the
curb and the walk. The scan's brightness shows the walk as a dark band between two bright strips,
measured outward from the edge of the roadway. Needs numpy and shapely."""

import math

import numpy as np
from shapely import get_parts
from shapely.geometry import LineString, Point, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

OUT = np.arange(0.25, 6.0, 0.25)  # metres from the edge of the roadway
CELL = 0.25  # metres, of the brightness picture
WIDE = 1.5  # a sidewalk
PAVED = 3.4  # what a street has beside it when nothing is measured (plan.py)
REACH = 6.0  # how far from the roadway the map may have drawn that walk
CORNER = 4.0  # paved whole at both ends of a run
WINDOW, LEAP = 24.0, 8.0  # metres along the street that one measure takes, and to the next one
CLEAR = 0.12  # how much darker than both strips a walk is
GREEN = 6200  # brightness of the 2023 scan: lawn is above it, concrete and asphalt below
SCRAP = 5.0  # square metres: a rest of lawn between two crossings that is no lawn
NEAR = 0.7  # metres that a measure may lie beside the straight walk


def sampler(picture, bounds):
    """sample(x, y) of a brightness picture with its first row at the south edge."""

    def sample(x, y):
        i, j = ((v - b) / CELL for v, b in ((x, bounds[0]), (y, bounds[1])))
        rows, cols = picture.shape
        return picture[j.astype(int).clip(0, rows - 1), i.astype(int).clip(0, cols - 1)]

    return sample


def runs(road, turn=14.0):
    """The roadway's edges as lines without corners, the roadway on their left."""
    for q in getattr(road, "geoms", [road]):
        q = orient(q.simplify(0.3))
        for ring in (q.exterior, *q.interiors):
            c = list(ring.coords)[:-1]
            n = len(c)
            h = [math.atan2(c[(i + 1) % n][1] - c[i][1], c[(i + 1) % n][0] - c[i][0])
                 for i in range(n)]  # fmt: skip
            bend = [abs(math.remainder(h[i] - h[i - 1], math.tau)) > math.radians(turn)
                    for i in range(n)]  # fmt: skip
            start = bend.index(True) if any(bend) else 0
            line = [c[start]]
            for k in range(1, n + 1):
                i = (start + k) % n
                line.append(c[i])
                if bend[i] or k == n:
                    yield LineString(line)
                    line = [c[i]]


def across(line, at):
    """[(x, y), (outward)] at the metres `at` along a line."""
    p = np.array([line.interpolate(s).coords[0] for s in at])
    q = np.array([line.interpolate(s + 0.5).coords[0] for s in at])
    r = np.array([line.interpolate(max(s - 0.5, 0)).coords[0] for s in at])
    u = (q - r) / np.maximum(np.hypot(*(q - r).T), 1e-6)[:, None]
    return p, np.c_[u[:, 1], -u[:, 0]]


def dip(profile):
    """The middle of the darkest band as wide as a walk with a brighter strip on both sides, or
    None."""
    n = round(WIDE / 0.25)
    best, where = CLEAR, None
    for a in range(2, len(OUT) - n - 2):
        band = profile[a + 1 : a + n - 1].mean()
        rim = min(profile[max(0, a - 3) : a].max(), profile[a + n : a + n + 4].max())
        if rim > GREEN and 1 - band / rim > best:
            best, where = 1 - band / rim, OUT[a] - 0.125 + WIDE / 2
    return where


def measure(line, sample):
    """(metres along, brightness [along, outward], [(metre, middle of the walk)]) of one edge."""
    at = np.arange(CORNER, line.length - CORNER, 1.0)
    p, out = across(line, at)
    v = sample(p[:, 0, None] + out[:, 0, None] * OUT, p[:, 1, None] + out[:, 1, None] * OUT)
    found = []
    for s in np.arange(CORNER, max(line.length - CORNER - WINDOW, CORNER) + 0.1, LEAP):
        k = (at >= s) & (at <= s + WINDOW)
        mid = dip(np.median(v[k], 0)) if k.sum() >= 8 else None
        found.append((s + min(WINDOW, line.length - 2 * CORNER) / 2, mid))
    return at, v, found


def straight(found):
    """The walk's distance from the roadway as a + b s, or None."""
    good = [(s, m) for s, m in found if m is not None]
    if not good:
        return None
    s, m = np.array(good).T
    pairs = [(i, j) for i in range(len(s)) for j in range(i) if s[i] - s[j] > 20]
    far = [(m[j] - m[i]) / (s[j] - s[i]) for i, j in pairs]
    b = float(np.clip(np.median(far), -0.02, 0.02)) if far else 0.0
    return float(np.median(m - b * s)), b


def spans(found, mid, length):
    """[(s0, s1)] along the edge where the walk was found close to the straight one; a gap
    under trees is bridged, and an end that close goes on to the corner."""
    hits = [s for s, m in found if m is not None and abs(m - mid(s)) < NEAR]
    out = []
    for s in hits:
        if out and s - out[-1][1] <= 7 * LEAP + 0.1:
            out[-1][1] = s
        else:
            out.append([s, s])
    half = min(WINDOW, length - 2 * CORNER) / 2
    a = [(s0 - half, s1 + half) for s0, s1 in out if s1 > s0 or len(found) < 3]
    last, reach = length - CORNER, 3 * LEAP
    return [
        (CORNER if s0 < CORNER + reach else s0, last if s1 > last - reach else s1) for s0, s1 in a
    ]


def strip(line, s0, s1, near, far):
    """The area from s0 to s1 along a line, between two distances (functions of s) from it."""
    at = np.r_[np.arange(s0, s1, 4.0), s1]
    bends = [line.project(q) for q in map(Point, line.coords[1:-1])]
    at = np.unique(np.r_[at, [b for b in bends if s0 < b < s1]])
    p, out = across(line, at)
    a, b = (p + out * np.array([f(s) for s in at])[:, None] for f in (near, far))
    return Polygon([*a, *b[::-1]]).buffer(0)


def drives(at, v, mid):
    """[(s0, s1)] where the strip between the roadway and the walk is as dark as a drive."""
    k = [(OUT > 0.3) & (OUT < max(mid(s) - WIDE / 2, 0.8)) for s in at]
    lit = np.array([row[m].max() for row, m in zip(v, k, strict=True)])
    dark = lit < 0.6 * np.percentile(lit, 70)
    dark = np.convolve(dark, np.ones(3), "same") >= 2
    edge = np.flatnonzero(np.diff(np.r_[0, dark.astype(int), 0]))
    return [(at[i] - 0.5, at[j - 1] + 0.5) for i, j in zip(edge[::2], edge[1::2], strict=True)
            if j - i >= 3]  # fmt: skip


def zero(_s):
    return 0.0


def limit(_s):
    return REACH


def walks(road, sample, frame):
    """(lawn, paving, reach) beside the roadway, wherever the scan shows a walk with lawn on both
    sides. A sidewalk of the map inside `reach` is the same walk drawn less exactly; drives are
    left out.
    `sample(x, y)`: the brightness of the ground."""
    soft, hard, reach = [], [], []
    for line in runs(road):
        if line.length < 2 * CORNER + 8 or not frame.contains(line.interpolate(0.5, True)):
            continue
        at, v, found = measure(line, sample)
        fit = straight(found)
        if fit is None:
            continue
        mid = lambda s, f=fit: f[0] + f[1] * s  # noqa: E731
        near = lambda s, m=mid: m(s) - WIDE / 2  # noqa: E731
        away = lambda s, m=mid: m(s) + WIDE / 2  # noqa: E731
        far = lambda s, m=mid: max(PAVED, m(s) + WIDE / 2) + 0.4  # noqa: E731
        cross = drives(at, v, mid)
        for s0, s1 in spans(found, mid, line.length):
            ends = [0 if s0 == CORNER else s0, line.length if s1 == line.length - CORNER else s1]
            keep, over = [strip(line, *ends, near, away)], [Polygon()]
            for a, b in cross:
                a, b = max(a, s0), min(b, s1)
                if b - a > 1:
                    keep.append(strip(line, a, b, zero, far))
                    over.append(strip(line, a, b, zero, limit))
            hard += keep
            reach.append(strip(line, s0, s1, zero, limit).difference(unary_union(over)))
            soft.append(strip(line, s0, s1, zero, far).difference(unary_union(keep)))
    hard = unary_union(hard)
    lawn = get_parts(unary_union(soft).difference(hard))
    scraps = [g for g in lawn if g.area < SCRAP]
    soft = unary_union([g for g in lawn if g.area >= SCRAP])
    return soft, unary_union([hard, *scraps]), unary_union(reach)
