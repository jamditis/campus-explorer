"""The south arcade of the Kasser Theater: the covered way from the terrace, past the tower, to the
door of Red Hawk Deck. Its arched wall over the street with the corner pier, the wall behind it, the
hall's end and the level floor. Pure, like porch.py: a part is a list of (material key, faces).
glassbay.py adds the lobby's glass bay by the tower, galleryfit.py rails and lamps, galleryroof.py
the roof and street.py the wall under the arches. The far end is Red Hawk Deck's stair tower, into
whose wall everything here runs; its door is in redhawkdeck/way_in.py.

Along the arched wall `a` is, but for a few thousandths, the frame's s; `d` counts from its outer
face to the north, across the way.
"""

from facade import lowroof, masonry
from facade.lines import Line, grown
from kasseraccess import terrace

from .porch import PROUD, inset, tower_face


class Gallery:
    """The lines the south arcade follows, from the plan's measured numbers."""

    def __init__(self, plan):
        g = plan["gallery"]
        self.plan, self.thick, self.west, self.east = g, g["thick"], g["west"], g["end"]["at"]
        # the wall under the arches runs on, thinner, to the joint where the terrace's begins
        self.past = g["curb"]["to"] - g["street"]["groove"][0] / 2
        self.outer = Line(g["outer"]["start"], g["outer"]["heading"])
        self.inner, self.back = (inset(self.outer, g[k]) for k in ("thick", "back"))
        self.end = Line(self.outer.at(self.east), g["end"]["heading"])
        self.hall = Line((g["hall_end"], 0.0), 90)
        self.tower = tower_face(plan["tower"], "south")
        r = g["arches"]
        self.half = r["wide"] / 2
        self.middles = [r["first"] + i * r["pitch"] for i in range(r["count"])]
        self.piers = [(a + b) / 2 for a, b in zip(self.middles, self.middles[1:], strict=False)]
        self.corner = self.back.cross(self.hall)  # where the wall behind ends


def arches(g):
    """The openings of the arched wall from west to east, down to where the sill course lies."""
    r = g.plan["arches"]
    ends = [(m - g.half, m + g.half) for m in g.middles]
    return [masonry.arch(*e, r["crown"], foot=r["sill"] - PROUD) for e in ends]


def joints(g):
    """Where the wall under the arches has its joints: at every pier and every arch's middle."""
    half = g.plan["arches"]["pitch"] / 2
    at = [g.middles[0] + i * half for i in range(-1, 2 * len(g.middles))]
    return [a for a in at if a > g.west + 0.3]


def sill(g):
    """The white course under the arches and the piers, a little proud of the wall on both sides.
    Its last stone lies under the corner pier and on the low wall between that and the terrace's,
    whose coping goes on from there."""
    cuts, at, curb = [g.west + 0.02, *joints(g)], g.outer.at, g.plan["curb"]
    d, z = (-PROUD, g.thick + PROUD), (g.plan["joint"][1], g.plan["arches"]["sill"])
    stones = [(a + 0.004, b - 0.004) for a, b in zip(cuts, cuts[1:], strict=False)]
    first, pier, end = cuts[-1] + 0.004, g.east - 0.02, curb["to"] - 0.004
    inner = curb["inner"] + PROUD
    last = [at(first, d[1]), at(first, d[0]), at(end, d[0])]
    last += [(end, inner), (pier, inner), at(pier, d[1])]
    out = [f for ends in stones for f in masonry.block(g.outer, ends, d, z)]
    return [*out, *masonry.prism(last, *z)]


