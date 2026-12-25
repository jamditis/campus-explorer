"""Play score.json: analogue-style synthesizers, electronic drums, a hall and echoes, all made here by
calculation (synth.c for the oscillators and the filter). The same notes give the same samples.

`render(sheet)` returns {stem: stereo float array at 48 kHz}. mix.py puts the real sounds round them.
"""

import ctypes
import os
import re
import subprocess

import numpy as np
from scipy.signal import butter, fftconvolve, resample_poly, sosfilt

SR = 48000
OS = 2 * SR  # the oscillators and the filter run at twice the rate
HERE = os.path.dirname(os.path.abspath(__file__))
SEMI = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


# ---------------------------------------------------------------- reading the notes


def midi(name):
    m = re.fullmatch(r"([A-G])([#b]?)(-?\d)", name)
    return SEMI[m[1]] + {"#": 1, "b": -1, "": 0}[m[2]] + 12 * (int(m[3]) + 1)


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def sec(sheet, bar, beat=0.0):
    return ((bar - 1) * 4 + beat) * 60 / sheet["tempo"]


def notes(sheet, voice):
    """[(start s, length s, (midi, ...))] of a voice, in time order."""
    out = []
    for bar, text in sheet["parts"].get(voice, {}).items():
        at = 0.0
        for tok in text.split():
            names, beats = tok.split(":")
            if names != "-":
                out.append(
                    (
                        sec(sheet, int(bar), at),
                        float(beats) * 60 / sheet["tempo"],
                        tuple(midi(n) for n in names.split("+")),
                    )
                )
            at += float(beats)
    return sorted(out)


def held(items):
    """Chords as single voices: a tone that the next chord keeps is not struck again."""
    out, on = [], {}
    for t, d, keys in items:
        for k in [k for k in on if k not in keys or on[k][1] < t - 0.02]:
            out.append((*on.pop(k), k))
        for k in keys:
            on[k] = (on[k][0] if k in on else t, t + d)
    out += [(*v, k) for k, v in on.items()]
    return sorted((a, b - a, (k,)) for a, b, k in out)


def curve(sheet, kind, voice, t):
    p = np.array(sheet[kind][voice], float)
    return np.interp(np.asarray(t) * sheet["tempo"] / 240 + 1, p[:, 0], p[:, 1])


# ---------------------------------------------------------------- building blocks

_lib = None


def lib():
    global _lib
    if _lib is None:
        so, c = os.path.join(HERE, "libsynth.so"), os.path.join(HERE, "synth.c")
        if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(c):
            subprocess.run(["gcc", "-O2", "-shared", "-fPIC", "-o", so, c, "-lm"], check=True)
        _lib = ctypes.CDLL(so)
    return _lib


def voice(freq, cut, amp, osc, drift=3.0, noise=0.0, res=0.8, drive=1.0, seed=1):
    """One voice from curves at 96 kHz; osc is [(cents, gain, pan, pulse width or 0), ...]."""
    n = len(amp)
    d = np.ctypeslib.ndpointer(np.float64, flags="C")
    f = lib().voice
    f.argtypes = [
        ctypes.c_int,
        ctypes.c_double,
        d,
        d,
        d,
        ctypes.c_int,
        d,
        d,
        d,
        d,
        ctypes.c_double,
        ctypes.c_double,
        ctypes.c_double,
        ctypes.c_double,
        ctypes.c_uint32,
        d,
        d,
    ]
    f.restype = None
    full = [
        np.ascontiguousarray(np.broadcast_to(np.asarray(v, float), (n,))) for v in (freq, cut, amp)
    ]
    o = [np.ascontiguousarray(c) for c in np.array(osc, float).T]
    left, right = np.zeros(n), np.zeros(n)
    f(n, OS, *full, len(osc), *o, drift, noise, res, drive, seed, left, right)
    return resample_poly(np.stack([left, right], 1), 1, 2, axis=0)


