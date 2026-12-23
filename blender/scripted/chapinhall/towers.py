"""The three small white towers with tiled pyramids: the stair tower behind the south end, and two
that grow through the yard eave, each with a quatrefoil window over the yard.

Pure: `parts` gives [(label, [(material key, faces), ...], rods), ...]; faces are rings of (s, u, z)
in the building's frame that look out, rods are thin round bars (material key, radius, foot, head).
The numbers are in towers.json; tiles, caps and gutters are the ones of roofs.json.
"""

import json
from pathlib import Path

from facade import blocks, inlay, lowroof, relief
from facade.patchwork import Piece, arched
from russhall.slopes import clay, tile_ends

from . import quatrefoil, sashes

ROOFS = json.loads(Path(__file__).with_name("roofs.json").read_text())["buildings"][0]


def ring(s, u):
    """The outline of a block, anticlockwise from its south-east corner."""
    return [(s[0], u[0]), (s[1], u[0]), (s[1], u[1]), (s[0], u[1])]


def _walls(t, p):
    """The shaft with what its west side shows: its faces."""
    w, top = t["walls"], t["eave"]["z"] - p["board"] + 0.02
    outline, z, skins, hollow = ring(w["s"], w["u"]), (w["foot"], top), {}, []
    if "window" in t:
        line, long = blocks.side(outline, 2)
        a = [w["s"][1] - t["window"][0], t["window"][1]]
        inlays = [quatrefoil.window(a, p["quatrefoil"])]
        hollow = quatrefoil.moulding(line, a, p["quatrefoil"])
        if "arch" in t:
            s, h = t["arch"]["s"], t["arch"]["z"]
            shape = arched(w["s"][1] - s[1], w["s"][1] - s[0], *h, sashes.ROUND)
            inlays.append(([Piece(shape, t["arch"]["deep"], "spout", "wall")], shape))
        holes = [inlay.hole(shape, 0.05) for _, shape in inlays]
        made = relief.skin(line, (0.0, long), z, holes, (True, True))
        for cut, (pieces, shape) in zip(holes, inlays, strict=True):
            made = inlay.fill(line, made, cut, pieces, shape)
        skins[2] = made
    body = blocks.shell(outline, *z, skins)
    faces = [("roofing" if key == "dark" else key, rings) for key, rings in body.items()]
    return [*faces, ("wall", hollow)]


def _tower(t, p, r):
    walls = _walls(t, p)
    e, w, z = t["eave"], t["walls"], t["eave"]["z"]
    eave, shaft = ring(e["s"], e["u"]), ring(w["s"], w["u"])
    s, u, top = t["apex"]
    corners = [(*q, z) for q in eave]
    tops = [[corners[k], corners[(k + 1) % 4], (s, u, top)] for k in range(4)]
    sides, under = lowroof.body(tops, z - p["board"])
    run = (u - e["u"][0], e["s"][1] - s, e["u"][1] - u, s - e["s"][0])
    ends, caps, c = [], [], r["cap"]
    for k in range(4):
        line, long = blocks.side(eave, k)
        ends += tile_ends(line, 0.0, long, z, (top - z) / run[k], r["tile"])
        caps += lowroof.ridge([corners[k], t["apex"]], c["length"], c["radius"], c["high"], parts=4)
    knob = [(0.13, top - 0.06), (0.13, top + 0.08), (0.08, top + 0.16), (0.03, top + 0.24)]
    skin, lids = blocks.turned((s, u), knob, 10)
    trim = blocks.loop(shaft, [(o, z + h) for o, h in p["cavetto"]])
    if "ledge" in t:
        h = t["ledge"]
        ledge = [(-0.03, h - 0.4), (0.06, h - 0.4), (0.06, h), (0.0, h + 0.07), (-0.03, h + 0.07)]
        trim += blocks.loop(shaft, ledge)
    near = w["s"][0] - 0.055
    pipe = [(e["s"][0] + 0.008, t["spout"], z - 0.07), (e["s"][0] + 0.008, t["spout"], z - 0.24)]
    pipe += [(near, t["spout"], z - 0.66), (near, t["spout"], t.get("spout_foot", w["foot"]))]
    spouts = lowroof.square_pipe(pipe, 0.08, (0.0, 1.0))
    rods = [("iron", 0.012, (s, u, top + 0.2), (s, u, top + p["rod"]))]
    return [
        *walls, ("wall", trim),
        ("tile", tops), ("shade", sides), ("soffit", under),
        *clay(ends), *clay(caps, "tile"), ("round tile", skin), ("tile", lids),
        ("gutter", blocks.loop(eave, [(o, z + h) for o, h in r["small_gutter"]])),
        ("spout", spouts),
    ], rods  # fmt: skip


def parts(p, r=ROOFS):
    out = []
    for name, label in (("stair", "_UNVERIFIED"), ("middle", ""), ("north", "")):
        pieces, rods = _tower(p[name], p, r)
        out.append((f"_{name}{label}", pieces, rods))
    return out
