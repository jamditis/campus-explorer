"""The walls of the Center for Computing and Information Science. The wall has three layers: the
body, whose face shows over the cornice; before it, up to the cornice, a slab with the piers and
the flat arches; and in the slab's openings the body's face a little further back, with the
windows. Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z)
that looks out."""

import math
from itertools import pairwise

from facade import blocks, masonry, patchwork
from facade.lines import Line
from facade.patchwork import Piece, arc, around, box
from schmitthall.walls import stitched

from . import windows
from .windows import Arch

EAST, NOTCH, LONG, NORTH, WEST, SHORT, SIDE, SOUTH = range(8)  # the body's sides, anticlockwise
LAP = 0.04  # m: how far a recess in the body goes on behind the slab


def turned(faces, plan):
    """The faces turned by half a circle about the building's middle: the east front becomes the
    west front, the north-east notch the south-west one."""
    s, u = (2 * c for c in plan["turn"])
    return [[(s - x, u - y, z) for x, y, z in f] for f in faces]


def face(plan, west=False):
    """The line of a long front with a = 0 in its middle."""
    m, u = plan["front"]["middle"], plan["ring"][0][1]
    s, v = (2 * c for c in plan["turn"])
    return Line((s - m, v - u), 180) if west else Line((m, u), 0)


def bays(front):
    """[(kind, middle, half the opening in the slab)] of a long front from left to right."""
    made = [(k, m, front["half"][k]) for k in ("corner", "arch", "glazed") for m in front[k]]
    return sorted(made, key=lambda b: b[1])


def bow(half, b, foot):
    """The outline of an opening in the slab, round its middle: a flat arch that turns down to the
    jambs in a small circle."""
    r, h = b["radius"], b["haunch"]
    big, x = b["crown"] - r, half - h
    z = big + ((r - h) ** 2 - x * x) ** 0.5
    a = math.degrees(math.atan2(z - big, x))
    turn = arc((x, z), h, 0, a, 4)
    left = [(-p, q) for p, q in reversed(turn)]
    return [(-half, foot), (half, foot), *turn, *arc((0, big), r, a, 180 - a, 16)[1:-1], *left]


def slab(plan, west=False):
    """The slab before a long front: closed, with its openings."""
    f, z0 = plan["front"], plan["foot"]
    v = f["slab"]
    holes = []
    for kind, m, half in bays(f):
        if kind == "glazed":
            holes.append(box(m - half, m + half, z0, f["under"]))
        else:
            holes.append([(x + m, z) for x, z in bow(half, f["bow"], z0)])
    a0, a1 = v["ends"]
    level = [a0, *(x for h in holes for x in (h[0][0], h[1][0])), a1]
    rings = [box(p, q, z0, v["top"]) for p, q in zip(level[::2], level[1::2], strict=True)]
    # the openings stand on the slab's foot: a pier between two, and what lies over each
    rings += [[*h[:1:-1], (h[1][0], v["top"]), (h[0][0], v["top"])] for h in holes]
    pieces = [Piece(r, -v["out"], "wall") for r in rings]
    return patchwork.skin(face(plan, west), pieces, thick=v["back"])


def attic(g, x, z, rail):
    """A window of the top floor, flush with the body's face but for a finger's breadth."""
    return windows.window(x, z, g, rail, sum(x) / 2)


def front_pieces(plan, west=False):
    """The body's face on a long front: the recesses behind the slab's openings with their
    windows, and the windows of the top floor."""
    f, g, z0, z1 = plan["front"], plan["windows"], plan["foot"], plan["top"]
    (a0, a1), out, holes = _reach(plan), [], []
    for kind, m, half in bays(f):
        top = f["under"] + LAP if kind == "glazed" else f["bow"]["crown"] + LAP
        hole = box(m - half - LAP, m + half + LAP, z0 + 0.05, top)
        holes.append(hole)
        found, sunk = [], []
        for pair in g["pairs"][kind]:
            for row in g["rows"][: 1 if kind == "glazed" else 3]:
                made = pane(plan, row, pair, m, west)
                if made:
                    outline, pieces = made
                    sunk.append([(x + m, z) for x, z in outline])
                    found += windows.moved(pieces, m, f["recess"])
        out += [Piece(r, f["recess"], "wall") for r in around(hole, sunk)] + found
    t = g["attic"]
    for kind, m, _ in bays(f):
        for pair in t["pairs"] if kind in t["at"] else ():
            holes.append([(x + m, z) for x, z in box(*pair, *t["z"])])
            out += windows.moved(attic(g, pair, t["z"], t["rail"]), m)
    return out + [Piece(r, 0.0, "wall") for r in around(box(a0, a1, z0, z1), holes)]


