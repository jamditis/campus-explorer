"""Do picture and score meet? sync.py FILM.mp4: decodes both from the finished file, prints for each named hit the frame where the sound rises most and the frame where the picture changes most, within 8 frames."""

import subprocess
import sys

import numpy as np

p = sys.argv[1]
R = 48000
N = 1216
a = np.frombuffer(
    subprocess.run(
        ["ffmpeg", "-v", "error", "-i", p, "-vn", "-ac", "1", "-ar", str(R), "-f", "f32le", "-"],
        capture_output=True,
    ).stdout,
    np.float32,
)
v = (
    np.frombuffer(
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                p,
                "-an",
                "-vf",
                "scale=120:50",
                "-pix_fmt",
                "gray",
                "-f",
                "rawvideo",
                "-",
            ],
            capture_output=True,
        ).stdout,
        np.uint8,
    )
    .reshape(-1, 50, 120)
    .astype(float)
)
print("frames", len(v), "sound", round(len(a) / R, 3), "s")
s = R // 24
e = np.array(
    [np.sqrt((a[max(0, int(f * s)) : int(f * s) + s] ** 2).mean() + 1e-12) for f in range(N)]
)
hi = np.diff(a, prepend=0)
h = np.array([np.sqrt((hi[int(f * s) : int(f * s) + s] ** 2).mean() + 1e-12) for f in range(N)])
rise = np.maximum(
    np.diff(np.log(e), prepend=np.log(e[0])), np.diff(np.log(h), prepend=np.log(h[0]))
)
d = np.abs(np.diff(v, axis=0, prepend=v[:1])).mean((1, 2))
for f, n in [
    (32, "low note"),
    (128, "wiper cut"),
    (256, "cut, lead"),
    (320, "cut"),
    (384, "wiper"),
    (448, "wiper cut"),
    (512, "cut, train"),
    (544, "horn"),
    (576, "cut, wiper"),
    (640, "cut, drums"),
    (704, "cut"),
    (768, "cut, lift, lamp"),
    (816, "lamp"),
    (864, "lightning"),
    (896, "cut, rain stops"),
    (912, "wiper back"),
    (928, "drop"),
    (944, "drop"),
    (960, "cut, stars"),
    (1008, "lamp"),
    (1024, "open ninth"),
    (1056, "lamp"),
    (1096, "words"),
    (1104, "sweep"),
]:
    q = range(max(1, f - 8), min(N, f + 9))
    i = max(q, key=lambda x: rise[x])
    j = max(q, key=lambda x: d[x])
    print(
        f"{f:5} {n:18} sound {i:5} ({rise[i]:.2f})  picture {j:5} ({d[j]:.1f}, before {np.median(d[max(0, f - 12) : f - 2]):.1f})"
    )
