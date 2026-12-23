"""The hall itself: four stucco walls with paired windows, the tiled roof round its flat deck, and
the eaves on their carved rafter ends.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out. s runs south along the west front, u into the hall.
"""

import math

from facade import blocks, lowroof, masonry, patchwork
from facade.lines import Line
from facade.patchwork import Piece, around, box
from facade.relief import merged

from . import forms


def sides(plan):
    """The outer walls as lines, with the outline's side each belongs to."""
    r = plan["ring"]
    return {
        "west": (Line(r[0], 0), 0, r[1][0]),
        "south": (Line(r[1], 90), 1, r[2][1]),
        "east": (Line(r[2], 180), 2, r[2][0] - r[3][0]),
        "north east": (Line(r[6], 180), 6, r[6][0]),
        "north": (Line(r[7], 270), 7, r[7][1]),
    }


def lattice(c, z, v):
    """A vent: a raised border round a clay lattice; its holes, 3 cm wide, are only painted dark."""
    h, e, (z0, z1), (n, m) = v["wide"] / 2, v["border"], z, v["holes"]
    outer, inner = box(c - h - e, c + h + e, z0 - e, z1 + e), box(c - h, c + h, z0, z1)
    w, t = 2 * h / n, (z1 - z0) / m
    holes = []
    for j in range(m):
        for i in range(n - j % 2):
            x, y = c - h + (i + 0.5 + 0.5 * (j % 2)) * w, z0 + (j + 0.5) * t
            holes.append(
                [(x - 0.42 * w, y), (x, y - 0.46 * t), (x + 0.42 * w, y), (x, y + 0.46 * t)]
            )
    out = [Piece(r, -v["proud"], "wall") for r in around(outer, [inner])]
    face = []
    for j in range(m):  # row by row, so that no cut is longer than a row
        row = box(c - h, c + h, z0 + j * t, z0 + (j + 1) * t)
        face += around(row, [q for q in holes if z0 + j * t < q[0][1] < z0 + (j + 1) * t])
    out += [Piece(r, v["deep"], "vent") for r in face]
    return outer, [*out, *(Piece(q, v["deep"], "shade") for q in holes)]


def cellar(c, v):
    """A low window at the ground."""
    hole = box(c - v["half"], c + v["half"], *v["z"])
    pane = box(c - v["half"] + 0.06, c + v["half"] - 0.06, v["z"][0] + 0.06, v["z"][1] - 0.06)
    return hole, [*(Piece(r, 0.1, "frame") for r in around(hole, [pane])),
                  Piece(pane, 0.13, "glass")]  # fmt: skip


def paired(c, plan, row):
    """A window pair in its shallow sunk panel: (the panel's outline, its pieces)."""
    w, p = plan["windows"], plan["windows"]["panel"]
    (z0, z1), h = row["z"], w["half"]
    outer = box(c - h - p["more"], c + h + p["more"], z0 - 0.05, z1 + p["over"])
    out = [Piece(r, p["deep"], "wall") for r in around(outer, [box(c - h, c + h, z0, z1)])]
    return outer, out + forms.pair(c, h, row["z"], row["meet"], plan["sash"])


def skin(line, long, z, holes):
    """The face of a wall round what its `holes` (outline, pieces) hold; it is cut into upright
    strips between them."""
    spans = []
    for ring, _ in sorted(holes, key=lambda h: h[0][0][0]):
        a0, a1 = min(p[0] for p in ring), max(p[0] for p in ring)
        if spans and a0 < spans[-1][1] + 0.01:
            spans[-1][1] = max(a1, spans[-1][1])
        else:
            spans.append([a0, a1])
    cuts = [0, *((p[1] + q[0]) / 2 for p, q in zip(spans, spans[1:], strict=False)), long]
    pieces = [p for _, more in holes for p in more]
    for a0, a1 in zip(cuts, cuts[1:], strict=False):
        inside = [r for r, _ in holes if a0 < r[0][0] < a1]
        pieces += [Piece(r, 0, "wall") for r in around(box(a0, a1, *z), inside)]
    return patchwork.skin(line, pieces)


