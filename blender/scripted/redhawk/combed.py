"""The combed mane as one relief: some hundred waving locks laid over each other from the neck to
the face, as the sculptor pressed them into the clay, once as a picture and once as heights.

Both lie on the comb of mane.py: across them runs the number of the line, once round the head, and
up them the way from the face (first row) to the border on the neck.
"""

import functools

import numpy as np
from redhawk import mane, picture

HIGH, WIDE = 256, 1024  # pixels along the comb and round it; the strokes run along it
# how far from the face a lock begins, and how wide and how long it is there, in metres: fine and
# short over the beak, broad on the neck
SIZES = ((0.0, 0.05, 0.14, 0.28), (0.008, 0.012, 0.018, 0.026), (0.042, 0.074, 0.125, 0.150))
APART = (0.27, 0.74)  # from one to the next along the comb and across it, as shares of its size
SWING = 0.20  # how far a lock sways, in widths
SLIM = ((0, 0.2, 0.5, 0.8, 1), (0.05, 0.75, 1, 0.66, 0.0))  # its width from root to tip
CAST = 0.0028  # how far the shade beside a lock reaches


def _scale():
    """How many metres one line and the whole way of the comb measure at each of its places."""
    net = mane.comb()
    across = np.linalg.norm(np.roll(net, -1, axis=0) - net, axis=2)
    across = 0.5 * (across + np.roll(across, 1, axis=0))
    along = np.linalg.norm(np.diff(net, axis=1), axis=2)
    return np.maximum(across, 0.002), along.sum(axis=1)


def _roots(rng):
    """Where the locks begin (line, share of the way) with their widths and lengths, the ones on
    the neck first, for each lies over those behind it."""
    across, long = _scale()
    n, last = len(across), across.shape[1] - 1
    out, row = [], 0.0
    while row < 1.0:
        k = rng.uniform(0, 2)
        while k < n:
            i = int(k) % n
            wide, size = (np.interp(row * long[i], SIZES[0], v) for v in SIZES[1:])
            wide, size = wide * rng.uniform(0.6, 1.4), size * rng.uniform(0.7, 1.3)
            f = row + rng.uniform(-0.45, 0.45) * APART[0] * size / long[i] * (row > 0)
            out.append((k, f, wide, size))
            step = np.interp(np.clip(row, 0, 1) * last, np.arange(last + 1), across[i])
            k += APART[1] * wide / step
        row += APART[0] * np.interp(row * long.mean(), SIZES[0], SIZES[2]) / long.mean()
    return sorted(out, key=lambda lock: -lock[1])


@functools.cache
def _relief():
    """Tone and height of the mane, each (HIGH, WIDE)."""
    rng = np.random.default_rng(29)
    across, long = _scale()
    n, last = len(across), across.shape[1] - 1
    tone, height = np.full((HIGH, WIDE), 0.3), np.zeros((HIGH, WIDE))
    f = (np.arange(HIGH) + 0.5) / HIGH
    for k, start, wide, size in _roots(rng):
        i = int(k) % n
        rows = np.nonzero((f > start - 0.01) & (f < start + size / long[i]))[0]
        if not len(rows):
            continue
        step = np.interp(f[rows] * last, np.arange(last + 1), across[i])[:, None]
        reach = int(np.ceil((0.9 * wide + CAST) / step.min() * WIDE / n)) + 1
        columns = int(k / n * WIDE) + np.arange(-reach, reach + 1)
        x = ((columns + 0.5) / WIDE * n - k)[None] * step
        y = ((f[rows] - start) * long[i])[:, None]
        t = np.clip(y / size, 0, 1)
        turn, bend = rng.uniform(0, 2 * np.pi), rng.uniform(-0.5, 0.5)
        x = x - wide * (SWING * np.sin(6.5 * t + turn) + bend * t * t)
        half = 0.5 * wide * np.interp(t, *SLIM)
        s = x / np.maximum(half, 1e-4)
        inside = half - np.abs(x)
        round_ = np.sqrt(np.clip(1 - s * s, 0, 1))
        # the side toward the crown sees the sky
        up = np.sin(2 * np.pi * k / n)
        own = (0.62 + 0.50 * round_ - 0.24 * up * np.clip(s, -1, 1)) * rng.uniform(0.8, 1.2)
        for at in np.linspace(-0.55, 0.55, max(2, round(wide / 0.006))) + rng.uniform(-0.1, 0.1):
            line = at * half + 0.0012 * np.sin(rng.uniform(7, 12) * t + rng.uniform(0, 6.3))
            ends = np.clip((t - rng.uniform(0, 0.35)) / 0.1, 0, 1) * np.clip((0.97 - t) / 0.1, 0, 1)
            dark, light = picture.groove(x - line, 0.0010)
            own = own * (1 - rng.uniform(0.35, 0.8) * dark * ends) * (1 + 0.5 * light * ends)
        own = (
            own * np.clip(0.45 + 3.2 * t, 0, 1) * (1 - 0.65 * np.exp(-np.maximum(inside, 0) / 9e-4))
        )
        cover = np.clip(inside / np.maximum(step * n / WIDE, 1e-4) + 0.5, 0, 1) * (y >= 0)
        shade = 1 - 0.60 * np.exp(-np.maximum(-inside, 0) / CAST) * np.clip(4 * t, 0, 1)
        spot = np.ix_(rows, columns % WIDE)
        tone[spot] = tone[spot] * shade * (1 - cover) + own * cover
        body = 0.45 * t + (0.30 + 0.55 * round_) * min(wide / 0.022, 1.3)
        height[spot] = height[spot] * (1 - cover) + body * cover
    return tone, height


@functools.cache
def locks():
    """The mane as linear colours (HIGH, WIDE, 3)."""
    tone, _ = _relief()
    y, x = (np.mgrid[:HIGH, :WIDE] + 0.5) / [[[HIGH]], [[WIDE]]]
    tone = tone / tone.mean() * (1 + 0.10 * picture.noise(y, x, (64, 256), 3))
    worn = np.clip(1.1 * (tone - 1.45), 0, 0.5) * np.clip(
        0.5 + picture.noise(y, x, (6, 24), 4), 0, 1
    )
    out = np.array(picture.BRONZE) * tone[..., None]
    return out + (np.array(picture.WORN) - out) * worn[..., None]


def heights(k, f, soft=1):
    """How high the mane stands at lines k and shares f, about 0 to 1, evened out over `soft`
    pixels along the comb and four times as many round it."""
    _, height = _relief()
    for axis, reach in ((0, 2 * soft), (1, 4 * soft)):
        height = np.mean([np.roll(height, d, axis) for d in range(-reach, reach + 1)], axis=0)
    n = mane.number()
    x = np.round(np.asarray(k) / n * WIDE - 0.5).astype(int) % WIDE
    y = np.clip(np.round(np.asarray(f) * HIGH - 0.5).astype(int), 0, HIGH - 1)
    return height[y, x]
