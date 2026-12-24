"""The bell tower: four white walls, the belfry's two open arches on each side with a string course
through their springing, the tall narrow window with its fins, the slot window beside the wing, the
name of the College, and a low tiled roof on deep eaves. Pure."""

from facade import blocks, eaves
from facade.lines import Line, grown
from facade.lowroof import ends, ridge
from facade.masonry import block
from facade.patchwork import Piece, around, box, skin

from . import glazing, letters, roofs
from .fittings import couplings
from .glazing import outline


def ring(plan):
    """The walls' outline in plan, anticlockwise from above."""
    (s0, s1), (u0, u1) = plan["walls"]["s"], plan["walls"]["u"]
    return [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]


def _side(plan, k):
    """A wall's line and its length: 0 west, 1 south, 2 east, 3 north."""
    return blocks.side(ring(plan), k)


def openings(plan, k):
    b, (_, length) = plan["belfry"], _side(plan, k)
    return [
        {"at": length / 2 + x, "half": b["half"], "spring": b["spring"], "foot": b["foot"]}
        for x in (-b["off"], b["off"])
    ]


def _window(plan, k):
    """The window low in a wall: its opening, its orders, its band and its numbers, or None."""
    s0, u0 = ring(plan)[0]
    if k == 0:
        w = plan["window"]
        o = {"at": w["at"] - s0, "half": w["half"], "spring": w["spring"], "foot": w["foot"]}
        return o, w
    if k == 3:
        w, (_, length) = plan["slot"], _side(plan, 3)
        a0, a1 = (length + u0 - u for u in reversed(w["u"]))
        return {"at": (a0 + a1) / 2, "half": (a1 - a0) / 2, "head": w["z"][1], "foot": w["z"][0]}, w
    return None


def _lintel(o, b):
    """The raised band beside and over a level window: its pieces and the outline they fill."""
    a0, a1, z0, z1 = o["at"] - o["half"], o["at"] + o["half"], o["foot"], o["head"]
    w, h = b["wide"], b["high"]
    ring = [(a0 - w, z0), (a0, z0), (a0, z1), (a1, z1), (a1, z0), (a1 + w, z0)]
    ring += [(a1 + w, z1 + h), (a0 - w, z1 + h)]
    return [Piece(ring, -b["out"], "wall")], box(a0 - w, a1 + w, z0, z1 + h)


def _blinds(line, o, n):
    """Pale blinds behind a window's upper and lower rows; floor 2 ends behind the row between."""
    made, b = [], n["blind"]
    for low, high in b["z"]:
        hole = dict(o) if high is None else {"at": o["at"], "half": o["half"], "head": high}
        made += glazing.blinds(line, hole, n["frame"], n["mullions"], dict(b, foot=low))
    return made


def _flashing(plan):
    """Black metal troughs where the roofs beside the tower meet its walls: up the wing's roof to
    the north, level along the gable's roof to the south."""
    n, faces = plan["flashing"], []
    (s0, s1), (u0, u1) = n["north"]["s"], n["north"]["u"]

    def z(u):  # the wing's roof
        return 147.42 + 0.5236 * (u - 2.07)

    for s, lift in (
        ((s0 + 0.02, s1 + 0.03), 0.035),
        ((s0, s0 + 0.03), 0.06),
        ((s1 - 0.03, s1 + 0.02), 0.15),
    ):
        a0, a1 = (u0, u1) if lift == 0.035 else (u0 + 0.02, u1 - 0.02)
        ring = [(a0, z(a0) - 0.08), (a1, z(a1) - 0.08), (a1, z(a1) + lift), (a0, z(a0) + lift)]
        line = Line((0.0, 0.0), 90)
        made = skin(line, [Piece(ring, -s[1], "flashing")], -s[0], "flashing")
        faces += [r for rings in made.values() for r in rings]
    (s0, s1), u, (z0, z1, z2) = n["south"]["s"], n["south"]["u"], n["south"]["z"]
    faces += blocks.box((s0 - 0.03, s1), u, (z0, z1))
    faces += blocks.box((s0 - 0.02, s0 + 0.03), (u[0] + 0.02, u[1] - 0.02), (z1 - 0.02, z2))
    return [("flashing", faces)]


