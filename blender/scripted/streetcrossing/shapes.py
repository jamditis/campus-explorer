"""Distance shapes for sculpting the Street Crossing figures. numpy only: no Blender needed.

A shape takes coordinate arrays x, y, z (anything numpy broadcasts together) and gives the distance
to its surface in metres, negative inside. Away from the surface the value is approximate; near it,
where joins, folds and the mesh read it, it is close to the true distance.
"""

from functools import cache

import numpy as np

EPS = 1e-9
PIECES = 6000  # points times pieces of a path worked out at once
SKEW = ((0.36, 0.48, -0.8), (-0.8, 0.6, 0), (0.48, 0.64, 0.6))  # no bumps in rows and columns


def join(a, b, k):
    """Union of two shapes; `k` is the width of the soft seam between them."""
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k / 4


def both(a, b, k):
    """The part two shapes share, its edges rounded over `k`."""
    return -join(-a, -b, k)


def curve(at, rows, q):
    """Smooth curve through `rows` (one row of values per position in `at`), read at `q`.

    A monotone cubic: it never swings past the rows, so a waist stays as wide as it was measured.
    Before the first and after the last position the end row holds.
    """
    at, rows, q = (np.asarray(a, float) for a in (at, rows, q))
    if len(at) == 1:
        return [np.full(q.shape, v) for v in rows[0]]
    h = np.diff(at)[:, None]
    m = np.diff(rows, axis=0) / h
    slope = np.vstack([m[:1], m[-1:]]) if len(at) == 2 else None
    if slope is None:
        w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
        same = m[:-1] * m[1:] > 0
        p, n = np.where(same, m[:-1], 1), np.where(same, m[1:], 1)
        slope = np.vstack([m[:1], np.where(same, (w1 + w2) / (w1 / p + w2 / n), 0), m[-1:]])
    i = np.clip(np.searchsorted(at, q, side="right") - 1, 0, len(at) - 2)
    t = np.clip((q - at[i]) / h[i, 0], 0, 1)
    a, b, c, d = 1 - t * t * (3 - 2 * t), t * (1 - t) ** 2, t * t * (3 - 2 * t), t * t * (t - 1)
    return [
        a * rows[i, j] + c * rows[i + 1, j] + (b * slope[i, j] + d * slope[i + 1, j]) * h[i, 0]
        for j in range(rows.shape[1])
    ]


def turned(x, y, angle):
    """Plan coordinates in axes turned `angle` degrees anticlockwise."""
    c, s = np.cos(np.radians(angle)), np.sin(np.radians(angle))
    return x * c + y * s, y * c - x * s


def axes(turn=0.0, tilt=0.0, roll=0.0):
    """Rows: the local x, y and z axes of a frame turned about z, then nodded about its own x
    (positive lifts the front), then rolled about its own y (positive lowers the right)."""
    a, b, c = np.radians([turn, tilt, roll])
    z = np.array([[np.cos(a), np.sin(a), 0], [-np.sin(a), np.cos(a), 0], [0, 0, 1]])
    x = np.array([[1, 0, 0], [0, np.cos(b), np.sin(b)], [0, -np.sin(b), np.cos(b)]])
    y = np.array([[np.cos(c), 0, -np.sin(c)], [0, 1, 0], [np.sin(c), 0, np.cos(c)]])
    return y @ x @ z


def local(x, y, z, at, frame):
    """Coordinates of the points in a frame (`axes`) set at `at`."""
    u, v, w = x - at[0], y - at[1], z - at[2]
    return [a[0] * u + a[1] * v + a[2] * w for a in frame]


def ball(x, y, z, at, radii, frame=None):
    """Ellipsoid of three half-axes."""
    p = (x - at[0], y - at[1], z - at[2]) if frame is None else local(x, y, z, at, frame)
    q = [a / r for a, r in zip(p, radii, strict=True)]
    near = np.sqrt(q[0] ** 2 + q[1] ** 2 + q[2] ** 2)
    slope = np.sqrt(sum((a / r) ** 2 for a, r in zip(q, radii, strict=True)))
    return near * (near - 1) / (slope + EPS) - (near < 1e-6) * min(radii)


