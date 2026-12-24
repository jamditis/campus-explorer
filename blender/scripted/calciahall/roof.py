"""What stands on Calcia Hall's roofs: cooling machines, vents, the silver duct over the stack and
the pipe that runs the length of the hall. Pure: a part is (label, [(material key, faces), ...],
rods); a face is a ring of (s, u, z) that looks out.
"""

import math
from itertools import pairwise

from facade import blocks, lowroof

from .louvres import merged


def middle(v):
    return (v[0] + v[1]) / 2


def chiller(v):
    """The machine with two rows of fans: a white case on legs over a rusty steel frame."""
    (s0, s1), (u0, u1), e, (b0, b1), (c0, c1) = v["s"], v["u"], v["leg"], v["beam"], v["case"]
    out = {
        "rust": [],
        "white": blocks.box((s0, s1), (u0, u1), (c0, c1)),
        "dark": [],
        "round rust": [],
    }
    for u in (u0 + 0.05, middle((u0, u1)) - 0.08, u1 - 0.21):
        out["rust"] += blocks.box((s0 - 0.3, s1 + 0.3), (u, u + 0.16), (b0, b1 - 0.1))
    for s in (s0 + 0.2, middle((s0, s1)), s1 - 0.4):
        out["rust"] += blocks.box((s, s + 0.16), (u0 - 0.1, u1 + 0.1), (b1 - 0.1, b1))
        for u in (u0 + 0.05, u1 - 0.21):
            out["rust"] += blocks.box((s, s + 0.16), (u, u + 0.16), (147.92, b0))
    for k in range(5):
        s = s0 + k * (s1 - s0 - e) / 4
        for u in (u0, u1 - e):
            out["white"] += blocks.box((s, s + e), (u, u + e), (b1, c0))
    out["dark"] += blocks.box((s0 + 1.9, s1 - 0.05), (u0 + 0.05, u1 - 0.05), (b1 + 0.05, c0))
    rows, n = v["fans"]
    for i in range(rows):
        for k in range(n):
            at = s0 + (k + 0.5) * (s1 - s0) / n, u0 + (i + 0.5) * (u1 - u0) / rows
            skin, ends = blocks.turned(at, [(v["radius"], c1 - 0.01), (v["radius"], c1 + 0.03)], 20)
            out["round rust"] += skin
            out["rust"] += ends
    return out


def condensers(v):
    """A row of coolers, each with two fans side by side and coils in its sides, on steel feet."""
    (s0, s1), (u0, u1), n, (z0, z1, z2), e, out = v["s"], v["u"], v["count"], v["z"], v["post"], []
    step = (u1 - u0) / n
    for k in range(n):
        s, u = (s0, s1), (u0 + k * step + 0.05, u0 + (k + 1) * step - 0.05)
        inner = (s0 + 0.03, s1 - 0.03), (u[0] + 0.03, u[1] - 0.03)
        made = {"coil": blocks.box(*inner, (z0 + 0.1, z1 - 0.2)), "round white": []}
        made["white"] = blocks.box(s, u, (z1 - 0.2, z1)) + blocks.box(s, u, (z0, z0 + 0.1))
        for x in (s0, s1 - e):
            for y in (u[0], middle(u) - e / 2, u[1] - e):
                made["white"] += blocks.box((x, x + e), (y, y + e), (z0 + 0.1, z1 - 0.2))
        made["rust"] = [
            f
            for y in (u[0] + 0.1, u[1] - 0.2)
            for f in blocks.box((s0 - 0.15, s1 + 0.15), (y, y + 0.1), (147.92, z0))
        ]
        for y in (0.75 * u[0] + 0.25 * u[1], 0.25 * u[0] + 0.75 * u[1]):
            skin, ends = blocks.turned((middle(s), y), [(v["fan"], z1 - 0.01), (v["fan"], z2)], 16)
            made["round white"] += skin
            made["white"] += ends
        out.append(made)
    return merged(*out)


