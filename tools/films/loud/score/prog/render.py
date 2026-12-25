"""Play score.json: recorded drums, cymbals and brass, and a synthesized bass, voice, pad and effects.

    render.py SRC_DIR OUT_DIR [--only stem,stem]

Writes one 32-bit float stereo WAV per stem (48 kHz, exactly the film's length) into OUT_DIR/stems.
Every small difference in time and touch comes from the fixed seed in the score, so the same input gives
the same samples. A sixteenth is 5000 samples: the grid is exact. Needs numpy, scipy and ffmpeg.
"""

import glob
import json
import os
import re
import subprocess
import sys

import numpy as np
from scipy.fft import next_fast_len
from scipy.signal import butter, fftconvolve, resample, sosfilt

SR, S16 = 48000, 5000
HERE = os.path.dirname(os.path.abspath(__file__))
SEMI = {
    "C": 0,
    "C#": 1,
    "Db": 1,
    "D": 2,
    "D#": 3,
    "Eb": 3,
    "E": 4,
    "F": 5,
    "F#": 6,
    "Gb": 6,
    "G": 7,
    "G#": 8,
    "Ab": 8,
    "A": 9,
    "A#": 10,
    "Bb": 10,
    "B": 11,
}
STEMS = ("snares", "tenors", "bassdrums", "cymbals", "kick", "bass", "brass", "voice", "pad", "fx")


# ------------------------------------------------------------ helpers
def midi(name):
    m = re.fullmatch(r"([A-G][#b]?)(-?\d)", name)
    return SEMI[m[1]] + 12 * (int(m[2]) + 1)


def hz(k):
    return 440 * 2 ** ((k - 69) / 12)


def at(bar, s16=0.0):
    return int(round(((bar - 1) * 16 + s16) * S16))


def db(x):
    return 10 ** (x / 20)


def load(path):
    raw = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-i",
            path,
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
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def write(path, x):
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
            "pcm_f32le",
            path,
        ],
        input=x.astype(np.float32).tobytes(),
        check=True,
    )


def shift(x, semis):
    if abs(semis) < 0.005:
        return x
    n = next_fast_len(len(x))
    m = int(round(n * 2 ** (-semis / 12)))
    pad = np.vstack([x, np.zeros((n - len(x), 2), np.float32)])
    return resample(pad, m, axis=0)[: int(len(x) * 2 ** (-semis / 12))].astype(np.float32)


def filt(x, kind, f, order=2):
    return sosfilt(butter(order, np.array(f) / (SR / 2), kind, output="sos"), x, axis=0).astype(
        np.float32
    )


def bell(x, f, gain, q=0.9):
    """One parametric band (RBJ peaking filter)."""
    a, w = 10 ** (gain / 40), 2 * np.pi * f / SR
    al, c = np.sin(w) / (2 * q), np.cos(w)
    b = np.array([1 + al * a, -2 * c, 1 - al * a, 1 + al / a, -2 * c, 1 - al / a]) / (1 + al / a)
    return sosfilt(b[None], x, axis=0).astype(np.float32)


def shelf(x, f, gain):
    low = filt(x, "low", f, 1)
    return low + (x - low) * db(gain)


def level(x, win=480):
    m = x if x.ndim == 1 else x.mean(1)
    return np.sqrt(np.maximum(np.convolve(m**2, np.ones(win) / win, "same"), 0))


def fades(n, rise, fall):
    g = np.ones(n, np.float32)
    rise, fall = min(int(rise), n), min(int(fall), n)
    if rise:
        g[:rise] *= np.sin((np.arange(rise) + 0.5) / rise * np.pi / 2)
    if fall:
        g[n - fall :] *= np.cos((np.arange(fall) + 0.5) / fall * np.pi / 2)
    return g


def put(buf, i, x):
    a, b = max(i, 0), min(i + len(x), len(buf))
    if b > a:
        buf[a:b] += x[a - i : b - i]


def pan(x, p, width=1.0):
    mid, side = x.mean(1), (x[:, 0] - x[:, 1]) / 2 * width
    th = (p + 1) * np.pi / 4
    return np.stack([mid * np.cos(th) * 1.414 + side, mid * np.sin(th) * 1.414 - side], 1).astype(
        np.float32
    )


def drive(x, amount):
    """Soft saturation that leaves small signals alone."""
    return (np.tanh(x * amount) / amount).astype(np.float32)


def room(seconds, seed, pre=0.012, slap=(), hp=180, lp=7000):
    """A room made by us: exponentially falling noise, highs falling faster, with early echoes."""
    rng = np.random.default_rng(seed)
    n = int(seconds * 1.3 * SR)
    t = np.arange(n) / SR
    out = np.zeros((n + int(pre * SR), 2), np.float32)
    for lo, hi, k in ((hp, 700, 1.0), (700, 2500, 0.85), (2500, lp, 0.55)):
        band = filt(rng.standard_normal((n, 2)), "band", (lo, hi))
        out[int(pre * SR) :] += band * (10 ** (-3 * t / (seconds * k)))[:, None]
    out /= np.sqrt((out**2).sum(0).mean())
    for ms, g, p in slap:
        i = int(ms / 1000 * SR)
        out[i, 0] += db(g) * (1 - p) * 0.7
        out[i, 1] += db(g) * (1 + p) * 0.7
    return out


def wet(x, ir, gain):
    y = np.stack(
        [fftconvolve(0.7 * x[:, c] + 0.3 * x[:, 1 - c], ir[:, c])[: len(x)] for c in (0, 1)], 1
    )
    return x + y.astype(np.float32) * db(gain)


