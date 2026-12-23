"""The low half-round wing in the north-west: a curved white wall with windows over a tan stone
base, under a flat roof whose broad rim ends in a thin dark red fascia.

Pure: `parts` gives [(label, [(material key, faces), ...], rods), ...]; faces are rings of (s, u, z)
in the building's frame that look out, rods are thin round bars (material key, radius, foot, head).
The numbers are in halfround.json; its angles run from the west toward the north.
"""

import math
from itertools import pairwise

from facade import blocks, bow, relief
from facade.lines import Line
from facade.relief import Patch

from .school import BACK, BAR, JOINT, PANE, blades, gather, outward, swept

INSIDE = 13.2  # u: so far the wing runs into the old hall, whose wall stands at 13.47


def _way(p, radius, south):
    """The outline of wall or rim along what one sees, from the bay round to the old hall: the
    straight north end, the arc's ends as bearings from +s toward +u, and the south wall."""
    first, last = 90 - p["arc_ends"][1], 90 - p["arc_ends"][0]
    cs, cu = p["centre"]
    first = max(first, -89.0)
    # where the arc meets the south wall
    last = 180 - math.degrees(math.acos((cs - south) / radius))
    return bow.Bow((cs, cu), radius), first, last


def _wall(p):
    r, (z0, z1) = p["radius"]["wall"], (p["foot"], p["roof"])
    south = p["south_wall"]["wall"]
    face, first, last = _way(p, r, south)
    patches, marks, extra = _openings(p, face)
    skin = bow.skin(face, face.points(first, last, 2.2, marks), (z0, z1), patches)
    # the walls beside the arc and what lies in the hall, with the arc's own points between them
    edge = relief.rim(skin)
    arc = [face.at(b) for b in face.points(first, last, 2.2, marks)]
    inside = p["east_end"]["wall_inside"]
    end = [(s - inside, u) for s, u in p["east_end"]["rim"]]
    ring = [
        *arc,
        (south, INSIDE),
        (p["east_end"]["hall"], INSIDE),
        (p["east_end"]["hall"], end[1][1] - 0.3),
        (end[1][0], end[1][1] - 0.3),
        end[1],
        end[0],
    ]
    faces = {"wall": [], "dark": []}
    corners = [arc[-1], *ring[len(arc) :], arc[0]]
    for q, w in pairwise(corners):
        faces["wall"].append(_upright(edge, q, w, z0, z1))
    faces["wall"].append([(*q, z0) for q in ring[::-1]])
    faces["dark"].append([(*q, z1) for q in ring])
    names = {"wall": "wall_new", "dark": "roofing"}

    def key(old):
        *smooth, what = old.split()
        return " ".join([*smooth, names.get(what, what)])

    return gather([(key(k), f) for k, f in (*skin.items(), *faces.items())], extra)


def _upright(edge, q, w, z0, z1):
    """A wall from q to w with the points that the arc's skin has on its ends."""
    corners = [(*q, z0), (*w, z0), (*w, z1), (*q, z1)]
    pairs = zip(corners, [*corners[1:], corners[0]], strict=True)
    return [v for a, b in pairs for v in blocks.seam(edge, a, b)[:-1]]


