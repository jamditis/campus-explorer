"""What stands round the Energy Plant: two rows of cooling towers on concrete piers, the steel
platforms and pipes beside them, the yellow generator with its steps, and the fence, gate,
transformer and sign toward the road.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out.
"""

import math
from collections import defaultdict
from itertools import pairwise

from facade import blocks, moreletters, pickets, plates
from facade.lines import Line
from facade.mass import upright
from facade.steelwork import frame, guard, ladder, solid, stairs

from .fittings import drum, pipe

LEVELS = (0.55, 1.07)  # m: the bars of a rail over its floor


def rotor(out, rods, t, s, z):
    """One fan of the cooling towers in its ring, with the wires over it."""
    f, u = t["fan"], t["fan"]["u"]
    r, top = f["radius"], z + f["ring"]
    skin, ends = blocks.turned(
        (s, u), [(r + 0.07, z - 0.03), (r + 0.07, top), (r, top), (r, z + 0.02)], 32
    )
    out["round towerdeck"] += skin
    out["dark"] += [ring for ring in ends if ring[0][2] > z]
    out["towerdeck"] += [ring for ring in ends if ring[0][2] < z]
    drum(out, "blade", (s, u), [(f["hub"], z - 0.02), (f["hub"], z + 0.27), (0.3, z + 0.32)], 14)
    for k in range(f["blades"]):
        way = 2 * math.pi * (k + 0.3) / f["blades"]
        c, d = math.cos(way), math.sin(way)
        ring = [(0.3, -0.12), (r - 0.12, -0.27), (r - 0.12, 0.27), (0.3, 0.12)]
        low, high = [], []
        for a, b in ring:
            at = (s + a * c - b * d, u + a * d + b * c)
            low.append((*at, z + 0.13 + 0.3 * b))
            high.append((*at, z + 0.16 + 0.3 * b))
        out["blade"] += [low[::-1], high]
        out["blade"] += [[low[i], low[(i + 1) % 4], high[(i + 1) % 4], high[i]] for i in range(4)]
    for k in range(16):
        way = 2 * math.pi * k / 16
        c, d = math.cos(way), math.sin(way)
        rods.append(
            (
                "rail",
                0.008,
                (s + 0.3 * c, u + 0.3 * d, top + 0.1),
                (s + (r + 0.03) * c, u + (r + 0.03) * d, top),
            )
        )


def lattice(out, s, t, side):
    """The long side of a tower: black louvres between pale uprights."""
    (u0, u1), (z0, z1) = t["u"], t["z"]
    u, k = (u0, -1) if side == "south" else (u1, 1)
    n = round((s[1] - s[0]) / 2.17)
    for i in range(n + 1):
        a = s[0] + 0.075 + (s[1] - s[0] - 0.15) * i / n
        out["tower"] += blocks.box(
            (a - 0.05, a + 0.05), sorted((u - 0.1 * k, u + 0.03 * k)), (z0, z1 - 0.2)
        )
    rows = 17
    for i in range(1, rows):
        z = z0 + (z1 - z0 - 0.2) * i / rows
        out["black"] += blocks.box(
            (s[0] + 0.04, s[1] - 0.04), sorted((u - 0.13 * k, u - 0.02 * k)), (z - 0.09, z + 0.09)
        )
    out["tower"] += blocks.box(
        (s[0] + 0.045, s[1] - 0.045), sorted((u - 0.2 * k, u + 0.045 * k)), (z1 - 0.22, z1 - 0.03)
    )