# ------------------------------------------------------------ recorded drums
class Hits:
    """Single strokes, cut to their start, brought to one peak, tuned on demand."""

    def __init__(self, src):
        self.src, self.cache = src, {}

    def get(self, rel, semis=0.0, keep=2.0, hp=None, decay=None, start_at=0.25):
        """decay: seconds to fall by 8.7 dB more than the recording does, with a harder first 6 ms."""
        key = (rel, round(semis, 3), keep, hp, decay, start_at)
        if key not in self.cache:
            x = load(os.path.join(self.src, rel))
            a = np.abs(x).max(1)
            start = max(0, int(np.argmax(a > start_at * a.max())) - 96)
            x = shift(x[start : start + int((keep + 0.2) * SR * 2 ** (semis / 12))], semis)
            if hp:
                x = filt(x, "high", hp)
            x = x[: int(keep * SR)]
            if decay:
                t = np.arange(len(x)) / SR
                x = x * (np.exp(-t / decay) * (1 + 1.3 * np.exp(-t / 0.006)))[:, None]
            x = x / np.abs(x).max() * fades(len(x), 24, min(0.3 * SR, len(x) * 0.4))[:, None]
            self.cache[key] = x
        return self.cache[key]


MS = "VSCO-2-CE/VSCO 1 Percussion/drums/snare/drum3_marching/snare3_"
TN = "VSCO-2-CE/VSCO 1 Percussion/drums/tenor/tenor_lower/tenor_"
BR = "karoryfer.big-rusty-drums/Samples/"
CL = "VCSL/Idiophones/Struck Idiophones/Clash Cymbals "
STROKES = {  # sign: (dB, marching take, tight snare layer, [(sixteenths, dB)])
    "R": (0, ("rimshot_ff_1", "fff_1", "rimshot_ff_1", "f_2"), "rims_vl5", [(0, 0)]),
    "A": (-3.5, ("f_1", "f_2", "rimshot_f_1", "f_2"), "rims_vl4", [(0, 0)]),
    "x": (-11, ("p_1", "p_2", "p_3", "p_4"), "vl4", [(0, 0)]),
    "o": (-18, ("pp_1", "pp_2", "ppp_1", "ppp_2"), "vl3", [(0, 0)]),
    "D": (-8, ("mp_1", "p_1", "mp_1", "p_3"), "vl4", [(0, 0), (0.5, -1.5)]),
    "f": (-2, ("f_1", "f_2", "rimshot_f_1", "f_2"), "rims_vl5", [(-0.22, -9), (0, 0)]),
    "Z": (-10, ("p_1", "p_2", "p_3", "p_4"), "vl4", [(0, 0), (0.25, -2), (0.5, -1), (0.75, -2)]),
    "k": (-7, ("click_1", "click_2", "click_1", "click_2"), None, [(0, 0), (0.5, -3)]),
}


def play_snares(score, hits, n, rng):
    """Four snare drummers. Each keeps his own small lead or lag; accents sit tighter than taps."""
    out = np.zeros((n, 2), np.float32)
    own = [0.0, 0.0022, -0.0018, 0.0036]
    where = [-0.15, 0.3, -0.5, 0.55]
    tune = [3.0, 3.4, 2.6, 3.8]
    strokes = [
        (int(bar), i, c)
        for bar, t in score["drums"]["snare"].items()
        for i, c in enumerate(t)
        if c != "."
    ]
    strokes += [tuple(e) for e in score.get("extra", {}).get("snare", [])]
    ramp = score["ramps"]["snare"]
    for bar, i, c in strokes:
        gain, march, tight, times = STROKES[c]
        swell = 0.0
        if (
            str(bar) in ramp
        ):  # a roll or a bar that grows: [from, to, dB at the start, dB at the end]
            q0, q1, g0, g1 = ramp[str(bar)]
            if q0 <= i <= q1:
                swell = g0 + (g1 - g0) * (i - q0) / (q1 - q0)
        for p in range(4):
            for k, (dt, g2) in enumerate(times):
                t = at(bar, i + dt) + int(
                    SR
                    * (
                        own[p] * (0.5 if c in "RA" else 1)
                        + rng.normal(0, 0.0012 if c in "RA" else 0.0024)
                    )
                )
                rr = int(rng.integers(1, 5))
                if tight is None:
                    x = hits.get(f"{MS}{march[(p + k) % 2]}.wav", tune[p] - 2, 0.2, 600)
                    put(
                        out,
                        t - 96,
                        pan(x, where[p], 0.6) * db(gain + g2 + swell + rng.normal(0, 0.8) - 7),
                    )
                    continue
                g = db(gain + g2 + swell + rng.normal(0, 0.8) - 7)
                name = ("trimshot", "tall_") if "rims" in tight else ("tcenter", "tall_")
                d = (
                    0.055 if c in "RAf" else 0.03
                )  # a tight marching head: taps are over before the next one
                dry = hits.get(
                    f"{BR}snare_14/{name[0]}/top/sn_tall_{tight}_rr{rr}.flac", tune[p], 0.25, 170, d
                )
                wires = hits.get(
                    f"{BR}snare_14/{name[0]}/btm/sn_tall_{tight}_rr{rr}.flac", tune[p], 0.3, 400, d
                )
                m = hits.get(f"{MS}{march[(p + k) % 4]}.wav", tune[p] - 1.5, 0.45, 190, d, 0.6)
                for y, w in ((dry, 0.45), (wires, 0.55), (m, 0.55)):
                    put(out, t - 96, pan(y, where[p], 0.6) * (g * w))
    out = bell(bell(bell(filt(out, "high", 170, 3), 420, -3, 1.2), 2600, 4, 0.8), 6500, 3, 0.7)
    out = drive(out, 1.4)
    return wet(out, room(0.5, 5, 0.008, ((27, -9, -0.6), (41, -11, 0.7))), -15)


