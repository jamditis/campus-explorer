"""The tower with the name: a square shaft with the same three windows a storey on each face, two
storeys and two in one raised surround, an open belvedere behind dark red rails, and a wide flat
roof. Pure; the frame's s runs north, u west, and all four faces are alike but for what other
buildings cover."""

from facade import blocks, masonry, sashes, serifs
from facade.outline import Outline
from facade.relief import Patch

SIDES = {"east": 0, "north": 1, "west": 2, "south": 3}


def parts(plan):
    shaft, rails = _shaft(plan), _rails(plan)
    n, (line, _) = plan["sign"], blocks.side(_ring(plan), SIDES[plan["sign"]["side"]])
    a = sorted(plan["s"][1] - s for s in n["at"])
    sign = serifs.word(line, n["text"], a, n["z"], n["off"])
    return [("_shaft", shaft, []), ("_belvedere", _belvedere(plan), []), ("_roof", _roof(plan), []),
            ("_rails", rails, []), ("_name", [("letter", sign)], [])]  # fmt: skip


def _ring(plan, out=0.0):
    (s0, s1), (u0, u1) = plan["s"], plan["u"]
    return [(s0 - out, u0 - out), (s1 + out, u0 - out), (s1 + out, u1 + out), (s0 - out, u1 + out)]


def _shaft(plan):
    ring, floor = _ring(plan), plan["belvedere"]["z"][0]
    body = Outline(ring, (plan["foot"], floor), SIDES)
    g = plan["window"]
    for name, k in SIDES.items():
        _, long = blocks.side(ring, k)
        body.patches[name] = [Patch(0.0, long, plan["foot"], plan["tan"], 0.0, "tan")]
        face = plan["faces"].get(name, {})
        for i in face.get("columns", ()):
            off, kind = plan["columns"][i]
            openings = sashes.lights(kind, long / 2 + off, g["kinds"])
            for pair in plan["surround"]["pairs"]:
                body.patches[name] += _pair(openings, pair, plan["surround"], g)
        for low, tall, columns in face.get("base", ()):
            for i in columns:
                off, kind = plan["columns"][i]
                openings = sashes.lights(kind, long / 2 + off, g["kinds"])
                body.patches[name] += sashes.patches(
                    openings, (low, low + tall), g, near=True, what="tan"
                )
    out = [*body.faces("wall", "roof", 0.0).items()]
    for form, z in plan["belts"]:
        out.append(("wall", blocks.loop(ring, [(o, z + h) for o, h in plan["profiles"][form]])))
    e, w = plan["joint"]["proud"], plan["joint"]["wide"]
    for z in plan["joints"]:
        out.append(("joint", blocks.loop(ring, [(-0.03, z), (e, z), (e, z + w), (-0.03, z + w)])))
    return out


def _pair(openings, pair, n, g):
    """The windows of two storeys in one raised surround, with a sunk field between them."""
    a0, a1 = openings[0][0][0], openings[-1][0][1]
    (low, high), w, e = pair, n["wide"], n["edge"]
    z0, z1 = low - n["under"], high + g["tall"] + n["over"]
    out = [Patch(a0 - w, a1 + w, z0, z1, -n["out"], "wall")]
    out.append(Patch(a0 - e, a1 + e, low + g["tall"] + e, high - n["sill"], 0.0, "wall"))
    for z in pair:
        out.append(Patch(a0 - e, a1 + e, z - n["sill"], z, -n["sill_out"], "wall"))
        out += sashes.patches(openings, (z, z + g["tall"]), g, near=True, trim=False)
    return out


def _openings(plan, long):
    return [
        (long / 2 + off - half, long / 2 + off + half)
        for off, half in plan["belvedere"]["openings"]
    ]


