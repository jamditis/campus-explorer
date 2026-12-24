"""The north pavilion: one tall storey of white stucco. Three round-arched windows whose reveals
step back in five orders look west over a stone base; on the north front the same arches come down
to the ground between stone pillars. Pure."""

from ccom import glazing
from facade import blocks
from facade.lines import Line
from facade.lowroof import square_pipe
from facade.masonry import block
from facade.mass import Mass
from facade.patchwork import Piece, around

from .common import NORTH, WEST, base, flat, upright


def _window(plan, at, n):
    """An arched window with its middle at `at` on a wall: (its pieces, the outline they fill,
    its opening)."""
    r, f, step = plan["radii"], plan["frame_of_window"], plan["steps"]
    k = step["count"]
    wide = r["ring"] - r["glass"]
    orders = [(r["ring"] - wide * i / k, step["deep"] * i / k) for i in range(k + 1)]
    o = {"at": at, "half": r["ring"], "spring": plan["spring"], "foot": n["foot"]}
    band = {"wide": r["band"] - r["ring"], "out": plan["band_out"]}
    pieces, outline = glazing.reveal(o, orders, band)
    o, front = dict(o, half=r["glass"]), step["deep"]
    whole = glazing.outline(o)
    lights = glazing.lights(o, dict(f, foot=n["frame"]), f["mullions"], n["transoms"])
    pieces += [Piece(ring, front, "frame") for ring in around(whole, lights)]
    pieces += [Piece(ring, front + f["deep"], "glass", "frame") for ring in lights]
    return pieces, outline, o


def _fins(plan, line, o):
    n, d = plan["fin"], plan["steps"]["deep"]
    z, r = plan["spring"] - 0.008, o["half"] + n["over"]
    return block(line, (o["at"] - r, o["at"] + r), (d - n["out"], d + 0.003), (z - n["thick"], z))


def _sill(line, o, n, wide):
    """The sill in the reveal: grey stone that falls a little to the front."""
    a0, a1, (d0, d1), (z0, z1) = o["at"] - wide, o["at"] + wide, n["d"], n["z"]
    low = n["low"]
    ring = [(d0, low), (d1, low), (d1, z1), (d0 + 0.02, z0), (d0, z0 - 0.015)]
    rows = [[(*line.at(a, d), z) for d, z in ring] for a in (a0, a1)]
    k = len(ring)
    sides = [[rows[0][i], rows[1][i], rows[1][(i + 1) % k], rows[0][(i + 1) % k]] for i in range(k)]
    return [*[r[::-1] for r in sides], rows[0][::-1], rows[1]]


def _front(plan, b, side, n, first):
    """One front's windows in the block `b`, and what stands on them. `first` is where its wall's
    line starts and which way the plan's places count along it."""
    line, (start, sign) = b.line(side), first
    fins, sills, spots = [], [], sorted(sign * (at - start) for at in n["at"])
    for a in spots:
        pieces, outline, o = _window(plan, a, n)
        b.inlay(side, pieces, outline)
        fins += _fins(plan, line, o)
        sills += _sill(line, o, n["sill"], plan["radii"]["band"] - 0.01)
    return line, spots, [("frame", fins), ("sill", sills)]


def _pillars(plan, line, spots):
    """The stone pillars between the arches of the north front, each with a base of two blocks."""
    n, z, out = plan["pillars"], plan["spring"], []
    foot = plan["walls"]["z"][0] + 0.05
    for a, c in zip(spots, spots[1:], strict=False):
        at, half = (a + c) / 2, n["half"]
        out += block(line, (at - half, at + half), (-n["out"], 0.05), (foot, z))
        for wide, z1 in n["foot"]:
            ends = (at - half - wide, at + half + wide)
            out += block(line, ends, (-n["out"] - wide, 0.05), (foot + wide, z1))
        cap = (at - half - 0.03, at + half + 0.03)
        out += block(line, cap, (-n["out"] - 0.03, 0.05), (z - 0.1, z + 0.02))
    return [("stone", out)]


