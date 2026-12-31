"""Screech's jump call: a short, dopey attempt at a red-tailed hawk's call, made here, not recorded.

A voice: a buzzing source on a falling pitch that cracks on its way, breath, and a mouth of three
resonances that goes from "kee" to "aah" and ends in "uh" with the tongue in the way. `cut.py`
writes it like every other clip.
"""

import numpy as np

RATE = 48000
# (seconds, highest pitch in Hz, where the voice cracks, how far down it falls)
TAKES = ((0.85, 980, 0.42, 0.44), (0.72, 1060, 0.55, 0.5), (0.9, 900, 0.36, 0.4))
MOUTH = (  # share of the call: three resonances in Hz
    (0.0, (380, 2500, 3300)),
    (0.35, (430, 2350, 3200)),
    (0.7, (820, 1450, 2700)),
    (1.0, (560, 1050, 2400)),
)
WIDE = (130, 220, 320)  # Hz of each resonance
LOUD = (1.0, 0.75, 0.35)


def call(seconds, top, crack, falls, seed):
    """One take, as samples between about -1 and 1."""
    rng = np.random.default_rng(seed)
    t = np.arange(int(seconds * RATE)) / RATE
    u = t / seconds
    # up into it, held for a moment, then down; the voice jumps at the crack and slides back
    pitch = top * np.interp(u, [0, 0.07, 0.25, 0.8, 1], [0.62, 1, 0.97, falls * 1.15, falls])
    pitch *= (
        1
        - 0.3 * np.exp(-(((u - crack) / 0.022) ** 2))
        + 0.12 * np.exp(-(((u - crack - 0.06) / 0.03) ** 2))
    )
    drift = np.interp(u, np.linspace(0, 1, 24), rng.normal(0, 0.012, 24))
    pitch *= 1 + 0.028 * u * np.sin(2 * np.pi * 7.5 * t) + drift
    turn = 2 * np.pi * np.cumsum(pitch) / RATE
    # the buzz as single tones, each as loud as the mouth lets it through
    at = np.array([share for share, _ in MOUTH])
    voice = np.zeros_like(t)
    for k in range(1, 15):
        tone = k * pitch
        through = sum(
            loud / (1 + ((tone - np.interp(u, at, [f[i] for _, f in MOUTH])) / wide) ** 2)
            for i, (wide, loud) in enumerate(zip(WIDE, LOUD, strict=True))
        )
        voice += (0.12 + through) * k**-0.9 * np.sin(k * turn) * (tone < 9000)
    breath = np.convolve(rng.normal(0, 1, len(t)), np.hanning(9) / 4.5, "same")
    voice += 0.12 * breath * (0.5 + 0.5 * np.sin(turn)) * (0.6 + u)
    rasp = 1 + 0.22 * np.sin(turn / 2) * np.interp(u, [0, 0.3, 0.6, 1], [0.2, 1, 0.8, 0.3])
    lips = 1 - 0.55 * np.interp(u, [0.7, 0.8, 1], [0, 1, 1]) * (
        0.5 + 0.5 * np.sin(2 * np.pi * 21 * t)
    )
    loud = np.interp(u, [0, 0.05, 0.3, 0.75, 1], [0, 0.9, 1, 0.65, 0])
    out = voice * rasp * lips * loud
    return out / np.abs(out).max()


def takes():
    """All takes of the clip."""
    return [call(*take, seed) for seed, take in enumerate(TAKES)]
