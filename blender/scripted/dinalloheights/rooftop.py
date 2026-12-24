"""What stands on the flat roofs of Dinallo Heights: rows of dark walkway pads, silver turbine vents
on their curbs, thin pipes, and the plant: cooling towers, boxes with fans, ducts and stair heads.
Pure; a plan entry holds one roof in one frame, its level `z` and the shapes."""

import math

from facade import blocks

HOOD = ((0.7, 0.13), (0.7, 0.28), (1.0, 0.3), (1.0, 0.42), (0.5, 0.6))  # a fan's: radius, height


def parts(plan):
    z, n, solids = plan["z"], plan["vent"], {}

    def add(key, faces):
        solids.setdefault(key, []).extend(faces)

    for s, u in plan["vents"]:
        w = n["curb"] / 2
        add("coping", blocks.box((s - w, s + w), (u - w, u + w), (z - 0.05, z + n["foot"])))
        skin, ends = blocks.turned((s, u), [(r, z + h) for r, h in n["profile"]], n["sides"])
        add("round duct", skin)
        add("duct", ends)
    for s, u in plan.get("pipes", ()):
        skin, ends = blocks.turned((s, u), [(0.05, z - 0.05), (0.05, z + 0.75)], 5)
        add("coping", [*skin, *ends])
    for row in plan["pads"]:
        add("pad", pads(row, z, plan["pad"]))
    for b in plan["plant"]:
        if b["what"] == "tower":
            for key, faces in cooling_tower(b):
                add(key, faces)
            continue
        add(b["what"], blocks.box(b["s"], b["u"], b["z"]))
        top = b["z"][1]
        if "lid" in b:
            o, tall = b["lid"]
            (s0, s1), (u0, u1) = b["s"], b["u"]
            add("coping", blocks.box((s0 - o, s1 + o), (u0 - o, u1 + o), (top - 0.02, top + tall)))
            top += tall
        for s, u, r in b.get("fans", ()):
            skin, ends = blocks.turned((s, u), [(r, top - 0.02), (r, top + 0.1)], 10)
            add("round fan", skin)
            add("fan", ends)
        for s, u, r in b.get("caps", ()):  # the silver hoods of fans, each on its curb
            add("coping", blocks.box((s - r, s + r), (u - r, u + r), (top - 0.02, top + 0.15)))
            skin, ends = blocks.turned((s, u), [(r * k, top + h) for k, h in HOOD], 10)
            add("round duct", skin)
            add("duct", ends)
    return [("", [*solids.items()], [])]


def cooling_tower(b):
    """A pan at the foot, louvres over it, the open middle with its posts, and a deck with two fan
    rings. `louvres` gives their foot and head over the roof and their count, `open` the foot of the
    open part and how far its posts stand before it."""
    (s0, s1), (u0, u1), (z0, z1) = b["s"], b["u"], b["z"]
    low, high, count = b["louvres"]
    ring, deck, gap, unit = b["open"][0], z1 - b["deck"], 0.12, []

    def box(o, z):
        return blocks.box((s0 - o, s1 + o), (u0 - o, u1 + o), z)

    dark = box(-gap, (z0 + low - 0.05, deck + 0.05))
    unit += box(0.0, (z0, z0 + low)) + box(0.0, (z0 + high, z0 + ring)) + box(0.05, (deck, z1))
    step = (high - low) / count
    for k in range(count):
        z = z0 + low + (k + 0.5) * step
        unit += box(-0.02, (z, z + 0.05))
    p, middle, e = b["post"], (s0 + s1) / 2, 0.03  # m: how far the posts stand before the pan
    for s in (s0 - e, middle - p / 2, s1 + e - p):
        for u in (u0 - e, u1 + e - p):
            unit += blocks.box((s, s + p), (u, u + p), (z0 + low - 0.02, deck + 0.02))
    level = (z0 + ring + deck) / 2
    unit += box(0.01, (level, level + 0.08))
    fans, rings = [], []
    for s in ((s0 + middle) / 2, (middle + s1) / 2):
        at, r = (s, (u0 + u1) / 2), b["fans"]
        skin, ends = blocks.turned(at, [(r, z1 - 0.02), (r, z1 + 0.25)], 12)
        rings += skin
        fans += ends
    return [("unit", unit), ("fan", dark + fans), ("round unit", rings)]


def pads(row, z, n):
    """Pads on a line between two points, a gap between each and the next."""
    p, q = row
    long = math.dist(p, q)
    x, y = ((b - a) / long for a, b in zip(p, q, strict=True))
    half, w, count, out = n["long"] / 2, n["wide"] / 2, max(1, round(long / n["step"])), []
    for k in range(count):
        t = (k + 0.5) * long / count
        s, u = p[0] + t * x, p[1] + t * y
        ring = [(-half, -w), (half, -w), (half, w), (-half, w)]
        ring = [(s + a * x - b * y, u + a * y + b * x) for a, b in ring]
        out += [*blocks.shell(ring, z - 0.02, z + n["thick"])["wall"]]
        out.append([(*v, z + n["thick"]) for v in ring])
    return out