def put(bus, t, x, gain=1.0):
    a = int(round(t * SR))
    b = max(a, 0)
    e = min(a + len(x), len(bus))
    if e > b:
        bus[b:e] += gain * x[b - a : e - a]


def filt(x, kind, f, order=2):
    return sosfilt(butter(order, f, kind, fs=SR, output="sos"), x, axis=0)


def db(v):
    return 10 ** (np.asarray(v, float) / 20)


def ramp(n):
    return 0.5 - 0.5 * np.cos(np.pi * (np.arange(n) + 0.5) / max(n, 1))


def adsr(n, a, d, s, r, sr=OS):
    """Attack and release are cosine shapes (no corner, no click), decay falls towards s."""
    t = np.arange(n) / sr
    e = s + (1 - s) * np.exp(-np.maximum(t - a, 0) / max(d, 1e-4))
    k = min(int(a * sr), n)
    e[:k] = ramp(k)
    k = min(int(r * sr), n)
    e[n - k :] *= ramp(k)[::-1]
    return e


def drive_pan(x, p):
    """Mono to stereo at place p (-1 left, 1 right), same power anywhere."""
    a = (p + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)], 1)


def hall(seed, t60, seconds=5.0, pre=0.022, build=0.03):
    """A dark plate: noise that dies away faster the higher it is; both sides differ."""
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    t = np.arange(n) / SR
    out = np.zeros((n + int(pre * SR), 2))
    edges = [90, 180, 355, 710, 1400, 2800, 5600, 11000]
    for (lo, hi), rt in zip(zip(edges[:-1], edges[1:], strict=False), t60, strict=False):
        z = filt(rng.standard_normal((n, 2)), "band", [lo, hi], 2)
        z *= (10 ** (-3 * t / rt) * (1 - np.exp(-t / build)))[:, None]
        out[int(pre * SR) :] += z
    out[-4800:] *= ramp(4800)[::-1, None]
    return out / np.sqrt((out**2).sum(0).mean())


def wet(x, ir):
    return np.stack([fftconvolve(x[:, c], ir[:, c])[: len(x)] for c in (0, 1)], 1)


def echoes(x, step, feedback=0.45, count=7, lp=2600, hp=250):
    """Tape echo, one side then the other, each repeat darker."""
    out, y = np.zeros_like(x), x.copy()
    for k in range(1, count + 1):
        y = filt(filt(y, "low", lp, 1), "high", hp, 1)
        d = int(round(k * step * SR))
        if d >= len(x):
            break
        m = y[: len(x) - d].mean(1) * feedback ** (k - 1)
        out[d:] += drive_pan(m, 0.75 if k % 2 else -0.75) * 1.2
    return out


def chorus(x, depth=0.0016, rate=0.45, base=0.0045):
    n = np.arange(len(x))
    out = np.empty_like(x)
    for c, sign in ((0, 1), (1, -1)):
        d = (base + sign * depth * np.sin(2 * np.pi * rate * n / SR)) * SR
        out[:, c] = 0.75 * x[:, c] + 0.55 * np.interp(n - d, n, x[:, c], left=0)
    return out


# ---------------------------------------------------------------- the instruments


def human(rng, sheet, t, ms):
    """A few ms early or late, but a bar line is a bar line."""
    beat = t * sheet["tempo"] / 60
    return (
        t
        if abs(beat / 4 - round(beat / 4)) < 1e-3
        else t + float(np.clip(rng.normal(0, ms), -2 * ms, 2 * ms)) / 1000
    )


