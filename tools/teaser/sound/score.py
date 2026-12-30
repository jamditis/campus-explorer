"""Play score.json with recorded instruments in a measured concert hall.

`render(cut, SRC_DIR)` gives the music as stereo stems (piano, strings, drums) at 48 kHz. Nothing is
drawn by chance: every small difference in time and touch comes from a fixed seed, so the same notes
and samples give the same sound. mix.py puts the real sounds round it.

SRC_DIR holds `salamander/` (the piano), `vsco/` (strings and drums) and `hall/` (impulses),
each unpacked as published; CREDITS.md says where they come from. Needs ffmpeg, numpy and scipy.
"""

import glob
import json
import os
import re
import subprocess

import numpy as np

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

# string banks: folder, the soft and the loud take in the file name, octaves the names stand too low
BANKS = {
    "violins": ("Strings/Violin Section/susVib", "v1", "v2", 1),
    "violin": ("Strings/Solo Violin/Arco Vib", "p", "f", 0),
    "violas": ("Strings/Viola Section/susvib", "v1", "v2", 1),
    "cellos": ("Strings/Cello Section/susvib", "v1", "v3", 1),
    "bass": ("Strings/Solo Contrabass/SusVib", "v1", "v3", 1),
    "tremolo": ("Strings/Violin Section/Trem", "v1", "v2", 1),
    "violas_short": ("Strings/Viola Section/spic", "v1", "v2", 1),
    "cellos_short": ("Strings/Cello Section/spic", "v1", "v2", 1),
}
WET = {"S0p": -9.0, "S0d": -8.0, "S1": -4.0, "S2": -3.0, "S3": -3.0, "S4": -5.0}  # hall, dB


# ---------------------------------------------------------------- reading the score (unit tested)


def midi(name):
    """MIDI number of a note name: C4 is 60, Bb and A# are the same key."""
    m = re.fullmatch(r"([A-G][#b]?)(-?\d)", name)
    return SEMI[m[1]] + 12 * (int(m[2]) + 1)


def parse_bar(text):
    """[(beat, beats, (midi, ...)), ...] of one bar; rests are left out."""
    out, at = [], 0.0
    for tok in text.split():
        names, beats = tok.split(":")
        beats = float(beats)
        if names != "-":
            out.append((at, beats, tuple(midi(n) for n in names.split("+"))))
        at += beats
    return out, at


def seconds(bar, beat, tempo=72, lean=None):
    """Film time of a beat. `lean` {bar: ms} holds the middle of a bar back, never a bar line."""
    extra = 0.0
    if lean and 0 < beat < 4:
        extra = float(lean.get(str(bar), 0)) / 1000 * np.sin(np.pi * beat / 4) ** 2
    return ((bar - 1) * 4 + beat) * 60 / tempo + extra


def notes(cut, voice, tempo=72):
    """[(start s, end s, bar number, (midi, ...))] of a voice, in time order."""
    out = []
    for bar, text in cut["parts"].get(voice, {}).items():
        for beat, beats, keys in parse_bar(text)[0]:
            t0 = seconds(int(bar), beat, tempo, cut.get("lean"))
            t1 = seconds(int(bar), beat + beats, tempo, cut.get("lean"))
            out.append((t0, t1, int(bar) + beat / 4, keys))
    return sorted(out)


def breath(cut, t, tempo=72):
    """Seconds by which the strings lift their bows before the bar line at film time t, or 0."""
    bar = t * tempo / 240 + 1
    if abs(bar - round(bar)) > 1e-3:
        return 0.0
    return cut.get("breath", {}).get(str(round(bar)), 0) / 1000


def pedal_up(cut, bar, beat, tempo=72):
    """Film time at which the pedal down at this beat is lifted: the next bar line, or the next beat
    in `pedal` {bar: [beats]}, where the harmony changes inside the bar."""
    later = [b for b in cut.get("pedal", {}).get(str(bar), []) if b > beat]
    return seconds(bar, min(later), tempo, cut.get("lean")) if later else seconds(bar + 1, 0, tempo)


def curve(points, bars):
    p = np.array(points, float)
    return np.interp(bars, p[:, 0], p[:, 1])


