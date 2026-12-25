#!/usr/bin/env python3
"""The look of "night": wet road, headlights, halation, rain on the windscreen, wiper, grade.

One frame in, one frame out, every frame a pure function of its number (nothing remembers the frame before):

    from look import finish
    out = finish(rgb, depth, cam, cam_next, shot, frame)      # all uint8 / float arrays, see finish()
    python3 look.py NAME [--frame N] [--set key=value ...]    # stills/NAME.png + .d.png + .json -> graded/NAME.jpg

What it is given: the viewer's picture and the depth of every pixel (tool/nightcam.mjs), and where the camera stood.
From these it knows the place in the world of every pixel. So the puddles lie still on the road while the car drives
over them, the mirror pictures in them are the lamps and windows that are really in the picture, and the headlights
light what stands before the car.
Everything the look adds (water on the road that mirrors, drops, wiper, headlights, halation) is invented for the
film; no building, lamp, window or star is added or moved.
"""

import argparse
import json
from pathlib import Path

import cuts
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, gaussian_filter1d

HERE = Path(__file__).resolve().parent
FPS, BEAT, BAR = 24, 16, 64
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
F32 = np.float32

# The look of a shot: LOOKS['rain'] with the shot's own changes (shots.json `look`).
LOOKS = {
    "rain": dict(
        gain=0.62,
        black=0.0010,
        teal=1.0,
        amber=1.0,
        sat=1.05,
        contrast=1.10,
        wet=1.0,
        puddle=0.45,
        beam=0.0,
        halo=1.0,
        bloom=1.0,
        haze=1.0,
        vignette=0.45,
        grain=1.0,
        glass=0.0,
        wiper=False,
        defocus=0.0,
        shutter=0.5,
        sodium=0.5,
        mirror=1.0,
        sky=(0.0055, 0.0120, 0.0160),
        cloud=None,
    ),
    "clear": dict(
        gain=0.62,
        black=0.0006,
        teal=0.55,
        amber=0.8,
        sat=0.82,
        contrast=1.08,
        wet=0.0,
        puddle=0.0,
        beam=0.0,
        halo=0.7,
        bloom=0.8,
        haze=0.0,
        vignette=0.35,
        grain=0.8,
        glass=0.0,
        wiper=False,
        defocus=0.0,
        shutter=0.5,
        sodium=0.0,
        mirror=1.0,
        sky=None,
        cloud=None,
    ),
}


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def rnd(*k):
    return np.random.default_rng([abs(int(v)) for v in k])