def walls(g):
    """The arched wall and the end wall by the terrace as one closed shell, the impost band on the
    piers, the sill course, and the dark bed of the joint under it."""
    # the sill course hides the wall's foot
    p, t, z = g.plan, g.thick, (g.plan["joint"][1] + PROUD, g.plan["top"])
    out, in_ = (g.end.cross(g.inner, d) for d in (0, t))
    skew = g.outer.reach(g.end.at(out))[0] - g.east
    nook, rounds = g.outer.reach(g.end.at(in_, t))[0], []
    faces = masonry.wall(
        g.outer, (g.west, g.east), z, t, arches(g), most=1.2, skew=(0.0, skew),
        caps=(True, False), joints=[(nook, g.east)], rounds=rounds,
    )  # fmt: skip
    ring = [(*g.outer.at(g.east), z[0]), (*g.end.at(out), z[0])]
    faces.append([*ring, *((*q[:2], z[1]) for q in reversed(ring))])
    # the way in from the terrace, under a lintel from the corner pier's leg to a short pier by the
    # tower
    e, stop = p["end"], inset(g.tower, 0.25)
    far = [g.end.cross(stop, d) for d in (0, t)]
    faces += masonry.wall(
        g.end, (out, far[0]), z, t, [masonry.flat(*e["open"], e["head"])], most=1.2,
        skew=(in_ - out, far[1] - far[0]), caps=(False, True),
    )  # fmt: skip
    bands = [masonry.prism(grown(r, p["impost"]["out"]), *p["impost"]["z"]) for r in rings(g)]
    lo, hi = p["joint"]
    bed = (g.west + 0.02, g.past), (0.03, 0.3), (lo - 0.05, hi + 0.05)
    return [
        ("wall", [*faces, *(f for band in bands for f in band)]),
        ("round wall", rounds),
        ("coping", sill(g)),
        ("shade", masonry.block(g.outer, *bed)),
    ]


def rings(g):
    """The outlines of the piers: ten between two arches and the corner pier with its leg."""
    t, at, end, leg = g.thick, g.outer.at, g.end, g.plan["end"]["open"][0]
    out = []
    for m, n in zip(g.middles, g.middles[1:], strict=False):
        a, b = m + g.half, n - g.half
        out.append([at(a), at(b), at(b, t), at(a, t)])
    a, nook = g.middles[-1] + g.half, end.at(end.cross(g.inner, t), t)
    return [*out, [at(a), end.at(0), end.at(leg), end.at(leg, t), nook, at(a, t)]]


def lobby(g):
    """The wall behind the arches with its windows, the door and the skirting, and what shows of the
    hall's end before the glass bay."""
    p, z = g.plan, (131.5, g.plan["top"])
    w, d, level = p["window"], p["door"], p["floor"]["level"]
    back, hall = (inset(e, -PROUD) for e in (g.back, g.hall))
    corner, stop = back.cross(hall), hall.cross(inset(g.outer, p["bay"]["back"]))
    lights = [(a, b, *w["z"]) for a, b in p["windows"]]
    cut = [(a, b, z0 - PROUD, z1) for a, b, z0, z1 in lights]  # on under the sill, as in porch.py
    door = (*d["a"], level - 0.05, d["head"])
    made = [
        masonry.panel(back, (g.west, corner), z, 0.3, [*cut, door], 0.15),
        masonry.panel(hall, (hall.cross(back) + 0.3, stop + 0.2), z, 0.3, [], 0.0),
    ]
    bars, stone = [], []
    for x in lights:
        third, foot = (x[1] - x[0]) / 3, (x[2] - 0.06, x[2])
        bars += masonry.frame(back, x, (0.09, 0.16), w["bar"], [x[0] + third, x[1] - third])
        bars.append(masonry.block(back, (x[0] - 0.06, x[1] + 0.06), (-0.04, 0.1), foot))
    leaf, stile = (*d["a"], level, d["head"]), d["stile"]
    bars += masonry.frame(back, leaf, (0.08, 0.16), stile, (), [d["rail"]])
    low = (level + stile, d["rail"] - stile / 2)
    bars.append(masonry.block(back, (leaf[0] + stile, leaf[1] - stile), (0.11, 0.16), low))
    out, skirt = p["skirting"]["out"], (level - 0.05, level + p["skirting"]["high"])
    for line, a, b in (
        (back, g.west + 0.02, d["a"][0] + out),  # it turns into the door's reveal
        (back, d["a"][1] - out, corner + out),
        (hall, hall.cross(back) + 0.1, stop + 0.05),
    ):
        stone += masonry.block(line, (a, b), (-out, 0.1), skirt)
    return [
        *((key, [f for m in made for f in m[key]]) for key in ("wall", "glass")),
        ("maroon", [f for bar in bars for f in bar]),
        ("base", stone),
    ]


