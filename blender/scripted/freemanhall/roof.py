"""The tower's flat roof with its metal edge, the penthouse on beams, the brick shaft and the
head of the stair tower, and the antennas, fans, pipes and pads on the roof. Pure: a part is (label,
[(material key, faces), ...], rods); a face is a ring of (s, u, z) that looks out.
"""

import math

from facade import lowroof
from facade.carved import shell

from . import machines as m


def slab(v):
    """The roof as one solid: a fascia in bands over a flat soffit, the sheet behind its rim."""
    out = []
    for s, u in v["plan"]:
        for z0, z1, i, key in v["bands"]:
            out.append(((s[0] + i, s[1] - i), (u[0] + i, u[1] - i), (z0, z1), key))
    for s, u in v["plan"]:
        z, i, key = v["bands"][-1][0], v["soffit"], "soffit"
        out.append(((s[0] + i, s[1] - i), (u[0] + i, u[1] - i), (z, z + 0.03), key))
    top, rim, deck = v["bands"][0][1], v["rim"], v["deck"]
    hole = [((s[0] + rim, s[1] - rim), (u[0] + rim, u[1] - rim)) for s, u in v["plan"]]
    out += [(s, u, (deck - 0.1, deck), "roof") for s, u in hole]
    out += [(s, u, (deck, top), None) for s, u in hole]
    # the joints of the metal under the rim, as thin grooves
    (s0, s1), (u0, u1) = v["plan"][0]
    first, step = v["joints"]
    z, d = (v["bands"][-1][0], v["bands"][0][0]), v["bands"][1][2]
    for k in range(math.ceil((s0 - first) / step), math.floor((s1 - first) / step) + 1):
        s = first + k * step
        for u in ((u0, u0 + d + 0.012), (u1 - d - 0.012, u1)):
            out.append(((s - 0.008, s + 0.008), u, z, None))
    return out


def penthouse(v, deck):
    """The house of the lift: painted brick on rusty beams, a grey roof with a thin edge."""
    (s0, s1), (u0, u1), (z0, z1) = v["s"], v["u"], v["z"]
    boxes = [((s0, s1), (u0, u1), (z0, z1), "painted")]
    boxes.append(((s0 - 0.03, s1 + 0.03), (u0 - 0.03, u1 + 0.03), (z1 - 0.1, z1 - 0.02), "cream"))
    boxes.append(((s0 + 0.05, s1 - 0.05), (u0 + 0.05, u1 - 0.05), (z1 - 0.05, z1), "white_roof"))
    s, u, top = v["annex"]
    boxes.append((tuple(s), tuple(u), (z0, top), "painted"))
    (a0, a1), (h0, h1) = v["louvre"]
    boxes.append(((s1 - 0.03, s1), (a0, a1), (h0, h1), None))
    boxes.append(((s1 - 0.06, s1 - 0.03), (a0, a1), (h0, h1), "dark"))
    out = [shell(boxes)]
    for u in v["beams"]:
        beam = (s0 - 0.35, s1 + v["reach"]), (u - 0.09, u + 0.09)
        out.append(m.box(*beam, (z0 - 0.3, z0 + 0.02), "rust"))
        for s in v["legs"]:
            leg = (s - 0.06, s + 0.06), (u - 0.06, u + 0.06)
            out.append(m.box(*leg, (deck - m.SUNK, z0 - 0.28), "rust"))
    return out


def landing(v, deck, rods):
    """The steel platform at the penthouse's end with its steps down and its rails."""
    (s0, s1), (u0, u1), top = v["s"], v["u"], v["top"]
    out = [m.box((s0, s1), (u0, u1), (top - 0.1, top), "steel")]
    for s in (s0 + 0.1, s1 - 0.1):
        out.append(
            m.box(
                (s - 0.04, s + 0.04), (u1 - 0.14, u1 - 0.06), (deck - m.SUNK, top - 0.09), "steel"
            )
        )
    a, n = v["steps"]["s"], v["steps"]["count"]
    low = v["steps"]["u"]
    for k in range(n):
        u = u0 - (u0 - low) * (k + 1) / n
        z = top - (top - deck) * (k + 1) / (n + 1)
        out.append(m.box(tuple(a), (u, u + 0.26), (z - 0.035, z), "steel"))
    for s in a:
        rods.append(("steel", 0.045, (s, low, deck + 0.05), (s, u0, top - 0.05)))
        rods.append(("steel", 0.022, (s, low, deck + 1.0), (s, u0, top + 0.95)))
        rods.append(("steel", 0.022, (s, low, deck), (s, low, deck + 1.0)))
    for path in v["rails"]:
        rods += m.rails([tuple(p) for p in path], top, 1.0)
    return out


