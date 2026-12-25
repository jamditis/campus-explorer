"""Measure the finished mix, because nobody here can hear it: python3 check.py -> out/check.json and text.

Loudness by bar, onsets against the notes, pitch of each voice, band balance of the lift, mono, masking of
bass and drums, clicks, the end."""

import json
import os
import re
import subprocess

import numpy as np
from scipy.signal import find_peaks
from score import SR, filt, hz, notes, sec

H = os.path.dirname(os.path.abspath(__file__))
z = {k: v.astype(float) for k, v in np.load(os.path.join(H, "out", "stems.npz")).items()}
sh = json.load(open(os.path.join(H, "score.json")))
mix, B = z["mix"], 128000
rep = {}


def rdb(x):
    return float(10 * np.log10((x**2).mean() + 1e-14))


# loudness by bar (momentary, ebur128)
r = subprocess.run(
    [
        "ffmpeg",
        "-v",
        "info",
        "-nostdin",
        "-i",
        os.path.join(H, "night.wav"),
        "-af",
        "ebur128",
        "-f",
        "null",
        "-",
    ],
    capture_output=True,
    text=True,
).stderr
mom = np.array(
    [(float(a), float(m)) for a, m in re.findall(r"t:\s*([\d.]+)\s+TARGET.*?M:\s*(-?[\d.]+)", r)]
)
bars = [
    round(
        float(
            10
            * np.log10(
                np.mean(
                    10
                    ** (mom[(mom[:, 0] > i * 8 / 3 + 0.3) & (mom[:, 0] <= (i + 1) * 8 / 3), 1] / 10)
                )
            )
        ),
        1,
    )
    for i in range(19)
]
rep["lufs_by_bar"] = bars


# onsets: the steepest rise of the log energy above lo Hz near each written note
def onset(x, t, lo):
    a, m = int((t - 0.09) * SR), int(0.18 * SR)
    if a < 0:
        return None
    s = filt(x[a : a + m].mean(1), "high", lo, 2)
    e = 10 * np.log10(np.convolve(s**2, np.hanning(288) / 144, "same")[::24] + 1e-9)
    d = np.convolve(np.diff(e), np.ones(4) / 4, "same")
    k = np.arange(len(d)) * 0.5 - 90
    ok = np.abs(k) < 65
    return float(k[ok][int(np.argmax(d[ok]))])


grid = 60 / sh["tempo"] / 4
res = {}
_, hits = {}, []
for name in ("bass", "drums", "arp"):
    if name == "drums":
        ts = [
            sec(sh, int(b), i / 4)
            for b, rows in sh["drums"].items()
            if b != "note"
            for r_, s in rows.items()
            if r_ == "s"
            for i, c in enumerate(s)
            if c != "."
        ]
    else:
        ts = [
            sec(sh, int(b), i / 4)
            for b, s in sh["bass_steps" if name == "bass" else "arp"].items()
            if b != "note"
            for i, c in enumerate(s)
            if c != "."
        ]
    o = [
        v
        for v in (
            onset(z[name], t, {"bass": 250, "arp": 1200, "drums": 2500}[name])
            for t in sorted(set(ts))
        )
        if v is not None
    ]
    late = [
        (round(t, 3), round(v, 1))
        for t in sorted(set(ts))
        if (v := onset(z[name], t, {"bass": 250, "arp": 1200, "drums": 2500}[name])) is not None
        and abs(v) > 25
    ]
    res[name] = {
        "off": late,
        "n": len(o),
        "median_ms": round(float(np.median(o)), 1),
        "worst_ms": round(float(max(o, key=abs)), 1),
        "over_25ms": int(sum(abs(v) > 25 for v in o)),
    }
rep["onsets"] = res


# pitch: strongest line near the written note, cents
def cents(x, t, d, f, span=60):
    s = x[int((t + min(0.25 * d, 0.3)) * SR) : int((t + d * 0.98) * SR)].mean(1)
    if len(s) < 4000:
        return None
    N = 1 << 19
    P = np.abs(np.fft.rfft(s * np.hanning(len(s)), N))
    a, b = (int(f * 2 ** (c / 1200) * N / SR) for c in (-span, span))
    q = P[a : b + 1] ** 2
    c = 1200 * np.log2((np.arange(a, b + 1) * SR / N) / f)
    return float((q * c).sum() / q.sum()), float(
        10 * np.log10(q.max() / (np.median(P[int(a * 0.8) : int(b * 1.2)] ** 2) + 1e-20))
    )


pit = {}
for v in ("lead", "bass", "pad"):
    x = z[v]
    out = []
    for t, d, keys in notes(sh, v):
        for k in keys:
            c = cents(x, t, min(d, 50.6 - t), hz(k), 45 if v == "pad" else 60)
            if c:
                out.append((round(c[0], 1), round(t, 2), k, round(c[1])))
    w = max(out, key=lambda q: abs(q[0]))
    pit[v] = {
        "n": len(out),
        "mean_cents": round(float(np.mean([q[0] for q in out])), 1),
        "worst": w,
        "weakest_line_db": min(q[3] for q in out),
    }