def openings(plan, name, long):
    """What each wall holds: [(outline, pieces), ...]."""
    v, rows = plan["lattice"], plan["windows"]["rows"]
    if name == "west":
        made = [paired(c, plan, r) for g in plan["windows"]["groups"] for c in g for r in rows]
        made += [lattice(c, w["z"], v) for w in (v["upper"], v["lower"]) for c in w["at"]]
        return made + [cellar(c, plan["cellar"]) for c in plan["cellar"]["at"]]
    if name == "south":
        s, out = plan["south"], []
        w = s["windows"]
        for c in w["at"]:
            a = c - w["half"], c + w["half"]
            out.append(
                (
                    box(*a, *w["z"]),
                    forms.double_hung(a, w["z"], w["meet"], 0.09, plan["sash"], w["panes"]),
                )
            )
        out += [cellar(c, s["cellar"]) for c in s["cellar"]["at"]]
        return [*out, lattice(s["lattice"]["at"], s["lattice"]["z"], v)]
    if name in ("east", "north east"):
        start = plan["ring"][2 if name == "east" else 6][0]
        group = plan["east"]["groups"][1 if name == "east" else 0]
        far = {**plan, "sash": {**plan["sash"], "pane": 0}}  # flush panes: nobody comes near
        return [paired(start - c, far, r) for c in group for r in rows]
    return []


def walls(plan):
    z = plan["foot"], plan["top"]
    skins, bands = {}, []
    for name, (line, k, long) in sides(plan).items():
        held = openings(plan, name, long)
        if held:
            skins[k] = skin(line, long, z, held)
        if name == "south":
            continue
        w = plan["windows"]
        groups = w["groups"] if name == "west" else []
        if "east" in name:
            start = plan["ring"][k][0]
            groups = [[start - c for c in reversed(plan["east"]["groups"][name == "east"])]]
        more = w["half"] + plan["string"]["more"]
        for g in groups:
            for r in w["rows"]:
                ring = [(o, r["z"][0] + h) for o, h in plan["string"]["ring"]]
                bands += blocks.strip([line.at(g[0] - more), line.at(g[-1] + more)], ring)
    out = blocks.shell(plan["ring"], *z, skins)
    out["wall"] += out.pop("dark") + bands
    p, ring = plan["plinth"], plan["ring"]
    out["wall"] += blocks.loop(ring, [tuple(q) for q in p["ring"]])
    return out


def planes(plan):
    """The roof's corners in plan and height, from which its faces are made."""
    r = plan["roof"]
    (s0, s1), (u0, u1), (a0, a1), (b0, b1) = *r["edge"].values(), r["flat"]["s"], r["flat"]["u"]
    e, d, w, m = r["eave"], r["deck"], r["wing"], r["flat"]["middle"]

    def west(s, u):
        return s, u, e + (u - u0) / (b0 - u0) * (d - e)

    def east(s, u):
        return s, u, e + (u1 - u) / (u1 - b1) * (d - e)

    front = [west(s0, u0)]
    for x, y in r["bays"]:
        front += [west(x, u0), west(x, r["notch"]), west(y, r["notch"]), west(y, u0)]
    faces = {"west": [*front, west(s1, u0), (a1, b0, d), (a0, b0, d)]}
    faces["south"] = [(s1, u0, e), (s1, u1, e), (a1, b1, d), (a1, b0, d)]
    faces["north"] = [(s0, u1, e), (s0, u0, e), (a0, b0, d), (a0, b1, d)]
    q, k, inner, crook = w["s"][1], w["hidden"][1], w["in"], w["crook"]
    foot = q + (u1 - inner), inner  # where the little hip dies at the tower
    wing = [(s1, u1, e), (q, u1, e), east(*foot), east(k, crook), (k, b1, d), (a1, b1, d)]
    low = e + (k - q) * (d - e) / (u1 - b1)
    end = [(q, u1, e), (q, inner, e), (k, inner, low), east(*foot)]
    turn = [east(*foot), (k, inner, low), east(k, crook)]

    def mirrored(ring):
        both, (n0, n1) = sum(w["s"]), (s0, a0)
        swap = {s1: n0, a1: n1}
        return [(swap.get(s, both - s), u, z) for s, u, z in reversed(ring)]

    h = both_hidden = sum(w["s"]) - k
    faces |= {"south wing": wing, "south end": end, "south turn": turn}
    faces |= {f"north {n}": mirrored(f) for n, f in (("wing", wing), ("end", end), ("turn", turn))}
    faces["deck"] = [(a0, b0, d), (a1, b0, d), (a1, b1, d), (k, b1, d), (k, m, d),
                     (both_hidden, m, d), (h, b1, d), (a0, b1, d)]  # fmt: skip
    return faces


