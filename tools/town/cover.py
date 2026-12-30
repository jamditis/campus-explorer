"""What covers the ground between the streets and the houses: lawn, or something paved (drives,
yards, terraces). Told by the scan's brightness, which has no shade, and the aerial's colour, with
the map's own lawns and streets as the examples. Needs numpy, scipy and shapely."""

import json

import numpy as np
import shapely
from PIL import Image
from scipy.ndimage import (
    binary_opening,
    gaussian_filter,
    median_filter,
    percentile_filter,
    uniform_filter,
)
from shapely.ops import unary_union

STEP = 0.5
Image.MAX_IMAGE_PIXELS = None


def aerial(folder, origin, bounds):
    """The aerial's colours on STEP cells, row 0 in the south: [rows, columns, 3], 0 to 1. Every
    `*/ortho2020.png` of the evidence folder is a piece of it."""
    nx, ny = (round((bounds[k + 2] - bounds[k]) / STEP) for k in (0, 1))
    out = np.zeros((ny, nx, 3), "f4")
    for about in sorted(folder.glob("*/ortho2020.json")):
        w = json.loads(about.read_text())
        im = Image.open(about.with_suffix(".png")).convert("RGB")
        size = [round((w[a] - w[b]) / STEP) for a, b in (("x1", "x0"), ("y1", "y0"))]
        a = np.asarray(im.resize(size, Image.BOX), "f4")[::-1] / 255
        i, j = round((w["x0"] - origin[0] - bounds[0]) / STEP), round(
            (w["y0"] - origin[1] - bounds[1]) / STEP)  # fmt: skip
        i0, j0, i1, j1 = max(0, i), max(0, j), min(nx, i + size[0]), min(ny, j + size[1])
        if i1 > i0 and j1 > j0:
            out[j0:j1, i0:i1] = a[j0 - j : j1 - j, i0 - i : i1 - i]
    return out


def brightness(x, y, value, bounds, pieces=None, step=STEP):
    """The mean brightness of the ground's returns per cell, bare cells from round about.
    `pieces`: in how many returns each pulse came back. A tree splits the pulse and only ever
    weakens it, so where many pulses are split, the strongest returns round a cell count."""
    nx, ny = (round((bounds[k + 2] - bounds[k]) / step) for k in (0, 1))
    i, j = ((x - bounds[0]) / step).astype(int), ((y - bounds[1]) / step).astype(int)
    m = (i >= 0) & (j >= 0) & (i < nx) & (j < ny)
    n, total = np.zeros((ny, nx)), np.zeros((ny, nx))
    np.add.at(n, (j[m], i[m]), 1)
    np.add.at(total, (j[m], i[m]), value[m])
    out = np.full((ny, nx), np.nan)
    for sigma in (0.6, 1.5, 5):
        w, t = gaussian_filter(n, sigma), gaussian_filter(total, sigma)
        out = np.where(np.isnan(out) & (w > 1e-3), t / np.maximum(w, 1e-3), out)
    if pieces is not None:
        split, top = np.zeros((ny, nx)), np.zeros((ny, nx))
        np.add.at(split, (j[m], i[m]), pieces[m] > 1)
        np.maximum.at(top, (j[m], i[m]), value[m] * np.clip(pieces[m], 1, 3))
        share = gaussian_filter(split, 1.5) / np.maximum(gaussian_filter(n, 1.5), 1e-3)
        under = np.clip((share - 0.08) / 0.2, 0, 1)
        out = out + under * np.maximum(percentile_filter(top, 75, 5) - out, 0)
    return np.nan_to_num(out, nan=float(np.nanmedian(out)))


def cells(shape, bounds):
    """The cells whose middle a shape holds."""
    nx, ny = (round((bounds[k + 2] - bounds[k]) / STEP) for k in (0, 1))
    xs = bounds[0] + (np.arange(nx) + 0.5) * STEP
    ys = bounds[1] + (np.arange(ny) + 0.5) * STEP
    out = np.zeros((ny, nx), bool)
    for g in getattr(shape, "geoms", [shape]):
        if g.is_empty:
            continue
        x0, y0, x1, y1 = g.bounds
        i = slice(*np.searchsorted(xs, (x0, x1)))
        j = slice(*np.searchsorted(ys, (y0, y1)))
        shapely.prepare(g)
        out[j, i] |= shapely.contains_xy(g, xs[i], ys[j][:, None])
    return out


def paved(colour, bright, hard, soft):
    """How surely each cell is paved, 0 to 1: a line through the features, fitted to the cells that
    the map knows (`hard`, `soft`)."""
    r, g, b = (gaussian_filter(colour[..., k], 0.7) for k in range(3))
    light = r + g + b + 0.05
    green = (2 * g - r - b) / light
    dark = np.clip((0.55 - light) / 0.35, 0, 1)  # shade: there the colour says little
    rough = np.sqrt(np.maximum(uniform_filter(light**2, 5) - uniform_filter(light, 5) ** 2, 0))
    ink = np.log(np.maximum(bright, 1))
    rows = [ink, ink**2 / 10, green * (1 - dark), light * (1 - dark), (r - b) / light * (1 - dark),
            rough, dark, np.ones_like(r)]  # fmt: skip
    f = np.stack([a.astype("f8") for a in rows], -1)
    a, c = f[hard], f[soft]
    n = min(len(a), len(c), 60000)
    pick = np.random.default_rng(5)
    a, c = a[pick.choice(len(a), n, False)], c[pick.choice(len(c), n, False)]
    k = np.linalg.lstsq(np.r_[a, c], np.r_[np.ones(n), np.zeros(n)], rcond=None)[0]
    print("paved: known right", round(float((a @ k > 0.5).mean()), 3),
          round(float((c @ k < 0.5).mean()), 3))  # fmt: skip
    return np.clip(f @ k, 0, 1)


def shapes_of(mask, bounds, least=10.0, slim=0.55):
    """The outlines of a mask's areas."""
    rows = []
    for j, row in enumerate(mask):
        d = np.flatnonzero(np.diff(np.r_[False, row, False]))
        y = bounds[1] + j * STEP
        x = bounds[0] + d * STEP
        rows.append(shapely.box(x[::2], y - 0.01, x[1::2], y + STEP + 0.01))
    q = unary_union(np.concatenate(rows))
    q = q.buffer(0.35).buffer(-0.7).buffer(0.35).simplify(slim)
    keep = [g for g in getattr(q, "geoms", [q]) if g.area > least]
    return unary_union(keep).buffer(0)


def drives(score, known):
    """The paved cells outside of what the map knows, without single dots."""
    m = median_filter(score, 5) > 0.55
    return binary_opening(m & ~known, np.ones((4, 4)))
