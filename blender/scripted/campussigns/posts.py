"""The signs on posts: the older board between two posts with a dark red band, the two blades with
the names of the streets, and the plate with the number of a lot on its lamp post."""

import math
from itertools import pairwise

from facade import lowroof

from .shapes import Stand


def board(stand, v):
    """A grey board between two posts: `words` begin at the left and stand in the lower half."""
    half, top, low, band = v["wide"] / 2, v["high"], v["clear"], v["band"]
    made = {"white": []}
    made["post"] = [f for x in (-half, half - 0.055) for f in
                    stand.box((x, x + 0.055), (-0.03, 0.03), (-0.2, top + 0.02))]  # fmt: skip
    inner = (-half + 0.055, half - 0.055)
    made["board"] = stand.box(inner, (-0.018, 0.018), (low, top - band))
    made["band"] = stand.box(inner, (-0.021, 0.021), (top - band, top))
    for s in (stand, stand.back())[: 2 if v.get("both") else 1]:
        z = top - band - v["first"]
        for text in v["words"]:
            room = inner[1] - inner[0] - 0.1
            made["white"] += s.words(text, inner[0] + 0.05, z, v["size"], 0.018, room)
            z -= 1.55 * v["size"]
    return made


BLADE, TALL, THICK = 0.66, 0.17, 0.006


def blades(stand, v):
    """A round post on a flared foot with two blades crossed on its head, each named on both sides;
    `v["blades"]` has them from below, (name, the way it is read)."""
    (s, u, z), made, low = stand.at, {"pole": [], "blade": [], "white": []}, v["head"]
    foot = [(0.11, -0.1), (0.11, 0.05), (0.06, 0.22), (0.045, 0.3), (0.04, low)]
    for (r0, z0), (r1, z1) in pairwise(foot):
        made["pole"] += _turned((s, u), (r0, z + z0), (r1, z + z1))
    for name, toward in v["blades"]:
        one = Stand((s, u, z + low), toward - 90)
        made["blade"] += one.box((-BLADE / 2, BLADE / 2), (-THICK, THICK), (0, TALL))
        for side in (one, one.back()):
            made["white"] += side.centred(name, 0, 0.038, 0.094, THICK, BLADE * 0.76)
        low += TALL
        made["pole"] += one.box((-0.03, 0.03), (-0.03, 0.03), (TALL, TALL + 0.025))
        low += 0.025
    one = Stand((s, u, z + v["head"]), v["blades"][0][1] - 90)
    for x in (-1, 1):  # the brackets
        stay = [one.p(x * 0.03, 0, -0.12), one.p(x * 0.16, 0, -0.005)]
        made["pole"] += lowroof.pipe(stay, 0.009, 6)[0]
    for a, b in pairwise(
        [(0.05, low), (0.03, low + 0.05), (0.045, low + 0.09), (0.004, low + 0.15)]
    ):
        made["pole"] += _turned((s, u), (a[0], z + a[1]), (b[0], z + b[1]))
    return made


def _turned(at, a, b, n=10):
    def ring(r, z):
        t = [2 * math.pi * k / n for k in range(n)]
        return [(at[0] + r * math.cos(x), at[1] + r * math.sin(x), z) for x in t]

    low, high = ring(*a), ring(*b)
    return [[low[k], low[(k + 1) % n], high[(k + 1) % n], high[k]] for k in range(n)]  # fmt: skip


def plate(stand, v):
    """The white plate of a lot on its lamp post: LOT and the number in red over an orange line."""
    half, high = 0.23, 0.6
    low = v["low"]
    made = {"plate": stand.box((-half, half), (0.0, 0.012), (low, low + high))}
    made["note"] = stand.centred("LOT", 0, low + 0.41, 0.11, 0.012, 0.3)
    made["note"] += stand.centred(v["number"], 0, low + 0.17, 0.17, 0.012, 0.3)
    made["orange"] = [stand.front((-half + 0.03, half - 0.03), (low + 0.05, low + 0.1), 0.014)]
    return made
