"""Shapes of what stands on Freeman Hall's roofs and the dining hall's: fans, vents, cases, pipes on
blocks, open steel frames and masts. Pure: each shape is {material key: faces}; `deck` is the height
of the roof, into which every foot runs a little."""

import math

from facade import blocks, lowroof
from facade.carved import shell

SUNK = 0.03  # m


def gathered(pieces):
    """Shapes as one: [(material key, faces), ...]."""
    out = {}
    for made in pieces:
        for key, faces in made.items():
            out.setdefault(key, []).extend(faces)
    return list(out.items())


def box(s, u, z, key):
    return {key: blocks.box(s, u, z)}


def case(v, deck):
    """A closed case on its curb, with a lid that stands out all round and, if it has any, dark
    grilles in its long sides."""
    (s0, s1), (u0, u1), top, key, o = v["s"], v["u"], v["top"], v["key"], v.get("lid", 0.03)
    foot = v.get("foot", deck) - SUNK
    boxes = [((s0, s1), (u0, u1), (foot, top), key)]
    boxes.append(((s0 - o, s1 + o), (u0 - o, u1 + o), (top - 0.06, top), key))
    n = v.get("grilles", 0)
    step = (s1 - s0) / max(n, 1)
    for k in range(n):
        a = s0 + k * step + 0.1, s0 + (k + 1) * step - 0.1
        z = foot + 0.25 * (top - foot), top - 0.18
        for face, back in (((u0, u0 + 0.03), (u0 + 0.03, u0 + 0.06)),
                           ((u1 - 0.03, u1), (u1 - 0.06, u1 - 0.03))):  # fmt: skip
            boxes += [(a, face, z, None), (a, back, z, "dark")]
    return shell(boxes)


def fan(at, deck, high, r, key="steel"):
    """A round roof fan: a square curb, a flared skirt and a drum under a flat cap."""
    s, u = at
    curb = 0.8 * r
    foot, top = deck + 0.28 * high, deck + high
    skin, ends = blocks.turned(
        at,
        [
            (0.72 * r, foot - 0.01),
            (r, foot + 0.02),
            (r, foot + 0.12 * high),
            (0.72 * r, foot + 0.2 * high),
            (0.72 * r, top - 0.06),
            (0.62 * r, top),
        ],
        16,
    )
    base = blocks.box((s - curb, s + curb), (u - curb, u + curb), (deck - SUNK, foot))
    return {"round " + key: skin, key: [*ends, *base]}


def drum(at, deck, high, r, key="steel"):
    """A fan that blows upward: a neck on a curb, a wide low drum and a domed cap in its mouth."""
    s, u = at
    curb, foot, top = 0.62 * r, deck + 0.3 * high, deck + high
    rim = top - 0.2 * r
    skin, ends = blocks.turned(
        at,
        [
            (0.55 * r, foot - 0.01),
            (0.6 * r, rim - 0.95 * r),
            (0.94 * r, rim - 0.75 * r),
            (r, rim - 0.7 * r),
            (r, rim),
            (0.92 * r, rim),
            (0.86 * r, rim - 0.2 * r),
            (0.74 * r, rim - 0.2 * r),
            (0.7 * r, rim + 0.06 * r),
            (0.42 * r, top),
        ],
        16,
    )
    base = blocks.box((s - curb, s + curb), (u - curb, u + curb), (deck - SUNK, foot))
    return {"round " + key: skin, key: [*ends, *base]}


def vent(at, deck, high, r, key="dark"):
    """A pipe through the roof with a collar."""
    profile = [(2.2 * r, deck - SUNK), (2.2 * r, deck + 0.05), (r, deck + 0.1), (r, deck + high)]
    skin, ends = blocks.turned(at, profile, 8)
    return {"round " + key: skin, key: ends}


def pipe(points, radius, key, sides=6):
    skin, ends = lowroof.pipe([tuple(p) for p in points], radius, sides)
    return {"round " + key: skin, key: ends}


def run(v, deck):
    """Pipes side by side on white blocks: `at` are the (s, u) of the way they go."""
    h, out, way = deck + v["high"], [], v["at"]
    for k in range(v["count"]):
        o = (k - (v["count"] - 1) / 2) * v["step"]
        points = []
        for i, (s, u) in enumerate(way):
            p, q = way[max(i - 1, 0)], way[min(i + 1, len(way) - 1)]
            n = math.dist(p, q)
            points.append((s - o * (q[1] - p[1]) / n, u + o * (q[0] - p[0]) / n, h))
        out.append(pipe(points, v["radius"], v["key"], 5))
    half = v["step"] * v["count"] / 2 + 0.12
    for s, u, turned in v["blocks"]:
        d = (0.07, half) if turned else (half, 0.07)
        out.append(
            box((s - d[1], s + d[1]) if turned else (s - 0.07, s + 0.07),
                (u - 0.07, u + 0.07) if turned else (u - half, u + half),
                (deck - 0.05, h - v["radius"] + 0.01), v["key"])
        )  # fmt: skip
    return gathered(out)


def bridge(v, deck):
    """A low steel deck on four legs over pipes or a tray, with a tread at its two ends along u,
    or along s if it is `turned`."""
    (s0, s1), (u0, u1), top = v["s"], v["u"], deck + v["high"]
    out = [box((s0, s1), (u0, u1), (top - 0.05, top), "steel")]
    for u in (u0 + 0.03, u1 - 0.08):
        for s in (s0 + 0.03, s1 - 0.08):
            out.append(box((s, s + 0.05), (u, u + 0.05), (deck - 0.05, top - 0.04), "steel"))
    z, turned = (deck - SUNK, deck + v["high"] / 2), v.get("turned")
    (a0, a1), (b0, b1) = (v["u"], v["s"]) if turned else (v["s"], v["u"])
    for b in ((b0 - 0.3, b0 - 0.06), (b1 + 0.06, b1 + 0.3)):
        a = a0 + 0.1, a1 - 0.1
        out.append(box(*((b, a) if turned else (a, b)), z, "steel"))
    return out


def rails(path, z, high, key="steel", every=1.5, r=0.022):
    """A railing of round bars along (s, u) points at the height `z`: posts, a top and a middle
    rail, as rods."""
    out = []
    for h in (high, high / 2):
        out += [(key, r, (*p, z + h), (*q, z + h)) for p, q in zip(path, path[1:], strict=False)]
    for p, q in zip(path, path[1:], strict=False):
        n = max(1, round(math.dist(p, q) / every))
        for k in range(n + 1):
            at = tuple(a + (b - a) * k / n for a, b in zip(p, q, strict=True))
            post = (key, r, (*at, z - 0.02), (*at, z + high))
            if post not in out:
                out.append(post)
    return out


def panels(v, rods):
    """Upright antennas on masts, each (s, u, foot, head): flat boxes of one `size`, or drums as
    `round` as their radius."""
    out = []
    for s, u, z0, z1 in v["at"]:
        if "round" in v:
            skin, ends = lowroof.pipe([(s, u, z0), (s, u, z1)], v["round"], 12)
            out.append({"round " + v["key"]: skin, v["key"]: ends})
        else:
            ds, du = v["size"]
            out.append(box((s - ds / 2, s + ds / 2), (u - du / 2, u + du / 2), (z0, z1), v["key"]))
        mast = s + v["mast"][0], u + v["mast"][1]
        rods.append(("steel", 0.035, (*mast, v["foot"]), (*mast, z1 - 0.1)))
        for z in (z0 + 0.25, z1 - 0.3):
            rods.append(("steel", 0.02, (s, u, z), (*mast, z)))
    return out