def _walls(plan):
    """The four walls with their openings. The west and east ones hold the corners; behind the
    wings' roofs the walls end over the rooms."""
    w, wall, sashes, blinds = plan["walls"], [], [], []
    t = w["thick"]
    for k in range(4):
        line, length = _side(plan, k)
        ends_ = (0.0, length) if k in (0, 2) else (t, length - t)
        foot = w["roof"] if k == 2 else w["foot"]
        pieces, holes = [], [outline(dict(o, foot=o["foot"] - 0.04)) for o in openings(plan, k)]
        found = _window(plan, k)
        if found:
            o, n = found
            if k == 0:
                more, taken = glazing.reveal(o, [(o["half"], 0.0)], n["band"])
                pieces += more
                holes.append(taken)
            else:
                more, taken = _lintel(dict(o, foot=o["foot"] - 0.03), n["band"])
                pieces += more
                holes.append(taken)
            sashes += glazing.sash(line, o, n["frame"], n["mullions"], n["transoms"], n["fin"])
            blinds += _blinds(line, o, n)
        face = box(*ends_, foot, w["top"])
        if k in (1, 3):  # only what stands before the wing's wall goes down to the ground
            deep = w["within"][k == 3]
            if k == 1:
                face = [(ends_[0], foot), (deep, foot), (deep, w["roof"]), (ends_[1], w["roof"])]
                face += [(ends_[1], w["top"]), (ends_[0], w["top"])]
            else:
                x = length - deep
                face = [(ends_[0], w["roof"]), (x, w["roof"]), (x, foot), (ends_[1], foot)]
                face += [(ends_[1], w["top"]), (ends_[0], w["top"])]
        pieces += [Piece(r, 0.0, "wall") for r in around(face, holes)]
        wall += skin(line, pieces, t).items()
    return wall, sashes, blinds


def _bands(plan):
    """What stands out from the walls: string course, sills, mouldings under the roof, the base."""
    made, s, b = [], plan["string"], plan["belfry"]
    for k in range(4):
        line, length = _side(plan, k)
        cuts = [-s["out"] if k in (0, 2) else 0.1]
        for o in openings(plan, k):
            cuts += [o["at"] - o["half"] + s["into"], o["at"] + o["half"] - s["into"]]
        cuts.append(length + (s["out"] if k in (0, 2) else -0.1))
        for a in zip(cuts[::2], cuts[1::2], strict=True):
            made += block(line, a, (-s["out"], 0.1), s["z"])
        first, last = openings(plan, k)
        a = first["at"] - b["half"] - b["sill"]["over"], last["at"] + b["half"] + b["sill"]["over"]
        made += block(line, a, (-b["sill"]["out"], 0.1), b["sill"]["z"])
    for z0, z1, out in plan["mouldings"]:
        made += blocks.loop(ring(plan), [(-0.05, z0), (out, z0), (out, z1), (-0.05, z1)])
    return [("wall", made)]


def _base(plan):
    """The base of cast stone on the three sides that reach the ground."""
    p, w = plan["plinth"], plan["walls"]
    (s0, u0), (s1, _), *_ = ring(plan)
    path = [(s0, u0 + w["within"][1] - 0.05), (s0, u0), (s1, u0), (s1, u0 + 1.4)]
    low = p["top"] - p["cap"]
    z0, z1 = w["foot"] - 0.03, low + 0.02
    faces = blocks.strip(path, [(-0.05, z0), (p["out"], z0), (p["out"], z1), (-0.05, z1)])
    c = p["cap_out"]
    cap = [(-0.05, low), (c - 0.02, low), (c, low + 0.025), (c, p["top"] - 0.04)]
    faces += blocks.strip(path, [*cap, (c - 0.03, p["top"]), (-0.05, p["top"])])
    line, _ = _side(plan, 0)
    n = plan["window"]
    a = n["at"] - s0
    r, f = n["half"] - 0.002, n["frame"]
    sill = [(-f["front"] - 0.05, p["top"] - 0.06), (c + 0.02, p["top"] - 0.06)]
    sill += [(c + 0.02, p["top"] + 0.01), (-f["front"] - 0.05, f["foot"] + 0.01)]
    faces += blocks.strip([line.at(a - r), line.at(a + r)], sill)
    n, d, seam = p["joints"], p["out"] + 0.003, []
    z = n["z"]
    seam += blocks.strip(path, [(0.0, z - 0.005), (d, z - 0.005), (d, z + 0.005), (0.0, z + 0.005)])
    for a in n["s"]:
        a -= s0
        seam += block(line, (a - 0.005, a + 0.005), (-d, 0.0), (w["foot"], z - 0.004))
        seam += block(line, (a - 0.005, a + 0.005), (-d, 0.0), (z + 0.004, low + 0.01))
    return [("base", faces), ("seam", seam)]


