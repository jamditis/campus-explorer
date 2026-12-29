"""The form of a roof from the heights that the laser scan has of it: rectangles in the directions
of the house, each with a flat, shed, gable or hip roof. Needs numpy (tests/py/test_town_roofs.py).

A house is a grid of heights in its own directions, `CELL` metres a cell, NaN where the scan has no
roof. The grid is split by straight cuts, each where it makes the fit better, until no cut pays for
the part that it adds. A part is a dict in cells: i0, i1, j0, j1, `kind`, `low` (the height at the
eaves) and `rise` (metres up per metre from the edge its kind counts from):

  flat     no rise
  ridge_x  a gable, the ridge along x: rises from both long sides
  ridge_y  a gable, the ridge along y
  hip      rises from all four sides
  shed_n, shed_s, shed_e, shed_w   one slope, up to that side
"""

import numpy as np

CELL = 0.5
CAP = 1.0  # metres: what a cell can cost at most, so that a chimney does not bend a roof
BARE = 0.75  # what a cell without a roof costs a part
PART = 9.0  # what a part must save, in cells of CAP
LEAST = 5  # cells: the narrowest part
RISE = (0.12, 2.4)


def from_edge(kind, ni, nj):
    """Metres from the edge that `kind` counts from, for ni cells along x and nj along y."""
    x, y = (np.arange(ni) + 0.5) * CELL, (np.arange(nj) + 0.5)[:, None] * CELL
    x, y = np.broadcast_to(x, (nj, ni)), np.broadcast_to(y, (nj, ni))
    w, h = ni * CELL, nj * CELL
    dx, dy = np.minimum(x, w - x), np.minimum(y, h - y)
    return {"ridge_x": dy, "ridge_y": dx, "hip": np.minimum(dx, dy), "shed_n": y,
            "shed_s": h - y, "shed_e": x, "shed_w": w - x}[kind]  # fmt: skip


PITCHED = ("ridge_x", "ridge_y", "hip", "shed_n", "shed_s", "shed_e", "shed_w")


def line(d, z):
    """z = low + rise * d, by least squares over the cells that the line explains."""
    w = np.ones(len(z), bool)
    low, rise = float(np.median(z)), 0.0
    for k in range(4):
        a, b = d[w], z[w]
        if len(a) < 6:
            break
        m, n = a.mean(), b.mean()
        v = ((a - m) ** 2).mean()
        rise = float(((a - m) * (b - n)).mean() / v) if v > 1e-6 else 0.0
        low = float(n - rise * m)
        r = np.abs(z - low - rise * d)
        w = r < max(0.45, float(np.median(r)) * (2.5 if k < 2 else 2.0))
    return low, rise


def fit(z):
    """The best part for a grid: (cost, kind, low, rise, size). A flat roof wins a tie, a shed must
    be clearly better than a gable."""
    have = ~np.isnan(z)
    n = int(have.sum())
    bare = BARE * (z.size - n)
    if n < 6:
        return n * CAP, None, 0.0, 0.0, z.shape
    v = z[have]
    low = float(np.median(v))
    best = (float(np.minimum(np.abs(v - low), CAP).sum()) + bare, "flat", low, 0.0, z.shape)
    if min(z.shape) * CELL >= 2.5:
        for kind in PITCHED:
            d = from_edge(kind, z.shape[1], z.shape[0])[have]
            low, rise = line(d, v)
            if not RISE[0] <= rise <= RISE[1]:
                continue
            cost = float(np.minimum(np.abs(v - low - rise * d), CAP).sum()) + bare
            cost += 0.03 * n + (0.05 * n if kind.startswith("shed") else 0.0)
            if cost < best[0]:
                best = (cost, kind, low, rise, z.shape)
    empty = n * CAP  # nothing here
    return best if best[0] <= empty else (empty, None, 0.0, 0.0, z.shape)


def cuts(z, step):
    """Each straight cut of the grid: (axis, place, one side, the other side)."""
    nj, ni = z.shape
    for i in range(LEAST, ni - LEAST + 1, step):
        yield 0, i, z[:, :i], z[:, i:]
    for j in range(LEAST, nj - LEAST + 1, step):
        yield 1, j, z[:j], z[j:]


def trim(z):
    """The grid without its bare edges, and how many cells went on the low side of x and of y."""
    have = ~np.isnan(z)
    out = []
    for axis in (0, 1):
        full = np.flatnonzero(have.mean(axis) > 0.2) if have.size else []
        out.append((full[0], full[-1] + 1) if len(full) else (0, 0))
    (i0, i1), (j0, j1) = out
    return z[j0:j1, i0:i1], int(i0), int(j0)


def split(z, i0=0, j0=0, room=5, whole=None):
    """The parts of a grid."""
    z, di, dj = trim(z)
    i0, j0 = i0 + di, j0 + dj
    if z.size == 0:
        return []
    whole = fit(z) if whole is None or di or dj or z.shape != whole[4] else whole
    if whole[0] > PART and room:
        found = None
        for step in (3, 1):  # first roughly, then about the best place
            near = found
            for axis, at, a, b in cuts(z, step):
                if near and (axis != near[1] or abs(at - near[2]) > 2):
                    continue
                fa = fit(a)
                if fa[0] + PART >= (found[0] if found else whole[0]):
                    continue
                fb = fit(b)
                cost = fa[0] + fb[0] + PART
                if cost < (found[0] if found else np.inf):
                    found = (cost, axis, at, a, b, fa, fb)
        # a cut may pay only with the next one: keep it when it is nearly as good
        if found and found[0] < whole[0] + (PART if room > 3 else 0):
            _, axis, at, a, b, fa, fb = found
            step = (at, 0) if axis == 0 else (0, at)
            parts = split(a, i0, j0, room - 1, fa) + split(b, i0 + step[0], j0 + step[1],
                                                           room - 1, fb)  # fmt: skip
            if sum(p["cost"] + PART for p in parts) - PART < whole[0]:
                return parts
    cost, kind, low, rise, _ = whole
    return [dict(i0=i0, i1=i0 + z.shape[1], j0=j0, j1=j0 + z.shape[0], kind=kind, low=low,
                 rise=rise, cost=cost)]  # fmt: skip


def top_of(part):
    """The height of the highest line of a part."""
    w, h = (part["i1"] - part["i0"]) * CELL, (part["j1"] - part["j0"]) * CELL
    run = {"flat": 0, "ridge_x": h / 2, "ridge_y": w / 2, "hip": min(w, h) / 2,
           "shed_n": h, "shed_s": h, "shed_e": w, "shed_w": w}[part["kind"]]  # fmt: skip
    return part["low"] + part["rise"] * run


def surface(part):
    """The heights of a part on its cells."""
    ni, nj = part["i1"] - part["i0"], part["j1"] - part["j0"]
    if part["kind"] == "flat":
        return np.full((nj, ni), part["low"])
    return part["low"] + part["rise"] * from_edge(part["kind"], ni, nj)


def parts_of(z):
    """The parts of a house that have a roof, the highest first."""
    found = [p for p in split(z) if p["kind"]]
    return sorted(found, key=lambda p: -top_of(p))
