"""The portal of the old hall's gable: a double door under a fan light and a carved arch, between
two columns that carry the string course forward. Pure; the numbers are in gable.json, where `x`
counts from the portal's middle to the right and `out` from the gable's face.
"""

import math
from itertools import pairwise

from facade import blocks, lowroof
from facade.masonry import block
from facade.patchwork import Piece, arc, around, box
from russhall import carving
from russhall.carving import SUNK, dome, leaf, ribbon, scroll

from . import reliefs

PARTS = 24  # of the arch's half circle


def _pair(x):
    """The two ranges, left and right of the middle."""
    return [(-x[1], -x[0]), tuple(x)]


def _sunk(outline, panel, out, deep, what="carving"):
    """A face with a panel sunk in it."""
    return [Piece(r, -out, what) for r in around(outline, [panel])] + [Piece(panel, -deep, what)]


def front(p):
    """The portal's face in the gable's wall as (pieces, their outline), x from its middle."""
    foot, top, half = p["foot"], p["top"], p["half"]
    pieces = []
    for q in (p["pier"], p["strip"]):
        for x0, x1 in _pair(q["a"]):
            e, z = q["edge"], q["z"]
            panel = box(x0 + e, x1 - e, *z)
            pieces += _sunk(box(x0, x1, foot, top), panel, q["out"], q["deep"])
    pieces += _arch(p) + _door(p) + _fan(p)
    return pieces, box(-half, half, foot, top)


def _arch(p):
    a, j, foot = p["arch"], p["jamb"], p["foot"]
    z, r0, r1, wide = a["centre"], a["radius"], a["outer"], a["half"]
    out = []
    for e, (x0, x1) in zip((-1, 1), _pair((r0, wide)), strict=True):
        panel = box(*sorted(e * x for x in j["panel"]), *j["z"])
        out += _sunk(box(x0, x1, foot, z), panel, j["out"], j["deep"])
    for (outer, inner), d in zip(pairwise((r1, *a["fillets"], r0)), a["out"], strict=True):
        out += [Piece(q, -d, "carving") for q in _hoop(z, outer, inner)]
    corner = [(wide, z), (wide, a["top"]), (-wide, a["top"]), (-wide, z)]
    out.append(Piece([*corner, *arc((0, z), r1, 180, 0, PARTS)], -a["spandrel"], "carving"))
    out.append(Piece(box(-wide, wide, a["top"], p["top"]), -a["out"][0], "carving"))
    return out


def _hoop(z, outer, inner):
    """The half ring between two radii in its parts."""
    a, b = (arc((0, z), r, 0, 180, PARTS) for r in (outer, inner))
    return [[a[k], a[k + 1], b[k + 1], b[k]] for k in range(PARTS)]


def _door(p):
    """Two leaves with two narrow panes and two panels each, in a frame."""
    d, r, z = p["door"], p["arch"]["radius"], p["arch"]["centre"]
    whole, (z0, z1), out = box(-r, r, p["foot"], z), d["z"], []
    leaves = [box(*x, z0, z1) for x in _pair((d["gap"] / 2, d["half"]))]
    out += [Piece(q, d["deep"], "door") for q in around(whole, leaves)]
    for (x0, _), ring in zip(_pair((d["gap"] / 2, d["half"])), leaves, strict=True):
        lights = [box(x0 + a, x0 + b, *d["glass"]["z"]) for a, b in d["glass"]["x"]]
        rims = [
            box(x0 + a - 0.025, x0 + b + 0.025, h0 - 0.025, h1 + 0.025)
            for q in (d["glass"], d["panels"])
            for a, b in q["x"]
            for h0, h1 in [q["z"]]
        ]
        fields = [box(x0 + a, x0 + b, *d["panels"]["z"]) for a, b in d["panels"]["x"]]
        leaf_d = d["deep"] + d["leaf"]
        out += [Piece(q, leaf_d, "door") for q in around(ring, rims)]
        for rim, inner in zip(rims, [*lights, *fields], strict=True):
            out += [Piece(q, leaf_d - 0.012, "door") for q in around(rim, [inner])]
        out += [Piece(q, leaf_d + 0.03, "glass") for q in lights]
        out += [Piece(q, leaf_d + 0.006, "door") for q in fields]
    return out


