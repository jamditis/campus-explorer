"""Ground heights for the southwest build. numpy only (no bpy), so it can be tested outside Blender.

Heights are 3DEP LiDAR ground (class 2) returns on a 1 m grid. Soft ground follows them, lightly
smoothed.
Paving does not: a road is a graded surface, so paved ground is smoothed over 5 m using paved cells
only
(a bank or a planting bed beside the road does not pull it up or down). Without that, the noise of a
few
LiDAR returns per square metre shows as lumps in roads and walks.
"""

import gaps
import geom
import numpy as np

BLEND = 4.0  # width of the band along the footprint edge that blends into the neighbours' ground
GRADE = 5.0  # smoothing length of paved ground, metres
GRADE_RIDGE = 0.3  # cells squared: how firmly a slope paved cells hardly show is held level
GRADE_LEVEL = 1.0  # metres: paving this far above or below a cell counts less in its grade
REACH = 6.0  # an edge sample speaks for ground within this distance of it, metres
SEAM = 0.15  # paving meets a neighbour flush only when they are this close in height already
# Soft ground meets the neighbour's ground this far under it at the footprint, eased out over the
# blend like the step itself. Read 5 cm outside the outline, edge heights put the soft ground's edge
# on the far field within a few centimetres either way, and where it stood over it the skirt showed
# as a thin dark line (sw19: 1,427 far-field edge points more than 2 cm over). Tile heights are
# stored to about 1 cm, so 2 cm keeps an edge that meets the far field at least a centimetre under
# it after rounding. 3 cm took 1,200 more points under 1 cm over (of about 5,600 left, nearly all
# where the blend, averaged over 12 samples, misses the far field by more than any tuck) but made
# 42 more edge points worse than sw18 by over 0.1 m, deepening steps that were there already.
# Paving, graded or not, and edges shared with another scripted area are not tucked.
EDGE_TUCK = 0.02
# metres from an edge shared with another scripted area over which the tuck fades in
EDGE_TUCK_FADE = 1.0
# the neighbour's ground this far over the footprint edge gets a face up to it, seen from this side;
# at 5 cm the steps below it showed the sky through as white slits along a road's verge. A tucked
# edge lies EDGE_TUCK under its neighbour by intent: without the 2 mm over it, rounding stood a
# 4 cm face on every other piece of such an edge, a dark line in the lawn
BANK = EDGE_TUCK + 0.002
LEVEL_PCT = 10  # percentile of the shore's ground that sets a water level (see shore_level)
CAP_GAP = 0.03  # ground held this far below a cap's top (the rows of a seating bowl)
CAP_EDGE = 0.05  # a point this close to a cap's outline is held by it too
EDGE_RUN = (
    12  # edge samples (1 m apart) averaged each side, so the blended edge has no lumps either
)
HEIGHT_RUN = 3  # edge samples averaged each side where the neighbour is met as a height
BREAK_CLOSE = 0.2  # metres: samples this close either side of a step in the neighbour place it
LINE_STEP = 0.5  # metres between the points of a line in from a step (break_lines)
LINE_MAX = 12.0  # metres: the deepest such line
RUN_STEP = 1.5  # edge samples further apart than this are not one run (edge.py: 1 m apart)
RUN_DZ = 0.3  # metres: nor are two samples whose heights jump by more (two meshes meet there)
SIDE = 3  # break points: samples each side whose means must show the step too (not noise)
FOLLOW_TOL = 0.05  # metres: a neighbour this close to following the LiDAR is met as an offset
# Where the LiDAR runs on across the edge with no step (a road cut, not a wall or a bank), a
# step to the neighbour is the neighbour's error (a coarse skirt or far-field ground): the ground
# there, paving too, ramps to meet it, no steeper than RAMP_GRADE and over at most RAMP_MAX.
REAL_STEP = 0.25  # metres: a step the LiDAR shows across the edge larger than this is real
ACROSS = (2.0, 6.0)  # metres from the edge, each side, over which the LiDAR's step is read
RAMP_GRADE = 0.06  # mean slope of a ramp to a neighbour
RAMP_MAX = 30.0  # metres: the longest ramp
CUT_DEPTH = 8.0  # metres in from the edge over which a cut's paving is read
CUT_SLANT = 40.0  # degrees: a road crossing this far off the edge's normal still makes a cut
CUT_SHARE = 0.6  # paved share of CUT_DEPTH (paved 1 m in too) that makes a cut: a road crossing
# the edge, also at a slant; a drive or a walk along the edge is not one
ROAD_LIP = 0.02  # metres: a road that meets a coarse ground this close needs no corner there
ON_ROAD = 0.05  # metres: a point this close to a road's outline is on the road
FAR_OFF = 30.0  # metres: no ground of the plan lies this far above or below the measured ground
CUT_SPREAD = 4  # samples each side over which a cut's ramp and share are spread along the edge


def _blur(a, sigma):
    """Separable Gaussian blur with edge padding."""
    r = max(1, int(3 * sigma))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    p = np.pad(a, r, mode="edge")
    p = np.apply_along_axis(lambda v: np.convolve(v, k, mode="valid"), 0, p)
    return np.apply_along_axis(lambda v: np.convolve(v, k, mode="valid"), 1, p)


def _fill(a):
    """Fill empty cells with the mean of their filled neighbours, pass after pass."""
    a = a.copy()
    while np.isnan(a).any() and np.isfinite(a).any():
        p = np.pad(a, 1, constant_values=np.nan)
        stack = np.stack([p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]])
        n = np.isfinite(stack).sum(0)
        mean = np.nansum(stack, 0) / np.maximum(n, 1)
        m = np.isnan(a) & (n > 0)
        a[m] = mean[m]
    return a


