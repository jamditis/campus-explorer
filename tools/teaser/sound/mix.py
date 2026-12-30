"""Build the trailer's soundtrack: the score played by score.py, and the real sounds of cues.json.

    python3 tools/teaser/sound/mix.py SRC_DIR OUT_DIR [--cut wide|tall] [--again]
                                      [--video FILM.mp4] [--lufs -16] [--tp -1.5]

SRC_DIR holds the instruments (see score.py) and `fx/`, the recordings named by their key in
cues.json, any audio format ffmpeg reads. Writes OUT_DIR/<cut>.wav (48 kHz, 24-bit, stereo),
<cut>.m4a (AAC), the stems, <cut>-sound.json (loudness, true peak, clipping, the second of every
cue; <cut>.json is the capture's plan) and, with --video, <cut>_with_sound.mp4 (video copied).
--again takes the music from the stems already in OUT_DIR, to work on the real sounds alone. The
result is exactly as long as the picture.
"""

import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import score  # noqa: E402

SR = score.SR
BUSES = ("place", "beds")  # real sounds in front (train, thunder, bell), and the air behind
MUSIC = ("piano", "strings", "drums")


# ---------------------------------------------------------------- pure helpers (unit tested)


def cue_times(cue, tempo=72):
    """(start, anchor, end) in film seconds: `at` is [bar, beat], `from`, `to` seconds round it."""
    at = score.seconds(*cue["at"], tempo)
    return at + cue.get("from", 0.0), at, at + cue["to"]


def fade_curve(n, kind="in"):
    """Equal-power fade of n samples (sin/cos quarter wave): no dip when two fades cross."""
    x = (np.arange(n, dtype=np.float64) + 0.5) / max(n, 1)
    return (np.sin(x * np.pi / 2) if kind == "in" else np.cos(x * np.pi / 2)).astype(np.float32)


def envelope(points, n, start=0.0, rate=SR):
    """Gain (linear) over n samples from [[t, dB], ...], straight lines in dB, held flat outside."""
    if not points:
        return np.ones(n, dtype=np.float32)
    p = np.array(points, dtype=np.float64)
    t = start + np.arange(n, dtype=np.float64) / rate
    return (10 ** (np.interp(t, p[:, 0], p[:, 1]) / 20)).astype(np.float32)


def duck_gain(side, depth_db, rate=SR, block=0.01, attack=0.02, release=0.35, floor=1e-4):
    """Gain curve that dips by up to depth_db while `side` (mono key signal) is loud.

    Block RMS of the key, normalised by its own peak block, drives a smoothed dip with separate
    attack and release times. Returns a linear gain per sample (1 where the key is silent).
    """
    n = len(side)
    b = max(1, int(rate * block))
    m = (n + b - 1) // b
    pad = np.zeros(m * b, dtype=np.float32)
    pad[:n] = side
    rms = np.sqrt((pad.reshape(m, b) ** 2).mean(1))
    peak = rms.max()
    if peak < floor:
        return np.ones(n, dtype=np.float32)
    key = np.clip(rms / peak, 0, 1)
    ka, kr = np.exp(-block / attack), np.exp(-block / release)
    sm, v = np.zeros(m), 0.0
    for i, k in enumerate(key):
        c = ka if k > v else kr
        v = c * v + (1 - c) * k
        sm[i] = v
    # straight lines between the blocks: a stepped gain would be heard as a rustle
    at = (np.arange(m) + 0.5) * b
    return np.interp(np.arange(n), at, 10 ** (-depth_db * sm / 20)).astype(np.float32)


# ---------------------------------------------------------------- real sounds


def source_path(src_dir, key):
    for f in sorted(os.listdir(os.path.join(src_dir, "fx"))):
        if os.path.splitext(f)[0] == key:
            return os.path.join(src_dir, "fx", f)
    raise FileNotFoundError(f"{key} not in {src_dir}/fx")


def render_cue(cue, src_dir, tempo=72):
    """The cue as stereo samples from its start to its end; second `hit` sounds at the anchor."""
    t0, at, t1 = cue_times(cue, tempo)
    rate, n = cue.get("rate", 1.0), int(round((t1 - t0) * SR))
    start = cue.get("hit", 0.0) + (t0 - at) * rate
    if start < 0:
        raise ValueError(f"{cue['id']}: the recording starts {-start:.2f} s too late")
    chain = [f"aresample={SR}"]
    chain += [f"asetrate={SR * rate:.3f}", f"aresample={SR}"] if rate != 1 else []
    chain += [f"highpass=f={cue['hp']}:poles=2"] if "hp" in cue else []
    chain += [f"lowpass=f={cue['lp']}:poles=2"] * 2 if "lp" in cue else []
    chain += [f"equalizer=f={f}:t=q:w={q}:g={g}" for f, g, q in cue.get("eq", [])]
    raw = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-ss",
            f"{start:.4f}",
            "-t",
            f"{(t1 - t0) * rate + 0.2:.4f}",
            "-i",
            source_path(src_dir, cue["key"]),
            "-af",
            ",".join(chain),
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
    x = np.frombuffer(raw, np.float32).reshape(-1, 2)
    if len(x) < n:
        raise ValueError(f"{cue['id']}: the recording ends {(n - len(x)) / SR:.2f} s too early")
    x = score.pan(x[:n], cue.get("pan", 0.0), cue.get("width", 1.0))
    g = envelope(cue.get("env"), n, t0 - at) * 10 ** (cue.get("gain", 0.0) / 20)
    fi, fo = (min(int(cue.get(k, 0.02) * SR), n) for k in ("fade_in", "fade_out"))
    g[:fi] *= fade_curve(fi, "in")
    g[n - fo :] *= fade_curve(fo, "out")
    return (x * g[:, None]).astype(np.float32)


