"""The yard of the TV tower: the huts, the container, the satellite dish, the cable bridges, the
grating roof over the cables, the machines and the fences. Pure."""

import math
from itertools import pairwise

from facade import blocks
from facade.mass import extruded
from facade.steelwork import rods as line_of

from .shapes import across, beam, mesh_panel, post, slab, solid, spun


def parts(p):
    rack, rack_rods = _rack(p["rack"])
    dish, dish_rods = _dish(p["dish"])
    fence, fence_rods = _fences(p["fence"])
    return [
        ("_huts", _huts(p["huts"]) + _gabled(p["gabled"]), []),
        ("_container", _container(p["container"]), []),
        ("_dish", dish, dish_rods),
        ("_bridges", *_bridges(p["bridges"], p["cover"])),
        ("_rack_UNVERIFIED", rack, rack_rods),
        ("_cabinets_UNVERIFIED", _cabinets(p["cabinets"]), []),
        ("_fences", fence, fence_rods),
    ]


def _huts(huts):
    """Flat boxes with a thin roof plate that stands out a little."""
    walls, roofs = [], []
    for h in huts:
        s, u, (foot, top), o = h["s"], h["u"], h["z"], 0.08
        walls += blocks.box(s, u, (foot, top - 0.06))
        roofs += blocks.box((s[0] - o, s[1] + o), (u[0] - o, u[1] + o), (top - 0.14, top))
    return [("unit", walls), ("roof", roofs)]


def _gabled(h):
    (u0, u1), (foot, eave, ridge) = h["u"], h["z"]
    middle, o = (u0 + u1) / 2, 0.1
    fall = (ridge - eave) / (u1 - middle)
    wall = [(u0, foot), (u1, foot), (u1, eave - 0.04), (middle, ridge - 0.04), (u0, eave - 0.04)]
    low = eave - fall * o
    roof = [
        (u0 - o, low - 0.08),
        (middle, ridge - 0.08),
        (u1 + o, low - 0.08),
        (u1 + o, low),
        (middle, ridge),
        (u0 - o, low),
    ]
    s0, s1 = h["s"]
    solids = [*extruded(wall, (s0, s1)), *extruded(roof, (s0 - o, s1 + o))]
    return [("grey", [ring for faces in solids for ring in faces])]


def _container(c):
    """A shipping container: its frame of posts and rails round ribbed sides, on two sleepers."""
    (s0, s1), (u0, u1), (z0, z1), t = c["s"], c["u"], c["z"], 0.14
    ring = [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]
    unit = blocks.box((s0 + 0.05, s1 - 0.05), (u0 + 0.05, u1 - 0.05), (z0 + 0.03, z1 - 0.03))
    for z in ((z0, z0 + 0.16), (z1 - 0.12, z1)):
        unit += blocks.loop(ring, [(-t, z[0]), (0.0, z[0]), (0.0, z[1]), (-t, z[1])])
    for s in (s0 + t / 2 + 0.017, s1 - t / 2 - 0.017):
        for u in (u0 + t / 2 + 0.017, u1 - t / 2 - 0.017):
            unit += post((s, u), (z0 + 0.1, z1 - 0.05), t)
    n = round((u1 - u0) / c["pitch"])
    for k in range(1, n):
        u = u0 + (u1 - u0) * k / n
        for s in (s0 + 0.045, s1 - 0.045):
            unit += blocks.box((s - 0.025, s + 0.025), (u - 0.06, u + 0.06), (z0 + 0.12, z1 - 0.08))
    under = []
    for u in (u0 + 1.2, u1 - 1.2):
        under += blocks.box((s0 + 0.1, s1 - 0.1), (u - 0.2, u + 0.2), (c["ground"], z0 + 0.02))
    return [("unit", unit), ("footing", under)]


def _dish(d):
    """The satellite dish: a shallow bowl of two skins, its tripod with the feed in front, the
    pedestal and the frame behind, and the cable bridge that leads away from it."""
    at, away = d["rim"], d["toward"]
    r, deep, thick, out = d["radius"], d["deep"], 0.09, []
    steps = [1.0, 0.8, 0.55, 0.28]
    bowl = [(r * t, deep * (t * t - 1)) for t in steps]
    # from the vertex behind to the rim, over it, and back down the inside
    profile = [(q, w - thick) for q, w in bowl[::-1]] + [(q, w) for q, w in bowl]
    skin, ends = spun(at, away, profile, 28, d["tilt"])
    out += [("round dish", skin), ("dish", ends)]

    def front(o, side, up):
        """A point `o` before the rim's middle, square to the bowl's axis by `side` and `up`."""
        t = math.radians(d["tilt"])
        flat = o * math.cos(t) - up * math.sin(t)
        return (*across(at, away, flat, side), at[2] + o * math.sin(t) + up * math.cos(t))

    feed = front(d["focus"], 0, 0)
    rods = []
    for k in range(3):
        a = math.radians(90 + 120 * k)
        rods += line_of(
            [front(0.0, 0.93 * r * math.cos(a), 0.93 * r * math.sin(a)), feed], "dish", 0.05
        )
    skin, ends = spun(front(d["focus"] - 0.25, 0, 0), away, [(0.22, 0), (0.22, 0.7)], 10, d["tilt"])
    out += [("round dish", skin), ("dish", ends)]
    hub = front(-deep - 0.35, 0, 0)
    skin, ends = spun(hub, away, [(0.5, -0.7), (0.5, 0.45)], 12, d["tilt"])
    out += [("round grey", skin), ("grey", ends)]
    column, lids = blocks.turned(hub[:2], [(0.45, d["ground"] - 0.3), (0.45, hub[2] + 0.1)], 14)
    base = slab(hub[:2], away, 3.2, 3.2, (d["ground"] - 0.6, d["ground"] + 0.12))
    out += [("round grey", column), ("grey", lids), ("footing", base)]
    back = front(-deep - 0.95, 0, 0)
    for side in (-1, 1):
        foot = (*across(hub, away, 0.0, side * 1.4), d["ground"] + 0.1)
        rods += line_of([foot, front(-deep - 0.45, side * 0.4, 0)], "grey", 0.07)
        for up in (-0.35, 0.35):
            # the rib's end lies on the back of the bowl
            w = deep * (0.6**2 + up**2 - 1) - thick / 2
            rods += line_of([back, front(w, side * 0.6 * r, up * r)], "grey", 0.045)
    path = d["bridge"]
    out.append(("grate", [f for p, q in pairwise(path["way"]) for f in beam(p, q, 0.5, path["z"])]))
    out.append(
        (
            "grey",
            [f for q in path["posts"] for f in post(q, (path["foot"], path["z"][0] + 0.03), 0.11)],
        )
    )
    return out, rods


