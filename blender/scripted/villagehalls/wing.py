"""An end block of a hall: its walls over the flat roof's level, its hipped roof with the gabled
roof over the front bay, brackets and downpipes, the roof door's dormer and vents. The two wings
are each other's mirror image. Pure; places along the front count from the ridge."""

from facade import blocks, lowroof, mass, metalroof, seams
from facade.lines import Line
from facade.relief import merged

from . import roofs


def parts(n, plan, which):
    """The wing `which` (0 at the hall's left end as seen from its front, 1 at the right)."""
    w, axis = n["wing"], n["wing"]["axis"][which]
    turn = 1 if which == 0 else -1

    def along(*places):
        return sorted(axis + turn * v for v in places)

    s, u = along(*w["walls"]["s"]), w["walls"]["u"]
    soffit = w["lip"] - 0.27
    top = soffit + 0.07
    s2, u2 = along(*w["walls"]["back"][:2]), w["walls"]["back"][2]
    ring = [(s[0], u[0]), (s[1], u[0]), (s[1], u[1]), (s2[1], u[1]), (s2[1], u2), (s2[0], u2)]
    ring += [(s2[0], u[1]), (s[0], u[1])]
    walls = {"wall": blocks.shell(ring, n["roof"], top)["wall"]}
    walls = merged(walls, {"wall": [[(*p, top) for p in ring]]})
    rect = (*along(*w["rect"][:2]), *w["rect"][2:])
    roof = roofs.hipped(rect, w["lip"], w["slope"], soffit, n["eave"])
    made = merged(walls, roof, gable(n, w["gable"]["middle"][which]))
    return [
        ("_walls", list(merged(made, trims(n, plan, s, u, u2, along, which)).items()), []),
        ("_roof_gear", list(gear(n, along, turn, axis).items()), []),
    ]


def gable(n, middle):
    """The gabled roof over a front bay, which runs back into the hipped one, its wall with the
    louvre, and the dark board along its front edge."""
    g = n["wing"]["gable"]
    half, sheet, slope, (u0, u1) = g["half"], g["sheet"], g["slope"], g["u"]
    face = 0.05
    wide, low, high = g["louvre"]
    line = Line((middle, face), 0)

    def under(a):
        return g["ridge"] - 0.09 - slope * abs(a)

    c, z0 = wide / 2, n["roof"]
    front = [
        [(-c, z0), (c, z0), (c, low), (-c, low)],
        [(-half, z0), (-c, z0), (-c, low), (-c, high), (-c, under(c)), (-half, under(half))],
        [(c, z0), (half, z0), (half, under(half)), (c, under(c)), (c, high), (c, low)],
        [(-c, high), (c, high), (c, under(c)), (0.0, under(0)), (-c, under(c))],
    ]
    back = 5.0
    outline = [(-half, z0), (-c, z0), (c, z0), (half, z0), (half, under(half)), (c, under(c))]
    outline += [(0.0, under(0)), (-c, under(c)), (-half, under(half))]

    def at(a, d, z):
        return (*line.at(a, d), z)

    wall = [[at(a, 0.0, z) for a, z in ring] for ring in front]
    wall.append([at(a, back, z) for a, z in reversed(outline)])
    pairs = list(zip(outline, [*outline[1:], outline[0]], strict=True))
    wall += [
        [at(*p[:1], 0.0, p[1]), at(p[0], back, p[1]), at(q[0], back, q[1]), at(q[0], 0.0, q[1])]
        for p, q in pairs
    ]
    hole, deep = [(-c, low), (c, low), (c, high), (-c, high)], 0.11
    for p, q in zip(hole, [*hole[1:], hole[0]], strict=True):
        wall.append(
            [at(p[0], 0.0, p[1]), at(q[0], 0.0, q[1]), at(q[0], deep, q[1]), at(p[0], deep, p[1])]
        )
    dark = [[at(a, deep, z) for a, z in hole]]
    slats, count = [], round((high - low) / 0.14)
    for k in range(count):
        z = low + (k + 0.5) * (high - low) / count
        section = [(0.0, z - 0.035), (-0.06, z - 0.055), (-0.06, z - 0.035), (0.0, z + 0.015)]
        slats += _slat(line, (-c, c), section, 0.09)
    e = 0.17
    i = c - 0.016  # a little over the opening's edge
    surround = [(-c - e, low), (-i, low), (-i, high - 0.016), (i, high - 0.016), (i, low)]
    surround += [(c + e, low)]
    surround += [(c + e, high + e), (-c - e, high + e)]
    trim = mass.upright(line, surround, (-0.02, 0.05))
    sill = mass.upright(
        line,
        [
            (-c - 0.02, low - 0.08),
            (c + 0.02, low - 0.08),
            (c + 0.02, low + 0.016),
            (-c - 0.02, low + 0.016),
        ],
        (-0.04, 0.05),
    )

    ridge, foot = g["ridge"], g["ridge"] - slope * sheet
    planes = [
        [
            (middle, u0, ridge),
            (middle, u1, ridge),
            (middle - sheet, u1, foot),
            (middle - sheet, u0, foot),
        ],
        [
            (middle, u1, ridge),
            (middle, u0, ridge),
            (middle + sheet, u0, foot),
            (middle + sheet, u1, foot),
        ],
    ]
    red = _slab(planes, 0.09)
    w = n["wing"]
    reach = (ridge - w["lip"]) / w["slope"] + w["rect"][2]  # where the ridge meets the hipped roof
    short = max(u0 + 0.1, (foot - w["lip"]) / w["slope"] + w["rect"][2])
    m, rail = n["eave"]["seams"], []
    for sign in (-1, 1):
        shown = [
            (middle, u0 + 0.08, ridge),
            (middle, reach, ridge),
            (middle + sign * sheet, short, foot),
            (middle + sign * sheet, u0 + 0.08, foot),
        ]
        red += seams.ribs(shown if sign < 0 else shown[::-1], m["pitch"], m["rib"], m["high"], 0.02)
        ends = [(middle + sign * sheet, u, foot) for u in (u0, short)]
        rail += metalroof.rail(*(ends if sign > 0 else ends[::-1]), slope, n["eave"]["rail"], 0.12)
    wide_cap, high_cap = n["eave"]["caps"]["ridge"]
    red += metalroof.cap((middle, u0 + 0.02, ridge), (middle, reach, ridge), wide_cap, high_cap)
    verge = [(-sheet - 0.02, foot - 0.14), (0.0, ridge - 0.14), (sheet + 0.02, foot - 0.14)]
    verge += [(sheet + 0.02, foot + 0.12), (0.0, ridge + 0.13), (-sheet - 0.02, foot + 0.12)]
    board = mass.upright(Line((middle, u0), 0), verge, (-0.03, 0.06))
    return {
        "wall": wall,
        "void": dark,
        "bronze": [*slats, *sill, *board],
        "trim": trim,
        "red": red,
        "rail": rail,
    }