def blur(a, sy, sx):
    """Gaussian on an (h, w, 3) or (h, w) picture; done small when the blur is wide."""
    k = max(1, int(min(sy, sx) // 2.5))
    k = min(k, 8)
    if k == 1:
        s = (sy, sx, 0) if a.ndim == 3 else (sy, sx)
        return gaussian_filter(a, s, truncate=2.5)
    h, w = a.shape[:2]
    H, W = h // k * k, w // k * k
    q = a[:H, :W].reshape(H // k, k, W // k, k, -1).mean((1, 3))
    q = gaussian_filter(q, (sy / k, sx / k, 0), truncate=2.5)
    return resize(q if a.ndim == 3 else q[..., 0], w, h)


def resize(a, w, h):
    if a.ndim == 2:
        return np.asarray(Image.fromarray(a.astype(F32)).resize((w, h), Image.BILINEAR))
    return np.stack(
        [
            np.asarray(Image.fromarray(a[..., c].astype(F32)).resize((w, h), Image.BILINEAR))
            for c in range(a.shape[2])
        ],
        -1,
    )


def take(a, y, x):
    """Bilinear look-up in an (h, w, 3) picture; outside it the edge goes on."""
    h, w = a.shape[:2]
    x = np.clip(x, 0, w - 1.001)
    y = np.clip(y, 0, h - 1.001)
    x0 = x.astype(np.int32)
    y0 = y.astype(np.int32)
    fx = (x - x0)[..., None].astype(F32)
    fy = (y - y0)[..., None].astype(F32)
    f = a.reshape(-1, a.shape[2])
    i = y0 * w + x0
    return (f[i] * (1 - fx) + f[i + 1] * fx) * (1 - fy) + (
        f[i + w] * (1 - fx) + f[i + w + 1] * fx
    ) * fy


# ---- noise that lies on the ground: one tile, looked up by the place in the world ----
_noise = {}


def tile(seed, n=512, sig=(3, 9, 30)):
    if seed not in _noise:
        r = rnd(seed)
        t = sum(
            w * (lambda g: g / g.std())(gaussian_filter(r.normal(size=(n, n)), s, mode="wrap"))
            for s, w in zip(sig, (0.3, 0.6, 1.0), strict=False)
        )
        _noise[seed] = (t / t.std()).astype(F32)
    return _noise[seed]


def on_ground(seed, X, Y, metres):
    t = tile(seed)
    n = t.shape[0]
    return t[(Y / metres * n).astype(np.int64) % n, (X / metres * n).astype(np.int64) % n]


class Cam:
    """pos, look: world [east, north, up]; fov: vertical degrees."""

    def __init__(s, c, w, h):
        s.w, s.h = w, h
        s.p = np.array(c["pos"], float)
        f = np.array(c["look"], float) - s.p
        s.f = f / np.linalg.norm(f)
        r = np.cross(s.f, [0, 0, 1.0])
        s.r = r / np.linalg.norm(r)
        s.u = np.cross(s.r, s.f)
        s.F = h / 2 / np.tan(np.radians(c["fov"]) / 2)
        s.yh = h / 2 + s.F * np.tan(np.arcsin(s.f[2]))  # the row of the level horizon

    def rays(s):
        x = (np.arange(s.w, dtype=F32) + 0.5 - s.w / 2) / s.F
        y = (s.h / 2 - np.arange(s.h, dtype=F32) - 0.5) / s.F
        x, y = np.meshgrid(x, y)
        return [(s.f[i] + s.r[i] * x + s.u[i] * y).astype(F32) for i in range(3)]

    def project(s, P):
        d = [P[i] - F32(s.p[i]) for i in range(3)]
        z = sum(d[i] * F32(s.f[i]) for i in range(3))
        z = np.maximum(z, 0.3)
        return s.w / 2 + s.F * sum(
            d[i] * F32(s.r[i]) for i in range(3)
        ) / z - 0.5, s.h / 2 - s.F * sum(d[i] * F32(s.u[i]) for i in range(3)) / z - 0.5


def read_depth(path_or_im, w, h):
    a = np.asarray(
        Image.open(path_or_im) if isinstance(path_or_im, (str, Path)) else path_or_im
    ).astype(F32)
    d = np.exp2((a[..., 0] * 256 + a[..., 1]) / 65535 * 18 - 2)
    return d if d.shape == (h, w) else np.asarray(Image.fromarray(d).resize((w, h), Image.NEAREST))


# ---- the tower's head in the cloud ----
def in_cloud(lin, P, depth, cloud, tone, flash=0.0):
    """cloud: (its base in metres of height, metres in which it thickens, strength of the red in it). What stands higher fades; its red lamps light the cloud round them."""
    base, thick, red = cloud
    h, w = depth.shape
    k = h / cuts.REF
    lamp = (
        lin
        * (smooth(1.8, 3.0, lin[..., 0] / (lin[..., 1] + 0.02)) * smooth(0.10, 0.4, lin[..., 0]))[
            ..., None
        ]
    )
    hid = np.where(depth < 15000, 1 - np.exp(-np.maximum(P[2] - base, 0) / thick), 0)
    rough = (
        resize(tile(21, 256, (6, 14, 40))[: max(8, 256 * h // w), : max(8, 256 * w // h)], w, h)
        * 0.35
    )  # the cloud's own unevenness
    if flash:  # lightning a long way off: the cloud lights up from inside and the mast stands black before it
        yy, xx = np.mgrid[0:h, 0:w].astype(F32)
        g = np.exp(-(((xx / w - 0.62) / 0.42) ** 2 + ((yy / h - 0.42) / 0.75) ** 2)) * np.clip(
            cuts.ROUGH[0] + cuts.ROUGH[1] * rough, cuts.ROUGH[2], cuts.ROUGH[3]
        )
        tone_f = np.array([0.50, 0.66, 0.80], F32)
        lin = (
            lin
            + (flash * 0.62 * g * np.where(depth > 15000, 1.0, 0.25 * hid))[..., None] * tone_f
            + (flash * 0.02)
        )
    lin = (
        lin * (1 - 0.94 * hid)[..., None]
        + np.array(tone, F32) * (0.9 * hid)[..., None]
        + 0.25 * lamp
    )
    near, mid, far = (
        blur(lamp, 7 * k, 7 * k),
        blur(lamp, 34 * k, 34 * k),
        blur(lamp, 120 * k, 120 * k),
    )
    return lin + red * (
        1.2 * near
        + 2.6 * mid * np.clip(1 + rough, 0.3, 2)[..., None]
        + 9.0 * far * np.clip(1 + 1.4 * rough, 0.2, 2.4)[..., None]
    )


# ---- the wet road ----
def world(cam, depth):
    d = cam.rays()
    return d, [F32(cam.p[i]) + d[i] * depth for i in range(3)]


def level(P, depth):
    """How level the surface is, 0 to 1 (from the depth alone)."""
    dx = [np.gradient(p, axis=1) for p in P]
    dy = [np.gradient(p, axis=0) for p in P]
    n = [
        dx[1] * dy[2] - dx[2] * dy[1],
        dx[2] * dy[0] - dx[0] * dy[2],
        dx[0] * dy[1] - dx[1] * dy[0],
    ]
    m = np.sqrt(sum(v * v for v in n)) + 1e-12
    return np.abs(n[2]) / m


def wet_road(lin, cam, depth, d, P, L):
    h, w = depth.shape
    y0 = max(0, int(cam.yh) - 4)
    if y0 >= h - 4:
        return lin
    s = np.s_[y0:h]
    q = [p[s] for p in P]
    dp = depth[s]
    lev = level(q, dp)
    mask = smooth(0.90, 0.985, lev) * smooth(420, 160, dp) * (q[2] < cam.p[2] - 0.2)
    c = lin[s]
    green = smooth(1.02, 1.45, c[..., 1] / (0.5 * (c[..., 0] + c[..., 2]) + 1e-4))
    mask = mask * (1 - 0.92 * green)
    mask = np.asarray(gaussian_filter(mask.astype(F32), (1.2 * h / cuts.REF, 1.2 * h / cuts.REF)))
    # what is mirrored: the picture itself, its lights as bright as lights are, drawn out up and down as wet asphalt does
    q_ = half(lin)
    y = q_ @ LUMA
    calm = (
        np.minimum(1, 0.42 / np.maximum(y, 1e-4)) ** 0.75
    )  # lit walls come back softly, only the lamps themselves at full strength
    lights = (
        q_
        * (
            calm * (1 - smooth(0.80, 0.97, y))
            + 16
            * smooth(0.80, 0.97, y) ** 2
            * smooth(0.5, 0.25, blur(y, 13 * h / cuts.REF, 13 * h / cuts.REF))
        )[..., None]
    )
    warm = (
        np.clip(4 * (q_[..., :1] - q_[..., 2:3]) / np.maximum(y[..., None], 1e-3), 0, 1)
        * L["sodium"]
    )
    lights = (
        lights * (1 + warm * (np.array([1.30, 0.86, 0.36], F32) - 1)) * L["mirror"]
    )  # a warm lamp lies warm on the road; the grade would turn so dark a tone blue
    k = h / cuts.REF
    sm = lights
    fine = gaussian_filter(sm, (3.0 * k, 0.8 * k, 0), truncate=2.5)
    q4 = half(sm)
    H, W = sm.shape[:2]
    wide = resize(gaussian_filter(q4[::2], (16 * k, 0.7 * k, 0), truncate=2.5), W, H)
    long = resize(gaussian_filter(q4[::4], (19 * k, 1.3 * k, 0), truncate=2.5), W, H)
    yy, xx = np.mgrid[y0:h, 0:w].astype(F32)
    e = np.maximum(cam.p[2] - q[2], 0.1)  # the eye over this piece of road
    n1 = on_ground(1, q[0], q[1], 9.0)
    n2 = on_ground(2, q[0], q[1], 1.3)
    pool = smooth(1.1 - 1.6 * L["puddle"], 1.5 - 1.6 * L["puddle"], n1 + 0.12 * n2)
    near = smooth(90, 12, dp)
    up = 2 * cam.yh - yy
    yo = up
    for _ in range(2):
        D = depth[np.clip(yo, 0, h - 1).astype(np.int32), np.clip(xx, 0, w - 1).astype(np.int32)]
        yo = up + 2 * e * cam.F / np.maximum(D, dp)
    yo = np.minimum(yo, cam.yh + 2 * e * cam.F / np.maximum(dp, 1))
    jx = n2 * near * (1.0 + 5.0 * (1 - pool)) * k
    jy = n2 * near * 14 * (1 - pool) * k
    a = take(fine, (yo + jy * 0.2) / 2, (xx + jx * 0.4) / 2)
    b = take(wide, (yo + jy) / 2, (xx + jx) / 2)
    c2 = take(long, (yo + jy) / 2, (xx + jx * 1.5) / 2)
    mir = a * (pool * 0.85)[..., None] + (b * 0.62 + c2 * 0.55) * (1 - 0.6 * pool)[..., None]
    dz = np.abs(d[2][s]) / np.sqrt(d[0][s] ** 2 + d[1][s] ** 2 + d[2][s] ** 2)
    fres = 0.05 + 0.95 * (1 - dz) ** 5
    m = (mask * L["wet"])[..., None]
    c = c * (1 - 0.74 * m) + mir * m * (0.10 + 0.72 * fres)[..., None]
    out = lin.copy()
    out[s] = c
    return out


def headlights(lin, cam, depth, d, P, k):
    """Two dipped headlights 0.6 m under the eye. The picture has no light on what the lamps do not reach, but it has its colour: that is made brighter."""
    out = lin
    n = np.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2)
    fz = np.maximum(depth, 1.0)
    r = fz * n
    side = sum(d[i] * F32(cam.r[i]) for i in range(3))
    H = np.array([cam.f[0], cam.f[1], 0])
    H /= np.linalg.norm(H)
    hz = (P[2] - F32(cam.p[2] - 0.6)) / fz  # tangent over the lamps' own level
    cut = smooth(0.022, -0.012, hz - 0.03 * np.clip(side, 0, 0.6)) + 0.05 * smooth(0.25, 0.0, hz)
    lobe = np.exp(-(((side - 0.05) / 0.24) ** 2)) + 0.42 * np.exp(-(((side + 0.02) / 0.55) ** 2))
    e = cut * lobe * (1 / (1 + (r / 15) ** 1.7)) * smooth(1.5, 5, r)
    base = np.minimum(lin, 0.055) + 0.0012
    return out + base * (e * 9.0 * k)[..., None] * np.array([1.0, 0.87, 0.66], F32)


def motion(lin, cam, nxt, P, shutter):
    """The way each pixel goes while the shutter is open, from the camera's own move."""
    x1, y1 = nxt.project(P)
    h, w = lin.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(F32)
    vx, vy = (x1 - xx) * shutter, (y1 - yy) * shutter
    far = np.sqrt(vx * vx + vy * vy)
    cap = 0.05 * h if cuts.TALL else 0.06 * w
    q = np.minimum(1, cap / np.maximum(far, 1e-3))
    vx, vy = vx * q, vy * q
    if np.percentile(far, 90) < 0.6:
        return lin
    vx = blur(vx.astype(F32), 3, 3)
    vy = blur(vy.astype(F32), 3, 3)
    acc = np.zeros_like(lin)
    n = 12
    dither = rnd(5).random((h, w)).astype(F32) - 0.5
    f = lin.reshape(-1, 3)
    for i in range(n):
        t = (i + 0.5 + dither) / n - 0.5
        ix = np.clip(xx + vx * t + 0.5, 0, w - 1).astype(np.int32)
        iy = np.clip(yy + vy * t + 0.5, 0, h - 1).astype(np.int32)
        acc += f[iy * w + ix]
    return acc / n


def disc(lin, r):
    """Out of focus: every light becomes a round disc (r pixels), a little brighter at its rim."""
    k = max(1, int(r // 7))
    h, w = lin.shape[:2]
    H, W = h // k * k, w // k * k
    y = lin @ LUMA
    src = lin * (1 + 60 * smooth(0.35, 0.95, y) ** 2)[..., None]
    a = src[:H, :W].reshape(H // k, k, W // k, k, 3).mean((1, 3))
    R = r / k
    n = int(np.ceil(R)) + 1
    yy, xx = np.mgrid[-n : n + 1, -n : n + 1]
    q = np.hypot(xx, yy)
    ker = np.clip(R + 0.5 - q, 0, 1) * (0.75 + 0.5 * smooth(0.6 * R, R, q))
    ker /= ker.sum()
    ph, pw = a.shape[0] + 2 * n, a.shape[1] + 2 * n
    fk = np.fft.rfft2(ker, (ph, pw))
    out = np.stack(
        [
            np.fft.irfft2(np.fft.rfft2(np.pad(a[..., c], n, mode="edge"), (ph, pw)) * fk, (ph, pw))[
                2 * n : 2 * n + a.shape[0], 2 * n : 2 * n + a.shape[1]
            ]
            for c in range(3)
        ],
        -1,
    )
    return resize(out.astype(F32), w, h)


# ---- the windscreen ----
WIPER = cuts.WIPER


def wiper_angle(f, up=12, wait=4, down=14):
    """Where the blade is, `f` frames into a bar: up on the first beat, back on the second, then it rests. None: out of sight."""
    a, b = WIPER["rest"], WIPER["end"]
    ease = lambda t: 0.5 - 0.5 * np.cos(np.pi * min(1, max(0, t)))
    if f < 0 or f >= up + wait + down:
        return None
    if f < up:
        return a + (b - a) * ease(f / up)
    if f < up + wait:
        return b
    return b + (a - b) * ease((f - up - wait) / down)


def polar(w, h):
    k = h
    px, py = WIPER["pivot"][0] * w, WIPER["pivot"][1] * h
    yy, xx = np.mgrid[0:h, 0:w].astype(F32)
    return np.degrees(np.arctan2(xx - px, py - yy)), np.hypot(xx - px, yy - py) / k


def swept(wipes, ang, f):
    """Frames since the blade last passed each angle (large: never). `wipes`: the first frame of each wipe."""
    since = np.full_like(ang, 1e4)
    a, b = WIPER["rest"], WIPER["end"]
    for w0 in wipes:
        for t0, n, p, q in ((w0, 12, a, b), (w0 + 16, 14, b, a)):
            u = (ang - p) / (q - p)
            hit = (u > 0) & (u < 1)
            t = t0 + n * np.arccos(1 - 2 * np.clip(u, 0, 1)) / np.pi
            s = f - t
            since = np.where(hit & (s >= 0), np.minimum(since, s), since)
    return since


_stamp = {}


def stamp(r, tall=1.0):
    """The slopes of one drop: a flat dome. Returns (gx, gy, cover)."""
    key = (int(r * 2), round(tall, 1))
    if key not in _stamp:
        R = max(1.0, key[0] / 2)
        n = int(np.ceil(R * tall)) + 1
        m = int(np.ceil(R)) + 1
        yy, xx = np.mgrid[-n : n + 1, -m : m + 1].astype(F32)
        u, v = xx / R, yy / (R * tall)
        q = np.hypot(u, v)
        c = np.clip((1 - q) * R * 0.9 + 0.35, 0, 1)
        s = np.minimum(q, 1) ** 1.6 / np.maximum(q, 1e-3)
        _stamp[key] = (u * s, v * s, c)
    return _stamp[key]


LAST_DROPS = (
    (0.315, 0.36, 27, 928),
    (0.655, 0.27, 21, 944),
)  # two more fall after the rain, on the two drops of the score: x, y, size, frame


def drops(w, h, f, wipes, amount, seed=11, dry=None):
    """The drops on the glass at frame f: slopes and cover. A drop's place and moment come from its number; the blade takes it."""
    gx = np.zeros((h, w), F32)
    gy = np.zeros((h, w), F32)
    cov = np.zeros((h, w), F32)
    k = h / cuts.REF
    r = rnd(seed)
    n = int(cuts.DROPS * amount)
    X = r.random(n) * w
    Y = r.random(n) * h
    R = (1.6 + 1.6 * r.random(n) ** 2 + 9 * r.random(n) ** 9) * k
    T = r.random(n) * 150
    life = 150
    big = r.random(n) < 0.055
    R[big] = (6 + 9 * r.random(big.sum()) ** 1.5) * k
    ang, rad = polar(w, h)
    near = rad < WIPER["reach"]
    a = np.degrees(np.arctan2(X - WIPER["pivot"][0] * w, WIPER["pivot"][1] * h - Y))
    q = np.hypot(X - WIPER["pivot"][0] * w, Y - WIPER["pivot"][1] * h) / h
    since = swept(wipes, a.astype(F32), f)
    since[q > WIPER["reach"]] = 1e4
    age = (f - T) % life  # it lands, sits and is replaced by another
    show = age < since
    if dry is not None:
        show &= f - age <= dry  # the rain has stopped: nothing new lands
    slide = big & (r.random(n) < 0.75)
    for i in np.flatnonzero(show):
        y, x, rr = Y[i], X[i], R[i] * min(1.0, 0.55 + age[i] / 5)
        if slide[i] and age[i] > 40:
            t = age[i] - 40
            run = (0.05 * t**1.7 + 5 * np.sin(t * 0.3)) * k
            y += max(0, run)
            x += 3 * k * np.sin(y * 0.05 / k)
            for j in range(1, 7):
                put(
                    gx,
                    gy,
                    cov,
                    x + 1.5 * k * np.sin(j * 2.1 + i),
                    y - (j * 9 + (i * 7 % 5)) * k,
                    max(1.2, rr * (0.42 - 0.045 * j)),
                    1.5,
                )
            put(gx, gy, cov, x, y, rr, 1.35)
        else:
            put(gx, gy, cov, x, y, rr, 1.0 + 0.25 * (i % 3) * (rr > 4))
    if dry is not None:
        for x, y, r0, t0 in LAST_DROPS:
            if f >= t0:
                g = min(1.0, 0.6 + (f - t0) / 4)
                put(
                    gx,
                    gy,
                    cov,
                    x * w,
                    y * h + 0.02 * max(0, f - t0 - 6) ** 1.6 * k,
                    r0 * g * k,
                    1.2,
                )
                for j in range(7):
                    u = j * 0.9 + x * 9
                    put(
                        gx,
                        gy,
                        cov,
                        x * w + r0 * (1.7 + 0.5 * (j % 3)) * g * k * np.cos(u),
                        y * h + r0 * (1.5 + 0.4 * (j % 2)) * g * k * np.sin(u),
                        (1.6 + 0.7 * (j % 3)) * k,
                        1.0,
                    )
    # fresh water dragged along by the blade: thin lines round the pivot that dry within half a second
    s = swept(wipes, ang, f)
    film = np.where(near, np.exp(-s / 5.0) * (s < 40), 0).astype(F32)
    return gx, gy, cov, film, ang, rad


def put(gx, gy, cov, x, y, r, tall):
    a, b, c = stamp(r, tall)
    H, W = cov.shape
    n, m = c.shape
    x0, y0 = int(x) - m // 2, int(y) - n // 2
    i0, j0, i1, j1 = max(0, -y0), max(0, -x0), min(n, H - y0), min(m, W - x0)
    if i0 >= i1 or j0 >= j1:
        return
    s, t = np.s_[y0 + i0 : y0 + i1, x0 + j0 : x0 + j1], np.s_[i0:i1, j0:j1]
    k = c[t]
    old = 1 - k
    gx[s] = gx[s] * old + a[t] * k
    gy[s] = gy[s] * old + b[t] * k
    cov[s] = np.maximum(cov[s], k)


def glass(lin, f, wipes, amount, sharp=0.0, other=None, seed=11, dry=None):
    """The scene through wet glass. `sharp`: 1 when the lens is on the glass itself (the opening). `other`: what the blade
    brings in: this picture stands behind it, `lin` before it (a cut made by the wiper on its way up)."""
    h, w = lin.shape[:2]
    k = h / cuts.REF
    ss = (
        2 if h < 700 else 1
    )  # small pictures: the drops are drawn twice as large and taken down, or a drop of three pixels crackles
    gx, gy, cov, film, ang, rad = drops(w * ss, h * ss, f, wipes, amount, seed, dry)
    if ss > 1:
        (ang, rad), film = polar(w, h), half(film)
    at = None
    for w0 in wipes:
        v = wiper_angle(f - w0)
        at = v if v is not None else at
    if other is not None and at is not None:
        passed = smooth(-0.3, 0.3, ang - at)[..., None]
        lin = lin * (1 - passed) + other * passed
    soft = blur(lin, 2.2 * k, 2.2 * k)
    yy, xx = np.mgrid[0:h, 0:w].astype(F32)
    lens = (
        soft if sharp > 0.5 else blur(lin, 6 * k, 6 * k)
    )  # what a drop shows, soft enough for a drop of a few pixels: rows of small windows would crackle in it
    if sharp < 0.5:
        s = 1.5 * k * ss
        gx, gy, cov = (gaussian_filter(v, s) for v in (gx, gy, cov))
    # a drop is a small lens: it shows the wide scene upside down
    on = np.flatnonzero(cov > 0.01)
    gX, gY, xi, yi = (
        gx.ravel()[on],
        gy.ravel()[on],
        ((on % (w * ss) + 0.5) / ss - 0.5).astype(F32),
        ((on // (w * ss) + 0.5) / ss - 0.5).astype(F32),
    )
    side, up = cuts.lens(w, h)
    v = take(
        lens,
        h * 0.5 + (yi - h * 0.5) * 0.45 - gY * up,
        w * 0.5 + (xi - w * 0.5) * 0.55 - gX * side,
    )
    rim = np.clip(gX * gX + gY * gY, 0, 1)
    v = np.minimum(v * 0.75, 0.30 + 0.16 * v) * (1.25 - 0.95 * rim**2)[..., None]
    # the film of water the blade leaves
    n = tile(7)[(rad * 700).astype(np.int64) % 512, (ang * 0.6 + f * 0).astype(np.int64) % 512]
    a = np.radians(ang)
    push = film * n * 10 * k
    out = lin.copy()
    i = np.flatnonzero(film > 0.02)
    if len(i):
        fi, pi, ai, ni = (v.ravel()[i] for v in (film, push, a, n))
        smear = (
            take(soft, yy.ravel()[i] + pi * np.cos(ai), xx.ravel()[i] + pi * np.sin(ai))
            * (1 + 0.10 * fi * ni)[:, None]
        )
        m = np.clip(fi * 1.3, 0, 1)[:, None]
        q = out.reshape(-1, 3)
        q[i] = q[i] * (1 - m) + smear * m
    c = cov.ravel()[on][:, None]
    if ss > 1:
        V = np.zeros((h * ss * w * ss, 3), F32)
        V[on] = v * c
        out = out * (1 - half(cov))[..., None] + half(V.reshape(h * ss, w * ss, 3))
    else:
        q = out.reshape(-1, 3)
        q[on] = q[on] * (1 - c) + v * c
        out = q.reshape(h, w, 3)
    if at is not None:
        # the blade: close to the eye, so dark and soft; before it a lip of water that catches the light
        a = np.radians(at)
        dist = (ang - at) * np.pi / 180 * rad * h
        inside = smooth(WIPER["reach"] + 0.01, WIPER["reach"] - 0.02, rad)
        blade = smooth(15 * k, 5 * k, np.abs(dist)) * inside
        lip = np.exp(-(((np.abs(dist) - 17 * k) / (5 * k)) ** 2)) * inside
        out = out + (lip * 0.55)[..., None] * blur(lin, 14 * k, 14 * k) + (lip * 0.004)[..., None]
        out = out * (1 - 0.965 * blade)[..., None]
    return out


# ---- light in film, and the colours ----
def halation(lin, L):
    """Lights spill: a close white bloom, and the red ring of film without its dark backing layer (tungsten film shot at night)."""
    h, w = lin.shape[:2]
    k = h / cuts.REF
    src = lin
    while L["defocus"] > 6 and k > 0.75:
        # the lens on the wet glass: a light in a drop is smaller than a pixel of the approved cut
        # (960 wide), and must not burn a red ring of its own in a larger one
        src, k = half(src), k / 2
    q = half(src)
    y = q @ LUMA
    small = smooth(
        0.55, 0.22, blur(y, 15 * k, 15 * k)
    )  # lamps and windows glow; a wall in light does not
    q = (
        q
        * (smooth(0.45, 0.95, y) * (0.10 + 0.9 * small) * (1 + 2.0 * small * smooth(0.7, 1.0, y)))[
            ..., None
        ]
    )
    a = gaussian_filter(q, (1.1 * k, 1.1 * k, 0), truncate=2.5)
    q2 = half(q)
    b = gaussian_filter(q2, (3.75 * k, 3.75 * k, 0), truncate=2.5)
    q8 = half(half(q2))
    c = gaussian_filter(q8, (3.6 * k, 3.6 * k, 0), truncate=2.5)
    red = gaussian_filter(q2 @ LUMA, (1.9 * k, 1.9 * k), truncate=2.5)[..., None] * np.array(
        [0.62, 0.105, 0.02], F32
    )
    g = (
        resize(b * 0.34 * L["bloom"] + red * L["halo"], a.shape[1], a.shape[0])
        + resize(c * 0.42 * L["bloom"], a.shape[1], a.shape[0])
        + a * 0.20 * L["bloom"]
    )
    return lin + resize(g, w, h)


def half(a):
    h, w = a.shape[0] // 2 * 2, a.shape[1] // 2 * 2
    a = a[:h, :w]
    return (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) * F32(0.25)


def grade(lin, L, frame, flash=0.0):
    h, w = lin.shape[:2]
    v = np.maximum(lin * 2 ** L["gain"] - L["black"], 0)
    y = (v @ LUMA)[..., None]
    lights = smooth(0.05, 0.42, y)
    dark = 1 - smooth(0.0, 0.16, y)
    c = v / np.maximum(y, 1e-5)
    warm = np.clip((c[..., :1] - c[..., 2:3]) * 0.9, 0, 1.4)  # how warm this pixel is already
    red = smooth(1.5, 2.6, c[..., :1]) * smooth(
        0.9, 0.5, c[..., 1:2]
    )  # tail lamps and tower lamps keep their red
    teal = np.array([0.52, 1.02, 1.42], F32)
    sodium = np.array([1.42, 0.90, 0.36], F32)
    t = L["teal"] * (0.30 + 0.62 * dark) * (1 - 0.75 * np.clip(warm, 0, 1)) * (1 - red)
    c = c * (1 + t * (teal - 1))
    a = L["amber"] * np.clip(0.25 + warm, 0, 1) * (0.25 + 0.75 * lights) * (1 - red)
    c = c * (1 + a * 0.80 * (sodium - 1))
    c = c / np.maximum((c @ LUMA)[..., None], 1e-5)
    c = np.maximum(1 + (c - 1) * L["sat"], 0)
    v = c * y
    # a film curve: a soft toe that still leaves shapes in the dark, a long shoulder
    A, B, C, D, E = 2.51, 0.03, 2.43, 0.59, 0.14
    v = np.clip(v * (A * v + B) / (v * (C * v + D) + E), 0, 1) if False else 1 - np.exp(-v * 1.25)
    s = np.power(np.clip(v, 0, 1), 1 / 2.2)
    s = 0.40 + (s - 0.40) * L["contrast"]
    s = np.clip(s, 0, 1)
    if L.get(
        "sodium"
    ):  # what is burnt out keeps the colour of a sodium lamp instead of going white
        m = (
            L["sodium"]
            * smooth(0.62, 0.97, s.mean(-1, keepdims=True))
            * np.clip(warm * 3.0, 0, 1)
            * (1 - red)
        )
        s = s * (1 + m * (np.array([1.0, 0.80, 0.46], F32) - 1))
    s = 0.012 + 0.988 * s + (1 - s) ** 6 * np.array([-0.004, 0.006, 0.014], F32)
    yy, xx = np.mgrid[0:h, 0:w].astype(F32)
    r2 = ((xx / w - 0.5) * 2) ** 2 * 0.62 + ((yy / h - 0.5) * 2) ** 2 * 0.38
    s = s * (1 - L["vignette"] * r2**1.5)[..., None]
    if flash:
        s = s + flash * (1 - s) * np.array([0.10, 0.13, 0.16], F32)
    g = rnd(frame, 3).normal(0, 1, (h // 2 + 1, w // 2 + 1)).astype(F32)
    g = resize(g, w + 2, h + 2)[:h, :w] + 0.6 * rnd(frame, 4).normal(0, 1, (h, w)).astype(F32)
    return np.clip(
        s
        + (g * 0.0125 * L["grain"] * (0.35 + 0.65 * np.sqrt(np.clip(s.mean(-1), 0, 1))))[..., None],
        0,
        1,
    )


def finish(rgb, depth, cam, nxt=None, look=None, frame=0, wipes=(), other=None, flash=0.0):
    """rgb: (h, w, 3) uint8 or 0..1; depth: metres (h, w) or None; cam, nxt: {pos, look, fov} now and one frame on;
    look: a dict over LOOKS[look['base']]; wipes: first frames of the wiper's moves; other: linear picture brought in by the blade. Returns 0..1."""
    L = {"base": "rain", **LOOKS[(look or {}).get("base", "rain")], **(look or {})}
    lin = scene(rgb, depth, cam, nxt, L)
    if L["defocus"] > 0.5:
        lin = disc(lin, L["defocus"] * lin.shape[0] / cuts.REF)
    if L["glass"] > 0 or wipes:
        lin = glass(
            lin,
            frame,
            wipes,
            L["glass"],
            sharp=float(L["defocus"] > 6),
            other=other,
            seed=int(L.get("seed", 11)),
            dry=L.get("dry"),
        )
    return grade(halation(lin, L), L, frame, flash)


def scene(rgb, depth, cam, nxt, L):
    """The picture in linear light with road, headlights and motion, before the glass."""
    a = np.asarray(rgb).astype(F32)
    a = a / 255 if a.max() > 1.5 else a
    lin = np.power(a, 2.2)
    h, w = lin.shape[:2]
    if depth is None:
        return lin
    c = Cam(cam, w, h)
    d, P = world(c, depth)
    far = depth > 15000
    if (
        L["base"] == "clear"
    ):  # the viewer's own stars, a little nearer to how the eye sees them; only over the skyline (its roofs end below 0.021 rad)
        y = lin @ LUMA
        at = h / (cuts.REF / 2)  # 1 in the small wide cut
        up = y - np.maximum(
            gaussian_filter(y[::2, ::2], 5 * at).repeat(2, 0).repeat(2, 1)[:h, :w],
            gaussian_filter1d(y, 9 * at, axis=1),
        )  # brighter than round it and than its own row: the haze low down is no star
        rise = (P[2] - cam["pos"][2]) / depth
        q = half((~far).astype(F32))
        open_ = 1 - np.clip(resize(blur(q, 9 * at, 9 * at), w, h) * 30, 0, 1)  # not round the mast
        star = (
            np.minimum(20.0 * y, 0.42)
            * far
            * open_
            * smooth(0.022, 0.027, rise)
            * smooth(0.0005, 0.0022, up)
        )
        lin = lin + star[..., None] * np.array([0.80, 1.0, 1.30], F32)
        # the bright ones shine as they do for the eye and through a lens: a glow by their own brightness, in their own colour
        s = (
            np.clip(up - 0.004, 0, 1)[..., None]
            * (far * open_ * smooth(0.022, 0.027, rise))[..., None]
            * lin
            / np.maximum((lin @ LUMA)[..., None], 1e-4)
        )
        k = h / cuts.REF
        lin = lin + L.get("stars", 1.0) * (
            1.5 * blur(s, 1.6 * k, 1.6 * k) + 1.3 * blur(s, 5.0 * k, 5.0 * k)
        )
    if L["sky"] is not None:
        y = (lin @ LUMA)[..., None]
        k = smooth(600, 6000, depth)[..., None] * 0.85 * smooth(0.10, 0.04, y)
        lin = lin * (1 - k) + np.array(L["sky"], F32) * (0.6 + 6 * y) * k
    if L["cloud"]:
        lin = in_cloud(
            lin, P, depth, L["cloud"], L["sky"] or (0.01, 0.02, 0.026), L.get("flash", 0.0)
        )
    if L["beam"]:
        lin = headlights(lin, c, depth, d, P, L["beam"])
    if L["wet"]:
        lin = wet_road(lin, c, depth, d, P, L)
    if nxt is not None and L["shutter"]:
        lin = motion(lin, c, Cam(nxt, w, h), P, L["shutter"])
    return lin


def animate(shot, f, L):
    """What changes in a shot's look from frame to frame."""
    n = f - shot["first"]
    if shot["name"] == "glass":
        L["defocus"] = cuts.DEFOCUS[0] - cuts.DEFOCUS[1] * float(
            smooth(88, 127, n)
        )  # the focus goes through the glass to the road
    if shot.get("flash"):
        t = (f - shot["flash"]["frame"]) / FPS
        p = lambda a, k, d: 0.0 if t < a else k * float(np.exp(-(t - a) / d))
        L["flash"] = (
            min(1.0, max(p(0, 1, 0.07), p(0.17, 0.8, 0.16), p(0.42, 0.35, 0.2))) if t < 1.6 else 0.0
        )
    if shot["name"] == "diner":
        L["wet"] = 1.15
        L["puddle"] = 0.62
        L["dry"] = 896
    if shot.get("beacon") and L.get(
        "cloud"
    ):  # the red in the cloud comes from the flashing lamps: it beats with them
        n = (f - 768) % 48
        b = 1.0 if n < 8 else float(np.exp(-(n - 8) / 7)) if n < 44 else (n - 43) / 5
        c = L["cloud"]
        L["cloud"] = [c[0], c[1], c[2] * (0.35 + 1.45 * b)]
    return L


def fades(out, shot, f):
    if "fade_in" in shot:
        a, b = shot["fade_in"]
        out = out * float(smooth(a, b, f)) ** 1.6
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--frame", type=int, default=30)
    ap.add_argument("--set", nargs="*", default=[])
    ap.add_argument("--speed", type=float, default=0.0)
    ap.add_argument("--wipes", type=int, nargs="*", default=[])
    ap.add_argument("--out")
    ap.add_argument("--size", type=int, nargs=2)
    o = ap.parse_args()
    import time

    im = Image.open(HERE / f"stills/{o.name}.png").convert("RGB")
    q = json.loads((HERE / f"stills/{o.name}.json").read_text())
    if o.size:
        im = im.resize(o.size, Image.LANCZOS)
    w, h = im.size
    dp = HERE / f"stills/{o.name}.d.png"
    depth = read_depth(dp, w, h) if dp.exists() else None
    L = {}
    for kv in o.set:
        k, v = kv.split("=", 1)
        L[k] = v if v[:1].isalpha() and v not in ("true", "false") else json.loads(v)
    nxt = None
    if o.speed:
        p, l = np.array(q["pos"]), np.array(q["look"])
        f = (l - p) / np.linalg.norm(l - p) * o.speed / FPS
        nxt = {**q, "pos": (p + f).tolist(), "look": (l + f).tolist()}
    t = time.process_time()
    out = finish(im, depth, q, nxt, L, o.frame, o.wipes)
    t = time.process_time() - t
    (HERE / "graded").mkdir(exist_ok=True)
    p = HERE / f"graded/{o.out or o.name}.jpg"
    Image.fromarray((out * 255 + 0.5).astype(np.uint8)).save(p, quality=93)
    print(p, f"{t:.2f} s")