def _reach(plan):
    s = [p[0] - plan["front"]["middle"] for p in plan["ring"][:2]]
    return s[0], s[1]


def pane(plan, row, pair, m, west):
    """(the outline, the pieces) of a window in a recess round the middle `m` of its bay, or None
    where the white block stands before the west front."""
    g, w, (z0, z1) = plan["windows"], plan["west"], row["z"]
    if west:
        a = m + sum(pair) / 2
        if w["block"][0] < a < w["block"][1]:
            if z1 < 142:
                return None
            if z0 < 143:
                z0 = w["raised"]
        if m == 0 and list(pair) == w["door"]["at"] and z1 < 142:
            return west_door(plan)
    top = Arch(row["z"][1], row["radius"]) if "radius" in row else None
    post = sum(pair) / 2
    ring = windows.opening(pair, z0, top or z1)
    return ring, windows.window(pair, (z0, z1), g, row["rail"], post, top)


def west_door(plan):
    """The door in the west front with its light, and the two lights beside it."""
    g, d = plan["windows"], plan["west"]["door"]
    b, h, leaf = g["bars"]["side"], g["bars"]["rail"] / 2, plan["leaf"]
    (a0, a1), (z0, z1), (l0, l1), s = d["at"], d["z"], d["leaf"], leaf["stile"]
    ring = [(a0, z0), (l1, z0), (l1, d["foot"]), (a1, d["foot"]), (a1, z1), (a0, z1)]
    r0, r1 = d["rail"] - h, d["rail"] + h
    panes = [box(a0 + b, l1 - h, r1, z1 - b), box(l1 + h, a1 - b, r1, z1 - b)]
    x, within = d["lights"], [box(l0 + b + s, l1 - h - s, *z) for z in d["glass"]]
    for p, q in zip(x, x[1:], strict=False):
        panes.append(box(p + h, q - (h if q < a1 else b), d["grille"][1] + b, r0))
    out = [Piece(r, g["back"], "frame") for r in around(ring, [*panes, *within])]
    out += [Piece(p, g["back"] + g["deep"], "glass", "frame") for p in panes]
    return ring, out + [Piece(p, g["back"] + leaf["deep"], "glass", "frame") for p in within]


def grilles(plan):
    """The slats under each of the two lights beside the west door, the left ones first."""
    d, h = plan["west"]["door"], 0.018
    line, back = face(plan, True), plan["front"]["recess"] + plan["windows"]["back"]
    (z0, z1), n, x, out = d["grille"], 6, d["lights"], []
    for p, q in zip(x, x[1:], strict=False):
        across, deep = (p + 0.06, q - (0.06 if q < x[-1] else 0.09)), (back - 0.02, back + 0.02)
        rows = [z0 + (k + 0.5) * (z1 - z0) / n for k in range(n)]
        out.append([f for z in rows for f in masonry.block(line, across, deep, (z - h, z + h))])
    return out


def panel(plan):
    """The solid foot of the tall light in the north front, before the lowest part of its glass."""
    v, line = plan["north"]["panel"], blocks.side([tuple(p) for p in plan["ring"]], NORTH)[0]
    a = [u - plan["ring"][NORTH][1] for u in v["u"]]
    behind = plan["windows"]["back"] + plan["windows"]["deep"] + 0.01
    return masonry.block(line, a, (v["back"], behind), v["z"])


