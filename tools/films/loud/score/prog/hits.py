"""Every accent of the score in seconds and frames (24 a second): hits.py > hits.json"""

import json
import os

s = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "score.json")))


def when(bar, i):
    b = (bar - 1) * 16 + i
    return {
        "at": f"{bar}.{int(i // 4) + 1}" + (f"+{i % 4:g}/16" if i % 4 else ""),
        "s": round(b * 5 / 48, 4),
        "frame": round(b * 2.5, 2),
    }


hits = {}


def add(bar, i, what):
    hits.setdefault((bar, i), []).append(what)


for part, name in (
    ("kick", "kick"),
    ("clap", "backbeat"),
    ("cymbal", None),
    ("snare", None),
    ("bassdrum", None),
):
    for bar, t in s["drums"][part].items():
        for i, c in enumerate(t):
            if part == "kick" and c == "K" or part == "clap" and c == "C":
                add(int(bar), i, name)
            elif part == "cymbal" and c in "Xms":
                add(int(bar), i, {"X": "crash", "m": "crash (half)", "s": "crash (choked)"}[c])
            elif part == "snare" and c in "Rf":
                add(int(bar), i, "flam" if c == "f" else "rimshot")
            elif part == "bassdrum" and c == "U":
                add(int(bar), i, "bass drums, all")
for bar, t in s["parts"]["tpt1"].items():
    i = 0
    for tok in t.split():
        n, d = tok.split(":")
        if n != "-":
            add(int(bar), i, f"brass {n}")
        i += float(d)
for e in s["fx"]:
    if "at" in e:
        add(*e["at"], e["kind"])
    else:
        add(*e["from"], e["kind"] + " starts")
        add(*e["to"], e["kind"] + " ends")
for bar, i, c in s["extra"]["snare"]:
    add(bar, i, "ruff" if i < 4 else "tick")
out = [{**when(*k), "what": v} for k, v in sorted(hits.items())]
print(
    json.dumps(
        {
            "clock": "144 a minute, 24 frames a second: beat 10 frames, bar 40 frames",
            "silence_s": s["silence"],
            "end_s": s["end_fade"][1],
            "main": [
                h
                for h in out
                if any(w in ("impact", "thunder", "bell") for w in h["what"]) or len(h["what"]) >= 5
            ],
            "all": out,
        },
        indent=None,
        separators=(",", ":"),
    ).replace('{"at"', '\n{"at"')
)