def eaves(plan):
    """The roof's lower edges: [(start, end, way out), ...], each with the outside on its right."""
    r = plan["roof"]
    (s0, s1), (u0, u1) = r["edge"].values()
    w, stops = r["wing"], [s0, *(x for b in r["bays"] for x in b), s1]
    runs = [((a, u0), (b, u0), (0, -1)) for a, b in zip(stops[::2], stops[1::2], strict=True)]
    runs += [((s1, u0), (s1, u1), (1, 0)), ((s1, u1), (w["s"][1], u1), (0, 1))]
    runs += [((w["s"][1], u1), (w["s"][1], w["in"]), (-1, 0))]
    runs += [((w["s"][0], w["in"]), (w["s"][0], u1), (1, 0)), ((w["s"][0], u1), (s0, u1), (0, 1))]
    return [*runs, ((s0, u1), (s0, u0), (-1, 0))]


def tiles(runs, z, slope, t):
    """(the round, what closes it) of a tile end at every wave of the eaves."""
    round_, rest = [], []
    for p, q, way in runs:
        n = round(math.dist(p, q) / t["pitch"])
        at = [(p[0] + (q[0] - p[0]) * (i + 0.5) / n, p[1] + (q[1] - p[1]) * (i + 0.5) / n)
              for i in range(n)]  # fmt: skip
        points = [(x + t["proud"] * way[0], y + t["proud"] * way[1], z - t["low"]) for x, y in at]
        for skin_, more, low in lowroof.row(points, [way] * n, slope, t["reach"], t["radius"],
                                            t["low"]):  # fmt: skip
            round_ += skin_
            rest += [*more, low]
    return round_, rest


def ridges(plan):
    """The lines under round caps, each from its low end."""
    f, r = planes(plan), plan["roof"]
    (a0, a1), (b0, b1), d = r["flat"]["s"], r["flat"]["u"], r["deck"]
    k = r["wing"]["hidden"]
    out = [[f["west"][0], (a0, b0, d)], [f["south"][0], (a1, b0, d)], [f["south"][1], (a1, b1, d)],
           [f["north"][0], (a0, b1, d)]]  # fmt: skip
    out += [[f["south end"][0], f["south end"][3]], [f["north end"][3], f["north end"][0]]]
    out += [[(a0, b0, d), (a1, b0, d)], [(a1, b0, d), (a1, b1, d)], [(a1, b1, d), (k[1], b1, d)],
            [(k[0], b1, d), (a0, b1, d)], [(a0, b1, d), (a0, b0, d)]]  # fmt: skip
    return out


def caps(lines, v):
    round_, rest = [], []
    for line in lines:
        for skin_, more, low in lowroof.ridge(line, v["length"], v["radius"], v["high"],
                                              parts=v["parts"]):  # fmt: skip
            round_ += skin_
            rest += [*more, low]
    return round_, rest


def roof(plan):
    r, f = plan["roof"], planes(plan)
    deck = f.pop("deck")
    sides_, under = forms.slab([*f.values(), deck], r["thick"])
    slope = (r["deck"] - r["eave"]) / (r["edge"]["u"][1] - r["flat"]["u"][1])
    round_, rest = tiles(eaves(plan), r["eave"], slope, plan["tile"])
    crest, more = caps(ridges(plan), plan["cap"])
    for s in r["flat"]["s"]:  # a knob where the hips meet the ridge
        for u in r["flat"]["u"]:
            skin_, ends = blocks.turned((s, u), plan["knob"], 10)
            crest += skin_
            more += ends
    return [
        ("_roof", [("tile", list(f.values())), ("deck", [deck]), ("wood", sides_),
                   ("shade", under)], []),
        ("_eave_tiles", [("round clay", round_), ("clay", rest)], []),
        ("_ridge_tiles", [("round clay", crest), ("clay", more)], []),
    ]  # fmt: skip


