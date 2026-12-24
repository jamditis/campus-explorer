"""The upper floors of Blanton Hall: a frame of concrete columns and beams over the whole outline,
whose bays are filled with panels, brown block and ribbon windows, and the parapet round the roof.

The body is one closed solid. Its outline lies in the plain band over the ground floor, `back`
behind the columns, so the columns stand out of it; every depth in the plan counts from the
columns' face. Pure; faces are rings of (s, u, z) that look out.
"""

import math

from facade import blocks, relief


class Side:
    """A side of the building. `at` takes depths from the columns' face, `skin` those from the
    body's, and at the ends of the side the skin goes on to the next one at every depth."""

    def __init__(self, ring, k, back):
        self.line, self.long = blocks.side(ring, k)
        self.back, self.lean = back, []
        for a, b, c in ((k - 1, k, k + 1), (k, k + 1, k + 2)):
            p, q, r = (ring[i % len(ring)] for i in (a, b, c))
            turn = math.atan2(r[1] - q[1], r[0] - q[0]) - math.atan2(q[1] - p[1], q[0] - p[0])
            self.lean.append(math.tan(turn % (2 * math.pi) / 2))

    def at(self, a, d=0.0):
        d += self.back
        if a < 1e-6:
            a += d * self.lean[0]
        elif a > self.long - 1e-6:
            a -= d * self.lean[1]
        return self.line.at(a, d)


def spans(plan, name):
    """The columns of a side from left to right as pairs of `a`; the plan gives them one by one or
    as (middle, width, step, how many), along s or along the side itself."""
    n, long = plan["sides"][name], blocks.side(plan["ring"], plan["sides"][name]["side"])[1]
    out = []
    for p in n["pilasters"]:
        if len(p) == 2:
            out.append(tuple(p))
        else:
            c, w, step, many = p
            out += [(c + i * step - w / 2, c + i * step + w / 2) for i in range(many)]
    out = sorted(along(plan, name, *p) for p in out)
    return [(max(a, 0.0), long if b > long - 0.1 else b) for a, b in out]


def along(plan, name, *places):
    """Places of the plan as values of `a` on a side, from left to right."""
    n = plan["sides"][name]
    if n["at"] == "a":
        return tuple(sorted(places))
    s0 = plan["ring"][n["side"]][0]
    return tuple(sorted(abs(v - s0) for v in places))


def openings(plan, name):
    """What lies between the columns of a side: [(a0, a1, kind)] with the kinds "panel", "block",
    "slot" and "closed"; the open joint is left out."""
    n, cols, out = plan["sides"][name], spans(plan, name), []
    slots = [along(plan, name, *p) for p in n.get("slots", ())]
    closed = along(plan, name, *n["closed"]) if "closed" in n else None
    for (_, a0), (a1, _) in zip(cols, cols[1:], strict=False):
        if a1 - a0 < 0.1:
            continue
        kind = n["kind"]
        if any(abs(a0 - s[0]) < 0.1 for s in slots):
            kind = "slot"
        if closed and abs(a0 - closed[0]) < 0.1:
            kind = "closed"
        out.append((a0, a1, kind))
    return out


def window(n, a0, a1, base, pane="glass", floor=None):
    """The window of a bay on the storey at `base`: a broad pane, a mullion and a narrow sash at
    the right in one frame, with a dark groove along its head. `pane` is what one sees in the broad
    pane. In the porch the window stands on a band, whose top is `floor`."""
    p = relief.Patch
    f, g, more = n["frame"], n["glass"], 0.0 if floor is None else n["porch_recess"]
    z0, z1 = (base + v for v in f["z"])
    g0, g1 = (base + v for v in g["z"])
    if floor is not None:
        z0, g0 = floor, floor + 0.02
    right = a1 - n["right"]
    left = right - n["sash"]
    e = n["stile"]
    return [
        p(a0, a1, z0, z1, f["d"] + more, "frame"),
        p(a0, a1, *(base + v for v in f["head"]), f["d"] + more + 0.02, "groove"),
        p(a0 + n["left"], left - n["mullion"], g0, g1, g["d"] + more, pane),
        p(left, right, g0, g1, n["sash_d"] + more, "frame"),
        p(left + e, right - e, g0 + e, g1 - e, n["sash_d"] + more + 0.03, "screen"),
    ]