def box(x, y, z, at, half, frame=None, soft=0.01):
    """Box of three half-sizes with rounded edges."""
    p = (x - at[0], y - at[1], z - at[2]) if frame is None else local(x, y, z, at, frame)
    soft = min(soft, *half)
    q = [np.abs(a) - (h - soft) for a, h in zip(p, half, strict=True)]
    out = np.sqrt(sum(np.maximum(a, 0) ** 2 for a in q))
    return out + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - soft


def loft(x, y, z, rows, square=2.0, soft=0.008, hem=None):
    """A solid from level sections: rows of (z, x, y, half-width, front, back, turn).

    A section is an oval about (x, y) reaching `half-width` to both sides, `front` forward and
    `back` backward, turned by `turn` degrees; `square` above 2 fills its corners. The two ends are
    flat with edges rounded over `soft`.
    `hem` = (rise per metre of x, rise per metre of y, ragged by, bump size): a slanting, uneven
    lower end.
    """
    rows = np.asarray(rows, float)
    cx, cy, w, f, b, a = curve(rows[:, 0], rows[:, 1:], z)
    u, v = turned(x - cx, y - cy, a)
    deep = np.where(v > 0, f, b)
    u, v = np.abs(u) / w, np.abs(v) / deep
    near = (u**square + v**square) ** (1 / square)
    slope = np.sqrt((u ** (square - 1) / w) ** 2 + (v ** (square - 1) / deep) ** 2)
    side = (near - 1) * (near ** (square - 1) + 1e-6) / (slope + 1e-6 / np.minimum(w, deep))
    low = rows[0, 0]
    if hem is not None:
        low = low + hem[0] * x + hem[1] * y + hem[2] * lumps(x, y, 0.0, hem[3], 7)
    return both(side, np.maximum(low - z, z - rows[-1, 0]), soft)


def path(points, steps=6):
    """A polyline with a radius (x, y, z, r) as a smooth curve of short straight pieces."""
    p = np.asarray(points, float)
    return p if len(p) < 3 else _smooth(p.tobytes(), len(p), steps)


@cache
def _smooth(data, count, steps):
    p = np.frombuffer(data).reshape(count, -1)
    at = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p[:, :3], axis=0), axis=1))])
    q = np.concatenate(
        [np.linspace(a, b, steps, endpoint=False) for a, b in zip(at, at[1:], strict=False)]
    )
    return np.stack(curve(at, p, np.append(q, at[-1])), 1)


