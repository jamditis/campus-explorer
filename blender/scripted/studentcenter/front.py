"""What stands before the Student Center's south front: the ten steps, their railings, the golden
name, the banners at the pylons, the lamps, and the doors under the glazing. Pure; `parts` as in
panzercenter/front.py, the numbers are in front.json."""

import math

from facade import blocks
from facade.lines import Line
from facade.mass import Mass, extruded
from facade.words import word

from .letters import SHAPES
from .shapes import SOUTH, bars


def _steps(p):
    t = p["steps"]
    (u0, u1), (low, high), n = t["u"], t["z"], t["risers"]
    run, rise = (u1 - u0) / (n - 1), (high - low) / n
    ring = [(u0, low)]
    for k in range(n):
        u, h = u0 + k * run, low + (k + 1) * rise
        ring += [(u, h - t["nose"]), (u - 0.02, h - t["nose"]), (u - 0.02, h)]
        ring += [(u0 + (k + 1) * run, h)] if k + 1 < n else [(t["back"], h)]
    ring += [(t["back"], t["foot"]), (u0, t["foot"])]
    sides, ends = extruded(ring[::-1], t["s"])
    rods, g = [], p["rail"]
    for s in p["rails"]:
        a, b = (s, u0 - 0.3, low), (s, u0, low + 0.15)
        c, d = (s, u1, high), (s, u1 + 0.55, high)
        rods += bars([a, b, c, d], g["high"], g, posts=False)
    return [("stair", [*sides, *ends])], rods


def _name(p):
    n, line = p["name_band"], Line((0.0, 0.0), 0)
    out = [word(SHAPES, line, w["s"], n["z"], n["off"], w["text"], w["gap"]) for w in n["words"]]
    return [("gold", [f for faces in out for f in faces])]


def _banners(p):
    """A banner on each pylon's inner side, square to the wall, between two poles with a knob."""
    b, made, rods = p["banners"], {"banner": [], "banner_black": []}, []
    (z0, z1, z2), v = b["z"], (b["u"] - 0.008, b["u"] + 0.008)
    for s, way in zip(b["s"], (1, -1), strict=True):
        at = sorted(s + way * d for d in b["cloth"])
        made["banner"] += blocks.box(at, v, (z0, z1))
        made["banner_black"] += blocks.box(at, v, (z1, z2))
        for z in b["poles"]:
            end = s + way * b["pole"]
            rods.append(("white", 0.035, (s, b["u"], z), (end, b["u"], z)))
            rods.append(("gold", 0.05, (end, b["u"], z), (end + way * 0.09, b["u"], z)))
        for z in (z0, z2):
            rods.append(("iron", 0.018, (at[0] - 0.05, b["u"], z), (at[1] + 0.05, b["u"], z)))
        for d in b["cloth"]:
            x = s + way * (d + (0.06 if d < 1 else -0.06))
            for lo, hi in ((z2 - 0.02, b["poles"][1]), (b["poles"][0], z0 + 0.02)):
                rods.append(("white", 0.012, (x, b["u"], lo), (x, b["u"], hi)))
    return [*made.items()], rods


def _flood(at, way, n):
    """A flood light with a square body that leans over the court: (body, lens). `way` is the side
    to which it is turned, 1 for the east."""
    c, d = math.cos(math.radians(n["turn"])), math.sin(math.radians(n["turn"]))
    e, f = math.cos(math.radians(n["down"])), math.sin(math.radians(n["down"]))
    ahead, across = (way * d * e, -c * e, -f), (c, way * d, 0)
    up = (way * d * f, -c * f, e)

    def solid(w, h, near, far):
        """A box in the light's own axes; its rings run round it as seen from outside."""
        q = [
            tuple(
                o + x * a + y * b + z * g for o, a, b, g in zip(at, across, ahead, up, strict=True)
            )
            for y in (near, far)
            for x, z in ((-w, -h), (w, -h), (w, h), (-w, h))
        ]
        rings = (0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)
        return [[q[i] for i in reversed(r)] for r in rings]

    w, h, k = n["wide"] / 2, n["high"] / 2, n["deep"] / 2
    return solid(w, h, -k, k), solid(w - 0.05, h - 0.05, k - 0.02, k + 0.015)


def _lamps(p):
    """The small lamps under the band, and the floods on the two inner piers."""
    small, big, lens = p["soffit_lamps"], p["floods"], []
    body = []
    for s in small["s"]:
        body += blocks.box((s - 0.06, s + 0.06), small["u"], small["z"])
        lens += blocks.box((s - 0.045, s + 0.045), (small["u"][0] + 0.03, small["u"][1] - 0.03),
                           (small["z"][0] - 0.012, small["z"][0] + 0.02))  # fmt: skip
    rods = []
    for s, way in zip(big["s"], (1, -1), strict=True):
        made, pane = _flood((s, big["u"], big["z"]), way, big)
        body += made
        lens += pane
        rods.append(("frame", 0.05, (s, big["u"], big["foot"]), (s, big["u"], big["z"])))
    q = p["watch_lamp"]
    watch = blocks.box(q["s"], q["u"], q["z"])
    return [("bronze", body), ("white", watch), ("lamp_lens", lens)], rods


def _doors(p):
    """Two pairs of glass doors in the middle bays under the beam."""
    d, ms = p["doors"], p["middle"][0]
    m = Mass((ms - d["half"], ms + d["half"]), d["u"], d["z"])
    rods, z0, z1 = [], d["z"][0] + 0.02, d["z"][1] - 0.02
    for way in (-1, 1):
        for a, b in ((0.05, 1.12), (1.14, d["half"] - 0.05)):
            x0, x1 = sorted((ms + way * a, ms + way * b))
            for lo, hi in ((z0 + 0.2, z0 + 1.0), (z0 + 1.08, z1 - 0.12)):
                m.patch(SOUTH, (x0 + d["stile"], x1 - d["stile"]), (lo, hi), 0.03, "glass")
        for s in (ms + way * 1.03, ms + way * 1.23):
            u = d["u"][0] - 0.06
            rods.append(("silver", 0.012, (s, u, z0 + 0.9), (s, u, z0 + 1.25)))
            rods += [("silver", 0.01, (s, u, z0 + h), (s, u + 0.08, z0 + h)) for h in (0.92, 1.23)]
    return list(m.faces("bronze", "bronze").items()), rods


def parts(p):
    out = []
    for label, make in (("_steps", _steps), ("_banners", _banners), ("_lamps", _lamps)):
        faces, rods = make(p)
        out.append((label, faces, rods))
    out.append(("_name", _name(p), []))
    out.append(("_doors_UNVERIFIED", *_doors(p)))
    return out