def _openings(p, face):
    """The windows, the louvre, the stone base that steps down toward the south, and the joint."""
    o, z0, zoom = p["openings"], p["foot"], math.degrees(1 / face.radius)  # degrees a metre
    z = p["level_joint"]
    ends = 91 - p["arc_ends"][1], 89 - p["arc_ends"][0]
    patches = [Patch(*ends, z - JOINT / 2, z + JOINT / 2, JOINT, "wall")]
    marks, extra = [*ends], []

    def bearings(degrees):
        return sorted(90 - d for d in degrees)

    steps = [(90 - d, z) for d, z in p["base_top"]]
    stops = [b for b, _ in steps[1:]] + [90 - p["arc_ends"][0] - 0.5]
    for (b, z), end in zip(steps, stops, strict=True):
        patches.append(Patch(b, end, z0 + 0.1, z, -0.03, "base"))
        marks += [b, end]
    j = 90 - p["joint_degrees"] - 0.3
    patches.append(Patch(j - 0.04, j + 0.04, z0 + 0.1, p["roof"] - 0.1, 0.016, "wall"))
    marks += [j - 0.04, j + 0.04]
    for w in o["windows"]:
        b0, b1 = bearings(w["degrees"])
        low, high = w["z"]
        i, k = b0 + BAR * zoom, b1 - BAR * zoom
        rail = o["transom"] if low < o["transom"] - 0.2 else low + BAR / 2
        patches += [
            Patch(b0, b1, low - 0.045, low, -0.05, "wall"),
            Patch(b0, b1, low, high, BACK, "maroon"),
            Patch(i, k, rail + BAR / 2, high - BAR, BACK + PANE, "glass"),
        ]
        if rail > low + BAR:
            patches.append(Patch(i, k, low + BAR, rail - BAR / 2, BACK + PANE, "glass"))
        marks += [b0, i, k, b1]
    b0, b1 = bearings(o["louvre"]["degrees"])
    low, high = o["louvre"]["z"]
    i, k = b0 + 0.045 * zoom, b1 - 0.045 * zoom
    patches += [
        Patch(b0, b1, low, high, 0.025, "maroon"),
        Patch(i, k, low + 0.045, high - 0.045, 0.14, "gutter"),
    ]
    marks += [b0, i, k, b1]
    q, w = face.at(i, 0.0), face.at(k, 0.0)
    line, long = Line(q, math.degrees(math.atan2(w[1] - q[1], w[0] - q[0]))), math.dist(q, w)
    inside = 0.0, long, low + 0.045, high - 0.045
    extra.append(("maroon", blades(line, inside, (0.04, 0.12), 0.11)))
    return patches, marks, extra


def _rim(p):
    """The parapet: it leans out over the wall, dark on top, with the red fascia on its edge."""
    r, south = p["radius"]["rim"], p["south_wall"]["rim"]
    face, first, last = _way(p, r, south)
    arc = [face.at(b) for b in face.points(first, last, 3.0)]
    (e0, e1) = p["east_end"]["rim"]
    points = [(e1[0], e1[1] - 0.3), tuple(e0), *arc, (south, INSIDE - 0.05)]
    kept = [q for q, w in pairwise(points) if math.dist(q, w) > 0.02]
    points = [*kept, points[-1]]
    path = outward(points)
    (z0, z1), wide, roof = p["fascia"], p["rim_wide"], p["roof"]
    over = r - p["radius"]["wall"]
    curb = [(-wide, roof - 0.02), (-over, p["cornice_foot"]), (0, z0 - 0.02), (0, z1 + 0.03),
            (-wide, z1 + 0.05)]  # fmt: skip
    made = swept(
        path, curb, ["wall_new", "round wall_new", "round roofing", "roofing", "round roofing"]
    )
    band = [(-0.03, z0), (0.02, z0), (0.02, z1), (-0.03, z1)]
    ends = (points[0][0], points[0][1] + 0.04), (south, points[-1][1] + 0.04)
    path = outward([ends[0], *points[1:-1], ends[1]])
    return gather(made, swept(path, band, ["maroon", "round maroon", "maroon", "maroon"]))


def _things(p):
    """Two fans on dark curbs and a small vent pipe on the roof."""
    z, curbs, hoods = p["roof"], [], []
    for s, u in p["fans"]:
        curbs += blocks.box((s - 0.28, s + 0.28), (u - 0.28, u + 0.28), (z - 0.02, z + 0.3))
        shape = [(0.2, z + 0.28), (0.2, z + 0.45), (0.33, z + 0.47),
                 (0.35, z + 0.62), (0.22, z + 0.8), (0.08, z + 0.84)]  # fmt: skip
        round_, ends = blocks.turned((s, u), shape, 12)
        hoods += round_ + ends
    s, u = p["vent_pipe"]
    return [("roofing", curbs), ("zinc", hoods)], [
        ("iron", 0.05, (s, u, z - 0.05), (s, u, z + 0.4))
    ]


def parts(p):
    things, rods = _things(p)
    return [("_wall", _wall(p), []), ("_rim", _rim(p), []), ("_roof_things", things, rods)]