def tower(out, rods, t, q):
    """One row of cooling towers: casing, panels of the two ends, fan deck, rails."""
    s, (u0, u1), (z0, z1) = q["s"], t["u"], t["z"]
    out["dark"] += blocks.box((s[0] + 0.06, s[1] - 0.06), (u0 + 0.07, u1 - 0.07), (z0, z1 - 0.1))
    out["towerdeck"] += blocks.box(
        (s[0] - 0.03, s[1] + 0.03), (u0 - 0.03, u1 + 0.03), (z1 - 0.12, z1)
    )
    out["concrete"] += blocks.box(
        (s[0] - 0.05, s[1] + 0.05), (u0 + 0.02, u1 - 0.02), (t["base"], z0 + 0.02)
    )
    for side in ("south", "north"):
        lattice(out, s, t, side)
    b0, b1 = t["band"]
    levels = [z0 + 0.02, *t["seams"][:3], b0, b1, *t["seams"][3:], z1 - 0.12]
    for edge, k in ((s[0], -1), (s[1], 1)):
        for i, (a, b) in enumerate(zip(levels, levels[1:], strict=False)):
            if i == 4:  # the steel band between the two storeys of panels
                out["steel"] += blocks.box(
                    sorted((edge - 0.14 * k, edge + 0.035 * k)), (u0 - 0.01, u1 + 0.01), (a, b)
                )
                continue
            out["tower"] += blocks.box(
                sorted((edge - 0.1 * k, edge)), (u0 + 0.005, u1 - 0.005), (a + 0.006, b - 0.006)
            )
        h, n = t["hatch"], t["label"]
        out["tower"] += blocks.box(sorted((edge - 0.05 * k, edge + 0.025 * k)), h["u"], h["z"])
        out["sign"] += blocks.box(
            sorted((edge - 0.05 * k, edge + 0.02 * k)),
            (n["u"] - 0.36, n["u"] + 0.36),
            (n["z"] - 0.16, n["z"] + 0.3),
        )
    for i, c in enumerate(q["fans"]):
        rotor(out, rods, t, c, z1)
        k = 1 if i == len(q["fans"]) - 1 else -1  # the last fan's pipes lie on its outer side
        for side in (-1, 1):
            m = t["fan"]["u"] - 0.1
            a, b = (c + 2.05 * k, m + side * 1.68), (c - 0.05 * k, m + side * 2.5)
            pipe(
                out,
                {
                    "key": "white",
                    "radius": 0.09,
                    "bend": 0.16,
                    "points": [[*a, z1 - 0.02], [*a, z1 + 0.5], [*b, z1 + 0.5], [*b, z1 - 0.02]],
                },
                8,
            )
    e = 0.06
    rods += guard(
        [
            (s[0] + e, u0 + e, z1),
            (s[1] - e, u0 + e, z1),
            (s[1] - e, u1 - e, z1),
            (s[0] + e, u1 - e, z1),
            (s[0] + e, u0 + e, z1),
        ],
        LEVELS,
        1.45,
    )


def platform(out, rods, p, f):
    """A grating on steel beams with a rail all round and round concrete piers under it."""
    (s0, s1), (u0, u1), z = f["s"], f["u"], f["z"]
    out["grate"] += blocks.box(f["s"], f["u"], (z - 0.045, z))
    out["steel"] += frame(f["s"], f["u"], (z - 0.3, z - 0.047), 0.12)
    n = round((u1 - u0) / 1.7)
    for i in range(1, n):
        u = u0 + (u1 - u0) * i / n
        out["steel"] += blocks.box((s0 + 0.1, s1 - 0.1), (u - 0.05, u + 0.05), (z - 0.25, z - 0.03))
    e = 0.05
    rods += guard(
        [
            (s0 + e, u0 + e, z),
            (s1 - e, u0 + e, z),
            (s1 - e, u1 - e, z),
            (s0 + e, u1 - e, z),
            (s0 + e, u0 + e, z),
        ],
        (0.12, *LEVELS),
        1.5,
    )


def piers(out, p, at, radius, top):
    """Round concrete piers with a slightly wider pale head."""
    foot = p["ground"] - 0.4
    for q in at:
        drum(
            out,
            "concrete",
            q,
            [
                (radius, foot),
                (radius, top - 0.25),
                (radius + 0.05, top - 0.22),
                (radius + 0.05, top),
            ],
            16,
        )


