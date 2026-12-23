"""The old hall's stepped gable over the court with its coping, windows, balcony and portal.

Pure: `parts` gives [(label, [(material key, faces), ...], rods), ...]; faces are rings of (s, u, z)
in the building's frame that look out, rods are thin round bars (material key, radius, foot, head).
The numbers are in gable.json.
"""

import math

from facade import blocks, moulding, patchwork
from facade.lines import Line, grown
from facade.masonry import block
from facade.patchwork import Piece, arc, arched, around, box
from russhall import carving

from . import hall, ironwork, letters, portal, quatrefoil, reliefs, sashes


def outline(p):
    """The top line of the coping from its left end to its right one: [(s, z), ...]."""
    c = p["coping"]
    q, h, k = c["quarter"], c["hollow"], c["crown"]
    left = [(c["end"], c["shoulder"][1]), tuple(c["shoulder"])]
    left += arc(q["centre"], q["radius"], *q["turn"], 9)
    # the last piece is long, or the coping would fold where it turns onto the step
    *hollow, _, last = arc(h["centre"], h["radius"], *h["turn"], 10)[1:]
    left += [*hollow, last]
    (s, z), (x, y) = k["from"], k["centre"]
    first = math.degrees(math.atan2(z - y, s - x))
    crown = arc(k["centre"], k["radius"], first, 180 - first, 20)
    return [*left, *crown, *((2 * c["axis"] - s, z) for s, z in reversed(left))]


def _bay(p, middle):
    """A side bay: a moulded niche with an arched window, a relief and a flat window:
    (the pieces, their outline)."""
    b, half = p["bay"], p["bay"]["half"]
    foot, crown, depth = b["foot"], b["crown"], b["depth"]
    rings = [
        arched(middle - half + e, middle + half - e, foot, crown - e, sashes.ROUND)
        for e in (0.0, *b["edges"])
    ]
    pieces = []
    for outer, inner, d in zip(rings, rings[1:], depth, strict=False):
        pieces += [Piece(r, d, "wall") for r in sashes.band(outer, inner, foot=False)]
    windows = [
        _window(p, middle, b[name], depth[-1], name == "arched") for name in ("arched", "second")
    ]
    r = b["relief"]
    frame = box(middle - r["half"], middle + r["half"], *r["z"])
    e = r["edge"]
    ground = box(middle - r["half"] + e, middle + r["half"] - e, r["z"][0] + e, r["z"][1] - e)
    pieces += [Piece(q, depth[-1] - r["out"], "wall") for q in around(frame, [ground])]
    pieces.append(Piece(ground, depth[-1] + 0.005, "carving"))
    field = around(rings[-1], [frame, *(ring for _, ring in windows)])
    pieces += [Piece(q, depth[-1], "wall") for q in field]
    return pieces + [q for window, _ in windows for q in window], rings[0]


def _window(p, middle, w, back, crown):
    """The window as (its pieces, their outline). With `below` a single light stands under it."""
    a, z, look = (middle - w["half"], middle + w["half"]), w["z"], p["sash"]
    made, ring = sashes.pieces(a, z, look | {"meets": w.get("meets", 0.0)}, back, crown)
    if "below" not in w:
        return made, ring
    foot, c, d = w["below"], look["casing"], look["depths"]
    pane = box(a[0] + c + 0.03, a[1] - c - 0.03, foot + c + 0.03, z[0] - 0.02)
    made += [Piece(q, back + d["casing"], "frame") for q in around(box(*a, foot, z[0]), [pane])]
    made.append(Piece(pane, back + d["lower_pane"], "glass"))
    return made, [(a[0], foot), (a[1], foot), *ring[2:]]


