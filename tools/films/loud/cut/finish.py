#!/usr/bin/env python3
"""Finishes the raw pictures of film.py in the look of the film, shot by shot, and joins them with the score.

    finish.py strip [--step 24] [--only a,b] [--frames 1,2,3] [--out F.jpg]    a sheet of finished frames (missing raw pictures: the nearest one)
    finish.py shots [--only a,b] [--jobs 2]                                     WORK/loud/seg/<cut><w>/<shot>.mkv, nearly lossless
    finish.py join  [--out rough_loud.mp4] [--crf 20]                           all shots + score/loud.m4a (copied)
Options for all: --cut tall --w 540 --still 1080. Shots made of one still are moved and graded at the still's size, then taken down: no shimmer, no softness."""

import argparse
import glob
import json
import multiprocessing as mp
import os
import subprocess
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFont

R = os.path.dirname(os.path.abspath(__file__))
L = os.path.dirname(R)
sys.path[:0] = [R, L]
import film as F
import machine
from look import Film

T = F.T


class Rough(Film):
    def __init__(self, cut, w, still):
        c = json.load(open(L + "/shots.json"))["cuts"][cut]
        super().__init__(cut, get=self.load, size=F.size(c, w))
        self.rw, self.still = w, still
        self.big = Film(cut, get=self.load, size=F.size(c, still)) if still != w else None
        self.miss = set()
        self.cache = {}
        self.shots = {s["name"]: s for s in self.c["shots"]}

    def load(self, name, i):
        s = self.shots[name]
        d = F.folder(self.cut, self.still if s["raw"] == 1 else self.rw, s)
        p = f"{d}/{i:04d}.jpg"
        if (d, i) in self.cache:
            return self.cache[d, i]
        if not os.path.exists(p):
            have = sorted(int(os.path.basename(f)[:4]) for f in glob.glob(d + "/*.jpg"))
            if not have:
                self.miss.add(name)
                a = np.full((self.h, self.w, 3), 100, np.uint8)
                return a
            lo, hi = (
                max([x for x in have if x <= i], default=have[0]),
                min([x for x in have if x >= i], default=have[-1]),
            )
            if (
                s.get("between") and hi - lo == 2
            ):  # a slow picture filmed every second frame: the one between is the mean of its neighbours
                return (
                    (
                        np.asarray(Image.open(f"{d}/{lo:04d}.jpg").convert("RGB"), np.uint16)
                        + np.asarray(Image.open(f"{d}/{hi:04d}.jpg").convert("RGB"))
                        + 1
                    )
                    // 2
                ).astype(np.uint8)
            self.miss.add(name)
            p = f"{d}/{(lo if i - lo <= hi - i else hi):04d}.jpg"
        a = np.asarray(Image.open(p).convert("RGB"))
        if s["raw"] == 1:
            self.cache = {k: v for k, v in list(self.cache.items())[-4:]}
            self.cache[d, i] = a
        return a

    def picture(self, s, k):
        if self.big and (s["raw"] == 1 or "quarters" in s.get("finish", {})):
            a = self.big.picture(s, k)
            return np.asarray(Image.fromarray(a).resize((self.w, self.h), Image.LANCZOS))
        return super().picture(s, k)


def shot(a):
    o, name = a
    f = Rough(o.cut, o.w, o.still)
    s = f.shots[name]
    t = time.time()
    d = f"{T}/seg/{o.cut}{o.w}"
    os.makedirs(d, exist_ok=True)
    p = subprocess.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{f.w}x{f.h}",
            "-r",
            "24",
            "-i",
            "-",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-qp",
            "6",
            "-pix_fmt",
            "yuv444p",
            "-threads",
            "1",
            f"{d}/{name}.part.mkv",
        ],
        stdin=subprocess.PIPE,
    )
    for n in range(s["from"], s["from"] + s["frames"]):
        p.stdin.write(np.ascontiguousarray(f.finish(n)).tobytes())
    p.stdin.close()
    p.wait()
    os.replace(f"{d}/{name}.part.mkv", f"{d}/{name}.mkv")
    return (
        f"{name}: {s['frames']} frames, {(time.time() - t) / max(1, s['frames']):.2f} s a frame"
        + (f" MISSING raw of {sorted(f.miss)}" if f.miss else "")
    )


def strip(o):
    f = Rough(o.cut, o.w, o.still)
    names = machine.chosen(o.only, (s["name"] for s in f.c["shots"]))
    fr = o.frames or [
        n
        for s in f.c["shots"]
        if s["frames"] and s["name"] in names
        for n in range(s["from"] + o.phase, s["from"] + s["frames"], o.step)
    ]
    w = o.cell
    h = round(w * f.h / f.w)
    cols = min(len(fr), o.cols)
    im = Image.new("RGB", (cols * (w + 4), -(-len(fr) // cols) * (h + 18)), (16, 16, 18))
    d = ImageDraw.Draw(im)
    ft = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)
    for i, n in enumerate(fr):
        a = Image.fromarray(f.finish(n, words=not o.bare)).resize((w, h), Image.LANCZOS)
        x, y = i % cols * (w + 4), i // cols * (h + 18)
        im.paste(a, (x, y))
        d.text(
            (x + 2, y + h + 2),
            f"{n} {n // 40 + 1}.{n % 40 // 10 + 1} {f.shot_at(n)['name']}",
            font=ft,
            fill=(225, 225, 225),
        )
    im.save(o.out or f"{T}/strip.jpg", quality=90)
    print(o.out or f"{T}/strip.jpg", im.size, "missing", sorted(f.miss))


def join(o):
    f = Rough(o.cut, o.w, o.still)
    d = f"{T}/seg/{o.cut}{o.w}"
    l = [s["name"] for s in f.c["shots"] if s["frames"]]
    open(d + "/list.txt", "w").write("".join(f"file '{d}/{n}.mkv'\n" for n in l))
    out = o.out or f"{L}/rough_loud.mp4"
    subprocess.run(
        [
            "nice",
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            d + "/list.txt",
            "-i",
            L + "/score/loud.m4a",
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            str(o.crf),
            "-pix_fmt",
            "yuv420p",
            "-vf",
            "scale=out_color_matrix=bt709:out_range=tv",
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-r",
            "24",
            "-g",
            "48",
            "-c:a",
            "copy",
            "-movflags",
            "+faststart",
            out,
        ],
        check=True,
    )
    print(out, os.path.getsize(out) / 1e6, "MB")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("what", choices=["strip", "shots", "join"])
    a.add_argument("--cut", default="tall")
    a.add_argument("--w", type=int, default=540)
    a.add_argument("--still", type=int, default=1080)
    a.add_argument("--only")
    a.add_argument("--step", type=int, default=24)
    a.add_argument("--phase", type=int, default=0)
    a.add_argument("--frames", type=lambda v: [int(x) for x in v.split(",")])
    a.add_argument("--out")
    a.add_argument("--cell", type=int, default=176)
    a.add_argument("--cols", type=int, default=10)
    a.add_argument("--bare", action="store_true")
    a.add_argument("--jobs", type=int, default=2)
    a.add_argument("--crf", type=float, default=20)
    o = a.parse_args()
    if o.what == "strip":
        strip(o)
    elif o.what == "join":
        join(o)
    else:
        f = Rough(o.cut, o.w, o.still)
        names = machine.chosen(o.only, (s["name"] for s in f.c["shots"] if s["frames"]))
        with mp.Pool(o.jobs) as p:
            for r in p.imap_unordered(shot, [(o, n) for n in names]):
                print(r, flush=True)