def bay(plan, a0, a1, kind, base, top, pane="glass"):
    """One storey between two columns, from the sloped top of its beam to the next beam."""
    p, n = relief.Patch, plan["bay"]
    if kind == "closed":
        return [p(a0, a1, base, top, n["block"]["d"], "block")]
    if kind == "slot":
        n, z = plan["slot"], base + plan["slot"]["rail"]
        return [
            p(a0, a1, base, top, n["d"] - 0.05, "black"),
            p(a0 + 0.05, a1 - 0.05, base, z - 0.03, n["d"], "glass"),
            p(a0 + 0.05, a1 - 0.05, z + 0.03, top, n["d"], "glass"),
        ]
    out = [p(a0, a1, base, top, n["panel"]["d"], "panel")]
    storey = base - plan["beam"]["z"][1]
    out += window(n, a0, a1, storey, pane)
    if kind == "block":
        b, s = n["block"], n["sill"]
        out.append(p(a0, a1, base, storey + b["top"], b["d"], "block"))
        out.append(p(a0, a1, storey + s["z"][0], storey + s["z"][1], s["d"], "frame"))
    return out


def patches(plan, name):
    """Everything on a side, with depths from the columns' face."""
    p, lv, beam = relief.Patch, plan["levels"], plan["beam"]
    side = plan["sides"][name]
    long, back = blocks.side(plan["ring"], side["side"])[1], plan["back"]
    bays = openings(plan, name)
    out = [p(0, long, lv["pilaster"], lv["band"], back, "band")]
    ends, blinds = plan["storeys"], side.get("blinds", ())
    for i, (base, above) in enumerate(zip(ends, ends[1:], strict=False)):
        low, high = (base + v for v in beam["z"])
        out.append(p(0, long, max(low, lv["band"]), high, beam["d"], "concrete"))
        top = above + beam["z"][0]
        for j, (a0, a1, kind) in enumerate(bays):
            pane = "blind" if [i, j] in blinds else "glass"
            out += bay(plan, a0, a1, kind, high, top, pane)
    out.append(p(0, long, top, lv["shadow"], beam["d"], "concrete"))
    if "closed" in side:
        w = plan["stair_window"]
        a, (z0, z1) = along(plan, name, *w["s"]), w["z"]
        out.append(p(*a, z0, z1, w["d"] - 0.04, "frame"))
        for h, k, what in ((z0, w["blind"], "glass"), (w["blind"], z1, "blind")):
            out.append(p(a[0] + 0.05, a[1] - 0.05, h + 0.03, k - 0.03, w["d"], what))
    short = [along(plan, name, s)[0] for s in side.get("short", ())]  # they end on the first beam
    for a, b in spans(plan, name):
        foot = lv["band"] if any(a < s < b for s in short) else lv["pilaster"]
        out.append(p(a, b, foot, lv["shadow"], 0, "concrete"))
    if name == "south_east":
        out += porch(plan, bays)
    if "joint" in side:
        a = along(plan, name, *side["joint"])
        foot = lv["pilaster"] if name != "south_east" else plan["porch"]["head"]
        out.append(p(*a, foot, lv["shadow"], 0.42, "black"))
    return [p(*q.a, *q.z, q.d - back, q.what) for q in out]


def in_porch(plan, a0):
    """Whether the bay that begins at `a0` of the south-east front lies over the porch."""
    left, right = along(plan, "south_east", *plan["porch"]["s"])
    return left < a0 < right - 1


def porch(plan, bays):
    """Over the porch: the hole, the broad band with the name and the windows that stand on it,
    deeper than the others and without a lower panel."""
    p, n = relief.Patch, plan["porch"]
    base, above = plan["storeys"][1:3]
    top = above + plan["beam"]["z"][0]
    sizes, out = dict(plan["bay"], porch_recess=n["recess"] - plan["bay"]["glass"]["d"]), []
    for j, (b0, b1, _) in enumerate(bays):
        if in_porch(plan, b0):
            pane = "blind" if [1, j] in plan["sides"]["south_east"]["blinds"] else "glass"
            out.append(p(b0, b1, n["band"], top, n["recess"] - 0.02, "panel"))
            out += window(sizes, b0, b1, base, pane, n["band"])
    a0, a1 = along(plan, "south_east", *n["s"])
    out.append(p(a0, a1, n["head"], n["band"], 0, "concrete"))
    return [*out, p(a0, a1, plan["levels"]["soffit"], n["head"], 0, None)]


