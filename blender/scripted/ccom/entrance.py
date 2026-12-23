"""The entrance gable: a white wall under a steep tiled roof with dark red boards, a quatrefoil
recess, and the great round arch whose cast stone surround steps back in orders to a dark red
glazing with fins, a red panel and two pairs of doors. Pure."""

import math

from chapinhall import quatrefoil
from facade import blocks
from facade.lines import Line
from facade.lowroof import barrel
from facade.masonry import block
from facade.patchwork import Piece, arc, around, box, skin

from . import glazing, roofs

PARTS = 48  # of the arch's half round


def slopes(plan):
    """The height of the roof's two planes at a place s."""
    r = plan["roof"]
    mid, top = r["ridge"]
    return lambda s: top + (r["south"] if s > mid else r["north"]) * (s - mid)


def _lean(a):
    """Half a joint of the arch as an angle, the same for every hoop so that their edges agree."""
    return math.degrees(a["joints"]["wide"] / 2 / a["outer"])


def _levels(a):
    """The joints of the straight part: heights of their middles, the last under the round."""
    half = a["joints"]["wide"] / 2
    return [*(z for z in a["joints"]["z"] if a["foot"] < z < a["spring"] - 0.1), a["spring"] - half]


def _turns(a):
    """The stones of the round: [(first angle, last angle, pieces)]."""
    lean, first, out = _lean(a), 0.0, []
    for t in [*a["joints"]["turn"], None]:
        last = 180.0 if t is None else t - lean
        out.append((first, last, max(2, round((last - first) / 180 * PARTS))))
        first = last + 2 * lean
    return out


def _stones(a, wide, narrow, d):
    """A hoop of the surround as its stones with thin dark joints between them: pieces. The joints
    lie in the stones' face, so that the sides along the round stay one smooth surface."""
    at, half, pieces = a["at"], a["joints"]["wide"] / 2, []
    for a0, a1 in ((at + narrow, at + wide), (at - wide, at - narrow)):
        z = a["foot"]
        for h in _levels(a):
            pieces.append(Piece(box(a0, a1, z, h - half), d, "stone", "stone"))
            pieces.append(Piece(box(a0, a1, h - half, h + half), d, "joint", "stone"))
            z = h + half
    centre, before = (at, a["spring"]), None
    for t0, t1, n in _turns(a):
        if before is not None:
            ring = arc(centre, wide, before, t0, 1) + arc(centre, narrow, t0, before, 1)
            pieces.append(Piece(ring, d, "joint", "stone"))
        ring = arc(centre, wide, t0, t1, n) + arc(centre, narrow, t1, t0, n)
        pieces.append(Piece(ring, d, "stone"))
        before = t1
    return pieces


def _hoop(a, r, foot=None):
    """The outline of radius `r` of the surround, anticlockwise from its foot on the left, with
    every point that its stones have."""
    at, half = a["at"], a["joints"]["wide"] / 2
    ups = [h for z in _levels(a) for h in (z - half, z + half)][:-1]
    foot = a["foot"] if foot is None else foot
    ups = [z for z in ups if z > foot]
    ring = [(at - r, foot), (at + r, foot), *((at + r, z) for z in ups)]
    for t0, t1, n in _turns(a):
        ring += arc((at, a["spring"]), r, t0, t1, n)
    return ring + [(at - r, z) for z in reversed(ups)]


def _front(plan):
    """The gable's wall with its surround and its recess, open where the glazing stands."""
    w, a, q, height = plan["wall"], plan["arch"], plan["quatrefoil"], slopes(plan)
    line = Line((0.0, w["u"]), 0)
    radii = [a["outer"], *(r for r, _ in a["orders"]), a["hole"]]
    depths = [-a["out"], *(d for _, d in a["orders"])]
    pieces = []
    for pair, d in zip(zip(radii, radii[1:], strict=False), depths, strict=True):
        pieces += _stones(a, *pair, d)
    hole = _hoop(a, a["outer"])
    inner = quatrefoil.ring(q["at"], q)
    edge = quatrefoil.ring(q["at"], dict(q, lobe=q["lobe"] + q["edge"], corner=q["corner"] + 0.19))
    pieces += [Piece(p, -q["out"], "wall") for p in around(edge, [inner])]
    pieces.append(Piece(inner, q["deep"], "wall"))
    (s0, s1), drop = w["s"], plan["roof"]["thick"] + 0.02
    s0 = plan["roof"]["hidden"]
    mid = plan["roof"]["ridge"][0]
    face = [(s0, w["foot"]), (s1, w["foot"])]
    face += [(s, height(s) - drop) for s in (s1, mid, s0)]
    pieces += [Piece(p, 0.0, "wall") for p in around(face, [hole, edge])]
    return list(skin(line, pieces, w["thick"]).items())


