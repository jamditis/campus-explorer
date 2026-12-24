"""The roofs of Bond House: shingled gables that run into one another, the boxed cornice with its
short returns, flat roofs over the rear block and the bay, chimneys and downspouts. Pure; faces are
rings of (s, u, z) that look out.
"""

from facade import blocks
from facade.gables import rake, sheet
from facade.lines import Line, grown
from facade.lowroof import pipe, rounded

from .joinery import CORNICE, merge


def slopes(ridge, falls, low, along, across="u"):
    """The two planes of a gable roof: its `ridge` (place, z), its slope on either side, the height
    or the places at which they end, and what it runs `along`."""
    (m, z), (k0, k1) = ridge, falls
    a0, a1 = low if isinstance(low, list | tuple) else (m - (z - low) / k0, m + (z - low) / k1)
    c0, c1 = along
    near = [(c0, a0, z - k0 * (m - a0)), (c1, a0, z - k0 * (m - a0)), (c1, m, z), (c0, m, z)]
    far = [(c0, m, z), (c1, m, z), (c1, a1, z - k1 * (a1 - m)), (c0, a1, z - k1 * (a1 - m))]
    if across == "s":  # the ridge runs along u
        return [[(b, a, h) for a, b, h in reversed(ring)] for ring in (near, far)]
    return [near, far]


def shingles(plan):
    t, m, f, r, w = (plan[k] for k in ("sheet", "main", "front", "rear", "small"))
    tops = [
        slopes(m["ridge"], (m["fall"],) * 2, m["u"], m["s"]),
        slopes(f["ridge"], (f["fall"],) * 2, f["low"], f["u"], "s"),
        slopes(r["ridge"], r["falls"], r["eave"], r["s"]),
        slopes(w["ridge"], (w["fall"],) * 2, r["eave"], w["u"], "s"),
    ]
    return [face for pair in tops for face in sheet(pair, t)]


# the shingles on the level cornices, a little behind their edge
TOP = [(-0.1, 0.0), (0.53, 0.0), (0.53, 0.012), (-0.1, 0.03)]


def front_cornice(plan):
    """The level cornice at both corners of the front, the shingles on it and the climbing one."""
    m, f = plan["main"], plan["front"]
    (s0, s1, u0, _), (a, b) = m["wall"], f["short"]
    left = [(s0 + 0.3, u0 + 0.35), (s0, u0 + 0.35), (s0, u0), (a, u0), (a, u0 + 0.3)]
    right = [(b, u0 + 0.3), (b, u0), (s1, u0), (s1, u0 + 0.35), (s1 - 0.3, u0 + 0.35)]
    faces = [f for p in (left, right) for f in blocks.strip(p, CORNICE, [m["eave"]] * 5)]
    tops = [f for p in (left, right) for f in blocks.strip(p, TOP, [m["eave"]] * 5)]
    apex = f["ridge"][0], f["ridge"][1] - plan["sheet"]
    return faces + rake(Line((0.0, u0), 0), apex, f["fall"], m["eave"] - 0.005, CORNICE), tops


