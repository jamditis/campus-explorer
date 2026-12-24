"""The field house of the Red Bulls' soccer park: a white stucco box on a base of beige blocks with
blind arches, a dark red-brown roof edge, hoods over its doors and a louvred screen round the
machines on its white roof. Pure; faces are rings of (s, u, z) that look out: s runs along the south
wall, u north."""

import math

from facade import blocks, flatroof
from facade.lowroof import pipe, rounded
from facade.outline import Outline, course
from facade.patchwork import Piece
from facade.relief import merged

from . import hood

NAMES = {"south": 0, "east": 1, "north": 2, "west": 3}


def ring_of(plan):
    (s0, s1), (u0, u1) = plan["walls"]["s"], plan["walls"]["u"]
    return [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]


def segment(a0, a1, foot, spring, crown, parts=16):
    """An opening under a flat arch, a piece of a circle: its outline in (a, z)."""
    half, rise = (a1 - a0) / 2, crown - spring
    r = (half * half + rise * rise) / (2 * rise)
    turn, middle = math.asin(half / r), (a0 + half, crown - r)
    arc = [turn - 2 * turn * i / parts for i in range(parts + 1)]
    top = [(middle[0] + r * math.sin(t), middle[1] + r * math.cos(t)) for t in arc]
    return [(a0, foot), (a1, foot), *top]


def arches(plan):
    """[(side, outline), ...] of the blind arches."""
    n = plan["arches"]
    low, z = plan["base"]["top"] - 0.05, (n["spring"], n["crown"])
    starts = [("south", n["first"] + k * n["pitch"]) for k in range(n["count"])]
    starts.append(("east", n["east"]))
    return [(side, segment(a, a + n["wide"], low, *z)) for side, a in starts]


def walls(plan):
    """The box with its arches and doors, the base of blocks and the flat band under the roof."""
    w, base, band = plan["walls"], plan["base"], plan["band"]
    ring = ring_of(plan)
    body = Outline(ring, (w["foot"], w["rim"]), NAMES)
    for side, outline in arches(plan):
        body.inlay(side, [Piece(outline, plan["arches"]["deep"], "wall")], outline)
    gaps = []
    for d in plan["doors"]:
        (a0, a1), z = d["at"], d["z"]
        flip = {"north": w["s"][1], "west": w["u"][1]}.get(d["side"])
        ends = (a0, a1) if flip is None else (flip - a1, flip - a0)
        gaps.append((NAMES[d["side"]], ends[0] - 0.03, ends[1] + 0.03))
        leaf(body, d, z)
    e, t = base["out"], base["top"]
    low = w["foot"] + 0.05
    profile = [(-0.09, low), (e, low), (e, t - 0.02), (0.0, t), (-0.09, t)]
    b0, b1 = band["z"]
    return merged(
        body.faces("wall", "deck", w["wide"], w["deck"]),
        {"block": course(ring, profile, gaps)},
        {
            "wall": blocks.loop(
                ring, [(-0.05, b0), (band["out"], b0), (band["out"], b1), (-0.05, b1)]
            )
        },
    )


def leaf(body, d, z):
    """A door of one or two leaves, each with a pane, in its frame; only its opening where nobody
    saw the door (`doors` fills it)."""
    if not d["seen"]:
        body.patch(d["side"], d["at"], z, 0.12, "wall")
        return
    (p0, p1), n = d["at"], d["leaves"]
    body.patch(d["side"], (p0, p1), z, 0.08, "post")
    wide = (p1 - p0 - 0.12) / n
    for i in range(n):
        a, b = p0 + 0.06 + i * wide + 0.01, p0 + 0.06 + (i + 1) * wide - 0.01
        body.patch(d["side"], (a, b), (z[0] + 0.02, z[1] - 0.06), 0.11, "door")
        if d.get("glazed"):
            body.patch(d["side"], (a + 0.13, b - 0.13), (z[0] + 1.0, z[1] - 0.2), 0.135, "glass")


def doors(plan):
    """The doors that nobody saw, as solids of their own in their openings: frame and leaf."""
    ring, out = ring_of(plan), {"post": [], "door": []}
    for d in (d for d in plan["doors"] if not d["seen"]):
        line, (a0, a1), (z0, z1) = blocks.side(ring, NAMES[d["side"]])[0], d["at"], d["z"]
        flip = plan["walls"]["s" if d["side"] == "north" else "u"][1]

        def slab(x, o, h, line=line, flip=flip):
            section = [(o[0], h[0]), (o[1], h[0]), (o[1], h[1]), (o[0], h[1])]
            return blocks.strip([line.at(flip - x[1]), line.at(flip - x[0])], section)

        out["post"] += slab((a0 - 0.02, a1 + 0.02), (-0.14, -0.08), (z0 - 0.02, z1 + 0.02))
        out["door"] += slab((a0 + 0.07, a1 - 0.07), (-0.1, -0.05), (z0 + 0.02, z1 - 0.07))
    return out


