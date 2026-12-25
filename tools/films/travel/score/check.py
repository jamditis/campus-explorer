"""Measure the finished score. python3 check.py SRC_PIANO SRC_OWN OUT_DIR -> OUT_DIR/check.json, pictures.

Onsets and pitch are read from each voice played alone and dry; loudness, bands, mono, clicks and
silence from the finished file; masking from the stems.
"""

import json
import os
import subprocess
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trio
from scipy.signal import butter, sosfiltfilt, welch

SR = trio.SR


def db(x):
    return 20 * np.log10(np.maximum(x, 1e-9))


def onset_at(x, t, voice, before=0.045, after=0.06):
    """Second at which a note alone reaches 45 % of its full level (steps of 1 ms)."""
    a = int((t - before) * SR)
    if a < 0:
        x = np.concatenate([np.zeros(-a, x.dtype), x])
        a = 0
        off = t - before
    else:
        off = a / SR
    seg = x[a : a + int((before + after) * SR)]
    h = 48
    e = np.sqrt(np.add.reduceat(seg**2, np.arange(0, len(seg) // h * h, h)) / h)
    e = np.convolve(e, np.ones(3) / 3, "same")
    i = int(np.argmax(e > 0.45 * e.max()))
    return off + i * h / SR, float(e.max())


def bar_loud(path):
    r = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "info",
            "-nostdin",
            "-i",
            path,
            "-af",
            "ebur128=metadata=1,ametadata=print:key=lavfi.r128.M",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
    )
    v, t = [], []
    for line in r.stderr.splitlines():
        if "pts_time:" in line:
            t.append(float(line.split("pts_time:")[1].split()[0]))
        if "lavfi.r128.M=" in line:
            v.append(float(line.split("=")[1]))
    return np.array(t[: len(v)]), np.array(v)


def main(s_piano, src, out):
    sheet = json.load(open(os.path.join(trio.HERE, "score.json")))
    n = int(sheet["seconds"] * SR)
    rep = {}
    # each voice alone and dry, every fourth note at a time, so that no note hides the next one's start
    players = {
        "melody": lambda s: trio.play_piano(s, s_piano, n, ("melody",))[0],
        "comp": lambda s: trio.play_piano(s, s_piano, n, ("comp",))[0],
        "bass": lambda s: trio.play_bass(s, src, n)[0],
        "reed": lambda s: trio.play_reed(s, src, n)[0],
        "vibes": lambda s: trio.play_vibes(s, src, n, (3.4, 0))[0],
    }
    solo = {}
    for v, play in players.items():
        toks = [(b, tok) for b, text in sheet["parts"][v].items() for tok in text.split()]
        solo[v] = []
        for k in range(4):
            part = {}
            for b, tok in toks[k::4]:
                part[b] = (part.get(b, "") + " " + tok).strip()
            s = dict(sheet, parts={**sheet["parts"], v: part})
            solo[v].append((s, play(s).mean(1)))
    kit = trio.play_drums(sheet, src, n)[0]
    # onsets
    ons = {}
    for v, parts in solo.items():
        dev = []
        for s, m in parts:
            for t, _, keys, _, bar, place in trio.notes(s, v):
                o, rise = onset_at(m, t, v)
                dev.append((round((o - t) * 1000, 1), bar, place, round(rise, 2)))
        d = np.array([q[0] for q in dev])
        ons[v] = {
            "notes": len(d),
            "median_ms": float(np.median(d)),
            "max_abs_ms": float(np.abs(d).max()),
            "within_25ms": int((np.abs(d) <= 25).sum()),
            "worst": sorted(dev, key=lambda q: -abs(q[0]))[:4],
        }
    for piece in ("tap", "ride", "hat", "kick"):
        dev = []
        for bar, name in sheet["parts"]["drums"].items():
            for tok in sheet["patterns"][name].get(piece, "").split():
                place = tok.split(":")[0]
                t = trio.seconds(sheet, int(bar), place)
                o, rise = onset_at(kit[piece].mean(1), t, piece)
                dev.append((round((o - t) * 1000, 1), int(bar), place, round(rise, 2)))
        d = np.array([q[0] for q in dev])
        ons[piece] = {
            "notes": len(d),
            "median_ms": float(np.median(d)),
            "max_abs_ms": float(np.abs(d).max()),
            "within_25ms": int((np.abs(d) <= 25).sum()),
            "worst": sorted(dev, key=lambda q: -abs(q[0]))[:3],
        }
    rep["onsets"] = ons
    # pitch
    pit = {}
    for v, parts in solo.items():
        cs, bad = [], []
        for s, m in parts:
            for t, length, keys, _, bar, place in trio.notes(s, v):
                a = int((t + 0.03) * SR)
                w = m[a : a + int(max(0.2, min(length, 0.9)) * SR)]
                pw = np.abs(np.fft.rfft(w * np.hanning(len(w)), 8 * len(w))) ** 2
                df = SR / (8 * len(w))
                for key in keys:
                    f = trio.hz(key)
                    p = (1,) if v == "vibes" else (1, 2) if key >= 40 else (2, 3)
                    c = trio.off_pitch(w, f, p)
                    near = max(pw[int(f * q * 0.97 / df) : int(f * q * 1.03 / df)].max() for q in p)
                    strong = db(np.sqrt(near / pw.max()))
                    cs.append(c)
                    if abs(c) > 25 or strong < -30:
                        bad.append((bar, place, key, round(c, 1), round(float(strong), 1)))
        pit[v] = {
            "notes": len(cs),
            "median_cents": round(float(np.median(cs)), 1),
            "p95_abs_cents": round(float(np.percentile(np.abs(cs), 95)), 1),
            "look_at": bad[:10],
        }
    rep["pitch"] = pit
    # finished file
    wav = os.path.join(out, "travel.wav")
    x = trio.load(wav)
    rep["file"] = {"samples": len(x), "seconds": len(x) / SR, **trio.measure(wav)}
    mono = x.mean(1)
    f, p = welch(mono, SR, nperseg=16384)
    edges = [
        (20, 60),
        (60, 120),
        (120, 250),
        (250, 500),
        (500, 1000),
        (1000, 2000),
        (2000, 4000),
        (4000, 8000),
        (8000, 16000),
    ]
    tot = p.sum()
    rep["bands_db_of_total"] = {
        f"{a}-{b}": round(float(10 * np.log10(p[(f >= a) & (f < b)].sum() / tot)), 1)
        for a, b in edges
    }
    trio.write_wav(os.path.join(out, "_m.wav"), np.stack([mono, mono], 1), 32)
    rep["mono_lufs"] = trio.measure(os.path.join(out, "_m.wav"))["lufs"]
    phone = trio.filt(trio.filt(np.stack([mono, mono], 1), "high", 300, 4), "low", 8000, 2)
    trio.write_wav(os.path.join(out, "_m.wav"), phone, 32)
    rep["phone_300Hz_lufs"] = trio.measure(os.path.join(out, "_m.wav"))["lufs"]
    os.remove(os.path.join(out, "_m.wav"))
    mid, side = mono, (x[:, 0] - x[:, 1]) / 2
    rep["side_to_mid_db"] = round(
        float(db(np.sqrt((side**2).mean()) / np.sqrt((mid**2).mean()))), 1
    )
    # clicks: a jump far above what the 3 ms round it do
    hp = sosfiltfilt(butter(4, 9000 / (SR / 2), "high", output="sos"), mono)
    loc = np.sqrt(np.convolve(hp**2, np.ones(1440) / 1440, "same")) + 1e-6
    k = np.flatnonzero(np.abs(hp) > 14 * loc)
    rep["click_candidates_s"] = sorted({round(i / SR, 2) for i in k})[:20]
    rep["clipped"] = int((np.abs(x) >= 0.999).sum())
    rep["last_sound_s"] = round(
        float(np.flatnonzero(np.abs(x).max(1) > 10 ** (-70 / 20))[-1] / SR), 3
    )
    rep["peak_last_100ms_db"] = round(float(db(np.abs(x[-4800:]).max())), 1)
    # stems (written 6 dB low)
    st = {
        k: trio.load(os.path.join(out, "stems", f"{k}.flac")) * 2
        for k in ("piano", "bass", "vibes", "drums")
    }
    rep["stem_lufs"] = {
        k: trio.measure(os.path.join(out, "stems", f"{k}.flac"))["lufs"] + 6.0
        for k in (*st, "reed", "extra", "rain", "noise", "projector")
    }
    per = {}
    for k, y in st.items():
        ms = (y.reshape(32, -1, 2) ** 2).mean((1, 2))
        per[k] = [round(float(10 * np.log10(q + 1e-9)), 1) for q in ms]
    rep["stem_rms_by_bar"] = per
    # masking: kick against bass where both sound, and kit against melody in the presence band
    kick = kit["kick"].mean(1)
    b = st["bass"].mean(1)
    mk = []
    for bar, name in sheet["parts"]["drums"].items():
        for tok in sheet["patterns"][name].get("kick", "").split():
            a = int(trio.seconds(sheet, int(bar), tok.split(":")[0]) * SR)
            lo = [
                np.sqrt((trio.filt(q[a : a + 7200, None], "band", (45, 160)) ** 2).mean())
                for q in (kick, b)
            ]
            mk.append(db(lo[1] / max(lo[0], 1e-6)))
    rep["bass_over_kick_db_45_160"] = [round(float(np.min(mk)), 1), round(float(np.median(mk)), 1)]
    t, m = bar_loud(wav)
    rep["bar_lufs_M"] = [
        round(float(m[(t >= 2 * i + 0.4) & (t < 2 * i + 2.1)].max()), 1) for i in range(32)
    ]
    json.dump(rep, open(os.path.join(out, "check.json"), "w"), indent=1, default=float)
    print(json.dumps(rep, default=float))
    # pictures
    fig, ax = plt.subplots(4, 1, figsize=(20, 15), constrained_layout=True)
    tt = np.arange(0, n, 24) / SR
    ax[0].plot(tt, mono[::24], lw=0.3)
    ax[0].plot(t, 10 ** ((m + 6) / 20), "r", lw=1)
    ax[1].specgram(mono + 1e-9, NFFT=4096, Fs=SR, noverlap=3072, vmin=-130, vmax=-45)
    ax[1].set_ylim(0, 9000)
    ax[2].specgram(mono + 1e-9, NFFT=16384, Fs=SR, noverlap=14000, vmin=-120, vmax=-40)
    ax[2].set_ylim(30, 1400)
    for i, (k, y) in enumerate(st.items()):
        ax[3].plot(tt, y.mean(1)[::24] * 1.5 - i, lw=0.3, label=k)
    ax[3].legend(loc="upper left")
    for a in ax:
        a.set_xlim(0, 64)
        a.set_xticks(np.arange(0, 64, 2))
        a.set_xticklabels([str(i + 1) for i in range(32)])
        a.grid(axis="x", alpha=0.35)
    fig.savefig(os.path.join(out, "picture.png"), dpi=75)


if __name__ == "__main__":
    main(*sys.argv[1:4])
