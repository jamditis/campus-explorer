"""What stands before the east side of the Feliciano School of Business: an arcade on both sides of
the portal, the passage behind it, and the terrace on its south half with its wall, piers and
rails. Pure; the numbers are in eastfront.json."""

import math

from facade import blocks
from facade.lines import Line
from facade.patchwork import Piece, arc, around, box, skin

from . import chevrons


def parts(plan):
    out = []
    for h in plan["halves"]:
        label, mark = "_" + h["name"], h.get("mark", "")
        out.append((label, arcade(plan["arcade"], h), []))
        out.append((label + "_passage" + mark, [("wall", passage(h))], []))
        out.append((label + "_wainscot", wainscot(plan["wainscot"], h["wainscot"]), []))
        cross = [("wall", relief(plan["cross"], h["cross"]))]
        out.append((label + "_cross" + h.get("cross_mark", ""), cross, []))
    t = plan["terrace"]
    out.append(("_terrace", terrace(t), []))
    rails = [f for r in t["rails"] for f in chevrons.rail(Line(*r["line"]), r["posts"], *t["rail"])]
    return [*out, ("_terrace_rails", [("frame", rails)], [])]


def arcade(n, h):
    """The front wall with its arches, joints over the piers, stone feet and caps on all sides."""
    line, r, (z0, z1), cap = Line([n["face"], 0.0], 90), n["r"], n["z"], n["cap"]
    spring, low = n["crown"] - r, (cap[0][1] + cap[-1][1]) / 2
    (a0, a1), mids = h["ends"], sorted(h["mids"])
    feet = [a0, *(m + k * r for m in mids for k in (-1, 1)), a1]
    piers = list(zip(feet[::2], feet[1::2], strict=True))
    ring = [(a0, low)]
    for m in mids:
        ring += [(m - r, low), *arc((m, spring), r, 180, 0, 32), (m + r, low)]
    ring += [(a1, low), (a1, z1), (a0, z1)]
    wide, deep = n["joint"]
    joints = [box(a - wide / 2, a + wide / 2, *n["joint_z"]) for a in h["joints"]]
    pieces = [Piece(p, 0.0, "wall") for p in around(ring, joints)]
    pieces += [Piece(j, deep, "wall") for j in joints]
    pieces += [Piece(box(*p, z0, low), 0.0, "stone") for p in piers]
    s0, s1 = n["face"] - n["thick"], n["face"]
    caps = [
        f for a, b in piers for f in blocks.loop([(s0, a), (s1, a), (s1, b), (s0, b)], cap)
    ]  # fmt: skip
    return [*skin(line, pieces, n["thick"]).items(), ("cap", caps)]


def passage(h):
    """The ceiling between the arcade and the house, and the beam over the passage's open end."""
    return [f for at in (h["ceiling"], h["beam"]) for f in blocks.box(*at)]


def wainscot(n, path):
    """The stone foot of the house's wall inside the passage, and its cap."""
    stone = [(-0.04, n["foot"]), (n["out"], n["foot"]), (n["out"], n["top"]), (-0.04, n["top"])]
    return [("stone", blocks.strip(path, stone)), ("cap", blocks.strip(path, n["cap"]))]


def relief(n, at):
    """A ring with a cross in it, raised on the wall."""
    line, (a, z), (r0, r1), h = Line([at[0], 0.0], 90), at[1:], n["r"], n["bar"] / 2
    out, count = [], n["parts"]
    rows = []
    for r, d in ((r0, 0.02), (r1, 0.02), (r1, -n["out"]), (r0, -n["out"])):
        turn = [2 * math.pi * i / count for i in range(count)]
        rows.append([(*line.at(a + r * math.cos(t), d), z + r * math.sin(t)) for t in turn])
    for low, high in zip(rows, [*rows[1:], rows[0]], strict=True):
        out += [[low[i - 1], low[i], high[i], high[i - 1]] for i in range(count)]
    for x, y, d in ((r0 + 0.01, h, n["thin"]), (h, r0 + 0.01, n["thin"] - 0.004)):
        ring = [(a - x, z - y), (a + x, z - y), (a + x, z + y), (a - x, z + y)]
        front, back = ([(*line.at(b, e), v) for b, v in ring] for e in (-d, 0.02))
        rim = [[front[i], back[i], back[i - 3], front[i - 3]] for i in range(4)]
        out += [front, back[::-1], *rim]
    return out


def terrace(t):
    """The wall under the edge of the terrace, its coping, and the two piers at its ends."""
    foot, top, thick = t["foot"], t["top"], t["thick"]
    section = [(-thick, foot), (0.0, foot), (0.0, top), (-thick, top)]
    wall, caps = blocks.strip(t["path"], section), []
    for path in t["copings"]:
        caps += blocks.strip(path, t["coping"])
    for p in t["piers"]:
        (s, u), h, (z0, z1) = p["at"], p["half"], p["z"]
        wall += blocks.box((s - h, s + h), (u - h, u + h), (z0, z1 - 0.1))
        corner = [(s - h, u - h), (s + h, u - h), (s + h, u + h), (s - h, u + h)]
        cap = [(o, z1 + z) for o, z in t["pier_cap"]]
        n = len(cap)
        rows = [blocks.drawn_in(corner, [-o] * 4) for o, _ in cap]
        rings = [[(*q, z) for q in row] for row, (_, z) in zip(rows, cap, strict=True)]
        caps += [rings[0][::-1], rings[-1]]
        for i in range(n - 1):
            a, b = rings[i], rings[i + 1]
            caps += [[a[k - 1], a[k], b[k], b[k - 1]] for k in range(4)]
    return [("wall", wall), ("cap", caps)]
