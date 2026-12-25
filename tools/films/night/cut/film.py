#!/usr/bin/env python3
"""Films "night" from the viewer, frame by frame, and can go on after a stop (frames on disk are skipped).

    film.py film [--w 960] [--step 1] [--only a,b] [--group 1] [--site URL]    colour and depth -> WORK/night/<W>/raw/<shot>-<stamp>/NNNN.png, .d.png
    film.py list                                                              what is there

One browser at a time; before it starts, machine.LOCK is taken and 5 GB of memory must be free. Between two shots the browser closes and the lock goes back
when another film waits for it or when the browser has grown over 4.2 GB; otherwise it goes on with the next of `--group` shots.
`NIGHT_CUT=tall` in the environment films the vertical cut (cuts.py).
A shot's folder carries a stamp of its cameras and light and of machine.DRAWN, so frames of an old plan or an old way to draw never mix
with new ones."""

import argparse
import fcntl
import hashlib
import json
import os
import subprocess
import sys
import time

H = os.path.dirname(os.path.abspath(__file__))
N = os.path.dirname(H)
sys.path.insert(0, os.path.dirname(N))
import machine
from machine import LOCK, free

sys.path.insert(1, N)
import cuts

T = machine.WORK + "/" + cuts.WORK


def log(*a):
    print(time.strftime("%H:%M:%S", time.gmtime()), *a, flush=True)


def tree(p):
    out = [p]
    for c in subprocess.run(["pgrep", "-P", str(p)], capture_output=True, text=True).stdout.split():
        out += tree(int(c))
    return out


def rss(pids):
    t = 0
    for p in pids:
        try:
            t += int(
                next(l for l in open(f"/proc/{p}/smaps_rollup") if l.startswith("Pss:")).split()[1]
            )
        except Exception:
            pass
    return t / 1e6


def beat(f):
    """The tower's red lamps: full on the beat (every 48 frames from 768), 14 frames long, 14 to fade, 4 to grow."""
    n = (f - 768) % 48
    return 1 if n < 14 else max(0, 1 - (n - 14) / 14) if n < 44 else (n - 43) / 5


def plan():
    return json.load(open(N + "/" + cuts.SHOTS))


def cams():
    return machine.cameras(H + "/cams.mjs", N + "/" + cuts.SHOTS)


def states(s, C):
    out = []
    for n, c in enumerate(C[s["name"]][:-1]):
        f = s["first"] + n
        q = dict(
            id="%04d" % f,
            frame=f,
            pos=[round(v, 5) for v in c["pos"]],
            look=[round(v, 5) for v in c["look"]],
            fov=round(c["fov"], 5),
            clock=20 + f / 24,
            sway=40 + f / 24,
        )
        if s.get("train"):
            q["train"] = s["train"]["second"] + s["train"].get("rate", 1) * n / 24
        if s.get("beacon"):
            q["beat"] = beat(f)
        out.append(q)
    return out


