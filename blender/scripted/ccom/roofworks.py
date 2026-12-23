"""The machines on the flat roof behind the tiles: big air handlers of grey panels and the silver
ducts that lead to and from them. Pure."""

from facade import blocks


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


def _duct(n, deck, out):
    """A duct on feet with a flange at every joint."""
    (s0, s1), (u0, u1), (z0, z1) = n["s"], n["u"], n["z"]
    out["zinc"] += blocks.box(n["s"], n["u"], (deck + z0, deck + z1))
    along = 0 if s1 - s0 > u1 - u0 else 1
    a0, a1 = (n["s"], n["u"])[along]
    k = max(1, round((a1 - a0) / 1.5))
    for i in range(k + 1):
        a = a0 + 0.06 + (a1 - a0 - 0.12) * i / k
        rib, b = (a - 0.03, a + 0.03), (n["u"], n["s"])[along]
        ring = (b[0] - 0.035, b[1] + 0.035)
        spans = (rib, ring) if along == 0 else (ring, rib)
        out["zinc"] += blocks.box(*spans, (deck + z0 - 0.035, deck + z1 + 0.035))
        for c in (b[0] + 0.15, b[1] - 0.15):
            foot, post = (c - 0.03, c + 0.03), (a - 0.015, a + 0.015)
            spans = (post, foot) if along == 0 else (foot, post)
            out["machine"] += blocks.box(*spans, (deck - 0.03, deck + z0 + 0.01))


def parts(plan):
    out = {"machine": [], "zinc": [], "grille": []}
    for n in plan["units"]:
        _unit(n, plan["deck"], out)
    for n in plan["ducts"]:
        _duct(n, plan["deck"], out)
    return [("_roof_machines_UNVERIFIED", list(out.items()), [])]