def notch_pieces(plan, side):
    """The long side of a notch: the window of the top floor and the slit of glass with its solid
    bands, both beside the corner. The slits of the two notches differ in their rows."""
    n, g, z0, z1 = plan["notch"], plan["windows"], plan["foot"], plan["top"]
    long = plan["ring"][LONG + 1][0] - plan["ring"][LONG][0]
    t, s = n["attic"], n["slit"]
    holes = [box(*t["a"], *t["z"]), box(*s["a"], *s["z"])]
    out = [Piece(r, 0.0, "wall") for r in around(box(0, long, z0, z1), holes)]
    out += attic(g, t["a"], t["z"], t["rail"])
    middle = sum(s["a"]) / 2, s["post"]
    cols = windows.cells([(s["a"][0], 0), middle, (s["a"][1], 0)], s["side"])
    panes = [box(*c, *z) for c in cols for z in s[side]]
    solid = [(z[1], y[0]) for z, y in pairwise(s[side]) if y[0] - z[1] > 0.2]
    bands = [box(*c, z + s["band"], y - s["band"]) for c in cols for z, y in solid]
    out += [Piece(r, s["back"], "frame") for r in around(holes[1], [*panes, *bands])]
    out += [Piece(p, s["back"] + g["deep"], "glass", "frame") for p in panes]
    return out + [Piece(p, s["back"] + 0.02, "frame") for p in bands]


def flat_pieces(plan, part, a, long):
    """A short front with doors, windows and lights down to the walk; `a` turns a place u into one
    along it."""
    g, leaf, holes, out = plan["windows"], plan["leaf"], [], []
    for w in part["windows"]:
        x = sorted(a(u) for u in w["u"])
        holes.append(box(*x, *w["z"]))
        out += windows.window(x, w["z"], g, w["rail"], sum(x) / 2)
    for d in part["doors"]:
        x = sorted(a(u) for u in d["u"])
        holes.append(box(*x, *d["z"]))
        out += windows.door(x, d, leaf)
    for v in part["lights"]:
        x = sorted(a(u) for u in v["u"])
        holes.append(box(*x, *v["z"]))
        out += windows.light(x, v, g)
    rest = around(box(0, long, plan["foot"], plan["top"]), holes)
    return out + [Piece(r, 0.0, "wall") for r in rest]


def skins(plan):
    """The body's sides with windows: {side: {what: faces}}."""
    ring = [tuple(p) for p in plan["ring"]]
    side = {k: blocks.side(ring, k) for k in range(len(ring))}
    out = {
        EAST: patchwork.skin(face(plan), front_pieces(plan)),
        WEST: patchwork.skin(face(plan, True), front_pieces(plan, True)),
    }
    out[LONG] = patchwork.skin(side[LONG][0], notch_pieces(plan, "east"))
    other = patchwork.skin(side[LONG][0], notch_pieces(plan, "west"))
    out[SIDE] = {k: turned(f, plan) for k, f in other.items()}
    north = flat_pieces(plan, plan["north"], lambda u: u - ring[NORTH][1], side[NORTH][1])
    south = flat_pieces(plan, plan["south"], lambda u: ring[SOUTH][1] - u, side[SOUTH][1])
    out[NORTH] = patchwork.skin(side[NORTH][0], north)
    out[SOUTH] = patchwork.skin(side[SOUTH][0], south)
    return stitched(out, ring)


def piers(plan):
    """The piers and lintels of the slab at the corners and in the notches, and those of the north
    front, which has no arches."""
    half = [f for b in plan["piers"] for f in blocks.box(b["s"], b["u"], b["z"])]
    own = [f for b in plan["lintels"] for f in blocks.box(b["s"], b["u"], b["z"])]
    return half + turned(half, plan) + own


