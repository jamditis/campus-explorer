"""The long west wall of the College: seven round-arched windows in stepped reveals with blinds
behind them, a string course at their springing, blocks of cast stone on the piers, downspouts,
and the end wall to the north. Pure."""

from facade import blocks
from facade.lines import Line
from facade.lowroof import square_pipe
from facade.masonry import block
from facade.patchwork import Piece, around, box, skin

from . import glazing, letters
from .fittings import couplings, wedge_lamps


def windows(plan):
    w = plan["windows"]
    return [
        {"at": a, "half": w["orders"][0][0], "spring": w["spring"], "foot": w["foot"]}
        for a in w["at"]
    ]


def stretches(plan, tower, gable):
    """The two parts of the wall that show, [(south end, north end)], and their windows. Each ends
    inside the wall of the tower or of the entrance gable that stands before it."""
    w = plan["wall"]
    ends = (w["north"], tower + 0.2), (gable - 0.2, w["south"])
    return [(e, [o for o in windows(plan) if e[0] < o["at"] < e[1]]) for e in ends]


def _wall(plan, line, ends, openings):
    """One stretch of the wall with the reveals of its windows, closed but for the holes."""
    w, n = plan["wall"], plan["windows"]
    pieces, taken = [], []
    for o in openings:
        more, ring = glazing.reveal(dict(o, foot=o["foot"] - 0.04), n["orders"], n["band"])
        pieces += more
        taken.append(ring)
    face = box(*ends, w["foot"], w["top"])
    pieces += [Piece(r, 0.0, "wall") for r in around(face, taken)]
    return list(skin(line, pieces, w["thick"]).items())


def piers(plan, ends, openings):
    """What is left of a stretch between the raised bands of its windows: [(a0, a1)]."""
    half = plan["windows"]["orders"][0][0] + plan["windows"]["band"]["wide"]
    cuts = [ends[0], *(v for o in openings for v in (o["at"] - half, o["at"] + half)), ends[1]]
    return list(zip(cuts[::2], cuts[1::2], strict=True))


def _bands(plan, line, ends, openings):
    """String course, base, the blocks on it and the sloping sills: [(key, faces)]."""
    s, p, n = plan["string"], plan["plinth"], plan["windows"]
    string, base = [], block(line, ends, (-p["out"], 0.0), (plan["wall"]["foot"] - 0.03, p["top"]))
    for a in piers(plan, ends, openings):
        string += block(line, a, (-s["out"], 0.0), s["z"])
        a = a[0] + 0.004, a[1] - 0.004
        cap = p["block"] - p["cap"]
        base += block(line, a, (-p["out"], 0.0), (p["top"], cap))
        out = p["block_out"]
        ring = [(0.0, cap), (out - 0.015, cap), (out + 0.012, cap + 0.02)]
        ring += [(out + 0.012, p["block"] - 0.03), (out - 0.01, p["block"]), (0.0, p["block"])]
        base += blocks.strip([line.at(v) for v in a], ring)
    sill = []
    for o in openings:
        r, z, f = o["half"], n["foot"], n["frame"]
        ring = [(-f["front"] - 0.05, z - 0.05), (p["out"] + 0.02, z - 0.05)]
        ring += [(p["out"] + 0.02, z - 0.01), (-f["front"] - 0.05, f["foot"] + 0.01)]
        sill += blocks.strip([line.at(o["at"] - r + 0.002), line.at(o["at"] + r - 0.002)], ring)
    seam, d = [], (-p["out"] - 0.003, -p["out"] + 0.02)
    for a in sorted({round(o["at"] + x, 3) for o in openings for x in p["joints"]}):
        if ends[0] < a < ends[1]:
            seam += block(line, (a - 0.005, a + 0.005), d, (plan["wall"]["foot"], p["top"] - 0.03))
    return [("wall", string), ("base", base + sill), ("seam", seam)]


def _spouts(plan, line):
    """The dark red downspouts with their necks under the gutter and a shoe before the base."""
    s, p, faces = plan["spouts"], plan["plinth"], []
    near = s["off"] + s["wide"] / 2
    u, z = s["gutter"]
    for a, foot in s["at"]:
        step = p["block_out"] + near + 0.02
        ways = [(line.start[1] - u, z), (line.start[1] - u, z - 0.12), (near, s["bend"])]
        ways += [(near, p["block"] + 0.12), (step, p["block"] - 0.02), (step, foot)]
        faces += square_pipe([(*line.at(a, -o), h) for o, h in ways], s["wide"], (1.0, 0.0))
        for h in (145.0, 142.2, 139.6):  # the straps that hold it
            faces += block(line, (a - 0.075, a + 0.075), (-near - 0.02, 0.02), (h, h + 0.04))
    return [("spout", faces)]


