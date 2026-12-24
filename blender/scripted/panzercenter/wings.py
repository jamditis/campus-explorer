"""The two low wings beside the front pavilion, each with two slopes of dark red sheet metal round a
flat middle. Pure; `parts` as in front.py, the numbers are in wings.json."""

from facade import blocks
from facade.grilles import bars
from facade.masonry import block
from facade.mass import Mass

from .frontroof import sheets


def _roof(w, p, sign):
    """The hipped roof of a wing; `sign` is 1 where its end slope falls south, -1 north."""
    s, u, z, run = w["eave_s"], w["eave_u"], p["eave_z"], (p["top"] - p["eave_z"]) / p["slope"]
    near, top = w["walls_s"][1 if sign > 0 else 0], p["top"]
    west = w["walls_u"][1] - 0.1
    end = [(s, west, z), (s, u, z), (s + sign * run, u + run, top), (s + sign * run, west, top)]
    front = [(s, u, z), (near, u, z), (near, u + run, top), end[2]]
    tops = [end, front] if sign > 0 else [end[::-1], front[::-1]]
    flat = blocks.box(
        sorted((s + sign * (run - 0.1), near)),
        (u + run - 0.1, west - 0.03),
        (p["flat"] - 0.3, p["flat"]),
    )
    return [*sheets(tops, p["soffit"], p["seams"]), ("membrane", flat)]


def _walls(w, p, s):
    m = Mass(w["walls_s"], w["walls_u"], (w["foot"], p["soffit"] + 0.1))
    g, line, sill = p["window"]["g"], m.line("east"), p["sill"]
    n = p["window"]["bars"]
    posts = [s[0] + (s[1] - s[0]) * k / n for k in range(1, n)]
    m.window("east", s, p["window"]["z"], g, posts)
    a, e = m.a("east", *s), sill["wider"]
    ledge = block(line, (a[0] - e, a[1] + e), (-sill["out"], g["back"] + 0.02), sill["z"])
    r = p["grille"]
    lean = bars(line, a, p["window"]["z"], 0.03, r["pitch"], r["slope"], r["wide"], 1)
    return [*m.faces("stucco", "stucco").items(), ("stucco", ledge), ("iron", lean)]


def parts(p):
    out = []
    for name, sign in (("south", 1), ("north", -1)):
        w = p[name]
        out.append((f"_{name}_roof", _roof(w, p, sign), []))
        out.append((f"_{name}_walls_UNVERIFIED", _walls(w, p, p["window"][f"s_{name}"]), []))
    return out