def lamps(plan):
    """Dark lamps on the wall, each with its lens below."""
    ring, n = ring_of(plan), plan["lamps"]
    out = {"dark": [], "lens": []}
    for side, a in n["at"]:
        line = blocks.side(ring, NAMES[side])[0]
        half, z = n["wide"] / 2, n["level"]

        def slab(what, x, o, h, line=line):
            section = [(o[0], h[0]), (o[1], h[0]), (o[1], h[1]), (o[0], h[1])]
            ends = [line.at(v) for v in x]
            out[what].extend(blocks.strip(ends, section))

        slab("dark", (a - half, a + half), (-0.02, 0.05), (z - 0.17, z + 0.17))
        slab("dark", (a - half + 0.02, a + half - 0.02), (0.03, 0.17), (z + 0.03, z + 0.15))
        slab("lens", (a - half + 0.035, a + half - 0.035), (0.045, 0.14), (z - 0.05, z + 0.04))
    return out


def roof(plan):
    """The edge, the louvred screen and its machines, the vents and the drains."""
    ring, e, out = ring_of(plan), plan["edge"], {}
    out["edge"] = flatroof.coping(ring, e["wide"], e["out"], e["z"])
    n, deck = plan["screen"], plan["walls"]["deck"]
    (s0, s1), (u0, u1), (z0, z1) = n["s"], n["u"], n["z"]
    round_ = [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]
    pitch, t = (z1 - z0) / n["blades"], 0.025
    blades = []
    for k in range(n["blades"]):
        low = z0 + k * pitch
        # a blade leans out at its foot; the next one covers its upper edge
        section = [
            (0.0, low),
            (t, low),
            (t - 0.05, low + 1.08 * pitch),
            (-0.05, low + 1.08 * pitch),
        ]
        blades += blocks.loop(round_, section)
    out["screen"] = blades
    for i, (s, u) in enumerate(round_):  # a cover round each corner, over the ends of the blades
        before, after = round_[i - 1], round_[(i + 1) % 4]
        ends = [
            tuple(
                c + n["cover"] * (d - c) / math.dist((s, u), p)
                for c, d in zip((s, u), p, strict=True)
            )
            for p in (before, after)
        ]
        section = [(0.03, z0 - 0.03), (0.05, z0 - 0.03), (0.05, z1 + 0.02), (0.03, z1 + 0.02)]
        out["screen"] += blocks.strip([ends[0], (s, u), ends[1]], section)
    for s in (s0, s1):
        for u in (u0, u1):
            x = 0.09 if s == s0 else -0.09
            y = 0.09 if u == u0 else -0.09
            out["screen"] += blocks.box(
                sorted((s + x, s + 1.9 * x)), sorted((u + y, u + 1.9 * y)), (deck - 0.03, z1 - 0.06)
            )
    for s, u, top in plan["units"]:
        for key, faces in flatroof.unit(s, u, (deck, top)).items():
            out.setdefault(key, []).extend(faces)
    for s, u, top in plan["boxes"]:
        out["unit"] += blocks.box(s, u, (deck - 0.03, top))
    for s, u in plan["drains"]:
        skin, ends = blocks.turned(
            (s, u), [(0.17, deck - 0.03), (0.17, deck + 0.05), (0.1, deck + 0.13)], 10
        )
        out["dark"] += [*skin, *ends]
    for s, u, top, radius in plan["vents"]:
        out["screen"] += flatroof.vent((s, u), deck, top, radius)
    for s, u, top in plan["bends"]:
        path = [(s, u, deck - 0.03), (s, u, top), (s + 0.3, u, top), (s + 0.3, u, top - 0.3)]
        skin, ends = pipe(rounded(path, 0.13), 0.1, 8)
        out["screen"] += [*skin, *ends]
    return out


def hoods(plan, known):
    ring, made = ring_of(plan), []
    for n in plan["hoods"]:
        if n["seen"] == known:
            line = hood.wall_line(ring, NAMES[n["side"]])
            made += [hood.shell(line, n), hood.posts(line, n)]
    return merged(*made)


def parts(plan):
    """[(name suffix, [(material key, faces), ...], rods), ...]"""
    made = [
        ("_walls", walls(plan)),
        ("_lamps", lamps(plan)),
        ("_roof", roof(plan)),
        ("_east_hood", hoods(plan, True)),
        ("_north_and_west_doors_UNVERIFIED", doors(plan)),
        ("_north_and_west_hoods_UNVERIFIED", hoods(plan, False)),
    ]
    return [(label, list(faces.items()), []) for label, faces in made]