TENOR = {1: ("F4", 0.05), 2: ("Eb4", -0.25), 3: ("C4", 0.3), 4: ("Ab3", -0.5), 5: ("F3", 0.55)}


def play_tenors(score, hits, n, rng):
    """Two tenor players on tuned drums (F4 Eb4 C4 Ab3 F3, the notes of the hook's own chord)."""
    out = np.zeros((n, 2), np.float32)
    for bar, text in score["drums"]["tenor"].items():
        for i, c in enumerate(text):
            if c == ".":
                continue
            soft = c in "abcde"
            d = "abcde".index(c) + 1 if soft else int(c)
            note, p = TENOR[d]
            lone = text[max(0, i - 1) : i] in (".", "") and text[i + 1 : i + 2] in (".", "")
            for q in range(2):
                take = ("mf_%d" if soft else "fff_%d") % int(rng.integers(1, 5))
                semis = midi(note) - 59.55 + (0.12 if q else -0.1)
                x = hits.get(f"{TN}{take}.wav", semis, 0.7, 90)
                t = at(int(bar), i) + int(SR * ((0.003 if q else 0) + rng.normal(0, 0.0018)))
                put(
                    out,
                    t - 96,
                    pan(x, p + (0.12 if q else -0.12), 0.7)
                    * db((-9 if soft else 0) + (1.5 if lone else -1) + rng.normal(0, 0.7) - 9),
                )
    out = bell(bell(filt(out, "high", 130, 2), 480, -2, 1), 3200, 4, 0.8)
    return wet(drive(out, 1.2), room(0.7, 6, 0.01, ((33, -9, 0.6), (52, -12, -0.7))), -14)


BASSD = {
    1: ("tom_18/mallet/cl/t18_m_vl7", "C3", 59.55 - 24 + 24.0, -0.65),
    2: ("tom_18/mallet/cl/t18_m_vl7", "Ab2", None, -0.3),
    3: ("tom_18/mallet/cl/t18_m_vl7", "F2", None, 0.05),
    4: ("tom_18/mallet/cl/t18_m_vl7", "C2", None, 0.35),
    5: ("tom_22/mallet/cl/t22_m_vl7", "Ab1", None, 0.65),
}
ROOT = {"tom_18": 35.75, "tom_22": 30.5}  # the takes' lowest partial as a MIDI number


def play_bassdrums(score, hits, n, rng):
    """Five bass drummers in a row from left to right; U is all five."""
    out = np.zeros((n, 2), np.float32)
    for bar, text in score["drums"]["bassdrum"].items():
        for i, c in enumerate(text):
            if c == ".":
                continue
            who = range(1, 6) if c in "Uu" else [int(c)]
            for d in who:
                stem, note, _, p = BASSD[d]
                semis = midi(note) - ROOT[stem[:6]]
                rr = int(rng.integers(1, 5))
                x = hits.get(f"{BR}{stem}_rr{rr}.flac", semis, 0.55, 50)
                click = hits.get(
                    f"{BR}{stem.replace('mallet', 'center').replace('_m_', '_')}_rr{rr}.flac",
                    semis * 0.5 + 2,
                    0.12,
                    900,
                )
                lo = score["ramps"]["bassdrum"].get(bar)
                swell = lo[2] + (lo[3] - lo[2]) * (i - lo[0]) / (lo[1] - lo[0]) if lo else 0
                g = db({"U": -6.5, "u": -14}.get(c, -1.0) + rng.normal(0, 0.6) - 8 + swell)
                t = at(int(bar), i) + int(SR * rng.normal(0, 0.0016 if c in "Uu" else 0.0022))
                put(out, t - 96, pan(x, p, 0.4) * g)
                put(out, t - 96, pan(click, p, 0.4) * g * 0.35)
    out = bell(bell(filt(out, "high", 80, 2), 300, -3, 1), 2200, 6, 0.8)
    return wet(drive(out, 1.2), room(0.7, 7, 0.012, ((38, -9, -0.6), (59, -12, 0.7))), -15)


def play_cymbals(score, hits, n, rng):
    out = np.zeros((n, 2), np.float32)
    big = (
        CL + "2/cymbal_crash2_fff1.wav",
        CL + "2/cymbal_crash2_fff2.wav",
        CL + "1/cymbal_crash1_ff3.wav",
    )
    k = 0
    for bar, text in sorted(score["drums"]["cymbal"].items(), key=lambda b: int(b[0])):
        for i, c in enumerate(text):
            if c == ".":
                continue
            t = at(int(bar), i)
            if c in "Xm":
                for j in range(2):
                    x = hits.get(big[(k + j) % 3], 0, 5.0 if int(bar) == 21 else 3.0, 300)
                    put(
                        out,
                        t - 96,
                        pan(x, -0.5 if j else 0.5, 1) * db((0 if c == "X" else -5) - 9 - 2 * j),
                    )
                k += 1
            elif c == "s":
                x = hits.get(CL + f"1/cymbal_crash1_short{1 + k % 2}.wav", 0, 0.34, 350)
                x = x * (np.exp(-np.arange(len(x)) / SR / 0.11))[:, None]
                put(out, t - 96, pan(x, 0.45 if i % 2 else -0.45, 1) * db(-9 + rng.normal(0, 0.6)))
                k += 1
            else:
                x = hits.get(
                    "VSCO-2-CE/VSCO 1 Percussion/varMetal/Cymbals/clash/crash_hit_ff_verytight.wav",
                    0,
                    0.17,
                    2500,
                )
                put(
                    out,
                    t - 96 + int(SR * rng.normal(0, 0.002)),
                    pan(x, 0.35 if i % 4 else -0.35, 1) * db(-12 + rng.normal(0, 0.8)),
                )
    return shelf(bell(filt(out, "high", 300, 2), 3400, -2.5, 1.2), 9000, 1.5)


