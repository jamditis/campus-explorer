#!/usr/bin/env python3
"""The look of "night" over the filmed frames, and the film.

    finish.py grade [--w 960] [--only a,b] [--frames 10,20] [--follow] [--jobs 2] [--again] [--pack]   raw -> WORK/night/<W>/fin/NNNN.jpg
    finish.py join  [--w 960] [--step 1] --out FILE.mp4 [--crf 20]        frames with the score -> film
    finish.py strip [--w 960] --out FILE.jpg --frames 10,20,...  [--cols 6] [--tile 480]

Every finished frame is a function of its number, the raw pictures and the plan. `--follow`: wait for frames that are still being filmed."""

import argparse
import importlib
import os
import subprocess
import sys
import time

for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[k] = "1"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from multiprocessing import Pool

import cuts
import film as rough
import machine
import numpy as np
from PIL import Image, ImageDraw, ImageFont

N, H = rough.N, rough.H
HALVES = "--halves" in sys.argv  # make every second frame from its neighbours
_ = {}


def setup(w):
    if not _:
        import look

        cards = importlib.import_module(cuts.CARDS)

        P, C = rough.plan(), rough.cams()
        _.update(
            look=look,
            cards=cards,
            P=P,
            C=C,
            dirs={s["name"]: rough.folder(w, rough.job_shot(s, C)) for s in P["shots"]},
            w=w,
            h=cuts.height(w),
        )
    return _


def shot_of(P, f):
    return next(s for s in P["shots"] if s["first"] <= f < s["first"] + s["frames"])


def raw(s, f):
    """Colour, depth, this camera, the next. A frame that was not filmed is made from the two beside it (between.py)."""
    if not filmed(s, f):
        from between import between

        (a, da, ca, _x), (b, db, cb, _y) = raw(s, f - 1), raw(s, f + 1)
        c = _["C"][s["name"]]
        n = f - s["first"]
        h, w = da.shape
        im, d = between(
            (np.asarray(a, np.float32) / 255, da, ca),
            (np.asarray(b, np.float32) / 255, db, cb),
            c[n],
            w,
            h,
        )
        return im, d, c[n], c[n + 1]
    d = f"{_['dirs'][s['name']]}/{f:04d}"
    im = np.asarray(Image.open(d + ".png").convert("RGB"))
    depth = _["look"].read_depth(d + ".d.png", im.shape[1], im.shape[0])
    c = _["C"][s["name"]]
    n = f - s["first"]
    return im, depth, c[n], c[n + 1]


def filmed(s, f):
    return os.path.exists(f"{_['dirs'][s['name']]}/{f:04d}.png")


def have(s, f):
    return filmed(s, f) or (HALVES and filmed(s, f - 1) and filmed(s, f + 1))


def needs(f):
    s = shot_of(_["P"], f)
    a = [(s, f)]
    i = _["P"]["shots"].index(s)
    if s.get("cut") == "wiper" and f - s["first"] < 12:
        a.append((_["P"]["shots"][i - 1], f))
    return a


def one(f):
    look, cards, P = _["look"], _["cards"], _["P"]
    s = shot_of(P, f)
    L = look.animate(s, f, dict(s["grade"]))
    full = lambda q: {**look.LOOKS[q.get("base", "rain")], **q}
    got = needs(f)
    im, d, a, b = raw(s, f)
    if (
        len(got) > 1
    ):  # the blade brings this picture in: the one before it goes on moving on its other side
        o = got[1][0]
        io, do, ao, bo = raw(o, f)
        LO = look.animate(o, f, dict(o["grade"]))
        new = look.scene(im, d, a, b, full(L))
        LO = {**LO, "seed": L["seed"], "glass": max(LO["glass"], L["glass"])}
        out = look.finish(
            io, do, ao, bo, LO, f, s["wipes"], other=new * 2 ** (full(L)["gain"] - full(LO)["gain"])
        )
    else:
        out = look.finish(im, d, a, b, L, f, s["wipes"])
    out = look.fades(out, s, f)
    if f >= 1084:
        out = cards.end_card(out, f)
    return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)


def work(a):
    f, w, dst, q = a
    setup(w)
    t = time.time()
    im = one(f)
    Image.fromarray(im).save(dst + ".part", "JPEG", quality=q, subsampling=0)
    os.replace(dst + ".part", dst)
    return f, time.time() - t


