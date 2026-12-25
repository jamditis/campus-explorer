#!/usr/bin/env python3
"""The end card of "night": the name stands in the sky beside the tower and lights up as a road sign does.

    from cards import end_card
    out = end_card(graded, frame)     # graded: (804, 1920, 3) 0..1 from look.finish; frame: number in the film (0-1215)

Typeface: Overpass and Overpass Mono (SIL Open Font License 1.1), drawn after the letters of American road signs.
The crest is laid on after everything else and is never graded, tilted or recoloured: a white tile with round corners.
"""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import machine
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter

HERE = Path(__file__).resolve().parent
F32 = np.float32
START, SWEEP, ADDRESS = 1096, (1100, 1148), 1136  # bar 18, b1.5; the passing headlights; bar 18, b4
LINES = [  # text, font, size, top of the letters' line (baseline), colour once lit
    ("Montclair State University", "overpass-300", 84, 192, (1.00, 0.97, 0.90)),
    ("The campus in 3D, open all night", "overpass-300", 49, 266, (1.00, 0.72, 0.36)),
    ("jamditis.github.io/campus-explorer", "overpass-mono-400", 40, 342, (0.72, 0.92, 0.96)),
]
CREST = (566, 116, 236)  # left, top, side of the tile
TEXT_X = 838


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


_c = {}


def art(w, h):
    if (w, h) in _c:
        return _c[w, h]
    k = h / 804
    masks = []
    for text, font, size, base, col in LINES:
        im = Image.new("L", (w * 2, h * 2), 0)
        f = ImageFont.truetype(str(HERE / f"fonts/{font}.ttf"), round(size * k * 2))
        d = ImageDraw.Draw(im)
        x = TEXT_X * k * 2
        track = 0.012 * size * k * 2
        for i, ch in enumerate(text):  # the font's own kerning, a little open
            d.text(
                (
                    x + d.textlength(text[: i + 1], font=f) - d.textlength(ch, font=f) + track * i,
                    base * k * 2,
                ),
                ch,
                font=f,
                fill=255,
                anchor="ls",
            )
        masks.append(
            (
                np.asarray(im.resize((w, h), Image.LANCZOS)).astype(F32) / 255,
                np.array(col, F32),
                base,
            )
        )
    bead = np.random.default_rng(8).random((h, w)).astype(F32)
    bead = gaussian_filter(bead, 0.7)
    bead = np.clip(
        1 + (bead - bead.mean()) / bead.std() * 0.05, 0.8, 1.2
    )  # the glass beads of a road sign
    n = round(CREST[2] * k)
    s = 4
    tile = Image.new("L", (n * s, n * s), 0)
    ImageDraw.Draw(tile).rounded_rectangle(
        (0, 0, n * s - 1, n * s - 1), radius=round(0.12 * n * s), fill=255
    )
    tile = tile.resize((n, n), Image.LANCZOS)
    pad = round(0.07 * n)
    crest = Image.new("RGB", (n, n), (255, 255, 255))
    crest.paste(
        Image.open(machine.crest()).resize((n - 2 * pad, n - 2 * pad), Image.LANCZOS), (pad, pad)
    )
    _c[w, h] = masks, bead, crest, tile
    return _c[w, h]


def end_card(img, frame):
    h, w = img.shape[:2]
    k = h / 804
    masks, bead, crest, tile = art(w, h)
    if frame < START - 12:
        return img
    dim = 1 - 0.42 * smooth(START - 12, START + 40, frame)
    xx = np.arange(w, dtype=F32)[None, :]
    yy = np.arange(h, dtype=F32)[:, None]
    sky = smooth(470 * k, 380 * k, yy) * smooth(
        480 * k, 760 * k, xx
    )  # the sky goes darker behind the words, the city stays
    lin = np.power(np.clip(img, 0, 1), 2.2) * (1 - (1 - dim**2.2) * sky)[..., None]
    a, b = SWEEP
    t = (frame - a) / (b - a)
    head = (CREST[0] - 300 + t * (w / k - CREST[0] + 900)) * k  # where the beam stands
    beam = (
        np.exp(-(((xx - head - (yy - 230 * k) * 0.25) / (170 * k)) ** 2))
        if -0.2 < t < 1.3
        else np.zeros((1, w), F32)
    )
    passed = smooth(head + 40 * k, head - 260 * k, xx) if t < 1.3 else np.ones((1, w), F32)
    glow = np.zeros((h, w, 3), F32)
    for i, (m, col, base) in enumerate(masks):
        come = smooth(START, START + 12, frame) if i < 2 else smooth(ADDRESS, ADDRESS + 16, frame)
        level = (0.045 + 0.83 * passed + 2.2 * beam) if i < 2 else (0.80 * np.ones((1, w), F32))
        lit = m * level * bead * come
        lin = lin * (1 - m * come * 0.9)[..., None] + lit[..., None] * col
        glow += (lit * np.clip(level - 0.5, 0, 3))[..., None] * col
    g = np.asarray(gaussian_filter(glow[::2, ::2], (5 * k, 5 * k, 0)))
    g2 = gaussian_filter(glow[::4, ::4], (9 * k, 9 * k, 0))
    up = lambda q: np.stack(
        [np.asarray(Image.fromarray(q[..., c]).resize((w, h), Image.BILINEAR)) for c in range(3)],
        -1,
    )
    lin = lin + 0.16 * up(g) + 0.22 * up(g2)
    haze = beam * np.exp(-(((yy - 230 * k) / (210 * k)) ** 2)) * 0.030
    lin = lin + haze[..., None] * np.array([1, 0.86, 0.62], F32)
    out = Image.fromarray(
        (
            np.power(np.clip(1 - np.exp(-lin * 1.0) if False else lin, 0, 1), 1 / 2.2) * 255 + 0.5
        ).astype(np.uint8)
    )
    s = smooth(
        START, START + 14, frame
    )  # the crest comes with the first light of the beam, whole and unchanged
    if s > 0:
        out.paste(
            crest, (round(CREST[0] * k), round(CREST[1] * k)), tile.point(lambda v: int(v * s))
        )
    return np.asarray(out).astype(F32) / 255


if __name__ == "__main__":
    src = (
        np.asarray(
            Image.open(sys.argv[1]).convert("RGB").resize((1920, 804), Image.LANCZOS)
        ).astype(F32)
        / 255
    )
    for f in map(int, sys.argv[3:]):
        Image.fromarray((end_card(src, f) * 255).astype(np.uint8)).save(
            f"{sys.argv[2]}_{f}.jpg", quality=93
        )
