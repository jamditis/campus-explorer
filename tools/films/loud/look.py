# Look and type of the "loud" film. A finished frame is a function of its number: grade, cut moves, words, end card.
# usage: look.py --shots shots.json --cut tall|wide --frame N --in RAW.png [--in2 RAW.png ...] --out OUT.png
# or from Python: Film('tall').finish(n, get)   get(shot_name, k) gives the raw frame k of a shot (uint8, h x w x 3)
import argparse
import functools
import json
import math
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import machine

HERE = os.path.dirname(os.path.abspath(__file__))
RED = (210, 20, 55)  # the crest's own red, #d21437
WHITE = (255, 255, 255)
INK = (14, 10, 16)
FPS, BEAT, BAR = 24, 10, 40

# ---------------------------------------------------------------- the grade
# sat: saturation; pivot/slope: contrast round a pivot; lift: black floor; local: large-radius contrast; tint: gains r, g, b
LOOKS = {
    "poster": dict(sat=1.22, slope=1.18, pivot=0.36, gain=1.18, local=0.22, tint=(1.02, 1.0, 1.0)),
    "spring": dict(sat=1.16, slope=1.15, pivot=0.34, gain=1.25, local=0.20, tint=(1.0, 1.03, 0.95)),
    "summer": dict(sat=1.14, slope=1.18, pivot=0.36, gain=1.2, local=0.20, tint=(1.03, 1.01, 0.95)),
    "autumn": dict(
        sat=1.28, slope=1.16, pivot=0.32, gain=1.28, local=0.22, tint=(1.07, 0.98, 0.90)
    ),
    "winter": dict(sat=1.10, slope=1.22, pivot=0.50, gain=1.0, local=0.28, tint=(0.95, 1.0, 1.07)),
    "rain": dict(sat=0.95, slope=1.20, pivot=0.30, gain=1.30, local=0.28, tint=(0.92, 1.0, 1.09)),
    "sunset": dict(
        sat=1.28, slope=1.16, pivot=0.33, gain=1.22, local=0.22, tint=(1.10, 0.97, 0.90)
    ),
    "gold": dict(
        sat=1.24, slope=1.16, pivot=0.33, gain=1.62, local=0.26, tint=(1.09, 0.98, 0.89)
    ),  # low sun over the whole campus, opened for a phone in daylight
    "dusk": dict(sat=1.35, slope=1.15, pivot=0.25, gain=1.45, local=0.25, tint=(1.08, 0.96, 1.05)),
    "night": dict(sat=1.30, slope=1.18, pivot=0.20, gain=1.42, local=0.25, tint=(1.0, 0.98, 1.07)),
    "dawn": dict(sat=1.02, slope=1.12, pivot=0.33, gain=1.35, local=0.22, tint=(1.22, 0.93, 0.90)),
    "quiet": dict(sat=1.08, slope=1.08, pivot=0.42, gain=1.0, local=0.10, tint=(1.0, 1.0, 1.0)),
}


def mix(a, b, t):
    """a grade on its way from look `a` to look `b` (0 to 1), for a shot that goes from day to night"""
    return {
        k: tuple(x + (y - x) * t for x, y in zip(v, LOOKS[b][k], strict=False))
        if k == "tint"
        else v + (LOOKS[b][k] - v) * t
        for k, v in LOOKS[a].items()
    }


@functools.lru_cache(64)
def _curves(*key):
    p = dict(key)
    x = np.linspace(0, 1.6, 1025, dtype=np.float32)
    x = np.where(
        x < 1, np.power(x, 1 / p["gain"]), x
    )  # `gain` opens the shadows (a gamma); a pale sky stays where it was
    pv, s = p["pivot"], p["slope"]
    # an S curve: slope s at the pivot, soft toes at 0 and 1
    lo = pv * np.power(np.clip(x / pv, 0, 1), s)
    hi = 1 - (1 - pv) * np.power(np.clip((1 - x) / (1 - pv), 0, 1), s)
    y = np.where(x < pv, lo, hi)
    return [np.clip(y * t, 0, 1).astype(np.float32) for t in p["tint"]]