def outline(g):
    """The floor in two convex parts that share the line where the hall ends: the way under the
    arches, and from there to the terrace. The edges lie inside the walls."""
    f, x = g.plan["floor"], g.plan["hall_end"] - 0.2
    (south, north), west, cross = f["corners"], g.west + 0.2, Line((x, 0), 90)
    start = g.outer.at(west, 0.5)
    turn = (x, start[1] + (x - start[0]) / (f["east"] - start[0]) * (south - start[1]))
    wall = inset(g.back, 0.1)
    bend, nook = (x, cross.cross(wall)), (x, cross.cross(inset(g.tower, 0.2)))
    way = [start, turn, bend, wall.at(west)]
    return way, [turn, (f["east"], south), (f["east"], north), nook, bend]


def floor(g):
    """The floor, dead level: slabs with a joint at every pier, at every arch's middle and along
    the way, and the drain's cover set flush among them. It meets the terrace's floor edge to
    edge."""
    f, wide, (a, d) = g.plan["floor"], terrace.JOINT, g.plan["drain"]
    middle, count = (g.thick + g.plan["back"]) / 2, (f["east"] - g.middles[0]) / f["slab"]
    lines = (
        [g.middles[0] + i * f["slab"] for i in range(round(count))],
        [middle, middle + f["slab"]],
    )
    hole = (a, a + 0.3), (d, d + 0.25)
    rows, columns = (
        sorted([*h, *(x - wide for x in at), *(x + wide for x in at)])
        for at, h in zip(lines, hole, strict=True)
    )
    faces = {"slab": [], "groove": [], "bronze": []}
    for ring in outline(g):
        for strip in _strips(ring, g.outer, 0, rows):
            for cell in filter(None, _strips(strip, g.outer, 1, columns)):
                at = g.outer.reach([sum(p[k] for p in cell) / len(cell) for k in (0, 1)])
                faces[_made_of(at, lines, hole)].append([(*q, f["level"]) for q in cell])
    sides, under = lowroof.body([r for made in faces.values() for r in made], f["level"] - 0.15)
    faces["slab"] += [*sides, *under]
    return list(faces.items())


def _made_of(at, lines, hole):
    """The material of the piece of floor with its middle at (a, d)."""
    for x, row in zip(at, lines, strict=True):
        if any(abs(x - y) < terrace.JOINT for y in row):
            return "groove"
    drain = all(lo < x < hi for x, (lo, hi) in zip(at, hole, strict=True))
    return "bronze" if drain else "slab"


def _strips(ring, line, axis, cuts):
    """A convex ring cut into the pieces between `cuts`, distances along `line` (axis 0) or behind
    it (axis 1)."""
    pairs = zip([None, *cuts], [*cuts, None], strict=True)
    return [_clip(_clip(ring, line, axis, lo, 1), line, axis, hi, -1) for lo, hi in pairs]


def _clip(ring, line, axis, limit, sign):
    """The part of a convex ring on one side of `limit`; empty when nothing of it is there."""
    if limit is None:
        return ring
    out = []
    for p, q in zip(ring, [*ring[1:], *ring[:1]], strict=True):
        u, v = (sign * (line.reach(e)[axis] - limit) for e in (p, q))
        if u >= 0:
            out.append(p)
        if u * v < 0:
            out.append(tuple(a + (b - a) * u / (u - v) for a, b in zip(p, q, strict=True)))
    return out if len(out) > 2 else []
