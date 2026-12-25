"""Play score.json with recorded instruments: piano, upright bass, brushed drums, vibraphone.

    python3 trio.py SRC_PIANO SRC_OWN OUT_DIR

SRC_PIANO holds `salamander/`, `hall/` and `fx/rain_heavy.flac`; SRC_OWN holds `karoryfer.meatbass/`, `karoryfer.swirly-drums/`, `vcsl/`
and `projector/` (see CREDITS.md). Writes 48 kHz stems (before the film-track
stage and the master), travel.wav, travel.m4a and mix.json. All notes are in score.json, all levels in
mix_settings.json.
Nothing is left to chance: every small difference in time and touch comes from a fixed seed, so the
same notes and recordings give the same sound. Needs ffmpeg, numpy and scipy.
"""

import glob
import json
import os
import re
import subprocess
import sys

import numpy as np
from scipy.fft import next_fast_len
from scipy.ndimage import minimum_filter1d, uniform_filter1d
from scipy.signal import butter, fftconvolve, resample, resample_poly, sosfilt, sosfiltfilt

SR = 48000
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


def midi(name):
    m = re.fullmatch(r"([A-G][#b]?)(-?\d)", name)
    return SEMI[m[1]] + 12 * (int(m[2]) + 1)


def hz(key):
    return 440 * 2 ** ((key - 69) / 12)


# ---------------------------------------------------------------- the clock


def beat_of(place, swing):
    """Beats from the bar line: '2' is 1.0, '2&' the swung eighth after it, '3t2' a triplet; 'g' marks a
    grace note, which stands 50 ms before its place."""
    m = re.fullmatch(r"([1-4])(&|t[123])?(g)?", place)
    return int(m[1]) - 1 + {None: 0, "&": swing, "t1": 0, "t2": 1 / 3, "t3": 2 / 3}[m[2]], bool(
        m[3]
    )


def seconds(sheet, bar, place):
    beat, grace = beat_of(place, sheet["swing"])
    return ((bar - 1) * 4 + beat) * 60 / sheet["tempo"] - (0.05 if grace else 0)


def notes(sheet, voice):
    """[(second, length s, (midi, ...), touch, bar, place)] of a voice, in time order."""
    out = []
    for bar, text in sheet["parts"].get(voice, {}).items():
        for tok in text.split():
            place, names, beats, touch = tok.split(":")
            out.append(
                (
                    seconds(sheet, int(bar), place),
                    float(beats) * 60 / sheet["tempo"],
                    tuple(midi(n) for n in names.split("+")),
                    int(touch),
                    int(bar),
                    place,
                )
            )
    return sorted(out)


# ---------------------------------------------------------------- samples and filters

_cache = {}


def load(path):
    if path not in _cache:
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
        _cache[path] = np.frombuffer(raw, np.float32).reshape(-1, 2).copy()
    return _cache[path]


def filt(x, kind, freq, order=2):
    sos = butter(order, np.array(freq) / (SR / 2), kind, output="sos")
    return sosfilt(sos, x, axis=0).astype(np.float32)


def bell(x, f, db, q=1.0):
    """One peaking filter."""
    a, w = 10 ** (db / 40), 2 * np.pi * f / SR
    al, c = np.sin(w) / (2 * q), np.cos(w)
    b0, b1, b2, a0, a1, a2 = 1 + al * a, -2 * c, 1 - al * a, 1 + al / a, -2 * c, 1 - al / a
    return sosfilt(np.array([[b0, b1, b2, a0, a1, a2]]) / a0, x, axis=0).astype(np.float32)


def shift(x, semis):
    if abs(semis) < 0.003:
        return x
    n = next_fast_len(len(x))
    m = int(round(n * 2 ** (-semis / 12)))
    pad = np.vstack([x, np.zeros((n - len(x), x.shape[1]), np.float32)])
    return resample(pad, m, axis=0)[: int(len(x) * 2 ** (-semis / 12))].astype(np.float32)


def off_pitch(x, f0, partials):
    """Cents by which a note stands off f0, from the strongest line near each partial."""
    n = len(x)
    power = np.abs(np.fft.rfft(x * np.hanning(n), 8 * n)) ** 2
    df, cents, weight = SR / (8 * n), [], []
    for k in partials:
        a, b = (int(k * f0 * 2 ** (c / 1200) / df) for c in (-60, 60))
        i = a + int(np.argmax(power[a:b]))
        cents.append(1200 * np.log2(i * df / (k * f0)))
        weight.append(np.sqrt(power[i]))
    return float(np.average(cents, weights=weight))


