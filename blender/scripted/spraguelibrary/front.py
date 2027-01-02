"""What stands before the south side: a raised brick front with a wide flat arch, a green sheet
band with the name and a shallow bay of glass under it, green sheet sides behind that rise over
the roof, and a low wing on either side. South and up as in south.py. Pure.
"""

import math

from facade.carved import shell
from facade.lines import Line
from facade.masonry import block, prism
from facade.mass import upright

from .plain import Front, rooms, split

SOUTH = Line((0.0, 0.0), 270)  # along it `a` is -u, `d` goes north


def curve(u, spring, crown, less=0.0, parts=24):
    """The flat arch from left to right as seen from outside, (a, z), `less` inside its line."""
    half, rise = (u[1] - u[0]) / 2, crown - spring
    r = (half * half + rise * rise) / (2 * rise)
    mid, top, r = -(u[0] + u[1]) / 2, crown - r, r - less
    turn = math.asin((half - less) / r)
    return [
        (mid + r * math.sin(turn * k), top + r * math.cos(turn * k))
        for k in (2 * i / parts - 1 for i in range(parts + 1))
    ]


def arched(plan):
    """The brick front round its arch, the dark green lining in it, and the glass."""
    b, g, s = plan["block"], plan["arch"], plan["s"]
    foot, top = plan["sill"]["z"][1], b["coping"][0]
    bow = curve(g["u"], g["spring"], g["crown"])
    left, right = bow[0][0], bow[-1][0]
    ring = [(-b["u"][1], foot), (left, foot), *bow, (right, foot), (-b["u"][0], foot)]
    ring += [(-b["u"][0], top), (-b["u"][1], top)]
    out = {"buff": upright(SOUTH, ring, (s, s + g["wall"]))}
    near, thick, far = g["lining"]
    inner = curve(g["u"], g["spring"], g["crown"], thick)
    z = plan["band"]["z"][0] - 0.016
    outer = curve(g["u"], g["spring"], g["crown"], -0.03)
    rim = [(outer[-1][0], z), *outer[::-1], (outer[0][0], z)]
    ring = [(inner[0][0], z), *inner, (inner[-1][0], z), *rim]
    out["reveal"] = upright(SOUTH, ring, (s + near, s + far))
    at, low = s + g["glass"], plan["band"]["z"][1] - 0.1
    wide = curve(g["u"], g["spring"], g["crown"], thick - 0.02)
    pane = [(wide[0][0], low), (wide[-1][0], low), *wide[::-1]]
    out["glass"] = upright(SOUTH, pane, (at, at + 0.05))
    # the bars of the arched glass, cut by the curve
    half, mid = g["post"] / 2, -(g["u"][0] + g["u"][1]) / 2
    bars = []

    def head(a):
        for (a0, z0), (a1, z1) in zip(wide, wide[1:], strict=False):
            if a0 <= a <= a1:
                return z0 + (z1 - z0) * (a - a0) / (a1 - a0)
        return wide[0][1]

    d = (at - 0.09, at + 0.02)
    for k in range(-5, 6):
        a, b_ = mid + k * g["pitch"] - half, mid + k * g["pitch"] + half
        ring = [(a, low + 0.03), (b_, low + 0.03), (b_, head(b_)), (a, head(a))]
        bars += upright(SOUTH, ring, d)
    for r in g["rails"]:
        reach = [a for a, z in curve(g["u"], g["spring"], g["crown"], thick - 0.02, 200) if z > r]
        ends = (reach[0], reach[-1]) if r > g["spring"] else (wide[0][0], wide[-1][0])
        ups = [mid + k * g["pitch"] for k in range(-5, 6)]
        stops = [ends[0] - half, *(a for a in ups if ends[0] < a < ends[1]), ends[1] + half]
        for a, b_ in zip(stops, stops[1:], strict=False):
            bars += block(SOUTH, (a + half, b_ - half), d, (r - half, r + half))
    out["frame"] = bars
    return out


