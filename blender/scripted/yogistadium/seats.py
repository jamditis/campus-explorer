"""Seats on the concrete steps of the bowl: single folding chairs, aluminium benches with painted
backs, and the guards in front of the tiers, behind them and beside the steps (black pickets; light
tubes on the outer stands).

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out. s runs along the rows, u back from the field; rows go up with u.
"""

import json
import math
from itertools import pairwise
from pathlib import Path

from facade import blocks, masonry

SIZES = json.loads((Path(__file__).parent / "seats.json").read_text())


def _wedge(s, ring, narrow=0.0):
    """A closed prism along s over a ring of (u, z) that is anticlockwise with u to the right; each
    end comes in by `narrow` for a metre of height."""
    low, (a0, a1) = min(z for _, z in ring), s
    a = [(a0 + narrow * (z - low), u, z) for u, z in ring]
    b = [(a1 - narrow * (z - low), u, z) for u, z in ring]
    n = len(ring)
    skin = [[a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]] for i in range(n)]
    return [*skin, a[::-1], b]


def chairs(row, n):
    """One row of chairs, folded up: the leaning back with the pan against it, in one piece, and a
    leg between two."""
    s0, s1, back, z = row
    count = max(1, round((s1 - s0) / n["pitch"]))
    pitch, shell, legs = (s1 - s0) / count, [], []
    side = [(back + u, z + h) for u, h in n["side"]]
    leg = [(back - 0.27, z - 0.01), (back - 0.13, z - 0.01), (back - 0.2, z + 0.5)]
    for i in range(count):
        mid = s0 + (i + 0.5) * pitch
        shell += _wedge((mid - n["wide"] / 2, mid + n["wide"] / 2), side, n["narrow"])
        if i % 2 == 0:
            at = mid + pitch / 2 if i + 1 < count else mid + n["wide"] / 2 - 0.05
            legs += _wedge((at - 0.02, at + 0.02), leg)
    return shell, legs


def bench(row, n):
    """An aluminium plank along a row and its painted back; the brackets that carry both show as
    light posts before the back."""
    s0, s1, back, z = row
    mid, top = back - 0.24, z + n["z"]
    plank = blocks.box((s0, s1), (mid - n["wide"] / 2, mid + n["wide"] / 2), (top - 0.05, top))
    count = max(1, round((s1 - s0) / n["legs"]))
    low, high = (z + h for h in n["back"])
    for i in range(count + 1):
        s = s0 + 0.15 + (s1 - s0 - 0.3) * i / count
        plank += blocks.box((s - 0.03, s + 0.03), (mid + 0.03, back - 0.07), (z - 0.01, low + 0.15))
    side = [(back - 0.085, low), (back - 0.055, low), (back - 0.015, high), (back - 0.045, high)]
    return plank, _wedge((s0, s1), side)


def guard(points, n):
    """A picket rail along a line of (s, u, z), light enough for hundreds of metres of it: the
    bars have three sides."""
    out = []
    for k, (p, q) in enumerate(pairwise(points)):
        long = math.dist(p[:2], q[:2])
        e, w = [(b - a) / long for a, b in zip(p, q, strict=True)], n["rail"] / 2

        def at(a, side=0.0, h=0.0, p=p, e=e):
            return p[0] + a * e[0] - side * e[1], p[1] + a * e[1] + side * e[0], p[2] + a * e[2] + h

        for h0, h1 in ((n["foot"], n["foot"] + 0.03), (n["top"] - n["rail"], n["top"])):
            ends = [[at(a, w * j, h) for j, h in ((-1, h0), (1, h0), (1, h1), (-1, h1))]
                    for a in (-0.02, long + 0.02)]  # fmt: skip
            a, b = ends
            out += [[a[(i + 1) % 4], a[i], b[i], b[(i + 1) % 4]][::-1] for i in range(4)]
            out += [a[::-1], b]
        posts, r = max(1, round(long / n["posts"])), n["post"] / 2
        for i in range(0 if k == 0 else 1, posts + 1):
            a = min(max(i * long / posts, r), long - r)
            ring = [at(a + x, y)[:2] for x, y in ((-r, -r), (r, -r), (r, r), (-r, r))]
            z = at(a)[2]
            out += masonry.prism(ring, z - 0.05, z + n["top"] - 0.01)
        r = n["bar"] / 2
        for i in range(posts):
            count = max(1, round(long / posts / n["step"]))
            for j in range(1, count):
                a = (i + j / count) * long / posts
                ring = [at(a + x, y)[:2] for x, y in ((-r, -r), (r, -r), (0, r))]
                z = at(a)[2]
                out += masonry.prism(ring, z + n["foot"] + 0.01, z + n["top"] - 0.01)
    return out


def tubes(points, n, colour):
    """A guard of tubes along a line of (s, u, z): posts, a top rail and one between."""
    rods = []
    for p, q in pairwise(points):
        long = math.dist(p[:2], q[:2])
        posts = max(1, round(long / n["posts"]))
        for i in range(posts + 1):
            s, u, z = [a + (b - a) * i / posts for a, b in zip(p, q, strict=True)]
            rods.append((colour, n["post"] / 2, (s, u, z - 0.05), (s, u, z + n["top"])))
        for h in (n["mid"], n["top"]):
            ends = [(s, u, z + h) for s, u, z in (p, q)]
            rods.append((colour, n["post"] / 2 - 0.004, *ends))
    return rods


def parts(p):
    shell, legs, planks, bars, rods = [], [], [], [], []
    backs = {"benches": shell, "benches_red": []}
    for row in p["chairs"] + p["companions"]:
        a, b = chairs(row, SIZES["chair"])
        shell += a
        legs += b
    for key, colour in backs.items():
        for row in p[key]:
            a, b = bench(row, SIZES["bench"])
            planks += a
            colour += b
    for key, top in (("guards", SIZES["guard"]["top"]), ("guards_low", SIZES["guard"]["low"])):
        for line in p[key]:
            bars += guard([tuple(q) for q in line], SIZES["guard"] | {"top": top})
    for key, colour in (("rails", "rail"), ("rails_back", "black")):
        for line in p[key]:
            rods += tubes([tuple(q) for q in line], SIZES["rail"], colour)
    gaps = []
    for key, s0, s1, u, z0, z1 in p["panels"]:
        plate = blocks.box((s0, s1), (u, u + 0.05), (z0, z1))
        if key == "gap":
            gaps += plate
        else:
            planks += plate
    made = [("chair", shell), ("black", legs + bars), ("plank", planks)]
    made += [("crimson", backs["benches_red"]), ("gap", gaps)]
    return [("", [(k, f) for k, f in made if f], rods)]