def outline(plan):
    """The foot of the slab and of the wall in its openings along the east half of the building,
    from the south wall round the notch to the north wall: points (s, u)."""
    f, line = plan["front"], face(plan)
    out, d = -f["slab"]["out"], f["recess"]
    ring, p = plan["ring"], plan["piers"]
    a0, a1 = f["slab"]["ends"]
    points = [(ring[0][0], p[0]["u"][1]), (p[0]["s"][0], p[0]["u"][1]), line.at(a0, out)]
    for _, m, h in bays(f):
        points += [line.at(a, e) for a, e in ((m - h, out), (m - h, d), (m + h, d), (m + h, out))]
    long, short = p[4], p[5]
    points += [
        line.at(a1, out),
        (p[1]["s"][1], p[1]["u"][1]),
        (ring[1][0], p[1]["u"][1]),
        tuple(ring[LONG]),
        (long["s"][0], ring[LONG][1]),
        (long["s"][0], long["u"][0]),
        (short["s"][1], short["u"][0]),
        (short["s"][1], short["u"][1]),
        (ring[NORTH][0], short["u"][1]),
    ]
    return points


def about(points, plan):
    """The points of a path turned by half a circle."""
    s, u = (2 * c for c in plan["turn"])
    return [(s - x, u - y) for x, y in points]


def gaps(part):
    """The places (u, u) of a short front where its stone base stops: doors and lights that come
    down to the walk, from east to west."""
    return sorted(tuple(d["u"]) for d in part["doors"] + part["lights"])


def around_doors(plan):
    """The paths of the stone base from door to door round the building."""
    clear, ring = plan["base"]["clear"], plan["ring"]
    one = outline(plan)
    two = about(one, plan)
    n, s = gaps(plan["north"]), gaps(plan["south"])
    north, south = ring[NORTH][0], ring[SOUTH][0]
    line, d = face(plan, True), plan["west"]["door"]["leaf"]
    e = plan["front"]["recess"]
    a, b = line.at(d[0] - clear, e), line.at(d[1] + clear, e)
    k = next(i for i, p in enumerate(two) if abs(p[1] - a[1]) < 1e-6 and p[0] < a[0]) - 1
    return [
        [(south, s[0][0] - clear), *one, (north, n[0][0] - clear)],
        *([(north, p[1] + clear), (north, q[0] - clear)] for p, q in pairwise(n)),
        [(north, n[-1][1] + clear), *two[: k + 1], a],
        [b, *two[k + 1 :], (south, s[-1][1] + clear)],
        *([(south, q[0] - clear), (south, p[1] + clear)] for p, q in pairwise(s)),
    ]


def stones(points, b):
    """The stone base along a path: the grey foot, the blocks and the cap with its sloping top."""
    (z0, z1, z2, z3), o, w = b["z"], b["out"], b["over"]
    foot = [(-0.03, z0), (o + 0.012, z0), (o + 0.012, z1), (-0.03, z1)]
    block = [(-0.03, z1), (o, z1), (o, z2), (-0.03, z2)]
    cap = [
        (-0.03, z2),
        (w, z2),
        (w, z2 + 0.09),
        (w - 0.012, z2 + 0.1),
        (0.0, z3),
        (-0.03, z2 + 0.1),
    ]
    return [blocks.strip(points, p) for p in (foot, block, cap)]


def rolls(plan):
    """The round moulding at each pier's foot with the hollow curve under it, over the base."""
    v, line, f = plan["roll"], face(plan), plan["front"]
    (z0, z1), o = v["z"], v["out"]
    r, mid = (z1 - z0) / 2, (z0 + z1) / 2
    bead = [(-0.02, z0 + 0.004), *arc((o - r, mid), r, -90, 90, 8), (-0.02, z1 - 0.004)]
    low = plan["base"]["z"][2] + 0.095  # on the outer edge of the base's sloping cap
    wide, tall = v["flare"] + 0.004, v["bend"] - low - 0.05
    flare = [(-0.02, low), (v["flare"], low), (v["flare"], low + 0.05)]
    for x, z in arc((0, 0), 1, 0, 90, 5)[1:]:
        flare.append((v["flare"] - wide * z, low + 0.05 + tall * (1 - x)))
    flare.append((-0.02, v["bend"]))
    out, d, path = -f["slab"]["out"], f["recess"], outline(plan)
    edges = [(m - h, m + h) for _, m, h in bays(f)]
    first, last = path.index(line.at(edges[0][0], d)), path.index(line.at(edges[-1][1], d))
    k = path.index(tuple(plan["ring"][LONG]))
    paths = [path[: first + 1], path[last:k], path[k + 1 :]]
    for (_, a), (b, _) in zip(edges, edges[1:], strict=False):
        paths.append([line.at(a, d), line.at(a, out), line.at(b, out), line.at(b, d)])
    paths += [about(p, plan) for p in paths]
    return [f for p in paths for q in (flare, bead) for f in blocks.strip(p, q)]