def _bands(plan, west, north):
    """The string course at the springing, which stops at the arches, the base and the band under
    the eaves."""
    w, r, st = plan["walls"], plan["radii"]["band"], plan["string"]
    (s0, s1), (u0, u1), foot = w["s"], w["u"], w["z"][0] + 0.03
    left = [(s0, u) for u in sorted(north, reverse=True)]
    corner = [(s0, north[0] - r), (s0, u0), (west[0] - r, u0)]
    end = [(west[-1] + r, u0), (s1, u0), (s1, plan["link"])]
    ways = [[(s0, u1 + 0.03), (s0, left[0][1] + r)], corner]
    ways += [[(a + r, u0), (c - r, u0)] for a, c in zip(west, west[1:], strict=False)] + [end]
    string = [f for way in ways for f in blocks.strip(way, flat(st["out"], *st["z"]))]
    ring = [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]
    band = blocks.loop(ring, flat(plan["eave_band"]["out"], *plan["eave_band"]["z"]))
    b = plan["base"]
    whole = [corner[0], (s0, u0), (s1, u0), (s1, plan["link"])]
    out = [("wall", string), ("frame", band), *base(whole, b, foot, ways[1:])]
    return out + base(ways[0], b, foot)


def _joints(plan, west):
    """The upright joints of the base in the west: on the windows' middles and beside them."""
    b, u = plan["base"], plan["walls"]["u"][0]
    low = (plan["walls"]["z"][0] + 0.03, b["seam"] - 0.005)
    high = (b["seam"] + 0.005, b["top"] - b["cap"])
    spots = [(at + a, low) for at in west for a in b["blocks"]]
    spots += [(at, z) for at in b["ends"] for z in (low, high)]
    return [upright([(a - 0.005, u), (a + 0.005, u)], b["out"], z) for a, z in spots]


def _spouts(plan):
    """Downspouts: out of the gutter, by a slanting neck to the wall and down to the drain, whose
    white pipe stands out of the ground."""
    n, w, faces, shoes = plan["spouts"], plan["walls"], [], []
    face = {"west": w["u"][0], "south": w["s"][1], "north": w["s"][0]}
    for side, at, foot in n["at"]:
        out = 1 if side == "south" else -1
        run = [(n["gutter"], n["z"][0]), (n["gutter"], n["z"][0] - 0.12), (n["off"], n["z"][1])]
        run += [(n["off"], 138.9), (n["foot"], 138.8), (n["foot"], n["shoe"])]
        points = [(face[side] + out * o, z) for o, z in run]
        points = [(at, p, z) if side == "west" else (p, at, z) for p, z in points]
        faces += square_pipe(points, n["wide"], (1, 0) if side == "west" else (0, 1))
        s, u, _ = points[-1]
        h = n["wide"] / 2 + 0.012
        shoes += blocks.box((s - h, s + h), (u - h, u + h), (foot - 0.3, n["shoe"] + 0.02))
        line = Line((0.0, face[side]), 0) if side == "west" else None
        for z in n["straps"]:
            if line and z > foot:
                faces += block(
                    line, (at - 0.075, at + 0.075), (-n["off"] - 0.03, 0.02), (z, z + 0.04)
                )
    return [("spout", faces), ("white", shoes)]


def parts(plan):
    w = plan["walls"]
    b = Mass(w["s"], w["u"], w["z"])
    line, west, front = _front(plan, b, WEST, plan["west"], (w["s"][0], 1))
    side, north, more = _front(plan, b, NORTH, plan["north"], (w["u"][1], -1))
    made = [*b.faces(top="deck").items()]
    west = [w["s"][0] + a for a in west]
    places = sorted(plan["north"]["at"])
    return [
        ("_walls", [*made, *_bands(plan, west, places), *front], []),
        ("_joints", _joints(plan, west), []),
        ("_north_front", [*more, *_pillars(plan, side, north)], []),
        ("_downspouts", _spouts(plan), []),
    ]
