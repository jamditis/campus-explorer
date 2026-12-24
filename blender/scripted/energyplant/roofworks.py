"""The machines on the Energy Plant's white deck, deep behind the parapet: four round exhaust fans,
steel stacks, curved hoods, the long air handler with its platform, boxes, vent pipes, walkway mats,
and the steel posts that hold the parapet.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out.
"""

import math
from collections import defaultdict

from facade import blocks, lowroof
from facade.steelwork import frame, guard, stairs

from .fittings import drum

LOW = 0.03  # m: how far a solid reaches into the deck


def across(section, u):
    """A closed bar from u0 to u1 whose cross-section is an anticlockwise ring of (s, z), seen
    from the south: its two ends and its sides."""
    low, high = ([(s, v, z) for s, z in section] for v in u)
    n = len(section)
    return [low, high[::-1]], [
        [low[(i + 1) % n], low[i], high[i], high[(i + 1) % n]] for i in range(n)
    ]


def fan(out, rods, p, at):
    """A round fan on its curb: a slim lower drum, a wider one over it that is open at the top."""
    f, z = p["fan"], p["deck"]
    s, u = at
    out["membrane"] += blocks.box((s - 0.85, s + 0.85), (u - 0.85, u + 0.85), (z - LOW, z + 0.36))
    drum(
        out,
        "fan",
        at,
        [
            (f["slim"], z + 0.33),
            (f["slim"], f["waist"]),
            (f["wide"], f["waist"]),
            (f["wide"], f["top"]),
        ],
        18,
    )
    drum(
        out,
        "dark",
        at,
        [(f["wide"] - 0.07, f["top"] - 0.1), (f["wide"] - 0.07, f["top"] + 0.02)],
        18,
    )
    for k in range(3):
        t = math.pi * k / 3
        x, y = 0.76 * math.cos(t), 0.76 * math.sin(t)
        z1 = f["top"] + 0.03
        rods.append(("fan", 0.022, (s - x, u - y, z1), (s + x, u + y, z1)))
    out["fan"] += blocks.box((s + 0.45, s + 0.98), (u - 0.35, u + 0.35), (z + 0.35, z + 1.25))


def stack(out, rods, p, k):
    """A bright steel stack with a flared foot, or on a frame of its own."""
    (z0, z1), r, (s, u) = k["z"], k["radius"], k["at"]
    if "frame" in k:
        w, z = k["frame"], p["strip"]
        for a in (-w, w):
            for b in (-w, w):
                out["steel"] += blocks.box(
                    (s + a - 0.05, s + a + 0.05), (u + b - 0.05, u + b + 0.05), (z - LOW, z0 + 0.1)
                )
        out["steel"] += frame(
            (s - w - 0.08, s + w + 0.08), (u - w - 0.08, u + w + 0.08), (z0 - 0.02, z0 + 0.12), 0.1
        )
        for a, b, c, d in ((-w, -w, w, -w), (w, -w, w, w), (w, w, -w, w), (-w, w, -w, -w)):
            rods.append(("steel", 0.03, (s + a, u + b, z + 0.1), (s + c, u + d, z0)))
        foot = [(r * 1.5, z0 - 0.05), (r * 1.5, z0 + 0.2), (r, z0 + 0.35)]
    else:
        foot = [(r * 1.75, z0), (r * 1.75, z0 + 0.42), (r, z0 + 0.8)]
    drum(out, "silver", (s, u), [*foot, (r, z1)], 16)
    drum(out, "rust", (s, u), [(r - 0.05, z1 - 0.1), (r - 0.05, z1 + 0.016)], 16)


def gooseneck(out, p, h):
    """A square duct whose head curves over to the east."""
    (s0, s1), z, top = h["s"], p["deck"], h["z"]
    m, mouth = h["mouth"], top - 0.95
    long, tall = m - s0, top - mouth
    curve = [
        (s0 + long * math.cos(t), mouth + tall * math.sin(t))
        for t in (math.pi / 2 * i / 6 for i in range(7))
    ]
    section = [(s0, z + 0.3), (s1, z + 0.3), (s1, mouth + 0.22), *curve]
    ends, sides = across(section, h["u"])
    out["silver"] += [*ends, *sides[:3], sides[-1]]
    out["round silver"] += sides[3:-1]
    u0, u1 = h["u"]
    out["membrane"] += blocks.box(
        (s0 - 0.14, s1 + 0.14), (u0 - 0.14, u1 + 0.14), (z - LOW, z + 0.33)
    )
    if "skirt" in h:  # a flared apron under the mouth
        g = h["skirt"]
        ring = [
            (s1 + 0.02, mouth - 0.3),
            (m + g, mouth - 0.42),
            (m - 0.05, mouth + 0.06),
            (s1 + 0.02, mouth + 0.26),
        ]
        a, b = across(ring, (u0 - 0.03, u1 + 0.03))
        out["white"] += a + b


