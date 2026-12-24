"""The low east wing with its two short projections, its brown side walls and its side doors.

`x` is the hall's s on the east front and u on the walls that look south or north. The south half
is seen in photographs; the north half repeats it, as a part of its own.
"""

from coleexterior.wingwall import layers
from facade import corners
from facade.patchwork import Piece, box

from .panes import SASH, columns, rows, wedge
from .walls import sill, slab


def _light(plan, a, w, d, grid=True):
    """A window's rows between its slope and its head, with a green panel below or above, and a
    broad ribbed post in the middle or, where `post` is narrow, a plain one."""
    e, post = SASH["edge"], plan["mullion"] / 2
    c = (a[0] + a[1]) / 2
    ribbed = [(c - post, c + post)] if plan["mullion"] > 0.2 else []
    half = post if ribbed else post - SASH["stile"]
    foot = w.get("slope", w["sill"][1])
    p0, p1 = w["panel"]
    if p0 - foot < w["head"] - p1:  # the panel stands below the sashes
        stack = [
            ("panel", p0, p1, None, False),
            ("sash", p1 + SASH["rail"], w["head"] - e, w["meeting"], grid),
        ]
    else:
        stack = [
            ("sash", foot + e, p0 - SASH["rail"], w.get("meeting"), grid),
            ("panel", p0, p1, None, False),
        ]
    wide = columns(a, e, [(c - half, c + half)])
    return rows(a, (w["sill"][1], w["head"]), d, wide, stack, ribbed)


def _bay(f, c, feet, x0, x1):
    """A bay of the east front between x0 and x1 with its middle at `c`."""
    a, up, low = (c - f["half"], c + f["half"]), f["upper"], f["lower"]
    slope, back = low["apron"]["slope"], low["apron"]["back"]
    holes = [(*a, up["sill"][0], up["head"]), (*a, slope[0], low["head"])]
    plan = {"mullion": f["post"]}
    out = [*_light(plan, a, up, up["back"], False), *_light(plan, a, low, low["back"])]
    out += [sill(*a, up["sill"]), Piece(box(*a, *low["sill"]), 0.19, "sill")]
    out.append(Piece(box(*a, slope[0], low["sill"][0]), back, "buff"))
    return out, holes


def front(plan, bays, squares, plaques, ends, notches=()):
    """A stretch of the east front between its `ends`: the bays with these numbers, the brown
    blocks in the piers between them, single brown squares and dark plates; `notches` stay open."""
    f, (x0, x1), z = plan["front"], ends, (plan["foot"]["east"], plan["top"])
    pieces, holes, slopes = [], [], []
    b, half = f["bays"], f["half"]
    middles = [b["first"] + i * b["step"] for i in bays]
    for c in middles:
        made, cut = _bay(f, c, z[0], x0, x1)
        pieces, holes = pieces + made, holes + cut
        slopes.append((c - half, c + half))
    every = [b["first"] + i * b["step"] for i in sorted([*b["seen"], *b["inferred"]])]
    piers = [(max(x0, c + half), min(x1, c + b["step"] - half)) for c in every[:-1]]
    browns = [(*a, *f["brown_in_piers"]) for a in piers if a[1] > a[0]]
    w = f["squares"]["wide"] / 2
    browns += [(s - w, s + w, *f["squares"]["z"]) for s in squares]
    pieces += [Piece(box(*p), 0.0, "brown") for p in browns]
    plates = [(*p["s"], *p["z"]) for p in plaques]
    pieces += [Piece(box(*p), -0.02, "bronze") for p in plates]
    holes += [*browns, *plates, *notches]
    return pieces + layers((x0, x1), z, holes, 0.0, "brick"), slopes


def _openings(plan, openings, w, x, z, what, more=()):
    """A wall between two values of `x` and of `z` with an upper and a lower window, each on a
    white sill that slopes, at every one of `openings`; `more` are holes that others fill."""
    pieces, holes = [], list(more)
    for a in openings:
        for row in (w["upper"], w["lower"]):
            pieces += [*_light(w, a, row, w["back"]), sill(*a, row["sill"])]
            holes.append((*a, row["sill"][0], row["head"]))
    return pieces + layers(x, z, holes, 0.0, what)


def _slopes(wall, openings, w, turned=False):
    out = []
    for a in openings:
        a0, a1 = (wall.long - a[1], wall.long - a[0]) if turned else a
        for row in (w["upper"], w["lower"]):
            out += wedge(wall, a0, a1, (0.0, row["sill"][1]), (w["back"], row["slope"]))
    return [("sill", out)]


def court(plan, wall, x, turned=False):
    """A stretch of a brown side wall with its five wide openings on two floors."""
    b, u0 = plan["brown_wall"], plan["u"][0]
    z, (line0, line1) = (plan["foot"]["south_court"], plan["top"]), b["buff_line"]
    openings = [a for a in b["openings"] if x[0] < a[0] < x[1]]
    pieces = _openings(plan, openings, b, x, (z[0], line0), "brown")
    pieces += [Piece(box(*x, line0, line1), 0.0, "buff"), Piece(box(*x, line1, z[1]), 0.0, "brown")]
    pieces, moved = _shift(pieces, u0), [(a - u0, c - u0) for a, c in openings]
    return [*slab(wall, pieces, turned), *_slopes(wall, moved, b, turned)]