# ---------------------------------------------------------------- samples


def load(path, rate=SR):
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
            str(rate),
            "-",
        ],
        capture_output=True,
        check=True,
    ).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def level(x, win=960):
    e = np.convolve((x**2).mean(1), np.ones(win) / win, "same")
    return np.sqrt(np.maximum(e, 0))


def off_pitch(x, f0, partials=(1, 2, 3, 4)):
    """Cents by which a held note stands off f0. Vibrato spreads each partial, so the middle of its
    energy counts, not its highest line; stronger partials count more."""
    n = len(x)
    power = np.abs(np.fft.rfft(x * np.hanning(n), 8 * n)) ** 2
    df, cents, weight = SR / (8 * n), [], []
    for k in partials:
        a, b = (int(k * f0 * 2 ** (c / 1200) / df) for c in (-80, 80))
        if b < len(power):
            i = np.arange(max(a, 1), b)
            cents.append((1200 * np.log2(i * df / (k * f0)) * power[i]).sum() / power[i].sum())
            weight.append(np.sqrt(power[i].sum()))
    return float(np.average(cents, weights=weight))


def finer(x, up=4):
    """The same sound with `up` times the samples: the low-pass of scipy's resample_poly, in numpy
    alone, because the check machine that runs the tests has no scipy."""
    half = 10 * up
    h = np.sinc(np.arange(-half, half + 1) / up) * np.kaiser(2 * half + 1, 5.0)
    h *= up / h.sum()
    spread = np.zeros((len(x) * up, x.shape[1]))
    spread[::up] = x
    return np.stack([np.convolve(c, h)[half : half + len(c)] for c in spread.T], 1)


def steady(x, f0, step=0.1, win=0.4):
    """Take the slow drift out of a held note (a player who starts flat and slides up), and leave
    its vibrato, which is faster than the window."""
    w = int(win * SR)
    at = np.arange(0, max(len(x) - w, 1), int(step * SR))
    if len(x) < 2 * w:
        return x
    mono = x.mean(1)
    cents = np.pad([off_pitch(mono[a : a + w], f0, (1, 2)) for a in at], 1, "edge")
    cents = np.median([cents[:-2], cents[1:-1], cents[2:]], axis=0)  # one bad reading is left out
    rate = 2 ** (-np.interp(np.arange(len(x)), at + w / 2, np.clip(cents, -50, 50)) / 1200)
    where = np.concatenate([[0], np.cumsum(rate)])
    where = where[where < len(x) - 1] * 4
    fine = finer(x)
    return np.stack([np.interp(where, np.arange(len(fine)), fine[:, c]) for c in (0, 1)], 1).astype(
        np.float32
    )


def shift(x, semis):
    """Resample so the sound stands `semis` higher (exact band-limited resampling)."""
    from scipy.fft import next_fast_len
    from scipy.signal import resample

    if abs(semis) < 0.005:
        return x
    n = next_fast_len(len(x))
    m = int(round(n * 2 ** (-semis / 12)))
    pad = np.vstack([x, np.zeros((n - len(x), 2), np.float32)])
    y = resample(pad, m, axis=0)[: int(len(x) * 2 ** (-semis / 12))]
    return y.astype(np.float32)


def filt(x, kind, freq, order=2):
    from scipy.signal import butter, sosfilt

    sos = butter(order, np.array(freq) / (SR / 2), kind, output="sos")
    return sosfilt(sos, x, axis=0).astype(np.float32)


def shelf(x, freq, db):
    """High shelf: everything well above `freq` moves by `db`."""
    low = filt(x, "low", freq, 1)
    return low + (x - low) * 10 ** (db / 20)