def _fan(p):
    """The half round light over the door: its rim, and one pane with a round-headed outline for
    each gap between two spokes."""
    f, r, z = p["fan"], p["arch"]["radius"], p["arch"]["centre"]
    n, turn = f["gaps"], (180 - 2 * f["rest"]) / f["gaps"]
    lobe = f["lobes"] * math.sin(math.radians(turn / 2))
    glass = []
    for k in range(n):
        t = f["rest"] + (k + 0.5) * turn
        c = f["lobes"] * math.cos(math.radians(t)), z + f["lobes"] * math.sin(math.radians(t))
        glass += arc(c, lobe, t - 90, t + 90, 5)[: None if k == n - 1 else -1]
    glass += arc((0, z), f["hub"][1], 180 - f["rest"], f["rest"], 8)
    eye = arc((0, z), f["hub"][0], 6, 174, 8)
    rim = arc((0, z), f["rim"], 0, 180, PARTS)
    out = [Piece(q, f["deep"], "door") for q in _hoop(z, r, f["rim"])]
    out += [Piece(q, f["deep"] + 0.02, "door") for q in around(rim, [glass, eye])]
    return [*out, *(Piece(q, f["deep"] + 0.07, "glass") for q in (glass, eye))]


def ironmongery(p, line):
    """What stands before the door and the fan light: transom, studs, spokes and pull plates."""
    f, t, d = p["fan"], p["transom"], p["door"]
    z, r = p["arch"]["centre"], p["arch"]["radius"] - 0.003
    rail = [(-d["deep"] - 0.02, t["z"][0]), *t["profile"], (-d["deep"] - 0.02, t["z"][1])]
    dark = blocks.strip([line.at(-r), line.at(r)], rail)
    sheet, shapes = carving.on(line, t["out"]), []
    for k in range(t["studs"]):
        x = (k - (t["studs"] - 1) / 2) * t["pitch"]
        shapes.append(reliefs.knob((x, t["stud_z"]), t["radius"], t["radius"], 8))
    dark += carving.laid(shapes, sheet)
    turn, shapes = (180 - 2 * f["rest"]) / f["gaps"], []
    spoke = f["spoke"]
    for k in range(f["gaps"] + 1):
        way = math.radians(f["rest"] + k * turn)
        x, y = math.cos(way), math.sin(way)
        if 0 < k < f["gaps"]:
            points = [(v * x, z + v * y) for v, _ in spoke]
            wide = [w for _, w in spoke]
            shapes.append(ribbon(points, wide, [0.5 * w + 0.012 for w in wide]))
    for k in range(f["bosses"]):
        way = math.pi * (k + 0.5) / f["bosses"]
        at = f["boss_radius"] * math.cos(way), z + f["boss_radius"] * math.sin(way)
        shapes.append(reliefs.knob(at, 0.034, 0.05, 6))
    dark += carving.laid(shapes, carving.on(line, -f["deep"] - 0.02))
    plates, q = [], d["pull"]
    for e in (-1, 1):
        x = sorted(e * v for v in q["x"])
        near = -d["deep"] - d["leaf"]
        plates += block(line, x, (-near - 0.012, -near + 0.01), q["z"])
        mid = sum(x) / 2
        plates += block(line, (mid - 0.012, mid + 0.012), (-near - 0.05, -near), q["grip"])
    return dark, plates


def bands(p, line):
    """The carving beside the door, round the arch, in its corners and along the frieze."""
    s, j, a, c = p["strip"], p["jamb"], p["arch"], p["carved"]
    out, high = [], c["high"]
    (z0, z1), n = s["z"], c["foliage"]
    tall = (z1 - z0 - 0.04) / n
    for x in (sum(q) / 2 for q in _pair(s["a"])):
        shapes = [
            reliefs.moved(reliefs.foliage(c["wide"], tall, high), x, z0 + 0.02 + k * tall)
            for k in range(n)
        ]
        out += carving.laid(sum(shapes, []), carving.on(line, s["deep"]))
    (z0, z1), wide = j["z"], c["narrow"]
    row = reliefs.flowers(z1 - z0 - 0.04, c["pitch"], wide, high)
    for x in (sum(q) / 2 for q in _pair(j["panel"])):
        out += carving.laid(reliefs.moved(row, x, z0 + 0.02), carving.on(line, j["deep"]))
    middle = sum(a["fillets"]) / 2
    row = reliefs.quarter(reliefs.flowers(math.pi * middle - 0.06, c["pitch"], wide, high))
    bend = carving.round_band((0, a["centre"]), middle)
    out += carving.laid(reliefs.moved(row, 0.03), carving.on(line, a["out"][1], bend))
    corner = reliefs.moved(reliefs.spandrel(high), a["half"] - 0.01, a["top"] - 0.03)
    out += carving.laid(reliefs.both(corner), carving.on(line, a["spandrel"]))
    f = p["frieze"]
    vine = carving.vine(f["half"], c["frieze"], f["period"], 0.7 * high)
    out += carving.laid(reliefs.moved(reliefs.both(vine), 0, f["z"]), carving.on(line, f["out"]))
    return out