def _centre(p):
    """The wide arch in the middle with two arched windows over two flat ones."""
    c = p["centre"]
    half, foot, crown = c["half"], c["foot"], c["crown"]
    rings = [
        arched(c["at"] - half + e, c["at"] + half - e, foot, crown - e, 28)
        for e in (0.0, *c["edges"])
    ]
    pieces, windows = [], []
    for outer, inner, d in zip(rings, rings[1:], c["depth"], strict=False):
        pieces += [Piece(r, d, "wall") for r in sashes.band(outer, inner, foot=False)]
    back = c["depth"][-1]
    for name in ("arched", "second"):
        for x in c[name]["at"]:
            windows.append(_window(p, c["at"] + x, c[name], back, name == "arched"))
    q = c["panel"]
    edge = box(c["at"] - q["half"], c["at"] + q["half"], *q["z"])
    pieces += [Piece(r, back, "wall") for r in around(rings[-1], [edge, *(w for _, w in windows)])]
    pieces.append(Piece(edge, back - q["out"], "carving"))
    return pieces + [r for window, _ in windows for r in window], rings[0]


def _small(p, middle):
    f = p["first"]
    return sashes.pieces((middle - f["half"], middle + f["half"]), f["z"], p["sash"])


def _wall(p):
    """The gable's front as one closed wall, and the block behind it that joins the hall."""
    w, c, q = p["wall"], p["coping"], p["portal"]
    line, (s0, s1), (u0, u1) = Line((0.0, w["u"][0]), 0), w["s"], w["u"]
    axis, cut = c["axis"], p["string"]["profile"][0][1] + 0.05
    inside = s0 - c["end"]
    top = grown(
        [(c["end"], w["foot"]), (2 * axis - c["end"], w["foot"]), *outline(p)[::-1]], -inside
    )
    upper = [(s0, cut), (s1, cut), *((min(max(s, s0), s1), z) for s, z in top[2:])]
    quatre = quatrefoil.window(p["quatrefoil"]["at"], p["quatrefoil"])
    front, whole = portal.front(q)
    shifted = [Piece([(q["at"] + x, z) for x, z in v.ring], v.d, v.what, v.side) for v in front]
    door = shifted, [(q["at"] + x, z) for x, z in whole]
    high = [*(_bay(p, m) for m in p["bay"]["at"]), _centre(p), quatre]
    low = [*(_small(p, m) for m in p["first"]["at"]), door]
    pieces = []
    for ring, holes in ((upper, high), (box(s0, s1, w["foot"], cut), low)):
        pieces += [Piece(r, 0.0, "wall") for r in around(ring, [h for _, h in holes])]
        pieces += [piece for made, _ in holes for piece in made]
    made = patchwork.skin(line, pieces, u1 - u0)
    behind = block(line, (s0, s1), (u1 - u0, w["back"] - u0), (w["foot"], w["eave"]))
    hollow = quatrefoil.moulding(line, p["quatrefoil"]["at"], p["quatrefoil"])
    return [*made.items(), ("wall", behind + hollow)]


def _sills(p):
    line, b, f, out = Line((0.0, p["wall"]["u"][0]), 0), p["bay"], p["first"], []
    q, back = b["sill"], b["depth"][-1]
    for m in b["at"]:
        out += block(line, (m - q["half"], m + q["half"]), (back - q["out"], back + 0.06), q["z"])
    q = f["sill"]
    for m in f["at"]:
        out += block(line, (m - q["half"], m + q["half"]), (-q["out"], 0.06), q["z"])
    return out


def _string(p):
    """The string course from one of the gable's corners to the other, forward over the columns."""
    q, (s0, s1), (u0, _) = p["portal"], p["wall"]["s"], p["wall"]["u"]
    line, d = Line((q["at"], u0), 0), p["string"]
    ends = [(s0, p["string_ends"]), (s0, u0)], [(s1, u0), (s1, p["string_ends"])]
    way = [*ends[0], *portal.way(q, line, 1.0)[1:-1], *ends[1]]
    made = blocks.strip(way, d["profile"])
    for k in range(1, len(way) - 2):
        run, long = blocks.side([way[k], way[k + 1]], 0)
        # in a corner of the break the teeth of the two sides would meet
        a, b = (0.09 if v[1] == u0 and s0 < v[0] < s1 else 0.0 for v in (way[k], way[k + 1]))
        made += hall.dentils(run, (a, long - b), d["dentils"])
    return made