class Bank:
    """The takes of one string section, each brought to pitch and to one level."""

    def __init__(self, src, name):
        folder, soft, loud, octave = BANKS[name]
        self.short = name.endswith("_short")
        self.takes, self.cache = {}, {}
        for p in sorted(glob.glob(os.path.join(src, "vsco", folder, "*.wav"))):
            m = re.search(
                r"_([A-G]#?)(\d)_(v\d|p|f)(?:_(?:rr|RR)?(\d))?\.wav$", os.path.basename(p)
            )
            if m and m[3] in (soft, loud):
                key = (midi(f"{m[1]}{int(m[2]) + octave}"), m[3] == loud)
                self.takes.setdefault(key, []).append(p)

    def take(self, key, loud, nth=0, alt=False):
        """(samples, seconds to half level, seconds to full level) of one note."""
        roots = sorted({k for k, ld in self.takes if ld == loud}, key=lambda k: abs(k - key - 0.1))
        root = roots[1 if alt and abs(roots[1] - key) <= 4 else 0]
        paths = self.takes[(root, loud)]
        path = paths[nth % len(paths)]
        if (path, key) not in self.cache:
            x = load(path)
            f0 = 440 * 2 ** ((root - 69) / 12)
            seg = x[int(0.04 * SR) : int(0.3 * SR)] if self.short else x[SR : 3 * SR]
            cents = off_pitch(seg.mean(1), f0) if not self.short else 0.0
            x = shift(x, key - root - cents / 100)
            if not self.short:
                x = steady(x[: 8 * SR], 440 * 2 ** ((key - 69) / 12))
            e = level(x)
            ref = e.max() if self.short else np.median(e[SR : 3 * SR])
            half, full = (np.argmax(e > f * ref) / SR for f in (0.5, 0.9))
            x = x / ref
            if not self.short:  # even out the slow swells of the take, keep its attack and vibrato
                slow = level(x, SR // 7)
                even = np.clip(slow, 0.4, 2.5) ** -0.7
                x *= np.where(np.arange(len(x)) < full * SR, 1, even)[:, None]
            self.cache[(path, key)] = (x, half, full)
        return self.cache[(path, key)]


def fades(n, rise, fall):
    """Equal-power rise over the first `rise` samples and fall over the last `fall`."""
    g = np.ones(n, np.float32)
    rise, fall = min(rise, n), min(fall, n)
    g[:rise] *= np.sin((np.arange(rise) + 0.5) / rise * np.pi / 2)
    g[n - fall :] *= np.cos((np.arange(fall) + 0.5) / fall * np.pi / 2)
    return g


def put(buf, at, x):
    """Add x to buf from sample `at`, cut to what fits."""
    a, b = max(at, 0), min(at + len(x), len(buf))
    if b > a:
        buf[a:b] += x[a - at : b - at]


def pan(x, p, width=0.8):
    mid, side = x.mean(1), (x[:, 0] - x[:, 1]) / 2 * width
    th = (p + 1) * np.pi / 4
    return np.stack([mid * np.cos(th) * 1.414 + side, mid * np.sin(th) * 1.414 - side], 1)


# ---------------------------------------------------------------- players


def play_strings(cut, voice, spec, bank, n, rng, tempo):
    """One section, one line: notes that touch are slurred (sustain into sustain), the first of a
    phrase keeps its own attack. At a bar in `breath` the bows lift a little early and set anew.
    Loudness follows the curve and mixes soft and loud takes."""
    out = np.zeros((n, 2), np.float32)
    line = notes(cut, voice, tempo)
    bars = np.arange(0, n / SR + 0.01, 0.01) * tempo / 240 + 1
    dyn = curve(cut["curve"]["strings"], bars)
    for i, (t0, t1, bar, keys) in enumerate(line):
        tied_in = i > 0 and abs(line[i - 1][1] - t0) < 0.02 and not breath(cut, t0, tempo)
        tied_out = i + 1 < len(line) and abs(line[i + 1][0] - t1) < 0.02
        lift = breath(cut, t1, tempo) if tied_out else 0.0
        jitter = 0.0 if abs(bar - round(bar)) < 1e-6 else rng.uniform(-0.007, 0.007)
        for alt in (False,) if bank.short else (False, True):  # two desks, not one
            for loud in (False, True):
                x, half, full = bank.take(keys[0], loud, i, alt)
                late = 0.012 if alt else 0.0
                if bank.short:
                    a, lead, rise = 0.0, np.argmax(level(x, 240) > 0.5) / SR, 0.002
                    end, fall = t0 + 0.32, 0.12
                else:
                    if tied_in or alt:  # the second desk always joins from inside the note
                        a, lead, rise = full + 0.05 + (0.4 if alt else 0), 0.06, 0.09
                    else:
                        lead = min(half, 0.16)
                        a, rise = half - lead, max(0.02, min(lead, 0.1))
                    end, fall = (t1 + 0.05, 0.1) if tied_out else (t1 + 0.35, 0.45)
                    if lift:
                        end, fall = t1 - lift + 0.1, 0.16
                ahead = spec.get("ahead", 0) / 1000  # high strings speak late, so they play early
                start, end = t0 - lead + jitter + late - ahead, end - ahead
                m = int((end - start) * SR)
                y = x[int(a * SR) : int(a * SR) + m]
                m = len(y)
                y = y * fades(m, int(rise * SR), int(fall * SR))[:, None]
                t = start + np.arange(m) / SR
                d = np.interp(t, np.arange(len(dyn)) * 0.01, dyn)
                mix = np.clip((d - 0.3) / 0.6, 0, 1) * np.pi / 2
                g = 10 ** ((d - 1) * 16 / 20) * (np.sin(mix) if loud else np.cos(mix))
                if not bank.short:  # every bow breathes a little
                    g *= 0.88 + 0.12 * np.sin(np.pi * np.clip((t - t0) / (t1 - t0), 0, 1))
                put(out, int(round(start * SR)), y * (g * (0.6 if alt else 1.0))[:, None])
    out = shelf(filt(out, "high", 35 if voice in ("cb", "vc", "rvc") else 120), 4500, -5)
    return pan(out * 10 ** (spec["gain"] / 20), spec["pan"])


class Piano:
    """The grand piano's soft layers behind felt: darker the softer it is played."""

    def __init__(self, src):
        self.takes = {}
        for p in glob.glob(os.path.join(src, "salamander", "*", "*", "*v*.wav")):
            m = re.fullmatch(r"([A-G]#?\d)v(\d+)\.wav", os.path.basename(p))
            if m:
                self.takes.setdefault(int(m[2]), {})[midi(m[1])] = p
        self.noise = {
            k: glob.glob(os.path.join(src, "salamander", "*", "*", f"pedal{k}1.wav")) for k in "DU"
        }
        self.cache = {}

    def note(self, key, vel):
        layer = next((v for lim, v in ((48, 4), (64, 6), (80, 8), (98, 10)) if vel < lim), 12)
        layer = min(self.takes, key=lambda v: abs(v - layer))
        root = min(self.takes[layer], key=lambda k: abs(k - key))
        if (key, layer) not in self.cache:
            x = load(self.takes[layer][root])[: 9 * SR]
            first = np.argmax(np.abs(x).max(1) > 0.06 * np.abs(x).max())
            cents = 0.0
            if root < 45:  # the lowest strings are a little flat: bring their overtones in tune
                cents = off_pitch(
                    x[4800 : 2 * SR].mean(1), 440 * 2 ** ((root - 69) / 12), (2, 3, 4)
                )
            x = shift(x[max(0, first - 96) :], key - root - cents / 100)
            self.cache[(key, layer)] = x / np.sqrt((x[: SR // 2] ** 2).mean())
        x = self.cache[(key, layer)]
        f0 = 440 * 2 ** ((key - 69) / 12)
        x = filt(x, "low", min(15000, max(900, 2.5 * f0) + 9000 * (vel / 127) ** 2.2), 1)
        return shelf(x, 2500, -9 * (1 - vel / 127))


def play_piano(cut, voices, src, n, rng, tempo):
    out = np.zeros((n, 2), np.float32)
    piano = Piano(src)
    end_bar = cut["bars"] + 1
    for voice in ("pm", "pa", "pb"):
        for t0, t1, bar, keys in notes(cut, voice, tempo):
            beat = (bar % 1) * 4
            vel = 116 * curve(cut["curve"]["piano"], bar) + voices[voice]["vel"]
            vel += {0.0: 2.0, 2.0: 0.0}.get(beat, -2.0) + rng.uniform(-2, 2)
            # the pedal is lifted just after each new harmony; the last one is left to ring
            up = pedal_up(cut, int(bar), beat, tempo) + 0.07
            if voice == "pm":  # an upbeat rings into its long note, the other steps only touch
                ring = 0.3 if beat == 0 else 0.12
                up = max(t1 + 0.03, up if beat == 3 else min(up, t1 + ring))
            if int(bar) + 1 == end_bar:
                up = n / SR
            loud = 10 ** (voices[voice]["gain"] / 20)
            for j, key in enumerate(keys):
                soft = (len(keys) - 1 - j) * (3 if voice == "pm" else 0)  # top note sings
                x = piano.note(key, np.clip(vel - soft, 12, 120))
                on = t0 + (0 if beat == 0 else rng.uniform(-0.006, 0.006)) + 0.004 * j
                m = min(len(x), int((up - on + 0.5) * SR))
                g = fades(m, 48, 1)
                rel = np.arange(m) / SR - (up - on)
                g *= np.exp(-np.maximum(rel, 0) / 0.11) * np.clip((m - np.arange(m)) / 480, 0, 1)
                amp = 10 ** (((vel - soft) / 127 - 1) * 18 / 20) * loud
                where = np.clip((key - 62) / 60, -0.35, 0.35)
                put(out, int(round(on * SR)) - 96, pan(x[:m], where, 0.7) * (g * amp)[:, None])
    for bar in range(2, cut["bars"] + 1):  # the pedal's own felt and wood, barely there
        for k, at in (("U", -0.02), ("D", 0.16)):
            if piano.noise[k]:
                x = load(piano.noise[k][0])[:SR]
                x = x / max(np.abs(x).max(), 1e-6) * fades(len(x), 48, 4800)[:, None]
                put(out, int((seconds(bar, 0, tempo) + at) * SR), x * 0.0022)
    return filt(out, "high", 28)


def play_drums(cut, src, n, tempo):
    out = np.zeros((n, 2), np.float32)
    perc = os.path.join(src, "vsco", "Percussion")
    old = os.path.join(src, "vsco", "VSCO 1 Percussion")
    t1_hz = 49.0 - 0.09  # the lowest timpano speaks on C#3

    def one(path, semis=0.0):
        x = shift(load(path), semis)
        return x / level(x).max()

    for bar, beat, kind, vel in cut.get("hits", []):
        name, _, note = kind.partition(":")
        if name == "drum":
            take = "ppp_1 pp_1 mp_1 mp_2 f_1 f_2 ff_1 fff_1 fff_2".split()[min(8, int(vel * 9))]
            x, g = one(os.path.join(old, "drums", "bass", f"bdrum_{take}.wav")), 0.9
        elif name == "timp":
            hit = f"Timpani1_Hit_v{1 if vel < 0.4 else 3}_rr1_Sum.wav"
            x = one(os.path.join(perc, "Timpani", hit), midi(note) - t1_hz)
            g = 0.34
        else:
            x = one(os.path.join(perc, f"cymbal-crash1_{'ff_rr2' if vel > 0.8 else 'mf_rr1'}.wav"))
            x, g = shelf(filt(x, "high", 250), 6000, -5), 0.16
        lead = int(np.argmax(np.abs(x).max(1) > 0.25 * np.abs(x).max()))
        amp = g * 10 ** ((vel - 1) * 30 / 20)
        x = x * fades(len(x), 24, SR // 4)[:, None] * amp
        put(out, int(seconds(bar, beat, tempo) * SR) - lead, x)
    for bar, beat, kind, vel, length in cut.get("swells", []):
        name, _, note = kind.partition(":")
        at = seconds(bar, beat, tempo)
        amp = 10 ** ((vel - 1) * 30 / 20)
        if name == "swell":  # the cymbal's own crescendo, its top on the beat
            take = "roll4_fff_long" if length > 3.8 else "roll3_ff"
            susp = os.path.join(old, "varMetal", "Cymbals", "susp")
            x = one(os.path.join(susp, f"susp_hit_softmall_{take}.wav"))
            top = int(level(x).argmax())
            a = max(0, top - int(length * SR))
            x = shelf(filt(x[a:], "high", 200), 6000, -4)
            g = 0.2 * fades(len(x), min(SR, top - a), SR)
            put(out, int(at * SR) - (top - a), x * (g * amp)[:, None])
        else:  # a timpani roll that grows into the beat
            x = one(
                os.path.join(perc, "Timpani", "Rolls", "Timpani1_Roll_v3_rr1_Sum.wav"),
                midi(note) - t1_hz,
            )[SR:]
            m = int((length + 0.12) * SR)
            rise = np.linspace(0, 1, m) ** 1.7
            put(
                out,
                int((at - length) * SR),
                x[:m] * (0.16 * amp * rise * fades(m, 4800, int(0.12 * SR)))[:, None],
            )
    return out


# ---------------------------------------------------------------- the hall


def hall(src, seat, stretch=2.3):
    """Stereo impulse response of one place on the stage: two seats of the hall, left and right,
    without the direct sound (the dry recording is that), its decay stretched from 1.45 s to
    `stretch` s with a gain that rises over time."""
    sides = []
    for place in ("A414", "A405"):  # left and right as the audience sees the stage
        raw = subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                os.path.join(src, "hall", f"rir-{seat}-{place}.wav"),
                "-f",
                "f32le",
                "-",
            ],
            capture_output=True,
            check=True,
        ).stdout
        x = np.frombuffer(raw, np.float32).reshape(-1, 8).mean(1)
        x = x[int(np.abs(x).argmax()) + int(0.004 * SR) :]
        t = np.arange(len(x)) / SR
        x = x * 10 ** (3 * t * (1 / 1.45 - 1 / stretch)) * np.minimum(t / 0.004, 1)
        x = x * np.clip((t[-1] - t) / 0.5, 0, 1)
        sides.append(x)
    n = min(map(len, sides))
    y = np.stack([s[:n] / np.sqrt((s**2).sum()) for s in sides], 1)
    return filt(y, "high", 110)


def in_hall(x, ir, db):
    from scipy.signal import fftconvolve

    lead = int(0.012 * SR)
    wet = np.stack([fftconvolve(0.75 * x[:, c] + 0.25 * x[:, 1 - c], ir[:, c]) for c in (0, 1)], 1)
    out = x.copy()
    out[lead:] += wet[: len(x) - lead].astype(np.float32) * 10 ** (db / 20)
    return out


def render(cut_name, src, tail=0.0, sheet=None, only=None):
    """{stem: stereo samples} of one cut. `only` a list of voices: just those, dry (for checks)."""
    sheet = sheet or json.load(open(os.path.join(HERE, "score.json")))
    cut, voices, tempo = sheet["cuts"][cut_name], sheet["voices"], sheet["tempo"]
    n = int(round((cut["bars"] * 240 / tempo + tail) * SR))
    if only:
        dry = np.zeros((n, 2), np.float32)
        for v in only:
            rng = np.random.default_rng(7)
            if voices[v]["inst"] == "piano":
                alone = dict(cut, parts={v: cut["parts"].get(v, {})})
                dry += play_piano(alone, voices, src, n, rng, tempo)
            else:
                dry += play_strings(cut, v, voices[v], Bank(src, voices[v]["inst"]), n, rng, tempo)
        return {"dry": dry}
    piano = play_piano(cut, voices, src, n, np.random.default_rng(1), tempo) * 0.54
    seats = {s: np.zeros((n, 2), np.float32) for s in ("S1", "S2", "S3", "S4")}
    banks = {}
    for k, (name, spec) in enumerate(voices.items()):
        if spec["inst"] != "piano" and cut["parts"].get(name):
            bank = banks.setdefault(spec["inst"], Bank(src, spec["inst"]))
            rng = np.random.default_rng(100 + k)
            seats[spec["seat"]] += play_strings(cut, name, spec, bank, n, rng, tempo) * 0.2
    drums = play_drums(cut, src, n, tempo)
    strings = sum(in_hall(x, hall(src, s), WET[s]) for s, x in seats.items())
    ir = hall(src, "S0")
    return {
        "piano": in_hall(piano, ir, WET["S0p"]),
        "strings": strings,
        "drums": in_hall(drums, ir, WET["S0d"]),
    }