def tube(x, y, z, points, flat=None, steps=6):
    """Round limb along a smooth path of points (x, y, z, radius) with round ends.

    `flat` = (ux, uy, uz, ratio): the cross-section is squeezed to `ratio` along that direction.
    """
    p = path(points, steps)
    if flat is not None:
        u, more = np.asarray(flat[:3], float), 1 / flat[3] - 1
        u = u / np.linalg.norm(u)
        s = (x * u[0] + y * u[1] + z * u[2]) * more
        x, y, z = x + s * u[0], y + s * u[1], z + s * u[2]
        p = p.copy()
        p[:, :3] += np.outer(p[:, :3] @ u * more, u)
    x, y, z = (np.asarray(a)[None] for a in (x, y, z))
    many = max(1, PIECES // np.broadcast(x, y, z).size)  # pieces of the path in one go
    ends = np.moveaxis(p, 0, -1).reshape(4, -1, *[1] * (x.ndim - 1))
    out = np.inf
    for i in range(0, len(p) - 1, many):
        a, b = ends[:, i : i + many], ends[:, i + 1 : i + 1 + many]
        a = a[:, : b.shape[1]]
        d = b[:3] - a[:3]
        long = np.maximum(np.sqrt((d * d).sum(axis=0)), EPS)
        grow = np.clip((b[3] - a[3]) / long, -0.9, 0.9)
        u, v, w = x - a[0], y - a[1], z - a[2]
        t = (u * d[0] + v * d[1] + w * d[2]) / long
        # where a limb thickens the nearest ball lies further along: a true cone, without rings
        aside = np.sqrt(np.maximum(u * u + v * v + w * w - t * t, 0))
        t = np.clip((t + aside * grow / np.sqrt(1 - grow * grow)) / long, 0, 1)
        near = np.sqrt((u - t * d[0]) ** 2 + (v - t * d[1]) ** 2 + (w - t * d[2]) ** 2)
        out = np.minimum(out, (near - (a[3] + t * (b[3] - a[3]))).min(axis=0))
    return out


def lap(x, y, z, points, side, wide, drop=0.01, ends=0.0):
    """Height (0 to 1) of the edge of one layer of cloth over another along a path of points.

    Full at the path, sinking away over `wide` on the side the vector `side` points to, and
    dropping at once, over `drop`, on the other. It rises from nothing over the first `ends` of
    its length and runs out over the last.
    """
    p = path(np.c_[points, np.zeros(len(points))], steps=3)[:, :3]
    side = np.asarray(side, float) / np.linalg.norm(side)
    way = np.diff(p, axis=0)
    way = way / np.maximum(np.linalg.norm(way, axis=1), EPS)[:, None]
    # square to the path, turning steadily from piece to piece: where two meet they agree
    up = side - way * (way * side).sum(axis=1)[:, None]
    up = np.vstack([up[:1], up[:-1] + up[1:], up[-1:]])
    up = up / np.maximum(np.linalg.norm(up, axis=1), EPS)[:, None]
    long = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    best, over, along = np.full(np.shape(x), np.inf), np.zeros(np.shape(x)), np.zeros(np.shape(x))
    place = np.zeros(np.shape(x))
    for a, b, e, f, m, n in zip(p, p[1:], up, up[1:], long, long[1:], strict=False):
        d = b - a
        u, v, w = x - a[0], y - a[1], z - a[2]
        t = np.clip((u * d[0] + v * d[1] + w * d[2]) / max(d @ d, EPS), 0, 1)
        u, v, w = u - t * d[0], v - t * d[1], w - t * d[2]
        away = u * u + v * v + w * w
        across = sum(c * (g + t * (h - g)) for c, g, h in zip((u, v, w), e, f, strict=True))
        near = away < best
        best = np.where(near, away, best)
        over = np.where(near, across, over)
        along = np.where(near, away - across**2, along)
        place = np.where(near, m + t * (n - m), place)
    high = np.clip(1 - over / wide, 0, 1) ** 1.5
    low = np.clip(1 + over / drop, 0, 1)
    fade = np.clip(1 - along / (0.6 * wide) ** 2, 0, 1)
    if ends:
        t = np.clip(np.minimum(place, long[-1] - place) / ends, 0, 1)
        fade = fade * t * t * (3 - 2 * t)
    return np.where(over > 0, high, low * low * (3 - 2 * low)) * fade


def lumps(x, y, z, size, seed):
    """Smooth noise from -1 to 1 with bumps of about `size` (one length, or one for each axis)."""
    n = 16
    values = np.random.default_rng(seed).uniform(-1, 1, (n, n, n))
    x, y, z = (
        np.asarray(a, float) / s for a, s in zip((x, y, z), np.broadcast_to(size, 3), strict=True)
    )
    cell, part = [], []
    for a, b, c in SKEW:
        q = a * x + b * y + c * z + 100.5
        i = np.floor(q).astype(int)
        t = q - i
        cell.append((i % n, (i + 1) % n))
        part.append(t * t * (3 - 2 * t))
    out = 0.0
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1):
                weight = 1.0
                for t, e in zip(part, (i, j, k), strict=True):
                    weight = weight * (t if e else 1 - t)
                out = out + weight * values[cell[0][i], cell[1][j], cell[2][k]]
    return out