def bay(plan):
    """The shallow bay of glass under the green band: two wings that come forward to a pair of pale
    posts, and a round brick column before the glass in the gap between them."""
    b, s = plan["bay"], plan["s"]
    mid = sum(plan["arch"]["u"]) / 2
    (u0, d0), (u1, d1) = b["wing"]
    z = (b["foot"] - 0.02, b["head"] + 0.02)
    out = {"glass": [], "frame": [], "mint": []}
    half, thick = b["post"] / 2, 0.05
    for side in (1, -1):  # the west wing as measured, the east one its mirror image

        def spot(u, d, side=side):
            return s + d, (u if side > 0 else 2 * mid - u)

        run = math.dist((u0, d0), (u1, d1))

        def along(t, off, spot=spot, run=run):
            """A point `t` along the wing from the jamb and `off` before its glass."""
            e = ((u1 - u0) / run, (d1 - d0) / run)
            return spot(u0 + e[0] * t + e[1] * off, d0 + e[1] * t - e[0] * -off)

        def bar(t0, t1, near, far, z, key, along=along, side=side):
            ring = [along(t0, near), along(t1, near), along(t1, far), along(t0, far)]
            area = sum(
                p[0] * q[1] - q[0] * p[1] for p, q in zip(ring, ring[1:] + ring[:1], strict=True)
            )
            out[key].extend(prism(ring if area > 0 else ring[::-1], *z))

        bar(-0.03, run + 0.05, 0.0, -thick, z, "glass")
        stops = [0.03, *b["posts"], run - 0.06]
        for t in stops:
            bar(t - half, t + half, 0.05, -0.02, (z[0] - 0.015, z[1] + 0.015), "frame")
        rails = [b["foot"] + half, *b["rails"], b["head"] - half]
        for t, v in zip(stops, stops[1:], strict=False):
            for r in rails:
                bar(t + half, v - half, 0.05, -0.02, (r - half, r + half), "frame")
        edge, near, far = u1 - b["mint"], d1 - 0.03, d1 + b["mint_deep"]
        ring = [spot(u, d) for u, d in ((u1, near), (edge, near), (edge, far), (u1, far))]
        out["mint"] += prism(ring if side > 0 else ring[::-1], z[0] - 0.03, z[1] + 0.03)
    # behind the column: glass that stands back, with the rails of the wings
    gap = ((s + b["back"] - 0.05, s + b["back"] + 0.05), (2 * mid - u1 - 0.3, u1 + 0.3))
    behind = [(*gap, z, "glass")]
    for r in b["rails"]:
        at = (s + b["back"] - 0.08, s + b["back"])
        behind.append((at, (gap[1][0] + 0.01, gap[1][1] - 0.01), (r - half, r + half), "frame"))
    for key, faces in shell(behind).items():
        out[key] += faces
    c = b["column"]
    ring = [
        (s + c["deep"] + c["radius"] * math.cos(t), c["u"] + c["radius"] * math.sin(t))
        for t in (2 * math.pi * k / 28 for k in range(28))
    ]
    faces = prism(ring, b["foot"] - 0.065, b["head"] + 0.065)
    out["round column"], out["column"] = faces[:-2], faces[-2:]
    return out


def body(plan):
    """All that is square: base, sill, wings, the core behind the glass and the green sides."""
    b, s, foot, back = plan["block"], plan["s"], plan["foot"], plan["back"]
    h, z_ = b["body"], plan["sill"]["z"]
    south = Front("south", s)
    out = []
    # the core: under the bay's floor, behind its glass, over the green band
    out.append(((s, back), b["u"], (foot, z_[1]), "buff"))
    out.append(((s, back), b["u"], (foot, plan["base_top"]), "base"))
    out.append(((s, s + 0.5), plan["arch"]["u"], (foot, z_[0]), "base"))
    out.append(((s - plan["sill"]["out"], s + 1.2), plan["arch"]["u"], z_, "base"))
    core = (h["u"][0] + 0.35, h["u"][1] - 0.35)
    out.append(((s + plan["bay"]["back"], back), core, (z_[1], h["coping"][0]), "dark"))
    for u in ((b["u"][0], plan["arch"]["u"][0]), (plan["arch"]["u"][1], b["u"][1])):
        out.append(((s + plan["arch"]["wall"], back), u, (z_[1], h["foot"]), "buff"))
    e, (z0, z1) = plan["band"], plan["band"]["z"]
    out.append(((s + e["deep"], back), plan["arch"]["u"], (z0, z1), "green"))
    pitch, wide, high = e["seam"]
    mid = sum(plan["arch"]["u"]) / 2
    for k in range(-5, 6):
        u = mid + k * pitch
        spot = (u - wide / 2, u + wide / 2)
        out.append(((s + e["deep"] - high, s + e["deep"]), spot, (z0, z1), "green"))
    out += raised(plan)
    out += [b for w in plan["wings"] for b in wing(plan, w, south)[0]]
    out += rooms(plan)
    for w in plan["wings"]:
        out += wing(plan, w, south)[1]
    return out


