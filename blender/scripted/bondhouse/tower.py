"""The tower of Bond House: a shaft of lapped boards with paired windows under double-arched hoods,
a deep cornice, a slate mansard with a dormer on each side, a deck with its own cornice and iron
cresting. Pure; faces are rings of (s, u, z) that look out.
"""

import math

from facade import blocks, moulding, timbersash
from facade.blocks import side
from facade.gables import pitched
from facade.lines import Line, grown
from facade.lowroof import tube
from facade.mass import upright
from facade.outline import Outline
from facade.patchwork import arc
from facade.relief import Patch

from . import cresting, joinery

SIDES = {"front": 0, "north": 1, "west": 2, "south": 3}
DECK = [
    (-0.02, -0.36), (0.03, -0.36), (0.03, -0.25), (0.06, -0.23), (0.09, -0.21), (0.09, -0.17),
    (0.10, -0.12), (0.125, -0.06), (0.135, -0.05), (0.135, 0.0), (-0.02, 0.0),
]  # fmt: skip


def ring_of(wall):
    (s0, s1), (u0, u1) = wall["s"], wall["u"]
    return [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]


def bow(a0, a1, z, rise, parts=16):
    """The head of an opening from right to left: a true arc, or a straight line."""
    if not rise:
        return [(a1, z), (a0, z)]
    half = (a1 - a0) / 2
    r = (half * half + rise * rise) / (2 * rise)
    turn = math.degrees(math.asin(half / r))
    return arc((a0 + half, z + rise - r), r, 90 - turn, 90 + turn, parts)


def leg(line, a, z, rise, wide, d):
    """A frame `wide` round an opening, open at its foot."""
    outer = [(a[1], z[0]), *bow(*a, z[1], rise)]
    inner = [
        (a[0] + wide, z[0]),
        *bow(a[0] + wide, a[1] - wide, z[1] - (0 if rise else wide), rise * 0.75)[::-1],
    ]
    ring = [*outer, (a[0], z[0]), *inner, (a[1] - wide, z[0])]
    return upright(line, _single(ring), d)


def _single(ring):
    """A ring without points that repeat."""
    out = []
    for p in ring:
        if not out or math.dist(out[-1], p) > 1e-6:
            out.append(p)
    return out


def pair(line, p, h):
    """Two windows in one casing whose head follows the double arch of the hood."""
    (a, b), (z0, z1), rise = p["a"], p["z"], p["rise"]
    middles = [(q[0] + q[1]) / 2 for q in (a, b)]
    r, zc, first = h["radius"], p["centre"], h["from"]
    left = math.degrees(math.acos(first / r))
    valley = math.degrees(math.acos((middles[1] - middles[0]) / 2 / r))
    # the hood's upper edges meet higher than its lower ones: no points between the two
    high = math.degrees(math.acos((middles[1] - middles[0]) / 2 / (r + h["wide"]))) + 1
    middle = arc((middles[0], zc), r, valley, high, 1)[0]
    bows = [
        *arc((middles[0], zc), r, left, high, 12),
        middle,
        *arc((middles[1], zc), r, 180 - high, 180 - left, 12),
    ]
    # the casing: a comb whose teeth stand beside the openings
    (x0, x1), foot = p["case"], z0
    head = [(x1, bows[-1][1]), *bows[::-1], (x0, bows[0][1])]
    ring = [(x0, foot), (a[0], foot), *bow(*a, z1, rise)[::-1], (a[1], foot)]
    ring += [(b[0], foot), *bow(*b, z1, rise)[::-1], (b[1], foot), (x1, foot), *head]
    trim = upright(line, _single(ring), (-joinery.PROUD, 0.01))
    # the hood swings out level at both ends
    t, w, o = h["tail"], h["wide"], h["out"]
    path = [(bows[0][0] - t, bows[0][1] - 0.045), *bows, (bows[-1][0] + t, bows[-1][1] - 0.045)]
    section = [
        (0.01, 0.0),
        (0.01, w),
        (-o, w),
        (-o, w - 0.03),
        (-o + 0.02, 0.05),
        (-o + 0.02, 0.035),
        (-0.036, 0.0),
    ]
    trim += moulding.along(line, path, section)
    trim += timbersash.ledge(line, (x0 - 0.02, x1 + 0.02), z0, joinery.SILL)
    for q in (a, b):
        trim += leg(line, q, (p["meet"] + 0.022, z1), rise, 0.045, (0.02, 0.05))
        trim += timbersash.bar(line, q, (p["meet"] - 0.022, p["meet"] + 0.022), (0.02, 0.05))
        trim += timbersash.sash(
            line, q, (z0, p["meet"] + 0.018), (0.055, 0.085), (1, 1), 0.045, 0.02
        )
    return trim