def poly(
    sheet, name, n, rng, osc, attack, release, res, drive, track=0.35, swell=0.0, drift=4.0, seed=1
):
    """Chords: one voice per note, with slow filter and loudness curves of the score."""
    out = np.zeros((n, 2))
    size = max(len(k) for _, _, k in notes(sheet, name))
    tied = held(notes(sheet, name)) if name == "pad" else notes(sheet, name)
    for i, (t, d, keys) in enumerate(tied):
        for j, k in enumerate(keys):
            m = int((d + release) * OS)
            tt = t + np.arange(m) / OS
            env = adsr(m, attack, 9.0, 0.85, release)
            fc = (
                curve(sheet, "cutoff", name if name in sheet["cutoff"] else "pad", tt)
                * (hz(k) / 220) ** track
            )
            if swell:
                x = np.arange(m) / OS
                fc = fc * (1 + swell * np.exp(-x / 0.35))
            amp = env * db(curve(sheet, "level", name, tt)) / size**0.5
            f = hz(k) * (1 + 0.0008 * np.sin(2 * np.pi * (0.17 + 0.05 * (k % 5)) * tt + k))
            put(out, t, voice(f, fc, amp, osc, drift, 0.002, res, drive, seed * 1000 + i * 8 + j))
    return out


def line(sheet, name, n, glide=0.045, vib=9.0):
    """One continuous voice for a melody: pitch, loudness and brightness curves over the whole film."""
    m = 2 * n
    f, e, bright, sung = np.full(m, 440.0), np.zeros(m), np.zeros(m), np.zeros(m)
    last, last_end = None, -9
    rng = np.random.default_rng(sheet["seed"] + len(name))
    for t, d, keys in notes(sheet, name):
        t2 = human(rng, sheet, t, 6)  # a player leans on some notes, never on a bar line
        t, d = t2, d + t - t2
        a, b = int(t * OS), min(int((t + d) * OS), m)
        x = np.arange(m - a) / OS
        f0, f1 = np.log2(last or hz(keys[0])), np.log2(hz(keys[0]))
        g = glide if t - last_end < 0.05 else 0.012
        f[a:] = 2 ** (f1 + (f0 - f1) * np.exp(-x / g))
        long = d > 0.9
        rel = min(0.9, m / OS - t - d) if long else 0.06
        k = min(int((d + rel) * OS), m - a)
        env = (0.72 + 0.28 * np.exp(-x[:k] / 0.8)) * (
            1 + 0.10 * np.sin(np.pi * np.clip(x[:k] / d, 0, 1))
        )
        att = min(int(0.022 * OS), k)
        start = e[a] if last else 0.0
        env[:att] = start + (env[:att] - start) * ramp(att)
        q = b - a
        if k > q:
            env[q:] *= np.exp(-x[: k - q] / (rel / 4)) * ramp(k - q)[::-1] ** 0.5
        e[a:] = 0
        e[a : a + k] = env
        bright[a:] = np.exp(-x / 0.45)
        sung[a:] = np.clip((x - 0.45) / 0.9, 0, 1)
        last, last_end = hz(keys[0]), t + d
    t = np.arange(m) / OS
    f *= 2 ** (vib * sung * np.sin(2 * np.pi * 5.1 * t) / 1200)
    return f, e, bright


def lead(sheet, n):
    f, e, bright = line(sheet, "lead", n)
    t = np.arange(2 * n) / OS
    fc = curve(sheet, "cutoff", "lead", t) * (0.75 + 0.85 * bright) * (f / 500) ** 0.4
    amp = e * db(curve(sheet, "level", "lead", t))
    x = voice(
        f,
        fc,
        amp,
        [(-6, 0.42, -0.25, 0), (6, 0.42, 0.25, 0), (1, 0.30, 0, 0.36)],
        3.0,
        0.004,
        1.1,
        1.2,
        77,
    )
    # in the lift a second voice an octave lower gives the line a body
    bars = t * sheet["tempo"] / 240 + 1
    low = np.interp(bars, [12.98, 13.0, 14.98, 15.0], [0, 1, 1, 0])
    y = voice(
        f / 2,
        fc * 0.6,
        amp * low * 0.7,
        [(-9, 0.5, -0.5, 0), (8, 0.5, 0.5, 0)],
        4.0,
        0,
        0.8,
        1.2,
        78,
    )
    # for the last two bars before the stars a second line walks along, a third or so below
    f, e, bright = line(sheet, "lead2", n)
    fc = curve(sheet, "cutoff", "lead", t) * (0.6 + 0.6 * bright) * (f / 500) ** 0.4
    w = voice(
        f,
        fc,
        e * db(curve(sheet, "level", "lead2", t)),
        [(-7, 0.45, 0.2, 0), (7, 0.45, 0.8, 0)],
        4.0,
        0,
        0.9,
        1.2,
        79,
    )
    return x + y + w