def raised(plan):
    """The part over the wings and the main roof: brick returns, then green sheet sides with a
    window on each, and the two copings."""
    b, s = plan["block"], plan["s"]
    h, (c0, c1) = b["body"], b["coping"]
    out = []
    low, top = h["foot"], h["coping"][0]
    inner = (h["u"][0] + 0.3, h["u"][1] - 0.3)
    for u in ((b["u"][0], b["u"][0] + 0.6), (b["u"][1] - 0.6, b["u"][1])):
        out.append(((s + plan["arch"]["wall"], plan["return"]), u, (low - 1, c0), "buff"))
    out.append(((s + 0.33, h["s"]), inner, (145.6, top), "green"))
    out.append(((plan["return"], h["s"]), h["u"], (low, top), "green"))
    z0, z1 = h["window"]
    for way, u in (("east", h["u"][0]), ("west", h["u"][1])):
        f = Front(way, u)
        n = round((h["s"] - plan["return"]) / h["pitch"])
        for k in range(1, n):
            v = plan["return"] + (h["s"] - plan["return"]) * k / n
            out.append(f.box((v - 0.012, v + 0.012), (-0.02, 0.1), (z1 + 0.03, top), "green"))
        out.append(
            f.box((plan["return"], -0.7), (-0.02, 0.1), (h["seam"] - 0.015, h["seam"] + 0.015),
                  "green")
        )  # fmt: skip
        ends = (plan["return"] + 0.06, -0.8)
        out.append(f.box(ends, (-0.1, 0.25), (z0, z1), None))
        out.append(f.box(ends, (0.14, 0.25), (z0, z1), "glass"))
        middle, third = sum(ends) / 2, (ends[1] - ends[0]) / 4
        out.append(f.box((middle - 0.045, middle + 0.045), (0.12, 0.25), (z0, z1), "taupe"))
        for v in (ends[0] + 0.025, middle - third, middle + third, ends[1] - 0.025):
            out.append(f.box((v - 0.025, v + 0.025), (0.1, 0.25), (z0, z1), "frame"))
        step = (z1 - z0) / 3
        for z in (z0 + 0.025, z0 + step, z0 + 2 * step, z1 - 0.025):
            for a in ((ends[0], middle - 0.045), (middle + 0.045, ends[1])):
                out.append(f.box(a, (0.1, 0.25), (z - 0.025, z + 0.025), "frame"))
    # copings, the lower ones round the green part and the higher one on the brick front
    o, wall, (t0, t1) = h["out"], 0.3, h["coping"]
    (u0, u1), s0 = h["u"], plan["return"]
    for a, u in (
        ((s0, h["s"] + o), (u0 - o, u0 + wall)),
        ((s0, h["s"] + o), (u1 - wall, u1 + o)),
        ((h["s"] - wall, h["s"] + o), (u0 - o, u1 + o)),
    ):
        out.append((a, u, (t0, t1), "coping"))
    deck = ((s + 0.3, h["s"] - wall), (u0 + wall, u1 - wall))
    out.append((*deck, (t0, b["roof"]), "bright_roof"))
    out.append(((s + plan["arch"]["wall"], s0), b["u"], (t0 - 0.2, c0), "buff"))
    out.append(((s - 0.02, s0 + 0.02), (b["u"][0] - 0.02, b["u"][1] + 0.02), (c0, c1), "coping"))
    # the roof's white membrane over both, up to a narrow rim
    e = 0.04
    for a, u in (
        ((s0 + 0.02, h["s"] - e), (u0 + e, u0 + wall + 0.01)),
        ((s0 + 0.02, h["s"] - e), (u1 - wall - 0.01, u1 - e)),
        ((h["s"] - wall - 0.01, h["s"] - e), (u0 + e, u1 - e)),
    ):
        out.append((a, u, (b["roof"], t1), "bright_roof"))
    out.append(((s + e, s0 - e), (b["u"][0] + e, b["u"][1] - e), (c1 - 0.1, c1), "bright_roof"))
    # the soldier course that carries the arch on either side
    z = tuple(b["band"]["z"])
    for u in ((b["u"][0], plan["arch"]["u"][0]), (plan["arch"]["u"][1], b["u"][1])):
        out.append(((s - 0.016, s), u, z, "course"))
    return out