def way(p, line, reach):
    """The way of a moulding over the portal that breaks forward over the columns, from one end
    of it to the other: [(s, u), ...]."""
    c, far = p["columns"]["at"], p["entablature"]["far"]
    half = p["entablature"]["half"]
    over = [(-c - half, 0.0), (-c - half, far), (-c + half, far), (-c + half, 0.0)]
    points = [(-reach, 0.0), *over, *((-x, o) for x, o in reversed(over)), (reach, 0.0)]
    return [line.at(x, -o) for x, o in points]


def entablature(p, line):
    """The architrave and the blocks of the frieze over the columns; the cornice is the gable's
    string course, which follows way()."""
    e, c, out = p["entablature"], p["columns"]["at"], []
    out += blocks.strip(way(p, line, p["half"] + 0.03), e["architrave"])
    z0, z1, near = e["architrave"][0][1] + 0.02, e["frieze"][1], e["far"] - 0.004
    for s in (-1, 1):
        wide, half = e["half"] - 0.004, e["block"]
        out += block(line, (s * c - wide, s * c + wide), (-e["back"], 0.1), (z0, z1))
        # a little higher, inside the cornice, so that the two tops are not in one plane
        out += block(line, (s * c - half, s * c + half), (-near, 0.08), (z0 + 0.02, z1 + 0.02))
        middle = (e["frieze"][0] + e["frieze"][1]) / 2 - 0.01
        face = reliefs.both([
            scroll((0.055, 0.03), 0.035, 200, 1.0, 0.022, 0.016),
            leaf((0.01, -0.06), (0.11, -0.03), 0.045, 0.014),
            leaf((0.01, 0.02), (0.02, 0.085), 0.03, 0.014),
        ])  # fmt: skip
        out += carving.laid(reliefs.moved(face, s * c, middle), carving.on(line, near))
        for x in (-1, 1):
            egg = [
                (0.04 * math.cos(t), 0.07 * math.sin(t))
                for t in (math.pi * k / 5 for k in range(10))
            ]
            at = s * c + x * (e["half"] + e["block"]) / 2, middle
            out += carving.laid(
                reliefs.moved([reliefs.tablet(egg, 0.02)], *at), carving.on(line, e["back"])
            )
    return out


def _wrapped(line, x, out, radius):
    """The sheet bent round a shaft: x runs round it from its front to the right."""

    def at(v, z, h):
        t = v / radius
        return (*line.at(x + (radius + h) * math.sin(t), -out - (radius + h) * math.cos(t)), z)

    return at


def _swags(z, radius, count, drop, high):
    """Garlands round a drum between knobs."""
    step, out = 2 * math.pi * radius / 6, []
    for k in range(count):
        x = (k - (count - 1) / 2) * step
        way = [(x + step * (v / 4 - 0.5), z - drop * (1 - (v / 2 - 1) ** 2)) for v in range(5)]
        out.append(ribbon(way, 0.035, high))
        out.append(leaf((x - step / 2, z + 0.01), (x - step / 2, z - 1.5 * drop), 0.035, high))
    return out


def columns(p, line):
    """The two columns on their pedestals: (what is round, what has edges)."""
    c = p["columns"]
    smooth, flat = [], []
    for e in (-1, 1):
        x, near = e * c["at"], c["out"]
        for q in c["shaft"]:
            made, sharp = carving.lathe(line.at(x, -near), q["profile"], q["sides"])
            smooth, flat = smooth + made, flat + sharp
        for q in c["blocks"]:
            half = q["half"]
            flat += block(line, (x - half, x + half), (-near - half, 0.02), q["z"])
        flat += carving.laid(_pedestal(c, x), carving.on(line, near + c["blocks"][1]["half"]))
        for q in c["leaves"]:
            sheet, step = (
                _wrapped(line, x, near, q["radius"]),
                2 * math.pi * q["radius"] / q["count"],
            )
            z0, z1 = q["z"]
            row = [
                leaf((k * step, z0), (k * step, z1), 0.95 * step, q["high"]) for k in range(-2, 3)
            ]
            flat += carving.laid(row, sheet)
        for q in c["swags"]:
            sheet = _wrapped(line, x, near, q["radius"])
            flat += carving.laid(_swags(q["z"], q["radius"], 4, q["drop"], 0.02), sheet)
        q = c["capital"]
        # the volutes lie on a square core that they hide
        core = (x - q["core"], x + q["core"]), (-near - q["out"], 0.02), q["core_z"]
        flat += block(line, *core) + carving.laid(_capital(c, x), carving.on(line, near + q["out"]))
    return smooth, flat


def _pedestal(c, x):
    """The diamond on a pedestal's front, inside a thin frame."""
    d, z = c["diamond"], sum(c["diamond"]["z"]) / 2
    tall, wide = (d["z"][1] - d["z"][0]) / 2, d["half"]
    ring = [(0, -tall), (wide, 0), (0, tall), (-wide, 0), (0, -tall)]
    out = [ribbon([(x + a, z + b) for a, b in ring], 0.03, 0.014)]
    for e in (-1, 1):
        out.append(
            ribbon([(x + e * d["edge"], z - tall), (x + e * d["edge"], z + tall)], 0.02, 0.012)
        )
    return out


