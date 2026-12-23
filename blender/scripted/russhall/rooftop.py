"""What stands on Russ Hall's slopes besides the dormers: skylights, hatches, two louvred vent
shafts beside the belfries, small vent pipes and the mast. Pure; the numbers are in roof.json."""

from facade import blocks

from .slopes import slab


def height(r, s, u):
    """The highest of the roof's planes over a place."""
    w, c, best = r["wings"], r["centre"], 0.0
    for name in ("west", "east"):
        (s0, s1), (u0, u1) = w[name]["s"], w[name]["u"]
        if s0 < s < s1 and u0 < u < u1:
            best = max(best, w["at"] + w["slope"] * min(s - s0, s1 - s, u - u0, u1 - u))
    if w["ridge_s"][0] < s < w["ridge_s"][1]:
        best = max(best, c["at"] + c["slope"] * min(u - c["u"][0], c["u"][1] - u))
    return best


def _lying(r, s, u, over):
    """A box that lies on a slope, its top `over` the tiles."""
    ring = [(s[0], u[0]), (s[1], u[0]), (s[1], u[1]), (s[0], u[1])]
    top = [(*p, height(r, *p) + over) for p in ring]
    under, edges = slab([top], over + 0.08)
    return top, [*under, *edges]


def skylights(r):
    """Flat windows in the slopes, each a pale frame round its pane."""
    k, frame, glass = r["skylights"], [], []
    flat = k["down_slope"] / (1 + r["wings"]["slope"] ** 2) ** 0.5 / 2
    half = k["wide"] / 2
    for s, u in [*k["west_slopes"], *k["east_slopes"]]:
        top, rest = _lying(r, (s - flat, s + flat), (u - half, u + half), 0.09)
        frame += [top, *rest]
        e = 0.07
        top, rest = _lying(r, (s - flat + e, s + flat - e), (u - half + e, u + half - e), 0.106)
        glass, frame = [*glass, top], frame + rest
    return [("flashing", frame), ("unit", glass)]


def shafts(r):
    """The two dark vent shafts: a case, slats round its upper part and a lid."""
    c, out = r["chimneys"], []
    (low, high), top = c["louvres"], c["top"]
    for name in ("west", "east"):
        s, u = c[name]["s"], c[name]["u"]
        ring = [(s[0], u[0]), (s[1], u[0]), (s[1], u[1]), (s[0], u[1])]
        z0 = min(height(r, *p) for p in ring) - 0.2
        core = blocks.drawn_in(ring, [0.05] * 4)
        out += blocks.box((s[0], s[1]), (u[0], u[1]), (z0, low))
        out += blocks.box((core[0][0], core[1][0]), (core[0][1], core[2][1]), (low - 0.05, high))
        n = c["slats"]
        for k in range(n):
            z = low + (k + 0.55) * (high - low) / n
            out += blocks.loop(
                core, [(-0.02, z), (0.045, z - 0.05), (0.045, z - 0.035), (-0.02, z + 0.015)]
            )
        out += blocks.box(
            (s[0] - 0.015, s[1] + 0.015), (u[0] - 0.015, u[1] + 0.015), (high - 0.03, top)
        )
    return [("black", out)]


def made(r):
    h = r["hatches"]
    top, rest = _lying(r, h["flat"]["s"], h["flat"]["u"], h["flat"]["over"])
    b = h["box"]
    low = min(height(r, s, u) for s in b["s"] for u in b["u"]) - 0.15
    plate, w = [top, *rest], [*blocks.box(b["s"], b["u"], (low, b["top"]))]
    skin, lids, foot = [], [], []
    for s, u in r["vents"]:
        z = height(r, s, u)
        a, b = blocks.turned((s, u), [(0.05, z - 0.08), (0.05, z + 0.3)], 8)
        skin, lids = skin + a, lids + b
        a, b = blocks.turned((s, u), [(0.09, z - 0.1), (0.06, z + 0.09)], 6)
        foot += a + b
    return [
        *skylights(r), *shafts(r), ("black", plate), ("roofing", w), ("spout_dark", foot),
        ("round spout_dark", skin), ("spout_dark", lids),
    ]  # fmt: skip


def rods(r):
    m = r["mast"]
    s, u = m["at"]
    return [("unit", m["radius"], (s, u, height(r, s, u) - 0.2), (s, u, m["top"]))]