def door(line, d):
    """The front door in its deep recess: two panelled leaves under a light."""
    (a0, a1), (z0, z1), deep = d["a"], d["z"], d["deep"]
    bar, mid = timbersash.bar, (a0 + a1) / 2
    trim = timbersash.casing(line, (a0, a1), (z0, z1), 0.12, joinery.PROUD)
    back = (deep - 0.07, deep - 0.02)
    trim += [
        *bar(line, (a0, a0 + 0.05), (z0, z1), back),
        *bar(line, (a1 - 0.05, a1), (z0, z1), back),
    ]
    trim += bar(line, (a0 + 0.05, a1 - 0.05), (d["transom"], d["transom"] + 0.07), back)
    wood = []
    for x0, x1 in ((a0 + 0.05, mid - 0.003), (mid + 0.003, a1 - 0.05)):
        wood += bar(line, (x0, x1), (z0, d["transom"]), (deep - 0.04, deep + 0.02))
        for lo, hi in ((0.18, 0.75), (0.95, 1.95)):
            ring = [
                (x0 + 0.1, z0 + lo),
                (x1 - 0.1, z0 + lo),
                (x1 - 0.1, z0 + hi),
                (x0 + 0.1, z0 + hi),
            ]
            path = [ring[0], ring[3], ring[2], ring[1]]
            wood += moulding.along(
                line,
                path,
                [
                    (deep - 0.03, -0.045),
                    (deep - 0.03, 0.0),
                    (deep - 0.055, -0.01),
                    (deep - 0.055, -0.03),
                ],
                True,
            )
    return {"trim": trim, "door": wood}


def flush(line, long, d, foot):
    """The smooth boards of the wall round the front door, up to the ceiling of the veranda."""
    e, bar, thick = 0.1, timbersash.bar, (-0.0155, 0.01)
    (a0, a1), head = d["a"], d["z"][1] + 0.1
    return [
        *bar(line, (e, a0 - e), (foot, d["flush"]), thick),
        *bar(line, (a1 + e, long - e), (foot, d["flush"]), thick),
        *bar(line, (a0 - e, a1 + e), (head, d["flush"]), thick),
        *bar(line, (a0 - e, a1 + e), (foot, d["z"][0]), thick),
    ]


def shaft(plan):
    w, n, d = plan["wall"], plan["pairs"], plan["door"]
    ring = ring_of(w)
    block = Outline(ring, (plan["sill"], w["top"]), {"front": 0})
    line, long = side(ring, 0)
    holes, trim = [], []
    for key in ("third", "second"):
        p = n[key]
        for a in p["a"]:
            # the recess is a little wider than the casing leaves free
            joinery.pane(
                block,
                "front",
                (a[0] - 0.015, a[1] + 0.015),
                (p["z"][0], p["z"][1] + p["rise"] + 0.015),
            )
        trim += pair(line, p, n["hood"])
        # the boards end behind the casing; over its corners they reach on to the hood
        low, high = p["z"][0], p["centre"] + n["hood"]["radius"] * 0.35
        holes.append((p["case"][0] + 0.02, p["case"][1] - 0.02, low - 0.03, high))
        for a in p["a"]:
            holes.append((a[0] - 0.12, a[1] + 0.12, high, p["centre"] + n["hood"]["radius"] * 0.93))
    block.patches["front"] += [
        Patch(*d["a"], *d["z"], d["deep"], "wall"),
        Patch(d["a"][0] + 0.04, d["a"][1] - 0.04, d["transom"], d["z"][1], d["deep"], "glass"),
    ]
    z = plan["stone"], plan["frieze"][0]
    holes.append((0.0, long, z[0] - 0.05, d["flush"]))  # smooth boards round the door
    trim += flush(line, long, d, z[0])
    outline = [(0.03, z[0]), (long - 0.03, z[0]), (long - 0.03, z[1]), (0.03, z[1])]
    made = joinery.merge(block.faces("wall", "wall"), door(line, d), {"trim": trim})
    made["wall"] += joinery.courses(line, outline, holes, joinery.BEAT)
    made["trim"] += joinery.corner(line, long, (z[0], plan["frieze"][0]))
    for k, low in ((1, 129.75), (3, 129.75), (2, 131.6)):
        made["wall"] += upper_boards(ring, k, plan, low)
        wall, wide = side(ring, k)
        # the main roof meets the shaft higher at its back corners than at the front ones
        for end in ("near", "far"):
            foot = 131.6 if (k, end) in ((1, "far"), (3, "near")) else low
            made["trim"] += joinery.corner(wall, wide, (foot, plan["frieze"][0]), (end,), k == 2)
    made["trim"] += cheeks(ring, plan, made["wall"])
    stone = [(-0.1, plan["foot"]), (0.045, plan["foot"]), (0.045, z[0] - 0.03), (-0.1, z[0] - 0.03)]
    front = [(ring[3][0], 0.1), ring[0], ring[1], (ring[1][0], 0.1)]
    made["stone"] = blocks.strip(front, stone)
    shed = [
        (-0.02, z[0] - 0.03),
        (0.06, z[0] - 0.03),
        (0.06, z[0]),
        (0.035, z[0] + 0.03),
        (-0.02, z[0] + 0.03),
    ]
    made["trim"] += blocks.strip(front, shed)
    frieze = [
        (-0.02, plan["frieze"][0]),
        (0.045, plan["frieze"][0]),
        (0.045, plan["frieze"][1]),
        (-0.02, plan["frieze"][1]),
    ]
    made["trim"] += blocks.loop(ring, frieze)
    made["trim"] += blocks.loop(ring, [(o, plan["eave"] + h) for o, h in joinery.TOWER])
    return made


