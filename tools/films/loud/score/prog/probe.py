"""Look at samples: length, peak, lead-in, decay, strongest low partials. probe.py FILE..."""

import os
import subprocess
import sys

import numpy as np

SR = 48000


def load(p):
    r = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-i",
            p,
            "-f",
            "f32le",
            "-ac",
            "2",
            "-ar",
            str(SR),
            "-",
        ],
        capture_output=True,
        check=True,
    ).stdout
    return np.frombuffer(r, np.float32).reshape(-1, 2)


N = "C C# D Eb E F F# G Ab A Bb B".split()
for p in sys.argv[1:]:
    x = load(p)
    m = x.mean(1)
    a = np.abs(x).max(1)
    pk = a.max()
    on = int(np.argmax(a > 0.1 * pk))
    top = int(a.argmax())
    e = np.sqrt(np.convolve(m**2, np.ones(480) / 480, "same"))
    em = e.max()
    after = e[e.argmax() :]
    t20 = int(np.argmax(after < em * 0.1)) or len(after)
    s = m[on : on + 24000]
    w = np.hanning(len(s) * 2)[len(s) :]
    F = np.abs(np.fft.rfft(s * w, 1 << 18))
    f = np.fft.rfftfreq(1 << 18, 1 / SR)
    P = []
    G = F.copy()
    G[f < 28] = 0
    for _ in range(4):
        i = G.argmax()
        P.append((f[i], 20 * np.log10(F[i] / F[f > 28].max())))
        G[(f > f[i] * 0.93) & (f < f[i] * 1.07)] = 0
    c = (F**2 * f).sum() / (F**2).sum()
    corr = np.corrcoef(x[on : on + 24000].T)[0, 1]

    def nn(q):
        k = 69 + 12 * np.log2(q / 440)
        r = round(k)
        return f"{N[r % 12]}{r // 12 - 1}{(k - r) * 100:+.0f}"

    print(
        f"{os.path.basename(p)[:34]:34s} {len(x) / SR:5.2f}s pk{20 * np.log10(pk):6.1f} on{on / 48:6.1f}ms top+{(top - on) / 48:5.1f} t20 {t20 / 48:6.0f}ms cen{c:6.0f} LR{corr:5.2f} "
        + " ".join(f"{q:.0f}({nn(q)},{d:.0f})" for q, d in P)
    )
