"""The Student Center's glass box on its beige wall, the outside stairs at both ends and the doors
they lead to. Pure; `parts` as in panzercenter/front.py, the numbers are in box.json."""

from itertools import product

from facade import blocks
from facade.mass import Mass, extruded

from .shapes import EAST, NORTH, SOUTH, bars, glazed, mirrored, places


def _glass(p):
    b, g = p["glass"], p["glass"]["g"]
    m = Mass(b["s"], b["u"], b["z"])
    posts = [b["middle"] + (k + 0.5) * b["bay"] for k in range(-5, 5)]
    rows = b["rows"]
    for side in (EAST, SOUTH, NORTH):
        across = side != EAST
        ends = b["s"] if across else b["u"]
        low, high = (b["side_corner"],) * 2 if across else b["corner"]
        inner = [ends[0] + low, ends[1] - high]
        at = [b["side_post"]] if across else posts
        for z in rows:
            glazed(m, side, inner, z, at, [], g)
        for z in b["red"]:
            glazed(m, side, inner, z, at, [], g, "red")
        for z in b["clear"]:  # the glass between the two lines of red film
            glazed(m, side, inner, z, at, [], g)
    return list(m.faces("frame", "frame").items())


def _base(p):
    """The precast wall under the glass, in two courses; its face runs on before both landings."""
    b, half = p["base"], p["base"]["wide"] / 2
    m = Mass(b["face"], b["along"], b["z"])
    ends, low = b["lower"], b["z"][0] + 0.02

    def joint(u, z):
        m.patch(EAST, u, z, b["deep"], "beige_joint")

    joint((ends[0] - half, ends[1] + half), (b["course"] - half, b["course"] + half))
    for u in ends:
        joint((u - half, u + half), (low, b["course"] + half))
    for u in places(b["u"], b["middle"], b["pitch"], -0.2):
        joint((u - half, u + half), (low, b["z"][1] - 0.02))
    faces = m.faces("beige", "beige")
    faces["beige"] += blocks.box(b["s"], b["u"], b["z"])
    faces["stair"] = blocks.box(b["plinth"]["face"], b["along"], b["plinth"]["z"])
    return list(faces.items())


def _in(ends, d):
    return [ends[0] + d, ends[1] - d]


def _grip(s, p, q, g):
    """The hand rail inside a railing along a flight from `p` down to `q` (u, z), with a loop that
    turns back to its post at both ends."""
    h, w, r = g["grip"], g["loop"], g["rail"] * 0.8
    way = 1 if p[0] > q[0] else -1
    rods = [("iron", r, (s, p[0], p[1] + h), (s, q[0], q[1] + h))]
    for (u, z), v in ((p, way * w[0]), (q, -way * w[0])):
        path = [(u, z + h), (u + v, z + h), (u + 1.2 * v, z + h - w[1] / 2), (u + v, z + h - w[1]),
                (u, z + h - w[1])]  # fmt: skip
        rods += [("iron", r, (s, *a), (s, *b)) for a, b in zip(path, path[1:], strict=False)]
    return rods