def split_unit(v):
    """A slim cooler on two feet, with a panel in its south side: the coil or a plain cover."""
    s, u, z, e = v["s"], v["u"], v["z"], v["edge"]
    out = {"white": blocks.box(s, u, z)}
    panel = (s[0] - 0.02, s[0] + 0.01), (u[0] + e, u[1] - e), (z[0] + e, z[1] - e)
    out[v["panel"]] = blocks.box(*panel)
    for y in (u[0] + 0.12, u[1] - 0.24):
        out["white"] += blocks.box((s[0] - 0.08, s[1] + 0.08), (y, y + 0.12), (v["deck"], z[0]))
    return out


def handler(v):
    """A long white machine of sheets with seams between them, coils in its sides, and two fans on
    the higher part at one end."""
    (s0, s1), (u0, u1), (z0, z1), n = v["s"], v["u"], v["z"], v["bays"]
    out = {
        "grey": blocks.box((s0, s1), (u0, u1), (z0, z1 - 0.04)),
        "pale": [],
        "dark": [],
        "white": [],
        "rust": [],
    }
    out["white"] += blocks.box((s0 - 0.03, s1 + 0.03), (u0 - 0.03, u1 + 0.03), (z1 - 0.04, z1))
    (a, b), high, r = v["fans"]["s"], v["fans"]["z"], v["fans"]["radius"]
    out["white"] += blocks.box((a, b), (u0 - 0.046, u1 + 0.046), (z1 - 0.02, high))
    for u in (0.75 * u0 + 0.25 * u1, 0.25 * u0 + 0.75 * u1):
        skin, ends = blocks.turned((middle((a, b)), u), [(r, high - 0.01), (r, high + 0.05)], 20)
        out["round rust"] = out.get("round rust", []) + skin
        out["rust"] += ends
    for k in range(n + 1):
        s = s0 - 0.017 + k * (s1 - s0 - 0.026) / n
        out["white"] += blocks.box((s, s + 0.06), (u0 - 0.018, u1 + 0.018), (z0 + 0.02, z1 - 0.04))
    for face, a, z in v["grilles"]:
        s, u = ((s0 - 0.034, s0), a) if face == "south" else (a, (u1, u1 + 0.034))
        out["pale" if face == "south" else "dark"] += blocks.box(s, u, (z0 + z[0], z0 + z[1]))
    for u in (u0 + 0.1, u1 - 0.3):
        out["rust"] += blocks.box((s0 + 0.1, s1 - 0.1), (u, u + 0.2), (147.92, z0))
    return out


def vent(v, size):
    """A round vent on a square curb: a neck, a wide brim and a drum with a low dome."""
    (s, u), (z0, z1), (half, high), n, c = v["at"], v["z"], size["curb"], size["neck"], v["cap"]
    top = z1 - z0 - high
    steps = [
        (n, -0.01),
        (n, 0.25),
        (c, 0.36),
        (c, 0.45),
        (0.78 * c, 0.56),
        (0.78 * c, 0.9),
        (0.6 * c, 1),
    ]
    ring = [(r, z0 + high + k * top if k > 0 else z0 + high - 0.01) for r, k in steps]
    skin, ends = blocks.turned(v["at"], ring, 16)
    return {
        "white": [*blocks.box((s - half, s + half), (u - half, u + half), (z0, z0 + high)), *ends],
        "round white": skin,
    }


def bend(v, s, u, way):
    """A silver duct that rises from a white curb and turns over; its mouth widens, open to the
    side and a little down."""
    (x, y), (z0, z1), r, wide = v["curb"], v["z"], v["radius"], v["mouth"]
    turn, top = v["turn"], v["top"] - v["radius"]
    out = {"white": blocks.box((s - x, s + x), (u - y, u + y), (z0, z1))}
    path = [(u, z1 - 0.02, 0.0, r)]
    for k in range(7):
        t = v["to"] * k / 6
        path.append((u + way * turn * (1 - math.cos(t)), top - turn + turn * math.sin(t), t, r))
    c, z, t, _ = path[-1]
    path.append((c + way * v["reach"] * math.sin(t), z + v["reach"] * math.cos(t), t, wide))
    rings = [
        [
            (
                s + p * math.cos(a),
                c + way * p * math.sin(a) * math.cos(t),
                z - p * math.sin(a) * math.sin(t),
            )
            for a in (way * math.pi * k / 7 for k in range(14))
        ]
        for c, z, t, p in path
    ]
    out["round silver"] = [
        [low[k - 1], low[k], high[k], high[k - 1]]
        for low, high in pairwise(rings)
        for k in range(14)
    ]
    out["silver"], out["dark"] = [rings[0][::-1]], [rings[-1]]
    return out