def wing(plan, w, south):
    """A low wing: brick front and return; then a window, and a side of glass and sheet behind."""
    v, s, foot, back = plan["wing"], plan["s"], plan["foot"], plan["back"]
    (u0, u1), n = w["u"], w["inner"]
    east = u0 < plan["block"]["u"][0]
    outer = u0 if east else u1
    c0, c1 = v["coping"]
    out = [((s, plan["return"]), (u0, u1), (foot, c0), "buff")]
    inside = (n, u1) if east else (u0, n)
    side = v["side"]
    out.append(((plan["return"], back), inside, (foot, side["coping"][0]), "buff"))
    out.append(((s, plan["return"]), (u0, u1), (foot, plan["base_top"]), "base"))
    out.append(((plan["return"], back), inside, (foot, plan["base_top"]), "base"))
    solid, out = out, []
    # the side
    f = Front("east" if east else "west", n)
    ends = (plan["return"], -0.75)
    out.append(f.box(ends, (0, 0.1), side["mint"], "mint"))
    out.append(f.box(ends, (0, 0.1), side["green"], "green"))
    z0, z1 = side["glass"]
    out.append(f.box((ends[0], ends[1]), (-0.1, 0.12), (z0, z1), None))
    out.append(f.box(ends, (0.06, 0.12), (z0, z1), "glass"))
    m = sum(ends) / 2
    for a in ((ends[0], ends[0] + 0.05), (m - 0.04, m + 0.04), (ends[1] - 0.05, ends[1])):
        out.append(f.box(a, (0.02, 0.12), (z0, z1), "frame"))
    for z in ((z0, z0 + 0.05), (139.57, 139.62), (z1 - 0.05, z1)):
        out.append(f.box(ends, (0.02, 0.12), z, "frame"))
    # copings and roof
    rim = (n - 0.03, n + 0.3) if east else (n - 0.3, n + 0.03)
    out.append(((plan["return"], back), inside, (v["roof"] - 0.25, v["roof"]), "bright_roof"))
    out.append(((plan["return"], back), rim, tuple(side["coping"]), "coping"))
    edge = (outer - 0.02, u1) if east else (u0, outer + 0.02)
    out.append(((s - 0.02, plan["return"] + 0.02), edge, (c0, c1), "coping"))
    # the window in the front
    g = v["window"]
    (z0, z1), a = g["z"], w["window"]
    deep = g["pane"] + 0.08
    out.append(south.box(a, (-0.1, v["wall"]), (z0, z1), None))
    out.append(south.box(a, (g["pane"], deep), (z0, z1), "glass"))
    m, half, e = sum(a) / 2, g["mullion"] / 2, g["bar"]
    out.append(south.box((m - half, m + half), (g["frame"] + 0.02, deep), (z0, z1), "taupe"))
    for lo, hi in ((a[0], m - half), (m + half, a[1])):
        for x in ((lo, lo + e), (hi - e, hi)):
            out.append(south.box(x, (g["frame"], deep), (z0, z1), "frame"))
        for z in ((z0, z0 + e), (g["rail"] - e / 2, g["rail"] + e / 2), (z1 - e, z1)):
            out.append(south.box((lo, hi), (g["frame"], deep), z, "frame"))
    out.append(south.box((a[0] - 0.06, a[1] + 0.06), (-0.04, 0.05), g["ledge"], "course"))
    return solid, out


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    return [
        *split(body(plan), plan["zones"], "_body"),
        ("_arch", list(arched(plan).items()), []),
        ("_bay", list(bay(plan).items()), []),
    ]
