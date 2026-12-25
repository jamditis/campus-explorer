"""Each brass voice and the voice synthesizer alone and dry (no room), for the pitch check: solo.py SRC OUT"""

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R

src, out = sys.argv[1:3]
score = json.load(open(os.path.join(R.HERE, "score.json")))
n = R.at(23)
R.wet = lambda x, ir, g: x
res = {}
for k, v in score["voices"].items():
    one = dict(score, voices={k: v})
    res[k] = R.play_brass(one, src, n, np.random.default_rng(5)).mean(1).astype(np.float32)
res["voxhook"] = R.play_voice(score, n).mean(1)
np.savez(os.path.join(out, "solo.npz"), **res)