def bass(sheet, n):
    """Sixteenth pulse: saws through the filter that opens on each step, and a plain sine underneath."""
    m = 2 * n
    f, e, pluck = np.full(m, hz(30)), np.zeros(m), np.zeros(m)
    step = 60 / sheet["tempo"] / 4
    roots = notes(sheet, "bass")
    for bar, text in sheet["bass_steps"].items():
        if bar == "note":
            continue
        s, i = text, 0
        for i, c in enumerate(s):
            if c == ".":
                continue
            t = sec(sheet, int(bar), i / 4)
            root = [k[0] for (a, d, k) in roots if a <= t + 1e-6 < a + d][0]
            up = c == "o"
            vel = 0.62 if up else 0.35 + 0.65 * int(c) / 9
            hold = 1
            while i + hold < 16 and s[i + hold] == "." and hold < 2:
                hold += 1
            k = int((step * hold * 0.93) * OS)
            a = int(t * OS)
            x = np.arange(k) / OS
            env = vel * (0.55 + 0.45 * np.exp(-x / 0.09))
            env[: int(0.004 * OS)] *= ramp(int(0.004 * OS))
            r = int(0.018 * OS)
            env[-r:] *= ramp(r)[::-1]
            k = min(k, m - a)
            f[a : a + int(step * hold * OS)] = hz(root + (12 if up else 0))
            e[a : a + k] = env[:k]
            pluck[a : a + k] = vel * np.exp(-x[:k] / 0.055)
    t = np.arange(m) / OS
    lev = db(curve(sheet, "level", "bass", t))
    fc = curve(sheet, "cutoff", "bass", t) * (1 + 3.2 * pluck)
    saw = voice(
        f, fc, e * lev, [(-3, 0.6, 0, 0), (4, 0.6, 0, 0), (1200, 0.22, 0, 0.5)], 1.5, 0, 1.5, 1.5, 5
    )
    ph = 2 * np.pi * np.cumsum(f) / OS
    bars = t * sheet["tempo"] / 240 + 1
    deep = np.interp(bars, [12.99, 13.0, 14.99, 15.0], [0, 0.38, 0.38, 0])
    sub = resample_poly((np.sin(ph) + deep * np.sin(ph / 2)) * e * lev, 1, 2)[:n, None]
    out = filt(saw[:n], "high", 70, 1) * 0.9 + 0.42 * np.repeat(sub, 2, 1)
    # the last note: long, alone under the stars
    for t0, d, keys in notes(sheet, "last"):
        k = int((sec(sheet, 20) - t0) * OS)
        low = float(db(curve(sheet, "level", "last", t0)))
        x = np.arange(k) / OS
        env = np.exp(-x / 4.6) * ramp(int(k))[::-1] ** 0.7
        env[: int(0.012 * OS)] *= ramp(int(0.012 * OS))
        for q, key in enumerate(keys):
            fc = 160 + 700 * np.exp(-x / 0.9)
            put(
                out,
                t0,
                voice(
                    hz(key),
                    fc,
                    env * 0.42 * low,
                    [(-4, 0.6, -0.15 * q, 0), (4, 0.6, 0.15 * q, 0)],
                    2.0,
                    0,
                    0.6,
                    1.2,
                    9 + q,
                ),
            )
            put(
                out,
                t0,
                np.repeat(
                    resample_poly(np.sin(2 * np.pi * hz(key) * x) * env * 0.20 * low, 1, 2)[
                        :, None
                    ],
                    2,
                    1,
                ),
            )
    return out