def under(plan):
    """The gutters and the rafter ends under the eaves."""
    r, v = plan["roof"], plan["rafter"]
    low, trough, arms = r["eave"] - r["thick"], [], []
    ring = [(o, low + z) for o, z in plan["gutter"]]
    edge = [tuple(q) for q in v["ring"]]
    runs = eaves(plan)
    paths = [[runs[0][0], runs[0][1]], [runs[1][0], runs[1][1]],
             [runs[2][0], runs[2][1], runs[3][1], runs[4][1], runs[5][1]],
             [runs[6][0], runs[6][1], runs[7][1], runs[8][1]]]  # fmt: skip
    paths[0].insert(0, (runs[8][0][0], 0.6))
    paths[3][-1] = (runs[8][0][0], 0.6)
    for path in paths:
        trough += blocks.strip(path, ring)
    corner, out = corners(plan)
    for p, q, way in runs:
        long = math.dist(p, q)
        if long < 2.5:
            continue
        k = 0 if way[0] else 1  # the axis the eave stands out along; it runs along the other
        o = out[k, p[k]]
        line = Line((p[0] - o * way[0], p[1] - o * way[1]),
                    math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])))  # fmt: skip
        a0, a1 = (out[1 - k, c[1 - k]] + 0.12 if c in corner else 0.1 for c in (p, q))
        a1 = long - a1
        n = round((a1 - a0) / v["pitch"])
        for i in range(n + 1):
            arms += lowroof.bracket(line, a0 + (a1 - a0) * i / n, v["wide"], edge)
    return [("_gutters", [("gutter", trough)], []), ("_rafters_UNVERIFIED", [("wood", arms)], [])]


def corners(plan):
    """The roof's outer corners in plan, also those of the back's two wings, and how far each eave
    stands out from its wall: {(axis, the eave's place): metres}."""
    r, ring = plan["roof"], plan["ring"]
    s, u, wing = r["edge"]["s"], r["edge"]["u"], r["wing"]["s"]
    out = {(0, s[0]): -s[0], (0, s[1]): s[1] - ring[1][0]}
    out |= {(1, u[0]): -u[0], (1, u[1]): u[1] - ring[2][1]}
    out |= {(0, wing[0]): wing[0] - ring[5][0], (0, wing[1]): ring[3][0] - wing[1]}
    return {*((a, b) for a in s for b in u), *((a, u[1]) for a in wing)}, out


def pipes(plan):
    """The downspouts: from the gutter back to the wall and down it; west, out over the plinth."""
    v, round_, rest, lines = plan["pipes"], [], [], sides(plan)
    for name in ("west", "south", "east", "north"):
        line, _, _ = lines[name]
        for a in v[name]:
            x = {"east": plan["ring"][2][0] - a, "north": plan["ring"][7][1] - a}.get(name, a)
            o, f = v["off"], v["foot"]
            way = [(v["out"], v["top"]), (v["out"], v["bend"][0]), (o, v["bend"][1])]
            if name == "west":
                way += [(o, f[0]), (o + v["step"], f[1]), (o + v["step"], v["ground"])]
            else:
                way.append((o, v["ground"]))
            skin_, ends = lowroof.pipe(
                lowroof.rounded([(*line.at(x, -d), z) for d, z in way], 0.1), v["radius"], 6
            )
            round_ += skin_
            rest += ends
            for z in v["straps"]:
                rest += masonry.block(line, (x - 0.08, x + 0.08), (-o - 0.02, 0.02), (z, z + 0.04))
    return ("_downspouts", [("round pipe", round_), ("pipe", rest)], [])


def oriel(plan):
    """The timber bay in the south wall: a panelled foot, three windows, a cornice."""
    v, w = plan["south"]["oriel"], plan["south"]["oriel"]["windows"]
    line, (a0, a1), (z0, z1), o = sides(plan)["south"][0], v["a"], v["z"], v["out"]
    at = [line.at(a0, 0.1), line.at(a0, -o), line.at(a1, -o), line.at(a1, 0.1)]
    front, holes, pieces = Line(at[1], 90), [], []
    for c in w["at"]:
        a = c - a0 - w["half"], c - a0 + w["half"]
        z = v["rail"][1], v["head"]
        holes.append(box(*a, *z))
        pieces += forms.double_hung(a, z, w["meet"], 0.05, plan["sash"], w["panes"])
    panel = box(0.15, a1 - a0 - 0.15, z0 + 0.15, v["rail"][0] - 0.08)
    pieces.append(Piece(panel, 0.025, "frame"))
    face = around(box(0, a1 - a0, z0, z1), [*holes, panel])
    pieces += [Piece(r, 0, "frame") for r in face]
    ring = [at[1], at[2], at[3], at[0]]
    out = blocks.shell(ring, z0, z1, {0: patchwork.skin(front, pieces)})
    out["frame"] += out.pop("wall") + out.pop("dark")
    rail = [(-0.05, v["rail"][0]), (0.03, v["rail"][0]), (0.045, v["rail"][1] - 0.06),
            (0.0, v["rail"][1] - 0.02), (-0.05, v["rail"][1] - 0.02)]  # fmt: skip
    out["frame"] += blocks.strip(at, [tuple(q) for q in v["cornice"]]) + blocks.strip(at, rail)
    out["oriel"] = out.pop("frame")
    return "_oriel", [*out.items(), ("wall", blocks.strip(at, [tuple(q) for q in v["ledge"]]))], []