def play_kick(score, hits, n, rng):
    """The modern kick (a falling sine under a recorded kick and concert bass drum) and the backbeat."""
    out = np.zeros((n, 2), np.float32)
    m = int(0.34 * SR)
    t = np.arange(m) / SR
    f = 47 + 95 * np.exp(-t / 0.022) + 260 * np.exp(-t / 0.004)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.13) * fades(m, 16, 0.1 * SR)
    body = np.tanh(1.8 * body) / 1.1
    for bar, text in score["drums"]["kick"].items():
        for i, c in enumerate(text):
            if c != ".":
                g = db(-6 + (0 if c == "K" else -6))
                a = at(int(bar), i)
                put(out, a, np.stack([body, body], 1) * g)
                x = hits.get(f"{BR}kick_24/kick/kick/k_vl7_rr{1 + i % 4}.flac", 2, 0.2, 900)
                put(out, a - 96, x * g * 0.5)
                y = hits.get(
                    f"VSCO-2-CE/Percussion/BDrumNewhit_v7_rr{1 + i % 2}_Sum.wav", 0, 0.5, 60
                )
                put(out, a - 96, y * g * 0.22)
    snap = np.zeros((n, 2), np.float32)
    noise = np.random.default_rng(3).standard_normal((int(0.2 * SR), 2))
    noise = filt(noise, "band", (1200, 9000)) * np.exp(-np.arange(len(noise)) / SR / 0.05)[:, None]
    noise = noise / np.abs(noise).max() * fades(len(noise), 48, 2400)[:, None]
    for bar, text in score["drums"]["clap"].items():
        for i, c in enumerate(text):
            if c != ".":
                g, a = db(-7 + (0 if c == "C" else -7)), at(int(bar), i)
                for rr, p in ((1, -0.3), (3, 0.3)):
                    x = hits.get(
                        f"{BR}snare_14/primshot/oh/sn_prep_rims_vl7_rr{rr}.flac", -1.5, 0.4, 130
                    )
                    put(snap, a - 96 + (rr - 1) * 60, pan(x, p, 1) * g * 0.6)
                put(snap, a, noise * g * 0.3)
    snap = wet(bell(snap, 210, 3, 1.2), room(0.9, 8, 0.0), -9)
    return out + snap


# ------------------------------------------------------------ recorded brass
BANK = {
    "trumpet": ("Brass/Trumpet", "v3", "v3"),
    "trombone": ("Brass/Tenor Trombone", "v4", "v3"),
    "horn": ("Brass/F Horn", "v3", "v3"),
    "tuba": ("Brass/Tuba", "v2", None),
}


def off_pitch(x, f0, partials=(1, 2, 3, 4)):
    n = len(x)
    power = np.abs(np.fft.rfft(x * np.hanning(n), 8 * n)) ** 2
    df, cents, weight = SR / (8 * n), [], []
    for k in partials:
        a, b = (int(k * f0 * 2 ** (c / 1200) / df) for c in (-70, 70))
        i = np.arange(max(a, 1), b)
        cents.append((1200 * np.log2(i * df / (k * f0)) * power[i]).sum() / power[i].sum())
        weight.append(np.sqrt(power[i].sum()))
    return float(np.average(cents, weights=weight))