def arp(sheet, n, rng):
    """The sequencer: short plucks on the tones of the pad's chord, lamps that go past."""
    out = np.zeros((n, 2))
    chords = notes(sheet, "pad")
    step = 60 / sheet["tempo"] / 4
    for bar, text in sheet["arp"].items():
        if bar == "note":
            continue
        for i, c in enumerate(text):
            if c == ".":
                continue
            t = sec(sheet, int(bar), i / 4)
            keys = [k for (a, d, k) in chords if a <= t + 1e-6 < a + d][0]
            v = int(c)
            key = keys[v % len(keys)] + 12 * (v // len(keys)) + 12
            m = int(step * 2.6 * OS)
            x = np.arange(m) / OS
            hard = (1.0 if i % 4 == 0 else 0.8) * (1 + 0.06 * float(rng.normal()))
            env = np.exp(-x / 0.12) * hard * float(db(curve(sheet, "level", "arp", t)))
            env[: int(0.002 * OS)] *= ramp(int(0.002 * OS))
            env[-int(0.02 * OS) :] *= ramp(int(0.02 * OS))[::-1]
            fc = float(curve(sheet, "cutoff", "arp", t)) * (0.5 + 1.6 * np.exp(-x / 0.05))
            y = voice(
                hz(key),
                fc,
                env * 0.5,
                [(-5, 0.5, 0, 0.5), (5, 0.5, 0, 0.32)],
                2.5,
                0,
                1.3,
                1.0,
                300 + int(bar) * 16 + i,
            )
            p = 0.55 * np.sin(2 * np.pi * (t / (60 / sheet["tempo"]) / 3))
            put(out, human(rng, sheet, t, 2.0), drive_pan(y.mean(1), p) * 1.41)
    return out


def lamps(sheet, n):
    """The red lamps on the mast: one low glowing tone, F#, each time they light."""
    out = np.zeros((n, 2))
    m = int(2.2 * OS)
    x = np.arange(m) / OS
    for i, (bar, beat, level) in enumerate(sheet["lamps"]["at"]):
        env = adsr(m, 0.03, 0.5, 0.0, 0.3) * db(level)
        for j, (key, g) in enumerate(((54, 0.5), (66, 0.32), (73, 0.12))):
            y = voice(
                hz(key),
                350 + 2600 * np.exp(-x / 0.22),
                env * g,
                [(-5, 0.5, -0.4, 0), (5, 0.5, 0.4, 0.4)],
                2.0,
                0,
                0.9,
                1.3,
                700 + 4 * i + j,
            )
            put(out, sec(sheet, bar, beat), y)
    return out


def horn(sheet, n):
    """The train's horn, as a synthesizer remembers it: two reeds that fall a semitone as it goes by."""
    out = np.zeros((n, 2))
    passing = sec(sheet, *sheet.get("train_nearest", [12, 0]))
    for t, d, keys in notes(sheet, "horn"):
        m = int(d * OS)
        x = t + np.arange(m) / OS
        fall = 0.5 + 0.5 * np.tanh((x - passing) / 0.13)
        far = np.interp(x - passing, [-1.4, -0.1, 0.3, 1.4, 3], [-5, 0, -1, -8, -20])
        env = adsr(m, 0.12, 9, 1, 0.9) * db(far) * db(curve(sheet, "level", "horn", x))
        for j, k in enumerate(keys):
            y = voice(
                hz(k) * 2 ** (-fall / 12),
                1500 + 1700 * db(far),
                env * 0.4,
                [(-4, 0.5, 0, 0.22), (4, 0.4, 0, 0), (1200, 0.15, 0, 0.3)],
                2.0,
                0.02,
                0.9,
                1.6,
                900 + j,
            )
            pos = np.interp(
                np.arange(len(y)) / SR + t - passing,
                [-1.4, -0.2, 0.5, 2],
                [-0.5, -0.45, -0.25, -0.05],
            )
            mono = y.mean(1)
            a = (pos + 1) * np.pi / 4
            put(out, t, np.stack([mono * np.cos(a), mono * np.sin(a)], 1) * 1.41)
    return out


# ---------------------------------------------------------------- drums


def drum_kit(rng):
    def t(d):
        return np.arange(int(d * SR)) / SR

    def noise(d):
        return rng.standard_normal(int(d * SR))

    x = t(0.42)
    f = 47 + 120 * np.exp(-x / 0.016) + 45 * np.exp(-x / 0.06)
    kick = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x / 0.15) * np.minimum(x / 0.0008, 1)
    kick += 0.16 * filt(noise(0.42), "low", 3200) * np.exp(-x / 0.004)
    kick = np.tanh(1.5 * kick) / 1.5
    x = t(0.4)
    body = np.sin(2 * np.pi * (182 * x + 5 * (1 - np.exp(-x / 0.02)))) * np.exp(-x / 0.07)
    body += 0.6 * np.sin(2 * np.pi * 331 * x) * np.exp(-x / 0.045)
    hiss = filt(filt(noise(0.4), "high", 900), "low", 7500) * (
        0.75 * np.exp(-x / 0.10) + 0.25 * np.exp(-x / 0.02)
    )
    snare = np.tanh(1.3 * (0.75 * body + 0.42 * hiss)) * np.minimum(x / 0.0006, 1)

    def hat(d, dec):
        x = t(d)
        metal = (
            sum(
                np.sign(np.sin(2 * np.pi * fq * 1.6 * x))
                for fq in (205.3, 304.4, 369.6, 522.7, 540.0, 800.0)
            )
            / 6
        )
        y = filt(0.55 * metal + 0.5 * noise(d), "high", 7000, 4)
        y = filt(y, "low", 13500, 2)
        return y * np.exp(-x / dec) * np.minimum(x / 0.0005, 1)

    def tom(f0):
        x = t(0.55)
        f = f0 * (1 + 0.55 * np.exp(-x / 0.05))
        y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x / 0.17)
        y += 0.10 * filt(noise(0.55), "band", [400, 4000]) * np.exp(-x / 0.02)
        return np.tanh(1.4 * y) * np.minimum(x / 0.001, 1)

    x = t(0.09)
    rim = (
        (np.sin(2 * np.pi * 1720 * x) + 0.7 * np.sin(2 * np.pi * 820 * x))
        * np.exp(-x / 0.012)
        * np.minimum(x / 0.0004, 1)
    )
    kit = {
        "k": (kick, 1.0, 0),
        "s": (snare, 0.62, 0.0),
        "h": (hat(0.12, 0.028), 0.36, 0.22),
        "o": (hat(0.4, 0.12), 0.30, 0.22),
        "r": (rim, 0.16, -0.3),
        "t1": (tom(150), 0.55, -0.45),
        "t2": (tom(112), 0.6, 0.0),
        "t3": (tom(82), 0.68, 0.4),
    }
    for k, (y, g, p) in kit.items():
        z = y.copy()
        z[-480:] *= ramp(480)[::-1]
        kit[k] = (z, g, p)
    return kit