def upper_boards(ring, k, plan, low):
    """The boards of a side of the tower over the roofs."""
    line, long = side(ring, k)
    top = plan["frieze"][0]
    outline = [(0.03, low), (long - 0.03, low), (long - 0.03, top), (0.03, top)]
    return joinery.boards(line, outline)


def cheeks(ring, plan, wall):
    """Both sides of the tower where it stands before the front, under the roofs."""
    trim, z = [], (plan["stone"], 129.75)
    for k in (1, 3):
        line, long = side(ring, k)
        reach = -ring[0][1]
        a0, a1 = (0.03, reach) if k == 1 else (long - reach, long - 0.03)
        outline = [(a0, z[0]), (a1, z[0]), (a1, z[1]), (a0, z[1])]
        wall += joinery.boards(line, outline)
        edge = (0.0, joinery.EDGE) if k == 1 else (long - joinery.EDGE, long)
        trim += timbersash.bar(line, edge, z, (-joinery.PROUD, 0.01))
    return trim


def slates(ring, m):
    """The courses of slate, each over the head of the one below it."""
    (e0, e1), (z0, z1), n = (m["foot"], m["top"]), m["z"], m["slates"]
    faces = []
    for k in range(n):
        (a, low), (b, high) = ((e0 + (e1 - e0) * t / n, z0 + (z1 - z0) * t / n) for t in (k, k + 1))
        course = [(-a - 0.03, low), (0.014 - a, low), (0.002 - b, high), (-b - 0.03, high)]
        faces += blocks.loop(ring, course)
    return faces


def cap(plan):
    """The slate roof and the deck on it."""
    ring, m, d = ring_of(plan["wall"]), plan["mansard"], plan["deck"]
    low, high = (
        [(*p, z) for p in grown(ring, -e)]
        for e, z in ((m["foot"], m["z"][0]), (m["top"], m["z"][1] - 0.02))
    )
    deck = grown(ring, -d["wall"])
    trim = blocks.loop(deck, [(o, d["eave"] + h) for o, h in DECK])
    s, u = zip(*grown(deck, 0.12), strict=True)
    lid = blocks.box((min(s), max(s)), (min(u), max(u)), (d["eave"] - 0.02, d["eave"] + d["lid"]))
    return {"slate": [*tube([high, low]), *slates(ring, m)], "trim": trim, "tin": lid}


def bracket_ring(x, z0, z1, side_of):
    """The wavy scroll beside a dormer's face, from its foot to the eave, as points (a, z)."""
    waves = [
        (0.13, 0.0), (0.13, 0.27), (0.10, 0.35), (0.155, 0.38), (0.10, 0.42), (0.05, 0.48),
        (0.035, 0.54), (0.035, 0.81), (0.02, 0.83), (0.10, 0.87), (0.075, 0.89), (0.125, 0.92),
        (0.11, 0.97), (0.16, 0.985), (0.16, 1.0),
    ]  # fmt: skip
    pts = [(x + side_of * o, z0 + h * (z1 - z0)) for o, h in waves]
    ring = [(x - side_of * 0.02, z0), *pts, (x - side_of * 0.02, z1)]
    return ring if side_of > 0 else ring[::-1]