def grade(o):
    setup(o.w)
    P = _["P"]
    fin = o.fin or f"{rough.T}/{o.w}/fin"
    os.makedirs(fin, exist_ok=True)
    names = machine.chosen(o.only, (s["name"] for s in P["shots"]))
    fr = o.frames or [
        f
        for s in P["shots"]
        if s["name"] in names
        for f in range(s["first"], s["first"] + s["frames"])
    ]
    left = [f for f in fr if o.again or not os.path.exists(f"{fin}/{f:04d}.jpg")]
    n = 0
    t0 = time.time()
    with Pool(o.jobs, setup, (o.w,)) as pool:
        while left:
            go = [f for f in left if all(have(*q) for q in needs(f))]
            left = [f for f in left if f not in set(go)]
            for f, t in pool.imap_unordered(
                work, [(f, o.w, f"{fin}/{f:04d}.jpg", o.q) for f in go], chunksize=2
            ):
                n += 1
                if n % 32 == 0:
                    print(
                        time.strftime("%H:%M:%S", time.gmtime()),
                        f"{n} finished, frame {f}, {t:.2f} s each, {(time.time() - t0) / n:.2f} s a frame",
                        flush=True,
                    )
            if left and not o.follow:
                print(len(left), "frames not filmed yet, first", left[0])
                break
            if left:
                time.sleep(5)
    print("finished", n, f"{time.time() - t0:.0f} s", flush=True)


def join(o):
    fin = o.fin or f"{rough.T}/{o.w}/fin"
    lst = f"{rough.T}/{o.w}/list.txt"
    miss = 0
    with open(lst, "w") as g:
        last = None
        for f in range(1216):
            p = f"{fin}/{f:04d}.jpg"
            if not os.path.exists(p):
                miss += 1
                p = last
            g.write(f"file '{p}'\nduration {1 / 24:.10f}\n")
            last = p
    print("missing frames held:", miss)
    subprocess.check_call(
        [
            "nice",
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-r",
            "24",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            lst,
            "-i",
            N + "/score/night.m4a",
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-vf",
            "scale=out_color_matrix=bt709:out_range=tv:flags=bicubic+accurate_rnd+full_chroma_int+full_chroma_inp,format=yuv420p",
            "-r",
            "24",
            "-frames:v",
            "1216",
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            str(o.crf),
            "-tune",
            "grain" if o.grain else "film",
            "-profile:v",
            "high",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-colorspace",
            "bt709",
            "-g",
            "48",
            "-c:a",
            "copy",
            "-movflags",
            "+faststart",
            o.out,
        ]
    )
    print(o.out, os.path.getsize(o.out) / 1e6, "MB")


def strip(o):
    fin = o.fin or f"{rough.T}/{o.w}/fin"
    F = [f for f in o.frames if os.path.exists(f"{fin}/{f:04d}.jpg")]
    W = o.tile
    Hh = cuts.height(W)
    c = o.cols
    ft = ImageFont.truetype(N + "/fonts/overpass-600.ttf", 14)
    im = Image.new("RGB", (c * (W + 4), -(-len(F) // c) * (Hh + 20)), (20, 20, 20))
    d = ImageDraw.Draw(im)
    P = rough.plan()
    for i, f in enumerate(F):
        x, y = i % c * (W + 4), i // c * (Hh + 20)
        im.paste(Image.open(f"{fin}/{f:04d}.jpg").resize((W, Hh), Image.LANCZOS), (x, y))
        d.text((x + 3, y + Hh + 2), f"{f} {shot_of(P, f)['name']}", font=ft, fill=(230, 200, 140))
    im.save(o.out, quality=88)
    print(o.out, im.size)


if __name__ == "__main__":

    def nums(v):
        r = []
        for p in v.split(","):
            q = p.split(":")
            r += list(range(*map(int, q))) if len(q) > 1 else [int(p)]
        return r

    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["grade", "join", "strip"])
    ap.add_argument("--w", type=int, default=960)
    ap.add_argument("--only")
    ap.add_argument("--frames", type=nums)
    ap.add_argument("--follow", action="store_true")
    ap.add_argument("--again", action="store_true")
    ap.add_argument("--halves", action="store_true")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--fin")
    ap.add_argument("--out")
    ap.add_argument("--crf", type=float, default=20)
    ap.add_argument("--grain", action="store_true")
    ap.add_argument("--q", type=int, default=95)
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--tile", type=int, default=480)
    o = ap.parse_args()
    {"grade": grade, "join": join, "strip": strip}[o.what](o)