def generator(out, rods, p):
    """The yellow generator on its black tank, with the landing and the steps on its east side."""
    g = p["generator"]
    (s0, s1), (u0, u1), (z0, zb, z1) = g["s"], g["u"], g["z"]
    out["black"] += blocks.box(
        (s0 + 0.03, s1 - 0.03), (u0 + 0.03, u1 - 0.03), (z0 - 0.4, zb + 0.02)
    )
    cuts = [u0, *(u0 + (g["grilles"][0] - 0.1 - u0) * i / 5 for i in range(1, 6)), u1]
    out["caution"] += blocks.box((s0, s1), (u0, u1), (zb, z1 - 0.06))
    for a, b in zip(cuts[:-1], cuts[1:], strict=True):
        out["caution"] += blocks.box(
            (s0 - 0.03, s1 + 0.03),
            (a + (a > u0) * 0.006 - 0.03 * (a == u0), b - (b < u1) * 0.006 + 0.03 * (b == u1)),
            (z1 - 0.08, z1),
        )
    wide = (s1 - s0 - 0.2) / 3
    for i in range(3):
        a = s0 + 0.1 + i * wide
        out["rust"] += blocks.box(
            (a + 0.05, a + wide - 0.05), g["grilles"], (z1 - 0.05, z1 + 0.016)
        )
    drum(out, "black", (s1 - 0.55, g["grilles"][0] + 0.5), [(0.17, z1), (0.17, z1 + 0.1)], 12)
    for edge, k in ((s0, -1), (s1, 1)):
        x = sorted((edge - 0.03 * k, edge + 0.018 * k))
        for a in (0.45, 1.75, 3.05, 4.3):  # doors, each with a louvre and a handle
            out["caution"] += blocks.box(x, (u0 + a, u0 + a + 1.18), (zb + 0.12, z1 - 0.18))
            y = sorted((edge - 0.03 * k, edge + 0.036 * k))
            out["black"] += blocks.box(y, (u0 + a + 0.2, u0 + a + 0.98), (zb + 0.25, zb + 0.55))
            out["black"] += blocks.box(y, (u0 + a + 1.02, u0 + a + 1.09), (zb + 1.1, zb + 1.35))
    mid = (s0 + s1) / 2
    out["black"] += blocks.box((s0 + 0.3, s1 - 0.3), (u1 - 0.03, u1 + 0.02), (zb + 0.4, z1 - 0.4))
    out["dark"] += blocks.box((s0 + 0.2, s1 - 0.2), (u0 - 0.02, u0 + 0.03), (zb + 0.1, z1 - 0.75))
    c = p["cabinet"]  # a long box on two legs before the south end
    out["steel"] += blocks.box(c["s"], c["u"], c["z"])
    for s in (c["s"][0] + 0.2, c["s"][1] - 0.2):
        v = sum(c["u"]) / 2
        out["steel"] += blocks.box(
            (s - 0.04, s + 0.04), (v - 0.04, v + 0.04), (z0 - 0.3, c["z"][0] + 0.02)
        )
    out["sign"] += blocks.box(
        (mid - 0.75, mid + 0.35), (u0 - 0.02, u0 + 0.03), (z1 - 0.62, z1 - 0.3)
    )
    f, q = g["landing"], g["stair"]
    (a0, a1), (b0, b1), z = f["s"], f["u"], f["z"]
    out["grate"] += blocks.box(f["s"], f["u"], (z - 0.05, z))
    out["steel"] += frame(f["s"], f["u"], (z - 0.2, z - 0.052), 0.06)
    for s in (a0 + 0.05, a1 - 0.05):
        for u in (b0 + 0.05, b1 - 0.05):
            out["steel"] += blocks.box(
                (s - 0.035, s + 0.035), (u - 0.035, u + 0.035), (z0 - 0.3, z - 0.1)
            )
    mid = (a0 + a1) / 2
    out["grate"] += stairs((mid, q["u"], q["z"]), (mid, b1 + 0.02, z), a1 - a0 - 0.12, 8, deep=0.2)
    rods += guard(
        [
            (a0 + 0.03, b0 + 0.04, z),
            (a1 - 0.03, b0 + 0.04, z),
            (a1 - 0.03, b1, z),
            (a1 - 0.03, q["u"], q["z"]),
        ],
        LEVELS,
        1.4,
    )


def rail(out, a, b, z, n):
    """A stretch of picket fence with a stout post at each end."""
    out["black"] += pickets.rail([(*a, z), (*b, z)], n)
    for s, u in (a, b):
        out["black"] += blocks.box(
            (s - 0.075, s + 0.075), (u - 0.075, u + 0.075), (z - 0.45, z + n["top"] + 0.05)
        )


def gates(out, p):
    """The black fence on its low wall beside the annex and the two gate leaves, wide open."""
    n, w = dict(p["fence"]), p["wall"]
    ring = plates.bar(
        ((*w["from"], w["z"][1]), (*w["to"], w["z"][1])), w["thick"], w["z"][1] - w["z"][0]
    )
    out["concrete"] += ring
    low = {**n, "top": w["fence"]}
    (s0, u0), (s1, u1) = w["from"], w["to"]
    ends = [(s0 + (s1 - s0) * k, u0 + (u1 - u0) * k) for k in (0.015, 0.985)]
    rail(out, *ends, w["z"][1], low)
    for g in p["gates"]:
        rail(out, g["from"], g["to"], g["z"], n)
    plate(out, p["gates"][1], p["plate"])
    s, u = w["back"]
    out["concrete"] += plates.bar(
        ((s0 + 0.05, u0 + 0.05, w["z"][1] - 0.02), (s, u, w["z"][1] - 0.02)),
        w["thick"],
        w["z"][1] - w["z"][0] - 0.04,
    )