def drums(sheet, n, rng):
    kit = drum_kit(rng)
    out, gated, long = (np.zeros((n, 2)) for _ in range(3))
    hits = []
    late = {"s": 0.004, "h": 0.0, "r": 0.003}
    for bar, rows in sheet["drums"].items():
        if bar == "note":
            continue
        for name, text in rows.items():
            y, g, p = kit[name]
            for i, c in enumerate(text):
                if c == ".":
                    continue
                t = sec(sheet, int(bar), i / 4)
                t = human(rng, sheet, t, 2.5 if name in "hor" else 1.0) + (
                    late.get(name, 0) if i else 0
                )
                v = (int(c) / 9) ** 1.3 * (1 + 0.04 * float(rng.normal()))
                soft = int(bar) < 11 and name == "k"
                x = drive_pan(filt(y, "low", 900) if soft else y, p) * g * v
                put(out, t, x)
                hits.append((round(t, 4), name, round(v, 3)))
                if name in ("s", "t1", "t2", "t3"):
                    put(gated, t, x)
                if name in ("r", "s"):
                    put(long, t, x * (0.6 if name == "r" else 0.14))
    m = int(0.34 * SR)
    g = np.random.default_rng(41).standard_normal((m, 2))
    g = filt(filt(g, "band", [240, 6500]), "low", 5200, 1)
    shape = np.minimum(np.arange(m) / (0.008 * SR), 1) * np.interp(
        np.arange(m) / SR, [0, 0.24, 0.31, 0.34], [1, 0.62, 0.03, 0]
    )
    g *= shape[:, None]
    g /= np.sqrt((g**2).sum(0).mean())
    out += 0.62 * wet(gated, g)
    return out, long, sorted(hits)