def job_shot(s, C):
    fr = states(s, C)
    a, m, b = fr[0], fr[len(fr) // 2], fr[-1]
    return dict(
        name=s["name"],
        weather=s["weather"],
        time=s["time"],
        near=s.get("near", 0.3),
        shadow=dict(at=m["look"], half=90, px=1024),
        hold=s.get("hold") or m["look"],
        spots=[] if s.get("high") else [a["pos"], a["look"], m["look"], b["look"]],
        frames=fr,
    )


def stamp(q):
    return hashlib.sha256(
        json.dumps(
            [machine.DRAWN, {k: v for k, v in q.items() if k != "frames"}, q["frames"][::7]]
        ).encode()
    ).hexdigest()[:8]


def folder(w, q):
    return f"{T}/{w}/raw/{q['name']}-{stamp(q)}"


def waiting():
    """Does another film wait for the lock? (My own second process does not count.)"""
    ino = str(os.stat(LOCK).st_ino)
    for l in open("/proc/locks"):
        if " -> " in l and f":{ino} " in l:
            try:
                if (
                    b"film.py"
                    not in open(f"/proc/{l.split('WRITE')[1].split()[0]}/cmdline", "rb").read()
                ):
                    return True
            except OSError:
                pass
    return False


def nextcam(C, s, f):
    return C[s["name"]][f - s["first"] + 1]


def run(job, w, site):
    """One browser. True when all is filmed."""
    machine.folder(cuts.WORK, str(w), "job")
    ok = True
    with open(LOCK, "a") as lk:
        t = time.time()
        fcntl.flock(lk, fcntl.LOCK_EX)
        while free() < 5:
            time.sleep(5)
        if time.time() - t > 5:
            log(f"waited {time.time() - t:.0f} s for the lock and for memory")
        for s in job["shots"]:
            s.pop("dir", None)
        # one node process films all shots of the group, each into its folder
        jf = f"{T}/{w}/job/job.json"
        json.dump(job, open(jf, "w"))
        os.chmod(jf, 0o644)
        p = subprocess.Popen(
            machine.node(H + "/film.mjs", site, jf, job["out"], nice=6),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        os.set_blocking(p.stdout.fileno(), False)
        most = 0
        last = time.time()
        kids = [p.pid]
        while True:
            line = p.stdout.readline()
            if line:
                last = time.time()
                log(" ", line.rstrip())
                continue
            if p.poll() is not None:
                break
            time.sleep(1)
            kids = tree(p.pid)
            r = rss(kids)
            most = max(most, r)
            stop = job["stop"]
            if waiting() or r > 4.2:
                open(stop, "w").close()
            elif os.path.exists(stop):
                os.remove(stop)
            if r > 5.2 or free() < 0.9 or time.time() - last > 420:
                log(
                    f"stopped: browser {r:.1f} GB, free {free():.1f} GB, quiet {time.time() - last:.0f} s"
                )
                ok = False
                for k in reversed(kids):
                    try:
                        os.kill(k, 9)
                    except OSError:
                        pass
                p.wait()
                break
        ok = ok and p.returncode == 0
        log(f"browser closed, most {most:.1f} GB, code {p.returncode}")
        for k in kids:  # nothing of mine may stay
            try:
                os.kill(k, 9)
            except OSError:
                pass
    time.sleep(2)
    return ok


def unfinished(frames, done):
    """The frames whose finished picture (finish.py: NNNN.jpg, by the film's frame) is not in the folder `done`."""
    return [f for f in frames if not os.path.exists(f"{done}/{f['frame']:04d}.jpg")]


def film(o):
    P, C = plan(), cams()
    W = o.w
    Hh = cuts.height(W)
    names = machine.chosen(o.only, (s["name"] for s in P["shots"]))
    todo = []
    for s in P["shots"]:
        if s["name"] not in names:
            continue
        q = job_shot(s, C)
        d = folder(W, q)
        machine.folder(cuts.WORK, str(W), "raw", os.path.basename(d))
        q["frames"] = [
            f
            for f in q["frames"]
            if (f["frame"] - s["first"]) % o.step == o.phase
            or f["frame"] in o.also
            or (
                o.step == 2
                and f["frame"] in (s["first"] + s["frames"] - 1, q["frames"][-1]["frame"])
            )
        ]
        for f in q["frames"]:
            f["id"] = f"{os.path.basename(d)}/{f['id']}"
        if o.done:  # frames already finished need no filming
            q["frames"] = unfinished(q["frames"], o.done)
        miss = [f for f in q["frames"] if not os.path.exists(f"{T}/{W}/raw/{f['id']}.png")]
        if miss:
            todo.append((q, d))
    log(f"{sum(len(q['frames']) for q, _ in todo)} frames in {len(todo)} shots, {W} x {Hh}")
    for i in range(0, len(todo), o.group):
        for go in range(40):
            shots = [
                dict(q, dir=d)
                for q, d in todo[i : i + o.group]
                if any(not os.path.exists(f"{T}/{W}/raw/{f['id']}.png") for f in q["frames"])
            ]
            if not shots:
                break
            if run(
                dict(
                    w=W,
                    h=Hh,
                    sizes=cuts.sizes(W),
                    samples=4,
                    quiet=o.quiet,
                    out=f"{T}/{W}/raw",
                    stop=f"{T}/{W}/job/stop",
                    shots=shots,
                ),
                W,
                o.site,
            ):
                break
            log("again")
    log("all filmed")


def ls(o):
    P, C = plan(), cams()
    for s in P["shots"]:
        d = folder(o.w, job_shot(s, C))
        n = (
            len([f for f in os.listdir(d) if f.endswith(".png") and ".d." not in f])
            if os.path.isdir(d)
            else 0
        )
        print(f"{s['name']:8} {n:4} of {s['frames'] + s.get('extra', 0)}  {d}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["film", "list"])
    ap.add_argument("--w", type=int, default=960)
    ap.add_argument("--step", type=int, default=1)
    ap.add_argument("--phase", type=int, default=0)
    ap.add_argument("--only")
    ap.add_argument("--also", type=lambda v: set(map(int, v.split(","))), default=set())
    ap.add_argument("--group", type=int, default=1)
    ap.add_argument("--quiet", type=int, default=60)
    ap.add_argument("--site", default=machine.SITE)
    ap.add_argument("--done")
    o = ap.parse_args()
    film(o) if o.what == "film" else ls(o)
