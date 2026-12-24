"""What stands on the flat roofs: rows of dark walkway pads, silver exhaust fans on white curbs, air
units with fans on top, long sheet-metal houses, ducts, white vent pipes and drains. Pure; a plan
entry has one hall's roof in that hall's frame, and heights are given over the roof."""

import math
from itertools import pairwise

from facade import blocks


def parts(plan):
    made = (
        ("pads", _pads),
        ("fans", _fans),
        ("units", _units),
        ("ducts", _ducts),
        ("vents", _vents),
    )
    return [("_" + name, make(plan), []) for name, make in made if plan.get(name)]


def _pads(plan):
    """Pads along lines between two points, a gap between each and the next. Under the roof a pad
    runs to a point: closed in half the triangles of a box."""
    n, z, faces = plan["pad"], plan["z"], []
    half, w = n["long"] / 2, n["wide"] / 2
    for p, q in plan["pads"]:
        long = math.dist(p, q)
        x, y = ((b - a) / long for a, b in zip(p, q, strict=True))
        count = max(1, round(long / n["step"]))
        for i in range(count):
            t = (i + 0.5) * long / count
            m = (p[0] + t * x, p[1] + t * y)
            top = [(m[0] + a * x - b * y, m[1] + a * y + b * x, z + n["thick"])
                   for a, b in ((-half, -w), (half, -w), (half, w), (-half, w))]  # fmt: skip
            faces += [top, *([q, p, (*m, z - n["root"])] for p, q in pairwise([*top, top[0]]))]
    return [("pad", faces)]


def closed(ring, z0, z1):
    skin = blocks.shell(ring, z0, z1)
    return [*skin["wall"], *skin["dark"]]


def _fans(plan):
    """Exhaust fans: a square curb, a dark neck and the silver drum over it."""
    n, z, made = plan["fan"], plan["z"], {"coping": [], "fan": [], "duct": []}
    for s, u in plan["fans"]:
        w = n["curb"] / 2
        made["coping"] += blocks.box((s - w, s + w), (u - w, u + w), (z - 0.02, z + n["foot"]))
        for what, sides in (("neck", 4), ("drum", 8)):
            skin, ends = blocks.turned((s, u), [(r, z + h) for r, h in n[what]], sides)
            made["fan" if what == "neck" else "duct"] += skin + ends
    return [*made.items()]


def _units(plan):
    """Closed boxes with fans on top; `seams` are the heights of the dark joints round a unit."""
    out = []
    for b in plan["units"]:
        (s0, s1), (u0, u1) = b["s"], b["u"]
        out.append((b["what"], blocks.box(b["s"], b["u"], b["z"])))
        for z in b.get("seams", ()):
            ring = [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]
            profile = [(-0.02, z), (0.02, z), (0.02, z + 0.035), (-0.02, z + 0.035)]
            out.append(("fan", blocks.loop(ring, profile)))
        for d in b.get("fans", ()):
            top = b["z"][1]
            rows = [(d["r"], top - 0.02), (d["r"], top + d.get("tall", 0.08))]
            skin, ends = blocks.turned(d["at"], rows, 12)
            out += [("round " + d.get("what", "fan"), skin), (d.get("what", "fan"), ends)]
    return out


def _ducts(plan):
    """Square ducts along bent lines, joined at the corners."""
    out = []
    for d in plan["ducts"]:
        w, (z0, z1) = d["wide"] / 2, d["z"]
        out += blocks.strip([tuple(p) for p in d["line"]], [(-w, z0), (w, z0), (w, z1), (-w, z1)])
    return [("duct", out)]


def _vents(plan):
    """White vent pipes, and the dark strainers of the drains."""
    n, z, out = plan["vent"], plan["z"], []
    for what, places in (("coping", plan["vents"]), ("fan", plan["drains"])):
        w, high = n[what]
        faces = [
            f for s, u in places
            for f in blocks.box((s - w, s + w), (u - w, u + w), (z - 0.02, z + high))
        ]  # fmt: skip
        out.append((what, faces))
    return out