def duct(v):
    """The big silver duct: open to the west, bands at the joints, two posts on the stack."""
    r, points = v["radius"], [tuple(p) for p in v["points"]]
    skin, ends = lowroof.pipe(lowroof.rounded(points, 0.4), r, 20)
    out = {
        "round silver": skin,
        "silver": [ends[1]],
        "dark": [ends[0]],
        "round grey": [],
        "grey": [],
    }
    for p, q in pairwise(points[:3]):
        long = math.dist(p, q)
        n = round(long / v["bands"])
        for k in range(n + (p == points[0])):
            t = (k + (0.06 if p == points[0] and k == 0 else 0.0 if p == points[0] else 0.5)) / n
            ends = [
                tuple(a + (b - a) * (t + e / long) for a, b in zip(p, q, strict=True))
                for e in (-0.04, 0.04)
            ]
            band, rims = lowroof.pipe(ends, r + 0.03, 20)
            out["round grey"] += band
            out["grey"] += rims
    for u in v["posts"]:
        out["grey"] += blocks.box(
            (points[0][0] - 0.12, points[0][0] + 0.12),
            (u - 0.12, u + 0.12),
            (v["seat"], points[0][2] - r + 0.05),
        )
    return out


def ladder(v):
    """A steel ladder up the wall between two roofs: its rods."""
    d, r, (z0, z1), rods = v["face"] - v["out"], v["radius"], v["z"], []
    for u in v["u"]:
        rods.append(("rust", r, (d, u, z0), (d, u, z1)))
        rods.append(("rust", r, (d, u, z1 - 0.7), (v["face"] + 0.02, u, z1 - 0.7)))
    n = int((z1 - z0) / v["pitch"])
    return rods + [
        ("rust", r * 0.8, (d, v["u"][0], z0 + k * v["pitch"]), (d, v["u"][1], z0 + k * v["pitch"]))
        for k in range(1, n + 1)
    ]


def small(plan):
    """Everything low: plain boxes, short stubs, the long pipe on its blocks and the fan's case."""
    out = [{b["what"]: blocks.box(b["s"], b["u"], b["z"])} for b in plan["boxes"]]
    f, p = plan["fan"], plan["pipe"]
    out.append({"white": blocks.box(f["s"], f["u"], f["z"])})
    for at in plan["stubs"]:
        skin, ends = blocks.turned(at, [(0.05, plan["deck"]), (0.05, plan["deck"] + 0.35)], 10)
        out.append({"round white": skin, "white": ends})
    skin, ends = lowroof.pipe([tuple(q) for q in p["points"]], p["radius"], 10)
    out.append({"round white": skin, "white": ends})
    return merged(*out)


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    machines = merged(
        chiller(plan["chiller"]),
        *map(condensers, plan["condensers"]),
        *map(split_unit, plan["split_units"]),
        *map(handler, plan["handlers"]),
    )
    vents = merged(
        *(vent(v, plan["vent"]) for v in plan["vents"]),
        *(bend(plan["bends"], *at) for at in plan["bends"]["at"]),
    )
    made = [
        ("_machines", machines, []),
        ("_vents", vents, []),
        ("_duct", duct(plan["duct"]), []),
        ("_fittings", small(plan), ladder(plan["ladder"])),
    ]
    return [(label, list(m.items()), rods) for label, m, rods in made]