def _slat(line, a, section, d):
    """A louvre blade between two places: `section` is a ring of (out, z), `d` behind the wall."""
    left, right = ([(*line.at(x, d - o - 0.09), z) for o, z in section] for x in a)
    return metalroof._oriented(lowroof.tube([left, right]))


def _slab(planes, thick):
    """Two roof planes that share a ridge as one closed sheet with an even thickness."""
    (a, b, c, d), (_, _, f, e) = planes
    top = [d, a, f], [c, b, e]
    rows = [[*edge, *((*p[:2], p[2] - thick) for p in reversed(edge))] for edge in top]
    return metalroof._oriented(lowroof.tube(rows))


def trims(n, plan, s, u, u2, along, which):
    """The brackets under the eave and the downpipes of a wing."""
    w = n["wing"]
    b, size, soffit = w["brackets"], w["brackets"]["size"], w["lip"] - 0.27
    outer, inner = ("left", "right") if which == 0 else ("right", "left")
    s2 = along(*w["walls"]["back"][:2])
    black = roofs.brackets("front", along(*b["front"]), s, u, soffit, size)
    black += roofs.brackets(outer, b["outer"], s, u, soffit, size)
    black += roofs.brackets(inner, b["inner"], s, u, soffit, size)
    black += roofs.brackets("back", along(*b["back"]), s2, (u[0], u2), soffit, size)
    p, foot = w["pipes"], plan["foot"] + 0.3
    lip = (*along(*w["rect"][:2]), *w["rect"][2:])
    for side, places, walls in (
        ("front", along(*p["front"]), u),
        (outer, p["outer"], u),
        (inner, p["inner"], u),
        ("back", along(*p["back"]), (u[0], u2)),
    ):
        for v in places:
            box = p["box"] if side == inner else None
            black += roofs.pipe(side, v, s, walls, (foot, soffit), lip, n, box)
    return {"bronze": black}


def gear(n, along, turn, axis):
    """What stands on a wing's roof: the dormer with the door to the flat roof, a vent hood near
    the ridge and white vent pipes."""
    w, d = n["wing"], n["wing"]["dormer"]
    lip, slope = w["lip"], w["slope"]
    half = w["rect"][1]

    def height(t):
        return lip + slope * (half - abs(t))

    s, (u0, u1) = along(*d["way"]), d["u"]
    roof = metalroof.hip((*s, u0, u1), d["lip"], d["slope"])
    made = metalroof.sheet(roof, n["eave"]["seams"])
    made = merged(
        made,
        {"red": metalroof.caps(roof, {"ridge": (0.35, 0.07), "hip": (0.3, 0.05), "past": 0.0})},
    )
    made["bronze"] = made.pop("soffit") + blocks.loop(
        roofs.corners((*s, u0, u1)),
        [
            (-0.05, d["lip"] - 0.16),
            (0.02, d["lip"] - 0.16),
            (0.02, d["lip"] - 0.01),
            (-0.05, d["lip"] - 0.01),
        ],
    )
    e = d["wall"]
    box = mass.Mass(
        along(d["way"][0] + e, d["way"][1] - e), (u0 + e, u1 - e), (lip - 0.4, d["lip"] - 0.05)
    )
    m, (wide, z0, z1) = (u0 + u1) / 2, d["door"]
    box.patch(
        "north" if turn > 0 else "south", (m - wide / 2, m + wide / 2), (z0, z1), 0.08, "void"
    )
    made = merged(made, box.faces("wall", "wall"))
    c = w["scoop"]
    here = [along(c["way"])[0], *c["box"]]
    made = merged(made, roofs.scoop(here, lambda s: height(s - axis)))
    for t, v in [*w["stacks"]["both"], *w["stacks"]["left" if turn > 0 else "right"]]:
        rise = lip + slope * min(half - abs(t), w["rect"][3] - v)  # the back slope has one too
        made = merged(made, roofs.stack(along(t)[0], v, rise))
    if turn < 0:
        g = w["goosenecks"]  # five bent pipes in a row on the right wing
        (t0, t1), z = g["t"], height(g["t"][0])
        for v in g["u"]:
            way = [(along(t0)[0], v, z - 0.15), (along(t0)[0], v, z + g["high"])]
            way += [(along(t1)[0], v, z + g["high"]), (along(t1)[0], v, z + g["mouth"])]
            skin, rest = lowroof.pipe(lowroof.rounded(way, 0.3), g["radius"], 10)
            made = merged(made, {"round steel": skin, "void": rest})
    return made
