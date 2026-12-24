"""The entrance tower: stucco walls with notched corners, the big arch with its fan window over two
pairs of doors, the letters, the cornice, the clerestory under a tan beam, the hipped roof with its
spire, and the lanterns. Pure; the frame's middle is the tower's, u runs into the building."""

import math

from facade import blocks, cuteave, doorleaf, relief, serifs
from facade.lines import Line
from facade.masonry import block
from facade.outline import Outline
from facade.patchwork import Piece, arched, around, box

from . import arches, cover


def parts(plan):
    return [
        ("_walls", _walls(plan), []),
        ("_doors", _doors(plan), []),
        ("_letters", [("letter", _letters(plan))], []),
        ("_clerestory", _clerestory(plan), []),
        ("_roof", _roof(plan), []),
        ("_spire", _spire(plan), []),
        ("_lanterns", _lanterns(plan), []),
    ]


def front(plan):
    """The line of the front wall, with a = s."""
    return Line((0.0, -plan["body"]["half"]), 0)


def _square(h):
    return [(-h, -h), (h, -h), (h, h), (-h, h)]


def _walls(plan):
    b = plan["body"]
    p, q, n = b["half"], b["field"], b["strip"]
    ring = [(-q, -p), (q, -p), (q, -n), (p, -n), (p, n), (q, n)]
    ring += [(-x, -y) for x, y in ring]
    body = Outline(ring, b["z"], {"front": 0})
    f = plan["front"]
    body.panel("front", f["a"], f["z"], _front(f, q))
    c, i = plan["cornice"], plan["impost"]
    trim = blocks.box((-c["half"], c["half"]), (-c["half"], c["half"]), c["z"])
    base = []
    for sign in (-1, 1):
        base += _corner(plan["base"], p, sign, plan["base"]["z"])
        trim += _corner(i, p, sign, (i["z"][0] + i["lip"], i["z"][1]))
        under = {**i, "half": i["half"] - 0.04, "out": i["out"] - 0.04, "inner": i["inner"] + 0.04}
        trim += _corner(under, p, sign, (i["z"][0], i["z"][0] + i["lip"]))
    return cover.merged(body.faces("wall", "wall", 0), {"trim": trim, "base": base})


def _corner(n, p, sign, z):
    """A block round a front corner: from `inner` along the front and back along the side to the
    glass. It lies `out` before the front and reaches to `half` on the side."""
    h, i, y = n["half"], n["inner"], -p - n["out"]
    ring = [(i, y), (h, y), (h, 0.0), (p - 0.2, 0.0), (p - 0.2, -p + 0.2), (i, -p + 0.2)]
    if sign < 0:
        ring = [(-s, u) for s, u in reversed(ring)]
    made = blocks.shell(ring, *z)
    return [*made["wall"], *made["dark"]]


def _front(f, start):
    """The pieces of the front's panel; `start` is where the wall begins, left of the middle."""
    c, r = (start, f["spring"]), f["half"]
    (a0, a1), (z0, z1) = f["a"], f["z"]
    wide = f["trim"][0][0]
    trim = arches.trims(c, f, r)
    hole = arched(start - r, start + r, f["sill"], c[1] + r, arches.PARTS)
    hoop = arched(start - wide, start + wide, f["foot"], c[1] + wide, arches.PARTS)
    side = [(start + r, f["foot"]), (start + wide, f["foot"])]
    wall = [(start + a0, z0), (start + a1, z0), (start + a1, z1), (start, z1), (start + a0, z1)]
    k = 2 + arches.PARTS // 2  # the crown among the hoop's points
    right = [(start + r, f["sill"]), (start + r, z0), wall[1], wall[2], wall[3]]
    right += [*hoop[2 : k + 1][::-1], side[1], side[0]]
    mirror = [(2 * start - a, z) for a, z in reversed(right)]
    threshold = box(start - r, start + r, z0, f["sill"])
    panes, void = _panes(f, start)
    panel = [box(start + x, start + y, *f["panel"]) for x, y in _columns(f)]
    pieces = [Piece(right, 0.0, "wall"), Piece(mirror, 0.0, "wall"), *trim]
    pieces.append(Piece(threshold, 0.0, "trim"))
    d, over = f["back"], f["deep"]
    pieces += [Piece(p, d, "frame") for p in around(hole, [*panes, *panel, void])]
    pieces += [Piece(p, d + 0.012, "frame") for p in panel]
    pieces += [Piece(p, d + over, "glass", "frame") for p in panes]
    return [*pieces, Piece(void, d + 0.14, "soffit", "frame")]


