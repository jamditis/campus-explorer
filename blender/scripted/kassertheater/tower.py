"""The tower of the Kasser Theater from the terrace to its flat roof. Pure: a part is a list of
(material key, faces); a face is a ring of (s, u, z) that looks out.

Every face of the tower has its own line on which `a` is 0 in the middle and grows to the right as
seen from outside: north on the front, toward the plaza on the south face.
"""

from facade import lowroof
from facade.lines import Line, heading
from facade.relief import Patch, merged, rim, skin, walk, window

SIDES = ("front", "north", "west", "south")  # anticlockwise as seen from above
WIDE = 0.014  # a joint in the stucco or between two pieces of metal


class Square:
    """The faces of a square block in the tower's frame, `half` wide from its middle."""

    def __init__(self, tower, half):
        self.half = half
        (s, u), self.face = tower["centre"], {}
        for k, side in enumerate(SIDES):
            way = tower["turn"] + 90 * k
            x, y = heading(way)
            self.face[side] = Line((s + half * x, u + half * y), way + 90)

    def corner(self, side, d=0.0):
        """The corner at the right end of a face, `d` inside the block."""
        return self.face[side].at(self.half - d, d)

    def ring(self, d, z):
        """The outline `d` inside the faces, anticlockwise, at the level `z`."""
        return [(*self.corner(side, d), z) for side in SIDES]


def grooves(joints, wide=WIDE, deep=0.01, what="wall"):
    """Thin joints as patches: {"a": (a0, a1), "z": height} or {"a": place, "z": (z0, z1)}."""
    out = []
    for a, z in joints:
        (a0, a1), (z0, z1) = (
            v if isinstance(v, (tuple, list)) else (v - wide / 2, v + wide / 2) for v in (a, z)
        )
        out.append(Patch(a0, a1, z0, z1, deep, what))
    return out


def bay(t):
    """The patches of the big window's bay, the same on the front and on the south face: metal
    panels a little behind the wall from the coping down to the ground window, ribs on them, and the
    window with its double post and the fin that stands out from it to the wall's face."""
    b, w = t["bay"], t["big"]
    half, back, rib = b["half"], b["back"], b["rib"] / 2
    (z0, z1), (low, high), wide = w["z"], b["z"], w["bar"]
    out = [Patch(-half, half, low, high, back, "panel")]
    for at, span in ((b["ribs_over"], (z1, high)), (b["ribs_under"], (low, z0))):
        out += [Patch(x - rib, x + rib, *span, 0.0, "panel") for x in (-at, at)]
    out += [Patch(-half, half, *z, 0.0, "panel") for z in (b["drip"], b["sill"])]
    out += window((-half, half), (z0, z1), w["back"], wide, w["posts"], w["rails"])
    out.append(Patch(-w["middle"], w["middle"], z0, z1, w["back"], "maroon"))
    return [*out, Patch(-w["fin"] / 2, w["fin"] / 2, z0, z1, 0.0, "maroon")]


def lights(t, side):
    """The smaller windows of a face: [(window, a0, a1), ...], `window` from the plan."""
    out = []
    for w in t["windows"]:
        a, b = w["a"]
        for name, sign in w["on"]:
            if name == side:
                out.append((w, *sorted((sign * a, sign * b))))
    return out


def patches(t, side):
    """Everything on a face that does not lie in the wall's plane."""
    half, out = t["half"], []
    base, over = t["base"], t["over_porch"]
    if side in t["ground"]:
        a0, a1 = t["ground"][side]
        out.append(Patch(-half, half, t["foot"], base["top"], -base["out"], "wall"))
    out += grooves([(a, (over, t["top"])) for a in t["joints"].get(side, ())])
    if side in t["joint"]:
        out += grooves([(t["joint"][side], t["joint"]["z"])])
    if side in t["ground"]:
        out += bay(t)
    for w, a, b in lights(t, side):
        foot = w["z"][0] - w["sill"]["tall"] + 0.03
        out.append(Patch(a, b, foot, w["z"][0], w["back"], "maroon"))
        out += window((a, b), w["z"], w["back"], w["bar"], (), w.get("rails", ()))
    if side in t["ground"]:  # the rest of the ground floor belongs to the arcades
        gaps = [(x, y) for x, y in ((-half, a0), (a1, half)) if y > x]
        out += [Patch(*gap, t["foot"], over, 0.0, None) for gap in gaps]
    return out