def grade(img, name):
    p = LOOKS[name] if isinstance(name, str) else name
    a = img.astype(np.float32) / 255
    y = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    if p["local"]:
        h, w = y.shape
        small = (
            Image.fromarray((np.clip(y, 0, 1) * 255).astype(np.uint8))
            .resize((w // 8, h // 8), Image.BOX)
            .filter(ImageFilter.GaussianBlur(h / 8 / 28))
        )
        base = np.asarray(small.resize((w, h), Image.BILINEAR), np.float32) / 255
        y2 = np.clip(y + p["local"] * (y - base), 0, 1.5)
    else:
        y2 = y
    a = y2[..., None] + (a - y[..., None]) * p["sat"]
    idx = np.clip(a * (1024 / 1.6), 0, 1024).astype(np.int16)
    out = np.empty_like(a)
    for c, lut in enumerate(_curves(*p.items())):
        out[..., c] = lut[idx[..., c]]
    return (out * 255 + 0.5).astype(np.uint8)


def soften(img, over, cap, q):
    """bends what is brighter than `over` down to at most `cap` (0 to 1), q: how much of that; the colour stays"""
    a = img.astype(np.float32) / 255
    y = a.max(2, keepdims=True)
    low = np.where(y > over, over + (cap - over) * (1 - np.exp(-(y - over) / (cap - over))), y)
    return (a * (y + (low - y) * q) / np.maximum(y, 1e-3) * 255 + 0.5).astype(np.uint8)


def streaks(img, k):
    """rain before a pale sky, k times as bright: what is thin and lighter than its ground (a white top hat), nothing else"""
    n = 2 * round(img.shape[1] / 270) + 1
    y = img.astype(np.float32) @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    ground = ndimage.grey_opening(y, size=(n, n))
    edge = ndimage.maximum_filter(ground, n) - ndimage.minimum_filter(
        ground, n
    )  # no bright rims along a roof
    top = np.clip(y - ndimage.uniform_filter(ground, 3) - 1.0, 0, 30) * np.clip(
        1.6 - edge / 25, 0, 1
    )
    return np.clip(img + top[..., None] * k, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- moves made in finish
def _affine(img, m, size=None, fill=None):
    """m: output pixel -> input pixel, 2 x 3"""
    im = Image.fromarray(img)
    return np.asarray(
        im.transform(
            size or im.size,
            Image.AFFINE,
            tuple(np.asarray(m, float).ravel()),
            Image.BILINEAR,
            fillcolor=fill,
        )
    )


def zoom(img, s, at=None, rot=0.0, shift=(0, 0)):
    """scale s about a point (px), turn (degrees), then shift; the picture's own edge is mirrored, so s < 1 is safe"""
    h, w = img.shape[:2]
    cx, cy = at or (w / 2, h / 2)
    r = math.radians(rot)
    c, n = math.cos(r) / s, math.sin(r) / s
    m = [
        [c, n, cx - c * (cx + shift[0]) - n * (cy + shift[1])],
        [-n, c, cy + n * (cx + shift[0]) - c * (cy + shift[1])],
    ]
    if s >= 1.0 and not rot and shift == (0, 0):
        return _affine(img, m)
    p = int(0.12 * max(h, w))
    big = np.pad(img, ((p, p), (p, p), (0, 0)), mode="reflect")
    m[0][2] += p
    m[1][2] += p
    return _affine(big, m, size=(w, h))


def zoom_blur(img, s0, s1, at=None, n=10, rot=0.0):
    """the average of n scales between s0 and s1: a crash zoom inside one frame"""
    n = max(
        n, min(48, round(abs(s1 / s0 - 1) * max(img.shape) / 12))
    )  # steps of 6 px at the edge, or the blur shows as copies
    if abs(s1 / s0 - 1) < 0.004:
        return zoom(img, (s0 + s1) / 2, at, rot)
    acc = np.zeros(img.shape, np.float32)
    for i in range(n):
        acc += zoom(img, s0 * (s1 / s0) ** (i / (n - 1)), at, rot)
    return (acc / n + 0.5).astype(np.uint8)


def smear(img, length, axis):
    """a box blur of `length` px along an axis (0 down, 1 across), edges mirrored, any length at one cost"""
    length = int(round(abs(length)))
    if length < 2:
        return img
    return ndimage.uniform_filter1d(img, size=length, axis=axis, mode="mirror", output=np.uint8)


def roll(img, d, axis):
    """shift by d px; what comes in is the mirrored picture, so a whip never shows an edge"""
    n = img.shape[axis]
    i = (np.arange(n) - int(round(d))) % (2 * n)
    i = np.where(i >= n, 2 * n - 1 - i, i)
    return np.take(img, i, axis=axis)


# a whip over 8 frames round a cut: 4 of the outgoing shot, 4 of the incoming one; share of the frame's side moved per frame
WHIP_OUT, WHIP_IN = (0.03, 0.12, 0.34, 0.80), (0.72, 0.30, 0.10, 0.03)


def whip(img, side, i, axis=1, sign=-1):
    """side 'out' or 'in', i 0..3. The blur is as long as the way travelled inside the frame (a 360 degree shutter)"""
    n = img.shape[axis]
    v = (WHIP_OUT if side == "out" else WHIP_IN)[i] * n
    if side == "out":
        off = sum(WHIP_OUT[:i]) * n + v / 2
    else:
        off = -(sum(WHIP_IN[i + 1 :]) * n + v / 2)
    return smear(roll(img, sign * off, axis), v, axis)


def register(img, c, r, C, R, rot=0.0):
    """match cut: brings the circle (c, r) of the picture to the circle (C, R) of the frame; share of width/height, r of width"""
    h, w = img.shape[:2]
    s = R / r
    cx, cy, X, Y = c[0] * w, c[1] * h, C[0] * w, C[1] * h
    a = math.radians(rot)
    k, n = math.cos(a) / s, math.sin(a) / s
    m = [[k, n, cx - k * X - n * Y], [-n, k, cy + n * X - k * Y]]
    p = int(0.5 * max(h, w))
    if s >= 1 and abs(X - cx) < w * (s - 1) / 2 and abs(Y - cy) < h * (s - 1) / 2 and not rot:
        return _affine(img, m)
    big = np.pad(img, ((p, p), (p, p), (0, 0)), mode="reflect")
    m[0][2] += p
    m[1][2] += p
    return _affine(big, m, size=(w, h))


def punch(k, size=0.07, tau=2.2):
    """the picture's own hit: scale at frame k after a beat"""
    return 1 + size * math.exp(-k / tau)


# ---------------------------------------------------------------- type: one family, one weight, its width axis is the drum skin
@functools.lru_cache(8)
def _font(name="anybody"):
    return ImageFont.truetype(f"{HERE}/fonts/{name}.ttf", 200)


@functools.lru_cache(1024)
def _glyphs(text, wdth, px, wght=900):
    """white on black mask of the text at axis width `wdth`, font size px, cut to its ink; big gaps close by hand"""
    f = ImageFont.truetype(f"{HERE}/fonts/anybody.ttf", px)
    f.set_variation_by_axes([wdth, wght])
    x, track = (
        0.0,
        px * (0.012 + 0.028 * max(0, (90 - wdth) / 40)),
    )  # at its narrowest the letters would touch
    pos = []
    for i, ch in enumerate(text):
        pos.append(x)
        adv = f.getlength(ch)
        if i + 1 < len(text):
            adv = f.getlength(text[i : i + 2]) - f.getlength(text[i + 1])
        x += adv + track
    im = Image.new("L", (int(x + px), int(px * 1.7)), 0)
    d = ImageDraw.Draw(im)
    for ch, p in zip(text, pos, strict=False):
        d.text((p + px * 0.1, px * 1.2), ch, font=f, fill=255, anchor="ls")
    box = im.getbbox()
    # the box in height is always from the top of the capitals to the baseline, so that lines sit on one grid
    cap = px * 0.675
    return (
        im.crop((box[0], int(min(box[1], px * 1.2 - cap)), box[2], int(max(box[3], px * 1.2)))),
        cap,
        int(px * 1.2 - min(box[1], px * 1.2 - cap)),
    )


def word_mask(text, width, height):
    """the text exactly `width` px wide with capitals `height` px high. The axis gives what it can (50 to 150), the rest is stretch"""
    lo, hi = 50, 150
    probe = 100

    def ratio(wd):
        im, cap, _ = _glyphs(text, wd, probe)
        return cap / im.width

    want = height / width
    if want >= ratio(lo):
        wd = lo
    elif want <= ratio(hi):
        wd = hi
    else:
        for _ in range(7):
            wd = (lo + hi) / 2
            lo, hi = (wd, hi) if ratio(wd) > want else (lo, wd)
    wd = round(wd)
    # a word that is stretched past the axis gets a little lighter, or its bars would close the letters (900 down to 640)
    over = min(1, max(0, (want / ratio(50) - 1) / 1.6))
    wg = 900 - 20 * round(13 * over)
    im, cap, base = _glyphs(text, wd, probe, wg)
    px = min(900, max(40, int(probe * max(width / im.width, height / cap) * 0.9)))
    px = 20 * max(2, round(px / 20))
    im, cap, base = _glyphs(text, wd, px, wg)
    sx, sy = width / im.width, height / cap
    out = im.resize((max(1, round(im.width * sx)), max(1, round(im.height * sy))), Image.LANCZOS)
    return out, round(base * sy)  # mask, rows from its top to the baseline


def drum(k, low, high, tau=2.6):
    """height of a word k frames after its hit: thrown up, past its rest once, then still"""
    if k < 0:
        return low
    if k < 1:
        return (
            low + (high - low) * 0.72
        )  # frame 0: already most of the way, so the eye sees it on the beat
    return low + (high - low) * math.exp(-(k - 1) / tau) * math.cos((k - 1) / tau * 0.9)


def paste(img, mask, x, y, colour, keep=None, alpha=1.0):
    """puts a mask on the frame in a flat colour; keep: a frame mask (0..255) that stays in front of the word"""
    h, w = img.shape[:2]
    m = np.asarray(mask, np.uint8)
    x0, y0, x1, y1 = max(0, x), max(0, y), min(w, x + m.shape[1]), min(h, y + m.shape[0])
    if x0 >= x1 or y0 >= y1:
        return img
    a = m[y0 - y : y1 - y, x0 - x : x1 - x].astype(np.float32) / 255 * alpha
    if keep is not None:
        a = a * (1 - keep[y0:y1, x0:x1].astype(np.float32) / 255)
    part = img[y0:y1, x0:x1].astype(np.float32)
    img[y0:y1, x0:x1] = (part + (np.array(colour, np.float32) - part) * a[..., None] + 0.5).astype(
        np.uint8
    )
    return img


def sky_front(raw, step=0.035, near=0.10, clean=0, clouds=False, k=2):
    """what stands before the sky: 255 where the picture is not sky. Sky is the smooth ground joined to the frame's upper edge, and
    what has its colour at that height (the holes in a steel tower). `near`: how far a colour may be from the sky's.
    `k`: pixels a cell"""
    h, w = raw.shape[:2]
    s = np.asarray(Image.fromarray(raw).resize((w // k, h // k), Image.BOX), np.float32) / 255
    g = np.zeros(s.shape[:2], np.float32)
    g[1:, :] = np.abs(s[1:] - s[:-1]).max(2)
    g[:, 1:] = np.maximum(g[:, 1:], np.abs(s[:, 1:] - s[:, :-1]).max(2))
    lab, n = ndimage.label(g < step)
    sky = np.isin(lab, np.unique(lab[0][lab[0] > 0]))
    rows = sky.sum(1)
    if rows.max() == 0:
        return np.zeros((h, w), np.uint8)
    last = (
        int(np.nonzero(rows > 0.02 * sky.shape[1])[0].max())
        if (rows > 0.02 * sky.shape[1]).any()
        else 0
    )
    mean = np.zeros(
        (s.shape[0], 3), np.float32
    )  # the sky's colour row by row, carried on below its last row
    for i in range(s.shape[0]):
        mean[i] = s[i][sky[i]].mean(0) if rows[i] > 0.02 * sky.shape[1] else mean[i - 1] if i else 0
    mean = ndimage.uniform_filter1d(mean, 31, axis=0, mode="nearest")
    d = np.abs(s - mean[:, None]).max(2)
    if clouds:  # a white cloud before a blue sky is sky as well
        d = np.where((s - mean[:, None]).min(2) > -0.06, 0, d)
    alike = d < near
    alike[last + 1 :] = False  # nothing below the lowest row of open sky is sky
    soft = np.clip(
        (d - near * 0.7) / (near * 0.9), 0, 1
    )  # thin steel lets the word through in part
    front = np.where(sky | alike, 0, np.maximum(soft, 0))
    front[last + 1 :] = 1
    if clean:  # stars and dust do not stand before a word
        lab, n = ndimage.label(front > 0.2)
        # `clean` is counted in the cells of the small tall cut, 480 rows of them
        small = np.bincount(lab.ravel()) < clean * (h / k / 480) ** 2
        small[0] = False
        front = np.where(small[lab], 0, front)
    im = Image.fromarray((front * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR)
    return np.asarray(im)


def rain_haze(img, share, find=(0.30, 0.42)):
    """The storm of the wide cut: the sky's dome ends in a straight line on the haze, right under the word. Over `share` of the
    height above that line the sky goes over into the haze, and the bolt with it. Returns the picture and what stands before the
    word there: the bolt, soft as its glow. The line is looked for between the two shares of the height in `find`."""
    h, w = img.shape[:2]
    px = h / 1080  # the numbers below are pixels of the full size
    f = img.astype(np.float32)
    lum = f.mean(2)
    row = np.median(lum, axis=1)
    y0, y1 = int(find[0] * h), int(find[1] * h)
    step = row[y0:y1] - row[y0 + 2 : y1 + 2]
    if step.max() < 4:  # between the flashes sky and haze are alike
        return img, np.zeros((h, w), np.uint8)
    e = y0 + int(np.argmax(step)) + 1  # the row where it gets darker at once
    n = int(share * h)
    low = f.copy()  # each side of the line for itself
    for a, b in ((0, e), (e, e + round(60 * px))):
        low[a:b] = np.stack(
            [
                ndimage.gaussian_filter(f[a:b, :, c], (9 * px, 40 * px), mode="nearest")
                for c in range(3)
            ],
            2,
        )
    haze = ndimage.gaussian_filter1d(
        np.median(f[e + round(8 * px) : e + round(26 * px)], axis=0),
        80 * px,
        axis=0,
        mode="nearest",
    )[None]
    y = np.arange(h, dtype=np.float32)[:, None, None]
    q = np.clip((y - (e - n)) / (n - 4), 0, 1)
    q = np.where(y < e + 5, q * q * (3 - 2 * q), 0)
    # what is wide and bright is the bolt: it goes under in the haze, the drops stay
    glow = ndimage.gaussian_filter(np.clip((f - low).mean(2), 0, None), 7 * px)
    drops = np.clip((f - low) * 0.8, -10, 26) * np.clip(1.6 - glow / 9, 0, 1)[..., None]
    out = f * (1 - q) + (haze + drops) * q
    v = np.clip((lum - 112) / (205 - 112), 0, 1)  # sky and rain are darker than 112
    v = v * v * (3 - 2 * v) * (1 - q[..., 0]) * (np.arange(h)[:, None] < e)
    lab, _ = ndimage.label(v > 0.05)
    size = np.bincount(lab.ravel())
    size[0] = 0
    v = np.where(size[lab] > 0.0008 * h * w, v, 0)  # the bolt is large, a drop is not
    bolt = (ndimage.gaussian_filter(v, h / 960) * 255).astype(np.uint8)
    return np.clip(out + 0.5, 0, 255).astype(np.uint8), bolt


def draw_word(img, spec, k, raw=None, keep=None):
    """spec: text, mode, y (centre, share of the frame's height), low/high (capital heights, share of the frame's width), colour"""
    h, w = img.shape[:2]
    mode = spec.get("mode", "slam")
    margin = spec.get("margin", 0.045)
    W = round(w * (spec.get("width", 1 - 2 * margin)))
    name = spec.get("colour", "white")
    for at, c in spec.get("flip", ()):  # the word changes its colour on a cut inside it
        name = c if k >= at else name
    colour = {"white": WHITE, "red": RED, "ink": INK}[name]
    lines = spec["text"].split("\n")
    low, high = spec.get("low", 0.2) * w, spec.get("high", 0.6) * w
    cx = spec.get("x", 0.5) * w
    if mode in ("slam", "behind"):
        H = drum(k, low, high, spec.get("tau", 2.6))
        hits = spec.get("hits")
        if hits:  # hit again on later beats
            last = max(x for x in hits if x <= k)
            H = drum(
                k - last,
                low,
                high if last == 0 else low + (high - low) * 0.75,
                spec.get("tau", 2.6),
            )
        gap = spec.get("gap", 0.05) * w
        total = len(lines) * H + (len(lines) - 1) * gap
        y = spec.get("y", 0.5) * h - total / 2
        if spec.get("foot") is not None:  # stands on a line and grows upward
            y = spec["foot"] * h - total
        y = max(
            y, spec.get("top", -1) * h
        )  # a word in the upper half grows down when it is thrown, not out of the frame
        front = None
        if mode == "behind":
            front = keep if keep is not None else sky_front(raw if raw is not None else img)
        for t in lines:
            m, base = word_mask(t, W, H)
            y += H
            img = paste(img, m, round(cx - m.width / 2), round(y - base), colour, front)
            y += gap
        return img
    if mode == "small":  # the held breath: tiny, still, no motion at all
        a = min(1, max(0, (k + 1) / 4))
        px = round(spec.get("size", 0.05) * w)
        f = ImageFont.truetype(f"{HERE}/fonts/anybody.ttf", px)
        f.set_variation_by_axes([110, 600])
        box = f.getbbox(spec["text"], anchor="ls")
        m = Image.new("L", (box[2] - box[0] + 4, box[3] - box[1] + 4), 0)
        ImageDraw.Draw(m).text(
            (2 - box[0], 2 - box[1]), spec["text"], font=f, fill=255, anchor="ls"
        )
        return paste(
            img, m, round(cx - m.width / 2), round(spec["y"] * h - m.height / 2), colour, None, a
        )
    if mode == "rails":  # the word as a train: rows run against each other
        n = spec.get("rows", 5)
        rowh = h / n
        for i in spec.get("only", range(n)):
            H = rowh * 0.66
            if i % 2 == 0:
                H = rowh * (0.60 + 0.12 * math.exp(-(k % BEAT) / 2.5))
            m, base = word_mask(spec["text"] + " ", round(w * 1.25), H)
            step = m.width + round(w * 0.06)
            # the rows are pulled on by one letter a beat, like couplings: letters that ran past without a stop would flicker
            v = spec.get("pull", 0.15) * w * (1 if i % 2 else -1)
            b, j = divmod(k, BEAT)
            off = (v * (b + 1 - (1 - min(1, (j + 1) / 5)) ** 2) + i * 0.37 * step) % step
            x = off - step
            while x < w:
                col = (
                    {"white": WHITE, "red": RED, "ink": INK}[spec["colours"][i]]
                    if "colours" in spec
                    else colour
                )
                img = paste(img, m, round(x), round(rowh * (i + 0.5) + H / 2 - base), col)
                x += step
        return img
    if (
        mode == "panel"
    ):  # a flat red panel over the lower part, two lines: a big figure and its noun
        y0, y1 = round(spec["panel"][0] * h), round(spec["panel"][1] * h)
        x0, x1 = (round(v * w) for v in spec.get("column", (0, 1)))
        img[y0:y1, x0:x1] = RED
        W, cx = round((x1 - x0) * (1 - 2 * margin)), (x0 + x1) / 2
        y = y0 + spec["pad"] * w
        for t, cap in zip(lines, spec["caps"], strict=False):
            H = cap * w * (1 + (0.10 * math.exp(-(k % 5) / 1.6) if spec.get("tick") else 0))
            m, base = word_mask(t, W, H)
            y += cap * w
            img = paste(img, m, round(cx - m.width / 2), round(y - base), colour)
            y += spec["gap"] * w
        return img
    if mode == "window":  # a flat card; the letters are the only window on the campus
        through = spec.get("through", 10**6)  # from this frame on we fly through a letter
        H = drum(min(k, through), low, high, spec.get("tau", 3.2))
        gap = spec.get("gap", 0.05) * w
        total = len(lines) * H + (len(lines) - 1) * gap
        y = spec.get("y", 0.5) * h - total / 2
        full = np.zeros((h, w), np.uint8)
        rows = []
        for t in lines:
            m, base = word_mask(t, W, H)
            y += H
            a = np.asarray(m)
            y0, x0 = round(y - base), round(cx - m.width / 2)
            rows.append((x0, y0, m.width, m.height))
            sy, sx = max(0, -y0), max(0, -x0)
            part = a[sy : max(sy, min(a.shape[0], h - y0)), sx : max(sx, min(a.shape[1], w - x0))]
            full[y0 + sy : y0 + sy + part.shape[0], x0 + sx : x0 + sx + part.shape[1]] = part
            y += gap
        if k >= through:
            z = 1.42 ** (
                (k - through + 1) ** 1.35
            )  # 1.4 on the hit, 40 after nine frames: then the picture is alone
            # through a round letter: the red eye of the letter falls away on the blow, and the open round is the way out
            lx, ly, lw, lh = rows[spec.get("line", 0)]
            eyes, n = ndimage.label(full[max(0, ly) : ly + lh, max(0, lx) : lx + lw] < 128)
            rim = set(np.unique(np.concatenate([eyes[0], eyes[-1], eyes[:, 0], eyes[:, -1]])))
            boxes = [
                (b, i + 1)
                for i, b in enumerate(ndimage.find_objects(eyes))
                if i + 1 not in rim
                and (b[0].stop - b[0].start) * (b[1].stop - b[1].start) > 1e-4 * w * h
            ]
            b, i = sorted(boxes, key=lambda q: q[0][1].start)[spec.get("eye", 0)]
            ya, yb, xa, xb = (
                b[0].start + max(0, ly),
                b[0].stop + max(0, ly),
                b[1].start + max(0, lx),
                b[1].stop + max(0, lx),
            )
            x0, y0 = (xa + xb) / 2, (ya + yb) / 2
            left = (0.62, 0.25)[k - through] if k - through < 2 else 0
            pad = 3
            eye = full[ya - pad : yb + pad, xa - pad : xb + pad].copy()
            full[ya - pad : yb + pad, xa - pad : xb + pad] = 255
            if left:
                e = Image.fromarray(eye).resize(
                    (max(1, round(eye.shape[1] * left)), max(1, round(eye.shape[0] * left))),
                    Image.LANCZOS,
                )
                full[
                    round(y0 - e.height / 2) : round(y0 - e.height / 2) + e.height,
                    round(x0 - e.width / 2) : round(x0 - e.width / 2) + e.width,
                ] = np.asarray(e)
            if z > 60:
                return img
            t = min(1, (k - through + 1) / 6)  # the letter comes to the middle while it opens
            cx2, cy2 = x0 + (w / 2 - x0) * t, y0 + (h / 2 - y0) * t
            full = np.asarray(
                Image.fromarray(full).transform(
                    (w, h),
                    Image.AFFINE,
                    (1 / z, 0, x0 - cx2 / z, 0, 1 / z, y0 - cy2 / z),
                    Image.BILINEAR,
                )
            )
        card = np.empty_like(img)
        card[:] = colour if spec.get("colour") else RED
        a = full.astype(np.float32)[..., None] / 255
        return (card + (img.astype(np.float32) - card) * a + 0.5).astype(np.uint8)
    raise ValueError(mode)


def count(k, frames, top, start=0):
    """a counter that runs fast, then lands: whole steps, the last value on frame `frames`"""
    x = min(1, max(0, k / frames))
    return round(start + (top - start) * (1 - (1 - x) ** 2.2))


# ---------------------------------------------------------------- the quartered field and the end card
QUARTERS = ("tl", "tr", "bl", "br")
FIELD = {
    "tl": WHITE,
    "tr": RED,
    "bl": RED,
    "br": WHITE,
}  # the counterchange of the crest: white, red, red, white


def quarter_box(q, w, h):
    cx, cy = w // 2, h // 2
    return {"tl": (0, 0, cx, cy), "tr": (cx, 0, w, cy), "bl": (0, cy, cx, h), "br": (cx, cy, w, h)}[
        q
    ]


def quarters(pics, flat=(), pop=None, k=99):
    """one frame from four pictures of one place, a quarter each; `flat`: quarters already closed to their colour;
    pop: the quarter hit on this beat (k frames ago) arrives a little too large"""
    out = pics["tl"].copy()
    h, w = out.shape[:2]
    for q in QUARTERS:
        x0, y0, x1, y1 = quarter_box(q, w, h)
        if q in flat:
            out[y0:y1, x0:x1] = FIELD[q]
        elif pics.get(q) is not None:
            p = pics[q]
            if q == pop and k < 6:
                p = zoom(p, punch(k, 0.10))
            out[y0:y1, x0:x1] = p[y0:y1, x0:x1]
    return out


@functools.lru_cache(4)
def crest_tile(size):
    """the crest as it is, on its own white ground as a tile with round corners; nothing else is ever done to it"""
    im = Image.open(machine.crest()).convert("RGB").resize((size, size), Image.LANCZOS)
    m = Image.new("L", (size * 4, size * 4), 0)
    ImageDraw.Draw(m).rounded_rectangle(
        (0, 0, size * 4 - 1, size * 4 - 1), radius=size * 4 * 0.12, fill=255
    )
    return im, m.resize((size, size), Image.LANCZOS)


NAME, LINE, WHERE = (
    ("Montclair", "State", "University"),
    "Walk it or fly it, right in your browser",
    "jamditis.github.io/campus-explorer",
)
CROSS = (0.4952, 0.4620)  # where the four quarters of the crest meet, share of the tile
SHIELD = (0.1096, 0.0471, 0.8798, 0.9413)  # the shield's own box in the tile
LAND = (
    1.0,
    0.42,
    0.13,
    0.0,
)  # the quartered field falls into the shield: share of the way left at frames 0 to 3


def end_card(w, h, k):
    """k frames after the last hit. The quartered field, with the crest's white ground round it, shrinks in four frames until its quarters
    lie on the shield's own quarters (the crest itself never moves or changes), the name is thrown up line after line like every other word, then nothing moves. Clear of the phone apps' own buttons."""
    img = np.empty((h, w, 3), np.uint8)
    img[:] = RED
    tall = h > w
    if tall:
        W, x0, y, cap, gap = round(w * 0.87), round(w * 0.065), h * 0.345, w * 0.202, w * 0.054
        s, cx, cy, foot, step = round(w * 0.43), round(w * 0.065), round(h * 0.082), h * 0.805, 1.5
    else:
        W, x0, y, cap, gap = round(w * 0.525), round(w * 0.41), h * 0.150, w * 0.088, w * 0.021
        s, cx, cy, foot, step = round(h * 0.52), round(w * 0.065), round(h * 0.150), h * 0.835, 1.45
    for i, t in enumerate(NAME):
        y += cap
        a = k - 3 - i * 2  # line after line, two frames apart: a ruff right after the last hit
        if a >= 0:
            m, base = word_mask(t, W, drum(a, cap, cap * (1.18 if i else 1.06), 2.4))
            img = paste(img, m, x0, round(y - base), WHITE)
        y += gap
    if 0 <= k < 4:  # the field: frame -> shield, and the white ground with it
        e, (a0, b0, a1, b1) = LAND[k], SHIELD
        x1, x2 = (cx + s * a0) * (1 - e), w * e + (cx + s * a1) * (1 - e)
        y1, y2 = (cy + s * b0) * (1 - e), h * e + (cy + s * b1) * (1 - e)
        mx = round(w * 0.5 * e + (cx + s * CROSS[0]) * (1 - e))
        my = round(h * 0.5 * e + (cy + s * CROSS[1]) * (1 - e))
        u, v = (x2 - x1) / (a1 - a0), (y2 - y1) / (b1 - b0)  # the tile's sides now
        if k:
            m = Image.new("L", (w, h), 0)
            X, Y = x1 - a0 * u, y1 - b0 * v
            ImageDraw.Draw(m).rounded_rectangle(
                (X, Y, X + u - 1, Y + v - 1), radius=0.12 * min(u, v), fill=255
            )
            img = paste(img, m, 0, 0, WHITE)
        x1, y1, x2, y2 = (max(0, round(q)) for q in (x1, y1, x2, y2))
        for q, (a, b, c, d) in {
            "tl": (x1, y1, mx, my),
            "tr": (mx, y1, x2, my),
            "bl": (x1, my, mx, y2),
            "br": (mx, my, x2, y2),
        }.items():
            img[b:d, a:c] = FIELD[q]
    out = Image.fromarray(img)
    if k >= 4:
        im, m = crest_tile(s)
        out.paste(im, (cx, cy), m)
    a = min(1, max(0, (k - BEAT) / 4))  # the small lines come one beat after the hit
    if a > 0:
        d = ImageDraw.Draw(out)
        col = tuple(round(RED[c] + (255 - RED[c]) * a) for c in range(3))
        for t, wg in ((LINE, 600), (WHERE, 800)):
            f = ImageFont.truetype(f"{HERE}/fonts/anybody.ttf", 100)
            f.set_variation_by_axes([100, wg])
            px = int(100 * W / f.getlength(t))
            f = ImageFont.truetype(f"{HERE}/fonts/anybody.ttf", px)
            f.set_variation_by_axes([100, wg])
            d.text((x0, foot), t, font=f, fill=col, anchor="ls")
            foot += px * step
    return np.asarray(out)


# ---------------------------------------------------------------- the film: shots.json -> a finished frame
def ease(t, a=1.0):
    return t if a == 1 else t**a


class Film:
    """get(name, i): raw picture i of a shot, uint8 h x w x 3, at the size of the cut or up to 1.3 times larger (shot['over'])"""

    def __init__(self, cut, path=None, get=None, size=None):
        self.plan = json.load(open(path or f"{HERE}/shots.json"))
        self.cut, self.c = cut, self.plan["cuts"][cut]
        self.w, self.h = size or (self.c["width"], self.c["height"])
        self.get = get

    def shot_at(self, n):
        for s in self.c["shots"]:
            if s["from"] <= n < s["from"] + s["frames"]:
                return s
        raise IndexError(n)

    def fit(self, img):
        """a raw picture of another size (scouting stills, or one drawn larger) as a frame"""
        if img.shape[1] == self.w and img.shape[0] == self.h:
            return img
        im = Image.fromarray(img)
        k = max(self.w / im.width, self.h / im.height)
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        x, y = (im.width - self.w) // 2, (im.height - self.h) // 2
        return np.asarray(im.crop((x, y, x + self.w, y + self.h)))

    def raw(self, s, k):
        return self.fit(self.get(s["name"], 0 if s.get("raw", s["frames"]) == 1 else k))

    def picture(self, s, k):
        """the graded picture of a shot with the moves made in finish, without words"""
        f = s.get("finish", {})
        if "quarters" in f:
            q = f["quarters"]  # [[frame, 'tl', shot name or 'flat'], ...]
            pics, flat, pop, since = {}, [], None, 99
            for at, key, what in q:
                if at > k:
                    break
                if what == "flat":
                    flat.append(key)
                else:
                    pics[key] = what
                pop, since = key, k - at
            t = k / (s["frames"] - 1)
            done = {}
            for key, name in pics.items():
                src = next(x for x in self.c["shots"] if x["name"] == name)
                img = self.raw(src, 0)
                if "match" in f:
                    img = self.match(img, f["match"], t)
                done[key] = self.turn(grade(img, src["grade"]), f, t, k)
            base = done.get("tl")
            return quarters({**{x: base for x in QUARTERS}, **done}, flat, pop, since)
        img = self.raw(s, k)
        if f.get("streaks"):
            img = streaks(img, f["streaks"])
        if "match" in f:  # circle on circle, before the grade so that one grade sees one picture
            img = self.match(img, f["match"], k / s["frames"])
        look = s["grade"]
        if s.get("grade2"):  # [look, from frame, to frame]
            name, a, b = s["grade2"]
            q = min(1, max(0, (k - a) / (b - a)))
            look = mix(look, name, q * q * (3 - 2 * q))
        img = grade(img, look)
        if f.get(
            "soft"
        ):  # pale roofs that rush past would flash: bent down while the ground moves fast
            q = f["soft"]
            a, b = q["until"]
            img = soften(img, q["over"], q["cap"], min(1, max(0, (b - k) / (b - a))))
        return self.turn(img, f, k / max(1, s["frames"] - 1), k)

    def match(self, img, m, t):
        return register(
            img,
            m["c"],
            m["r"],
            m.get("C", (0.5, 0.5)),
            m["R"] * (1 + m.get("grow", 0) * t),
            m.get("rot", 0) + m.get("spin", 0) * t,
        )

    def turn(self, img, f, t, k):
        if f.get("side"):
            img = np.roll(img, -round(f["side"] * img.shape[1]), axis=1)
        if f.get("lift"):  # what a panel hides below, the picture gains above
            img = np.roll(img, -round(f["lift"] * img.shape[0]), axis=0)
        z, r = f.get("zoom", (1, 1)), f.get("spin", (0, 0))
        s, rot = z[0] * (z[1] / z[0]) ** t, r[0] + (r[1] - r[0]) * t
        hits = [x for x in f.get("punch", [0]) if x <= k]
        p = punch(k - hits[-1], f.get("size", 0.07)) if hits else 1
        if f.get("rush"):  # speed lines out of the vanishing point: the blur of a fast run
            q = f["rush"]
            return zoom_blur(
                img,
                s * p,
                s * p * (1 + q["amount"]),
                at=(q["at"][0] * self.w, q["at"][1] * self.h),
                n=8,
                rot=0,
            )
        if f.get("blur") and k < len(f["blur"]):  # a crash zoom inside the first frames
            a = f["blur"][k]
            return zoom_blur(img, s * a[0], s * a[1], rot=rot)
        if abs(s * p - 1) < 0.001 and not rot:
            return img
        return zoom(img, max(1.0, s * p) if not rot else s * p, rot=rot)

    def finish(self, n, words=True):
        s = self.shot_at(n)
        k = n - s["from"]
        if s["name"] == "end":
            return end_card(self.w, self.h, k)
        img = self.picture(s, k)
        f = s.get("finish", {})
        for side in ("in", "out"):  # whips round the cut
            if side in f.get("whip", {}):
                axis, sign = f["whip"][side]
                i = k if side == "in" else k - (s["frames"] - 4)
                if 0 <= i < 4:
                    img = whip(img, side, i, axis, sign)
        bolt = None
        if f.get("haze"):
            img, bolt = rain_haze(img, f["haze"])
        if words:
            for w in self.c["words"]:
                if w["from"] <= n < w["to"]:
                    keep = None
                    if bolt is not None:
                        keep = bolt
                    elif w["mode"] == "behind":
                        # the bolt's glow stands before the word: at every size the same cells as in the small cut
                        cell = 2 * max(1, round(self.h / 960)) if s["name"] == "storm" else 2
                        keep = sky_front(
                            img, clean=w.get("clean", 0), clouds=w.get("clouds", False), k=cell
                        )
                    if "count" in w:
                        w = {
                            **w,
                            "text": w["text"].replace(
                                "#", f"{count(n - w['from'], *w['count']):,}"
                            ),
                        }
                    img = draw_word(
                        img if img.flags.writeable else img.copy(), w, n - w["from"], keep=keep
                    )
        return img


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--cut", default="tall")
    a.add_argument("--frame", type=int, required=True)
    a.add_argument("--raws", required=True, help="folder with <shot>_<raw index, 4 digits>.png")
    a.add_argument("--out", required=True)
    o = a.parse_args()
    film = Film(
        o.cut,
        get=lambda name, i: np.asarray(Image.open(f"{o.raws}/{name}_{i:04d}.png").convert("RGB")),
    )
    t = time.time()
    Image.fromarray(film.finish(o.frame)).save(o.out)
    print(f"{o.out} {time.time() - t:.2f} s", file=sys.stderr)


if __name__ == "__main__":
    main()