def extras(plan):
    """Flood lights under the eaves, the rails of the sunk yard, and what stands on the deck."""
    line, v, (z0, z1), box_ = sides(plan)["west"][0], plan["lights"], plan["lights"]["z"], []
    for a in v["west"]:
        box_ += masonry.block(line, (a - 0.17, a + 0.17), (-0.1, 0.02), (z0 + 0.12, z1))
        box_ += forms.loft(
            line,
            [
                (box(a - 0.15, a + 0.15, z0, z0 + 0.2), -0.3),
                (box(a - 0.17, a + 0.17, z0 + 0.02, z0 + 0.3), -0.09),
            ],
        )
    r = plan["rail"]
    (z0, z1), rods = r["z"], []
    for p, q in r["runs"]:
        n = max(1, round(math.dist(p, q) / r["bars"]))
        rods += [("iron", 0.02, (*p, h), (*q, h)) for h in (z1, z0 + 0.12)]
        for i in range(n + 1):
            x, y = (a + (b - a) * i / n for a, b in zip(p, q, strict=True))
            thick = 0.02 if i in (0, n) else 0.008
            rods.append(("iron", thick, (x, y, z0 if i in (0, n) else z0 + 0.12), (x, y, z1)))
    return [
        ("_flood_lights", [("box", box_)], []),
        ("_yard_rail_UNVERIFIED", [], rods),
        deck(plan),
    ]


def deck(plan):
    """What stands and lies on the deck and the roof: fans and hatches on dark curbs, vent pipes,
    the strip of dark felt along the back edge."""
    top, v = plan["roof"]["deck"], plan["vents"]
    metal, dark, round_ = [], [], []

    def solid(at, rows, sides):
        skin_, ends = blocks.turned(at, rows, sides)
        round_.extend(skin_)
        metal.extend(ends)

    for s, u, z in v["boxes"]:
        cut = top + 0.45 * (z - top)
        dark += blocks.box(s, u, (top - 0.05, cut + 0.02))
        metal += blocks.box((s[0] - 0.06, s[1] + 0.06), (u[0] - 0.06, u[1] + 0.06), (cut, z))
    fan = v["fan"]
    for s, u in v["fans"]:
        for (h, z0, z1), out in zip(fan["curb"], (dark, metal), strict=True):
            out += blocks.box((s - h, s + h), (u - h, u + h), (top + z0, top + z1))
        solid((s, u), [(r, top + z) for r, z in fan["profile"]], 20)
    for s, u, z in v["pipes"]:  # each comes out of a round flashing
        solid((s, u), [(0.22, z - 0.14), (0.07, z + 0.1), (0.07, z + 0.36)], 8)
    for s, u, r, high in v["stacks"]:
        solid((s, u), [(r, top - 0.05), (r, top + 0.6 * high)], 10)
        rows = [(1.45 * r, 0.6), (1.6 * r, 0.7), (1.6 * r, 0.92), (r, 1)]
        solid((s, u), [(q, top + k * high) for q, k in rows], 10)
    dark += blocks.box(*v["felt"], (top - 0.05, top + 0.02))
    return "_roof_vents", [("vented", metal), ("round vented", round_), ("felt", dark)], []


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    return [
        ("_walls", list(merged(walls(plan)).items()), []),
        *roof(plan),
        *under(plan),
        pipes(plan),
        oriel(plan),
        *extras(plan),
    ]
