"""Balance the stems of render.py and master them.

    mix.py OUT_DIR [--lufs -14] [--tp -1.5]

Reads OUT_DIR/stems/*.wav and mix.json (gains in dB, rides by bar), writes OUT_DIR/loud.wav (48 kHz,
24-bit), loud.m4a (AAC 256k), OUT_DIR/stems_final/*.wav (after balance and master gain; they add up to
the master before the limiter) and master.json.
"""

import json
import os
import subprocess
import sys

import numpy as np
from scipy.ndimage import minimum_filter1d, uniform_filter1d
from scipy.signal import resample_poly

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import HERE, SR, STEMS, at, bell, db, filt, load, shelf, write


def measure(path):
    r = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "info",
            "-nostdin",
            "-i",
            path,
            "-af",
            "ebur128=peak=true:framelog=quiet",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
    )
    out = {}
    for line in r.stderr.splitlines():
        for mark, name in (
            ("I:", "integrated_lufs"),
            ("LRA:", "lra_lu"),
            ("Peak:", "true_peak_dbtp"),
        ):
            if line.strip().startswith(mark):
                out[name] = float(line.split()[1])
    return out


def limit(x, tp, look=0.003, release=0.08):
    """Look-ahead limiter measured between samples (4x)."""
    ceiling = db(tp)
    peak = np.abs(resample_poly(x, 4, 1, axis=0)).max(1)[: 4 * len(x)].reshape(-1, 4).max(1)
    need = np.minimum(1, ceiling / np.maximum(peak, 1e-9))
    w = int(look * SR)
    held = minimum_filter1d(need, 2 * w + 1)
    c, g, v = np.exp(-1 / (release * SR)), np.empty_like(held), 1.0
    for i, h in enumerate(held.tolist()):
        r = 1 - (1 - v) * c
        v = h if h < r else r
        g[i] = v
    g = uniform_filter1d(g, w)
    return (x * g[:, None]).astype(np.float32), g


def glue(x, threshold=-15, ratio=1.4, attack=0.02, release=0.16):
    """Slow bus compressor on the whole mix; returns the gain so that the stems can follow."""
    b = 240
    side = filt(x, "high", 90)
    rms = 20 * np.log10(
        np.sqrt((side[: len(x) // b * b] ** 2).mean(1).reshape(-1, b).mean(1)) + 1e-6
    )
    over = np.maximum(rms - threshold, 0) * (1 - 1 / ratio)
    v, out = 0.0, []
    for o in over.tolist():
        k = np.exp(-b / SR / (attack if o > v else release))
        v = k * v + (1 - k) * o
        out.append(v)
    return db(-np.interp(np.arange(len(x)), (np.arange(len(out)) + 0.5) * b, out)).astype(
        np.float32
    )


def soft_clip(x, knee=0.7):
    """Rounds the last few dB of the peaks, 4x oversampled."""
    y = resample_poly(x, 4, 1, axis=0)
    a = np.abs(y)
    over = a > knee
    y[over] = np.sign(y[over]) * (knee + (1 - knee) * np.tanh((a[over] - knee) / (1 - knee)))
    return resample_poly(y, 1, 4, axis=0)[: len(x)].astype(np.float32)


def ride(points, n):
    """dB by [bar, sixteenth, dB], straight lines between."""
    p = [(at(b, s), d) for b, s, d in points]
    return db(np.interp(np.arange(n), [a for a, _ in p], [d for _, d in p])).astype(np.float32)


def main(out, lufs, tp):
    plan = json.load(open(os.path.join(HERE, "mix.json")))
    score = json.load(open(os.path.join(HERE, "score.json")))
    n = at(score["bars"] + 1)
    s = {}
    for name in STEMS:
        x = load(os.path.join(out, "stems", f"{name}.wav"))[:n]
        p = plan["stems"][name]
        for f, g, q in p.get("eq", []):
            x = bell(x, f, g, q)
        if "air" in p:
            x = shelf(x, *p["air"])
        if "mono_below" in p:
            mid, side = x.mean(1, keepdims=True), (x[:, :1] - x[:, 1:]) / 2
            side = filt(side, "high", p["mono_below"])
            x = np.hstack([mid + side, mid - side])
        g = np.full(n, db(p["gain"]), np.float32)
        if "ride" in p:
            g *= ride(p["ride"], n)
        s[name] = x * g[:, None]
    whole = np.ones(n, np.float32) * ride(plan["ride"], n)
    # nothing at all in the silence, and an end that is over before the picture is
    a, b = (int(round(t * SR)) for t in score["silence"])
    cut = int(0.012 * SR)
    whole[a:b] = 0
    whole[a - cut : a] *= np.cos(np.arange(cut) / cut * np.pi / 2)
    e0, e1 = (int(t * SR) for t in score["end_fade"])
    whole[e0:e1] *= np.cos(np.arange(e1 - e0) / (e1 - e0) * np.pi / 2) ** 2
    whole[e1:] = 0
    whole[:48] *= np.linspace(0, 1, 48)
    s = {k: x * whole[:, None] for k, x in s.items()}
    mix = sum(s.values())
    gl = glue(mix)[:, None]
    tone = lambda x: shelf(x, *plan["air"]) if "air" in plan else x
    mix = tone(filt(mix * gl, "high", 28))
    gain, raw = plan.get("start_gain", 0.0), os.path.join(out, "_m.wav")
    for _ in range(9):
        y, g = limit(soft_clip(mix * db(gain)), tp - 0.85)
        write(raw, y)
        off = lufs - measure(raw)["integrated_lufs"]
        if abs(off) < 0.06:
            break
        gain += off
    os.remove(raw)
    y[a:b] = 0
    y[e1:] = 0
    wav, m4a = os.path.join(out, "loud.wav"), os.path.join(out, "loud.m4a")
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "f32le",
            "-ar",
            str(SR),
            "-ac",
            "2",
            "-i",
            "-",
            "-c:a",
            "pcm_s24le",
            wav,
        ],
        input=y.tobytes(),
        check=True,
    )
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            wav,
            "-c:a",
            "aac",
            "-b:a",
            "256k",
            "-movflags",
            "+faststart",
            m4a,
        ],
        check=True,
    )
    os.makedirs(os.path.join(out, "stems_final"), exist_ok=True)
    for k, x in s.items():
        z = tone(filt(x * gl, "high", 28)) * db(gain)
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-f",
                "f32le",
                "-ar",
                str(SR),
                "-ac",
                "2",
                "-i",
                "-",
                "-c:a",
                "pcm_s24le",
                os.path.join(out, "stems_final", f"{k}.wav"),
            ],
            input=z.astype(np.float32).tobytes(),
            check=True,
        )
    rep = {
        "seconds": len(y) / SR,
        "samples": len(y),
        "wav": measure(wav),
        "m4a": measure(m4a),
        "master_gain_db": round(gain, 2),
        "limiter_max_db": round(float(-20 * np.log10(g.min())), 2),
        "limiter_time_over_1db": round(float((g < db(-1)).mean()), 4),
        "glue_max_db": round(float(-20 * np.log10(gl.min())), 2),
    }
    json.dump(rep, open(os.path.join(out, "master.json"), "w"), indent=1)
    print(json.dumps(rep))


if __name__ == "__main__":
    opt = lambda k, d: float(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
    main(sys.argv[1], opt("--lufs", -14.0), opt("--tp", -1.5))