def _inside(ring, px, py):
    """Vectorised even-odd test of points against one closed outline."""
    r = np.asarray(ring)
    hit = np.zeros(len(px), bool)
    ax, ay = r[:, 0], r[:, 1]
    bx, by = np.roll(ax, -1), np.roll(ay, -1)
    # few points lie level with one edge (from its lower end up to its higher): a slice of them all
    # in order of y
    order = np.argsort(py, kind="stable")
    level = np.asarray(py)[order]
    first = np.searchsorted(level, np.minimum(ay, by))
    last = np.searchsorted(level, np.maximum(ay, by))
    for i in np.flatnonzero(last > first):
        band = order[first[i] : last[i]]
        x = ax[i] + (py[band] - ay[i]) * (bx[i] - ax[i]) / (by[i] - ay[i])
        hit[band] ^= px[band] < x
    return hit


NEAR_CELL = 40.0  # metres: the squares `near_edges` sorts points into
NEAR_WORTH = 200_000  # points times edges from which sorting them saves time


def near_edges(a, b, px, py):
    """Split points and edges (a[k] to b[k]) into parts [(point indices, edge indices)] so that
    the nearest edge of every point is among its part's: a road of 1 km has a thousand edges, and a
    point beside it needs a dozen. The edges keep their order."""
    if len(px) * len(a) < NEAR_WORTH:
        return [(slice(None), np.arange(len(a)))]
    cell = np.floor(np.c_[px, py] / NEAR_CELL).astype(int)
    order = np.lexsort((cell[:, 1], cell[:, 0]))
    cut = np.nonzero(np.any(np.diff(cell[order], axis=0) != 0, axis=1))[0] + 1
    d = b - a
    ln = np.maximum((d * d).sum(1), 1e-12)
    out = []
    for part in np.split(order, cut):
        mid = (cell[part[0]] + 0.5) * NEAR_CELL
        t = np.clip(((mid - a) * d).sum(1) / ln, 0, 1)
        far = np.hypot(*(a + t[:, None] * d - mid).T)
        # no point of the square is further than half its diagonal from the middle
        out.append((part, np.nonzero(far <= far.min() + NEAR_CELL * 1.4143)[0]))
    return out


def _edge_distance(ring, px, py):
    """Distance from each point to the nearest edge of a closed outline."""
    r = np.asarray(ring, float)[:, :2]
    d = np.roll(r, -1, 0) - r
    ln = (d * d).sum(1)
    ln[ln == 0] = 1e-12
    out = np.empty(len(px))
    for k, e in near_edges(r, np.roll(r, -1, 0), px, py):  # all at once
        x, y = px[k][:, None] - r[e, 0], py[k][:, None] - r[e, 1]
        t = np.clip((x * d[e, 0] + y * d[e, 1]) / ln[e], 0, 1)
        out[k] = ((x - t * d[e, 0]) ** 2 + (y - t * d[e, 1]) ** 2).min(1)
    return np.sqrt(out)


def _normals(ring, px, py):
    """Outward unit normal of a closed outline at each point, from its nearest edge."""
    r = np.asarray(ring, float)
    sign = 1.0 if geom.area([tuple(p) for p in r]) > 0 else -1.0  # anticlockwise: right is out
    best, out = np.full(len(px), np.inf), np.zeros((len(px), 2))
    for a, b in zip(r, np.roll(r, -1, 0), strict=True):
        d = b - a
        ln = float(np.hypot(*d)) or 1e-12
        t = np.clip(((px - a[0]) * d[0] + (py - a[1]) * d[1]) / ln**2, 0, 1)
        dist = np.hypot(px - (a[0] + t * d[0]), py - (a[1] + t * d[1]))
        hit = dist < best
        best[hit] = dist[hit]
        out[hit] = sign * np.array([d[1], -d[0]]) / ln
    return out


def _project(ring, px, py):
    """Each point moved onto the nearest edge of a closed outline."""
    r = np.asarray(ring, float)
    best = np.full(len(px), np.inf)
    out = np.stack([px, py], 1).astype(float)
    for a, b in zip(r, np.roll(r, -1, 0), strict=True):
        d = b - a
        t = np.clip(((px - a[0]) * d[0] + (py - a[1]) * d[1]) / (float(d @ d) or 1e-12), 0, 1)
        q = np.stack([a[0] + t * d[0], a[1] + t * d[1]], 1)
        dist = np.hypot(px - q[:, 0], py - q[:, 1])
        hit = dist < best
        best[hit] = dist[hit]
        out[hit] = q[hit]
    return out


def unscanned(lidar_npz, ring, cell=4.0, reach=2):
    """Share of the footprint `ring` with no return of any kind (a roof counts) within `reach`
    cells. Where the scan is silent the ground is filled in from round it, so a file cut down to one
    corner of an area gives level roads at that corner's height without a word: build.py asks here
    first."""
    z = np.load(lidar_npz)
    pts, ring = z["pts"][:, :2], np.asarray(ring, float)[:, :2]
    (x0, y0), (x1, y1) = ring.min(0), ring.max(0)
    nx, ny = int((x1 - x0) / cell) + 1, int((y1 - y0) / cell) + 1
    col, row = np.floor((pts[:, 0] - x0) / cell), np.floor((y1 - pts[:, 1]) / cell)
    ok = (col >= -reach) & (col < nx + reach) & (row >= -reach) & (row < ny + reach)
    col, row = col[ok].astype(int) + 2 * reach, row[ok].astype(int) + 2 * reach
    near = np.zeros((ny + 4 * reach, nx + 4 * reach), bool)
    for dj in range(-reach, reach + 1):
        for di in range(-reach, reach + 1):
            near[row + dj, col + di] = True
    own = _cells([ring], x0, y1, nx, ny, cell)
    seen = near[2 * reach : -2 * reach, 2 * reach : -2 * reach]
    return float((own & ~seen).sum() / max(own.sum(), 1))


def _cells(rings, x0, y1, nx, ny, cell):
    """Grid cells (row 0 north) whose centres lie inside any of the closed outlines."""
    out = np.zeros((ny, nx), bool)
    cx, cy = x0 + (np.arange(nx) + 0.5) * cell, y1 - (np.arange(ny) + 0.5) * cell
    for ring in rings:
        r = np.asarray(ring, float)
        ci = np.nonzero((cx >= r[:, 0].min()) & (cx <= r[:, 0].max()))[0]
        cj = np.nonzero((cy >= r[:, 1].min()) & (cy <= r[:, 1].max()))[0]
        if not len(ci) or not len(cj):
            continue
        gx, gy = np.meshgrid(cx[ci], cy[cj])
        hit = _inside(r, gx.ravel(), gy.ravel()).reshape(gx.shape)
        out[np.ix_(cj, ci)] |= hit
    return out