def _belvedere(plan):
    """The piers between the openings, the wall over them and the boards of the ceiling."""
    b, ring = plan["belvedere"], _ring(plan)
    (z0, z1), t = b["z"], b["thick"]
    piers = []
    for k in range(4):
        line, long = blocks.side(ring, k)
        gaps = _openings(plan, long)
        # the first pier takes the corner, the last one stops at the next wall's
        ends = [(0.0, gaps[0][0]), *((p[1], q[0]) for p, q in zip(gaps, gaps[1:], strict=False))]
        ends.append((gaps[-1][1], long - t))
        for a in ends:
            piers += masonry.block(line, a, (0.0, t), (z0 - 0.02, z1 + 0.02))
    over = blocks.box(plan["s"], plan["u"], (z1, plan["roof"]["z"][0] + 0.02))
    top = [f for f in over if all(abs(p[2] - z1) < 1e-6 for p in f)]
    sill = []
    for k in range(4):
        line, long = blocks.side(ring, k)
        for a0, a1 in _openings(plan, long):
            sill += masonry.block(
                line, (a0 - 0.02, a1 + 0.02), (-0.05, t + 0.03), (z0 - 0.03, z0 + 0.05)
            )
    return [
        ("wall", piers),
        ("wall", [f for f in over if f not in top]),
        ("board", top),
        ("coping", sill),
    ]


def _rails(plan):
    """A dark red rail of upright bars in each opening."""
    b, r, ring, out = plan["belvedere"], plan["rail"], _ring(plan), []
    z0 = b["z"][0] + 0.05
    for k in range(4):
        line, long = blocks.side(ring, k)
        for a0, a1 in _openings(plan, long):
            d = (b["thick"] / 2 - 0.02, b["thick"] / 2 + 0.02)
            for low, high in ((r["top"] - 0.045, r["top"]), (z0 + 0.08, z0 + 0.115)):
                out += masonry.block(line, (a0 - 0.01, a1 + 0.01), d, (low, high))
            n = max(2, round((a1 - a0) / r["step"]))
            for i in range(1, n):
                a, h, m = a0 + i * (a1 - a0) / n, r["bar"] / 2, sum(d) / 2
                out += upright(line, a, m, h, (z0 + 0.11, r["top"] - 0.04))
    return [("rail", out)]


def upright(line, a, d, h, z):
    """A thin upright bar whose ends lie inside the rails."""
    ring = [
        line.at(a - h, d + h),
        line.at(a - h, d - h),
        line.at(a + h, d - h),
        line.at(a + h, d + h),
    ]
    return masonry.prism(ring, *z)


def _roof(plan):
    r = plan["roof"]
    (s0, s1), (u0, u1), (z0, z1) = r["s"], r["u"], r["z"]
    ring = [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]
    mid, step, rise = z0 + r["lower"], r["step"], r["rise"]
    inner = [
        (s0 + step, u0 + step),
        (s1 - step, u0 + step),
        (s1 - step, u1 - step),
        (s0 + step, u1 - step),
    ]

    def band(low, high, h0, h1):
        return [
            [(*low[i], h0), (*low[(i + 1) % 4], h0), (*high[(i + 1) % 4], h1), (*high[i], h1)]
            for i in range(4)
        ]

    red = [*band(inner, inner, z0, mid), *band(inner, ring, mid, mid), *band(ring, ring, mid, z1)]
    lip = [
        (s0 + 0.15, u0 + 0.15),
        (s1 - 0.15, u0 + 0.15),
        (s1 - 0.15, u1 - 0.15),
        (s0 + 0.15, u1 - 0.15),
    ]
    red += band(ring, lip, z1, z1 + 0.02)
    m = ((s0 + s1) / 2, (u0 + u1) / 2, z1 + rise)
    white = [[(*lip[i], z1 + 0.02), (*lip[(i + 1) % 4], z1 + 0.02), m] for i in range(4)]
    under = [[(*p, z0) for p in reversed(inner)]]
    return [("red", red), ("red_soffit", under), ("coping", white)]
