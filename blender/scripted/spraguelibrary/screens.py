"""The screens of the north block: sheets of wavy strands that touch and part, hung between the thin
posts of north.py before the upper half of every slot. A strand is a strip that shows the same from
both sides, for there are more than a thousand of them. Pure.
"""

import json
from pathlib import Path

from .north import fronts, slots


def north_plan():
    text = (Path(__file__).parent / "north.json").read_text(encoding="utf-8")
    return json.loads(text)["buildings"][0]


def sheet(line, a, z, d, plan):
    """One screen between two places on a wall and two levels."""
    row, thick = plan["row"], plan["strand"]
    n = round((a[1] - a[0]) / (plan["pitch"] / 2))
    m = round((z[1] - z[0]) / row)
    step, row = (a[1] - a[0]) / n, (z[1] - z[0]) / m
    wave = (row - thick) / 2 - 0.0005
    out = []
    for j in range(m):
        mid = z[0] + (j + 0.5) * row
        spots = []
        for i in range(n + 1):
            spots.append((line.at(a[0] + i * step, d), mid + (wave if (i + j) % 2 else -wave)))
        for (p, h), (q, k) in zip(spots, spots[1:], strict=False):
            half = thick / 2
            ring = [(*p, h - half), (*q, k - half), (*q, k + half), (*p, h + half)]
            out += [ring, ring[::-1]]
    return out


def places(plan):
    """[(wall, (from, to), (low, high))] of every screen."""
    north = north_plan()
    e, short, out = north["slot"]["post"] / 2, north["short_screen"], []
    for way, (a, b), *_ in slots(north):
        ends = (a + e, b - e)
        top = plan["upper"][1]
        if way == short["way"] and short["between"][0] < a and b < short["between"][1]:
            top = short["top"]
        out.append((way, ends, (plan["upper"][0], top)))
        if way != "east":
            out.append((way, ends, tuple(plan["lower"])))
    return out


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    walls, made = fronts(north_plan()), {}
    for way, ends, z in places(plan):
        side = walls[way].side
        made.setdefault(way, []).extend(sheet(side.line, side.a(ends), z, -plan["out"], plan))
    return [(f"_{way}", [("screen", faces)], []) for way, faces in made.items()]