def _side(plan):
    """The gable's south wall as far as the wing's."""
    w = plan["wall"]
    line, u0 = Line((w["s"][1], 0.0), 90), w["u"]
    top = slopes(plan)(w["s"][1]) - plan["roof"]["thick"] - 0.05
    return block(line, (u0 + w["thick"], 3.6), (0.0, w["side_thick"]), (w["foot"], top))


def _flat(out, z0, z1):
    """The profile of a flat band that stands `out` from its wall."""
    return [(-0.05, z0), (out, z0), (out, z1), (-0.05, z1)]


def _bands(plan):
    """String course and base on both sides of the surround and round the south corner."""
    w, a, p, s = plan["wall"], plan["arch"], plan["plinth"], plan["string"]
    (s0, s1), u0 = w["s"], w["u"]
    left, right = a["at"] - a["outer"] + 0.004, a["at"] + a["outer"] - 0.004
    paths = [[(s0 - 0.03, u0), (left, u0)], [(right, u0), (s1, u0), (s1, 3.45)]]
    string, base = [], []
    low, c = p["top"] - p["cap"], p["cap_out"]
    for path in paths:
        string += blocks.strip(path, _flat(s["out"], *s["z"]))
        base += blocks.strip(path, _flat(p["out"], w["foot"] - 0.03, low + 0.02))
        cap = [(-0.05, low), (c - 0.025, low), (c, low + 0.03), (c, p["top"] - 0.05)]
        base += blocks.strip(path, [*cap, (c - 0.03, p["top"]), (-0.05, p["top"])])
    return [("wall", string), ("base", base)]


def _glazing(plan):
    """The dark red frame in the arch: panes, fins, the panel over the doors and the sidelights.
    The doors themselves swing and are objects of their own (`doors.leaves`)."""
    g, a, (h0, h1) = plan["glazing"], plan["arch"], plan["glazing"]["head"]
    line, at, half = Line((0.0, plan["wall"]["u"]), 0), a["at"], a["hole"]
    o = {"at": at, "half": half, "spring": a["spring"], "foot": g["sill"] - 0.06}
    bar, e, m = g["bar"] / 2, g["edge"], g["mullions"]
    f = dict(g, foot=g["inner"])
    whole = _hoop(a, half, o["foot"])
    upper = glazing.lights(o, dict(f, edge=e), m, g["transoms"])
    lowest = g["inner"] + bar
    panes = []
    for ring in upper:
        a0, a1 = ring[0][0], ring[1][0]
        inner = at + m[0] < (a0 + a1) / 2 < at + m[-1]
        if min(z for _, z in ring) < g["transoms"][0] - 0.3:  # the row over the panel or the head
            foot = lowest if inner else h1 + bar
            ring = [(x, foot) if z < g["transoms"][0] - 0.3 else (x, z) for x, z in ring]
        panes.append(ring)
    left, right = at + m[0], at + m[-1]
    sides = [box(at - half + e, left - bar, g["sill"] + 0.06, h0 - 0.005)]
    sides += [box(right + bar, at + half - e, g["sill"] + 0.06, h0 - 0.005)]
    red = [
        box(at + x + bar, at + y - bar, h1 + 0.02, g["inner"] - 0.062)
        for x, y in zip(m, m[1:], strict=False)
    ]
    ways = [box(left + bar, at - bar, o["foot"], h0), box(at + bar, right - bar, o["foot"], h0)]
    # the doorways reach the floor: the frame's outline goes round them
    low = [
        (at - half, o["foot"]),
        (ways[0][0][0], o["foot"]),
        (ways[0][0][0], h0),
        (ways[0][1][0], h0),
    ]
    low += [(ways[0][1][0], o["foot"]), (ways[1][0][0], o["foot"]), (ways[1][0][0], h0)]
    low += [(ways[1][1][0], h0), (ways[1][1][0], o["foot"])]
    rim = low + whole[1:]
    pieces = [Piece(r, g["front"], "frame") for r in around(rim, [*panes, *sides, *red])]
    pieces += [Piece(r, g["panel"], "frame") for r in red]
    out = list(skin(line, pieces, g["back"], "frame").items())
    glass = [
        [(*line.at(a_, g["pane"]), z) for a_, z in ring]
        for ring in (*(_wider(r) for r in panes), *(_wider(r) for r in sides))
    ]
    fin, faces = g["fin"], []
    d = (g["front"] - fin["out"], g["front"] + 0.02)
    for z in g["transoms"]:
        r = half if z < a["spring"] else math.sqrt(half**2 - (z - a["spring"]) ** 2)
        r += fin["over"]
        faces += block(line, (at - r, at + r), d, (z - fin["thick"], z))
    z = g["inner"]
    faces += block(line, (left - 0.05, right + 0.05), d, (z - fin["thick"], z))
    for x in m:  # flat caps down the mullions, over the doors
        top = _under(a, half, x) - 0.03
        foot = h0 - 0.03
        stops = [foot, *(t for t in sorted([*g["transoms"], z]) if t < top - 0.1), top]
        for low_, high in zip(stops, stops[1:], strict=False):
            low_ += 0.004 if low_ > foot else 0.0
            high -= fin["thick"] + 0.004 if high < top else 0.0
            faces += block(
                line,
                (at + x - 0.022, at + x + 0.022),
                (g["front"] - g["cap"], g["front"] + 0.02),
                (low_, high),
            )
    return [*out, ("glass", glass), ("frame", faces)]