def _shift(pieces, x):
    return [Piece([(a - x, z) for a, z in p.ring], p.d, p.what, p.side) for p in pieces]


def end(plan, wall, turned=False):
    """The outer wall of a projection: one tall opening with a brown band half way up it, and two
    brown squares."""
    w, q, u = plan["projection_window"], plan["projection_squares"], plan["projections"]["u"]
    half, a, z = q["wide"] / 2, w["u"], (plan["foot"]["south"], plan["top"])
    more = [(q["u"] - half, q["u"] + half, v - half, v + half) for v in q["z"]]
    more.append((*a, w["lower"]["head"], w["upper"]["sill"][0]))
    pieces = [Piece(box(*m), 0.0, "brown") for m in more]
    pieces += _openings(plan, [a], w, u, z, "brick", more)
    moved = [(a[0] - u[0], a[1] - u[0])]
    return [*slab(wall, _shift(pieces, u[0]), turned), *_slopes(wall, moved, w, turned)]


def inner(plan, wall, x, door):
    """The projection's wall toward the high wing with its pale double door; `x` and `door` are
    places along the wall."""
    d, z = plan["side_doors"], (plan["foot"]["south_court"], plan["top"])
    (a0, a1), f, g = door, d["frame"], d["gap"] / 2
    c, low, high = (a0 + a1) / 2, d["floor"], d["head"]
    leaves = [(a0 + f, c - g, low + 0.01, high - f), (c + g, a1 - f, low + 0.01, high - f)]
    pieces = layers((a0, a1), (low, high), leaves, d["back"], "pale_door")
    pieces += [Piece(box(*v), d["back"] + 0.02, "pale_door") for v in leaves]
    pieces += layers(x, z, [(a0, a1, low, high)], 0.0, "brick")
    return slab(wall, pieces)


def _walls(plan):
    """The wing's walls, each from its left end as seen from outside; those that end in an inner
    corner run a little into the wall there."""
    (s0, s1), (u0, u1), p = plan["s"], plan["u"], plan["projections"]
    n0, n1, v = p["north"][0], p["south"][1], p["u"][0]
    lap, deep, wide = 0.1, v - u0, p["south"][1] - s1
    return {
        "front": corners.Cornered((n1, u1), 180, n1 - n0),
        "south": corners.Cornered((n1, v), 90, u1 - v),
        "north": corners.Cornered((n0, u1), 270, u1 - v),
        "south_door": corners.Cornered((s1 - lap, v), 0, wide + lap, (False, True)),
        "north_door": corners.Cornered((n0, v), 0, s0 - n0 + lap, (True, False)),
        "south_court": corners.Cornered((s1, u0), 90, deep, (False, False)),
        "north_court": corners.Cornered((s0, v), 270, deep, (False, False)),
    }


def _front(plan, wall, bays, squares, plaques, ends, notches=()):
    n0 = plan["projections"]["north"][0]
    pieces, slopes = front(plan, bays, squares, plaques, ends, notches)
    apron, high = plan["front"]["lower"]["apron"], wall.long
    faces = []
    for a0, a1 in slopes:
        at = high - (a1 - n0), high - (a0 - n0)
        faces += wedge(wall, *at, (0.0, apron["slope"][0]), (apron["back"], apron["slope"][1]))
    skins = slab(wall, _shift(pieces, n0), True)
    return [*skins, ("buff", faces)] if faces else skins


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...] in the hall's own frame (s, u, z)."""
    f, p, b, d = (plan[k] for k in ("front", "projections", "brown_wall", "side_doors"))
    walls, mid, gap = _walls(plan), f["middle"], plan["portal_gap"]
    (gap0, gap1), z = gap["s"], (plan["foot"]["east"], gap["lintel"])
    # the brick ends beside the portal's piers, which stand back under its lintel
    left, right = [(gap["under"][0], gap0, *z)], [(gap1, gap["under"][1], *z)]
    north_squares = [s for s in f["squares"]["s"] if s < mid]
    n0, n1, (u0, u1) = p["north"][0], p["south"][1], (plan["u"][0], p["u"][0])
    south = [s for s in f["squares"]["s"] if s > mid]
    beside = {k: [q for q in f["plaques"] if (q["s"][0] > gap1) == k] for k in (True, False)}
    door_s, door_n = walls["south_door"], walls["north_door"]
    seen = [
        *_front(plan, walls["front"], [], [s for s in south if s > gap1], beside[True],
                (gap1, n1), right),
        *_front(plan, walls["front"], f["bays"]["seen"], [s for s in south if s < gap0],
                beside[False], (mid, gap0), left),
        *end(plan, walls["south"]),
        *inner(plan, door_s, (0.0, door_s.long), [s - door_s.start[0] for s in d["south"]]),
        *court(plan, walls["south_court"], (b["unseen_to"], u1)),
    ]  # fmt: skip
    north = [
        *_front(plan, walls["front"], f["bays"]["inferred"], north_squares, [], (n0, mid)),
        *end(plan, walls["north"], True),
        *inner(plan, door_n, (0.0, door_n.long), [s - n0 for s in d["north"]]),
        *court(plan, walls["north_court"], (u0, u1), True),
    ]  # fmt: skip
    hidden = court(plan, walls["south_court"], (u0, b["unseen_to"]))
    return [
        ("_south_half", seen, []),
        ("_south_court_west_UNVERIFIED", hidden, []),
        ("_north_half_UNVERIFIED", north, []),
    ]