def _bridges(bridges, cover):
    """Cable bridges, a grating over a tray of cables on posts, and the grating roof."""
    grate, steel, rods = [], [], []
    for b in bridges:
        way, tops, half = [v[:2] for v in b["way"]], [v[2] for v in b["way"]], b["wide"] / 2
        grate += blocks.strip(way, [(-half, -0.05), (half, -0.05), (half, 0.0), (-half, 0.0)], tops)
        low = b["deep"]
        for (p, z), (q, w) in pairwise(zip(way, tops, strict=True)):
            degrees = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
            for side, key, radius, h in (
                (-half + 0.05, "grey", 0.03, low),
                (half - 0.05, "grey", 0.03, low),
                (-0.12, "cable", 0.045, low - 0.07),
                (0.0, "cable", 0.045, low - 0.07),
                (0.12, "cable", 0.045, low - 0.07),
            ):
                foot, head = (
                    (*across(p, degrees, 0, side), z - h),
                    (*across(q, degrees, 0, side), w - h),
                )
                rods.append((key, radius, foot, head))
        for s, u, foot, top in b["posts"]:
            steel += post((s, u), (foot, top - 0.03), 0.12)
    c = cover
    grate += blocks.box(c["s"], c["u"], (c["top"] - 0.06, c["top"]))
    for u in c["beams"]:
        steel += blocks.box(
            (c["s"][0] + 0.1, c["s"][1] - 0.1),
            (u - 0.05, u + 0.05),
            (c["top"] - 0.2, c["top"] - 0.04),
        )
        for s, foot in c["posts"]:
            steel += post((s, u), (foot, c["top"] - 0.08), 0.14)
    return [("grate", grate), ("grey", steel)], rods


def _rack(r):
    """An open steel frame with a grating on it and a machine under it."""
    (s0, s1), (u0, u1), (foot, top) = r["s"], r["u"], r["z"]
    steel = []
    for u in (u0 + 0.07, u1 - 0.07):
        steel += blocks.box((s0 + 0.03, s1 - 0.03), (u - 0.05, u + 0.05), (top - 0.16, top - 0.03))
        for k in range(r["bays"] + 1):
            s = s0 + 0.07 + (s1 - s0 - 0.14) * k / r["bays"]
            steel += post((s, u), (foot, top - 0.1), 0.14)
    grate = blocks.box((s0 - 0.03, s1 + 0.03), (u0 - 0.03, u1 + 0.03), (top - 0.04, top + 0.01))
    m = r["machine"]
    rods = line_of([(s0 + 0.1, u1 + 0.1, r["rail"]), (s1 - 0.1, u1 + 0.1, r["rail"])], "grey", 0.04)
    for s in (s0 + 0.1, s1 - 0.1):
        rods += line_of([(s, u1 + 0.1, foot), (s, u1 + 0.1, r["rail"])], "grey", 0.04)
    return [("grey", steel), ("grate", grate), ("unit", blocks.box(m["s"], m["u"], m["z"]))], rods


def _cabinets(cabinets):
    """Machines in white cases on a low concrete base."""
    white, base = [], []
    for s, u, (ground, top) in cabinets:
        white += blocks.box(s, u, (ground + 0.1, top))
        base += solid(
            [
                (s[0] - 0.12, u[0] - 0.12),
                (s[1] + 0.12, u[0] - 0.12),
                (s[1] + 0.12, u[1] + 0.12),
                (s[0] - 0.12, u[1] + 0.12),
            ],
            ground - 0.4,
            ground + 0.12,
        )
    return [("unit", white), ("footing", base)]


def _fences(f):
    """Chain-link fences: posts, a bar along the top, wire between them."""
    wire, rods, high = [], [], f["high"]
    for run in f["runs"]:
        for (*p, z), (*q, w) in pairwise(run):
            n = max(1, round(math.dist(p, q) / f["bay"]))
            at = [
                tuple(a + (b - a) * k / n for a, b in zip((*p, z), (*q, w), strict=True))
                for k in range(n + 1)
            ]
            for a, b in pairwise(at):
                wire += mesh_panel(a[:2], b[:2], (a[2] + 0.05, b[2] + 0.05), high - 0.1)
            rods += [("post", 0.03, (*a[:2], a[2] - 0.3), (*a[:2], a[2] + high)) for a in at]
            rods.append(("post", 0.022, (*p, z + high - 0.04), (*q, w + high - 0.04)))
    return [("wire", wire)], rods