class Brass:
    """Short takes for the attack, long takes for held notes; names in the files stand an octave low."""

    def __init__(self, src, inst):
        folder, vs, vl = BANK[inst]
        self.takes, self.cache = {"stac": {}, "sus": {}}, {}
        for kind, v in (("stac", vs), ("sus", vl)):
            for p in sorted(glob.glob(os.path.join(src, "VSCO-2-CE", folder, kind, "*.wav"))):
                m = re.search(r"_([A-G]#?)(\d)_(v\d)_", os.path.basename(p))
                if v and m and m[3] == v:
                    self.takes[kind].setdefault(midi(f"{m[1]}{int(m[2]) + 1}"), []).append(p)

    def take(self, kind, key, desk):
        roots = sorted(self.takes[kind], key=lambda r: abs(r - key) + (0.3 if r > key else 0))
        root = roots[1] if desk == 1 and len(roots) > 1 and abs(roots[1] - key) <= 3 else roots[0]
        paths = self.takes[kind][root]
        path = paths[desk % len(paths)]
        if (path, key) not in self.cache:
            x = load(path)
            e = level(x)
            top = int(e[: int(1.0 * SR)].argmax())
            seg = x[top : top + int((0.2 if kind == "stac" else 1.5) * SR)].mean(1)
            cents = np.clip(off_pitch(seg, hz(root)), -45, 45)
            x = shift(x, key - root - cents / 100)
            e = level(x)
            peak = (
                e[: int(0.6 * SR)].max()
                if kind == "stac"
                else np.median(e[int(0.5 * SR) : int(2.5 * SR)])
            )
            full = int(
                np.argmax(e > 0.8 * peak)
            )  # the rise that leads to the note, not a breath before it
            low = np.nonzero(e[:full] < 0.35 * peak)[0]
            half = int(low[-1]) if len(low) else 0
            x = x / peak
            if kind == "sus":  # even out slow swells
                x = x * (np.clip(level(x, SR // 6), 0.3, 3) ** -0.8)[:, None]
            if kind == "stac":  # short notes: what counts is the pitch just after the attack
                more = np.clip(
                    off_pitch(x[half + 2900 : half + 12500].mean(1), hz(key), (1, 2, 3)), -45, 45
                )
                x, half = shift(x, -more / 100), int(half * 2 ** (more / 1200))
            self.cache[(path, key)] = (x, half)
        return self.cache[(path, key)]


def notes(score, voice):
    """[(start sample, end sample, bar, sixteenth, [keys])]"""
    out = []
    for bar, text in sorted(score["parts"].get(voice, {}).items(), key=lambda b: int(b[0])):
        s = 0
        for tok in text.split():
            names, d = tok.split(":")
            if names != "-":
                out.append(
                    (
                        at(int(bar), s),
                        at(int(bar), s + float(d)),
                        int(bar),
                        s,
                        [midi(k) for k in names.split("+")],
                    )
                )
            s += float(d)
    return out


def play_brass(score, src, n, rng):
    dry = np.zeros((n, 2), np.float32)
    lv = sorted((float(b), v) for b, v in score["brass_level"].items())
    for name, v in score["voices"].items():
        bank = Brass(src, v["inst"])
        line = np.zeros((n, 2), np.float32)
        for a, b, bar, s, keys in notes(score, name):
            base = [g for bb, g in lv if bb <= bar + s / 16 + 1e-6][-1]
            touch = {0: 1.0, 8: 1.0}.get(s, 0.0)
            for desk in (0, 1):
                late = int(SR * (0.003 * desk + rng.normal(0, 0.002) - v.get("ahead", 0) / 1000))
                g = db(base + touch + v["gain"] - 3 * desk + rng.normal(0, 0.5) - 10)
                cents = (4 if desk else -3) + rng.normal(0, 1.5)
                p = v["pan"] + (0.14 if desk else -0.08)
                dur = b - a
                x, half = bank.take("stac", keys[0], desk)
                rel = 0.05 * SR if dur <= 3 * S16 else 0.11 * SR
                m = min(len(x), int(half + min(dur, 4 * S16) - 0.012 * SR + rel))
                y = x[:m] * fades(m, 24, rel)[:, None]
                put(line, a - half + late, pan(shift(y, cents / 100), p, 0.6) * g)
                if (
                    dur > 3 * S16 and bank.takes["sus"]
                ):  # hold: the long take grows out of the attack
                    x, half2 = bank.take("sus", keys[0], desk)
                    skip = half2 + int(0.12 * SR)
                    m = int(dur - 0.05 * SR + 0.16 * SR)
                    if bar == 21:
                        m = int(2.6 * SR)
                    y = x[skip : skip + m]
                    m = len(y)
                    t = np.arange(m) / SR
                    shape = (
                        0.72 + 0.35 * np.clip(t / (dur / SR), 0, 1)
                        if bar != 21
                        else np.exp(-t / 1.1) * 0.95
                    )
                    y = (
                        y
                        * (fades(m, 0.09 * SR, (0.13 if bar != 21 else 1.4) * SR) * shape)[:, None]
                    )
                    put(
                        line,
                        a + int(0.05 * SR) + late,
                        pan(shift(y, cents / 100), p, 0.6) * g * 0.8,
                    )
        line = filt(line, "high", {"tuba": 60, "trombone": 110, "horn": 120}.get(v["inst"], 220))
        dry += line
    dry = bell(bell(drive(dry, 1.6), 380, -2, 0.9), 2300, 3, 0.8)
    return wet(dry, room(1.3, 11, 0.02, ((44, -11, 0.7), (63, -12, -0.7)), 250, 8000), -12)


# ------------------------------------------------------------ synthesizer
CR = 240  # samples between control points (5 ms)


def additive(f, amp_of, n_partials, phase0=0.0):
    """Sum of sines on a gliding fundamental: no aliasing, filters are simply the partials' levels.
    f: Hz per sample. amp_of(k, f_control) gives partial k's level at the control points."""
    n = len(f)
    ph = 2 * np.pi * np.cumsum(f) / SR + phase0
    c = np.arange(0, n + CR, CR)
    fc = f[np.minimum(c, n - 1)]
    x, i = np.arange(n), np.zeros(n)
    for k in range(1, n_partials + 1):
        g = amp_of(k, fc) * np.clip((17000 - k * fc) / 3000, 0, 1)
        if np.max(np.abs(g)) > 1e-5:
            i += np.interp(x, c, g) * np.sin(k * ph + 0.7 * k * k)
    return i


def glide_line(line, n, ms, start=None):
    """Hz per sample of a line, sliding over `ms` where notes touch."""
    f = np.full(n, float(hz(line[0][4][0])))
    for a, b, *_, keys in line:
        f[a:] = hz(keys[0])
    lf = np.log2(f)
    k = max(1, int(ms / 1000 * SR))
    c = np.concatenate([np.full(k, lf[0]), lf])
    c = np.cumsum(c)
    lag = (c[k:] - c[:-k]) / k  # moving mean: lands exactly on the note
    return 2 ** np.concatenate([lag, np.full(max(0, n - len(lag)), lag[-1])])[:n]


def duck(score, n, depth, back):
    """Gain that makes room for each kick: down in 3 ms, back in `back` seconds."""
    g = np.zeros(n)
    m = int(0.45 * SR)
    t = np.arange(m) / SR
    dip = np.where(t < 0.003, t / 0.003, np.exp(-np.maximum(t - 0.05, 0) / back))
    for bar, text in score["drums"]["kick"].items():
        for i, c in enumerate(text):
            if c != ".":
                a = at(int(bar), i)
                w = dip * (1 if c == "K" else 0.6)
                g[a : a + m] = np.maximum(g[a : a + m], w[: max(0, min(m, n - a))])
    return db(-depth * g)[:, None].astype(np.float32)


def play_bass(score, n):
    line = notes(score, "bass")
    f = glide_line(line, n, 28)
    env, cut = np.zeros(n), np.full(n, 300.0)
    for a, b, bar, s, keys in line:
        m = b - a
        t = np.arange(m) / SR
        e = (0.68 + 0.32 * np.exp(-t / 0.18)) * fades(m, 0.004 * SR, 0.018 * SR)
        if bar == 21:
            e = np.exp(-t / 1.0) * fades(m, 0.004 * SR, 0.6 * SR)
        env[a:b] = e
        top = 2600 if bar >= 13 else 1900
        cut[a:b] = (
            260
            + top * np.exp(-t / 0.11)
            + (900 * np.sin(np.pi * np.clip(t / 0.6, 0, 1)) if m > 3 * S16 else 0)
        )
    ph = 2 * np.pi * np.cumsum(f) / SR
    sub = np.tanh(1.5 * np.sin(ph) * env) / 0.905 * 0.8
    cc = np.interp(np.arange(0, n + CR, CR), np.arange(n), cut)
    sides = []
    for det, p0 in (
        (1.0035, 0.0),
        (0.9968, 2.0),
    ):  # two saws an octave above the sub, opened by the envelope
        sides.append(
            additive(2 * f * det, lambda k, fc: 1 / k / np.sqrt(1 + (k * fc / cc) ** 4), 60, p0)
        )
    low = additive(
        f, lambda k, fc: (1 / k / np.sqrt(1 + (k * fc / cc) ** 4)) if k > 1 else 0 * fc, 60
    )
    growl = (
        np.stack(
            [sides[0] + 0.35 * sides[1] + low * 0.5, sides[1] + 0.35 * sides[0] + low * 0.5], 1
        )
        * env[:, None]
    )
    growl = filt(np.tanh(1.7 * growl) * 0.42, "high", 115, 2)
    growl = bell(bell(growl, 260, -2, 1), 1100, 2.5, 0.8)
    out = np.stack([sub, sub], 1) * 0.5 + growl * 0.66
    out = out * duck(score, n, 9, 0.075)
    # the break's soft bass: sine only
    soft = notes(score, "sub")
    if soft:
        g = glide_line(soft, n, 90)
        e = np.zeros(n)
        for a, b, bar, s, keys in soft:
            e[a:b] = 0.5
        e = np.convolve(e, np.hanning(9600) / np.hanning(9600).sum(), "same")
        p2 = 2 * np.pi * np.cumsum(g) / SR
        x = (np.sin(p2) + 0.25 * np.sin(2 * p2) + 0.12 * np.sin(3 * p2)) * e * 0.33
        out += np.stack([x, x], 1)
    return out.astype(np.float32)


VOWEL = {
    "oo": ((330, 1.0, 90), (750, 0.35, 110), (2500, 0.05, 200)),
    "oh": ((470, 1.0, 110), (850, 0.6, 130), (2700, 0.10, 220)),
    "ah": ((760, 1.0, 140), (1180, 0.75, 150), (2800, 0.28, 240), (3700, 0.12, 300)),
}


def formant(q, freq):
    """Level of a partial at `freq` for a mouth between oo (0), oh (0.5) and ah (1)."""

    def one(v):
        return sum(a / np.sqrt(1 + ((freq - f0) / b) ** 2) for f0, a, b in VOWEL[v])

    lo = one("oo") * (1 - np.clip(q * 2, 0, 1)) + one("oh") * np.clip(q * 2, 0, 1)
    return lo * (1 - np.clip(q * 2 - 1, 0, 1)) + one("ah") * np.clip(q * 2 - 1, 0, 1)


def play_voice(score, n):
    """A voice-like synthesizer: five singers from sines through moving vowels."""
    line = notes(score, "voxhook")
    base = glide_line(line, n, 34)
    env, open_ = np.zeros(n), np.zeros(n)
    tied = {at(b) for _, b in score["tied"]["voxhook"]}
    for i, (a, b, bar, s, keys) in enumerate(line):
        m, t = b - a, np.arange(b - a) / SR
        after = i + 1 < len(line) and line[i + 1][0] == b
        if bar in (1, 2):
            x = (np.arange(a, b)) / at(2, 8)
            env[a:b] = db(-15 + 15 * x**1.3)
            open_[a:b] = 0.12 + 0.88 * x**1.5
            if bar == 1:
                env[:9600] *= np.sin(np.arange(9600) / 9600 * np.pi / 2)
        elif bar in (11, 12):
            env[a:b] = 0.80 + 0.20 * np.sin(np.pi * t / t[-1])
            open_[a:b] = 0.34 + 0.32 * np.sin(np.pi * np.clip(t / t[-1], 0, 1))
        elif bar >= 21:
            env[a:b] = 0.5 * (np.exp(-t / (1.0 if bar == 22 else 5)))
            open_[a:b] = 0.35 + 0.3 * np.exp(-t / 0.3)
        else:
            env[a:b] = 0.5 * (0.75 + 0.25 * np.exp(-t / 0.15))
            open_[a:b] = 0.25 + 0.75 * (1 - np.exp(-t / 0.035))
        if not (after and bar in (1, 11, 12)):  # a small consonant between notes
            env[max(a, b - 900) : b] *= np.linspace(1, 0.12 if after else 0, min(900, m)) ** 0.7
        if a not in tied and bar not in (1, 2) and not (i and line[i - 1][1] == a and bar in (12,)):
            r = min(1500 if bar in (11,) else 260, m)
            env[a : a + r] *= np.linspace(0.1, 1, r) ** 0.6
    k = np.hanning(481) / np.hanning(481).sum()
    env, open_ = np.convolve(env, k, "same"), np.convolve(open_, k, "same")
    out = np.zeros((n, 2))
    t = np.arange(n) / SR
    c = np.arange(0, n + CR, CR)
    q = np.interp(c, np.arange(n), open_)
    for j, (oct_, cents, p, g) in enumerate(
        (
            (1, -7, -0.6, 1),
            (1, 6, 0.6, 1),
            (1, 0, 0, 1),
            (0.5, -4, -0.35, 0.7),
            (0.5, 5, 0.35, 0.7),
            (2, 3, 0.1, 0.16),
        )
    ):
        vib = 1 + 0.0032 * np.sin(2 * np.pi * (5.1 + 0.23 * j) * t + j)
        f = base * oct_ * 2 ** (cents / 1200) * vib
        y = additive(f, lambda h, fc: formant(q, h * fc) / h**0.55, 34, j * 1.3) * env * g
        out += np.stack([y * (1 - p) * 0.7, y * (1 + p) * 0.7], 1)
    air = (
        filt(np.random.default_rng(21).standard_normal((n, 2)), "band", (2500, 9000))
        * (env * open_)[:, None]
        * 0.05
    )
    out = filt(out * 0.16 + air * 0.35, "high", 150)
    ir = room(2.6, 12, 0.03, (), 250, 8000)
    long_ = wet(out, ir, -3)
    short = wet(out, room(1.1, 13, 0.02, (), 250, 8000), -11)
    w = np.zeros(n)  # wide space in the breath, the break and the end only
    w[: at(3)] = 1
    w[at(11) : at(13)] = 1
    w[at(21) :] = 1
    w = np.convolve(w, np.ones(2400) / 2400, "same")[:, None]
    return (long_ * w + short * (1 - w)).astype(np.float32)


def play_pad(score, n):
    out = np.zeros((n, 2))
    for a, b, bar, s, keys in notes(score, "pad"):
        soft = bar in (11, 12)
        end = bar >= 21
        rise, fall = (0.25, 0.22) if soft else (0.008, 0.03)
        if end:
            rise, fall = (0.02, 0.05) if bar == 21 else (0.03, 1.1)
        m = min(int(b - a + (fall * SR if not soft and not end else 0.1 * SR)), n - a)
        t = np.arange(m) / SR
        cut = (
            (700 + 500 * t)
            if soft
            else 1200 + 2600 * np.exp(-t / 0.5)
            if not end
            else 500 + 2200 * np.exp(-((t + (0 if bar == 21 else 1.667)) / 0.8))
        )
        cc = np.interp(np.arange(0, m + CR, CR), np.arange(m), cut)
        chord = np.zeros((m, 2))
        for key in keys:
            for det, p in ((-11, -0.9), (-4, 0.5), (3, -0.4), (12, 0.9)):
                f = np.full(m, hz(key) * 2 ** (det / 1200))
                y = additive(
                    f,
                    lambda k, fc: 1 / k / np.sqrt(1 + (k * fc / cc) ** 4),
                    int(min(40, 9000 / hz(key))),
                    key * 1.7 + det,
                )
                chord += np.stack([y * (1 - p), y * (1 + p)], 1) * 0.5
        g = 0.075 if soft else 0.05 * (0.75 if end else 1)
        e = fades(m, rise * SR, (fall if not end else (0.1 if bar == 21 else 1.0)) * SR)
        if end:
            e = e * np.exp(-(t + (0 if bar == 21 else 1.667)) / 1.6)
        put(out, a, chord * (e * g)[:, None])
    out = filt(out, "high", 170)
    d = duck(score, n, 8, 0.11)
    return wet((out * d).astype(np.float32), room(1.8, 14, 0.02, (), 300, 7000), -10)


# ------------------------------------------------------------ effects
def sweep(n, centre, octaves, amp, seed):
    """Noise through a band that moves: centre (Hz) and amp per sample, by overlapping short spectra."""
    rng = np.random.default_rng(seed)
    w, hop = 2048, 512
    win = np.sin(np.pi * (np.arange(w) + 0.5) / w)
    f = np.maximum(np.fft.rfftfreq(w, 1 / SR), 1)
    out = np.zeros((n + 2 * w, 2))
    for i in range(0, n + w, hop):
        c = centre[min(i, n - 1)]
        shape = np.exp(-0.5 * (np.log2(f / c) / octaves) ** 2) / np.sqrt(c / 1000)
        for ch in (0, 1):
            s = np.fft.rfft(rng.standard_normal(w) * win) * shape
            out[i : i + w, ch] += np.fft.irfft(s) * win
    return (out[w // 2 : w // 2 + n] * 0.5 * amp[:, None]).astype(np.float32)


def play_fx(score, hits, src, n):
    out = np.zeros((n, 2), np.float32)
    cres = "VSCO-2-CE/Percussion/susCymb1-cresc-Median_v1.wav"
    for j, e in enumerate(score["fx"]):
        g = db(e["gain"])
        if "at" in e:
            a = at(*e["at"])
        if e["kind"] in ("breath", "rise"):
            a, b = at(*e["from"]), at(*e["to"])
            m = b - a
            x = np.arange(m) / m
            tail = fades(m, 0.02 * SR, 0.012 * SR)
            if e["kind"] == "breath":
                # the first film second must be heard on a phone: it starts at a clear level, then grows
                out[a:b] += (
                    sweep(m, 500 * 14 ** (x**1.4), 0.9, db(-27 + 21 * x**1.6) * tail, 40) * g
                )
            else:
                out[a:b] += sweep(m, 700 * 12**x, 0.7, db(-30 + 22 * x) * tail, 41 + j) * g
                f = 180 * 2 ** (3 * x**1.5)
                y = (
                    additive(f, lambda k, fc: np.full(len(fc), 1 / k**1.3), 12)
                    * db(-38 + 22 * x)
                    * tail
                )
                out[a:b] += (np.stack([y, np.roll(y, 220)], 1) * g).astype(np.float32)
            c = load(os.path.join(src, cres))  # a real cymbal roll whose top is the end of the rise
            c = c / np.abs(c).max()
            top = int(level(c, 4800).argmax())
            k = min(top, m)
            seg = filt(c, "high", 300)[top - k : top] * fades(k, 0.3 * SR, 0.012 * SR)[:, None]
            out[b - k : b] += seg * g * (0.42 if e["kind"] == "breath" else 0.3)
        elif e["kind"] == "impact":
            m = int((2.6 if e.get("gong") else 1.5) * SR)
            t = np.arange(m) / SR
            f = hz(midi(e["note"])) + 75 * np.exp(
                -t / 0.05
            )  # the boom lands on the chord's own root
            y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(
                -t / (0.55 if e.get("gong") else 0.3)
            )
            y = np.tanh(1.6 * y) * fades(m, 40, 0.4 * SR) * 0.4
            put(out, a, np.stack([y, y], 1).astype(np.float32) * g)
            noise = sweep(
                m,
                300 + 6000 * np.exp(-t / 0.12),
                1.3,
                np.exp(-t / 0.22) * fades(m, 40, 0.3 * SR),
                60 + j,
            )
            put(out, a, noise * g * 0.32)
            for p, k in ((-0.4, 1), (0.4, 2)):
                x = hits.get(
                    f"VSCO-2-CE/VSCO 1 Percussion/drums/bass/bdrum_fff_{k}.wav", -2, 1.8, 45
                )
                put(out, a - 96, pan(x, p, 1) * g * 0.22)
            if e.get("gong"):
                x = load(os.path.join(src, "VSCO-2-CE/Percussion/gongHit_f.wav"))
                x = filt(x[1500 : 1500 + int(3.2 * SR)], "high", 120)
                x = x / np.abs(x).max() * fades(len(x), 200, 2.0 * SR)[:, None]
                put(out, a, x * g * 0.16)
        elif e["kind"] == "thunder":
            x = load(os.path.join(src, "usc/thunder_clap.flac"))
            lead = int(1.05 * SR)  # its loudest clap stands on the beat
            x = x[lead : lead + int(1.9 * SR)]
            x = bell(filt(x, "high", 45), 90, 4, 0.8) / np.abs(x).max()
            x = drive(x * 2.2, 1.0) * fades(len(x), 0.006 * SR, 1.6 * SR)[:, None]
            put(out, a - 240, x * g * 0.34)
        elif (
            e["kind"] == "whip"
        ):  # air that rushes past, from one side to the other, and stops on the beat
            a, b = at(*e["from"]), at(*e["to"])
            m, back = b - a, int(0.09 * SR)
            x = np.arange(m + back) / m
            y = sweep(
                m + back,
                900 * 5 ** np.minimum(x, 1) * np.exp(-6 * np.maximum(x - 1, 0)),
                0.6,
                np.minimum(x, 1) ** 2.5 * fades(m + back, 96, back),
                70 + j,
            ).mean(1)
            q = np.clip(x, 0, 1) * 1.6 - 0.8
            out[a : b + back] += (
                np.stack([y * (1 - q), y * (1 + q)], 1).astype(np.float32) * g * 0.45
            )
        elif e["kind"] == "bell":
            x = load(os.path.join(src, "VSCO-2-CE/Percussion/TB_hit_{}_rr1.wav".format(e["take"])))
            x = filt(x[: int(2.6 * SR)], "high", 500)
            put(out, a, x / np.abs(x).max() * fades(len(x), 24, 1.6 * SR)[:, None] * g * 0.2)
        elif e["kind"] == "fall":  # the room left behind when the drums stop
            m = int(2.2 * SR)
            t = np.arange(m) / SR
            f = hz(midi(e["note"])) + 50 * np.exp(-t / 0.12)
            y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.7) * fades(m, 200, SR) * 0.5
            put(out, a, (np.stack([y, y], 1) * g).astype(np.float32))
            put(
                out,
                a,
                sweep(
                    m, 5000 * np.exp(-t / 0.7) + 250, 1.0, np.exp(-t / 0.5) * fades(m, 200, SR), 80
                )
                * g
                * 0.5,
            )
    return out


def render(src, only=None):
    score = json.load(open(os.path.join(HERE, "score.json")))
    n = at(score["bars"] + 1)
    hits, s = Hits(src), score["seed"]
    r = np.random.default_rng
    jobs = {
        "snares": lambda: play_snares(score, hits, n, r(s)),
        "tenors": lambda: play_tenors(score, hits, n, r(s + 1)),
        "bassdrums": lambda: play_bassdrums(score, hits, n, r(s + 2)),
        "cymbals": lambda: play_cymbals(score, hits, n, r(s + 3)),
        "kick": lambda: play_kick(score, hits, n, r(s + 4)),
        "bass": lambda: play_bass(score, n),
        "brass": lambda: play_brass(score, src, n, r(s + 5)),
        "voice": lambda: play_voice(score, n),
        "pad": lambda: play_pad(score, n),
        "fx": lambda: play_fx(score, hits, src, n),
    }
    for name in STEMS:
        if not only or name in only:
            yield name, jobs[name]()


if __name__ == "__main__":
    import time

    src, out = sys.argv[1:3]
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
    os.makedirs(os.path.join(out, "stems"), exist_ok=True)
    t0 = time.time()
    for name, x in render(src, only):
        write(os.path.join(out, "stems", f"{name}.wav"), x)
        print(
            f"{name:10s} peak {20 * np.log10(np.abs(x).max() + 1e-9):6.1f} rms {20 * np.log10(np.sqrt((x**2).mean()) + 1e-9):6.1f}  {time.time() - t0:5.1f} s",
            flush=True,
        )
