#!/usr/bin/env python3
"""The end card of the tall "Night drive": crest, name and line stand one under the other in the sky over the mast, and light up as a road sign does.

    from cards import end_card
    out = end_card(graded, frame)     # graded: (1920, 1080, 3) 0..1 from look.finish; frame: number in the film (0-1215)

Typeface: Overpass and Overpass Mono (SIL Open Font License 1.1), drawn after the letters of American road signs.
The crest is laid on after everything else and is never graded, tilted or recoloured: a white tile with round corners.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import machine
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter

HERE = Path(__file__).resolve().parent
F32 = np.float32
START, SWEEP, ADDRESS = 1096, (1100, 1148), 1136  # bar 18, b1.5; the passing headlights; bar 18, b4
WARM, AMBER, ICE = (1.00, 0.97, 0.90), (1.00, 0.72, 0.36), (0.72, 0.92, 0.96)
LINES = [  # text, font, size, baseline, colour once lit, comes with: pixels of a picture 1080 wide, each line in the middle
    ("Montclair State", "overpass-300", 126, 664, WARM, START),
    ("University", "overpass-300", 126, 794, WARM, START),
    ("The campus in 3D, open all night", "overpass-300", 61, 916, AMBER, START),
    ("jamditis.github.io/campus-explorer", "overpass-mono-400", 44, 1004, ICE, ADDRESS),
]
SIDE, TOP, MID = 248, 270, 640  # the crest's tile; the height the headlights shine at


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


_c = {}


def art(w, h):
    if (w, h) in _c:
        return _c[w, h]
    k = w / 1080
    masks = []
    for text, font, size, base, col, when in LINES:
        im = Image.new("L", (w * 2, h * 2), 0)
        f = ImageFont.truetype(str(HERE / f"fonts/{font}.ttf"), round(size * k * 2))
        d = ImageDraw.Draw(im)
        track = 0.010 * size * k * 2
        x = w - (d.textlength(text, font=f) + track * (len(text) - 1)) / 2
        assert x > 0.06 * w * 2, text
        for i, ch in enumerate(text):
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
                when,
            )
        )
    bead = gaussian_filter(np.random.default_rng(8).random((h, w)).astype(F32), 0.7)
    bead = np.clip(
        1 + (bead - bead.mean()) / bead.std() * 0.05, 0.8, 1.2
    )  # the glass beads of a road sign
    n = round(SIDE * k)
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
    if frame < START - 12:
        return img
    h, w = img.shape[:2]
    k = w / 1080
    masks, bead, crest, tile = art(w, h)
    xx = np.arange(w, dtype=F32)[None, :]
    yy = np.arange(h, dtype=F32)[:, None]
    dim = 1 - 0.42 * smooth(START - 12, START + 40, frame)
    sky = smooth(1240 * k, 1000 * k, yy)  # the sky goes darker behind the words, mast and city stay
    lin = np.power(np.clip(img, 0, 1), 2.2) * (1 - (1 - dim**2.2) * sky)[..., None]
    a, b = SWEEP
    t = (frame - a) / (b - a)
    head = (-320 + t * 1900) * k  # where the beam stands
    lean = (yy - MID * k) * 0.30
    on = -0.2 < t < 1.3
    beam = np.exp(-(((xx - head - lean) / (170 * k)) ** 2)) if on else np.zeros((1, w), F32)
    passed = smooth(40 * k, -260 * k, xx - head - lean) if t < 1.3 else np.ones((1, w), F32)
    glow = np.zeros((h, w, 3), F32)
    for m, col, when in masks:
        if when == START:
            come = smooth(START, START + 12, frame)
            level = 0.045 + 0.83 * passed + 2.2 * beam
        else:
            come = smooth(when, when + 16, frame)
            level = np.full((1, w), 0.80, F32)
        lit = m * level * bead * come
        lin = lin * (1 - m * come * 0.9)[..., None] + lit[..., None] * col
        glow += (lit * np.clip(level - 0.5, 0, 3))[..., None] * col
    g = gaussian_filter(glow[::2, ::2], (6 * k, 6 * k, 0))
    g2 = gaussian_filter(glow[::4, ::4], (11 * k, 11 * k, 0))
    up = lambda q: np.stack(
        [np.asarray(Image.fromarray(q[..., c]).resize((w, h), Image.BILINEAR)) for c in range(3)],
        -1,
    )
    lin = lin + 0.16 * up(g) + 0.22 * up(g2)
    lin = lin + (beam * np.exp(-(((yy - MID * k) / (420 * k)) ** 2)) * 0.030)[..., None] * np.array(
        [1, 0.86, 0.62], F32
    )
    out = Image.fromarray((np.power(np.clip(lin, 0, 1), 1 / 2.2) * 255 + 0.5).astype(np.uint8))
    s = smooth(
        START, START + 14, frame
    )  # the crest comes with the first light, whole and unchanged
    if s > 0:
        out.paste(crest, ((w - crest.width) // 2, round(TOP * k)), tile.point(lambda v: int(v * s)))
    return np.asarray(out).astype(F32) / 255