def _columns(f):
    """The spans between the mullions, from the arch's middle."""
    half, inner = f["bar"] / 2, f["half"] - f["rim"]
    stops = [-inner - half, *(-v for v in f["ups"][::-1]), 0.0, *f["ups"], inner + half]
    return [(a + half, b - half) for a, b in zip(stops, stops[1:], strict=False)]


def _panes(f, start):
    """The panes of the arch, and the opening for the doors under them."""
    half, inner = f["bar"] / 2, f["half"] - f["rim"]
    stops = [f["head"] + half, *(v for z in f["rails"] for v in (z - half, z + half))]
    stops.append(f["panel"][0] - half)
    rows = list(zip(stops[::2], stops[1::2], strict=True))
    out = [box(start + a, start + b, *z) for a, b in _columns(f) for z in rows]
    centre, hub = (start, f["spring"] + half), f["hub"]
    level = f["spring"] + half
    for k in range(4):
        t = 45 * k, 45 * (k + 1)
        for ring in (
            arches.sector(centre, 0, hub - half, *t, half),
            arches.sector(centre, hub + half, inner, *t, half),
        ):
            out.append([(a, max(z, level)) for a, z in ring])
    return out, box(start - inner, start + inner, f["sill"] + 0.02, f["head"] - half)


def _doors(plan):
    """Two pairs of leaves in the opening, hung at the jambs and at the post between the pairs on
    bright hinges that run from the sill to the head."""
    f, d, line = plan["front"], plan["doors"], front(plan)
    inner, post, gap = f["half"] - f["rim"], d["post"], 0.006
    wide = (inner - post - 3 * gap) / 2
    out = {"frame": block(line, (-post, post), (0.085, d["void"] + 0.01), d["z"])}
    for sign in (-1, 1):
        for hinge, way in ((post + gap, 1), (inner - gap, -1)):
            made = doorleaf.leaf(
                wide, d["z"][0] + 0.01, d["z"][1] - 0.01, d["back"] + 0.03, d["leaf"]
            )
            made["glass"] = _pane(made["glass"][0])
            bars = 12  # the two bars come first, six faces each; these doors have levers
            made["steel"] = made["steel"][:bars] + _lever(d["lever"], d["z"][0], d["back"])
            for key, faces in made.items():
                turn = sign * way
                rings = [
                    [(*line.at(sign * hinge + turn * a, b), z) for a, b, z in ring]
                    for ring in faces
                ]
                name = "leaf" if key == "frame" else key
                out.setdefault(name, []).extend(rings if turn > 0 else [r[::-1] for r in rings])
            h, s = d["hinge"], sign * (hinge - way * gap / 2)
            out["steel"] += block(
                line,
                (s - h / 2, s + h / 2),
                (0.06, d["back"] + 0.02),
                (d["z"][0] + 0.002, d["z"][1] - 0.025),
            )
    return list(out.items())


def _lever(n, foot, back):
    """A flat plate beside the free edge and the lever that runs from it toward the hinge, before
    a leaf whose face lies at `back`."""
    a, (z0, z1), z, r = n["at"], n["plate"], foot + n["z"], n["rod"]
    face, out = back + 0.0075, back - n["out"]
    faces = blocks.box(
        (a - n["wide"] / 2, a + n["wide"] / 2), (face - 0.016, face + 0.01), (foot + z0, foot + z1)
    )
    faces += blocks.box((a - r, a + r), (out, face), (z - r, z + r))
    return faces + blocks.box((a - n["long"], a + r), (out - 2 * r, out + 0.002), (z - r, z + r))


def _pane(ring, over=0.01, thick=0.006):
    """The leaf's pane as a closed body whose edges lie in the stiles and the rails."""
    (a0, a1), (b, _), (z0, z1) = ((min(v), max(v)) for v in zip(*ring, strict=True))
    return blocks.box((a0 - over, a1 + over), (b - thick, b + thick), (z0 - over, z1 + over))


def _letters(plan):
    n = plan["letters"]
    return serifs.word(front(plan), n["text"], n["at"], n["z"], n["off"])