def cornice(plan):
    """The cornice over the arches all round the building: along the slab, back at the notches and
    along the south wall. The glazed bays run through it, and its top slopes up to the body."""
    c, f, p = plan["cornice"], plan["front"], plan["piers"]
    (z0, z1), o = c["z"], c["out"]
    lip = o - 0.02
    ring = [
        (-0.34, z0),
        (0.03, z0),
        (0.03, z0 + 0.03),
        (0.05, z0 + 0.03),
        (0.055, z0 + 0.065),
        (0.075, z0 + 0.1),
        (0.11, z0 + 0.125),
        (lip, z0 + 0.135),
        (lip, z0 + 0.147),
        (o, z0 + 0.147),
        (o, z1),
        (-0.34, z1 + 0.05),
    ]
    line, (a0, a1), out = face(plan), f["slab"]["ends"], -f["slab"]["out"]
    east = [
        (p[0]["s"][0], p[0]["u"][1]),
        line.at(a0, out),
        line.at(a1, out),
        (p[1]["s"][1], p[4]["u"][0]),
        (p[5]["s"][1], p[5]["u"][0]),
    ]
    west = about(east, plan)[1:]
    end = about([(0, p[5]["u"][1])], plan)[0][1]
    south = [(p[0]["s"][0], end), (c["south"], end), (c["south"], east[0][1])]
    return blocks.loop([*east, *west, *south], ring)


def sills(plan, west=False):
    """The thin stucco sills under the windows of a long front."""
    g, f, line, out = plan["windows"], plan["front"], face(plan, west), []
    v = g["sill"]
    rows = [
        (kind, m, pair, row["z"][0], f["recess"])
        for kind, m, _ in bays(f)
        for pair in g["pairs"][kind]
        for row in g["rows"][: 1 if kind == "glazed" else 3]
    ]
    rows += [
        (kind, m, pair, g["attic"]["z"][0], 0.0)
        for kind, m, _ in bays(f)
        if kind in g["attic"]["at"]
        for pair in g["attic"]["pairs"]
    ]
    w = plan["west"]
    for _, m, pair, z, d in rows:
        if west:
            covered = w["block"][0] < m + sum(pair) / 2 < w["block"][1]
            if z < 142 and (covered or (m == 0 and list(pair) == w["door"]["at"])):
                continue
            z = w["raised"] if covered and z < 143 else z
        if z < 139.6:
            continue  # the stone base's cap is their sill
        out += masonry.block(
            line,
            (m + pair[0] - v["over"], m + pair[1] + v["over"]),
            (d - v["out"], d + 0.002),
            (z - v["tall"], z + 0.004),
        )
    return out


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    body = blocks.shell([tuple(p) for p in plan["ring"]], plan["foot"], plan["top"], skins(plan))
    body["wall"] += body.pop("dark")
    before = {}
    for west in (False, True):
        for key, faces in slab(plan, west).items():
            before.setdefault(key, []).extend(faces)
    before["wall"] += piers(plan)
    trim = {"foot": [], "stone": [], "cap": []}
    for path in around_doors(plan):
        for key, faces in zip(trim, stones(path, plan["base"]), strict=True):
            trim[key] += faces
    mould = {"wall": rolls(plan) + cornice(plan) + sills(plan) + sills(plan, True)}
    hidden, seen = grilles(plan)
    return [
        ("", list(body.items()), []),
        ("_arches", list(before.items()), []),
        ("_stone_base", list(trim.items()), []),
        ("_mouldings", [*mould.items(), ("frame", seen)], []),
        ("_west_grille_UNVERIFIED", [("frame", hidden)], []),
        ("_north_light_foot_UNVERIFIED", [("frame", panel(plan))], []),
    ]
