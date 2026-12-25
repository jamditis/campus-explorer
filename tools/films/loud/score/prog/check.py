"""Measure the mix, since nobody here can hear it. check.py OUT_DIR [--pics]

Loudness by bar, bands against a loud-genre curve, stem levels by section, onsets against the grid,
pitch of every brass and voice note, bass and kick masking, mono fold-down, clicks, silence. Writes report parts
to OUT_DIR/check.json and pictures to OUT_DIR/pics.
"""

import json
import os
import sys

import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.signal import stft

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R
from render import SR, STEMS, at, filt, load, notes

BANDS = [
    (31.5, "31"),
    (63, "63"),
    (125, "125"),
    (250, "250"),
    (500, "500"),
    (1000, "1k"),
    (2000, "2k"),
    (4000, "4k"),
    (8000, "8k"),
    (16000, "16k"),
]
# octave-band levels re the 63 Hz band usual for loud, modern, bass-heavy masters (a rule of thumb, not a standard)
USUAL = {
    "31": -6,
    "63": 0,
    "125": -2.5,
    "250": -6.5,
    "500": -8.5,
    "1k": -10,
    "2k": -12,
    "4k": -14,
    "8k": -17,
    "16k": -23,
}


def lin(x):
    return 20 * np.log10(np.maximum(x, 1e-9))


def rms(x):
    return float(lin(np.sqrt((x**2).mean() + 1e-18)))


def bands(x):
    m = x.mean(1) if x.ndim == 2 else x
    F = np.abs(np.fft.rfft(m)) ** 2
    f = np.fft.rfftfreq(len(m), 1 / SR)
    return {
        k: float(
            10 * np.log10(F[(f >= c / 2**0.5) & (f < c * 2**0.5)].sum() / len(m) ** 2 * 2 + 1e-18)
        )
        for c, k in BANDS
    }


def kweight(x):
    """ITU-R BS.1770 pre-filter at 48 kHz."""
    from scipy.signal import lfilter

    y = lfilter(
        [1.53512485958697, -2.69169618940638, 1.19839281085285],
        [1, -1.69065929318241, 0.73248077421585],
        x,
        axis=0,
    )
    return lfilter([1, -2, 1], [1, -1.99004745483398, 0.99007225036621], y, axis=0)


def lufs(k):
    return float(-0.691 + 10 * np.log10((k**2).mean(0).sum() + 1e-12))