def impact(sheet, n, rng):
    """A deep fall on the big bar lines, and the breath of noise that leads to them."""
    out, send = np.zeros((n, 2)), np.zeros((n, 2))
    for hit in sheet["impacts"]:
        t = sec(sheet, *hit["at"])
        x = np.arange(int(2.6 * SR)) / SR
        f = 41 + 48 * np.exp(-x / 0.10)
        y = (
            np.sin(2 * np.pi * np.cumsum(f) / SR)
            * np.exp(-x / 0.55)
            * np.minimum(x / 0.002, 1)
            * ramp(len(x))[::-1] ** 0.5
        )
        put(out, t, np.repeat(y[:, None], 2, 1), 0.5 * db(hit["gain"]))
        z = (
            filt(rng.standard_normal((len(x), 2)), "band", [500, 6500], 1)
            * (np.exp(-x / 0.35) * np.minimum(x / 0.001, 1))[:, None]
        )
        put(send, t, z, 0.22 * db(hit["gain"]))
        put(out, t, z, 0.10 * db(hit["gain"]))
    for r in sheet["risers"]:
        a, b = sec(sheet, *r["from"]), sec(sheet, *r["to"])
        m = int((b - a) * SR)
        u = np.arange(m) / m
        z = rng.standard_normal((m, 2))
        y = np.zeros((m, 2))
        size = 1024  # the band climbs: overlapping pieces, each through its own band
        w = np.hanning(2 * size)[:, None]
        for i in range(0, m - 2 * size, size):
            fc = 350 * (14 ** (i / m))
            piece = sosfilt(
                butter(2, [fc * 0.75, min(fc * 1.5, 15000)], "band", fs=SR, output="sos"),
                z[max(0, i - 2000) : i + 2 * size],
                axis=0,
            )
            y[i : i + 2 * size] += piece[-2 * size :] * w
        y *= (u**2.6 * np.minimum((1 - u) * m / (0.03 * SR), 1))[:, None]
        put(out, a, y, 0.20 * db(r["gain"]))
        put(send, a, y, 0.10 * db(r["gain"]))
    return out, send


# ---------------------------------------------------------------- all together


def duck(sheet, n, depth, hits, rel=0.19):
    """The kick pushes the others down for a moment and lets them come back: the pump of the style."""
    g = np.ones(n)
    for t, name, v in hits:
        if name != "k":
            continue
        a = int((t - 0.004) * SR)
        m = min(int(0.6 * SR), n - a)
        x = np.arange(m) / SR
        dip = np.minimum(x / 0.004, 1) * np.exp(-np.maximum(x - 0.03, 0) / rel * 1.6) * min(1, v)
        g[a : a + m] = np.minimum(g[a : a + m], 1 - (1 - db(-depth)) * dip)
    return g[:, None]