def dormer(line, middle, n, louvred):
    """One dormer: its body, the wide board of its face with the scrolls beside it, a pedimented
    roof and its sash or louvred shutters."""
    d0, d1, half, top = n["face"], n["back"], n["half"], n["top"]
    bar, (z0, z1), foot = timbersash.bar, n["sash"], n["foot"]
    x0, x1, wide = middle - half, middle + half, n["wide"]
    body = bar(line, (middle - half - 0.05, middle + half + 0.05), (foot, top), (d0 + 0.09, d1))
    ring = [
        (middle - wide, foot),
        (middle + wide, foot),
        (middle + wide, top),
        (middle - wide, top),
    ]
    face = [
        *upright(line, [ring[0], (x0, foot), (x0, top), ring[3]], (d0, d0 + 0.1)),
        *upright(line, [(x1, foot), ring[1], ring[2], (x1, top)], (d0, d0 + 0.1)),
        *bar(line, (x0, x1), (z1, top), (d0, d0 + 0.1)),
        *bar(line, (x0, x1), (foot, z0), (d0 - 0.02, d0 + 0.1)),
    ]
    for sign in (-1, 1):
        scroll = bracket_ring(middle + sign * wide, foot, top, sign)
        face += upright(line, scroll, (d0 + 0.015, d0 + 0.05))
    # the tympanum and the roof with its crown
    r, k = n["roof"], n["fall"]
    apex, low = n["ridge"], n["ridge"] - k * r
    tri = [
        (middle - r + 0.15, top - 0.005),
        (middle + r - 0.15, top - 0.005),
        (middle + r - 0.15, low - 0.02),
        (middle, apex - 0.05),
        (middle - r + 0.15, low - 0.02),
    ]
    face += upright(line, tri, (d0 - 0.006, d1))
    crown = [
        (-0.02, -0.085),
        (0.10, -0.085),
        (0.105, -0.07),
        (0.12, -0.06),
        (0.135, -0.035),
        (0.17, -0.015),
        (0.17, 0.0),
        (-0.02, 0.0),
    ]
    front = Line(line.at(0, d0), math.degrees(math.atan2(line.w[1], line.w[0])))
    face += pitched(front, (middle, apex - 0.02), k, r - 0.002, crown)
    for sign in (-1, 1):
        a = middle + sign * (r - 0.13)
        eave = [
            (0.115, 0.0),
            (0.115, -0.02),
            (0.08, -0.04),
            (0.065, -0.065),
            (0.045, -0.085),
            (-0.02, -0.085),
            (-0.02, 0.0),
        ]
        ring = [(a + sign * o, low - 0.02 + h) for o, h in eave]
        face += upright(line, ring[::-1] if sign > 0 else ring, (d0 + 0.001, d1))
    top_ring = [
        (middle - r, low - 0.02),
        (middle, apex - 0.02),
        (middle + r, low - 0.02),
        (middle + r, low),
        (middle, apex),
        (middle - r, low),
    ]
    slate = upright(line, top_ring, (d0 - 0.19, d1))
    made = {"trim": face, "tin": slate, "slate": body}
    if louvred:
        mid = middle
        leaf = Line(line.at(0, d0 + 0.07), math.degrees(math.atan2(line.w[1], line.w[0])))
        made["shutter"] = [
            f
            for a in ((x0 + 0.004, mid - 0.002), (mid + 0.002, x1 - 0.004))
            for f in joinery.shutter(leaf, a, (z0 + 0.002, z1 - 0.002))
        ]
    else:
        # a frame stands back in the opening, and the sashes in it
        e, meet = n["frame"], n["meet"]
        back = (d0 + 0.02, d0 + 0.095)
        made["trim"] += [
            *bar(line, (x0, x0 + e), (z0, z1), back),
            *bar(line, (x1 - e, x1), (z0, z1), back),
            *bar(line, (x0 + e, x1 - e), (z1 - e, z1), back),
        ]
        a, z1 = (x0 + e, x1 - e), z1 - e
        upper, lower = (d0 + 0.03, d0 + 0.05), (d0 + 0.051, d0 + 0.071)
        made["trim"] += timbersash.sash(line, a, (meet - 0.018, z1), upper, (3, 1), 0.035, 0.018)
        made["trim"] += timbersash.sash(line, a, (z0, meet + 0.018), lower, (3, 2), 0.035, 0.018)
        made["glass"] = bar(
            line, (a[0] - 0.01, a[1] + 0.01), (z0 + 0.01, z1 + 0.01), (d0 + 0.075, d0 + 0.088)
        )
    return made


def parts(plan):
    ring = ring_of(plan["wall"])

    def at(k, louvred):
        line, long = side(ring, k)
        return dormer(line, long / 2, plan["dormer"], louvred)

    shown = joinery.merge(shaft(plan), cap(plan), at(0, False))
    leaves = [("door", shown.pop("door"))]
    made = [
        ("", list(shown.items()), []),
        ("_door_leaves_UNVERIFIED", leaves, []),
        ("_south_dormer_UNVERIFIED", list(at(3, True).items()), []),
        ("_other_dormers_UNVERIFIED", list(joinery.merge(at(1, True), at(2, True)).items()), []),
    ]
    deck = grown(ring, -plan["deck"]["wall"] + 0.135 - plan["cresting"]["inset"])
    iron, rods = cresting.deck_cresting(deck, plan["cresting"])
    made.append(("_iron_cresting_UNVERIFIED", [("iron", iron)], rods))
    return made
