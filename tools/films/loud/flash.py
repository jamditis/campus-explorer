# Photosensitive safety of a cut (after WCAG 2.3.1): more than three flashes in a second on a quarter of the picture fails.
# A flash is a pair of opposing changes of relative luminance of 0.1 or more, the darker side under 0.8. A red flash counts the
# same way on the share of saturated red. usage: flash.py FILM.mp4 | folder of frames | frames.npy (n x h x w x 3, uint8)
import glob
import subprocess
import sys

import numpy as np

W, H = 36, 64


def load(p):
    if p.endswith(".npy"):
        return np.load(p)
    if p.endswith((".mp4", ".mov")):
        raw = subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                p,
                "-vf",
                f"scale={W}:{H}:flags=area",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-",
            ],
            capture_output=True,
            check=True,
        ).stdout
        return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
    from PIL import Image

    return np.stack(
        [
            np.asarray(Image.open(f).convert("RGB").resize((W, H), Image.BOX))
            for f in sorted(glob.glob(p + "/*"))
        ]
    )


def swings(v, size):
    """per cell the frames at which the value has turned round by `size`: a turning-point walk"""
    n, c = v.shape
    out = np.zeros((n, c), bool)
    for j in range(c):
        x, d, peak = v[:, j], 0, v[0, j]
        base = peak
        for i in range(1, n):
            y = x[i]
            if d >= 0:
                peak = max(peak, y)
            if d <= 0:
                base = min(base, y)
            if d <= 0 and y - base >= size and base < 0.8:
                out[i, j], d, peak = True, 1, y
            elif d >= 0 and peak - y >= size and y < 0.8:
                out[i, j], d, base = True, -1, y
    return out


def check(f, fps=24):
    a = f.reshape(len(f), -1, 3).astype(np.float32) / 255
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    lum = lin @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    red = (
        np.clip((lin[..., 0] - lin[..., 1] - lin[..., 2]) * 320, 0, None)
        / 320
        * (lin[..., 0] / (lin.sum(-1) + 1e-6) >= 0.8)
    )
    res = {}
    for name, v, size in (("light", lum, 0.1), ("red", red, 20 / 320)):
        t = swings(v, size)
        c = np.cumsum(np.concatenate([np.zeros((1, t.shape[1])), t]), 0)
        win = np.stack([c[min(len(t), i + fps)] - c[i] for i in range(max(1, len(t) - fps + 1))])
        share = (win > 6).mean(1)  # more than three pairs in a second
        i = int(share.argmax())
        res[name] = dict(
            worst_share=round(float(share[i]), 3),
            at_frame=i,
            most_changes_in_a_second=int(np.quantile(win, 0.75, axis=1).max()),
            ok=bool(share[i] < 0.25),
        )
    return res


if __name__ == "__main__":
    r = check(load(sys.argv[1]))
    print(r)
    sys.exit(0 if all(x["ok"] for x in r.values()) else 1)
