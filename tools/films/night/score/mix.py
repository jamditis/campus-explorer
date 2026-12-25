"""Mix the night film's score with the real sounds and write the master, the stems and the report.

    python3 mix.py SAMPLES_DIR SRC_DIR [--again]

SAMPLES_DIR: the first film's recordings (rain, thunder, train); SRC_DIR: the wet roads and the car.
Writes night.wav (48 kHz, 24-bit), night.m4a (AAC 256k), stems/*.wav, report.json. --again takes the
synthesizers from the last run and mixes anew. Gain, filters and places are in cues.json.
"""

import json
import os
import subprocess
import sys

import numpy as np
import score
from scipy.ndimage import minimum_filter1d, uniform_filter1d
from scipy.signal import resample_poly, sosfilt
from score import SR, db, filt, put, ramp, sec

HERE = os.path.dirname(os.path.abspath(__file__))


def peak_eq(x, f, g, q):
    """One bell filter (RBJ)."""
    a, w = 10 ** (g / 40), 2 * np.pi * f / SR
    al = np.sin(w) / (2 * q)
    b = np.array([1 + al * a, -2 * np.cos(w), 1 - al * a])
    c = np.array([1 + al / a, -2 * np.cos(w), 1 - al / a])
    return sosfilt(np.concatenate([b / c[0], c / c[0]])[None], x, axis=0)


def read(dirs, key, start=0.0, length=None, rate=1.0):
    path = next(
        os.path.join(d, f)
        for d in dirs
        for f in sorted(os.listdir(d))
        if os.path.splitext(f)[0] == key
    )
    cut = ["-ss", f"{start:.4f}"] + (["-t", f"{length:.4f}"] if length else [])
    af = f"aresample={SR}" + (f",asetrate={SR * rate:.3f},aresample={SR}" if rate != 1 else "")
    raw = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            *cut,
            "-i",
            path,
            "-af",
            af,
            "-f",
            "f32le",
            "-ac",
            "2",
            "-ar",
            str(SR),
            "-",
        ],
        check=True,
        capture_output=True,
    ).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(float)


def interp(points, t):
    p = np.array(points, float)
    return np.interp(t, p[:, 0], p[:, 1])


def width(x, w):
    mid, side = x.mean(1, keepdims=True), (x[:, :1] - x[:, 1:]) / 2 * w
    return np.hstack([mid + side, mid - side])


def place(x, pan):
    a = (np.broadcast_to(np.asarray(pan, float), (len(x),)) + 1) * np.pi / 4
    m = x.mean(1)
    return np.stack([m * np.cos(a), m * np.sin(a)], 1) * 1.41421


