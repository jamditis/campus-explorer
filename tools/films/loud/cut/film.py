#!/usr/bin/env python3
"""Films the raw pictures of the "loud" film from the viewer and can go on after a stop (pictures on disk are skipped).

    film.py film [--cut tall] [--w 540] [--still 1080] [--only a,b] [--every N] [--want want.txt]
    film.py list

Raw pictures: WORK/loud/raw/<cut><w>/<shot>-<stamp>/NNNN.jpg; the stamp is of the shot's camera, light and weather and of machine.DRAWN,
so pictures of an old plan or an old way to draw never mix with new ones. Shots with one raw picture are filmed --still wide: their moves are made in finish.
One browser at a time, under machine.LOCK, with 5 GB of memory free; when another film waits, the lock goes back between two shots (after 4 minutes)."""

import argparse
import fcntl
import hashlib
import json
import os
import subprocess
import sys
import time

R = os.path.dirname(os.path.abspath(__file__))
L = os.path.dirname(R)
sys.path.insert(0, os.path.dirname(L))
import machine
from machine import LOCK, free

T = machine.WORK + "/loud"
KEYS = "pos look fov up roll ends lensEven near time time2 train weather wx after flash beat shadow high hold grass raw".split()


def log(*a):
    print(time.strftime("%H:%M:%S", time.gmtime()), *a, flush=True)


def tree(p):
    out = [p]
    for c in subprocess.run(["pgrep", "-P", str(p)], capture_output=True, text=True).stdout.split():
        out += tree(int(c))
    return out


def pss(pids):
    t = 0
    for p in pids:
        try:
            t += int(
                next(l for l in open(f"/proc/{p}/smaps_rollup") if l.startswith("Pss:")).split()[1]
            )
        except Exception:
            pass
    return t / 1e6


def waiting():
    ino = str(os.stat(LOCK).st_ino)
    return any(" -> " in l and f":{ino} " in l for l in open("/proc/locks"))


def plan(cut):
    return json.load(open(L + "/shots.json"))["cuts"][cut]


def stamp(s):
    return hashlib.sha256(
        json.dumps([machine.DRAWN, {k: s.get(k) for k in KEYS}], sort_keys=True).encode()
    ).hexdigest()[:8]


def folder(cut, w, s):
    return f"{T}/raw/{cut}{w}/{s['name']}-{stamp(s)}"


def size(c, w):
    return w, 2 * round(w * c["height"] / c["width"] / 2)


def run(make, budget):
    jf, stop = T + "/job/job.json", T + "/job/stop"
    with open(LOCK, "a") as lk:
        t = time.time()
        fcntl.flock(lk, fcntl.LOCK_EX)
        while free() < 5.5:
            time.sleep(5)
        log(f"lock and memory after {time.time() - t:.0f} s")
        job = make()
        job["stop"] = stop  # the plan as it is now, not as it was when the wait began
        if not job["shots"]:
            return True
        if os.path.exists(stop):
            os.remove(stop)
        json.dump(job, open(jf, "w"))
        os.chmod(jf, 0o644)
        t0 = last = time.time()
        most = 0
        p = subprocess.Popen(
            machine.node(R + "/film.mjs", jf),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        os.set_blocking(p.stdout.fileno(), False)
        kids = [p.pid]
        killed = False
        while True:
            line = p.stdout.readline()
            if line:
                last = time.time()
                log("  " + line.rstrip())
                continue
            if p.poll() is not None:
                break
            time.sleep(1)
            kids = list({*kids, *tree(p.pid)})
            r = pss(kids)
            most = max(most, r)
            if (r > 4.3 or (waiting() and time.time() - t0 > budget)) and not os.path.exists(stop):
                open(stop, "w").close()
            if r > 5.5 or free() < 0.7 or time.time() - last > 480:
                log(
                    f"stopped: browser {r:.1f} GB, free {free():.1f} GB, quiet {time.time() - last:.0f} s"
                )
                killed = True
                break
        for k in reversed(kids):  # nothing of mine may stay
            try:
                os.kill(k, 9)
            except OSError:
                pass
        p.wait()
        log(
            f"browser closed after {time.time() - t0:.0f} s, most {most:.1f} GB, code {p.returncode}"
        )
    time.sleep(3)
    return p.returncode == 0 and not killed


def jobs(o):
    """The shots that still lack pictures, from the plan and the wish list (rough/want.txt: lines "shot[,shot] [every]") as they are now."""
    c = plan(o.cut)
    want = {}
    if o.want:
        for l in open(R + "/" + o.want):
            q = l.split("#")[0].split()
            if q:
                want.update({n: int(q[1]) if len(q) > 1 else 1 for n in q[0].split(",")})
    names = list(want) if o.want else machine.chosen(o.only, (s["name"] for s in c["shots"]))
    todo = []
    for s in c["shots"]:
        if not s.get("pos") or not s["raw"] or (names and s["name"] not in names):
            continue
        still = s["raw"] == 1
        w, h = size(c, o.still if still else o.w)
        d = folder(o.cut, w, s)
        every = want.get(s["name"], o.every)
        machine.folder(os.path.relpath(d, machine.WORK))
        l = [
            i
            for i in range(s["raw"])
            if (i % every == 0 or i == s["raw"] - 1)
            and (not o.pics or i in o.pics)
            and not os.path.exists(f"{d}/{i:04d}.jpg")
        ]
        if l:
            todo.append({**s, "dir": d, "w": w, "h": h, "list": l})
    if names:
        todo.sort(key=lambda j: names.index(j["name"]))
    if todo:
        log(f"{sum(len(j['list']) for j in todo)} pictures in {len(todo)} shots to film")
    w, h = size(c, o.w)
    return dict(site=o.site, quality=o.quality, w=w, h=h, shots=todo)


def film(o):
    machine.folder("loud", "job")
    for go in range(60):
        if not jobs(o)["shots"]:
            break
        run(lambda: jobs(o), o.budget)
    log("all filmed")


def ls(o):
    c = plan(o.cut)
    for s in c["shots"]:
        if s.get("pos") and s["raw"]:
            d = folder(o.cut, size(c, o.still if s["raw"] == 1 else o.w)[0], s)
            print(
                f"{s['name']:11} {len([f for f in os.listdir(d) if f.endswith('.jpg')]) if os.path.isdir(d) else 0:3} of {s['raw']}  {d}"
            )


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("what", choices=["film", "list"])
    a.add_argument("--cut", default="tall")
    a.add_argument("--w", type=int, default=540)
    a.add_argument("--still", type=int, default=1080)
    a.add_argument("--only")
    a.add_argument("--every", type=int, default=1)
    a.add_argument("--pics", type=lambda v: set(map(int, v.split(","))))
    a.add_argument("--want")
    a.add_argument("--budget", type=int, default=240)
    a.add_argument("--quality", default="medium")
    a.add_argument("--site", default=machine.SITE)
    o = a.parse_args()
    film(o) if o.what == "film" else ls(o)
