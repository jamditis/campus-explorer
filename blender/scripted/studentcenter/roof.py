"""What stands on the Student Center's roofs: the shaft, the housings, two low skylights, the grey
border of the raised square with its pipe rail. Pure; `parts` as in panzercenter/front.py, the
numbers are in roof.json."""

import math

from facade import blocks
from facade.mass import Mass


def _skylight(s, u, z, n):
    """A low kerb with dark glass and bars across it."""
    m = Mass(s, u, (z, z + n["high"]))
    out = [("white", m.faces("white", "white")["white"])]
    e, top = n["edge"], z + n["high"]
    a, b, count = s[0] + e, s[1] - e, n["panes"]
    for i in range(count):
        x0, x1 = (a + (b - a) * (i + j) / count for j in (0, 1))
        pane = blocks.box((x0 + 0.05, x1 - 0.05), (u[0] + e, u[1] - e), (top - 0.05, top + 0.04))
        out.append(("frame", pane))
    return out


def _rail(line, z, g):
    rods = []
    for a, b in zip(line, line[1:], strict=False):
        rods += [("white", 0.022, (*a, z + h), (*b, z + h)) for h in g["rails"]]
        n = max(1, round(max(abs(a[0] - b[0]), abs(a[1] - b[1])) / g["pitch"]))
        for i in range(n + 1):
            for w in (-g["pair"] / 2, g["pair"] / 2):  # two posts stand close together
                t = min(max(i / n + w / (n * g["pitch"]), 0), 1)
                q = [x + (y - x) * t for x, y in zip(a, b, strict=True)]
                rods.append(("white", 0.018, (*q, z - 0.02), (*q, z + g["rails"][-1] + 0.01)))
    return rods


def _dish(d):
    """A round aerial that looks to the south-west and up, as a flat cone on a foot."""
    (s, u, z), r, n = d["at"], d["radius"], 16
    side, up = (0.8, -0.6, 0), (0.36, 0.48, 0.8)
    face = [
        tuple(
            c + r * (math.cos(t) * a + math.sin(t) * b)
            for c, a, b in zip((s, u, z), side, up, strict=True)
        )
        for t in (2 * math.pi * i / n for i in range(n))
    ]
    back = (s + 0.48 * d["deep"], u + 0.64 * d["deep"], z - 0.6 * d["deep"])
    cone = [[face[i], face[i - 1], back] for i in range(n)]
    return [face, *cone, *blocks.box((s + 0.02, s + 0.1), (u + 0.02, u + 0.1), (d["foot"], z))]


def parts(p):
    made = [("white" if b["white"] else "bronze", blocks.box(b["s"], b["u"], b["z"]))
            for b in p["boxes"]]  # fmt: skip
    for n in p["skylights"]["at"]:
        made += _skylight(n["s"], n["u"], n["z"], p["skylights"])
    b = p["border"]
    made.append(("dark_roof", [f for s, u in b["strips"] for f in blocks.box(s, u, b["z"])]))
    m = p["mast"]
    rods = [("iron", r, (*m["at"], z0), (*m["at"], z1)) for r, z0, z1 in m["rods"]]
    rods += [("iron", 0.012, (m["at"][0] - w, m["at"][1], z), (m["at"][0] + w, m["at"][1], z))
             for w, z in m["arms"]]  # fmt: skip
    w = p["whip"]
    rods.append(("white", 0.018, w["foot"], w["top"]))
    made.append(("silver", _dish(p["dish"])))
    return [("", made, rods + _rail(p["guard"]["line"], p["guard"]["z"], p["guard"]))]
