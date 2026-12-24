"""The walls of a hall: its base storey, the four storeys over it, the two string courses, and the
bays that stand out before them with parapet gables. Pure; the hall's shared frame."""

import math

from facade import blocks, mass, outline
from facade.outline import Outline
from facade.relief import Patch

from . import openings


def base(n, plan):
    """The base storey down into the ground, with the service doors and both entrances."""
    body = Outline(n["ring"], (plan["foot"], n["split"]), n["sides"])
    for column in n["columns"]:
        openings.rows(body, n, plan, column, (4,))
    low = plan["foot"] + 0.1
    recess = [v + e for v, e in zip(n["doorway"]["at"], (-0.05, 0.05), strict=True)]
    a = body.a("yard1", *recess)  # behind the portal's own recess
    body.patches["yard1"].append(Patch(*a, low, n["doorway"]["head"] + 0.05, 0.4, "base"))
    openings.doorway(body, "bay2", n, plan["floors"]["bay2"])
    f = n["front"]
    for side, doors in f["doors"].items():
        for places in doors:
            openings.service(body, side, places, plan["floors"][side], f["door_head"])
    return [*body.faces("base", "roof").items(), ("base", openings.arches(body, n))]


def upper(n, plan):
    """The four storeys of windows up to the flat roof. The tower stands before it on its own."""
    ring = [tuple(p) for p in n["ring"]]
    k = n["sides"]["tower"]
    ring[k : k + 3] = [(ring[k][0], ring[k + 2][1])]  # straight on behind the tower's face
    sides = {
        name: i - 2 if i > k else i for name, i in n["sides"].items() if name not in ("tower",)
    }
    sides["front_m"] = k
    body = Outline(ring, (n["split"], n["roof"]), sides)
    joints(body, n)
    for z in n["tan"]["z"]:
        patch = Patch(*body.a(n["tan"]["side"], *n["tan"]["at"]), *z, 0.0, "tan")
        body.patches.setdefault(n["tan"]["side"], []).append(patch)
    for column in n["columns"]:
        openings.rows(body, n, plan, column, (0, 1, 2, 3))
    return list(body.faces("wall", "roof").items())


def joints(body, n):
    """The thin open joints of the stucco: level ones round the hall at the sills of two storeys,
    and upright ones on both sides of a bay's middle, as the courtyard's photograph has them."""
    j = n["joints"]
    (low, high), half, end = body.z, j["wide"] / 2, 0.02  # clear of the corners
    for side, k in body.names.items():
        long = blocks.side(body.ring, k)[1]
        wall = body.patches.setdefault(side, [])
        for z in j["level"]:
            wall.append(Patch(end, long - end, z - half, z + half, j["deep"], "joint"))
        for s in j["upright"].get(side, ()):
            a = body.a(side, s - half, s + half)
            wall.append(Patch(*a, low + end, high - end, j["deep"], "joint"))


def courses(n):
    """The two string courses round the whole hall; the upper one stops at the stair window, the
    lower one at the portal."""
    ring, at = [tuple(p) for p in n["ring"]], n["sides"]
    whole = Outline(ring, (0, 1), at)
    half = n["window"]["slit"][0] / 2 + 0.03
    slit = whole.a("tower", n["slits"]["at"] - half, n["slits"]["at"] + half)
    portal = whole.a("yard1", *n["portal"]["at"])
    made = outline.course(ring, n["courses"]["upper"], [(at["tower"], *slit)])
    return made + outline.course(ring, n["courses"]["lower"], [(at["yard1"], *portal)])


def gables(n):
    """The parapet gables over the bays before the flat roof: {"wall", "coping": faces}."""
    p, ring, wall, coping = n["parapet"], n["ring"], [], []
    for side, bay in p["bays"].items():
        k = n["sides"][side]
        line, long = blocks.side(ring, k)
        middle = abs(bay["middle"] - ring[k][0])
        top = [p["end"], p["apex"], p["end"]]
        low = [z - 0.08 for z in top]
        shape = [(0, n["roof"]), (long, n["roof"]), (long, low[2]), (middle, low[1]), (0, low[0])]
        wall += mass.upright(line, shape, (0.0, p["wall"]))
        points = [line.at(a) for a in (-0.05, middle, long + 0.05)]
        coping += blocks.strip(points, p["coping"], top)
        # beside the tower's block the parapet runs back to it at the height of the gable's end
        s, u = bay["return"], ring[k][1]
        back = 1.46 if u < 5 else 16.42
        inward = 1 if s < bay["middle"] else -1
        face = u + (p["wall"] if back > u else -p["wall"])
        box = sorted((s, s + inward * p["wall"])), sorted((face, back))
        wall += blocks.box(*box, (n["roof"], p["end"] - 0.08))
        path = [(s, face), (s, back)]
        if (inward > 0) == (back > u):
            path.reverse()
        lid = [(o, p["end"] + z) for o, z in p["coping"]]
        coping += blocks.strip(path, lid)
    for corners in ((4, 5, 6), (13, 14, 15), (26, 27, 28), (33, 34, 35)):
        points = [tuple(ring[k]) for k in corners]
        points = _cut(points, p["wall"])
        coping += blocks.strip(points, p["low"])
    return {"wall": wall, "coping": coping}