def _under(a, half, x):
    return a["spring"] + math.sqrt(half**2 - x**2)


def _wider(ring, more=0.02):
    """A pane reaches a little into the frame on every side."""
    mid = [sum(p[k] for p in ring) / len(ring) for k in (0, 1)]
    wide = [max(p[k] for p in ring) - min(p[k] for p in ring) for k in (0, 1)]
    k = [1 + 2 * more / w for w in wide]
    return [(mid[0] + (x - mid[0]) * k[0], mid[1] + (z - mid[1]) * k[1]) for x, z in ring]


def _roof(plan):
    """The tiled planes with cap tiles down their front edge, rake boards, soffits and the boxed
    eave to the south."""
    r, w, height = plan["roof"], plan["wall"], slopes(plan)
    (mid, top), u0, back = r["ridge"], r["front"], r["back"]
    low, lift = r["low"], r["thick"]
    west, crest = 2.07, 9.08  # the wing's eave and crest: there the planes run into its roof

    def valley(s):
        """Where the plane at s dips under the wing's roof, and a little on."""
        return min(west + (height(s) - 147.42) / 0.5236 + 0.25, back)

    south = [
        (mid, u0, top),
        (low, u0, height(low)),
        (low, valley(low), height(low)),
        (mid, back, top),
    ]
    hid = r["hidden"]
    north = [
        (hid, u0, height(hid)),
        (mid, u0, top),
        (mid, back, top),
        (hid, valley(hid), height(hid)),
    ]
    sides, under = roofs.slab([south, north], lift)
    out = [("tile", [south, north]), ("frame", sides), ("soffit", under)]
    k = r["rake"]
    front = Line((0.0, u0), 0)

    def board(s0, s1, d, z0, z1, key):
        """A board along the rake between two places, `d` behind the front edge."""
        ring = [
            (s0, height(s0) - z1),
            (s1, height(s1) - z1),
            (s1, height(s1) - z0),
            (s0, height(s0) - z0),
        ]
        for faces in skin(front, [Piece(ring, d[0], key)], d[1], key).values():
            out.append((key, faces))

    deep, wall = k["deep"], w["u"] - u0
    for s0, s1 in ((hid, mid), (mid, low - 0.02)):
        board(s0, s1, (-0.02, k["thick"]), 0.02, deep - 0.04, "frame")
        board(s0, min(s1, low - 0.035), (0.012, k["thick"] + 0.02), deep - 0.05, deep, "frame")
    end = r["eave"]["edge"][-1][0]
    for s0, s1 in ((hid, mid), (mid, end)):
        board(s0, s1, (k["thick"] - 0.01, wall + 0.03), deep + 0.02, deep + 0.05, "soffit")
    out += _south_eave(plan, valley(low))
    clay = []
    for a, b in (
        ((mid, u0 + 0.05, top), (low, u0 + 0.05, height(low))),
        ((mid, u0 + 0.05, top), (-6.09, u0 + 0.05, height(-6.09))),
    ):
        n = round(math.dist(a, b) / 0.4)
        for i in range(n):
            p, q = (
                tuple(x + (y - x) * t for x, y in zip(a, b, strict=True))
                for t in ((i + 1.0) / n, i / n)
            )
            round_, rest, end_ = barrel(p, (*q[:2], q[2] - 0.012), r["tile"], r["tile"] * 0.9, 4)
            clay += [*round_, *rest, end_]
    n = round((crest - u0) / 0.42)
    for i in range(n):
        p, q = ((mid, u0 - 0.03 + (crest - u0) * t / n, top) for t in (i, i + 1))
        round_, rest, end_ = barrel(
            (*p[:2], p[2] - 0.02), (*q[:2], q[2] - 0.03), 0.11, 0.1, 4, 1.15
        )
        clay += [*round_, *rest, end_]
    return [*out, ("tile", clay)]


