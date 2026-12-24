"""The hipped red roofs of the halls and the clubhouse with their eaves: sheet, caps, soffit,
gutter, snow rails, brackets on the walls and downpipes. Pure; `rect` is a roof's lip in plan."""

from itertools import pairwise

from facade import blocks, lowroof, metalroof
from facade.lines import Line
from facade.relief import merged


def corners(rect):
    s0, s1, u0, u1 = rect
    return [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]


def hipped(rect, lip, slope, soffit, n, cut=None):
    """{material key: faces} of one roof; its soffit is a level plate at the height `soffit`. With
    a `cut` (s0, s1, u) a tower stands there: the roof leaves out what lies between the two values
    of s before that value of u."""
    planes, ring = metalroof.hip(rect, lip, slope), corners(rect)
    e, lines, under = n["gutter"][1] + 0.034, metalroof.hips(planes), lip - metalroof.SHEET
    inner = rect[0] + e, rect[1] - e, rect[2] + e, rect[3] - e
    parts, plates, gap = [planes], [inner], 0.02  # the gutter ends behind the sheet's cut edge
    if cut:
        s0, s1, u = cut
        before = [metalroof.clipped(p, 1, u, -1) for p in planes]
        parts = [[metalroof.clipped(p, 1, u, 1) for p in planes]]
        parts += [[metalroof.clipped(p, 0, s, w) for p in before] for s, w in ((s0, -1), (s1, 1))]
        parts = [[p for p in part if p] for part in parts]
        lines = [(p, q) for p, q in lines if not (s0 < p[0] < s1 and p[1] < u)]
        plates = [(*inner[:2], u, inner[3]), (s1, inner[1], inner[2], u)]
        ring = [(s1 + gap, rect[2]), *ring[1:], (rect[0], u + gap)]
        if s0 > rect[0]:
            ring[-1:] = [(rect[0], rect[2]), (s0 - gap, rect[2])]
            plates.append((inner[0], s0, inner[2], u))
    made = merged(*(metalroof.sheet(part, n["seams"], under) for part in parts if part))
    caps = {"red": metalroof.caps(planes, n["caps"], lines)}
    edge = metalroof.eave(ring, lip, {**n, "drop": lip - soffit}, closed=not cut)
    boards = []
    for a0, a1, b0, b1 in plates:
        boards += blocks.box((a0, a1), (b0, b1), (soffit, lip - 0.07))
    rails = []
    for p, q in pairwise(ring if cut else [*ring, ring[0]]):
        rails += metalroof.rail((*p, lip), (*q, lip), slope, n["rail"], n["rail"]["back"] + 0.03)
    return merged(made, caps, {"bronze": edge["bronze"], "soffit": boards, "rail": rails})


def wall(side, s, u):
    """A wall of a block between two values of s and of u, and what turns a place on it into the
    line's `a`: the front looks toward -u, the back toward +u."""
    if side == "front":
        return Line((0.0, u[0]), 0), lambda v: v
    if side == "back":
        return Line((0.0, u[1]), 180), lambda v: -v
    if side == "right":
        return Line((s[1], 0.0), 90), lambda v: v
    return Line((s[0], 0.0), 270), lambda v: -v


def brackets(side, places, s, u, top, size):
    """Black brackets on a wall under the soffit at the height `top`."""
    wide, high, reach = size
    line, a = wall(side, s, u)
    return [f for v in places for f in metalroof.arm(line, (a(v), top), wide, high, reach)]


def pipe(side, place, s, u, z, rect, n, box=None):
    """A square downpipe from the gutter over the soffit's edge down the wall to `z[0]`, with
    straps. `rect` is the lip of the roof (s0, s1, u0, u1); `box` are the two heights of a
    conductor head on the way, where it has one."""
    line, a = wall(side, s, u)
    over = {"front": u[0] - rect[2], "back": rect[3] - u[1], "right": rect[1] - s[1]}
    reach = over.get(side, s[0] - rect[0]) - 0.095  # the middle of the gutter
    wide, x = n["pipe"], a(place)
    low, high = z
    way = [(*line.at(x, -0.09), low), (*line.at(x, -0.09), high - 0.75)]
    way += [(*line.at(x, -reach), high - 0.12), (*line.at(x, -reach), high + 0.1)]
    along = line.w
    made = lowroof.square_pipe(way, wide, along)
    strap = [(-0.02, 0), (0.16, 0), (0.16, 0.05), (-0.02, 0.05)]
    for h in (low + 1.2, (low + high) / 2, high - 1.36):
        ring = [(o, h + dz) for o, dz in strap]
        made += lowroof.bracket(line, x, wide + 0.05, ring)
    if box:
        head = [(-0.02, box[0] + 0.12), (0.03, box[0]), (0.17, box[0]), (0.22, box[0] + 0.12)]
        head += [(0.22, box[1]), (-0.02, box[1])]
        made += lowroof.bracket(line, x, wide + 0.14, head)
    return made


def stack(s, u, z):
    """A white vent pipe on a slope at the height `z`."""
    skin, caps = blocks.turned((s, u), [(0.07, z - 0.1), (0.07, z + 0.42)], 8)
    return {"round white": skin, "white": caps}


def scoop(n, height):
    """A vent hood on a slope that falls along s: a low red box along the slope with a wider
    white mouth at its upper end. `n` is its middle (s, u), its length and half its width;
    `height(s)` is the roof's height."""
    s, u, long, half = n
    ends = sorted((s - long / 2, s + long / 2), key=height)

    def body(way, wide, top):
        corners = ((-wide, -0.1), (wide, -0.1), (wide, top), (-wide, top))
        rows = [[(v, u + e, height(v) + h) for e, h in corners] for v in way]
        return metalroof._oriented(lowroof.tube(rows))

    back = ends[1] + (0.3 if ends[1] > ends[0] else -0.3)
    inner = ends[1] + (-0.03 if ends[1] > ends[0] else 0.03)
    return {
        "red": body(ends, half, 0.42),
        "white": body((inner, back), half + 0.12, 0.3),
    }