def _carving(p):
    """The reliefs, the letter panel's border and what hangs under the upper sills."""
    line, b, c = Line((0.0, p["wall"]["u"][0]), 0), p["bay"], p["centre"]
    out, wall = [], []
    r, back, d = b["relief"], b["depth"][-1], b["drop"]
    for m in b["at"]:
        z = sum(r["z"]) / 2
        out += carving.laid(
            reliefs.moved(reliefs.swans(r["high"]), m, z), carving.on(line, -back - 0.005)
        )
        u = r["urn"]
        smooth, flat = carving.lathe(line.at(m, back + 0.01), u["profile"], u["sides"], u["flat"])
        out += smooth + flat
        edge = [(x, z) for x, z in d["half"]]
        ring = [*((-x, z) for x, z in edge[:-1]), *edge[::-1]]
        wall += carving.laid(
            reliefs.moved([reliefs.tablet(ring, d["out"])], m, d["top"]), carving.on(line, -back)
        )
        egg = [
            (0.043 * math.cos(t), 0.058 * math.sin(t)) for t in (math.pi * k / 6 for k in range(12))
        ]
        dome = reliefs.tablet(egg, d["out"] + 0.02)
        wall += carving.laid(
            reliefs.moved([dome], m, d["top"] + d["boss"]), carving.on(line, -back)
        )
    back, q, r = c["depth"][-1], c["panel"], c["relief"]
    shapes = [*reliefs.arms(r["high"]), *reliefs.both(reliefs.lunette(r["high"]))]
    out += carving.laid(reliefs.moved(shapes, c["at"], r["z"]), carving.on(line, -back))
    e = q["border"]
    row = reliefs.border(2 * q["half"], q["z"][1] - q["z"][0], e["deep"], e["pitch"], e["high"])
    out += carving.laid(
        reliefs.moved(row, c["at"], sum(q["z"]) / 2), carving.on(line, q["out"] - back)
    )
    return out, wall


def _name(p):
    c, q = p["centre"], p["centre"]["panel"]
    line, out = Line((c["at"], p["wall"]["u"][0]), 0), q["out"] - c["depth"][-1]
    n = q["letters"]
    return letters.words(line, n["a"], n["z"], (out - 0.004, out + 0.02), n["text"], bold=n["bold"])


def parts(p):
    q, (u0, _) = p["portal"], p["wall"]["u"]
    face, middle = Line((0.0, u0), 0), Line((q["at"], u0), 0)
    coping = moulding.along(face, outline(p), p["coping"]["profile"])
    carved, plain = _carving(p)
    floor, worn, rods = ironwork.balcony(p["balcony"], Line((p["balcony"]["at"], u0), 0))
    grilles, more = [], []
    for m in p["first"]["at"]:
        iron, thin = ironwork.grille(p["grille"], Line((m + p["grille"]["off"], u0), 0))
        grilles, more = grilles + iron, more + thin
    dark, plates = portal.ironmongery(q, middle)
    shafts, edges = portal.columns(q, middle)
    tops, crowns = portal.finials(q, middle)
    iron, lens, stays = portal.lantern(q, middle)
    s, z = p["light_box"]["s"], p["light_box"]["z"]
    lamp = block(face, (s - 0.08, s + 0.08), (-0.12, 0.02), (z - 0.09, z + 0.09))
    white = [*portal.trim(q, middle), *portal.entablature(q, middle), *edges, *crowns]
    return [
        ("_walls", _wall(p), []),
        ("_coping", [("wall", coping)], []),
        ("_string", [("wall", _string(p) + _sills(p) + plain)], []),
        ("_reliefs", [("carving", carved), ("letter", _name(p))], []),
        ("_portal", [("carving", white), ("round carving", shafts + tops)], []),
        ("_portal_carving", [("carving", portal.bands(q, middle))], []),
        ("_door", [("door", dark), ("zinc", plates)], []),
        ("_iron", [("iron", floor), ("iron_worn", worn + grilles)], rods + more),
        ("_lantern", [("iron", iron), ("lens", lens), ("gutter", lamp)], stays),
    ]
