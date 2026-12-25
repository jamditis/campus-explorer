"""Finishes the travel film from the filmed pictures: look, words, cards, crest; one segment a shot, then the join with the score.
finish.py [--raw DIR] [--size 720x540] [--shots a,b] [--jobs 2]       writes SEG/<shot>.mkv (nearly lossless) for the shots named, or all
finish.py --strip N OUT.jpg                                           a strip of every N-th finished frame instead
finish.py --join OUT.mp4 [--rate 2780 | --crf 20]                                   all segments and the score to one film
With CUT=tall the vertical film: --size 1080x1920, and folders of its own."""

import argparse
import os
import subprocess
import sys
import time

R0 = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [R0, os.path.dirname(R0), os.path.dirname(os.path.dirname(R0))]
import machine

os.environ.setdefault("OMP_NUM_THREADS", "1")
from multiprocessing import Pool

import cv2
import numpy as np

cv2.setNumThreads(1)
import film
import frames as R
import look as K
from film import PLAN, SHOTS, D

A = None


def out(f):
    film.model_frame = lambda s, f, folder=None: R.model(s, f, A.raw)
    im = film.frame(f)
    w, h = map(int, A.size.split("x"))
    if (w, h) != (film.W, film.H):
        im = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)
    return (np.clip(im, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes()


def main():
    global A
    folder = machine.WORK + ("/travel_tall/" if K.TALL else "/travel/")
    p = argparse.ArgumentParser()
    p.add_argument("--raw", default=folder + "raw")
    p.add_argument("--seg", default=folder + "seg")
    p.add_argument("--size", default="720x540")
    p.add_argument("--shots", default="")
    p.add_argument("--jobs", type=int, default=2)
    p.add_argument("--strip", nargs=2)
    p.add_argument("--join")
    p.add_argument("--crf", default="")
    p.add_argument("--rate", default="2780")
    p.add_argument("--cols", type=int, default=8)
    p.add_argument("--frames", default="")
    A = p.parse_args()
    W, H = map(int, A.size.split("x"))
    names = machine.chosen(A.shots, (s["name"] for s in SHOTS))
    if A.join:
        L = A.seg + "/list.txt"
        open(L, "w").write("".join(f"file '{A.seg}/{s['name']}.mkv'\n" for s in SHOTS))
        base = [
            "nice",
            "-n",
            "10",
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            L,
        ]
        v = [
            "-vf",
            "scale=in_color_matrix=bt709:out_color_matrix=bt709:in_range=tv:out_range=tv,format=yuv420p",
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-profile:v",
            "high",
            "-r",
            "24",
            "-g",
            "48",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-colorspace",
            "bt709",
            "-color_range",
            "tv",
        ]
        if A.crf:
            subprocess.run(
                [
                    *base,
                    "-i",
                    D + "score/travel.m4a",
                    "-map",
                    "0:v",
                    "-map",
                    "1:a",
                    *v,
                    "-crf",
                    A.crf,
                    "-c:a",
                    "copy",
                    "-movflags",
                    "+faststart",
                    A.join,
                ],
                check=True,
            )
            return
        q = [
            "-b:v",
            A.rate + "k",
            "-maxrate",
            str(int(int(A.rate) * 1.8)) + "k",
            "-bufsize",
            str(int(int(A.rate) * 3)) + "k",
            "-passlogfile",
            A.seg + "/pass",
        ]  # two passes: the grain costs so much that the size, not the crf, is the limit
        subprocess.run([*base, *v, *q, "-pass", "1", "-an", "-f", "null", "-"], check=True)
        subprocess.run(
            [
                *base,
                "-i",
                D + "score/travel.m4a",
                "-map",
                "0:v",
                "-map",
                "1:a",
                *v,
                *q,
                "-pass",
                "2",
                "-c:a",
                "copy",
                "-movflags",
                "+faststart",
                A.join,
            ],
            check=True,
        )
        return
    if A.strip:
        n = int(A.strip[0])
        fs = (
            [int(x) for x in A.frames.split(",")]
            if A.frames
            else [
                f for s in SHOTS if s["name"] in names for f in range(s["first"], s["last"] + 1, n)
            ]
        )
        with Pool(A.jobs) as P:
            ims = P.map(out, fs, 2)
        c = A.cols
        w, h = W // 2, H // 2
        g = np.zeros((-(-len(fs) // c) * h, c * w, 3), np.uint8)
        for i, b in enumerate(ims):
            t = cv2.resize(
                np.frombuffer(b, np.uint8).reshape(H, W, 3), (w, h), interpolation=cv2.INTER_AREA
            )
            cv2.putText(t, str(fs[i]), (6, h - 8), 0, 0.5, (255, 255, 0), 1, cv2.LINE_AA)
            g[i // c * h : (i // c + 1) * h, i % c * w : (i % c + 1) * w] = t
        cv2.imwrite(A.strip[1], g[..., ::-1], [1, 88])
        print(g.shape)
        return
    os.makedirs(A.seg, exist_ok=True)
    for s in SHOTS:
        if s["name"] not in names:
            continue
        t = time.time()
        o = f"{A.seg}/{s['name']}.mkv"
        e = subprocess.Popen(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-y",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-s",
                A.size,
                "-r",
                "24",
                "-i",
                "-",
                "-vf",
                "scale=out_color_matrix=bt709:out_range=tv",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "11",
                "-pix_fmt",
                "yuv444p",
                "-colorspace",
                "bt709",
                "-color_range",
                "tv",
                o,
            ],
            stdin=subprocess.PIPE,
        )
        with Pool(A.jobs) as P:
            fs = list(range(s["first"], s["last"] + 1))
            held = (
                lambda f: f > s["first"]
                and K.picture(f) == K.picture(f - 1)
                and 8 < f < PLAN["frames"] - 20
                and not any(l - 9 <= f <= l + 34 for l in PLAN["leaks"])
            )  # the same picture stands two film frames: no need to make it twice
            todo = P.imap(out, [f for f in fs if not held(f)], 3)
            b = None
            for f in fs:
                b = b if held(f) else next(todo)
                e.stdin.write(b)
        e.stdin.close()
        assert e.wait() == 0
        print(
            f"{s['name']}: {s['frames']} frames, {(time.time() - t) / s['frames']:.2f} s a frame, {os.path.getsize(o) / 1e6:.1f} MB",
            flush=True,
        )


if __name__ == "__main__":
    main()