def handler(out, rods, p):
    """The long air handler: its boxes on a skid, a louvred end, and the platform with its stair."""
    h, z = p["handler"], p["deck"]
    for b in h["boxes"]:
        out[b["key"]] += blocks.box(b["s"], b["u"], b["z"])
    e = h["end"]  # its western end curves over like a hood
    (s0, s1), (z0, z1), r = e["s"], e["z"], e["round"]
    curve = [
        (s0 + r - r * math.sin(t), z1 - r + r * math.cos(t))
        for t in (math.pi / 2 * i / 6 for i in range(7))
    ]
    ring = [(s0, e["foot"]), (s0 + 0.45, z0), (s1, z0), (s1, z1), *curve]
    ends, sides = across(ring, e["u"])
    out["unit"] += [*ends, *sides[:4], sides[-1]]
    out["round unit"] += sides[4:-1]
    for i, s in h["bands"]:  # frames round the ends of the boxes
        (u0, u1), (z0, z1) = h["boxes"][i]["u"], h["boxes"][i]["z"]
        out["steel"] += blocks.box((s, s + 0.09), (u0 - 0.04, u1 + 0.04), (z0 + 0.1, z1 + 0.04))
    k = h["skid"]
    out["steel"] += frame(k["s"], k["u"], (k["z"] - 0.24, k["z"] + 0.01), 0.14)
    for s in (k["s"][0] + 0.2, *(k["s"][0] + 3.3 * i for i in (1, 2)), k["s"][1] - 0.2):
        for u in (k["u"][0] + 0.12, k["u"][1] - 0.12):
            out["steel"] += blocks.box(
                (s - 0.07, s + 0.07), (u - 0.07, u + 0.07), (z - LOW, k["z"] - 0.2)
            )
    v, east = h["louvre"], h["boxes"][0]["s"][1]
    (u0, u1), (z0, z1) = v["u"], v["z"]
    mid = (z0 + z1) / 2
    for a, b in ((z0, mid - 0.05), (mid + 0.05, z1)):
        out["dark"] += blocks.box((east - LOW, east + 0.02), (u0, u1), (a, b))
    f = h["floor"]
    out["grate"] += blocks.box(f["s"], f["u"], (f["z"] - 0.05, f["z"]))
    out["steel"] += frame(f["s"], f["u"], (f["z"] - 0.22, f["z"] - 0.052), 0.08)
    (s0, s1), (u0, u1) = f["s"], f["u"]
    for s, u in ((s1 - 0.08, u0 + 0.08), (s1 - 0.08, u1 - 0.08), (s0 + 0.1, u1 - 0.08)):
        out["steel"] += blocks.box(
            (s - 0.05, s + 0.05), (u - 0.05, u + 0.05), (z - LOW, f["z"] - 0.2)
        )
    q, w = h["stair"], h["stair"]["wide"] / 2
    out["steel"] += stairs(q["foot"], q["head"], q["wide"], 4)
    c = q["head"][0]
    rods += guard(
        [(s0, u0, f["z"]), (s1, u0, f["z"]), (s1, u1, f["z"]), (c + w, u1, f["z"])],
        (0.55, 1.07),
        1.3,
    )
    for k in (-1, 1):
        rods += guard(
            [(c + k * w, u1, f["z"]), (q["foot"][0] + k * w, q["foot"][1], z)], (0.55, 1.0), 2.0
        )