def _clerestory(plan):
    n, b = plan["clerestory"], plan["beam"]
    ring, h = _square(n["half"]), n["bar"] / 2
    skins = {}
    for k in range(4):
        line, long = blocks.side(ring, k)
        patches = []
        for a, c in n["lights"]:
            a, c, (z0, z1), e = a + long / 2, c + long / 2, n["open"], n["rim"]
            patches.append(relief.Patch(a, c, z0, z1, n["back"], "frame"))
            m = (a + c) / 2
            for x in ((a + e, m - h), (m + h, c - e)):
                for z in ((z0 + e, n["bar_at"] - h), (n["bar_at"] + h, z1 - e)):
                    patches.append(relief.Patch(*x, *z, n["back"] + n["deep"], "glass"))
        skins[k] = relief.skin(line, (0.0, long), n["z"], patches, face="frame")
    made = blocks.shell(ring, *n["z"], skins)
    beam = blocks.box((-b["half"], b["half"]), (-b["half"], b["half"]), b["z"])
    plain = [*made.pop("wall", []), *made.pop("dark", [])]
    return cover.merged({"frame": plain}, made, {"beam": beam})


def _roof(plan):
    r = plan["roof"]
    fall, top = r["eave"]["fall"], (0.0, 0.0, r["apex"])
    z = r["apex"] - fall * r["half"]
    ring = _square(r["half"])
    at = [(*p, z) for p in ring]
    sides = list(zip(at, [*at[1:], at[0]], strict=True))
    return cover.merged(
        cover.laid([[p, q, top] for p, q in sides], r["thick"]),
        cuteave.round_all(ring, z, r["eave"]),
        cover.eave_tiles([(p, q, (True, True)) for p, q in sides], fall, r["tiles"]),
        cover.caps([(p, top) for p in at], r["tiles"]),
    )


def _ball(z, r, rows=6, sides=14):
    turn = [math.radians(-80 + 160 * i / rows) for i in range(rows + 1)]
    return blocks.turned((0.0, 0.0), [(r * math.cos(t), z + r * math.sin(t)) for t in turn], sides)


def _spire(plan):
    """The square shaft between its two balls."""
    n, skin, ends = plan["spire"], [], []
    for z, r in (n["ball"], n["top"]):
        made, shut = _ball(z, r)
        skin, ends = skin + made, ends + shut
    rows = [[(*p, z) for p in _square(h)] for z, h in zip(n["z"], n["half"], strict=True)]
    shaft = [
        [a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]]
        for a, b in zip(rows, rows[1:], strict=False)
        for i in range(4)
    ]
    return [("round frame", skin), ("frame", [*ends, *shaft, rows[0][::-1], rows[-1]])]


def _lanterns(plan):
    """Six-sided lanterns with frosted panes, each on a plate at the wall, and the alarm box."""
    n, line, out = plan["lanterns"], front(plan), {"lamp": [], "lens": []}
    z = n["z"]
    for a in n["at"]:
        at = line.at(a, -n["out"])
        foot = [(0.02, z), (0.05, z + 0.03), (0.115, z + 0.13), (0.13, z + 0.17), (0.11, z + 0.2)]
        hood = [(0.18, z + 0.44), (0.19, z + 0.47), (0.12, z + 0.52), (0.1, z + 0.57)]
        hood += [(0.05, z + 0.61), (0.035, z + 0.63), (0.055, z + 0.635), (0.01, z + 0.69)]
        panes = [(0.1, z + 0.19), (0.155, z + 0.45)]
        for key, rows in (("lamp", foot), ("lens", panes), ("lamp", hood)):
            skin, ends = blocks.turned(at, rows, 6)
            out[key] += [*skin, *ends]
        for k in range(6):  # the bars at the edges of the panes
            t = 2 * math.pi * k / 6
            low, high = ((at[0] + r * math.cos(t), at[1] + r * math.sin(t)) for r in (0.105, 0.16))
            out["lamp"] += _rod((*low, z + 0.18), (*high, z + 0.46), 0.011)
        out["lamp"] += block(line, (a - 0.06, a + 0.06), (-0.02, 0.02), (z + 0.02, z + 0.36))
        out["lamp"] += block(line, (a - 0.018, a + 0.018), (-n["out"], 0.0), (z + 0.09, z + 0.13))
    e, w = plan["alarm"], plan["base"]
    d = -w["out"]
    wide = e["at"] - e["wide"] / 2, e["at"] + e["wide"] / 2
    out["lamp"] += block(line, wide, (d - e["out"], d + 0.02), e["z"])
    return list(out.items())


def _rod(p, q, h):
    """A square bar between two points."""
    low = [(p[0] + x, p[1] + y, p[2]) for x, y in _square(h)]
    high = [(q[0] + x, q[1] + y, q[2]) for x, y in _square(h)]
    sides = [[low[i], low[(i + 1) % 4], high[(i + 1) % 4], high[i]] for i in range(4)]
    return [*sides, low[::-1], high]
