"""Flat gouache: painted shapes with wandering edges, dry brush ends, pigment that is never quite even, on toothy paper.
Shapes are polygons in card pixels (1440 x 1080; 1080 x 1920 with CUT=tall). Everything is a function of its seed, so a frame can be made again."""

import os
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

TALL = os.environ.get("CUT") == "tall"  # the vertical film: a plan, cards and cameras of its own
W, H = (1080, 1920) if TALL else (1440, 1080)
D = str(Path(__file__).resolve().parent) + "/"
FONT = D + "fonts/boogaloo-latin-400-normal.ttf"
PAD = 256


def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i : i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


@lru_cache(None)
def noise(seed, scale, w=W + 2 * PAD, h=H + 2 * PAD):
    """Smooth noise, mean 0, deviation 1, features about `scale` px."""
    r = np.random.default_rng(seed)
    a = r.standard_normal((int(h / scale) + 4, int(w / scale) + 4)).astype(np.float32)
    a = cv2.resize(
        a, (int(a.shape[1] * scale) + 1, int(a.shape[0] * scale) + 1), interpolation=cv2.INTER_CUBIC
    )[:h, :w]
    return (a - a.mean()) / a.std()


@lru_cache(None)
def streak(seed, deg):
    """Brush hairs: noise drawn out along the stroke."""
    r = np.random.default_rng(seed + 991)
    n = int(1.5 * max(W, H)) + 2 * PAD
    a = r.standard_normal((n, n // 10)).astype(np.float32)
    a = cv2.GaussianBlur(a, (0, 0), sigmaX=16, sigmaY=1.1)
    a = cv2.resize(a, (n, n), interpolation=cv2.INTER_CUBIC)
    a /= a.std()
    a += 0.5 * noise(seed + 7, 7, n, n)
    M = cv2.getRotationMatrix2D((n / 2, n / 2), deg, 1)
    M[:, 2] += [(W + 2 * PAD - n) / 2, (H + 2 * PAD - n) / 2]
    a = cv2.warpAffine(a, M, (W + 2 * PAD, H + 2 * PAD), borderMode=cv2.BORDER_REFLECT)
    return (a - a.mean()) / a.std()


@lru_cache(None)
def hair(n, deg):
    k = np.zeros((n, n), np.float32)
    c = n // 2
    q = np.radians(deg)
    u = np.array([np.cos(q), -np.sin(q)]) * c
    cv2.line(
        k, tuple(np.int32((c - u) * 16)), tuple(np.int32((c + u) * 16)), 1.0, 1, cv2.LINE_AA, 4
    )
    return k / k.sum()


def smooth(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


class Layer:
    """A painted sheet with alpha; what moves in a card is one layer."""

    def __init__(s, w=W, h=H):
        s.c = np.zeros((h, w, 3), np.float32)
        s.a = np.zeros((h, w), np.float32)


def ground(hexc, seed=1, deg=8, dep=1.0):
    c = rgb(hexc)
    v = 1 + dep * (
        0.022 * streak(seed, deg)[PAD:-PAD, PAD:-PAD] + 0.02 * noise(seed, 260)[PAD:-PAD, PAD:-PAD]
    )
    L = Layer()
    L.c[:] = c * v[..., None]
    L.a[:] = 1
    return L


def mask_poly(polys, w=W, h=H):
    m = np.zeros((h * 2, w * 2), np.uint8)
    cv2.fillPoly(
        m,
        [np.round(np.asarray(p, np.float64) * 32).astype(np.int32) for p in polys],
        255,
        cv2.LINE_AA,
        shift=4,
    )
    return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255


def paint(L, polys, hexc, seed=0, deg=0, dry=0.5, wob=1.0, var=1.0, boil=0, alpha=1.0):
    """polys: one polygon or a list (even-odd). dry 0..1: how much the bristles show at the edges."""
    if len(polys) and np.ndim(polys[0]) == 1:
        polys = [polys]
    P = np.concatenate([np.asarray(p, float) for p in polys])
    g = 26
    x0, y0 = np.floor(P.min(0)).astype(int) - g
    x1, y1 = np.ceil(P.max(0)).astype(int) + g
    h, w = L.a.shape
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, w), min(y1, h)
    if x1 <= x0 or y1 <= y0:
        return L
    m = mask_poly([np.asarray(p, float) - (x0, y0) for p in polys], x1 - x0, y1 - y0)
    return stamp(L, m, x0, y0, hexc, seed, deg, dry, wob, var, boil, alpha)


def stamp(L, m, x0, y0, hexc, seed=0, deg=0, dry=0.5, wob=1.0, var=1.0, boil=0, alpha=1.0):
    h, w = m.shape
    oy, ox = (seed * 37) % PAD, (seed * 61) % PAD
    r = np.random.default_rng(seed)
    cut = lambda a: a[oy + max(y0, 0) : oy + max(y0, 0) + h, ox + max(x0, 0) : ox + max(x0, 0) + w]
    b = 40 * boil
    dx = wob * (2.2 * cut(noise(3 + b, 46)) + 0.8 * cut(noise(5 + b, 8)))
    dy = wob * (2.2 * cut(noise(4 + b, 46)) + 0.8 * cut(noise(6 + b, 8)))
    X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    m = cv2.remap(m, X + dx, Y + dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    # drawn out along the stroke: an edge the brush runs along stays clean, one it runs over breaks up in hairs
    n = int(34 * dry) | 1
    soft = (
        cv2.GaussianBlur(
            cv2.filter2D(m, -1, hair(n, deg), borderType=cv2.BORDER_REPLICATE), (0, 0), 0.8
        )
        if n > 2
        else m
    )
    st = cut(streak(11 + b, deg))
    a = smooth(soft + min(1, 1.6 * dry) * 0.17 * st, 0.5 - 0.1, 0.5 + 0.1)
    a = (
        a * smooth(soft, 0.02, 0.14) * (1 - 0.4 * dry * smooth(st + 0.6 * (1 - soft), 2.0, 2.9))
    )  # a few hairs of ground through the paint
    c = rgb(hexc) * (1 + r.uniform(-0.012, 0.012))
    rim = smooth(soft, 0.5, 0.98)
    v = 1 + var * (0.030 * st + 0.022 * cut(noise(2, 170))) - 0.06 * var * (1 - rim)
    a = (a * alpha)[..., None]
    S = L.c[y0 : y0 + h, x0 : x0 + w]
    A = L.a[y0 : y0 + h, x0 : x0 + w, None]
    out = a + A * (1 - a)
    S[:] = np.where(out > 1e-4, (c * v[..., None] * a + S * A * (1 - a)) / np.maximum(out, 1e-4), S)
    A[:] = out
    return L


def over(base, L, dx=0, dy=0):
    """Layer over an rgb picture, moved by whole pixels."""
    h, w = base.shape[:2]
    dx, dy = int(round(dx)), int(round(dy))
    H1, W1 = L.a.shape
    xs, ys = max(0, -dx), max(0, -dy)
    xe, ye = min(W1, w - dx), min(H1, h - dy)
    if xe <= xs or ye <= ys:
        return base
    a = L.a[ys:ye, xs:xe, None]
    b = base[ys + dy : ye + dy, xs + dx : xe + dx]
    b[:] = b * (1 - a) + L.c[ys:ye, xs:xe] * a
    return base


_paper = None


def paper(img, k=1.0):
    """The tooth of the sheet: a fine light from the side, fibres, a little warmth in the hollows."""
    global _paper
    if _paper is None:
        n = 0.8 * noise(71, 1.6) + 0.5 * noise(72, 3.2) + 0.2 * noise(73, 9)
        n = n[PAD:-PAD, PAD:-PAD]
        lit = n - np.roll(n, (2, 2), (0, 1))
        _paper = (0.013 * lit + 0.004 * n).astype(np.float32)
        f = np.zeros((H, W), np.float32)
        r = np.random.default_rng(5)
        for _ in range(260):
            x, y, t = r.uniform(0, W), r.uniform(0, H), r.uniform(0, 6.3)
            q = [(x, y)]
            for _ in range(7):
                t += r.normal(0, 0.35)
                x += 5 * np.cos(t)
                y += 5 * np.sin(t)
                q.append((x, y))
            cv2.polylines(
                f, [np.int32(np.array(q) * 8)], False, float(r.choice([-1, 1])), 1, cv2.LINE_AA, 3
            )
        _paper += 0.018 * f
    return np.clip(img * (1 + k * _paper[..., None]), 0, 1)


# ---- drawing helpers ----
def curve(pts, closed=False, n=14):
    """Catmull-Rom through the points."""
    p = np.asarray(pts, float)
    N = len(p)
    q = (
        p[np.arange(-1, N + 2) % N]
        if closed
        else np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    )
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    o = []
    for i in range(len(q) - 3):
        a, b, c, d = q[i : i + 4]
        o.append(
            0.5
            * (
                2 * b
                + (c - a) * t
                + (2 * a - 5 * b + 4 * c - d) * t**2
                + (3 * b - a - 3 * c + d) * t**3
            )
        )
    o = np.vstack(o)
    return o if closed else np.vstack([o, p[-1]])


def ell(x, y, rx, ry=None, rot=0, a0=0, a1=360, n=72):
    ry = rx if ry is None else ry
    t = np.radians(np.linspace(a0, a1, n))
    c, s = np.cos(np.radians(rot)), np.sin(np.radians(rot))
    u, v = rx * np.cos(t), ry * np.sin(t)
    return np.stack([x + u * c - v * s, y + u * s + v * c], 1)


def box(x0, y0, x1, y1, sk=0):
    return np.array([(x0 + sk, y0), (x1 + sk, y0), (x1, y1), (x0, y1)], float)


def line(pts, w0, w1=None):
    """A brush line of changing width as a polygon."""
    p = np.asarray(pts, float)
    w1 = w0 if w1 is None else w1
    t = np.gradient(p, axis=0)
    t /= np.maximum(np.hypot(*t.T)[:, None], 1e-6)
    nrm = np.stack([-t[:, 1], t[:, 0]], 1)
    w = np.linspace(w0, w1, len(p))[:, None] / 2
    return np.vstack([p + nrm * w, (p - nrm * w)[::-1]])


def arch(x0, x1, base, top):
    """An opening with a round head."""
    r = (x1 - x0) / 2
    return np.vstack(
        [[(x0, base)], ell((x0 + x1) / 2, top + r, r, r, 0, 180, 360, 40), [(x1, base)]]
    )


def text(
    L,
    s,
    x,
    y,
    size,
    hexc,
    seed=1,
    align="left",
    bounce=1.0,
    font=FONT,
    path=None,
    track=0,
    dry=0.18,
    boil=0,
    wob=0.45,
    lead=1.02,
):
    """Hand-set letters: each sits a little off its line, turned and sized by hand. path: baseline as f(x) -> (y, degrees)."""
    if "\n" in s:
        for i, q in enumerate(s.split("\n")):
            text(
                L,
                q,
                x,
                y + i * size * lead,
                size,
                hexc,
                seed + 13 * i,
                align,
                bounce,
                font,
                path,
                track,
                dry,
                boil,
                wob,
            )
        return L
    r = np.random.default_rng(seed)
    K = 2
    f = ImageFont.truetype(font, int(size * K))
    adv = [f.getlength(s[: i + 1]) - f.getlength(s[:i]) for i in range(len(s))]
    total = sum(adv) / K + track * (len(s) - 1)
    cx = x - {"left": 0, "center": total / 2, "right": total}[align]
    h, w = L.a.shape
    m = Image.new("L", (w * K, h * K), 0)
    for ch, ad in zip(s, adv, strict=False):
        a = ad / K
        if ch != " ":
            by, deg = path(cx + a / 2) if path else (y, 0)
            jy = r.normal(0, 0.014) * size * bounce
            jr = r.normal(0, 1.5) * bounce + deg
            js = 1 + r.normal(0, 0.02) * bounce
            g = Image.new("L", (int(size * K * 2.4),) * 2, 0)
            c = g.size[0] / 2
            ImageDraw.Draw(g).text(
                (c, c), ch, font=ImageFont.truetype(font, int(size * K * js)), fill=255, anchor="ms"
            )
            g = g.rotate(-jr, Image.BICUBIC, center=(c, c))
            px, py = int((cx + a / 2) * K - c), int((by + jy) * K - c)
            m.paste(255, (px, py), g)
        cx += a + track
    bb = m.getbbox()
    if not bb:
        return L
    m = np.asarray(m.resize((w, h), Image.BOX), np.float32) / 255
    x0, y0, x1, y1 = (
        max(bb[0] // K - 8, 0),
        max(bb[1] // K - 8, 0),
        min(bb[2] // K + 8, w),
        min(bb[3] // K + 8, h),
    )
    return stamp(L, m[y0:y1, x0:x1], x0, y0, hexc, seed, 12, dry, wob, 0.8, boil)


def save(img, f):
    Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).save(f)