def render(sheet):
    n = int(round(sec(sheet, sheet["bars"] + 1) * SR))
    rng = np.random.default_rng(sheet["seed"])
    wide = [
        (-11, 0.40, -0.9, 0),
        (-5, 0.42, -0.35, 0),
        (0, 0.42, 0, 0),
        (6, 0.42, 0.35, 0),
        (12, 0.40, 0.9, 0),
    ]
    dry = {}
    dry["pad"] = poly(sheet, "pad", n, rng, wide, 0.55, 1.1, 0.55, 0.9, seed=2)
    dry["pad"] += 0.55 * poly(
        sheet,
        "brass",
        n,
        rng,
        [(-8, 0.5, -0.8, 0), (8, 0.5, 0.8, 0), (0, 0.35, 0, 0.42)],
        0.05,
        0.25,
        0.8,
        1.3,
        swell=0.9,
        seed=3,
    )
    dry["drone"] = poly(
        sheet,
        "drone",
        n,
        rng,
        [(-4, 0.5, -0.3, 0), (4, 0.5, 0.3, 0), (0, 0.3, 0, 0.5)],
        0.7,
        0.35,
        0.9,
        1.2,
        seed=4,
    )
    dry["lead"], dry["bass"] = lead(sheet, n)[:n], bass(sheet, n)[:n]
    dry["arp"], dry["horn"] = arp(sheet, n, rng), horn(sheet, n)
    dry["lamps"] = lamps(sheet, n)
    dry["drums"], long, hits = drums(sheet, n, rng)
    boom, boom_send = impact(sheet, n, rng)
    dry["pad"] = chorus(filt(dry["pad"], "high", 110))
    dry["lead"] = filt(dry["lead"], "high", 180, 1)
    dry["arp"] = filt(dry["arp"], "high", 220, 1)

    space = hall(7, [2.6, 3.0, 3.4, 3.2, 2.5, 1.7, 0.9])
    far = hall(8, [2.2, 3.0, 4.2, 3.6, 2.4, 1.3, 0.6], pre=0.05, build=0.09)
    dotted = 0.75 * 60 / sheet["tempo"]
    lift = duck(sheet, n, 5.0, hits)
    out = {}
    out["drone"] = dry["drone"] + 0.25 * wet(dry["drone"], space)
    out["pad"] = (dry["pad"] + 0.42 * wet(filt(dry["pad"], "high", 200), space)) * lift
    le = echoes(dry["lead"], dotted, 0.42, 6)
    out["lead"] = (
        dry["lead"] + 0.30 * le + 0.40 * wet(filt(dry["lead"] + 0.5 * le, "high", 260), space)
    )
    ae = echoes(dry["arp"], dotted, 0.5, 6, lp=3200)
    out["arp"] = (
        dry["arp"] + 0.5 * ae + 0.35 * wet(filt(dry["arp"] + ae, "high", 350), space)
    ) * duck(sheet, n, 2.5, hits)
    out["horn"] = 0.55 * dry["horn"] + 0.85 * wet(filt(dry["horn"], "high", 200), far)
    out["lamps"] = 0.8 * dry["lamps"] + 0.6 * wet(filt(dry["lamps"], "high", 160), far)
    out["bass"] = dry["bass"] * duck(sheet, n, 10.0, hits, 0.15)
    out["drums"] = dry["drums"] + 0.5 * wet(long, space)
    out["hits"] = boom + 0.9 * wet(boom_send, space)
    # the breath before the lift, and the echoes that stop with the rain
    t = np.arange(n) / SR
    for b in sheet["breaths"]:
        a, e = sec(sheet, *b["from"]), sec(sheet, *b["to"])
        g = np.interp(t, [a - 0.01, a + 0.09, e - 0.03, e - 0.002], [0, b["db"], b["db"], 0])
        for k in out if b["of"] == "all" else b["of"]:
            out[k] = out[k] * db(g)[:, None]
    return out, hits