a10 = sec(sh, 10)
pit["horn"] = {
    "before the train is past, F#4 D5": [
        round(cents(z["horn"], a10 - 1.2, 1.1, hz(k), 70)[0], 1) for k in (66, 74)
    ],
    "after, E#4 C#5": [round(cents(z["horn"], a10 + 0.45, 1.0, hz(k), 70)[0], 1) for k in (65, 73)],
}
rep["pitch"] = pit

# bands: third-octave power of parts of the film against a usual curve for this kind of music (approximate, from memory of
# long-term spectra of released pop and electronic mixes: flat to 125 Hz, then about 3 dB an octave less)
bands = [40, 63, 100, 160, 250, 400, 630, 1000, 1600, 2500, 4000, 6300, 10000]
usual = [-4, 0, 0, -2, -4, -6, -7.5, -9, -11, -13, -15.5, -18.5, -23]


def third(x):
    n = len(x)
    P = (np.abs(np.fft.rfft(x, axis=0)) ** 2).mean(1)
    f = np.fft.rfftfreq(n, 1 / SR)
    return np.array(
        [10 * np.log10(P[(f > c / 1.122) & (f < c * 1.122)].sum() / n + 1e-14) for c in bands]
    )


for nm, (a, b) in {
    "drive 5-7": (5, 8),
    "train 8-10": (8, 11),
    "bend 11-12": (11, 13),
    "lift 13-14": (13, 15),
    "stars 15-18": (15, 19),
}.items():
    y = third(mix[(a - 1) * B : (b - 1) * B])
    y -= np.mean(y - np.array(usual))
    rep.setdefault("bands_minus_usual", {})[nm] = [round(float(v), 1) for v in y - usual]
rep["band_hz"] = bands

# mono fold-down
rep["mono_loss_db"] = {
    nm: round(rdb(np.repeat(x.mean(1, keepdims=True), 2, 1)) - rdb(x), 2)
    for nm, x in list(z.items())
    if rdb(x) > -90
}
c = [float(np.corrcoef(mix[i * B : (i + 1) * B].T)[0, 1]) for i in range(19)]
rep["correlation_min"] = round(min(c), 2)

# masking: level of kick against bass in 40-120 Hz in the 60 ms after each kick, and the bass between kicks
lk, lb, bb = [], [], []
low = {k: filt(z[k], "band", [40, 120], 2) for k in ("drums", "bass")}
for bar, rows in sh["drums"].items():
    if bar != "note" and int(bar) >= 11:
        for i, ch in enumerate(rows.get("k", "")):
            if ch != ".":
                t = int(sec(sh, int(bar), i / 4) * SR)
                lk.append(rdb(low["drums"][t : t + 3840]))
                lb.append(rdb(low["bass"][t : t + 3840]))
                bb.append(rdb(low["bass"][t + 12000 : t + 16000]))
rep["kick_over_bass_db"] = [round(float(v), 1) for v in np.array(lk) - np.array(lb)]
rep["bass_dip_under_kick_db"] = round(float(np.median(np.array(bb) - np.array(lb))), 1)

# lead over the rest of the pitched parts in its own octave
fl = {
    k: filt(z[k], "band", [400, 2500], 2)
    for k in (
        "lead",
        "pad",
        "arp",
        "drums",
        "road",
        "rain",
        "horn",
        "bass",
        "train",
        "thunder",
        "wiper",
        "lamps",
    )
}
rep["lead_over_rest_400_2500_db"] = {
    b: round(
        rdb(fl["lead"][(b - 1) * B : b * B])
        - rdb(sum(v for k, v in fl.items() if k != "lead")[(b - 1) * B : b * B]),
        1,
    )
    for b in (5, 6, 7, 8, 11, 12, 13, 14, 16, 17, 18)
}

# clicks: jumps in the second difference far above their surroundings, stem by stem, away from drum hits
bad = {}
for k, x in z.items():
    if k in ("drums", "hits", "mix", "train", "wiper"):
        continue
    d = np.abs(np.diff(x.mean(1), 2))
    e = d[: len(d) // 48 * 48].reshape(-1, 48).max(1)
    near = np.array(
        [
            max(e[max(0, i - 45) : max(0, i - 2)].max(initial=0), e[i + 3 : i + 46].max(initial=0))
            for i in range(len(e))
        ]
    )
    med = np.maximum(near, 1e-4)  # a saw has an edge in every period; a click stands alone
    p, _ = find_peaks(e / med, height=2.5, distance=20)
    off = (p * 0.001 + grid / 2) % grid - grid / 2
    p = p[(off < -0.004) | (off > 0.012)]  # a written note may start sharply
    if len(p):
        bad[k] = [
            (round(q * 0.001, 3), round(float(e[q] / med[q])), float("%.1e" % e[q])) for q in p[:8]
        ]
rep["click_suspects"] = bad
rep["last_20ms_peak"] = float(np.abs(mix[-960:]).max())
rep["db_in_last_half_seconds"] = [
    round(rdb(mix[len(mix) - (j + 1) * 12000 : len(mix) - j * 12000]), 1) for j in (3, 2, 1, 0)
]
rep["samples_over_0.99"] = int((np.abs(mix) > 0.99).sum())
rep["dc"] = float(np.abs(mix.mean(0)).max())
json.dump(rep, open(os.path.join(H, "out", "check.json"), "w"), indent=1)
for k, v in rep.items():
    print(k, json.dumps(v))