def screen(out, points, z, posts, foot):
    """Wire mesh with upright black slats that let nothing be seen, between round posts."""
    (z0, z1), first = z, True
    for p, q in pairwise(points):
        long = math.dist(p, q)
        x, y = (q[0] - p[0]) / long, (q[1] - p[1]) / long
        out["black"] += plates.bar(((*p, z1 - 0.03), (*q, z1 - 0.03)), 0.01, z1 - z0 - 0.03)
        n = round(long / 0.13)
        for i in range(n):  # every second slat stands before the mesh, on both sides
            a = (i + 0.5) * long / n
            ends = [(p[0] + x * b, p[1] + y * b, z1 - 0.05) for b in (a - 0.036, a + 0.036)]
            out["black"] += plates.bar(ends, 0.05, z1 - z0 - 0.09)
        n = max(1, round(long / posts))
        for i in range(0 if first else 1, n + 1):
            at = (p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n)
            drum(out, "black", at, [(0.04, foot), (0.04, z1 + 0.04), (0.02, z1 + 0.07)], 8)
        pipe(out, {"key": "black", "radius": 0.024, "points": [[*p, z1], [*q, z1]]}, 6)
        first = False


def tall_fence(out, p):
    """The high black fence between the drive and the generator, with its gate leaf, which stands
    open against the plant's corner on a stout post."""
    f = p["tall_fence"]
    for part in (f["leaf"], f["line"]):
        screen(out, part["points"], part["z"], f["posts"], f["foot"])
    q = f["post"]
    r, top = q["radius"], q["top"]
    drum(out, "black", q["at"], [(r, f["foot"]), (r, top - 0.05), (r - 0.05, top)], 14)


def bins(out, p):
    """A concrete case with two yellow round lids behind the fence."""
    b = p["bins"]
    out["concrete"] += solid(b["ring"], p["ground"], b["z"])
    for at in b["caps"]:
        z = b["z"]
        drum(out, "yellow", at, [(0.26, z - 0.03), (0.26, z + 0.1), (0.1, z + 0.17)], 16)


def hundred(key, slab, tall):
    """The number 100 between two levels, in strokes that `slab(key, x, z)` cuts out."""
    z, k = tall[0], (tall[1] - tall[0]) / 0.2
    slab(key, (-0.145 * k, -0.115 * k), tall)
    for x in (-0.065 * k, 0.06 * k):  # the two noughts, as rings of four strokes
        for a in (0, 0.075 * k):
            slab(key, (x + a, x + a + 0.025 * k), tall)
        for a in (0, 0.175 * k):
            slab(key, (x + 0.025 * k, x + 0.075 * k), (z + a, z + a + 0.025 * k))


def slabs(out, wall, d, a=0.0, z=0.0):
    """What cuts an upright box out on the wall `wall`, `x` and `y` from the point (a, z)."""

    def slab(key, x, y, d=d):
        (x0, x1), (y0, y1) = x, y
        ring = [(a + x0, z + y0), (a + x1, z + y0), (a + x1, z + y1), (a + x0, z + y1)]
        out[key] += upright(wall, ring, d)

    return slab


def plate(out, gate, q):
    """The white plate on a gate leaf with the plant's number, 100, in black."""
    (s0, u0), (s1, u1), t = gate["from"], gate["to"], q["at"]
    long = math.dist((s0, u0), (s1, u1))
    wall = Line((s0, u0), math.degrees(math.atan2(u1 - u0, s1 - s0)) + 180)
    slab, (w, h) = slabs(out, wall, (-0.106, -0.08), -t * long, q["z"]), q["size"]
    slab("sign", (-w / 2, w / 2), (-h / 2, h / 2), (-0.09, -0.03))
    hundred("black", slab, (-0.1, 0.1))


