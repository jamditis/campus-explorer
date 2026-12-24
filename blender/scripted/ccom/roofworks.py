"""The machines on the flat roof behind the tiles: big air handlers of grey panels and the silver
ducts that lead to and from them. Pure."""

import math

from facade import blocks
from facade.lowroof import tube


def _unit(n, deck, out):
    """An air handler: a body on a base frame, panels parted by thin ribs, grilles at its foot and a
    lid that stands over a little."""
    (s0, s1), (u0, u1), top = n["s"], n["u"], deck + n["high"]
    out["grille"] += blocks.box(
        (s0 + 0.1, s1 - 0.1), (u0 + 0.1, u1 - 0.1), (deck - 0.05, deck + 0.3)
    )
    out["machine"] += blocks.box(n["s"], n["u"], (deck + 0.28, top - 0.06))
    out["machine"] += blocks.box((s0 - 0.05, s1 + 0.05), (u0 - 0.05, u1 + 0.05), (top - 0.08, top))
    for axis, (a0, a1) in enumerate((n["s"], n["u"])):
        k = max(1, round((a1 - a0) / n["bay"]))
        step = (a1 - a0) / k
        for i in range(1, k):
            a = a0 + i * step
            along, (b0, b1) = (a - 0.03, a + 0.03), (n["u"], n["s"])[axis]
            for b in ((b0 - 0.03, b0 + 0.02), (b1 - 0.02, b1 + 0.03)):
                spans = (along, b) if axis == 0 else (b, along)
                out["machine"] += blocks.box(*spans, (deck + 0.34, top - 0.12))
        for i in range(0, k, 2):
            a = (a0 + i * step + 0.18, a0 + (i + 1) * step - 0.18)
            b0, b1 = (n["u"], n["s"])[axis]
            for b in ((b0 - 0.02, b0 + 0.03), (b1 - 0.03, b1 + 0.02)):
                spans = (a, b) if axis == 0 else (b, a)
                out["grille"] += blocks.box(*spans, (deck + 0.5, deck + 0.42 * n["high"]))


def _extras(n, deck, out):
    """What stands on an air handler: ribs across its lid, a smaller box against its west side and
    doors in that side, each a frame with a handle."""
    (s0, s1), (u0, u1), top = n["s"], n["u"], deck + n["high"]
    k = round((s1 - s0) / 0.93)
    for i in range(1, k):
        s = s0 + (s1 - s0) * i / k
        out["grille"] += blocks.box(
            (s - 0.025, s + 0.025), (u0 - 0.07, u1 + 0.07), (top - 0.1, top + 0.045)
        )
    for a0, a1, far, high in n.get("boxes", ()):
        out["machine"] += blocks.box((a0, a1), (u0 - far, u0 + 0.1), (deck + 0.05, deck + high))
    for a0, a1, high in n.get("doors", ()):
        z, z1, t = deck + 0.45, deck + high, 0.035
        for s, h in (
            ((a0, a0 + t), (z, z1)),
            ((a1 - t, a1), (z, z1)),
            ((a0 + t, a1 - t), (z1 - t, z1)),
        ):
            out["grille"] += blocks.box(s, (u0 - 0.05, u0 + 0.02), h)
        out["grille"] += blocks.box(
            (a1 - 0.2, a1 - 0.1), (u0 - 0.09, u0 + 0.02), (z + 0.75, z + 0.8)
        )


def _duct(n, deck, out):
    """A duct wrapped in silver foil on feet: rounded shoulders and a seam at every joint."""
    (s0, s1), (u0, u1), (z0, z1) = n["s"], n["u"], n["z"]
    along = 0 if s1 - s0 > u1 - u0 else 1
    (a0, a1), (b0, b1) = (n["s"], n["u"]) if along == 0 else (n["u"], n["s"])
    r = min(0.3 * (b1 - b0), 0.4 * (z1 - z0), 0.45)

    def ring(a, more=0.0):
        """The duct's section at a place along it, `more` wider."""
        lo, hi, low, top = b0 - more, b1 + more, deck + z0 - more, deck + z1 + more
        round_ = [(math.cos(t), math.sin(t)) for t in (math.radians(v) for v in (0, 30, 60, 90))]
        right = [(hi - r + r * x, top - r + r * y) for x, y in round_]
        left = [(lo + r - r * x, top - r + r * y) for x, y in reversed(round_)]
        pts = [(lo, low), (hi, low), *right, *left]
        return [(a, b, z) if along == 0 else (b, a, z) for b, z in pts]

    def put(*stops):
        rows = [ring(*v) for v in stops]
        out["zinc"].extend(tube(rows if along else rows[::-1]))

    put((a0,), (a1,))
    k = max(1, round((a1 - a0) / 1.5))
    for i in range(k + 1):
        a = a0 + 0.06 + (a1 - a0 - 0.12) * i / k
        put((a - 0.03, 0.02), (a + 0.03, 0.02))
        for c in (b0 + 0.15, b1 - 0.15):
            foot, post = (c - 0.03, c + 0.03), (a - 0.015, a + 0.015)
            spans = (post, foot) if along == 0 else (foot, post)
            out["machine"] += blocks.box(*spans, (deck - 0.03, deck + z0 + 0.01))


def _condenser(n, deck, out):
    """A small outdoor unit with a dark grille toward the front."""
    (s0, s1), u0, top = n["s"], n["u"][0], deck + n["high"]
    out["zinc"] += blocks.box(n["s"], n["u"], (deck - 0.02, top))
    out["grille"] += blocks.box(
        (s0 + 0.2, s1 - 0.05), (u0 - 0.03, u0 + 0.02), (deck + 0.1, top - 0.06)
    )


def parts(plan):
    out = {"machine": [], "zinc": [], "grille": []}
    for n in plan["units"]:
        _unit(n, plan["deck"], out)
        _extras(n, plan["deck"], out)
    for n in plan["ducts"]:
        _duct(n, plan["deck"], out)
    if "condenser" in plan:
        _condenser(plan["condenser"], plan["deck"], out)
    return [("_roof_machines_UNVERIFIED", list(out.items()), [])]