def _cut(points, short):
    """The path without its pieces beyond the wings' walls and inside the parapet gables."""
    out = []
    for p, q in ((points[0], points[1]), (points[2], points[1])):
        if p[1] == q[1]:  # along the front: it starts at the wing's wall
            s = 19.2 if q[0] < 30 else 46.4
            out.append((s, p[1]))
        else:  # beside the bay: it starts behind the gable
            out.append((p[0], p[1] + math.copysign(short, q[1] - p[1])))
    return [out[0], points[1], out[1]]


def arch(ends, crown, spring, parts=16):
    """Points (a, z) of a flat arch from its left end to its right one."""
    half, rise = (ends[1] - ends[0]) / 2, crown - spring
    r, m = (half * half + rise * rise) / (2 * rise), (ends[0] + ends[1]) / 2
    turn = math.asin(half / r)
    angles = [-turn + 2 * turn * k / parts for k in range(parts + 1)]
    return [(m + r * math.sin(t), crown - r + r * math.cos(t)) for t in angles]


def frame(n):
    """The raised frame round the three wide windows over the portal, and the panel over it."""
    f, line = n["frame"], blocks.side(n["ring"], n["sides"]["yard1"])[0]
    s0 = n["ring"][n["sides"]["yard1"]][0]
    outer, inner = (sorted(s0 - s for s in f[k]) for k in ("outer", "inner"))
    top = arch(outer, f["crown"][0], f["spring"][0], 10)
    under = arch(inner, f["crown"][1], f["spring"][1], 10)
    legs = [(outer[1], f["foot"]), *top[::-1], (outer[0], f["foot"]), (inner[0], f["foot"])]
    ring = [*legs, *under, (inner[1], f["foot"])]
    made = mass.upright(line, ring, (-f["out"], 0.05))
    p = f["panel"]
    a = sorted(s0 - s for s in p["at"])
    square = [(a[0], p["z"][0]), (a[1], p["z"][0]), (a[1], p["z"][1]), (a[0], p["z"][1])]
    # the beige field under the arch reaches over the flat roof's level, before the gable's wall
    field = [(inner[0], f["field"]), (inner[1], f["field"]), *under[::-1]]
    tan = mass.upright(line, square, (-p["out"], 0.05))
    return {"wall": made, "tan": [*tan, *mass.upright(line, field, (-0.02, 0.05))]}


def portal(n, plan):
    """The block of the courtyard entrance with its arched top, the window in it and the doors."""
    p = n["portal"]
    (s0, s1), (u0, u1), (z1, crown) = p["at"], p["u"], p["arch"]
    ring = [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]
    body = Outline(ring, (plan["foot"] - 0.03, z1), {"yard": 2})  # not in the base's plane
    panes = openings.drawn(2, plan["name"], "portal")
    openings.window(
        body, "yard", p["window"], n["heads"][3], n["window"], "wide", True, panes=panes
    )
    openings.doorway(body, "yard", n, plan["floors"]["yard"])
    line, long = blocks.side(ring, 2)
    curve = arch((0.0, long), crown, p["spring"])
    head = mass.upright(line, [(0.0, z1), (long, z1), *curve[::-1]], (0.0, u1 - u0))
    ends = {0: -0.02, len(curve) - 1: long + 0.02}  # past the block's sides
    points = [line.at(ends.get(k, a)) for k, (a, _) in enumerate(curve)]
    cornice = blocks.strip(points, p["cornice"], [z for _, z in curve])
    return [*body.faces("wall", "wall").items(), ("wall", [*head, *cornice])]