def _masked_blur(a, mask, sigma):
    """Gaussian blur of `a` that uses the cells of `mask` only. NaN where no masked cell is near."""
    w = _blur(mask.astype(float), sigma)
    return np.where(w > 0.02, _blur(np.where(mask, a, 0.0), sigma) / np.maximum(w, 1e-9), np.nan)


def _masked_plane(a, mask, sigma, ridge=GRADE_RIDGE, level=GRADE_LEVEL, data=None, ref=None):
    """Graded paving: each masked cell takes the value at its centre of a plane fitted to the
    masked cells round it, weighted by distance (Gaussian, `sigma` cells, out to 2.5 sigma) and by
    height (Gaussian, `level` metres, against `ref`, the cell's own lightly smoothed ground; `a`
    if not given). Only cells of `data` (the masked cells with LiDAR ground returns of their own)
    give heights: under a stand's void the ground is a guess filled in from round it.

    - A plane, not a mean: where the masked cells lie on one side only (the end of a drive or a
      walk, a lot's edge, a strip that stops at the footprint) a mean is the height of a point
      inside the paving, up or down the slope; a plane is not. Inside a wide paved area the two
      are the same smoothing, which takes the LiDAR noise out of roads.
    - Weighted by height: paving on another level nearby (a lot below a bank, a walk on top of
      one) does not tilt the plane. A road's own cells up or down its slope keep most weight.
    - `ridge` (cells squared, times the weight) holds a slope the cells hardly show (across a
      strip one or two cells wide) toward level.
    A cell next to the mask carries on the slope of the two cells beside it (two rings), so the
    paving's edge reads between them; farther cells are NaN."""
    ny, nx = a.shape
    data = mask if data is None else mask & data
    ref = a if ref is None else ref
    za = np.where(data, a, np.nan)
    rr = int(np.ceil(2.5 * sigma))
    zp = np.pad(za, rr, constant_values=np.nan)
    acc = np.zeros((9, ny, nx))
    for dj in range(-rr, rr + 1):
        for di in range(-rr, rr + 1):
            d2 = di * di + dj * dj
            if d2 > rr * rr:
                continue
            zs = zp[rr + dj : rr + dj + ny, rr + di : rr + di + nx]
            dz = zs - ref
            w = np.exp(-0.5 * d2 / sigma**2) * np.exp(-0.5 * (dz / level) ** 2)
            w = np.where(np.isfinite(w), w, 0.0)
            dz = np.where(np.isfinite(dz), dz, 0.0)
            wz = w * dz
            for k, q in enumerate((w, w * di, w * dj, w * di * di, w * di * dj, w * dj * dj)):
                acc[k] += q
            acc[6] += wz
            acc[7] += wz * di
            acc[8] += wz * dj
    s0, su, sv, suu, suv, svv, sz, suz, svz = acc
    ok = mask & (s0 > 1e-6)
    mat = np.stack(
        [
            np.stack([s0, su, sv], -1),
            np.stack([su, suu + ridge * s0, suv], -1),
            np.stack([sv, suv, svv + ridge * s0], -1),
        ],
        -2,
    )[ok]
    rhs = np.stack([sz, suz, svz], -1)[ok]
    out = np.full(a.shape, np.nan)
    out[ok] = np.linalg.solve(mat, rhs[..., None])[..., 0, 0] + ref[ok]
    done = ok.copy()
    for _ in range(2):  # two rings of cells round the paving
        p = np.pad(np.where(done, out, np.nan), 2, constant_values=np.nan)
        near = [p[1:-3, 2:-2], p[3:-1, 2:-2], p[2:-2, 1:-3], p[2:-2, 3:-1]]  # N S W E
        far = [p[:-4, 2:-2], p[4:, 2:-2], p[2:-2, :-4], p[2:-2, 4:]]
        # the slope of the two cells next to it carried on one cell, else the next cell's value
        pairs = zip(near, far, strict=True)
        stack = np.stack([np.where(np.isfinite(f), 2 * c - f, c) for c, f in pairs])
        n = np.isfinite(stack).sum(0)
        ring = ~done & (n > 0)
        out[ring] = (np.nansum(stack, 0) / np.maximum(n, 1))[ring]
        done |= ring
    return out


def _sample(a, x, y, x0, y1, cell):
    """Bilinear sample of a grid whose row 0 is the north edge; cell centres carry the values."""
    fx = np.clip((x - x0) / cell - 0.5, 0, a.shape[1] - 1.001)
    fy = np.clip((y1 - y) / cell - 0.5, 0, a.shape[0] - 1.001)
    i, j = fx.astype(int), fy.astype(int)
    tx, ty = fx - i, fy - j
    top = a[j, i] * (1 - tx) + a[j, i + 1] * tx
    bottom = a[j + 1, i] * (1 - tx) + a[j + 1, i + 1] * tx
    return top * (1 - ty) + bottom * ty


def _steps(v, dz=RUN_DZ):
    """Whether the values v (along the edge, wrapping) step by more than `dz` from each sample to
    the next, and the means of the SIDE samples on either side differ by as much: another mesh
    begins there. A one-sample swing is noise, not a step."""
    v = np.asarray(v, float)
    after = np.mean([np.roll(v, -k) for k in range(1, SIDE + 1)], 0)  # i+1 .. i+SIDE
    before = np.mean([np.roll(v, k) for k in range(SIDE)], 0)  # i-SIDE+1 .. i
    return (np.abs(np.roll(v, -1) - v) > dz) & (np.abs(after - before) > dz)