def block(v):
    """A brick block that rises through the roof, under a metal edge."""
    s, u, (z0, z1) = tuple(v["s"]), tuple(v["u"]), v["z"]
    o, e = v["out"], v["edge"]
    grown = (s[0] - o, s[1] + o), (u[0] - o, u[1] + o)
    inner = (s[0] + 0.1, s[1] - 0.1), (u[0] + 0.1, u[1] - 0.1)
    boxes = [(s, u, (z0, z1 - 0.02), "brick"), (*grown, (z1 - e, z1), "white_edge")]
    if "rim" in v:  # a metal edge in two steps that stands over the roof
        high, wide = v["rim"]
        half = o / 2, z1 + high - e / 2
        low = (s[0] - half[0], s[1] + half[0]), (u[0] - half[0], u[1] + half[0])
        inner = (s[0] + wide, s[1] - wide), (u[0] + wide, u[1] - wide)
        boxes[1:] = [(*low, (z1 + high - e, half[1]), "white_edge")]
        boxes += [(*grown, (half[1], z1 + high), "white_edge"), (*inner, (z1, z1 + high), None)]
        boxes.append((*inner, (z1 - 0.04, z1), "white_roof"))
        return shell(boxes)
    boxes += [(*inner, (z1 - 0.08, z1 - 0.04), "white_roof"), (*inner, (z1 - 0.04, z1), None)]
    return shell(boxes)


def dish(v):
    """An antenna in a round drum: `from` the middle of its back, `way` where it looks."""
    n = math.hypot(*v["way"])
    far = [a + v["long"] * b / n for a, b in zip(v["from"], v["way"], strict=True)]
    skin, ends = lowroof.pipe([v["from"], far], v["radius"], 16)
    r, long = v["hub"]  # what feeds it, behind it
    back = [a - long * b / n for a, b in zip(v["from"], v["way"], strict=True)]
    inside = [a + 0.05 * b / n for a, b in zip(v["from"], v["way"], strict=True)]
    hub, caps = lowroof.pipe([inside, back], r, 12)
    return {"round white": skin, "white": ends, "round dark": hub, "dark": caps}


def tube(key, line, radius):
    skin, ends = lowroof.pipe(line, radius, 12)
    return {"round " + key: skin, key: ends}


def chimney(v, deck):
    """The louvred vent near the north-west corner: a brick curb and a slatted cap."""
    s, u, (z0, z1), (i0, i1), (j0, j1), top = (
        v["s"], v["u"], (deck - m.SUNK, v["curb"]), v["cap_s"], v["cap_u"], v["top"],
    )  # fmt: skip
    boxes = [(tuple(s), tuple(u), (z0, z1), "painted")]
    ledge = (s[0] - 0.05, s[1] + 0.05), (u[0] - 0.05, u[1] + 0.05), (z1 - 0.07, z1)
    boxes.append((*ledge, "cream"))
    boxes.append(((i0, i1), (j0, j1), (z1, top), "cream"))
    n = v["slats"]
    step = (top - z1 - 0.12) / n
    for k in range(n):
        z = z1 + 0.05 + k * step, z1 + 0.05 + (k + 0.45) * step
        for a, b in (((i0, i0 + 0.04), (j0, j1)), ((i1 - 0.04, i1), (j0, j1)),
                     ((i0, i1), (j0, j0 + 0.04)), ((i0, i1), (j1 - 0.04, j1))):  # fmt: skip
            boxes.append((a, b, z, None))
    return shell(boxes)