def body(plan):
    """The upper floors as one closed solid: its sides, the porch cut into it, the soffit over the
    ground floor and the roof."""
    lv, ring = plan["levels"], [tuple(p) for p in plan["ring"]]
    sides = {
        n["side"]: (name, Side(ring, n["side"], plan["back"])) for name, n in plan["sides"].items()
    }
    made = []
    for k in sorted(sides):
        name, line = sides[k]
        ends = (0.0, line.long), (lv["soffit"], lv["roof"])
        made.append(relief.skin(line, *ends, patches(plan, name), face="concrete"))
    out = relief.merged(*made)
    edge, front = relief.rim(out), sides[0][1]
    n, back = plan["porch"], plan["back"]
    low, high = lv["soffit"], n["head"]
    a0, a1 = along(plan, "south_east", *n["s"])
    # the edge of the porch in the front: up one side, along the top and down the other
    left = relief.walk(edge, (*front.at(a0), low), (*front.at(a0, -back), high))
    right = relief.walk(edge, (*front.at(a1, -back), high), (*front.at(a1), low))
    head = relief.walk(edge, left[-1], right[0])
    way = [(s, ring[0][1] + d) for s, d in n["way"]]
    out["block"] += [[*left[::-1], (*way[0], low), (*way[0], high)]]
    out["block"] += [
        [(*p, low), (*q, low), (*q, high), (*p, high)] for p, q in zip(way, way[1:], strict=False)
    ]
    out["block"] += [[*right[::-1], (*way[-1], high), (*way[-1], low)]]
    out["soffit"] = [[*head[::-1], *((*p, high) for p in way)]]
    under = [*((*p, low) for p in way), *relief.walk(edge, right[-1], left[0])]
    out["soffit"].append(under[::-1])
    ends = [(*sides[k][1].at(0.0), lv["roof"]) for k in (0, 3)]
    out["roof"] = [[*relief.walk(edge, *ends[::-1])[1:], *relief.walk(edge, *ends)[1:]][::-1]]
    return list(out.items())


def slopes(plan):
    """The sloped top of every beam, in the bays: a wedge that runs into the panel behind it and
    into the columns beside it."""
    faces, beam, ring = [], plan["beam"], plan["ring"]
    for name, n in plan["sides"].items():
        line = blocks.side(ring, n["side"])[0]
        for i, base in enumerate(plan["storeys"][:-1]):
            low, high = base + beam["z"][1], base + beam["slope"]
            for a0, a1, _ in openings(plan, name):
                if name == "south_east" and i < 2 and in_porch(plan, a0):
                    continue
                cut = [(beam["d"] + 0.004, low), (0.25, low - 0.03), (0.25, high)]
                a, b = ([(*line.at(v, d), z) for d, z in cut] for v in (a0 - 0.03, a1 + 0.03))
                faces += [a[::-1], b]
                faces += [[a[j - 1], a[j], b[j], b[j - 1]] for j in range(3)]
    return faces


def parapet(plan):
    """The parapet in lengths of two bays with open joints between them; it goes round the corners
    in one piece. A joint that is broader than the others has its width in the plan."""
    n, ring = plan["parapet"], [tuple(p) for p in plan["ring"]]
    stops = []  # (side, a of a joint or None at the corner it begins with, width)
    for k in range(len(ring)):
        stops.append((k, None, 0.0))
        stops += [(k, *(a if isinstance(a, list) else (a, n["gap"]))) for a in n["joints"][str(k)]]
    first = next(i for i, s in enumerate(stops) if s[1] is not None)
    stops = stops[first:] + stops[:first] + [stops[first]]
    faces, points = [], []
    for k, a, gap in stops:
        line = blocks.side(ring, k)[0]
        if a is None:
            points.append(ring[k])
            continue
        if points:
            faces += blocks.strip([*points, line.at(a - gap / 2)], n["profile"])
        points = [line.at(a + gap / 2)]
    return faces


def parts(plan):
    """[(label, [(material key, faces)], rods)]."""
    return [
        ("", body(plan), []),
        ("_beam_slopes", [("concrete", slopes(plan))], []),
        ("_parapet", [("concrete", parapet(plan))], []),
    ]
