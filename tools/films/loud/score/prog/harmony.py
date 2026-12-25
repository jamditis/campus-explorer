"""Every sounding pitch on each new chord, with semitone rubs named, to read the harmony without hearing it."""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R

N = "C Db D Eb E F Gb G Ab A Bb B".split()
s = json.load(open(os.path.join(R.HERE, "score.json")))
ev = [(a, b, v, k) for v in s["parts"] for a, b, bar, i, keys in R.notes(s, v) for k in keys]
last, rubs = None, 0
for st in range(22 * 16):
    p = st * R.S16
    on = sorted({(k, v) for a, b, v, k in ev if a <= p < b})
    pcs = sorted({k % 12 for k, _ in on})
    if on != last and on:
        rub = sorted({f"{N[x]}/{N[y]}" for x in pcs for y in pcs if (y - x) % 12 == 1})
        low = N[on[0][0] % 12]
        rubs += bool(rub)
        print(
            f"{st // 16 + 1:2d}.{st % 16:02d}  bass {low:2s}  {' '.join(N[c] for c in pcs):24s} {'rub ' + ' '.join(rub) if rub else ''}"
        )
    last = on
