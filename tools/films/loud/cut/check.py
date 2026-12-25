#!/usr/bin/env python3
"""Checks a finished film: length, cuts on the plan's frames, hits of the score on the cuts, flicker inside the shots, the flash rule.
check.py [FILM.mp4] [--cut tall]"""

import json
import os
import subprocess
import sys

import numpy as np

R = os.path.dirname(os.path.abspath(__file__))
L = os.path.dirname(R)
sys.path[:0] = [L]
import flash

film = next((a for a in sys.argv[1:] if a.endswith(".mp4")), L + "/rough_loud.mp4")
cut = "wide" if "wide" in sys.argv else "tall"
c = json.load(open(L + "/shots.json"))["cuts"][cut]
W, H = (90, 160) if cut == "tall" else (160, 90)
raw = subprocess.run(
    [
        "ffmpeg",
        "-v",
        "error",
        "-i",
        film,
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
f = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3).astype(np.float32)
print("frames", len(f))
d = np.concatenate([[0], np.abs(f[1:] - f[:-1]).mean((1, 2, 3))])
pcm = np.frombuffer(
    subprocess.run(
        ["ffmpeg", "-v", "error", "-i", film, "-ac", "1", "-ar", "48000", "-f", "f32le", "-"],
        capture_output=True,
        check=True,
    ).stdout,
    np.float32,
)
print("sound", round(len(pcm) / 48000, 3), "s")


def onset(
    n,
):  # the strongest rise of the sound within two frames of frame n, ms from the frame's start
    a = int((n - 2) * 2000)
    s = pcm[max(0, a) : a + 8000]
    h = 96
    e = np.sqrt([np.mean(s[i : i + h] ** 2) + 1e-9 for i in range(0, len(s) - h, h)])
    w = np.convolve(np.diff(e, prepend=e[0]), np.ones(2), "same")
    i = int(np.argmax(w))
    return (i * h + max(0, a)) / 48 - n * 1000 / 24, float(w[i])


print("shot        frame  change  before  after | sound rises, ms from the cut")
for s in c["shots"]:
    n = s["from"]
    if s["frames"] and n:
        o, v = onset(n)
        print(
            f"{s['name']:11} {n:4}  {d[n]:6.1f}  {d[n - 1]:6.1f}  {d[n + 1]:6.1f} | {o:6.0f} ({v:.2f})",
            ""
            if d[n] > max(d[n - 1], d[n + 1]) or s.get("finish", {}).get("whip")
            else "<- not the strongest change",
        )
for s in c[
    "shots"
]:  # flicker: how much brighter or darker a frame is than the mean of its neighbours, away from the hits
    n, m = s["from"], s["frames"]
    if m < 16 or s["name"] in ("end", "roll"):
        continue
    y = f[n : n + m].mean((1, 2, 3))
    k = np.abs(y[1:-1] - (y[:-2] + y[2:]) / 2)
    j = int(k[6:].argmax()) + 6
    print(f"{s['name']:9} flicker median {np.median(k):.2f}, most {k[j]:.2f} at frame {n + j + 1}")
small = np.stack([np.asarray(x) for x in f.reshape(-1, H, W, 3)]).astype(np.uint8)
small = flash.load(film)
print("flash rule", flash.check(small))