def platform(v, deck, rods):
    """The antennas' platform: two long beams on legs, a floor over part of them with a rail round
    it and white cabinets on the floor, some of them on feet."""
    (s0, s1), (u0, u1), (z0, z1) = v["s"], v["u"], v["beam"]
    out = [m.box((s0, s1), (u - 0.1, u + 0.1), (z0, z1), "steel") for u in (u0 + 0.1, u1 - 0.1)]
    for s in v["cross"]:
        out.append(
            m.box((s - 0.08, s + 0.08), (u0 + 0.15, u1 - 0.15), (z0 + 0.02, z1 - 0.02), "steel")
        )
    for s in v["legs"]:
        for u in (u0 + 0.1, u1 - 0.1):
            out.append(
                m.box((s - 0.06, s + 0.06), (u - 0.06, u + 0.06), (deck - 0.05, z0 + 0.01), "steel")
            )
            foot = (s - 0.16, s + 0.16), (u - 0.16, u + 0.16), (deck - m.SUNK, deck + 0.03)
            out.append(m.box(*foot, "steel"))
    f = v["floor"]
    out.append(m.box(tuple(f["s"]), tuple(f["u"]), (z1 - 0.01, z1 + 0.05), "steel"))
    rods += m.rails([tuple(p) for p in f["rail"]], z1 + 0.05, 1.0)
    for c in v["cabinets"]:
        out.append(m.case({"foot": z1 + 0.05, **c, "key": "white"}, deck))
        if "foot" in c:
            rods += [
                ("steel", 0.025, (s, u, z1), (s, u, c["foot"]))
                for s in (c["s"][0] + 0.06, c["s"][1] - 0.06)
                for u in (c["u"][0] + 0.06, c["u"][1] - 0.2)
            ]
    return out


def pads(v, deck):
    """Square rubber pads in rows to walk on: ([s0, s1], [u0, u1]) of each row."""
    out = []
    for (s0, s1), (u0, u1) in v["rows"]:
        long = s1 - s0 > u1 - u0
        a, b = (s0, s1) if long else (u0, u1)
        n = max(1, round((b - a) / v["pitch"]))
        for k in range(n):
            x = a + (b - a) * k / n + v["gap"] / 2, a + (b - a) * (k + 1) / n - v["gap"] / 2
            s, u = (x, (u0, u1)) if long else ((s0, s1), x)
            out.append(m.box(s, u, (deck - 0.012, deck + v["high"]), "pads"))
    return out


def antennas(plan, rods):
    """Antennas on their masts, and the bars that hold them, into `rods`."""
    rods += [(key, r, tuple(p), tuple(q)) for key, r, p, q in plan["rods"]]
    return [made for v in plan["antennas"] for made in m.panels(v, rods)]


def fans(plan, deck):
    return [m.fan(v[0], deck, v[1], v[2], v[3]) for v in plan["fans"]]


def trays(v, deck):
    """Flat covered trays for cables on low feet: each way has two ends, along s or along u."""
    half, (z0, z1), boxes = v["wide"] / 2, v["z"], []
    for (s0, u0), (s1, u1) in v["at"]:
        s, u = (s0 - half, s1 + half), (u0 - half, u1 + half)
        long = s1 - s0 > u1 - u0
        s, u = ((s0, s1), u) if long else (s, (u0, u1))
        boxes.append((s, u, (deck + z0, deck + z1), v["key"]))
        a, b = (s0, s1) if long else (u0, u1)
        for k in range(1, round((b - a) / v["every"]) + 1):
            c = a + (k - 0.5) * (b - a) / round((b - a) / v["every"])
            foot = (c - 0.06, c + 0.06)
            across = (u[0] + 0.05, u[1] - 0.05) if long else (s[0] + 0.05, s[1] - 0.05)
            foot = (foot, across) if long else (across, foot)
            boxes.append((*foot, (deck - m.SUNK, deck + z0), v["key"]))
    return shell(boxes)


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    deck, unseen = plan["slab"]["deck"], plan["unseen"]
    head, bars = penthouse(plan["penthouse"], deck), []
    head += landing(plan["landing"], deck, bars)
    head += [block(v) for v in plan["blocks"]]
    house = head + [m.box(*map(tuple, b[:3]), b[3]) for b in plan["fittings"]]
    rods, far_rods = [], []
    mast = platform(plan["platform"], deck, rods)
    mast += [dish(v) for v in plan["dishes"]] + [tube(*v) for v in plan["tubes"]]
    mast += antennas(plan, rods)
    small = [chimney(plan["chimney"], deck)] + fans(plan, deck)
    small += [m.vent(v[0], deck, v[1], v[2]) for v in plan["vents"]]
    small += [dict(m.run(plan["pipes"], deck)), trays(plan["trays"], deck)]
    small += pads(plan["pads"], deck)
    for v in plan["bridges"]:
        small += m.bridge(v, deck)
    far = antennas(unseen, far_rods) + fans(unseen, deck)
    return [
        ("_slab", list(shell(slab(plan["slab"])).items()), []),
        ("_penthouse_and_shaft", m.gathered(house), bars),
        ("_antennas", m.gathered(mast), rods),
        ("_fans_pipes_pads", m.gathered(small), []),
        ("_fans_and_antennas_UNVERIFIED", m.gathered(far), far_rods),
    ]