def hydrant(out, h):
    (s, u), z = h["at"], h["z"]
    drum(
        out,
        "black",
        (s, u),
        [(0.15, z - 0.4), (0.15, z + 0.05), (0.1, z + 0.06), (0.1, z + 0.5)],
        14,
    )
    drum(
        out,
        "white",
        (s, u),
        [(0.14, z + 0.48), (0.14, z + 0.53), (0.12, z + 0.64), (0.04, z + 0.72)],
        14,
    )
    for k in (-1, 1):
        pipe(
            out,
            {
                "key": "black",
                "radius": 0.05,
                "points": [[s, u, z + 0.42], [s + 0.19 * k, u, z + 0.42]],
            },
            10,
        )


def sign(out, g):
    """The blue-grey board on two legs in the lawn that names the plant toward the road's bend."""
    s, (u0, u1), (z0, z1) = g["s"], g["u"], g["z"]
    out["board"] += blocks.box((s - 0.04, s + 0.04), (u0 + 0.02, u1 - 0.02), (z0, z1))
    for u in (u0, u1):
        out["board"] += blocks.box(
            (s - 0.06, s + 0.06), (u - 0.05, u + 0.05), (g["foot"], z1 + 0.03)
        )
    wall, a, b, tall = Line((s + 0.04, 0), 90), u0 + 0.05, u1 - 0.05, z1 - z0
    slabs(out, wall, (-0.017, 0.02))("red", (a, b), (z1 - g["band"] * tall, z1 - 0.02))
    for w in g["words"]:
        x = [a + (b - a) * k for k in w["a"]]
        z = [z0 + tall * k for k in w["z"]]
        proud = 0.033 if w["z"][0] > 1 - g["band"] else 0.017
        out["sign"] += moreletters.word(wall, w["text"], x, z, (-0.01, proud))
    n = g["number"]
    middle, z = a + (b - a) * n["at"], [z0 + tall * k for k in n["z"]]
    hundred("sign", slabs(out, wall, (-0.017, 0.01), middle), z)


def parts(p):
    out, under, rods, t = defaultdict(list), defaultdict(list), [], p["towers"]
    for q in t["sets"]:
        tower(out, rods, t, q)
    (a, b), (u0, u1), top = (t["sets"][0]["s"][1], t["sets"][1]["s"][0]), t["u"], t["z"][1]
    out["grate"] += blocks.box((a - 0.02, b + 0.02), (u0 + 0.9, u0 + 1.9), (top - 0.14, top - 0.09))
    for u in (u0 + 0.9, u0 + 1.9):
        out["steel"] += blocks.box(
            (a - 0.02, b + 0.02), (u - 0.04, u + 0.04), (top - 0.35, top - 0.16)
        )
        rods += guard([(a, u, top - 0.09), (b, u, top - 0.09)], LEVELS, 1.3)
    rods += ladder((a + 0.5, u1 - 1.0, p["ground"]), top, 0.5, (0, 1), over=1.0)
    q = p["tower_piers"]
    piers(under, p, [(s, u) for s in q["s"] for u in q["u"]], q["radius"], t["base"] + 0.02)
    for f in p["platforms"]:
        platform(out, rods, p, f)
    q = p["platform_piers"]
    piers(out, p, q["at"], q["radius"], q["top"])
    q = p["beams"]
    w = q["wide"] / 2
    for u in q["u"]:
        out["steel"] += blocks.box((q["s"][0] - 0.1, q["s"][1] + 0.1), (u - w, u + w), q["z"])
    c = q["cross"]
    out["steel"] += blocks.box(
        (c["s"] - w, c["s"] + w), c["u"], (q["z"][0] - 0.21, q["z"][0] + 0.02)
    )
    for q in p["pipes"]:
        pipe(out, q, 14 if q["radius"] > 0.25 else 10)
    generator(out, rods, p)
    gates(out, p)
    tall_fence(out, p)
    bins(out, p)
    r, z = p["bollard"]
    for at in p["bollards"]:
        drum(out, "yellow", at, [(r, 125.6), (r, z - 0.05), (r - 0.06, z)])
    q = p["transformer"]
    z0, z1 = q["z"]
    out["deepgreen"] += solid(q["ring"], z0 - 0.3, z1 - 0.12)
    out["deepgreen"] += solid(blocks.drawn_in(q["ring"], [-0.05] * 4), z1 - 0.14, z1)
    hydrant(out, p["hydrant"])
    sign(out, p["sign"])
    return [("", list(out.items()), rods), ("_tower_supports_UNVERIFIED", list(under.items()), [])]
