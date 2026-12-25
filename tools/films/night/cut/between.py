"""A picture between two filmed ones, from their colour, their depth and the three cameras (all known exactly).

between(A, B, cam, w, h): A, B = (rgb float (h, w, 3), depth (h, w), camera); returns (rgb, depth) as seen from `cam`.
Each pixel of the new picture finds its depth by carrying the points of both pictures over, then takes its colour from A
where A saw that point, from B where only B did. Only still things: a train that moves must be filmed itself."""

import numpy as np
from look import Cam
from scipy.ndimage import gaussian_filter

F32 = np.float32


def points(depth, cam):
    d = cam.rays()
    return [F32(cam.p[i]) + d[i] * depth for i in range(3)]


def splat(P, cam, w, h):
    """The nearest depth at each pixel when the points P are seen from cam (inf: none)."""
    d = [P[i] - F32(cam.p[i]) for i in range(3)]
    z = sum(d[i] * F32(cam.f[i]) for i in range(3)).ravel()
    ok = z > 0.3
    x = w / 2 + cam.F * sum(d[i] * F32(cam.r[i]) for i in range(3)).ravel()[ok] / z[ok]
    y = h / 2 - cam.F * sum(d[i] * F32(cam.u[i]) for i in range(3)).ravel()[ok] / z[ok]
    z = z[ok]
    out = np.full(w * h, np.inf, F32)
    x0, y0 = np.floor(x - 0.5).astype(np.int32), np.floor(y - 0.5).astype(np.int32)
    for dy in (0, 1):
        for dx in (0, 1):
            i, j = x0 + dx, y0 + dy
            q = (i >= 0) & (i < w) & (j >= 0) & (j < h)
            np.minimum.at(out, j[q] * w + i[q], z[q])
    return out.reshape(h, w)


def cubic(a, x, y):
    """Catmull-Rom look-up: as sharp as the filmed pictures beside it, so that the film does not breathe."""
    h, w = a.shape[:2]
    x = np.clip(x, 0, w - 1)
    y = np.clip(y, 0, h - 1)
    x0 = np.floor(x).astype(np.int32)
    y0 = np.floor(y).astype(np.int32)
    u, v = (x - x0).astype(F32), (y - y0).astype(F32)
    f = a.reshape(-1, a.shape[2])
    out = 0
    k = lambda t: (
        0.5 * (-t + 2 * t * t - t**3),
        0.5 * (2 - 5 * t * t + 3 * t**3),
        0.5 * (t + 4 * t * t - 3 * t**3),
        0.5 * (t**3 - t * t),
    )
    kx, ky = k(u), k(v)
    for j in range(4):
        r = np.clip(y0 + j - 1, 0, h - 1) * w
        for i in range(4):
            out = out + f[r + np.clip(x0 + i - 1, 0, w - 1)] * (kx[i] * ky[j])[..., None]
    return out


def sample(rgb, depth, cam, P, tol=0.04):
    x, y = cam.project(P)
    h, w = depth.shape
    z = sum((P[i] - F32(cam.p[i])) * F32(cam.f[i]) for i in range(3))
    inside = (x >= 0) & (x <= w - 1) & (y >= 0) & (y <= h - 1) & (z > 0.3)
    xi, yi = (
        np.clip(np.rint(x), 0, w - 1).astype(np.int32),
        np.clip(np.rint(y), 0, h - 1).astype(np.int32),
    )
    there = depth[yi, xi]
    best = np.full((h, w), np.inf, F32)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            best = np.minimum(
                best, np.abs(depth[np.clip(yi + dy, 0, h - 1), np.clip(xi + dx, 0, w - 1)] / z - 1)
            )
    return cubic(rgb, x, y), inside & (best < tol), there / np.maximum(z, 0.3)


def between(A, B, cam, w, h):
    c = Cam(cam, w, h)
    a, b = Cam(A[2], w, h), Cam(B[2], w, h)
    zs = [splat(points(q[1], k), c, w, h) for q, k in ((A, a), (B, b))]
    z = np.minimum(*zs)
    hole = ~np.isfinite(z)  # what neither saw: the farther of its neighbours
    if hole.any():
        far = np.where(hole, 0, z)
        for _ in range(12):
            if not hole.any():
                break
            n = np.maximum.reduce(
                [np.roll(far, 1, 0), np.roll(far, -1, 0), np.roll(far, 1, 1), np.roll(far, -1, 1)]
            )
            far = np.where(hole, n, far)
            hole = far <= 0
        z = np.where(far > 0, far, 60000.0)
    P = points(z.astype(F32), c)
    ca, oa, ra = sample(A[0], A[1], a, P)
    cb, ob, rb = sample(B[0], B[1], b, P)
    out = np.where((oa | ~ob)[..., None], ca, cb)
    out = out + 0.32 * (
        out - gaussian_filter(out, (0.8, 0.8, 0))
    )  # what the look-up softens, or the film breathes twelve times a second
    z = z * np.where(
        oa, ra, np.where(ob, rb, 1)
    )  # the depth that belongs to the colour taken: sky shows through a lattice in both
    return np.clip(out, 0, 1), z.astype(F32)