def other_cornices(plan):
    m, f, r, w, flat, bay = (plan[k] for k in ("main", "front", "rear", "small", "flat", "bay"))
    t = plan["sheet"]
    (s0, s1, _, u1), (r0, r1, v0, v1), (_, q1, q2, q3) = m["wall"], r["wall"], flat["wall"]
    z, back, low = m["eave"], m["eave_back"], r["eave"]

    tops = []

    def level(points, top, shingled=True):
        if shingled:
            tops.extend(blocks.strip(points, TOP, [top] * len(points)))
        return blocks.strip(points, CORNICE, [top] * len(points))

    faces = level([(s1 - 0.3, u1 - 0.35), (s1, u1 - 0.35), (s1, u1), (q1 - 0.1, u1)], back)
    faces += level([(r0 + 0.3, v0 + 0.38), (r0, v0 + 0.38), (r0, v0), (s0 + 0.1, v0)], low)
    faces += level(
        [(r1 - 0.3, v1 - 0.35), (r1, v1 - 0.35), (r1, v1), (r0, v1), (r0, v1 - 0.35),
         (r0 + 0.3, v1 - 0.35)],
        low,
    )  # fmt: skip
    faces += level(
        [(q1, q2 + 0.1), (q1, q3), (r1 + 0.46, q3), (r1 + 0.46, q3 - 0.3)], flat["eave"], False
    )
    faces += level(bay["ring"], bay["eave"], False)
    # the cornices that climb the gables: south, north, west, and those of the rear wing
    a, h = m["ridge"][0], m["ridge"][1] - t
    faces += rake(Line((s0, u1), 270), (u1 - a, h), m["fall"], (low - 0.005, z - 0.005), CORNICE)
    faces += rake(Line((s1, 0.0), 90), (a, h), m["fall"], (z - 0.005, back - 0.005), CORNICE)
    a, h = f["ridge"][0], f["ridge"][1] - t
    west = Line((s1, f["back_wall"]), 180)
    faces += rake(west, (s1 - a, h), f["fall"], (back + 0.05, 130.2), CORNICE)
    a, h = r["ridge"][0], r["ridge"][1] - t
    faces += rake(Line((r0, v1), 270), (v1 - a, h), r["falls"][::-1], low - 0.005, CORNICE)
    faces += rake(Line((r1, 0.0), 90), (a, h), r["falls"], (129.8, low - 0.005), CORNICE)
    a, h = w["ridge"][0], w["ridge"][1] - t
    faces += rake(Line((s1, v1), 180), (s1 - a, h), w["fall"], low - 0.005, CORNICE)
    return {"trim": faces, "shingle": tops}


def lids(plan):
    """The dark flat roofs inside the pale edge of their cornices."""
    (q0, q1, q2, q3), bay = plan["flat"]["wall"], plan["bay"]
    z = plan["flat"]["eave"]
    faces = blocks.box((q0 - 0.08, q1 + 0.42), (q2, q3 + 0.42), (z - 0.05, z + 0.03))
    ring = grown(bay["ring"], 0.4)
    a, b = ([(*p, bay["eave"] + h) for p in ring] for h in (-0.05, 0.03))
    n = len(ring)
    ends = ([a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]] for i in range(n))
    return {"membrane": faces, "lead": [a[::-1], b, *ends]}


def chimney(c):
    (s0, s1), (u0, u1), (z0, z1) = c["s"], c["u"], c["z"]
    ring = [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]
    faces = blocks.box((s0, s1), (u0, u1), (z0, z1 - 0.05))
    # three courses that stand out under the top, as on the chimneys of 1978
    for low, high, out in ((-0.42, -0.36, 0.03), (-0.30, -0.24, 0.03), (-0.17, 0.0, 0.045)):
        band = [(-0.06, z1 + low), (out, z1 + low), (out, z1 + high), (-0.06, z1 + high)]
        faces += blocks.loop(ring, band)
    return {
        "brick": faces,
        "dark": blocks.box((s0 + 0.05, s1 - 0.05), (u0 + 0.05, u1 - 0.05), (z1 - 0.06, z1 - 0.03)),
    }


def parts(plan):
    spouts = []
    for points in plan["spouts"]:
        skin, ends = pipe(rounded([tuple(p) for p in points]), 0.036, 8)
        spouts += [("round trim", skin), ("trim", ends)]
    trim, tops = front_cornice(plan)
    shown = {"shingle": [*shingles(plan), *tops], "trim": trim, **lids(plan)}
    *seen, last = (chimney(c) for c in plan["chimneys"])
    pots = merge(*seen)
    return [
        ("", [*shown.items(), *spouts], []),
        ("_chimneys", list(pots.items()), []),
        ("_rear_chimney_UNVERIFIED", list(last.items()), []),
        ("_other_cornices_UNVERIFIED", list(other_cornices(plan).items()), []),
    ]