def onset(x, part=0.08):
    m = np.abs(x).max(1)
    return int(np.argmax(m > part * m.max()))


def chance(voice, bar, place, width):
    """A small number between -width and width that belongs to this note for good."""
    seed = [sum(map(ord, voice)), int(bar), *map(ord, place)]
    return float(np.random.default_rng(seed).uniform(-width, width))


def fade_in(n):
    return np.sin((np.arange(n) + 0.5) / n * np.pi / 2).astype(np.float32)


def put(buf, at, x):
    a, b = max(at, 0), min(at + len(x), len(buf))
    if b > a:
        buf[a:b] += x[a - at : b - at]


def pan(x, p, width=1.0):
    mid, side = x.mean(1), (x[:, 0] - x[:, 1]) / 2 * width
    th = (p + 1) * np.pi / 4
    return np.stack([mid * np.cos(th) * 1.414 + side, mid * np.sin(th) * 1.414 - side], 1)


def stop_at(x, t, fall):
    """Let a note sound for t seconds, then damp it: down 60 dB in `fall` seconds."""
    a = int(t * SR)
    if a >= len(x):
        return x.copy()
    y = x[: a + int(fall * SR)].copy()
    k = np.arange(len(y) - a)
    y[a:] *= (10 ** (-3 * k / (fall * SR)) * np.linspace(1, 0, len(k)))[:, None]
    return y


# ---------------------------------------------------------------- players