def _windows(e, kind=None, run=EDGE_RUN, dz=RUN_DZ):
    """Symmetric windows along the run of samples e (in footprint order, wrapping at the ends):
    for each sample the indices of the k <= `run` samples each side, where the run goes on
    unbroken both ways (no step over RUN_STEP: the old ground had none there, or the edge is
    shared with another scripted area; no jump of the neighbour's height over `dz` from one
    sample to the next: another mesh begins; and no change of `kind`). A run's end sample has
    k = 0."""
    n = len(e)
    step = np.hypot(*(np.roll(e[:, :2], -1, 0) - e[:, :2]).T)  # i to i + 1
    joined = step <= RUN_STEP
    if dz is not None:
        joined &= np.abs(np.roll(e[:, 2], -1) - e[:, 2]) <= dz
    if kind is not None:
        joined &= np.roll(kind, -1) == kind
    out = []
    for i in range(n):
        k = 0
        while k < run and k < (n - 1) // 2 and joined[(i - k - 1) % n] and joined[(i + k) % n]:
            k += 1
        out.append(np.arange(i - k, i + k + 1) % n)
    return out


def _follows(e, off, tol=FOLLOW_TOL):
    """Whether the neighbour follows the LiDAR at each sample: over its window, its offset from
    the LiDAR varies no more than its height strays from a straight line (plus `tol`)."""
    out = np.ones(len(e), bool)
    for i, idx in enumerate(_windows(e)):
        if len(idx) < 3:
            continue
        t = np.arange(len(idx), dtype=float)
        z = e[idx, 2]
        line = np.polyval(np.polyfit(t, z, 1), t)
        out[i] = off[idx].std() <= (z - line).std() + tol
    return out


def _run_mean(e, v, kind):
    """Mean of v over each sample's symmetric window (`_windows`): a sample at the end of a run
    keeps its own value; offsets and heights (`kind`) are not averaged together. Offsets (kind
    True: the LiDAR's noise is in them) are averaged over EDGE_RUN, heights (a coarse ground,
    smooth already) over HEIGHT_RUN only, so a coarse ground's bend round a corner stays."""
    long, short = _windows(e, kind), _windows(e, kind, run=HEIGHT_RUN)
    return np.array([v[a if k else b].mean() for a, b, k in zip(long, short, kind, strict=True)])


def shore_level(samples):
    """Water level from the ground read along a shore traced on the ortho.

    Where the trace lies on the water the LiDAR ground is the water surface (or, where water gave
    no return, the fill from the lowest ground round it); where it drifts onto the bank it is
    higher, never lower except by noise. So a low percentile reads the waterline: the median would
    climb the bank wherever half the trace drifts landward, the minimum would take one stray low
    return. With one sample a metre, a shore of 30 m or more has three or more samples under it.
    """
    return float(np.percentile(np.asarray(samples, float), LEVEL_PCT))


def flood(z, tris, owner, levels):
    """Vertex heights with every vertex of a water triangle set to its water body's level.

    `levels` maps a surface index (as in `owner`) to its level. The shore vertices are shared with
    the ground round the water, so that ground comes down (or up) to the waterline in the same
    mesh: no crack and no wall.
    """
    out = np.array(z, float)
    for i, lv in levels.items():
        out[np.unique(tris[owner == i])] = lv
    return out


