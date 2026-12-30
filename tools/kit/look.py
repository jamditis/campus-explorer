"""A picture of props without a browser: each at its three levels of detail, from the front, a
corner and behind, beside a figure 1.75 m tall. For checking a form while it is made.

usage: python tools/kit/look.py OUT.png name [name ...] [--lod N] [--close]
"""

import math
import sys

import numpy as np
from build import load, make
from PIL import Image, ImageDraw
from shape import Shape

SUN = np.array([0.5, -0.45, 0.74]) / np.linalg.norm([0.5, -0.45, 0.74])
W, H, SS = 380, 380, 2


def draw(parts, turn, box, person=True):
    """One view: an orthographic camera at `turn` degrees round the prop, 12 degrees up."""
    if person:
        f = Shape()
        wide = max(box[1][1] - box[0][1], box[1][0] - box[0][0]) / 2
        a = math.radians(turn)
        at = (-math.sin(a) * (wide + 0.45), math.cos(a) * (wide + 0.45))
        f.lathe(
            [(0.13, 0), (0.2, 0.9), (0.24, 1.35), (0.1, 1.5), (0.12, 1.62), (0, 1.75)],
            "paint",
            "#b9b4ab",
            10,
            at,
        )
        parts = [*parts, *((k, v) for k, v in f.done().items())]
    a, e = math.radians(turn), math.radians(12)
    out = np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])
    right = np.array([-math.sin(a), math.cos(a), 0])
    up = np.cross(out, right)
    pts = np.concatenate([v[0] for _, v in parts])
    x, y = pts @ right, pts @ up
    k = min(W / (np.ptp(x) + 0.2), H / (np.ptp(y) + 0.2)) * SS
    ox, oy = (x.max() + x.min()) / 2, (y.max() + y.min()) / 2
    w, h = W * SS, H * SS
    img, dep = np.full((h, w, 3), 0.55), np.full((h, w), -1e9)
    img[:] = np.linspace(0.75, 0.45, h)[:, None, None]
    for mat, (p, n, c, f) in parts:
        s = np.stack([(p @ right - ox) * k + w / 2, h / 2 - (p @ up - oy) * k, p @ out], 1)
        lit = 0.42 + 0.75 * np.clip(n @ SUN, 0, 1) + 0.12 * n[:, 2]
        base = {"glass": c * 0 + (0.05, 0.07, 0.09), "leaf": c * 0.9}.get(mat, c)
        shine = {"gloss": 0.5, "glass": 0.8, "paint": 0.06}.get(mat, 0)
        spec = np.clip(n @ ((SUN + out) / np.linalg.norm(SUN + out)), 0, 1) ** 40 * shine
        sky = {"gloss": 0.12, "glass": 0.25}.get(mat, 0) * np.clip(n[:, 2] * 0.5 + 0.5, 0, 1)
        col = base * lit[:, None] + (spec + sky)[:, None]
        for t in f:
            q = s[t]
            d = (q[1, 0] - q[0, 0]) * (q[2, 1] - q[0, 1]) - (q[2, 0] - q[0, 0]) * (
                q[1, 1] - q[0, 1]
            )
            if (
                d >= -1e-9
            ):  # it looks away (y runs down): a hole in the picture shows a face turned inside out
                continue
            lo, hi = np.floor(q[:, :2].min(0)).astype(int), np.ceil(q[:, :2].max(0)).astype(int)
            lo, hi = np.maximum(lo, 0), np.minimum(hi, (w - 1, h - 1))
            if (hi < lo).any():
                continue
            gx, gy = np.meshgrid(
                np.arange(lo[0], hi[0] + 1) + 0.5, np.arange(lo[1], hi[1] + 1) + 0.5
            )
            b = ((gx - q[0, 0]) * (q[2, 1] - q[0, 1]) - (q[2, 0] - q[0, 0]) * (gy - q[0, 1])) / d
            g = ((q[1, 0] - q[0, 0]) * (gy - q[0, 1]) - (gx - q[0, 0]) * (q[1, 1] - q[0, 1])) / d
            i = 1 - b - g
            z = i * q[0, 2] + b * q[1, 2] + g * q[2, 2]
            sl = np.s_[lo[1] : hi[1] + 1, lo[0] : hi[0] + 1]
            hit = (i >= -1e-6) & (b >= -1e-6) & (g >= -1e-6) & (z > dep[sl])
            dep[sl][hit] = z[hit]
            img[sl][hit] = (
                i[..., None] * col[t[0]] + b[..., None] * col[t[1]] + g[..., None] * col[t[2]]
            )[hit]
    img = np.clip(img, 0, 1)
    img = np.where(img <= 0.0031308, img * 12.92, 1.055 * img ** (1 / 2.4) - 0.055)
    return Image.fromarray((img * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)


def main(out, names, lods, person):
    props = load()
    sheet = Image.new("RGB", (W * 4, (H + 16) * len(names) * len(lods)), "white")
    pen, y = ImageDraw.Draw(sheet), 0
    for name in names:
        for lod in lods:
            s = make(props[name], lod)
            parts = list(s.done().items())
            pts = np.concatenate([v[0] for _, v in parts])
            box = pts.min(0), pts.max(0)
            size = " x ".join(f"{v:.2f}" for v in box[1] - box[0])
            most = props[name]["most"][lod]
            text = f"{name} lod {lod}: {s.count()} triangles (most {most}), {size} m"
            print(text)
            pen.text((4, y + 2), text, fill="black")
            for i, turn in enumerate((0, 35, 90, 200)):
                sheet.paste(draw(parts, turn, box, person), (i * W, y + 16))
            y += H + 16
    sheet.save(out)


if __name__ == "__main__":
    a = [v for v in sys.argv[1:] if not v.startswith("--")]
    lods = [0, 1, 2]
    if "--lod" in sys.argv:
        lods = [int(sys.argv[sys.argv.index("--lod") + 1])]
        a.remove(str(lods[0]))
    main(a[0], a[1:], lods, "--close" not in sys.argv)