def _south_eave(plan, back):
    """The boxed eave along the south side: a level soffit from the wall whose edge flares out in
    two steps, white wall between it and the roof, and a short strip down the wall's corner."""
    r, w, height = plan["roof"], plan["wall"], slopes(plan)
    n, s0, low = r["eave"], w["s"][1], r["low"]
    line, long = Line((0.0, w["u"]), 0), back - w["u"] + 0.4
    edge = [tuple(p) for p in n["edge"]]
    (s1, z1), top = edge[-1], edge[0][1]
    drop = r["rake"]["deep"] + 0.035

    def shaft(ring, d, key):
        return list(skin(line, [Piece(ring, d, key)], long, key).items())

    out = shaft([(s0 - 0.05, top), *edge, (s0 - 0.05, z1)], -0.02, "frame")
    white = [(s0, z1 - 0.02), (s1 - 0.03, z1 - 0.02), (s1 + 0.08, height(s1 + 0.08) - drop)]
    out += shaft([*white, (s0, height(s0) - drop)], 0.0, "wall")
    slope = [
        (s1 - 0.02, z1 - 0.015),
        (low - 0.04, height(low) - 0.14),
        (low - 0.04, height(low) - 0.1),
    ]
    out += shaft([*slope, (s1 - 0.02, height(s1) - 0.14)], 0.02, "soffit")
    foot, wide = n["strip"]
    strip = block(Line((s0, 0.0), 90), (w["u"] - 0.02, w["u"] + wide), (-0.045, 0.03), (foot, top))
    return [*out, ("frame", strip)]


def _fittings(plan):
    """Two wedge lamps, the call box, the alarm and the buttons that open the doors."""
    line, lamps, white, red, dark = Line((0.0, plan["wall"]["u"]), 0), [], [], [], []
    n, lens = plan["lamps"], []
    (z0, z1), (h0, h1), d = n["z"], n["half"], n["out"]
    for a in n["at"]:
        low = [(*line.at(a + x, y), z0) for x, y in ((-h0, -0.0), (-h0, -d), (h0, -d), (h0, 0.0))]
        top = [
            (*line.at(a + x, y), z1) for x, y in ((-h1, -0.0), (-h1, -0.13), (h1, -0.13), (h1, 0.0))
        ]
        lamps += [top, low[::-1]]
        lamps += [[low[i], low[(i + 1) % 4], top[(i + 1) % 4], top[i]] for i in range(4)]
        lens += block(line, (a - 0.12, a + 0.12), (-d + 0.05, -0.07), (z0 - 0.014, z0 + 0.01))
    b, s = plan["callbox"], plan["arch"]["out"]
    white += block(line, b["s"], (-s - b["out"], -s + 0.02), b["z"])
    a, z = b["s"][1] - 0.08, sum(b["z"]) / 2
    red += block(
        line,
        (a - 0.035, a + 0.035),
        (-s - b["out"] - 0.02, -s - b["out"] + 0.02),
        (z + 0.02, z + 0.12),
    )
    dark += block(
        line,
        (a - 0.03, a + 0.03),
        (-s - b["out"] - 0.02, -s - b["out"] + 0.02),
        (z - 0.1, z - 0.02),
    )
    m = plan["alarm"]
    red += block(
        line,
        (m["s"] - m["half"], m["s"] + m["half"]),
        (-m["out"], 0.02),
        (m["z"] - m["half"], m["z"] + m["half"]),
    )
    k, face = plan["buttons"], plan["arch"]["orders"][1][1]
    for a in k["s"]:
        dark += block(
            line, (a - 0.045, a + 0.045), (face - 0.09, face + 0.02), (k["z"] - 0.07, k["z"] + 0.07)
        )
    return [("lamp", lamps), ("lens", lens), ("white", white), ("alarm", red), ("flashing", dark)]


def _floor(plan):
    """The brick floor that runs from the forecourt through the arch to the lobby's edge, and the
    metal threshold under the doors."""
    f, a, w, g = plan["floor"], plan["arch"], plan["wall"], plan["glazing"]
    half, u = a["outer"] - 0.02, w["u"]
    faces = blocks.box((a["at"] - half, a["at"] + half), f["u"], f["z"])
    line = Line((0.0, u), 0)
    ends = a["at"] + g["mullions"][0], a["at"] + g["mullions"][-1]
    plate = block(
        line, ends, (g["front"] - 0.02, g["back"] + 0.02), (f["z"][1] - 0.05, f["z"][1] + 0.012)
    )
    return [("paving", faces), ("brass", plate)]


def parts(plan):
    return [
        ("_entrance_gable", _front(plan) + [("wall", _side(plan)), *_bands(plan)], []),
        ("_entrance_glazing", _glazing(plan), []),
        ("_entrance_roof", _roof(plan), []),
        ("_entrance_fittings", _fittings(plan), []),
        ("_entrance_floor", _floor(plan), []),
    ]