class Terrain:
    """Ground height for soft ground (`rough`) and for paving (`graded`), with lifts and the edge
    blend.

    edge       [x, y, z] along the footprint, in order: the neighbours' ground there
    (<area>/edge_heights.json)
    lifts      the plan's `lifts`
    footprint  closed outline of the build; the edge blend acts within BLEND of it
    paved      outlines of the paved surfaces (roads, lots, walks, turf): the cells that grade
    together
    roads      outlines of the paving that may ramp to a coarse neighbour where it crosses the edge
    (the plan's `"road": true`); without any, the road-cut rule does nothing
    """

    def __init__(
        self,
        lidar_npz,
        edge=None,
        lifts=(),
        footprint=None,
        paved=(),
        voids=(),
        cell=1.0,
        caps=(),
        roads=(),
        paving_edge=None,
        shared=(),
        claimed=(),
        grades=None,
        beside=(),
        exact=False,
    ):
        self.lifts, self.footprint, self.caps = list(lifts), footprint, list(caps)
        # the other scripted areas' outlines: no tuck on an edge shared with one (EDGE_TUCK)
        self.shared = [list(r) for r in shared]
        # outlines of the areas this one claims: the edge across one is a cut through a finished
        # mesh, so the ground there has a vertex at each sample, at the sample's own height
        # (with averaged offsets a road's crossfall was up to 8 cm off at the cut)
        self.claimed = [list(r) for r in claimed]
        # outlines of the neighbours with tiles of their own this area closes its gap to (gaps.py):
        # one ground runs on across the gap, so all of it, paving too, meets their heights there
        self.beside = [list(r) for r in beside]
        # the samples are the neighbours' heights at chosen places (every corner of a coarse far
        # ground on the edge), not a run to average: the ground has a vertex at each, at its height
        self.exact = exact
        self.grades = grades  # roads at heights of their own (grades.Grades)
        z = np.load(lidar_npz)
        self.x0, self.y0, self.x1, self.y1 = (float(v) for v in z["box"][:4])
        self.cell = cell
        pts = z["pts"]
        g = pts[pts[:, 3] == 2]
        # A solid grandstand is classed as ground in the point cloud: its seating deck would become
        # a
        # bank. Ground returns inside `voids` (the stands' outlines) are left out and the gap is
        # filled
        # from the ground around it.
        for ring in voids:
            g = g[~_inside(ring, g[:, 0], g[:, 1])]
        nx, ny = round((self.x1 - self.x0) / cell), round((self.y1 - self.y0) / cell)
        col = np.clip(((g[:, 0] - self.x0) / cell).astype(int), 0, nx - 1)
        row = np.clip(((self.y1 - g[:, 1]) / cell).astype(int), 0, ny - 1)
        s, n = np.zeros((ny, nx)), np.zeros((ny, nx))
        np.add.at(s, (row, col), g[:, 2])
        np.add.at(n, (row, col), 1)
        # cells with ground returns of their own, or next to one (under a roof or a stand there is
        # none: the filled ground there is a guess, and an edge sample is not read against it)
        p = np.pad(n > 0, 1)
        self.measured = np.zeros((ny, nx), bool)
        for dj in range(3):
            for di in range(3):
                self.measured |= p[dj : dj + ny, di : di + nx]
        base = _fill(np.where(n > 0, s / np.maximum(n, 1), np.nan))
        self.base = base  # unsmoothed 1 m ground: water levels are read from it
        self.rough = _blur(base, 1.0)
        self.graded = _blur(base, 2.5)
        self.paved = np.zeros((ny, nx), bool)  # the paved cells
        self.roads = list(roads)  # the plan's "road": true surfaces, the only ones that ramp
        self.road_cells = _cells(self.roads, self.x0, self.y1, nx, ny, cell)
        if paved:
            cx = self.x0 + (np.arange(nx) + 0.5) * cell
            cy = self.y1 - (np.arange(ny) + 0.5) * cell
            gx, gy = (v.ravel() for v in np.meshgrid(cx, cy))
            mask = np.zeros(nx * ny, bool)
            for ring in paved:
                r = np.asarray(ring)
                box = (
                    (gx >= r[:, 0].min())
                    & (gx <= r[:, 0].max())
                    & (gy >= r[:, 1].min())
                    & (gy <= r[:, 1].max())
                )
                idx = np.nonzero(box)[0]
                mask[idx[_inside(ring, gx[idx], gy[idx])]] = True
            mask = self.paved = mask.reshape(ny, nx)
            only = _masked_plane(base, mask, GRADE / cell, data=n > 0, ref=self.rough)
            # paving under a stand (a void: its ground is filled in from round the stand, and the
            # bowl hides it) keeps the plain mean over the paving round it, as before
            blind = np.zeros(nx * ny, bool)
            for ring in voids:
                blind |= _inside(ring, gx, gy)
            blind = mask & blind.reshape(ny, nx)
            only[blind] = _masked_blur(base, mask, GRADE / cell)[blind]
            self.graded = np.where(np.isfinite(only), only, self.graded)
        self.edge, self.relative, self.breaks = None, None, np.zeros((0, 2))
        self.break_pairs = []
        self.ramp, self.free, self.cut = np.zeros(0), np.zeros(0), np.zeros((0, 3))
        self.meets = np.zeros(0, bool)
        if edge:
            self.set_edge(edge)
        # paving held to older samples (seam.held_samples): a later neighbour took samples away
        # from this area's edge, but its reviewed paving keeps the heights they gave it
        self._paving = None
        if paving_edge:
            now = self._state()
            self.set_edge(paving_edge)
            self._paving = self._state()
            self._restore(now)

    _STATE = ("edge", "relative", "breaks", "break_pairs", "ramp", "free", "cut", "meets")

    def _state(self):
        return tuple(getattr(self, k) for k in self._STATE)

    def _restore(self, state):
        for k, v in zip(self._STATE, state, strict=True):
            setattr(self, k, v)

    def set_edge(self, edge):
        """Take the neighbours' ground along the footprint (`edge`: [x, y, z] samples in order)."""
        nx, ny, cell = self.paved.shape[1], self.paved.shape[0], self.cell
        footprint = self.footprint
        e = np.array(edge, float).reshape(-1, 3)
        # A sample is kept as the neighbour's offset from the LiDAR ground under it, so the
        # edge keeps the real relief along it (a bank up to a bridge end, a cross-slope) and a
        # sample a few metres away round a corner adds only its offset, not its height. Where
        # the LiDAR has no ground under a sample (a roof, a stand), its height is used as is.
        i = np.clip(((e[:, 0] - self.x0) / cell).astype(int), 0, nx - 1)
        j = np.clip(((self.y1 - e[:, 1]) / cell).astype(int), 0, ny - 1)
        ground = _sample(self.rough, e[:, 0], e[:, 1], self.x0, self.y1, cell)
        # A neighbour that does not follow the LiDAR (a coarse skirt over a bank) is met as a
        # height: there its offset swings along the run more than its height strays from a
        # straight line.
        rel = self.measured[j, i] & _follows(e, e[:, 2] - ground)
        v = np.where(rel, e[:, 2] - ground, e[:, 2])
        # where the neighbour steps (two meshes meet), both samples become vertices of the ground
        # mesh (ground.triangulate), so its step lies between them and not across a grid gap
        # (offsets or heights as met, within a run of one kind; the heights themselves where the
        # kind changes)
        # Only where the two samples lie within BREAK_CLOSE of each other (edge.py finds a step
        # to 5 cm): samples a metre apart do not say where between them the neighbour steps.
        gap = np.hypot(*(np.roll(e[:, :2], -1, 0) - e[:, :2]).T) <= BREAK_CLOSE
        same = np.roll(rel, -1) == rel
        at = np.nonzero(gap & np.where(same, _steps(v), _steps(e[:, 2])))[0]
        self.break_pairs = [(int(i), int((i + 1) % len(e))) for i in at]
        k = np.unique(np.r_[at, (at + 1) % len(e)]).astype(int)
        self.breaks = (
            _project(footprint, e[k, 0], e[k, 1]) if footprint is not None else e[k, :2].copy()
        )
        e[:, 2] = _run_mean(e, v, rel) if EDGE_RUN > 0 else v
        cut = np.full(len(e), self.exact)
        for ring in self.claimed:
            cut |= _inside(ring, e[:, 0], e[:, 1])
        self.meets = np.zeros(len(e), bool)
        for ring in self.beside:
            self.meets |= _edge_distance(ring, e[:, 0], e[:, 1]) < gaps.REACH
        cut |= self.meets
        self.cut = np.array(edge, float).reshape(-1, 3)[cut]
        if cut.any():
            e[cut, 2] = v[cut]
            self.cut[:, :2] = _project(footprint, self.cut[:, 0], self.cut[:, 1])
            self.breaks = np.r_[self.breaks, self.cut[:, :2]]
        self.edge, self.relative = e, rel
        self.ramp, self.free = np.full(len(e), BLEND), np.zeros(len(e))
        if footprint is not None and self.roads:
            runs = self._ramps(np.where(rel, ground + e[:, 2], e[:, 2]))
            # a road that runs on over a coarse ground meets each corner of that ground: with the
            # mean of the samples beside it Maclean Road stood up to 0.1 m over the far ground
            new = runs & ~cut & (np.abs(e[:, 2] - v) > ROAD_LIP)
            new = np.convolve(new, (1, 1, 1), "same").astype(bool) & runs & ~cut
            if new.any():
                e[new, 2] = v[new]
                at = _project(footprint, e[new, 0], e[new, 1])
                self.cut = np.r_[self.cut, np.c_[at, np.array(edge, float)[new, 2]]]
                self.breaks = np.r_[self.breaks, at]

    def break_points(self):
        """[x, y] of the edge samples either side of a step in the neighbour's ground, and of those
        on a claimed area's ground: ground.triangulate makes them vertices of the footprint."""
        return [] if self.edge is None else self.breaks.tolist()

    def break_lines(self):
        """For each step in the neighbour (`break_points`), a line from each of its two samples
        straight in (square to the pair, so along the inward normal on a straight edge), a point
        every LINE_STEP metres, as deep as the edge blend reaches there (BLEND, or the sample's
        longer ramp; at most LINE_MAX):
        ground.triangulate makes them constraints, so on either side of the step the mesh takes
        only that side's heights and no triangle spans the step inside the edge either. A point
        on a line is nearest to its own line's sample, so it takes that side's neighbour."""
        if self.edge is None or not self.break_pairs:
            return []
        out = []
        for i, j in self.break_pairs:
            depth = min(max(BLEND, float(self.ramp[i]), float(self.ramp[j])), LINE_MAX)
            t = np.linspace(0.0, depth, int(np.ceil(depth / LINE_STEP)) + 1)
            # one direction for both, square to the line between them (so each line keeps to the
            # side its own sample is nearest: heights come from the nearest sample), inward; at a
            # corner of the footprint (edge.py puts the pair on its two edges) the corner's bisector
            a, b = self.edge[i, :2], self.edge[j, :2]
            mx, my = (a + b) / 2
            n = _normals(self.footprint, np.array([mx]), np.array([my]))[0]  # outward
            d = b - a
            sq = np.array([-d[1], d[0]]) / (np.hypot(*d) or 1.0)
            n = sq if sq @ n > 0 else -sq  # outward, as n was: the line runs along -n, inward
            for k in (i, j):
                x, y = _project(self.footprint, self.edge[k, :1], self.edge[k, 1:2])[0]
                px, py = x - t * n[0], y - t * n[1]
                inside = _inside(self.footprint, px, py)
                inside[0] = True  # the sample itself, on the outline
                stop = int(np.argmin(inside)) if not inside.all() else len(t)
                keep = zip(px[:stop], py[:stop], strict=True)
                out.append([[float(a), float(b)] for a, b in keep])
        return out

    def _ramps(self, nbz):
        """Per edge sample: how far in the ground ramps to the neighbour (`ramp`, metres) and how
        much paving meets it (`free`, 0 to 1). Paving meets where the LiDAR shows no step across
        the edge (a road that runs on, met by a coarse ground): a step to the neighbour there is
        the neighbour's error. Where the LiDAR shows one (a wall, a bank) or does not reach past
        the edge, paving keeps its grade. Both only at a cut, where a road (`roads`) crosses the
        edge, and the soft ground beside it ramps with it; elsewhere soft ground bends over
        BLEND as before (a coarse skirt over a hill must not flatten the hill). Both are spread
        along the run (`_windows`), first widened, so neither changes in a jump from one sample
        to the next and a cut meets in full across its whole width. Returns the samples at a cut."""
        e = self.edge
        nrm = _normals(self.footprint, e[:, 0], e[:, 1])
        real = self.step_across(e[:, 0], e[:, 1], nrm)
        step = nbz - self.z(e[:, 0], e[:, 1], True)
        free = np.abs(np.nan_to_num(real, nan=np.inf)) < REAL_STEP  # the LiDAR runs on level
        # a cut: a road ("road": true) runs on in from the edge, read along the inward normal and
        # along lines up to CUT_SLANT off it (a walk that crosses the edge at a slant leaves the
        # normal within a metre or two but runs on along its own line)
        ny, nx = self.paved.shape
        depth = np.arange(1.0, CUT_DEPTH + 0.5)
        runs = np.zeros(len(e), bool)
        for ang in np.radians(np.linspace(-CUT_SLANT, CUT_SLANT, 5)):
            c, s_ = np.cos(ang), np.sin(ang)
            ix, iy = -(c * nrm[:, 0] - s_ * nrm[:, 1]), -(s_ * nrm[:, 0] + c * nrm[:, 1])
            hits = np.zeros((len(e), len(depth)), bool)
            for k, t in enumerate(depth):
                i = np.clip(((e[:, 0] + t * ix - self.x0) / self.cell).astype(int), 0, nx - 1)
                j = np.clip(((self.y1 - e[:, 1] - t * iy) / self.cell).astype(int), 0, ny - 1)
                hits[:, k] = self.road_cells[j, i]
            runs |= hits[:, 0] & (hits.mean(1) >= CUT_SHARE)
        cut = free & runs
        length = np.where(cut, np.clip(np.abs(step) / RAMP_GRADE, BLEND, RAMP_MAX), BLEND)
        wins = _windows(e, run=CUT_SPREAD, dz=None)
        widest = np.array([length[w].max() for w in wins])
        wider = np.array([cut[w].max() for w in wins], float)
        self.ramp = np.array([widest[w].mean() for w in wins])
        self.free = np.array([wider[w].mean() for w in wins])
        return cut

    def step_across(self, x, y, n):
        """The step the LiDAR shows across an edge at each point (n: outward unit normals): the
        soft ground ACROSS metres out, fitted with a line and read at the edge, less the same
        inside. NaN where the LiDAR does not reach (outside its box, or no returns near)."""
        t = np.linspace(*ACROSS, 5)
        sides = []
        for sign in (1.0, -1.0):
            px = x[:, None] + sign * t[None, :] * n[:, 0, None]
            py = y[:, None] + sign * t[None, :] * n[:, 1, None]
            ny, nx = self.measured.shape
            i = np.floor((px - self.x0) / self.cell).astype(int)
            j = np.floor((self.y1 - py) / self.cell).astype(int)
            box = (i >= 0) & (i < nx) & (j >= 0) & (j < ny)
            ok = box & self.measured[np.clip(j, 0, ny - 1), np.clip(i, 0, nx - 1)]
            z = _sample(self.rough, px.ravel(), py.ravel(), self.x0, self.y1, self.cell)
            z = np.where(ok, z.reshape(px.shape), np.nan)
            # least-squares line through the measured points, read at the edge (t = 0)
            w = ok.astype(float)
            sw, st, stt = w.sum(1), (w * t).sum(1), (w * t * t).sum(1)
            sz, stz = np.nansum(z, 1), np.nansum(z * t, 1)
            det = sw * stt - st * st
            at0 = (stt * sz - st * stz) / np.where(det > 1e-9, det, np.nan)
            sides.append(np.where(sw >= 3, at0, np.nan))
        return sides[0] - sides[1]

    def z(self, x, y, smooth=False):
        """Height before the edge blend: graded (`smooth`) or soft ground, plus the lifts."""
        x, y = np.asarray(x, float), np.asarray(y, float)
        a = self.graded if smooth else self.rough
        return _sample(a, x, y, self.x0, self.y1, self.cell) + self.lift(x, y)

    def surface(self, x, y, paved, capped=True, soft=None):
        """Finished height of points: `paved` (bool per point) picks graded ground; blended at the
        edge; held under the caps unless `capped` is False (the ground outside a bowl, which meets
        the bowl's outline at its own height). `soft` (default: not `paved`) is the ground that
        meets the neighbour EDGE_TUCK under it: not paving, graded or not.
        """
        x, y = np.asarray(x, float), np.asarray(y, float)
        z = np.where(paved, self.z(x, y, True), self.z(x, y, False))
        raw = z
        if self.footprint is not None and self.edge is not None:
            z = self._blend(x, y, z, paved, ~np.asarray(paved, bool) if soft is None else soft)
        if self.footprint is not None and self._paving is not None:
            now = self._state()
            self._restore(self._paving)
            try:
                held = self._blend(x, y, raw, paved)
            finally:
                self._restore(now)
            z = np.where(paved, held, z)
        if self.grades is not None:
            z = self.grades.apply(x, y, z, _edge_distance(self.footprint, x, y))
        if len(self.cut):
            for k in np.nonzero(_edge_distance(self.footprint, x, y) < ON_ROAD)[0]:
                d = np.hypot(self.cut[:, 0] - x[k], self.cut[:, 1] - y[k])
                i, j = np.argsort(d)[:2] if len(d) > 1 else (0, 0)
                if d[i] < 0.1 or d[i] + d[j] < RUN_STEP:  # at a sample, or between two
                    # both at the point itself (a corner of the footprint): equal shares
                    wi, wj = (d[j], d[i]) if d[i] + d[j] > 1e-9 else (1.0, 1.0)
                    z[k] = (self.cut[i, 2] * wi + self.cut[j, 2] * wj) / (wi + wj)
        return self.cap(x, y, z) if capped else z

    def check(self, x, y, z):
        """Stop the build at a ground height more than FAR_OFF from the measured ground: a fault of
        the build, which would stand in the model as a shaft or a spike."""
        off = np.abs(z - _sample(self.base, x, y, self.x0, self.y1, self.cell))
        for k in np.nonzero(~(off < FAR_OFF))[0][:1]:
            raise ValueError(f"ground at ({x[k]:.2f}, {y[k]:.2f}) has the height {z[k]:.2f} m")

    def under_caps(self, x, y):
        """Whether points (triangle centres) lie inside a cap's outline."""
        hit = np.zeros(len(x), bool)
        for c in self.caps:
            hit |= _inside(c["ring"], np.asarray(x, float), np.asarray(y, float))
        return hit

    def cap(self, x, y, z):
        """Heights held below the caps: inside a cap's ring, or on it (within CAP_EDGE: two
        sections' outlines that nearly meet leave ground vertices just off each), never above its
        top less CAP_GAP. Elsewhere nothing changes. A cap is {"ring", "top"}, `top` a function of
        x and y (stand.bowl_top): a seating bowl's rows and walkways."""
        z = np.array(z, float)
        for c in self.caps:
            m = _inside(c["ring"], x, y) | (_edge_distance(c["ring"], x, y) < CAP_EDGE)
            if m.any():
                z[m] = np.minimum(z[m], np.asarray(c["top"](x[m], y[m]), float) - CAP_GAP)
        return z

    def _blend(self, x, y, z, paved, soft=None):
        """The edge blend: soft ground bends to the neighbours' ground over BLEND, or over the
        nearest sample's `ramp` where that is longer. Paving bends where the two are nearly level
        already (within SEAM), and by the sample's `free` share where the LiDAR shows no step
        across the edge, on `roads` only: a road must not climb a bank that stands beside it,
        but a flagged road that runs on into a coarse neighbour meets it."""
        paved = np.broadcast_to(np.asarray(paved, bool), np.shape(x))
        d = _edge_distance(self.footprint, x, y)
        n = len(x)
        step, at_s, length, free = (np.full(n, v) for v in (np.nan, 0.0, BLEND, 0.0))
        idx = np.nonzero(d < max(BLEND, float(self.ramp.max(initial=BLEND))))[0]
        near = self._nearest(x[idx], y[idx], d[idx])
        k, s = idx[near >= 0], near[near >= 0]
        rel, ez = self.relative[s], self.edge[s, 2]
        here = _sample(self.rough, x[k], y[k], self.x0, self.y1, self.cell)
        step[k] = np.where(rel, here + ez, ez) - z[k]  # the neighbour less this ground, here
        # past BLEND a longer ramp carries the step at the sample (its neighbour less this ground
        # there, of the point's kind) and eases it out: deep in a ramp this ground keeps its own
        # shape and only the edge's step fades
        sx, sy = self.edge[s, 0], self.edge[s, 1]
        at_s[k] = np.where(rel, _sample(self.rough, sx, sy, self.x0, self.y1, self.cell) + ez, ez)
        at_s[k] -= np.where(paved[k], self.z(sx, sy, True), self.z(sx, sy, False))
        length[k], free[k] = self.ramp[s], self.free[s]

        def ease(u):
            u = np.clip(u, 0, 1)
            return u * u * (3 - 2 * u)

        wb, wl = ease(d / BLEND), ease(d / length)
        seam = np.abs(step) < SEAM
        # soft ground meets the neighbour EDGE_TUCK under it, so the far field covers its edge; not
        # on an edge shared with another scripted area (its mesh takes this one's vertices there)
        tuck = np.zeros(n)
        soft = np.zeros(n, bool) if soft is None else np.broadcast_to(np.asarray(soft, bool), (n,))
        tuck[k[soft[k]]] = EDGE_TUCK
        for ring in self.shared:
            near = tuck > 0
            if near.any():
                ds = _edge_distance(ring, x[near], y[near])
                tuck[near] *= np.clip(ds / EDGE_TUCK_FADE, 0.0, 1.0)
        dz = np.nan_to_num((step - tuck) * (1 - wb) + at_s * (wb - wl))
        ask = paved & (free > 0)  # paving ramps by the cut's share only on a road
        road = np.zeros(int(ask.sum()), bool)
        for ring in self.roads:  # a vertex on the road's own outline (at the cut) counts
            road |= _inside(ring, x[ask], y[ask]) | (_edge_distance(ring, x[ask], y[ask]) < ON_ROAD)
        free[np.nonzero(ask)[0][~road]] = 0.0
        free[k[self.meets[s]]] = 1.0
        return z + dz * np.where(paved, np.maximum(free, seam), 1.0)

    def blend(self, x, y, z):
        """Paving at heights of its own, `z`, met with the neighbours at the footprint edge."""
        if self.edge is None or not len(self.edge):
            return z
        ez = self.neighbour_z(x, y)
        u = np.clip(_edge_distance(self.footprint, x, y) / BLEND, 0, 1)
        step = np.where(np.abs(np.nan_to_num(ez - z)) < SEAM, np.nan_to_num(ez - z), 0.0)
        return z + step * (1 - u * u * (3 - 2 * u))

    def lift(self, x, y):
        """Height added by the plan's `lifts`: `dz` inside a ring, eased to zero over `feather`."""
        out = np.zeros(np.shape(x))
        for lf in self.lifts:
            d = np.where(_inside(lf["ring"], x, y), 0.0, _edge_distance(lf["ring"], x, y))
            t = np.clip(1 - d / lf.get("feather", 10.0), 0, 1)
            out += lf["dz"] * t * t * (3 - 2 * t)
        return out

    def neighbour_z(self, x, y):
        """Height of the neighbours' ground by the nearest edge sample, NaN where none is within
        REACH (an edge with no samples has no neighbour to meet): the soft ground here plus that
        sample's offset from the LiDAR, or the sample's own height where it lies over ground the
        LiDAR does not see. `_blend` eases it out over BLEND from the footprint edge.
        """
        if self.edge is None or not len(self.edge):
            return np.full(np.shape(x), np.nan)
        x, y = np.asarray(x, float), np.asarray(y, float)
        near = self._nearest(x, y)
        ok = near >= 0
        out = np.full(len(x), np.nan)
        s = near[ok]
        here = _sample(self.rough, x[ok], y[ok], self.x0, self.y1, self.cell)
        out[ok] = np.where(self.relative[s], here + self.edge[s, 2], self.edge[s, 2])
        return out

    @staticmethod
    def stands_over(up, z):
        """Whether the neighbour's ground (heights `up` at the two ends of an edge) stands over
        this area's edge (`z`) by more than the tuck, so that the edge needs a face up to it."""
        return bool(np.isfinite(up).all() and (np.asarray(up) - np.asarray(z)).max() > BANK)

    def _nearest(self, x, y, edge_d=None):
        """Index of the nearest edge sample within REACH of each point, -1 where there is none.
        With `edge_d` (each point's distance to the footprint) a sample with a longer `ramp`
        reaches that far, but no farther than REACH past the edge itself: a point by an edge
        with no samples (shared with another scripted area) takes none from along the edge."""
        out = np.empty(len(x), int)
        for k in range(0, len(x), 4096):  # in blocks, to bound the distance matrix
            d = (np.asarray(x)[k : k + 4096, None] - self.edge[None, :, 0]) ** 2 + (
                np.asarray(y)[k : k + 4096, None] - self.edge[None, :, 1]
            ) ** 2
            near = d.argmin(1)
            dist = np.sqrt(d[np.arange(len(near)), near])
            ok = dist <= REACH
            if edge_d is not None:
                reach = np.maximum(REACH, self.ramp[near])
                ok = (dist <= reach) & (dist <= np.asarray(edge_d)[k : k + 4096] + REACH)
            out[k : k + 4096] = np.where(ok, near, -1)
        return out

    def water_level(self, ring):
        """Level of a water body traced along its shore: `shore_level` of the unsmoothed ground
        read every metre along the outline."""
        pts = np.array([(p[0], p[1]) for p in geom.resample(list(ring), 1.0, True)])
        return shore_level(_sample(self.base, pts[:, 0], pts[:, 1], self.x0, self.y1, self.cell))

    def at(self, x, y):
        """Finished height of one point on paving (used to seat objects and curbs)."""
        return float(self.surface(np.array([x]), np.array([y]), np.array([True]))[0])