def _capital(c, x):
    """Two volutes with a flower between them under the abacus."""
    z = c["capital"]["z"]
    half = [scroll((0.125, z), 0.05, 100, -1.15, 0.035, 0.05, [(0.03, z + 0.055)])]
    half.append(leaf((0.02, z - 0.05), (0.1, z - 0.02), 0.05, 0.03))
    flower_ = [dome((0, z + 0.03), [(0.05, SUNK), (0.045, 0.04), (0.015, 0.06)], 8)]
    return reliefs.moved(
        [*reliefs.both(half), *flower_, leaf((0, z), (0, z - 0.09), 0.06, 0.04)], x
    )


def finials(p, line):
    """The turned finials on the cornice over the columns, twisted at the neck."""
    f, smooth, flat = p["finials"], [], []
    for e in (-1, 1):
        at = line.at(e * p["columns"]["at"], -f["out"])
        for q in f["shaft"]:
            made, sharp = carving.lathe(at, q["profile"], q["sides"])
            smooth, flat = smooth + made, flat + sharp
        flat += _twist(at, f["twist"])
        q = f["bud"]
        sheet = _wrapped(line, e * p["columns"]["at"], f["out"], q["radius"])
        step, (z0, z1) = 2 * math.pi * q["radius"] / 6, q["z"]
        flat += carving.laid(
            [leaf((k * step, z0), (k * step, z1), 1.1 * step, 0.035) for k in range(6)], sheet
        )
    return smooth, flat


def _twist(at, t, sides=14, rows=10):
    """A shaft whose edges wind round it."""
    out, rings = [], []
    (z0, z1), (r0, r1) = t["z"], t["radius"]
    for k in range(rows):
        v = k / (rows - 1)
        r = r0 + (r1 - r0) * v
        ring = []
        for i in range(sides):
            w, far = 2 * math.pi * (i / sides + t["turns"] * v), r - 0.026 * (i % 2)
            ring.append((at[0] + far * math.cos(w), at[1] + far * math.sin(w), z0 + (z1 - z0) * v))
        rings.append(ring)
    for a, b in pairwise(rings):
        for i in range(sides):
            out += [[a[i - 1], a[i], b[i]], [a[i - 1], b[i], b[i - 1]]]
    return [*out, rings[0][::-1], rings[-1]]


def trim(p, line):
    """The imposts of the arch and the step at the door."""
    i, r, out = p["impost"], p["arch"]["radius"], []
    for x0, x1 in _pair((r - i["over"], p["arch"]["half"] - 0.01)):
        out += blocks.strip([line.at(x0), line.at(x1)], i["profile"])
        n = i["flutes"]
        step = (x1 - x0 - 0.05) / n
        rib = [(x0 + 0.025 + (k + 0.5) * step) for k in range(n)]
        for x in rib:
            depth = -i["ribs"]["out"], -i["ribs"]["out"] + 0.03
            out += block(line, (x - 0.25 * step, x + 0.25 * step), depth, i["ribs"]["z"])
    return out


def lantern(p, line):
    """The six-sided lantern before the arch's crown: (iron, glass, rods)."""
    q, iron, rods = p["lantern"], [], []
    x, at = q["x"], line.at(q["x"], -q["out"])
    (z0, z1), (r0, r1) = q["z"], q["radius"]
    glass, ends = blocks.turned(at, [(r0 - 0.012, z0 + 0.018), (r1 - 0.012, z1)], 6)
    for low, high, r in ((z0, z0 + 0.025, r0), (z1 - 0.01, z1 + 0.025, r1 + 0.012)):
        skin, lids = blocks.turned(at, [(r, low), (r, high)], 6)
        iron += skin + lids
    skin, lids = blocks.turned(at, q["roof"], 6)
    iron += skin + lids
    for k in range(6):
        t = 2 * math.pi * k / 6
        foot, head = (
            (at[0] + r * math.cos(t), at[1] + r * math.sin(t), z)
            for r, z in ((r0, z0 - 0.06), (r1, z1))
        )
        rods.append(("iron", 0.012, foot, head))
    way = [(*line.at(x, -o), z) for o, z in q["arm"]]
    for faces in lowroof.pipe(way, 0.022, 8):
        iron += faces
    iron += carving.laid(
        [dome((x, q["plate"]), [(0.065, SUNK), (0.06, 0.02), (0.03, 0.05)], 12)],
        carving.on(line, p["frieze"]["out"]),
    )
    return iron, glass + ends, rods