def bed(sheet, r, dirs, n):
    """A steady sound out of short pieces of a recording, chosen where nothing drips loudly or booms;
    left and right take other pieces, so one microphone (or one passing car) becomes a wide bed."""
    a, b = r["use"]
    x = filt(filt(read(dirs, r["file"], a, b - a), "high", r["hp"], 2), "low", r["lp"], 1).mean(1)
    size = int(min(1.6, (b - a) * 0.4) * SR)
    size -= size % 2
    hop = size // 2
    probe = np.abs(filt(x, "band", [300, 900], 2))
    top = np.abs(filt(x, "high", 2000, 2))
    lev = [
        (
            max(
                p[i : i + size].max() / np.sqrt((p[i : i + size] ** 2).mean()) for p in (probe, top)
            ),
            i,
        )
        for i in range(0, len(x) - size, SR // 20)
    ]
    calm = [i for _, i in sorted(lev)[: max(8, len(lev) // 2)]]
    rng = np.random.default_rng(r["seed"])
    w = np.sin(np.pi * (np.arange(size) + 0.5) / size)
    out = np.zeros((n + size, 2))
    for c in (0, 1):
        for i in range(-1, n // hop + 1):
            i0 = calm[int(rng.integers(len(calm)))]
            g = x[i0 : i0 + size]
            put(out[:, c : c + 1], i * hop / SR, (g / np.sqrt((g**2).mean()) * w)[:, None])
    out = width(out[:n] * 0.05, 0.75)
    t = np.arange(n) / SR
    g = db(interp(r["env"], t * sheet["tempo"] / 240 + 1))
    if "stop" in r:
        end = sec(sheet, *r["stop"]) + r["stop_from"]
        g *= 10 ** (-(np.clip((t - end) / r["stop_len"], 0, 1) ** 1.2) * 50 / 20) * (
            t < end + r["stop_len"]
        )
    return out * uniform_filter1d(g, 960)[:, None]


def wiper(sheet, w, n):
    """The windscreen wiper, made by calculation: up on beat 1, back on beat 2. Rubber on wet glass is a
    band of noise that rises and falls with the blade's speed; a soft knock where it turns."""
    out, rng = np.zeros((n, 2)), np.random.default_rng(5)
    for bar, beat in w["at"]:
        last = [bar, beat] == list(w["at"][-1])
        for back in (0, 1):
            m = int(0.60 * SR)
            u = np.arange(m) / m
            speed = np.sin(np.pi * u) ** 0.8
            z = rng.standard_normal(m)
            low = filt(z, "band", [380, 1500], 2)
            high = filt(z, "band", [1500, 6000], 1)
            y = low * speed**1.5 + 0.55 * high * speed**3
            y *= 1 + 0.35 * filt(rng.standard_normal(m), "low", 45, 1) * 6
            y += (
                0.9 * np.sin(2 * np.pi * 88 * u * 0.6) * np.exp(-(((u - 0.02) / 0.045) ** 2))
            )  # the arm starts
            y[: int(0.004 * SR)] *= ramp(int(0.004 * SR))
            y[-960:] *= ramp(960)[::-1]
            pan = (-0.55 + 1.1 * (0.5 - 0.5 * np.cos(np.pi * u))) * (-1 if back else 1)
            g = db(w["gain"] + (w["last_db"] if last else 0) - 1.5 * back)
            put(out, sec(sheet, bar, beat + back), place(y[:, None], pan) * g * 0.35)
            k = np.arange(int(0.09 * SR)) / SR
            knock = np.sin(2 * np.pi * 120 * k) * np.exp(-k / 0.018) * np.minimum(k / 0.002, 1)
            put(
                out, sec(sheet, bar, beat + back) + 0.585, place(knock[:, None], pan[-1]) * g * 0.35
            )
    return out


def drops(sheet, places, n):
    """After the rain: a few drops fall from a leaf. Small tones that jump up, as drops do."""
    out, rng = np.zeros((n, 2)), np.random.default_rng(3)
    for bar, beat in places:
        x = np.arange(int(0.16 * SR)) / SR
        f = rng.uniform(1050, 1650) * (1 + 0.25 * (1 - np.exp(-x / 0.012)))
        y = (
            np.sin(2 * np.pi * np.cumsum(f) / SR)
            * np.exp(-x / 0.022)
            * np.minimum(x / 0.001, 1)
            * rng.uniform(0.5, 1)
        )
        put(out, sec(sheet, bar, beat), place(y[:, None], rng.uniform(-0.8, 0.8)))
    ir = score.hall(12, [0.8, 1.2, 1.6, 1.8, 1.8, 1.4, 0.9], 2.5, 0.01, 0.01)
    return 0.020 * out + 0.05 * score.wet(out, ir) * 0.5


def cue(sheet, c, dirs):
    rate, at = c.get("rate", 1.0), sec(sheet, *c["at"])
    m = int((c["to"] - c["from"]) * SR)
    x = read(dirs, c["key"], c["hit"] + c["from"] * rate, (c["to"] - c["from"]) * rate + 0.3, rate)[
        :m
    ]
    x = filt(x, "high", c.get("hp", 40))
    x = filt(x, "low", c["lp"]) if "lp" in c else x
    x = width(x, c["width"]) if "width" in c else x
    x = place(x, c["pan"]) if "pan" in c else x
    t = c["from"] + np.arange(len(x)) / SR
    g = db(c["gain"] + (interp(c["env"], t) if "env" in c else np.zeros(len(t))))
    a, b = int(c["fade_in"] * SR), int(c["fade_out"] * SR)
    g[:a] *= ramp(a)
    g[-b:] *= ramp(b)[::-1]
    return at + c["from"], x * g[:, None]


def wheels(sheet, w, dirs):
    """The wheel clicks of a real train, brought to the beat: the recording's own click period is
    measured and its speed set so that a click falls on every beat and one on the bar line."""
    a0, a1 = w["window"]
    x = read(dirs, w["key"], a0, a1 - a0)
    e = np.abs(filt(x[:, 0], "band", [1500, 3900], 2))
    e = e[: len(e) // 240 * 240].reshape(-1, 240).mean(1)
    e = np.maximum(np.log(e + 1e-7) - uniform_filter1d(np.log(e + 1e-7), 120), 0)
    t = np.arange(len(e)) * 0.005
    best = max(
        (
            (lambda h: (h.max() / h.mean(), p, h.argmax() / 32 * p))(
                np.bincount((t % p / p * 32).astype(int), e, 32)
                / np.bincount((t % p / p * 32).astype(int), minlength=32)
            )
        )
        for p in np.arange(0.58, 0.65, 0.0005)
    )
    period, phase = best[1], best[2] + best[1] / 64
    beat = 60 / sheet["tempo"]
    rate = period / beat
    near = phase + round(((a1 - a0) * 0.55 - phase) / period) * period
    m = int((w["to"] - w["from"]) * SR)
    y = read(
        dirs, w["key"], a0 + near + w["from"] * rate, (w["to"] - w["from"]) * rate + 0.3, rate
    )[:m]
    t = w["from"] + np.arange(len(y)) / SR
    y = filt(y, "high", w["hp"])
    far = filt(y, "low", 700)
    k = np.clip((interp(w["env"], t) + 16) / 16, 0, 1)[
        :, None
    ]  # far away only the low part arrives
    y = filt(y, "low", w["lp"]) * k + far * (1 - k)
    y = place(y, interp(w["pan"], t)) * db(w["gain"] + interp(w["env"], t))[:, None]
    y[:960] *= ramp(960)[:, None]
    y[-960:] *= ramp(960)[::-1, None]
    return (
        sec(sheet, *w["near"]) + w["from"],
        y,
        {"click_period_s": round(period, 4), "rate": round(rate, 4), "contrast": round(best[0], 2)},
    )


# ---------------------------------------------------------------- master


def write(path, x, codec="pcm_s24le"):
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
            codec,
            path,
        ],
        input=x.astype(np.float32).tobytes(),
        check=True,
    )


def loudness(path):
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
    for ln in r.stderr.splitlines():
        for mark, name in (
            ("I:", "integrated_lufs"),
            ("LRA:", "lra_lu"),
            ("Peak:", "true_peak_dbtp"),
        ):
            if ln.strip().startswith(mark):
                out[name] = float(ln.split()[1])
    return out


def limit(x, tp, look=0.004, release=0.12):
    """Peak limiter that looks ahead and measures between the samples (from the first film's mix.py)."""
    top = 10 ** (tp / 20)
    peak = np.abs(resample_poly(x, 4, 1, axis=0)).max(1)[: 4 * len(x)].reshape(-1, 4).max(1)
    w = int(look * SR)
    held = minimum_filter1d(np.minimum(1, top / np.maximum(peak, 1e-9)), 2 * w + 1)
    c, g, v = np.exp(-1 / (release * SR)), np.empty_like(held), 1.0
    for i, h in enumerate(held):
        v = min(h, 1 - (1 - v) * c)
        g[i] = v
    g = uniform_filter1d(g, w)
    return x * g[:, None], g


def compress(x, thr, ratio=2.0, attack=0.012, release=0.16):
    """Gentle bus glue: 2 to 1 above thr dB, driven by the level of both sides without the deep bass."""
    key = filt(x, "high", 90, 1)
    e = np.sqrt(uniform_filter1d((key**2).mean(1), int(0.01 * SR)))[::48]
    want = np.maximum(20 * np.log10(e + 1e-9) - thr, 0) * (1 / ratio - 1)
    ka, kr, v, out = np.exp(-0.001 / attack), np.exp(-0.001 / release), 0.0, np.empty(len(want))
    for i, w in enumerate(want):
        k = ka if w < v else kr
        v = k * v + (1 - k) * w
        out[i] = v
    return db(np.interp(np.arange(len(x)), np.arange(len(out)) * 48 + 24, out))


def main(argv):
    dirs = argv[:2]
    sheet, cues = (json.load(open(os.path.join(HERE, f))) for f in ("score.json", "cues.json"))
    n = int(round(sec(sheet, sheet["bars"] + 1) * SR))
    keep = os.path.join(HERE, "out", "music.npz")
    os.makedirs(os.path.dirname(keep), exist_ok=True)
    os.makedirs(os.path.join(HERE, "stems"), exist_ok=True)
    if "--again" in argv:
        music = {k: v.astype(float) for k, v in np.load(keep).items()}
    else:
        music, _ = score.render(sheet)
        np.savez(keep, **{k: v.astype(np.float32) for k, v in music.items()})
    s = {}
    for k, x in music.items():
        for f, g, q in cues["eq"].get(k, []):
            x = peak_eq(x, f, g, q)
        s[k] = x * db(cues["stem_gain_db"][k])
    for k in ("rain", "road", "train", "thunder"):
        s[k] = np.zeros((n, 2))
    placed = []
    for r in cues["beds"]:
        s[r["bus"]] += bed(sheet, r, dirs, n)
        placed.append({"id": r["id"], "bed": True})
    s["rain"] += drops(sheet, cues["drops"], n)
    s["wiper"] = wiper(sheet, cues["wiper"], n)
    for c in cues["cues"]:
        t, x = cue(sheet, c, dirs)
        bus = "thunder" if "thunder" in c["key"] else "train" if "train" in c["key"] else "road"
        put(s[bus], t, x)
        placed.append(
            {
                "id": c["id"],
                "from": round(t, 3),
                "hit": round(sec(sheet, *c["at"]), 3),
                "to": round(t + len(x) / SR, 3),
            }
        )
    t, x, info = wheels(sheet, cues["wheels"], dirs)
    put(s["train"], t, x)
    placed.append(
        {
            "id": "wheel clicks on every beat",
            "from": round(t, 3),
            "hit": round(sec(sheet, *cues["wheels"]["near"]), 3),
            "to": round(t + len(x) / SR, 3),
            **info,
        }
    )
    # the pads make room for the thunder and the train; the sum of the stems stays the mix
    key = uniform_filter1d(np.abs(s["thunder"] + s["train"]).mean(1), int(0.12 * SR))
    room = db(-3.0 * np.clip(key / 0.05, 0, 1))[:, None]
    for k in ("pad", "bass", "rain"):
        s[k] = s[k] * room
    # nothing below 28 Hz, the deep bass in the middle
    for k in s:
        x = filt(s[k], "high", 28, 2)
        mid, side = x.mean(1, keepdims=True), (x[:, :1] - x[:, 1:]) / 2
        side = filt(side, "high", 130, 2)
        s[k] = np.hstack([mid + side, mid - side])
    end = int(cues["fade_end_s"] * SR)
    shape = np.ones(n)
    shape[-end:] = ramp(end)[::-1] ** 1.6
    shape[-int(0.02 * SR) :] = 0
    shape[:240] *= ramp(240)
    raw = sum(s.values())
    gain, target, tp = 0.0, cues["lufs"], cues["tp"]
    glue = compress(raw, cues.get("glue_db", -21))
    base = raw * (glue * shape)[:, None]
    tmp = os.path.join(HERE, "out", "tmp.wav")
    for _ in range(8):
        y, lim = limit(base * db(gain), tp - 0.6)
        write(tmp, y, "pcm_f32le")
        off = target - loudness(tmp)["integrated_lufs"]
        if abs(off) < 0.06:
            break
        gain += off
    os.remove(tmp)
    total = (glue * shape * lim)[:, None] * db(gain)
    for k in s:
        write(os.path.join(HERE, "stems", f"{k}.wav"), s[k] * total)
    wav, m4a = os.path.join(HERE, "night.wav"), os.path.join(HERE, "night.m4a")
    write(wav, y)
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
    np.savez(
        os.path.join(HERE, "out", "stems.npz"),
        mix=y.astype(np.float32),
        **{k: (v * total).astype(np.float32) for k, v in s.items()},
    )
    rep = {
        "seconds": n / SR,
        "frames": n * 24 / SR,
        "wav": loudness(wav),
        "m4a": loudness(m4a),
        "gain_db": round(float(gain), 2),
        "limiter_max_db": round(float(-20 * np.log10(lim.min())), 2),
        "glue_max_db": round(float(-20 * np.log10(glue.min())), 2),
        "real_sounds": placed,
    }
    json.dump(rep, open(os.path.join(HERE, "out", "mix.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in rep.items() if k != "real_sounds"}), info)


if __name__ == "__main__":
    main(sys.argv[1:])