def _pier(plan):
    """What the last pier before the link carries: a lamp, two red plates, the first with FDC in
    white, and two hose couplings under them."""
    n, p, plates, words = plan["pier"], plan["plinth"], [], []
    low = Line((0.0, plan["wall"]["u"] - p["out"]), 0)
    high = Line((0.0, plan["wall"]["u"] - p["block_out"]), 0)
    for a0, a1, z0, z1 in n["signs"]:
        plates += block(low, (a0, a1), (-0.02, 0.02), (z0, z1))
    a0, a1, z0, z1 = n["signs"][0]
    words = letters.line_of(low, (a0 + a1) / 2, (z0 + 0.04, z1 - 0.04), 0.24, "FDC", (0.018, 0.034))
    lamp = wedge_lamps(high, n["lamp"]["at"], n["lamp"])
    return [*lamp, ("alarm", plates), ("white", words), *couplings(low, n["couplings"], 0.28)]


def _north_wall(plan):
    """The wall at the north end: down to the ground as far as Life Hall, over that building's roof
    from there to its back corner, with the downspouts of the eave over it. Beside it the upper
    wall stands further back, and a strip of roof covers the rooms that reach on below."""
    w, n, p, s = plan["wall"], plan["north"], plan["plinth"], plan["string"]
    line = Line((w["north"], 0.0), -90)
    top, thick = w["top"], (0.0, 0.4)
    faces = block(line, (-n["free"], -w["u"] - w["thick"]), thick, (w["foot"], top))
    faces += block(line, (-n["back"], -n["free"]), thick, (n["over"] - 0.03, top))
    faces += blocks.box(
        (w["north"] + 0.4, n["life"]), (n["back"] - 0.25, n["back"]), (w["foot"], top + 0.3)
    )
    # up to the end of the roof, over the wall
    ends = (w["north"] + 0.02, w["north"] + 0.42), (n["back"] - 0.23, n["back"] - 0.02)
    faces += blocks.box(*ends, (top - 0.02, top + 0.28))
    a = (-n["free"] + 0.02, -w["u"] + 0.0)
    base = block(line, (a[0], a[1] + p["out"]), (-p["out"], 0.0), (w["foot"] - 0.03, p["block"]))
    string = block(line, (a[0], a[1] + s["out"]), (-s["out"], 0.0), s["z"])
    wide = plan["spouts"]["wide"]
    near = plan["spouts"]["off"] + wide / 2
    pipes, (out, high) = [], n["gutter"]
    for a, foot in n["spouts"]:
        ways = [(out, high), (out, high - 0.12), (near, plan["spouts"]["bend"])]
        if foot < p["block"]:  # a shoe before the base
            step = p["out"] + near + 0.02
            ways += [(near, p["block"] + 0.12), (step, p["block"] - 0.02), (step, foot)]
        else:
            ways.append((near, foot))
        pipes += square_pipe([(*line.at(-a, -o), h) for o, h in ways], wide, (0.0, 1.0))
    lid = blocks.box(*(n["lid"][k] for k in "suz"))
    return [("wall", faces + string), ("base", base), ("spout", pipes), ("deck", lid)]


def _beside_life_hall(plan):
    """The ground floor's walls under Life Hall's roof, where the rooms reach further north."""
    w, n = plan["wall"], plan["north"]
    beside, back = Line((n["jog"], 0.0), -90), n["jog"] + 0.4
    to, end, z = w["north"] + 0.2, n["back"] - 0.02, (w["foot"], n["over"])
    faces = block(beside, (-end, -n["free"]), (0.0, 0.4), z)
    faces += blocks.box((back, to), (n["free"] + 0.02, n["free"] + 0.34), z)
    faces += blocks.box((back, to + 0.18), (end - 0.23, end), z)
    lid = (n["over"] - 0.3, n["over"])
    faces += blocks.box((back, to), (n["free"] + 0.34, end - 0.23), lid)
    return [("wall", faces)]


def parts(plan, tower=-11.476, gable=3.61):
    """[(label, [(key, faces)], rods)] of the wall."""
    line, n = Line((0.0, plan["wall"]["u"]), 0), plan["windows"]
    wall, sashes, blinds = [], [], []
    for ends, openings in stretches(plan, tower, gable):
        wall += _wall(plan, line, ends, openings) + _bands(plan, line, ends, openings)
        for o in openings:
            hole = dict(o, half=n["orders"][-1][0])
            sashes += glazing.sash(line, hole, n["frame"], n["mullions"], n["transoms"], n["fin"])
            blinds += glazing.blinds(line, hole, n["frame"], n["mullions"], n["blind"])
    return [
        ("_west_wall", wall, []),
        ("_west_windows", sashes, []),
        ("_blinds_UNVERIFIED", blinds, []),
        ("_downspouts", _spouts(plan, line), []),
        ("_pier_fittings", _pier(plan), []),
        ("_north_wall", _north_wall(plan), []),
        ("_beside_life_hall_UNVERIFIED", _beside_life_hall(plan), []),
    ]
