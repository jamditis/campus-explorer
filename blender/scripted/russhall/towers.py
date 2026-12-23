"""Russ Hall's two stair towers: a plain shaft in each inner corner of the south side, a ledge with
a copper sheet, and an open belfry of four arches under a tiled pyramid.

Pure: `parts` gives [(label, [(material key, faces), ...], rods), ...]; faces are rings of (s, u, z)
in the building's frame that look out. The numbers are in towers.json.
"""

from facade import blocks, lowroof, patchwork, relief
from facade.lines import Line
from facade.masonry import block
from facade.patchwork import Piece, arched, around, box
from facade.relief import Patch

from . import sashes
from .slopes import clay, slab, tile_ends


def _ring(at, half):
    s, u = at
    return [(s + x * half, u + y * half) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def _sides(at, half):
    """The four walls of a square as lines through their middles: south, east, north, west."""
    s, u = at
    middles = ((0, -1), (1, 0), (0, 1), (-1, 0))
    return [Line((s + x * half, u + y * half), 90 * k) for k, (x, y) in enumerate(middles)]


def _south(p, line, at, door):
    """The shaft's south face with its three windows, the arched relief over the lowest and the
    door with its flat hood."""
    half, foot, top = p["shaft"]["half"], p["shaft"]["foot"], p["shaft"]["top"]
    w, sash, patches, extra = p["south_windows"], p["sash"], [], []
    a = p["window_line"] * (1 if at[0] > p["axis"] else -1)
    for one in (w["small"], w["second"], w["first"]):
        e = one["wide"] / 2
        patches += sashes.sash((a - e, a + e), one["z"], sash)
        sill = (one["z"][0] - 0.1, one["z"][0] - 0.02)
        extra.append(("wall", block(line, (a - e - 0.05, a + e + 0.05), (-0.05, 0.05), sill)))
    c, half_door, (z0, z1) = door["s"] - at[0], door["wide"] / 2, door["z"]
    deep = p["door_deep"]
    patches.append(Patch(c - half_door, c + half_door, z0, z1, deep, "frame"))
    leaf = half_door - 0.08
    for a0, a1 in ((c - leaf, c - 0.02), (c + 0.02, c + leaf)):
        patches.append(Patch(a0, a1, z0 + 0.02, z1 - 0.08, deep + 0.03, "panel"))
        patches.append(Patch(a0 + 0.12, a1 - 0.12, z0 + 0.9, z1 - 0.22, deep + 0.05, "glass"))
    made = relief.skin(line, (-half, half), (foot, top), patches, (True, True))
    wide, r = w["first"]["wide"] / 2 + 0.06, w["first"]["relief"]
    outer = arched(a - wide, a + wide, r[0], r[1], 16)
    inner = arched(a - wide + 0.08, a + wide - 0.08, r[0] + 0.16, r[1] - 0.08, 16)
    pieces = [Piece(q, -0.035, "wall") for q in around(outer, [inner])] + [
        Piece(inner, -0.017, "wall")
    ]
    for key, faces in patchwork.skin(line, pieces, 0.05).items():
        extra.append((key, faces))
    hood = p["hood"]
    e, (h0, h1) = half_door + hood["ear"], hood["z"]
    ring = [(-0.05, h0), (0.05, h0), (hood["out"], h1 - 0.1), (hood["out"], h1), (-0.05, h1)]
    extra.append(("wall", lowroof.bracket(line, c, 2 * e, ring)))
    for x in (c - e + 0.12, c + e - 0.12):
        ring = [(-0.05, h0 - 0.3), (0.06, h0 - 0.3), (0.16, h0 + 0.02), (-0.05, h0 + 0.02)]
        extra.append(("wall", lowroof.bracket(line, x, 0.16, ring)))
    return made, extra


def shaft(p, k):
    """The shaft of a tower: its south face and the narrow windows toward the lots."""
    at, half = p["centres"][k], p["shaft"]["half"]
    foot, top = p["shaft"]["foot"], p["shaft"]["top"]
    lines, court = _sides(at, half), 1 if k == 0 else 3
    south, extra = _south(p, lines[0], at, p["west_tower_door" if k == 0 else "east_tower_door"])
    slits, w = p["court_side_slits"], p["slim"]
    a = (slits["u"] - at[1]) * (1 if court == 1 else -1)
    patches = []
    for z in slits["z"]:
        span = a - slits["wide"] / 2, a + slits["wide"] / 2
        patches += sashes.sash(span, z, w, meeting=False)
    side = relief.skin(lines[court], (-half, half), (foot, top), patches, (True, True))
    body = blocks.shell(_ring(at, half), foot, top, {0: south, court: side})
    out = [("wall" if key == "dark" else key, faces) for key, faces in body.items()]
    g, (z0, z1) = p["ledge"]["half"] - half, p["ledge"]["z"]
    mould = [(-0.1, z0), (0.02, z0), (0.06, z0 + 0.1), (0.07, z0 + 0.14), (g - 0.06, z0 + 0.24),
             (g - 0.03, z0 + 0.27), (g - 0.03, z0 + 0.36), (-0.1, z0 + 0.36)]  # fmt: skip
    sheet = [(-0.5, z0 + 0.34), (g, z0 + 0.34), (g, z0 + 0.4), (-half + p["belfry"]["half"], z1),
             (-0.5, z1)]  # fmt: skip
    ring = _ring(at, half)
    out.append(("wall", blocks.loop(ring, mould)))
    out.append(("flashing", blocks.loop(ring, sheet)))
    return [*out, *extra]


def belfry_walls(p, at, sides):
    """The belfry's walls on some of its four sides (south, east, north, west), each with its arch,
    the thin string at the springing and the rail in the opening."""
    b, o, thick = p["belfry"], p["opening"], p["belfry"]["thick"]
    half, (z0, z1), r = b["half"], b["z"], o["wide"] / 2
    out, white, lines = [], [], _sides(at, half)
    for k in sides:
        e = half if k % 2 == 0 else half - thick
        hole = arched(-r, r, o["foot"], o["crown"], 20)
        pieces = [Piece(q, 0.0, "wall") for q in around(box(-e, e, z0 - 0.1, z1 + 0.1), [hole])]
        out += patchwork.skin(lines[k], pieces, thick).items()
        g, ear = b["string_out"], b["ear"]
        end = half + g if k % 2 == 0 else half - 0.12
        for a in ((-end, -r + ear), (r - ear, end)):
            white += block(lines[k], a, (-g, 0.12), b["string"])
        white += block(lines[k], (-r - 0.05, r + 0.05), (0.08, 0.17), o["bar"])
    return [*out, ("wall", white)]


def belfry_rest(p, at):
    """The belfry's cornice, and the floor and ceiling one sees through its arches."""
    b, o, thick = p["belfry"], p["opening"], p["belfry"]["thick"]
    half, (z0, z1), (c0, c1) = b["half"], b["z"], b["cornice"]
    white = blocks.loop(_ring(at, half), [
        (-0.15, c0), (0.02, c0), (0.035, c0 + 0.03), (0.02, c0 + 0.05), (0.02, c0 + 0.14),
        (0.07, c0 + 0.17), (0.09, c0 + 0.23), (0.17, c0 + 0.3), (0.2, c1), (-0.15, c1),
    ])  # fmt: skip
    s, u = at
    e = half - thick + 0.02
    white += blocks.box((s - e, s + e), (u - e, u + e), (z1 - 0.05, c1 - 0.03))
    floor = blocks.box((s - e, s + e), (u - e, u + e), (z0 - 0.15, o["foot"] - 0.04))
    return [("wall", white), ("flashing", floor)]


def pyramid(p, at):
    """The tiled roof: four slopes, tile ends, caps on the hips and a small knob."""
    r, t = p["roof"], p["roof"]["tile"]
    half, z, tip = r["half"], r["eave"], (*at, r["eave"] + r["slope"] * r["half"])
    ring = [(*q, z) for q in _ring(at, half)]
    tops = [[ring[k], ring[(k + 1) % 4], tip] for k in range(4)]
    under, edges = slab(tops, r["thick"])
    ends, caps, c = [], [], r["cap"]
    for k, line in enumerate(_sides(at, half)):
        ends += tile_ends(line, -half + 0.08, half - 0.08, z, r["slope"], t, hips=(True, True))
        caps += lowroof.ridge([ring[k], tip], c["length"], c["radius"], c["high"], parts=3)
    top = r["knob"]
    skin, lids = blocks.turned(
        at, [(0.13, tip[2] - 0.12), (0.13, top - 0.08), (0.05, top)], 8
    )  # fmt: skip
    return [("tile", tops + lids), ("wall", under), ("shade", edges), *clay(ends),
            *clay(caps, "tile"), ("round tile", skin)]  # fmt: skip


def parts(p):
    """Both towers, each in two parts: the shaft, which ground and roofs hide in part, and what
    stands over the roofs. The east belfry's east wall, in no photograph, is one more."""
    out = []
    for k, name in enumerate(("west", "east")):
        at = p["centres"][k]
        mark = "_UNVERIFIED" if name == "west" else ""
        out.append((f"_{name}_shaft{mark}", shaft(p, k), []))
        seen = (0, 1, 2, 3) if name == "west" else (0, 2, 3)
        walls = belfry_walls(p, at, seen)
        out.append((f"_{name}_belfry", [*walls, *belfry_rest(p, at), *pyramid(p, at)], []))
        if name == "east":
            out.append((f"_{name}_belfry_east_wall_UNVERIFIED", belfry_walls(p, at, [1]), []))
    return out