def walls(t):
    """The four walls with all their windows and the flat roof behind the parapet, one closed
    shell. Down to the terrace stand only the parts of the front and of the south face that the two
    arcades leave free; elsewhere the walls end over the arcades' ceilings."""
    square, top, over, foot = Square(t, t["half"]), t["top"], t["over_porch"], t["foot"]
    half, joint = t["half"], t["joint"]["z"]
    levels = [joint - WIDE / 2, joint + WIDE / 2, t["base"]["top"]]
    skins = []
    for side in SIDES:
        z0 = foot if side in t["ground"] else over
        marks = [(e * half, z) for e in (-1, 1) for z in (over, *levels) if z > z0]
        line, all_round = square.face[side], (True, True)
        skins.append(skin(line, (-half, half), (z0, top), patches(t, side), all_round, marks))
    out = merged(*skins)
    edge = rim(out)
    west, east = t["roof"]  # the flat roof falls to the west
    roof, lid = square.ring(t["parapet"], east), square.ring(t["parapet"], top)
    roof[1:3] = [(*p[:2], west) for p in roof[1:3]]
    out["wall"] += rings(edge, square.ring(0, top), lid, up=True)
    out["dark"] = [[lid[k - 1], lid[k], roof[k], roof[k - 1]] for k in range(4)] + [roof]
    # the two legs on the terrace: their ends, their backs and undersides
    front, south, out_ = square.face["front"], square.face["south"], t["base"]["out"]
    n, w, thick = t["ground"]["front"][1], t["ground"]["south"][0], t["leg"]
    back = [south.at(w, thick), square.corner("south", thick), front.at(n, thick)]
    low, high = ([(*p, z) for p in back] for z in (foot, over))
    west = walk(edge, (*south.at(w), over), (*south.at(w, -out_), foot))
    north = walk(edge, (*front.at(n, -out_), foot), (*front.at(n), over))
    under = walk(edge, north[-1], west[0])
    out["wall"] += [
        [*north[::-1], low[2], high[2]],
        [*west[::-1], high[0], low[0]],
        [low[2], low[1], high[1], high[2]],
        [low[1], low[0], high[0], high[1]],
        [*walk(edge, west[-1], north[0])[::-1], *low],
        [*under[::-1], high[2], high[1], high[0]],
    ]
    return list(out.items())


def rings(edge, outer, inner, up):
    """The four level strips between the open edges along the corners `outer` and the corners
    `inner`: the top of a parapet, or its underside."""
    out = []
    for k in range(4):
        ends = (outer[k], outer[k - 1]) if up else (outer[k - 1], outer[k])
        along = walk(edge, *ends)[::-1]
        out.append([*along, inner[k], inner[k - 1]] if up else [*along, inner[k - 1], inner[k]])
    return out


def crossed(line, along, back, what):
    """A side of a band's top with its joints running over it: the parts between them, the thin
    strips, and the points where these reach the inner edge. `along` is the outer edge from left to
    right with the notches of the joints, `back` the inner edge's right and left end."""
    wide, z = line.reach(back[0][:2])[1], back[0][2]
    out, strips, ends, part = [], [], [], [along[0]]
    for p in along[1:]:
        a, d = line.reach(p[:2])
        part.append(p)
        if not 1e-3 < d < wide - 1e-3:
            continue
        ends.append((*line.at(a, wide), z))
        if len(ends) % 2:  # a joint's left edge ends the part before it, its right edge begins one
            out.append([*part, ends[-1], *(ends[-2:-1] or [back[1]])])
        else:
            strips.append([*part, ends[-1], ends[-2]])
        part = [p]
    out.append([*part, back[0], *(ends[-1:] or [back[1]])])
    return [(what, out), ("gutter", strips)], ends


def band(t, outer, inner, z, inside, joints, what):
    """A closed ring round the tower, `outer` to `inner` from its middle: `z` is its foot and top
    outside, `inside` the same at its back, `joints` the places of its joints on every side."""
    square = Square(t, outer)
    skins = [
        skin(square.face[side], (-outer, outer), z, cuts, (True, True), face=what)
        for side in SIDES
        for cuts in [grooves([(a, z) for a in joints[side]], what="shade")]
    ]
    out = merged(*skins)
    edge = rim(out)
    low, high = (square.ring(outer - inner, v) for v in inside)
    out[what] += rings(edge, square.ring(0, z[0]), low, up=False)
    for k, top in enumerate(rings(edge, square.ring(0, z[1]), high, up=True)):
        parts, ends = crossed(square.face[SIDES[k]], top[:-2], top[-2:], what)
        out = merged(out, dict(parts))
        out[what].append([high[k - 1], *ends, high[k], low[k], low[k - 1]])
    return list(out.items())


def bar(line, a0, a1, profile):
    """A closed bar along a wall; `profile` is an anticlockwise ring of (out, z)."""
    return lowroof.bracket(line, (a0 + a1) / 2, a1 - a0, profile)


def sill(line, w, a, b):
    """A window's sill, a metal strip as wide as the window from the frame out over the wall."""
    p, z = w["sill"], w["z"][0]
    low, lip, back = z - p["tall"], z - p["fall"], -w["back"] - 0.01
    ring = [(back, low), (p["out"], low), (p["out"], lip), (back, z)]
    return bar(line, a - p["ear"], b + p["ear"], ring)


def fittings(t):
    """What stands proud of the walls: the coping, the bright sills, a small lamp."""
    square, c, sills, slim, lamps = Square(t, t["half"]), t["coping"], [], [], []
    for side in SIDES:
        for w, a, b in lights(t, side):
            (slim if w["sill"].get("white") else sills).extend(sill(square.face[side], w, a, b))
    for side, a, z in t["lamps"]:
        ring = [(-0.02, z - 0.05), (0.09, z - 0.05), (0.11, z), (0.09, z + 0.05), (-0.02, z + 0.05)]
        lamps += bar(square.face[side], a - 0.05, a + 0.05, ring)
    top = band(t, c["outer"], c["inner"], c["z"], c["inside"], c["joints"], "maroon")
    return [*top, ("silver", sills), ("wall", slim), ("bronze", lamps)]