def _stair(p):
    """The south stair: a landing at the door, a flight, a landing and a flight, behind a cheek of
    the wall's precast, with a railing on both sides."""
    t, g = p["stair"], p["rail"]
    (s0, s1), foot, (a, b, c) = t["s"], t["foot"], t["levels"]
    u0, u1, u2, u3 = t["u"]
    steps = blocks.box((t["door_s"], s1), (u0, t["back"]), (foot, a))
    ring = [(u0, foot)]
    for v0, v1, h0, h1, n in ((u0, u1, a, b, t["risers"][0]), (u2, u3, b, c, t["risers"][1])):
        run, rise = (v1 - v0) / (n - 1), (h0 - h1) / n
        for k in range(n):
            h = h0 - (k + 1) * rise
            ring += [(v0 + k * run, h)]
            if k + 1 < n:
                ring += [(v0 + (k + 1) * run, h)]
        if v0 == u0:
            ring += [(u2, b)]
    ring += [(u3, foot)]
    clean = [q for i, q in enumerate(ring) if i == 0 or q != ring[i - 1]]
    sides, ends = extruded(clean, (s0, s1))
    steps += [*sides, *ends]
    e, w = t["cheek"], t["wide"]
    top = [(u0, a + e), (u1, b + e), (u2, b + e), (u3, c + e)]
    outline = [(u0, foot), *top, (u3 - 0.25, c + e), (u3 - 0.25, foot)]
    cheek, caps = extruded(outline, (s1, s1 + w))
    low = [(v, h - 0.04) if h > foot else (v, h) for v, h in outline[1:]]
    inner, tips = extruded([(u0 - 0.01, foot), (u0 - 0.01, a + e - 0.05), *low[1:]],
                           (s0 - t["inner"], s0))  # fmt: skip
    out, mid = [(s1 + w / 2, u, z) for u, z in top], s0 - t["inner"] / 2
    rods = bars([(s1 + w / 2, t["back"], a + e), *out], g["high"] - e, g)
    edge = [(t["door_s"] + 0.15, u0 + 0.05, a), (mid, u0 + 0.05, a)]
    rods += bars(edge, g["high"], g)
    rods += bars([(mid, u, z - 0.04) for u, z in top], g["high"] - e, g)
    for (p0, p1), at in product(
        ((top[0], top[1]), (top[2], top[3])), (s1 + w / 2 - 0.06, mid + 0.06)
    ):
        rods += _grip(at, p0, p1, g)
    return [("stair", steps), ("beige", [*cheek, *caps, *inner, *tips])], rods


def _portal(p):
    """The white frame round the door with its side lights and its transom, the lamp over it."""
    d, g = p["door"], p["door"]["g"]
    m = Mass(d["s"], d["u"], d["z"])
    m.patch(EAST, d["open"], d["opening"], d["back"], "frame")
    x0, x1 = d["leaves"]
    z0, z1, h = d["opening"][0], d["opening"][1], d["head"]
    deep, e = d["back"] + g["deep"], g["bar"]
    for a in ((d["open"][0] + e, x0 - e / 2), (x1 + e / 2, d["open"][1] - e)):
        m.patch(EAST, a, (z0 + e, h - e / 2), deep, "glass")
        m.patch(EAST, a, (h + e / 2, z1 - e), deep, "glass")
    m.patch(EAST, (x0 + e / 2, x1 - e / 2), (h + e / 2, z1 - e), deep, "glass")
    mid, st = (x0 + x1) / 2, d["stile"]
    for a, b in ((x0 + 0.02, mid - 0.005), (mid + 0.005, x1 - 0.02)):
        m.patch(EAST, (a, b), (z0 + 0.02, h - e / 2), d["back"] + 0.03, "bronze")
        for lo, hi in ((z0 + 0.22, z0 + d["push"] - 0.05), (z0 + d["push"] + 0.05, h - 0.14)):
            m.patch(EAST, (a + st, b - st), (lo, hi), d["back"] + 0.06, "glass")
    faces = m.faces("white", "roof", 0.2, d["deck"])
    rods, front = [], d["s"][1]
    for side in (-1, 1):  # the bows to pull
        u, s = mid + side * 0.09, front - d["back"] - 0.03 + 0.06
        rods.append(("silver", 0.012, (s, u, z0 + 0.9), (s, u, z0 + 1.25)))
        rods += [("silver", 0.01, (s, u, h), (s - 0.09, u, h)) for h in (z0 + 0.92, z0 + 1.23)]
    q = d["lamp"]
    lamp = blocks.box((front - 0.02, front + 0.13), q["u"], q["z"])
    lens = blocks.box(
        (front + 0.03, front + 0.1), _in(q["u"], 0.05), (q["z"][0] - 0.02, q["z"][0] + 0.02)
    )
    faces.setdefault("bronze", []).extend(lamp)
    return [*faces.items(), ("lamp_lens", lens)], rods


def parts(p):
    mu = p["mirror"]
    stair, rods = _stair(p)
    portal, pulls = _portal(p)

    def beyond(bars_):
        return [
            (k, r, (a[0], 2 * mu - a[1], a[2]), (b[0], 2 * mu - b[1], b[2])) for k, r, a, b in bars_
        ]

    return [
        ("_glass", _glass(p), []),
        ("_precast_wall", _base(p), []),
        ("_stair_south", stair, rods),
        ("_stair_north", mirrored(stair, mu), beyond(rods)),
        ("_door_south", portal, pulls),
        ("_door_north_UNVERIFIED", mirrored(portal, mu), beyond(pulls)),
    ]