def _inside(plan):
    """The belfry behind its arches: a floor and a ceiling."""
    b, w = plan["belfry"], plan["walls"]
    t = w["thick"] - 0.03
    (s0, s1), (u0, u1) = ((v[0] + t, v[1] - t) for v in (w["s"], w["u"]))
    faces = blocks.box((s0, s1), (u0, u1), (b["floor"] - 0.2, b["floor"]))
    faces += blocks.box((s0, s1), (u0, u1), (w["top"] - 0.1, w["top"] + 0.05))
    return [("wall", faces)]


def _roof(plan):
    """A pyramid of tiles with a gutter, a fascia and a level soffit all round."""
    e, walls = plan["eave"], ring(plan)
    lip = grown(walls, e["lip"])
    (s0, u0), (s1, _), (_, u1), _ = lip
    half = min(s1 - s0, u1 - u0) / 2
    top = ((s0 + s1) / 2, (u0 + u1) / 2, e["z"] + e["pitch"] * half)
    tops = [[(*lip[k], e["z"]), (*lip[(k + 1) % 4], e["z"]), top] for k in range(4)]
    sides, under = roofs.closed(tops, e["z"] - 0.05)
    out = [("tile", tops), ("frame", sides + under)]
    f, z = e["fascia"], e["soffit"]
    board = [(f - 0.05, z - 0.012), (f, z - 0.012), (f, e["z"] - 0.02), (f - 0.05, e["z"] - 0.02)]
    out.append(("frame", blocks.loop(walls, board)))
    out.append(("soffit", blocks.loop(walls, [(-0.3, z), (f - 0.03, z), (f - 0.03, z + 0.03),
                                              (-0.3, z + 0.03)])))  # fmt: skip
    g0, g1 = e["gutter"]
    gutter = eaves.gutter(e["lip"], g0, g1)
    out.append(("frame", blocks.loop(walls, gutter)))
    clay, dark = [], []
    for k in range(4):
        line, length = blocks.side(lip, k)
        for tile in ends(
            line, 0.06, length - 0.06, 0.02, e["z"], e["pitch"], roofs.TILE, tongues=True
        ):
            roofs.put(tile, clay, dark)
        for tile in ridge([(*lip[k], e["z"] + 0.02), top], 0.42, 0.1, 0.1, parts=3):
            roofs.put(tile, clay, clay)
    guards, g = [], e["guards"]
    for k in range(4):
        line, length = blocks.side(lip, k)
        for i, up in enumerate(g["rows"]):
            n = int((length / 2 - up - 0.25) / g["pitch"])
            for j in range(-n, n + 1 - i % 2):
                a = length / 2 + (j + 0.5 * (i % 2)) * g["pitch"]
                guards += roofs.guard(line, a, up, e["z"] + e["pitch"] * up, e["pitch"], g)
    skin_, lids = blocks.turned(
        top[:2],
        [(0.16, top[2] - 0.12), (0.13, top[2] + 0.06), (0.05, e["knob"] - 0.02), (0.02, e["knob"])],
        8,
    )
    return [*out, ("tile", clay + skin_ + lids), ("soffit", dark), ("frame", guards)]


def _letters(plan):
    n, (line, _) = plan["letters"], _side(plan, 0)
    a, faces = n["middle"] - ring(plan)[0][0], []
    for text, z0, z1, wide in n["lines"]:
        faces += letters.line_of(line, a, (z0, z1), wide, text, n["off"])
    return [("letter", faces)]


def _hoses(plan):
    """The two capped hose couplings on the south side, one over the other above the base."""
    h, (line, _) = plan["hoses"], _side(plan, 1)
    return couplings(line, [(h["u"] - ring(plan)[1][1], z) for z in h["z"]])


def parts(plan):
    wall, sashes, blinds = _walls(plan)
    return [
        ("_tower", wall + _bands(plan) + _base(plan), []),
        ("_tower_windows", sashes, []),
        ("_tower_blinds_UNVERIFIED", blinds, []),
        ("_tower_flashing", _flashing(plan), []),
        ("_belfry_inside_UNVERIFIED", _inside(plan), []),
        ("_tower_roof", _roof(plan), []),
        ("_letters", _letters(plan), []),
        ("_hose_couplings", _hoses(plan), []),
    ]