def main(out, pics):
    score = json.load(open(os.path.join(R.HERE, "score.json")))
    x = load(os.path.join(out, "loud.wav"))
    s = {k: load(os.path.join(out, "stems_final", f"{k}.wav")) for k in STEMS}
    k = kweight(x)
    rep = {}
    rep["lufs_by_bar"] = {b: round(lufs(k[at(b) : at(b + 1)]), 1) for b in range(1, 23)}
    print("LUFS by bar", " ".join(f"{b}:{v}" for b, v in rep["lufs_by_bar"].items()))
    for name, (a, b) in {
        "drop 1": (3, 7),
        "feature": (7, 11),
        "break": (11, 13),
        "drop 2": (13, 21),
        "end": (21, 23),
    }.items():
        seg = x[at(a) : at(b)]
        q = bands(seg)
        rep[f"bands {name}"] = {i: round(q[i] - q["63"], 1) for i in q}
        print(
            f"{name:8s} LUFS {lufs(k[at(a) : at(b)]):6.1f} bands re 63:",
            " ".join(f"{i}:{q[i] - q['63']:+.1f}({q[i] - q['63'] - USUAL[i]:+.0f})" for i in q),
        )
        print(
            "         stems LUFS:",
            " ".join(f"{j}:{lufs(kweight(y[at(a) : at(b)])):.1f}" for j, y in s.items()),
        )
    # mono
    mono = x.mean(1)
    seg = slice(at(3), at(21))
    rep["mono_loss_db"] = round(rms(np.stack([mono, mono], 1)[seg]) - rms(x[seg]), 2)
    rep["correlation"] = round(float(np.corrcoef(x[seg].T)[0, 1]), 3)
    lo = filt(x, "low", 120)
    rep["bass_correlation"] = round(float(np.corrcoef(lo[seg].T)[0, 1]), 3)
    mb, sb = (
        bands(np.stack([mono, mono], 1)[seg]),
        {
            i: 10
            * np.log10(
                (10 ** (bands(x[seg][:, 0])[i] / 10) + 10 ** (bands(x[seg][:, 1])[i] / 10)) / 2
            )
            for _, i in BANDS
        },
    )
    rep["mono_loss_by_band"] = {i: round(float(mb[i] - sb[i]), 1) for i in mb}
    # silence, ends, clipping, clicks
    a, b = (int(round(t * SR)) for t in score["silence"])
    rep["silence_peak"] = float(np.abs(x[a:b]).max())
    last = int(np.nonzero(np.abs(x).max(1) > 1e-6)[0].max())
    rep["last_sound_s"], rep["length_s"], rep["samples"] = round(last / SR, 4), len(x) / SR, len(x)
    rep["last_above_minus60_s"] = round(int(np.nonzero(np.abs(x).max(1) > 1e-3)[0].max()) / SR, 3)
    rep["clipped"] = int((np.abs(x) >= 0.999).sum())
    # a click is a jump in the second difference far over its neighbourhood, away from drum strokes
    d = np.abs(np.diff(x, 2, axis=0)).max(1)
    env = uniform_filter1d(d, 2400) + 2e-4
    strokes = set()
    for part in score["drums"].values():
        for bar, t in part.items():
            strokes |= {at(int(bar), i) for i, c in enumerate(t) if c != "."}
    strokes = np.array(sorted(strokes))
    cand = np.nonzero(d > 14 * env)[0]
    cand = [int(c) for c in cand if np.abs(strokes - c).min() > 0.03 * SR]
    rep["click_candidates_s"] = sorted({round(c / SR, 2) for c in cand})
    # onsets: rise of energy in each drum stem against each written stroke
    worst, off, hidden = {}, {}, {}
    for name, part in (
        ("snares", "snare"),
        ("tenors", "tenor"),
        ("bassdrums", "bassdrum"),
        ("kick", "kick"),
        ("cymbals", "cymbal"),
    ):
        # energy in 1 ms steps; the onset is where the level first climbs half way (in dB) to the stroke's top
        y = filt(s[name], "high", 1500)
        b1 = 48
        e = lin(np.sqrt((y[: len(y) // b1 * b1] ** 2).mean(1).reshape(-1, b1).mean(1)) + 1e-6)
        v = []
        for bar, t in score["drums"][part].items():
            for i, c in enumerate(t):
                if c in ".okZxabcdef" or (i and t[i - 1] in "DZk"):
                    continue
                p = at(int(bar), i) / b1
                w = e[max(0, int(p) - 30) : int(p) + 36]
                r = np.maximum(w[4:] - w[:-4], 0) + 0.15 * (w[4:] - w.min())
                j = int(r.argmax()) + 2
                if (
                    w[j : j + 8].max() - w[max(0, j - 8) : j].min() < 8
                ):  # hidden under a louder stroke that still rings
                    hidden[name] = hidden.get(name, 0) + 1
                    continue
                v.append((j + max(0, int(p) - 30) + 0.5 - p, bar, i))
        ms = np.array([q[0] for q in v])
        off[name] = {
            "n": len(ms),
            "median_ms": round(float(np.median(ms)), 1),
            "p95_abs_ms": round(float(np.percentile(np.abs(ms), 95)), 1),
            "max_abs_ms": round(float(np.abs(ms).max()), 1),
        }
        worst[name] = max(v, key=lambda q: abs(q[0]))
    rep["onsets"], rep["onsets_hidden"] = off, hidden
    # pitch and onset of brass and voice, each voice rendered alone where asked
    if os.path.exists(os.path.join(out, "solo.npz")):
        solo = np.load(os.path.join(out, "solo.npz"))
        rep["pitch"] = {}
        for v in solo.files:
            y, res, on = solo[v].astype(np.float64), [], []
            for p, q, bar, i, keys in notes(score, v):
                if v == "pad":
                    continue
                f0 = R.hz(keys[0])
                n0, n1 = p + int(0.06 * SR), min(q - int(0.02 * SR), p + int(1.0 * SR))
                seg = y[n0:n1]
                if len(seg) < 3000 or rms(seg) < -60:
                    continue
                N = 1 << 19
                F = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), N))
                ff = np.fft.rfftfreq(N, 1 / SR)
                c, w = [], []
                for h in (1, 2, 3, 4):
                    z = (ff > h * f0 * 2 ** (-60 / 1200)) & (ff < h * f0 * 2 ** (60 / 1200))
                    j = F[z].argmax()
                    c.append(1200 * np.log2(ff[z][j] / (h * f0)))
                    w.append(F[z][j])
                res.append((float(np.average(c, weights=w)), bar, i))
                w = y[
                    p - 4800 : p + 9600
                ]  # level in 2 ms steps over 8 ms; the onset is its steepest rise in dB
                if len(w) == 14400:
                    e = lin(np.sqrt(np.maximum(uniform_filter1d(w**2, 384)[::96], 0)) + 1e-5)
                    r = e[35:85] - e[30:80]
                    if (
                        r.max() > 4
                    ):  # a clear new start: from there, when does it reach half its level?
                        j, a = int(r.argmax()) + 32, 10 ** (e / 20)
                        on.append((j + int(np.argmax(a[j:] > 0.5 * a[45:110].max())) - 50) * 2)
            cc = np.array([r[0] for r in res])
            rep["pitch"][v] = {
                "notes": len(cc),
                "median_cents": round(float(np.median(cc)), 1),
                "worst_cents": round(float(max(res, key=lambda r: abs(r[0]))[0]), 1),
                "worst_at": max(res, key=lambda r: abs(r[0]))[1:],
                "onset_median_ms": round(float(np.median(on)), 1),
                "onset_p95_ms": round(float(np.percentile(np.abs(on), 95)), 1),
                "onsets_seen": len(on),
            }
    # masking: level of kick against bass in 40-120 Hz in the 60 ms after each kick, and bass after 150 ms
    kb, bb = (filt(s[i].mean(1), "band", (40, 120), 3) for i in ("kick", "bass"))
    a1, a2 = [], []
    for bar, t in score["drums"]["kick"].items():
        for i, c in enumerate(t):
            if c == "K" and int(bar) < 21:
                p = at(int(bar), i)
                a1.append(rms(kb[p + 240 : p + 2880]) - rms(bb[p + 240 : p + 2880]))
                if t[i + 1 : i + 3] in ("..",) and i < 14:
                    a2.append(rms(bb[p + 8000 : p + 14000]) - rms(kb[p + 8000 : p + 14000]))
    rep["kick_over_bass_first_60ms_db"] = [round(float(np.median(a1)), 1), round(float(min(a1)), 1)]
    rep["bass_over_kick_after_160ms_db"] = [
        round(float(np.median(a2)), 1),
        round(float(min(a2)), 1),
    ]
    # presence: hook against everything else in 700-4000 Hz during the hook bars
    small = lambda z: lufs(
        kweight(filt(z[at(3) : at(11)], "high", 300, 4))
    )  # what a phone's speaker gives
    whole = small(sum(s.values()))
    rep["phone_stems_below_mix_lu"] = {
        i: round(small(v) - whole, 1) for i, v in s.items() if i not in ("voice", "pad")
    }
    print("phone", rep["phone_stems_below_mix_lu"])
    hook = s["brass"] + s["voice"]
    rest = sum(v for i, v in s.items() if i not in ("brass", "voice"))
    pres = {}
    for bar in (3, 4, 5, 6, 13, 14, 15, 17, 18, 19, 20):
        g = [rms(filt(z[at(bar) : at(bar + 1)].mean(1), "band", (400, 3000))) for z in (hook, rest)]
        pres[bar] = round(g[0] - g[1], 1)
    rep["hook_over_rest_400_3000_db"] = pres
    json.dump(rep, open(os.path.join(out, "check.json"), "w"), indent=1)
    for i in (
        "mono_loss_db",
        "correlation",
        "bass_correlation",
        "mono_loss_by_band",
        "silence_peak",
        "last_sound_s",
        "last_above_minus60_s",
        "length_s",
        "samples",
        "clipped",
        "click_candidates_s",
        "onsets",
        "pitch",
        "kick_over_bass_first_60ms_db",
        "bass_over_kick_after_160ms_db",
        "hook_over_rest_400_3000_db",
    ):
        if i in rep:
            print(i, rep[i])
    print("worst onset", worst)
    if pics:
        draw(out, x, s, k, score)


def draw(out, x, s, k, score):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    os.makedirs(os.path.join(out, "pics"), exist_ok=True)
    bars = [at(b) / SR for b in range(1, 24)]
    fig, ax = plt.subplots(3, 1, figsize=(18, 11), gridspec_kw={"height_ratios": [1, 1.1, 2.4]})
    t = np.arange(len(x))[::40] / SR
    ax[0].plot(
        t, np.abs(x).max(1)[: len(x) // 40 * 40].reshape(-1, 40).max(1)[: len(t)], lw=0.5, c="k"
    )
    ax[0].plot(
        t, -np.abs(x).max(1)[: len(x) // 40 * 40].reshape(-1, 40).max(1)[: len(t)], lw=0.5, c="k"
    )
    p = (k**2).sum(1)
    for w, c in ((0.4, "tab:blue"), (3.0, "tab:red")):
        y = uniform_filter1d(p, int(w * SR), mode="constant")[::480]
        ax[1].plot(
            np.arange(len(y)) / 100, -0.691 + 10 * np.log10(y + 1e-9), c=c, lw=1, label=f"{w} s"
        )
    ax[1].set_ylim(-50, -4)
    ax[1].grid(alpha=0.3)
    ax[1].legend()
    f, tt, Z = stft(x.mean(1), SR, nperseg=4096, noverlap=3072)
    grid = 30 * 600 ** (np.arange(320) / 319)
    P = np.abs(Z)
    img = np.stack(
        [
            20
            * np.log10(
                P[
                    max(1, int(g * 0.99 / (SR / 4096))) : max(1, int(g * 0.99 / (SR / 4096)))
                    + max(1, int(g * 0.02 / (SR / 4096)))
                ].max(0)
                + 1e-7
            )
            for g in grid
        ]
    )
    ax[2].imshow(
        img,
        origin="lower",
        aspect="auto",
        extent=(0, tt[-1], 0, 319),
        vmin=-95,
        vmax=-25,
        cmap="magma",
    )
    marks = [50, 100, 200, 500, 1000, 2000, 5000, 10000]
    ax[2].set_yticks([319 * np.log(m / 30) / np.log(600) for m in marks])
    ax[2].set_yticklabels(marks)
    for a in ax:
        a.set_xlim(0, bars[-1])
        a.set_xticks(bars[:-1])
        a.set_xticklabels(range(1, 23))
        for b in bars:
            a.axvline(b, c="gray", lw=0.4)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "pics", "mix.png"), dpi=75)
    plt.close(fig)
    fig, ax = plt.subplots(len(s), 1, figsize=(18, 14), sharex=True)
    for a, (n, y) in zip(ax, s.items(), strict=False):
        m = np.abs(y).max(1)
        m = m[: len(m) // 100 * 100].reshape(-1, 100).max(1)
        a.fill_between(np.arange(len(m)) * 100 / SR, m, lw=0)
        a.set_ylabel(n)
        a.set_xlim(0, bars[-1])
        a.set_ylim(0, 1.2)
        for b in bars:
            a.axvline(b, c="r", lw=0.4)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "pics", "stems.png"), dpi=70)
    plt.close(fig)


if __name__ == "__main__":
    main(sys.argv[1], "--pics" in sys.argv)
