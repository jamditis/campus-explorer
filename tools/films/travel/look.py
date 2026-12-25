"""The travel film's look: a frame of the model (or a painted card) as an old small-format print would show it.
look(rgb float 0..1 of 1440 x 1080, frame number, shot settings) -> rgb float. All noise is a function of the frame number.
The projector shows 18 pictures a second: picture(f) names the source frame for film frame f, so grain, weave and movement hold together."""

import functools

import cv2
import numpy as np
from gouache import TALL, H, Layer, W, over, rgb, smooth, text

picture = lambda f: int(f * 3 // 4)  # 18 pictures a second in 24 frames: 1 2 3 3
source_frame = lambda f: picture(f) * 4 / 3  # the time, in film frames, that picture shows
BASE = dict(
    exposure=1.0,
    contrast=1.0,
    sat=1.0,
    warm=0.0,
    fade=1.0,
    weave=1.0,
    grain=1.0,
    dust=1.0,
    soft=1.0,
    green=1.0,
    punch=1.0,
    pivot=0.7,
    sky=0.0,
    sky_to=0.5,
    sky_colour="#4f9aa6",
)
Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
U, V = (X - W / 2) / (W / 2), (Y - H / 2) / (H / 2)
R2 = U * U + V * V
_corner = smooth(np.sqrt(U**2 * 0.92 + V**2 * 0.92), 0.74, 1.38)[..., None]
_vig = (1 - 0.20 * R2**1.25 * 0.62)[..., None]


def _gate():
    """The projector's gate: a round-cornered hole whose edge is a little out of focus and not quite straight."""
    r, mx, my = (64.0, 14, 17) if TALL else (58.0, 15, 13)
    q = (
        np.maximum(np.abs(X - W / 2) - (W / 2 - mx - r), 0),
        np.maximum(np.abs(Y - H / 2) - (H / 2 - my - r), 0),
    )
    d = np.hypot(*q) - r
    n = cv2.resize(
        np.random.default_rng(3).standard_normal((48, 27) if TALL else (28, 36)).astype(np.float32),
        (W, H),
        interpolation=cv2.INTER_CUBIC,
    )
    return smooth(-(d + 0.55 * n), -2.2, 2.6)[..., None]


_g = None


@functools.lru_cache(8)
def _grains(k):
    r = np.random.default_rng(900 + k)
    a = r.standard_normal((H + 128, W + 128, 3)).astype(np.float32)
    a = 0.72 * a.mean(2, keepdims=True) * 1.73 + 0.42 * a
    a = cv2.GaussianBlur(a, (0, 0), 0.85) + 0.55 * cv2.GaussianBlur(a, (0, 0), 1.9)
    return a / a.std()


def fbm(t, seed):
    """Smooth wander of one number in time (seconds)."""
    r = np.random.default_rng(seed)
    p = r.uniform(0, 6.28, 5)
    return float(
        sum(
            np.sin(t * w + q) * a
            for w, q, a in zip(
                (1.1, 2.7, 5.3, 9.1, 17.0), p, (0.9, 0.6, 0.45, 0.3, 0.18), strict=False
            )
        )
    )


_T = np.linspace(0, 1, 1024)


def _curves(s):
    """One curve a channel: a gentle S, shadows that never reach black (they fade to warm brown), highlights to cream."""
    k = 1.0 * s["contrast"]
    o = []
    # shadow floor and highlight ceiling, red, green, blue; mid bend above 1 darkens
    for lo, hi, g in ((0.088, 0.985, 0.945), (0.066, 0.955, 1.0), (0.078, 0.895, 1.035)):
        x = np.clip(_T * s["exposure"], 0, 1.6)
        x = np.where(x > 0.72, 0.72 + 0.28 * (1 - np.exp(-(x - 0.72) / 0.30)), x)
        x = np.clip(x, 0, 1) ** g
        x = x + 0.30 * k * x * (1 - x) * (2 * x - 1) * 1.6
        lo2 = lo * s["fade"]
        o.append(lo2 + (hi - lo2) * x)
    return np.stack(o, 1).astype(np.float32)


def between(a, b, t):
    """Settings on the way from a to b."""
    return {k: (a[k] + (b[k] - a[k]) * t if isinstance(a[k], (int, float)) else a[k]) for k in a}


def grade(im, s):
    im = np.clip(im, 0, 1)
    if s[
        "sky"
    ]:  # the old filter that is darker at the top: only the bright part of the picture takes it
        k = (
            s["sky"]
            * smooth(im.mean(2), 0.3, 0.7)
            * np.clip(1 - (Y / H) / s["sky_to"], 0, 1) ** 0.75
        )
        im = im * (1 - k[..., None] * (1 - rgb(s["sky_colour"])))
    if s["punch"] != 1:
        im = np.clip(s["pivot"] + (im - s["pivot"]) * s["punch"], 0, 1)
    Yl = im @ np.array([0.30, 0.59, 0.11], np.float32)
    Yl = Yl[..., None]
    # dyes: reds to brick, greens to olive, blues to a thin turquoise
    M = np.array([[1.02, 0.06, -0.06], [0.03, 0.93, 0.02], [-0.02, 0.10, 0.86]], np.float32)
    g = s["green"]
    M[0] += [0, 0.05 * g, -0.02 * g]
    M[2] += [0, -0.05 * g, 0.02 * g]
    v = cv2.transform(im, M)
    isred = smooth(im[..., 0] - np.maximum(im[..., 1], im[..., 2]), 0.06, 0.4)[..., None]
    sat = s["sat"] * (0.95 + 0.25 * isred)
    v = Yl + (v - Yl) * sat
    c = _curves(s)
    q = np.clip(v, 0, 1) * 1023
    i = q.astype(np.int32)
    v = np.stack([c[i[..., k], k] for k in range(3)], 2)
    w = 0.018 + 0.03 * s["warm"]
    return v * np.array([1 + w, 1.0, 1 - 1.3 * w], np.float32)


def dust(im, p, amount, clear=()):
    """Specks, a hair, a scratch, from the picture's number p. `clear`: boxes (x0, y0, x1, y1) that stay free of them, for words."""
    on = lambda x, y, m: any(a - m < x < c + m and b - m < y < d + m for a, b, c, d in clear)
    r = np.random.default_rng(7000 + p)
    n = r.poisson(1.1 * amount)
    for _ in range(n):
        x, y, k = (
            r.uniform(20, W - 20),
            r.uniform(20, H - 20),
            r.uniform(0.8, 3.2) * (1 if r.random() < 0.92 else 2.4),
        )
        col = (0.95, 0.93, 0.86) if r.random() < 0.55 else (0.09, 0.07, 0.05)
        m = 26
        x0, y0 = int(max(0, x - m)), int(max(0, y - m))
        S = im[y0 : int(y + m), x0 : int(x + m)]
        h, w = S.shape[:2]
        a = np.zeros((h, w), np.float32)
        t = np.sort(r.uniform(0, 6.3, 7))
        edge = (
            x - x0 + k * np.cos(t) * r.uniform(0.5, 1.3, 7),
            y - y0 + k * np.sin(t) * r.uniform(0.5, 1.3, 7),
        )
        if on(x, y, 14):
            continue
        cv2.fillPoly(a, [np.int32(8 * np.stack(edge, 1))], 1.0, cv2.LINE_AA, 3)
        a = cv2.GaussianBlur(a, (0, 0), 0.7)[..., None] * 0.8
        S[:] = S * (1 - a) + np.array(col, np.float32) * a
    if r.random() < 0.035 * amount:  # a hair
        x, y, t = r.uniform(100, W - 100), r.uniform(60, H - 60), r.uniform(0, 6.3)
        q = [(x, y)]
        b = r.normal(0, 0.12)
        for _ in range(22):
            t += b + r.normal(0, 0.1)
            x += 6 * np.cos(t)
            y += 6 * np.sin(t)
            q.append((x, y))
        if not any(on(*xy, 14) for xy in q):
            a = np.zeros((H, W), np.float32)
            cv2.polylines(a, [np.int32(np.array(q) * 8)], False, 0.8, 2, cv2.LINE_AA, 3)
            im *= 1 - 0.8 * a[..., None]
    if (
        p // 14
    ) % 9 == 4 and amount > 0:  # now and then a thin scratch that wanders for less than a second
        left, wide = (225, 640) if TALL else (300, 860)
        x = left + (p // 14 * 397) % wide
        for a, _, c, _ in clear:  # it runs down the whole picture: beside the words
            if a - 14 < x < c + 14:
                x = min((q for q in (a - 40, c + 40) if 30 < q < W - 30), key=lambda q: abs(q - x))
        x += 3 * fbm(p / 18, 61)
        i = int(x)
        im[:, i : i + 1] += (
            0.13 * amount * (0.6 + 0.4 * np.sin(Y[:, :1] / 170 + p))[:, None].reshape(H, 1, 1)
        )
    return im


# where the light leaks in: from the left, and upright from the foot of the picture, where the reel is changed
LEAK = (0.42 * U - 0.62 * V, 0.9 * U + 0.3 * V) if TALL else (U, V)


def leak(f, at, before=9, dur=34):
    """Light leak at a reel change: orange from the left, white-hot on the change itself. None when dark."""
    t = f - at
    if t < -before or t > dur:
        return None
    U, V = LEAK
    k = (1 + t / before) ** 2 if t < 0 else np.exp(-t / 9.0)
    e = -1.15 + 0.5 * np.sin(t * 0.23) + (0.8 if t < 0 else 0.8 * np.exp(-t / 16))
    a = np.exp(-np.clip(U - e, 0, None) * (1.7 + 0.5 * np.sin(V * 2.2 + t * 0.1)))
    b = np.exp(-(((U - 0.75 + 0.02 * t) / 0.22) ** 2)) * (0.45 + 0.25 * np.sin(V * 1.4 + 2))
    return (
        k
        * (
            a[..., None] * np.array([1.05, 0.50, 0.13], np.float32)
            + b[..., None] * np.array([0.62, 0.20, 0.05], np.float32)
        )
    ).astype(np.float32)


def look(im, f, s=None, at_leak=None, start=0, stop=1536, clear=()):
    """f: film frame; clear: boxes without dust. The projector's lamp comes up over the first frames and goes down over the last ones."""
    global _g
    s = {**BASE, **(s or {})}
    p = picture(f)
    t = p / 18
    r = np.random.default_rng(p)
    im = im.astype(np.float32)
    if s["soft"]:
        b = cv2.GaussianBlur(im, (0, 0), 1.0)
        far = cv2.resize(
            cv2.GaussianBlur(
                cv2.resize(im, (W // 2, H // 2), interpolation=cv2.INTER_AREA), (0, 0), 2.6
            ),
            (W, H),
        )
        im = b + s["soft"] * _corner * (far - b)
    hot = np.clip(
        cv2.resize(im, (W // 8, H // 8), interpolation=cv2.INTER_AREA) - 0.72, 0, None
    ).max(2)
    hot = cv2.resize(cv2.GaussianBlur(hot, (0, 0), 3.2), (W, H), interpolation=cv2.INTER_LINEAR)
    v = grade(im * _vig, s) + hot[..., None] * np.array([0.42, 0.17, 0.05], np.float32)
    L = leak(f, at_leak) if at_leak is not None else None
    if L is not None:
        v = 1 - (1 - np.clip(v, 0, 1)) * (1 - np.clip(L, 0, 1))
    lum = v.mean(2, keepdims=True)
    ox, oy = r.integers(0, 128, 2)
    v = v + s["grain"] * _grains(p % 6)[oy : oy + H, ox : ox + W] * (
        0.010 + 0.021 * np.sqrt(np.clip(lum * (1 - lum) * 4, 0, 1))
    )
    if s["dust"]:
        v = dust(v, p, s["dust"], clear)
    v = v * (1 + 0.010 * fbm(t * 3, 21) + r.normal(0, 0.005))
    # gate weave: the whole print moves in the gate, the gate itself stands still
    dx = s["weave"] * (1.15 * fbm(t, 31) + r.normal(0, 0.25))
    dy = s["weave"] * (0.95 * fbm(t * 1.3, 32) + r.normal(0, 0.35))
    ro = s["weave"] * 0.025 * fbm(t * 0.7, 33)
    z = 1.006
    M = cv2.getRotationMatrix2D((W / 2, H / 2), ro, z)
    M[:, 2] += (dx, dy)
    v = cv2.warpAffine(v, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    if _g is None:
        _g = _gate()
    up = smooth(f - start, -1, 7) * (1 - smooth(f - stop, -18, -2))
    black = np.array([0.020, 0.015, 0.012], np.float32)
    return np.clip((v * up) * _g + black * (1 - _g), 0, 1)


@functools.lru_cache(16)
def _super(txt, size, x, y, align, boil):
    L = Layer()
    text(L, txt, x + 3, y + 4, size, "#2a1a10", 5, align, 0.8, boil=boil, dry=0.1)
    sh = L.a.copy()
    L = Layer()
    text(L, txt, x, y, size, "#f7ebcb", 5, align, 0.8, boil=boil, dry=0.14)
    return L, np.clip(cv2.GaussianBlur(sh, (0, 0), 4.5) * 1.15, 0, 1) * 0.62


@functools.lru_cache(4)
def _ink(txt, size, x, y, align, boil, ink):
    L = Layer()
    text(L, txt, x, y, size, ink, 5, align, 0.8, boil=boil, dry=0.14)
    return L


def extent(txt, size, x, y, align):
    """The box round a line of letters on the picture: x0, y0, x1, y1."""
    rows, cols = np.nonzero(_super(txt, size, x, y, align, 0)[0].a > 0.05)
    return cols.min(), rows.min(), cols.max(), rows.max()


def caption(im, f, txt, size=112, x=720, y=960, align="center", shade=1.0, ink=None):
    """Brush lettering on the picture; goes in before the look, so it is on the print. `ink`: letters of this dark colour
    without a shadow, for pale ground."""
    if ink:
        return over(im, _ink(txt, size, x, y, align, (f // 6) % 3, ink))
    L, sh = _super(txt, size, x, y, align, (f // 6) % 3)
    sh = (
        np.clip(cv2.GaussianBlur(sh, (0, 0), 9) * 2.2 * (shade - 1) + sh, 0, 0.86)
        if shade > 1
        else sh
    )
    im = im * (1 - sh[..., None])
    return over(im, L)