def place_cues(cues, src_dir, n, tempo=72):
    bus = {b: np.zeros((n, 2), np.float32) for b in BUSES}
    placed = []
    for cue in cues:
        t0, at, t1 = cue_times(cue, tempo)
        score.put(bus[cue["bus"]], int(round(t0 * SR)), render_cue(cue, src_dir, tempo))
        placed.append(
            {
                "id": cue["id"],
                "key": cue["key"],
                "from": round(t0, 3),
                "hit": round(at, 3),
                "to": round(min(t1, n / SR), 3),
            }
        )
    return bus, placed


# ---------------------------------------------------------------- master


def write_wav(path, x, bits=24, rate=SR):
    """Write stereo float samples through ffmpeg (24-bit PCM, or 32-bit float with bits=32)."""
    codec = "pcm_s24le" if bits == 24 else "pcm_f32le"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "f32le",
            "-ar",
            str(rate),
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


def measure(path):
    """Integrated loudness (LUFS), loudness range (LU) and true peak (dBTP), from ffmpeg ebur128."""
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


def limit(x, tp, look=0.004, release=0.12):
    """Peak limiter: looks ahead, turns down without a corner, measures between samples (4x)."""
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    from scipy.signal import resample_poly

    ceiling = 10 ** (tp / 20)
    peak = np.abs(resample_poly(x, 4, 1, axis=0)).max(1)[: 4 * len(x)].reshape(-1, 4).max(1)
    need = np.minimum(1, ceiling / np.maximum(peak, 1e-9))
    w = int(look * SR)
    held = minimum_filter1d(need, 2 * w + 1)
    c, g, v = np.exp(-1 / (release * SR)), np.empty_like(held), 1.0
    for i, h in enumerate(held):  # falls at once, comes back slowly
        v = h if h < v else 1 - (1 - v) * c if 1 - (1 - v) * c < h else h
        g[i] = v
    g = uniform_filter1d(g, w)
    return (x * g[:, None]).astype(np.float32), float(-20 * np.log10(g.min()))


def narrow(x, side_db=-2.5, bass_hz=140):
    """Bass in the middle and the sides a little lower, so a phone's one speaker loses nothing."""
    mid, side = x.mean(1, keepdims=True), (x[:, :1] - x[:, 1:]) / 2
    side = score.filt(side, "high", bass_hz) * 10 ** (side_db / 20)
    return np.hstack([mid + side, mid - side]).astype(np.float32)


def master(mix, tmp, lufs, tp):
    """Gain to the loudness target and the limiter, repeated until both numbers are met."""
    raw, gain, cut = os.path.join(tmp, f"_master{os.getpid()}.wav"), 0.0, 0.0
    for _ in range(8):
        y, cut = limit(mix * 10 ** (gain / 20), tp - 0.35)  # peaks count at any loudness
        write_wav(raw, y, bits=32)
        off = lufs - measure(raw)["integrated_lufs"]
        if abs(off) < 0.1:
            break
        gain += off
    os.remove(raw)
    return y, {"gain_db": round(gain, 2), "limiter_max_db": round(cut, 2)}


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2

    def opt(name, default):
        return argv[argv.index(name) + 1] if name in argv else default

    src_dir, out_dir, cut = argv[0], argv[1], opt("--cut", "wide")
    stems = os.path.join(out_dir, "stems")
    os.makedirs(stems, exist_ok=True)
    notes = json.load(open(os.path.join(HERE, "score.json")))
    sheet = json.load(open(os.path.join(HERE, "cues.json")))
    tempo = notes["tempo"]
    n = int(round(notes["cuts"][cut]["bars"] * 240 / tempo * SR))

    def stem(name):
        return os.path.join(stems, f"{cut}_{name}.wav")

    if "--again" in argv:
        music = {k: score.load(stem(k))[:n] for k in MUSIC}
    else:
        music = score.render(cut, src_dir, sheet=notes)
    bus, placed = place_cues(sheet["cuts"][cut], src_dir, n, tempo)
    both = sum(music.values())
    # the air behind makes room for the music, and both for the thunder and the bell
    bus["beds"] *= duck_gain(np.abs(both).mean(1), sheet["duck_beds_db"], release=0.6)[:, None]
    dip = duck_gain(np.abs(bus["place"]).mean(1), sheet["duck_music_db"], release=0.5)[:, None]
    for name, x in {**music, **bus}.items():
        write_wav(stem(name), x, bits=32)
    mix = both * dip + bus["beds"] * dip + bus["place"]
    mix = narrow(mix)
    end = int(sheet["fade_end_s"] * SR)  # to silence with the picture
    mix[:240] *= fade_curve(240, "in")[:, None]
    mix[n - end :] *= (fade_curve(end, "out") ** 2)[:, None]
    mix, notes_on_master = master(mix, out_dir, float(opt("--lufs", -16)), float(opt("--tp", -1.5)))
    wav, m4a = (os.path.join(out_dir, f"{cut}.{e}") for e in ("wav", "m4a"))
    write_wav(wav, mix, bits=24)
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
    report = {
        "cut": cut,
        "duration_s": round(n / SR, 4),
        "wav": measure(wav),
        "m4a": measure(m4a),
        "clipped_samples": int((np.abs(mix) >= 0.9999).sum()),
        "master": notes_on_master,
        "cues": placed,
    }
    video = opt("--video", None)
    if video:
        film = os.path.join(out_dir, f"{cut}_with_sound.mp4")
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-i",
                video,
                "-i",
                m4a,
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-c",
                "copy",
                "-movflags",
                "+faststart",
                film,
            ],
            check=True,
        )
        report["film"] = film
    json.dump(report, open(os.path.join(out_dir, f"{cut}-sound.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in report.items() if k != "cues"}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
