"""check.py FILM.mp4 [tall]: from the finished file itself: length, where the picture cuts against the plan, where the sound hits against the score's report."""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np

D = str(Path(__file__).resolve().parents[1]) + "/"
F = sys.argv[1]
run = lambda *a: subprocess.run(
    ["nice", "ffmpeg", "-nostdin", "-v", "error", "-i", F, *a, "-"], capture_output=True
).stdout
print(
    subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-count_packets",
            "-show_entries",
            "stream=codec_name,profile,pix_fmt,width,height,r_frame_rate,nb_read_packets,duration,bit_rate,color_space:format=size,duration",
            "-of",
            "compact",
            F,
        ],
        capture_output=True,
        text=True,
    ).stdout
)
v = (
    np.frombuffer(
        run("-an", "-vf", "scale=72:54:flags=area", "-f", "rawvideo", "-pix_fmt", "gray"), np.uint8
    )
    .reshape(-1, 54, 72)
    .astype(np.float32)
)
d = np.r_[0, np.abs(np.diff(v, axis=0)).mean((1, 2))]
plan = json.load(open(D + "shots.json"))
plan = (plan["cuts"][sys.argv[2]] if sys.argv[2:] else plan)["shots"]
print(len(v), "frames; darkest", v.mean((1, 2)).argmin(), round(float(v.mean((1, 2)).min()), 1))
cuts = [s["first"] for s in plan if s["first"]]
print("cuts: change at the cut / the most in the 5 frames each side")
for f in cuts:
    w = np.r_[d[f - 5 : f], d[f + 1 : f + 6]]
    print(f, f"{d[f]:.1f}/{w.max():.1f}", "" if d[f] > w.max() else "  <-- no clear cut", end="; ")
big = [i for i in range(1, len(d)) if d[i] > 12 and i not in cuts]
print("\nother big changes", [(i, round(float(d[i]), 1)) for i in big])
R = 48000
a = np.frombuffer(run("-vn", "-ac", "1", "-ar", str(R), "-f", "f32le"), np.float32)
print("sound", len(a) / R, "s, peak", round(float(20 * np.log10(np.abs(a).max())), 2), "dBFS")
h = 240
e = np.sqrt(np.convolve(a**2, np.ones(h) / h, "same"))[::h]
L = 20 * np.log10(e + 1e-5)  # 5 ms steps
print("hit (frame): sound rises, ms after it / picture cuts there")
for x in json.load(open(D + "score/report.json"))["hits"]:
    i = int(x["second"] * R / h)
    lo = max(0, i - 24)
    r = [L[min(len(L) - 1, k + 3)] - L[k] for k in range(lo, min(len(L) - 4, i + 24))]
    k = int(np.argmax(r)) + lo + 1
    print(
        f"{x['frame']:.0f} {(k - i) * 5:+d} ms {max(r):.0f} dB {'cut' if round(x['frame']) in cuts or round(x['frame']) == 0 else '-'} {x['what'][:48]}"
    )
