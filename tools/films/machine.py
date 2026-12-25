"""The machine a film is made on: the work folder, the site that is filmed, the lock, the browser's user and program.

Everything a film writes while it is made (raw pictures, finished frames, segments) lies under FILMS_WORK,
never in the repository. One browser at a time: it holds LOCK."""

import fcntl
import glob
import json
import os
import shutil
import subprocess

WORK = os.environ.get("FILMS_WORK", "/tmp/films")
SITE = os.environ.get("FILMS_SITE", "http://localhost:8080/")
LOCK = f"{WORK}/film.lock"
# Part of every stamped folder of raw pictures. Raise it when a film's programs or tools/teaser draw the same plan
# differently (the size of lamps, rails, wires), so that old pictures are filmed again and never mix with new ones.
DRAWN = 2
# the browser's sandbox does not start as root: then node runs as this ordinary user
USER = os.environ.get("FILMS_USER", "ubuntu") if os.geteuid() == 0 else None


def free():
    """Memory that is free, in GB."""
    with open("/proc/meminfo") as f:
        return int(next(x for x in f if x.startswith("MemAvailable")).split()[1]) / 1e6


def folder(*parts):
    """A folder under WORK that the browser's user may write to."""
    path = "/".join((WORK, *parts))
    os.makedirs(path, exist_ok=True)
    if USER:
        for at in {WORK, path}:
            shutil.chown(at, USER)
    return path


def node(script, *args, nice=10):
    """The command that runs a browser script of a film: niced, as an ordinary user, with Playwright and Chromium."""
    env = {
        "HOME": folder("home"),
        "PLAYWRIGHT_PATH": os.environ.get("PLAYWRIGHT_PATH", "/opt/node-tools/node_modules"),
    }
    chrome = os.environ.get("CHROME_PATH") or next(
        iter(sorted(glob.glob("/opt/pw-browsers/chromium-*/chrome-linux*/chrome"))), None
    )
    if chrome:
        env["CHROME_PATH"] = chrome
    user = ["runuser", "-u", USER, "--"] if USER else []
    return ["nice", "-n", str(nice), *user, "env", *(f"{k}={v}" for k, v in env.items())] + [
        "node",
        script,
        *map(str, args),
    ]


def chosen(text, names):
    """The shots named in `text` (a,b), or all; a name that the plan does not have stops the program."""
    names = list(names)
    wrong = [n for n in (text or "").split(",") if n and n not in names]
    if wrong:
        raise SystemExit(f"no shot {', '.join(wrong)}: {', '.join(names)}")
    return [n for n in names if not text or n in text.split(",")]


def crest():
    """The university's crest as a picture of 1040 x 1040, made from viewer/crest.svg when it is missing."""
    path = folder("crest") + "/crest.png"
    if not os.path.exists(path):
        with open(LOCK, "a") as lock:  # a browser starts: not beside another one
            fcntl.flock(lock, fcntl.LOCK_EX)
            if not os.path.exists(path):  # nobody made it while this run waited
                script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "crest.mjs")
                subprocess.run(node(script, path), check=True, timeout=180)
    return path


def cameras(script, *args):
    """What a small node script prints as JSON (no browser)."""
    return json.loads(subprocess.check_output(["node", script, *map(str, args)]))
