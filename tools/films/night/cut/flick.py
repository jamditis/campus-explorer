"""flick.py [first last]: numbers that show faults in the finished frames: mean level, jump from frame to frame, sharpness (odd against even frames)."""

import json
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import laplace

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import machine

F = machine.WORK + "/night/960/fin/"
a, b = (int(v) for v in (sys.argv[1:3] or (0, 1216)))
P = json.load(open(os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/shots.json"))
for s in P["shots"]:
    fr = [
        f
        for f in range(max(a, s["first"]), min(b, s["first"] + s["frames"]))
        if os.path.exists(F + "%04d.jpg" % f)
    ]
    if len(fr) < 4:
        continue
    g = [np.asarray(Image.open(F + "%04d.jpg" % f).convert("L")).astype(np.float32) for f in fr]
    m = np.array([x.mean() for x in g])
    q = np.array([np.abs(laplace(x)).mean() for x in g])
    d = np.array([np.abs(g[i + 1] - g[i]).mean() for i in range(len(g) - 1)])
    second = np.array([np.abs(g[i + 1] - 2 * g[i] + g[i - 1]).mean() for i in range(1, len(g) - 1)])
    ev = np.array([(f - s["first"]) % 2 == 0 for f in fr])
    pk = [fr[i] for i in np.argsort(-second)[:4] + 1]
    print(
        f"{s['name']:8} mean {m.mean():5.1f} ({m.min():.1f}-{m.max():.1f}) step {d.mean():.2f} max {d.max():.2f}@{fr[int(d.argmax()) + 1]} sharp even {q[ev].mean():.2f} odd {q[~ev].mean():.2f} jumps at {sorted(pk)} level jump max {np.abs(np.diff(m)).max():.2f}"
    )