class Piano:
    LAYERS = ((52, 4), (68, 6), (84, 8), (100, 10), (128, 12))

    def __init__(self, src):
        self.takes = {}
        for p in glob.glob(os.path.join(src, "salamander", "*", "*", "*v*.wav")):
            m = re.fullmatch(r"([A-G]#?\d)v(\d+)\.wav", os.path.basename(p))
            if m:
                self.takes.setdefault(int(m[2]), {})[midi(m[1])] = p
        self.done = {}

    def note(self, key, touch):
        layer = next(v for lim, v in self.LAYERS if touch < lim)
        root = min(self.takes[layer], key=lambda k: abs(k - key))
        if (key, layer) not in self.done:
            x = load(self.takes[layer][root])[: 6 * SR]
            x = x[max(0, onset(x) - 72) :]
            cents = off_pitch(
                x[4800 : 2 * SR].mean(1), hz(root), (1, 2) if root > 50 else (2, 3, 4)
            )
            x = shift(x, key - root - cents / 100)
            x[:48] *= fade_in(48)[:, None]
            self.done[(key, layer)] = x / np.sqrt((x[: SR // 3] ** 2).mean())
        return self.done[(key, layer)]


def play_piano(sheet, src, n, voices=("melody", "comp")):
    out, piano, log = np.zeros((n, 2), np.float32), Piano(src), []
    for v in voices:
        for t, length, keys, touch, bar, place in notes(sheet, v):
            # the right hand lies a hair behind the beat on the long notes; chords roll by a few ms
            lag = 0.0 if place == "1" else (0.006 if v == "melody" else 0.004)
            t0 = t + lag + chance(v, bar, place, 0.004)
            for i, key in enumerate(keys):
                top = i == len(keys) - 1
                tt = (
                    touch
                    if (top and v == "melody")
                    else touch - (9 if v == "melody" else 2 * i % 4)
                )
                tt = float(np.clip(tt + chance(v + "t", bar, place, 2), 20, 127))
                x = piano.note(key, tt) * 0.1 * (tt / 90) ** 1.7
                fall = 0.16 if key > 64 else 0.24
                y = stop_at(x, length, fall)
                put(out, int(round((t0 + i * 0.0022) * SR)) - 72, y)
            log.append((v, bar, place, round(t, 4), round(t0, 4)))
    return out, log


def play_bass(sheet, src, n):
    """One string at a time: a new note damps the last. Soft and loud takes by touch, four of each."""
    names = {"c": 0, "eb": 3, "gb": 6, "a": 9}
    takes = {}
    for p in glob.glob(os.path.join(src, "karoryfer.meatbass", "Samples", "pizz", "*.wav")):
        m = re.fullmatch(r"([a-g]b?)(\d)_vl(\d)_rr(\d)\.wav", os.path.basename(p))
        if m:
            takes[(names[m[1]] + 12 * (int(m[2]) + 1), int(m[3]), int(m[4]))] = p
    roots = sorted(
        {k for k, _, _ in takes} - {45}
    )  # the A string's low A speaks a quarter-tone flat
    out, log, done = np.zeros((n, 2), np.float32), [], {}
    line = notes(sheet, "bass")
    for i, (t, length, keys, touch, bar, place) in enumerate(line):
        nxt = line[i + 1][0] if i + 1 < len(line) else 1e9
        t0 = (
            t - 0.005 + chance("bass", bar, place, 0.003)
        )  # a plucked low string speaks a little late
        for key in keys:
            layer, rr = (
                (2 if touch < 78 else 3 if touch < 97 else 4),
                (bar * 3 + int(place[0])) % 4 + 1,
            )
            root = min(roots, key=lambda k: abs(k - key - 0.1))
            if (key, layer, rr) not in done:
                x = load(takes[(root, layer, rr)])
                x = x[max(0, onset(x, 0.05) - 48) :]
                cents = off_pitch(x[4800 : int(1.2 * SR)].mean(1), hz(root), (1, 2, 3))
                x = shift(x, key - root - cents / 100)
                x[:32] *= fade_in(32)[:, None]
                done[(key, layer, rr)] = x / np.sqrt((x[: int(0.4 * SR)] ** 2).mean())
            x = done[(key, layer, rr)] * 0.1 * (touch / 90) ** 1.5
            y = stop_at(x, min(length, nxt - t - 0.004), 0.07 if length > 0.3 else 0.05)
            put(out, int(round(t0 * SR)) - 48, y * (0.6 if len(keys) > 1 and key < 32 else 1))
        log.append(("bass", bar, place, round(t, 4), round(t0, 4)))
    return out, log


def play_vibes(sheet, src, n, motor=(3.4, 0.16)):
    takes = {}
    root_dir = os.path.join(
        src, "vcsl", "Idiophones", "Struck Idiophones", "Vibraphone", "Soft Mallets"
    )
    for p in glob.glob(os.path.join(root_dir, "*.wav")):
        m = re.search(r"_([A-G])(\d)_v(\d)", p)
        takes[(midi(f"{m[1]}{int(m[2]) + 1}"), int(m[3]))] = p  # the names stand an octave low
    roots = sorted({k for k, _ in takes})
    out, log, done = np.zeros((n, 2), np.float32), [], {}
    for t, length, keys, touch, bar, place in notes(sheet, "vibes"):
        t0 = t - 0.002 + chance("vibes", bar, place, 0.004)  # soft mallets speak late
        for i, key in enumerate(keys):
            layer = 1 if touch < 70 else 2
            root = min(roots, key=lambda k: abs(k - key))
            if (key, layer) not in done:
                x = load(takes[(root, layer)])[: 8 * SR]
                x = filt(x[max(0, onset(x) - 96) :], "high", 0.55 * hz(root), 2)
                cents = off_pitch(x[2400:SR].mean(1), hz(root), (1,))
                x = shift(x, key - root - cents / 100)
                x[:48] *= fade_in(48)[:, None]
                done[(key, layer)] = x / np.sqrt((x[: SR // 2] ** 2).mean())
            x = done[(key, layer)] * 0.1 * (touch / 90) ** 1.5
            put(out, int(round((t0 + 0.003 * i) * SR)) - 96, stop_at(x, length + 0.03, 0.3))
        log.append(("vibes", bar, place, round(t, 4), round(t0, 4)))
    t = np.arange(n) / SR
    return out * (1 - motor[1] * (0.5 - 0.5 * np.cos(2 * np.pi * motor[0] * t)))[:, None], log


KIT = {  # folder, file, velocity layers there are, gain
    "tap": ("snare_main", "snare_hit_vl{v}_rr{r}_top.wav", (1, 3, 5, 7, 9, 11), 1.0),
    "wire": ("snare_main", "snare_hit_vl{v}_rr{r}_btm.wav", (1, 3, 5, 7, 9, 11), 0.55),
    "ride": ("ride", "ride_vl{v}_rr{r}.wav", (2, 4, 6, 8, 10, 13), 1.0),
    "hat": ("hat_foot", "hh_foot_vl{v}_rr{r}.wav", (3, 5, 7), 1.0),
    "kick": ("marching_kick", "marching_kick_vl{v}_rr{r}_reso.wav", (3, 6, 9, 12), 1.0),
    "cym": ("crash", "crash_vl{v}_rr{r}.wav", (2, 5, 8), 1.0),
}
KIT_PAN = {
    "tap": 0.05,
    "wire": 0.05,
    "ride": 0.35,
    "hat": -0.3,
    "kick": 0.0,
    "cym": -0.3,
    "stir": 0.05,
}
KIT_LEVEL = {
    "tap": 0.30,
    "wire": 0.30,
    "ride": 0.20,
    "hat": 0.16,
    "kick": 0.34,
    "cym": 0.26,
    "stir": 0.055,
}


def play_reed(sheet, src, n):
    """The harmonica that plays the train horn: a chord that swells a little and stops."""
    takes = {}
    for p in glob.glob(
        os.path.join(
            src, "vcsl", "Aerophones", "Free Aerophones", "*Super64", "Sustains", "Normal", "*.wav"
        )
    ):
        m = re.search(r"_([CEG])(\d)\.wav", p)
        takes[midi(f"{m[1]}{int(m[2]) + 1}")] = p
    out, log = np.zeros((n, 2), np.float32), []
    for t, length, keys, touch, bar, place in notes(sheet, "reed"):
        for i, key in enumerate(keys):
            root = min(takes, key=lambda k: abs(k - key))
            x = load(takes[root])
            x = x[onset(x, 0.3) :]
            cents = off_pitch(x[4800:SR].mean(1), hz(root), (1, 2))
            x = shift(x, key - root - cents / 100)
            x = x / np.sqrt((x[4800:SR] ** 2).mean()) * 0.1 * (touch / 90) ** 1.5
            m = int(length * SR)
            y = x[: m + int(0.09 * SR)].copy()
            tt = np.arange(len(y)) / SR
            y *= (
                np.interp(
                    tt,
                    [0, 0.025, 0.12, length * 0.8, length, length + 0.09],
                    [0, 0.6, 0.85, 1.0, 0.85, 0],
                )
            )[:, None]
            put(out, int((t + 0.002 * i - 0.004) * SR), pan(y, (i - 2) * 0.05))
        log.append(("reed", bar, place, round(t, 4), round(t - 0.004, 4)))
    return out, log


def play_extra(sheet, src, n):
    """The count on the rim, the clock's ticks, the lamp's ting, the film splice and the falling leaf."""
    vc = os.path.join(src, "vcsl")
    snare = os.path.join(vc, "Membranophones", "Struck Membranophones", "Snare Drum, Modern 2")
    idio = os.path.join(vc, "Idiophones", "Struck Idiophones")
    files = {
        "rim": [os.path.join(snare, f"Snare3M_Xstick_v2_rr{r}_Mid.wav") for r in (1, 2)],
        "tick": [os.path.join(idio, "Woodblock", "wood_click_mp.wav")],
        "ting": [os.path.join(idio, "Triangles", "Triangle3_Hit_v1_rr1_Mid.wav")],
        "leaf": [
            os.path.join(
                src, "karoryfer.swirly-drums", "Samples", "snare_main", "snare_hit_vl5_rr1_top.wav"
            )
        ],
    }
    level = {"rim": 0.30, "tick": 0.15, "ting": 0.10, "leaf": 0.2, "splice": 0.10}
    where = {"rim": 0.05, "tick": -0.2, "ting": 0.2, "leaf": 0.05, "splice": 0.0}
    out, log, i = np.zeros((n, 2), np.float32), [], 0
    for bar, text in sheet["parts"]["extra"].items():
        for tok in text.split():
            place, name, touch = tok.split(":")
            t = seconds(sheet, int(bar), place)
            if (
                name == "splice"
            ):  # two edges of a cement splice running over the sound head (made here)
                x = np.zeros((2400, 2), np.float32)
                x[24:72] += np.hanning(48)[:, None]
                x[1000:1040] -= 0.7 * np.hanning(40)[:, None]
                x = filt(x, "band", (200, 4000), 1)
            else:
                x = load(files[name][i % len(files[name])])
                x = filt(x, "high", 250 if name in ("rim", "tick", "ting") else 90)
                x = x[max(0, onset(x, 0.2) - 48) :]
                x = stop_at(x, {"rim": 0.18, "tick": 0.12, "leaf": 0.2}.get(name, 3.0), 0.2)
                x[:32] *= fade_in(32)[:, None]
            x = x / np.abs(x).max() * level[name] * (int(touch) / 80) ** 1.5
            put(out, int(round(t * SR)) - 48, pan(x, where[name]))
            log.append((name, int(bar), place, round(t, 4), round(t, 4)))
            i += 1
    return out, log


def rain(sheet, path, n):
    """Real rain, exactly as long as its picture."""
    out = np.zeros((n, 2), np.float32)
    for bar in sheet["parts"]["rain"]:
        a, m = int(seconds(sheet, int(bar), "1") * SR), int(240 / sheet["tempo"] * SR)
        x = filt(filt(load(path)[6 * SR : 6 * SR + m + 2400], "high", 350), "low", 6500).copy()
        x = x / np.sqrt((x**2).mean()) * 0.02
        x[:720] *= fade_in(720)[:, None]
        x[-2400:] *= fade_in(2400)[::-1, None]
        put(out, a, x)
    return out


def play_drums(sheet, src, n):
    base = os.path.join(src, "karoryfer.swirly-drums", "Samples")
    parts = {k: np.zeros((n, 2), np.float32) for k in (*KIT, "stir")}
    count, log = dict.fromkeys(KIT, 0), []
    spb = 60 / sheet["tempo"]
    circle = np.zeros(sheet["bars"] * 4 + 1)
    for bar, name in sheet["parts"]["drums"].items():
        pat = sheet["patterns"][name]
        circle[(int(bar) - 1) * 4 : int(bar) * 4] = pat["stir"]
        for inst in ("tap", "ride", "hat", "kick", "cym"):
            for tok in pat.get(inst, "").split():
                place, touch = tok.split(":")
                t = seconds(sheet, int(bar), place)
                t0 = t + (0 if place == "1" else chance(inst, bar, place, 0.004))
                touch = int(touch) + chance(inst + "t", bar, place, 3)
                for piece in (inst, "wire") if inst == "tap" else (inst,):
                    folder, file, layers, gain = KIT[piece]
                    v = layers[int(np.clip(touch / 100 * len(layers), 0, len(layers) - 1))]
                    rrs = 2 if piece == "cym" else 4
                    x = load(os.path.join(base, folder, file.format(v=v, r=count[inst] % rrs + 1)))
                    x = x[max(0, onset(x, 0.12) - 48) :]
                    if inst == "tap":  # some takes hold the lifting brush half a second later
                        x = stop_at(x, 0.22, 0.12)
                    x = x / np.abs(x).max() * gain * KIT_LEVEL[piece] * (touch / 80) ** 1.6
                    if inst == "cym" and int(bar) < sheet["bars"]:
                        x = stop_at(x, 2.2, 1.5)
                    x[:24] *= fade_in(24)[:, None]
                    put(parts[piece], int(round(t0 * SR)) - 48, pan(x, KIT_PAN[piece]))
                log.append((inst, int(bar), place, round(t, 4), round(t0, 4)))
                count[inst] += 1
    # the circling brush: long recordings of a brush stirring on the skin, their loudness drawn by hand:
    # one circle a beat, fullest just after it, lifted where the pattern says 0
    k = 0
    loops = [
        load(os.path.join(base, "snare_stir", f"stir_dl{d}_rr{r}.wav"))
        for d, r in ((2, 1), (2, 2), (2, 3), (2, 4), (3, 1), (3, 2))
    ]
    bed = np.zeros((n + SR, 2), np.float32)
    at = 0
    while at < n:  # overlapped with equal-power fades
        x = loops[k % len(loops)][: 8 * SR]
        x = x / np.sqrt((x**2).mean())
        g = np.ones(len(x), np.float32)
        g[: SR // 2], g[-SR // 2 :] = fade_in(SR // 2), fade_in(SR // 2)[::-1]
        put(bed, at, x * g[:, None])
        at += len(x) - SR // 2
        k += 1
    bed = bed[:n]
    slow = np.sqrt(uniform_filter1d((bed**2).mean(1), SR // 4))
    bed = bed / np.maximum(slow, 0.2)[:, None]  # its own swells go, the drawn ones come
    t = np.arange(n) / SR / spb
    i = np.minimum(t.astype(int), len(circle) - 2)
    ph = t - i
    swish = (
        0.38
        + 0.62 * np.exp(-(((ph - 0.16) / 0.2) ** 2))
        + 0.25 * np.exp(-(((ph - 0.72) / 0.13) ** 2))
    )
    env = circle[i] * swish
    env = uniform_filter1d(uniform_filter1d(env, int(0.03 * SR)), int(0.02 * SR))
    parts["stir"] = pan(
        filt(bed, "high", 250) * (env * KIT_LEVEL["stir"])[:, None], KIT_PAN["stir"]
    )
    parts["ride"] = filt(parts["ride"], "high", 300)
    return parts, log


# ---------------------------------------------------------------- the room, the film, the projector


def room(src, rt=0.42):
    """A small room: the first reflections of a real hall, their tail damped to `rt` seconds."""
    sides = []
    for place in ("A414", "A405"):
        x = subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                os.path.join(src, "hall", f"rir-S0-{place}.wav"),
                "-f",
                "f32le",
                "-",
            ],
            capture_output=True,
            check=True,
        ).stdout
        x = np.frombuffer(x, np.float32).reshape(-1, 8).mean(1)
        x = x[int(np.abs(x).argmax()) + int(0.003 * SR) :][: int(0.7 * SR)]
        t = np.arange(len(x)) / SR
        x = (
            x
            * 10 ** (3 * t * (1 / 1.45 - 1 / rt))
            * np.minimum(t / 0.003, 1)
            * np.clip((0.7 - t) / 0.1, 0, 1)
        )
        sides.append(x / np.sqrt((x**2).sum()))
    return filt(np.stack(sides, 1), "high", 160)


def in_room(x, ir, db):
    wet = np.stack(
        [fftconvolve(0.7 * x[:, c] + 0.3 * x[:, 1 - c], ir[:, c])[: len(x)] for c in (0, 1)], 1
    )
    return x + wet.astype(np.float32) * 10 ** (db / 20)


def flutter(x, rng):
    """The uneven pull of a film transport: a slow wow and a quick flutter, together under 0.1 %."""
    n = len(x)
    t = np.arange(n) / SR
    speed = 0.00045 * np.sin(2 * np.pi * 0.55 * t + 0.3) + 0.00025 * np.sin(
        2 * np.pi * 1.3 * t + 1.1
    )
    speed += 0.0002 * np.sin(2 * np.pi * 9.0 * t) + 0.00012 * np.sin(2 * np.pi * 24.0 * t)
    at = np.arange(n) + np.cumsum(speed)
    fine = resample_poly(x, 4, 1, axis=0)
    y = np.stack([np.interp(at * 4, np.arange(len(fine)), fine[:, c]) for c in (0, 1)], 1)
    return (
        y.astype(np.float32),
        float(np.abs(speed).max() * 100),
        float(np.abs(at - np.arange(n)).max() / SR),
    )


def film_noise(n, seed=51):
    """Grain and dust of an optical track: soft hiss and a few small ticks (made here, not recorded)."""
    rng = np.random.default_rng(seed)
    hiss = filt(
        filt(rng.standard_normal((n, 1)).astype(np.float32), "band", (300, 5200), 1), "low", 6000, 2
    )
    hiss /= np.sqrt((hiss**2).mean())
    slow = np.interp(
        np.arange(n),
        np.arange(0, n + SR, SR),
        1 + 0.18 * rng.standard_normal(n // SR + 2)[: len(np.arange(0, n + SR, SR))],
    )
    ticks = np.zeros((n, 1), np.float32)
    for at in rng.uniform(0.3 * SR, n - 0.6 * SR, 70):
        m = int(rng.uniform(20, 70))
        ticks[int(at) : int(at) + m, 0] += rng.normal() * np.hanning(m) * 5
    return np.repeat(hiss * slow[:, None] + filt(ticks, "band", (500, 5000), 1), 2, 1).astype(
        np.float32
    )


def projector(src, n, sheet):
    """A real 8 mm projector: it starts before the tune, fades under it, comes back at the end and is
    switched off: its last turns slow down like the motor."""
    x = load(os.path.join(src, "projector", "bh8mm.mp3"))
    x = filt(filt(x.mean(1, keepdims=True), "high", 140), "low", 6500)
    x = x / np.sqrt((x[2 * SR : 5 * SR] ** 2).mean())
    out = np.zeros((n, 1), np.float32)
    start = x[: int(5.6 * SR)].copy()
    t = np.arange(len(start)) / SR
    env = np.interp(t, [0, 0.1, 1.2, 2.2, 4.5, 5.6], [0, 0.9, 1, 0.55, 0.22, 0])
    put(out, 0, start * env[:, None])
    # the end: from bar 30 on, off at beat 2 of bar 32
    t_in, t_off, t_end = seconds(sheet, 30, "1"), seconds(sheet, 32, "2"), n / SR - 0.12
    m = int((t_end - t_in) * SR)
    t = t_in + np.arange(m) / SR
    rate = np.where(t < t_off, 1.0, np.clip(1 - (t - t_off) / (t_end - t_off), 0, 1) ** 0.8)
    where = int(0.9 * SR) + np.cumsum(rate)
    loop = np.vstack([x[: int(5.4 * SR)]] * 1)
    y = np.interp(where, np.arange(len(loop)), loop[:, 0]).astype(np.float32)
    env = np.interp(
        t,
        [t_in, seconds(sheet, 31, "1"), seconds(sheet, 31, "3"), t_off, t_off + 0.7, t_end],
        [0, 0.3, 0.7, 0.9, 0.4, 0],
    )
    put(out, int(t_in * SR), (y * env)[:, None])
    return np.repeat(out, 2, 1)


# ---------------------------------------------------------------- mix and master


def write_wav(path, x, bits=24):
    codec = "flac" if path.endswith(".flac") else "pcm_s24le" if bits == 24 else "pcm_f32le"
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
            *(["-sample_fmt", "s32"] if codec == "flac" else []),
            path,
        ],
        input=x.astype(np.float32).tobytes(),
        check=True,
    )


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
        for mark, name in (("I:", "lufs"), ("LRA:", "lra"), ("Peak:", "true_peak")):
            if line.strip().startswith(mark):
                out[name] = float(line.split()[1])
    return out


def limit(x, tp, look=0.003, release=0.09):
    peak = np.abs(resample_poly(x, 4, 1, axis=0)).max(1)[: 4 * len(x)].reshape(-1, 4).max(1)
    need = np.minimum(1, 10 ** (tp / 20) / np.maximum(peak, 1e-9))
    w = int(look * SR)
    held = minimum_filter1d(need, 2 * w + 1)
    c, g, v = np.exp(-1 / (release * SR)), np.empty_like(held), 1.0
    for i, h in enumerate(held):
        v = min(h, 1 - (1 - v) * c)
        g[i] = v
    g = uniform_filter1d(g, w)
    return (x * g[:, None]).astype(np.float32), float(-20 * np.log10(g.min()))


def squeeze(x, over_db=-17, ratio=1.6, attack=0.012, release=0.18):
    """A gentle valve-like levelling amplifier over the whole band."""
    b = 48
    rms = np.sqrt((x[: len(x) // b * b] ** 2).mean(1).reshape(-1, b).mean(1) + 1e-12)
    want = np.minimum(0, (over_db - 20 * np.log10(rms)) * (1 - 1 / ratio))
    ka, kr, v, g = np.exp(-b / SR / attack), np.exp(-b / SR / release), 0.0, np.empty_like(want)
    for i, w in enumerate(want):
        c = ka if w < v else kr
        v = c * v + (1 - c) * w
        g[i] = v
    gain = 10 ** (np.interp(np.arange(len(x)), (np.arange(len(g)) + 0.5) * b, g) / 20)
    return (x * gain[:, None]).astype(np.float32), float(-g.min())


def film_track(x):
    """What an optical track does: little below 70 Hz and above 7 kHz, a soft overload."""
    x = filt(x, "high", 62, 2)
    drive = 1.6
    x = np.tanh(drive * x + 0.06) - np.tanh(0.06)
    x = x / drive
    fine = sosfiltfilt(butter(3, 7600 / (SR / 2), output="sos"), x, axis=0)
    return filt(bell(fine.astype(np.float32), 2300, 1.5, 0.8), "high", 25)


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    s_piano, src, out = argv[:3]
    os.makedirs(os.path.join(out, "stems"), exist_ok=True)
    sheet = json.load(open(os.path.join(HERE, "score.json")))
    mixer = json.load(open(os.path.join(HERE, "mix_settings.json")))
    n = int(sheet["seconds"] * SR)
    piano, l1 = play_piano(sheet, s_piano, n)
    bass, l2 = play_bass(sheet, src, n)
    vibes, l3 = play_vibes(sheet, src, n)
    kit, l4 = play_drums(sheet, src, n)
    reed, l5 = play_reed(sheet, src, n)
    extra, l6 = play_extra(sheet, src, n)
    drums = sum(kit[k] * 10 ** (mixer["kit_db"].get(k, 0) / 20) for k in kit)
    ir = room(s_piano)
    raw = {
        "piano": pan(piano, 0, 0.5),
        "bass": bass,
        "vibes": pan(vibes, 0, 0.6),
        "drums": drums,
        "reed": reed,
        "extra": extra,
    }
    stems = {}
    points = sorted(
        (float(b), g) for b, g in sheet["dynamics_db"].items()
    )  # by bar, straight between
    loud = 10 ** (
        np.interp(np.arange(n) / SR * sheet["tempo"] / 240 + 1, *zip(*points, strict=False)) / 20
    )
    for k, x in raw.items():
        for kind, *a in mixer["eq"].get(k, []):
            x = {
                "high": lambda: filt(x, "high", a[0]),
                "low": lambda: filt(x, "low", a[0], 1),
                "bell": lambda: bell(x, *a),
            }[kind]()
        if k == "bass":  # a little warmth, so that a small loudspeaker still says which note it is
            peak = np.abs(x).max()
            x = x + 0.35 * filt(np.tanh(3 * x / peak) * peak - x, "band", (180, 1400), 1)
        x = pan(x, mixer["pan"][k]) if k in mixer["pan"] else x
        x = x * loud[:, None]
        stems[k] = in_room(x, ir, mixer["wet_db"][k]) * 10 ** (mixer["gain_db"][k] / 20)
    stems["rain"] = rain(sheet, os.path.join(s_piano, "fx", "rain_heavy.flac"), n) * 10 ** (
        mixer["gain_db"]["rain"] / 20
    )
    music, squeezed = squeeze(sum(stems.values()) * 10 ** (mixer["drive_db"] / 20))
    music, wow, drift = flutter(film_track(music), None)
    for f, db, q in mixer["master_eq"]:
        music = bell(music, f, db, q)
    noise = film_noise(n)
    t = np.arange(n) / SR
    noise *= np.interp(t, [0, 0.25, 62.0, 63.75, 63.9], [0, 1, 1, 0.25, 0])[:, None]
    machine = projector(src, n, sheet)
    end = np.interp(t, [0, 0.003, 63.0, 63.82, 64], [0, 1, 1, 0, 0]) ** np.where(t > 32, 1.6, 1)
    music = music * end[:, None]
    lufs, tp, gain = mixer["lufs"], mixer["true_peak"], 0.0
    tmp = os.path.join(out, "_t.wav")
    for _ in range(9):
        y, cut = limit(
            music * 10 ** (gain / 20)
            + noise * 10 ** (mixer["noise_db"] / 20)
            + machine * 10 ** (mixer["projector_db"] / 20),
            tp - 0.3,
        )
        write_wav(tmp, y, 32)
        off = lufs - measure(tmp)["lufs"]
        if gain and abs(off) < 0.05:
            break
        gain += off
    os.remove(tmp)
    y[int(63.93 * SR) :] = 0
    wav, m4a = os.path.join(out, "travel.wav"), os.path.join(out, "travel.m4a")
    write_wav(wav, y)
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
    for k, x in {
        **stems,
        "noise": noise * 10 ** (mixer["noise_db"] / 20),
        "projector": machine * 10 ** (mixer["projector_db"] / 20),
    }.items():
        write_wav(os.path.join(out, "stems", f"{k}.flac"), x * 0.5)  # 6 dB of room
    info = {
        "seconds": n / SR,
        "wav": measure(wav),
        "m4a": measure(m4a),
        "music_gain_db": round(gain, 2),
        "limiter_max_db": round(cut, 2),
        "leveller_max_db": round(squeezed, 2),
        "speed_error_max_percent": round(wow, 3),
        "drift_max_ms": round(drift * 1000, 2),
    }
    json.dump(
        {**info, "onsets": l1 + l2 + l3 + l4 + l5 + l6}, open(os.path.join(out, "mix.json"), "w")
    )
    print(json.dumps(info))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