def machine(out, p, b):
    """A plain box on short legs; some have fans on top or a beak at the north end."""
    (s0, s1), (u0, u1), (z0, z1) = b["s"], b["u"], b["z"]
    base = p["strip"] if s1 < 8 else p["deck"]
    out[b["key"]] += blocks.box((s0, s1), (u0, u1), (z0, z1))
    if "beak" in b:
        ring = [(u1 - LOW, z0 + 0.75), (b["beak"], z1 + 0.08), (u1 - LOW, z1 - 0.02)]
        out[b["key"]] += _along(ring, (s0 + 0.02, s1 - 0.02))
    if b.get("legs"):
        for s in (s0 + 0.12, s1 - 0.12):
            for u in (u0 + 0.12, u1 - 0.12):
                out["steel"] += blocks.box(
                    (s - 0.06, s + 0.06), (u - 0.06, u + 0.06), (base - LOW, z0 + LOW)
                )
    for i in range(b.get("fans", 0)):
        at = s0 + (s1 - s0) * (0.27 + 0.46 * (i % 2)), u0 + (u1 - u0) * (0.27 + 0.46 * (i // 2))
        drum(out, "black", at, [(0.33, z1 - LOW), (0.33, z1 + 0.05)], 12)


def _along(section, s):
    """A closed bar along s; `section` is an anticlockwise ring of (u, z)."""
    low, high = ([(v, u, z) for u, z in section] for v in s)
    n = len(section)
    return [
        low[::-1],
        high,
        *([low[i], low[(i + 1) % n], high[(i + 1) % n], high[i]] for i in range(n)),
    ]


def parts(p):
    out, rods, z = defaultdict(list), [], p["deck"]
    for at in p["fans"]:
        fan(out, rods, p, at)
    for k in p["stacks"]:
        stack(out, rods, p, k)
    for h in p["hoods"]:
        gooseneck(out, p, h)
    handler(out, rods, p)
    for b in p["boxes"]:
        machine(out, p, b)
    for s, u, top in p["vents"]:
        skin, ends = lowroof.pipe([(s, u, z - LOW), (s, u, top)], 0.055, 8)
        out["round black"] += skin
        out["black"] += ends
    for name, r in (("chimney", 0.17), ("steam", 0.13)):
        q = p[name]
        drum(out, "black", q["at"], [(r, q["z"][0]), (r, q["z"][1])], 12)
    m = p["mats"]
    step = (m["s"][1] - m["s"][0]) / m["count"]
    for i in range(m["count"]):
        s = m["s"][0] + i * step
        out["black"] += blocks.box((s + 0.06, s + step - 0.06), m["u"], (z - LOW, z + 0.025))
    for at in p["drains"]:
        drum(out, "dark", at, [(0.2, z - LOW), (0.14, z + 0.09)], 10)
    r, top = p["strip_rail"], p["strip"]
    for u0, u1 in r["u"]:
        rods += guard([(r["s"], u0, top), (r["s"], u1, top)], (0.52, 1.05), 2.4)
    q = p["strip_steps"]
    out["steel"] += stairs((q["s"] + 1.2, q["u"], z), (q["s"] - 0.02, q["u"], top), 0.9, 6)
    f = p["platform"]
    out["grate"] += blocks.box(f["s"], f["u"], (f["z"] - 0.05, f["z"]))
    out["steel"] += frame(f["s"], f["u"], (f["z"] - 0.2, f["z"] - 0.052), 0.08)
    (s0, s1), (u0, u1) = f["s"], f["u"]
    for s in (s0 + 0.06, s1 - 0.06):
        for u in (u0 + 0.06, u1 - 0.06):
            out["steel"] += blocks.box(
                (s - 0.04, s + 0.04), (u - 0.04, u + 0.04), (z - LOW, f["z"] - 0.18)
            )
        rods += guard([(s, u0, f["z"]), (s, u1, f["z"])], (0.55, 1.07), 1.3)
    mid = (s0 + s1) / 2
    for k, u in ((-1, u0), (1, u1)):
        out["steel"] += stairs((mid, u + k * 0.95, z), (mid, u, f["z"]), 0.8, 5)
    n, (a, b) = p["posts"], (0.34 + 0.06, 0.34 + 0.3)
    for s in n["south"]:
        out["black"] += blocks.box((s - 0.11, s + 0.11), (a - LOW, b), (z - LOW, 138.35))
    for s in n["north"]:
        out["black"] += blocks.box(
            (s - 0.11, s + 0.11), (24.55 - b, 24.55 - a + 0.09), (z - LOW, 138.35)
        )
    for u in n["west"]:
        out["black"] += blocks.box((a - LOW, b), (u - 0.11, u + 0.11), (p["strip"] - LOW, 138.35))
    return [("", list(out.items()), rods)]
