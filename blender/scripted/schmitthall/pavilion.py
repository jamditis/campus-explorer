"""The entrance pavilion of Schmitt Hall: its walls with the tall round-headed glazing, the doors,
the name and the lamps beside it. Its roof is in roof.py. Pure: a part is (label, [(material key,
faces), ...], rods); a face is a ring of (s, u, z) that looks out."""

from facade import blocks, masonry, patchwork
from facade.lines import Line
from facade.patchwork import Piece, arc, box

from . import bays, letters, walls

PARTS = 32  # of a half circle; even, so that a point lies on its top


def face(plan, f, long):
    """The pieces of one wall face."""
    (z0, z1), m, r, zs = plan["z"], f["at"], f["radius"], f["spring"]
    wide, deep = f["surround"]
    out, low, half = [], z0 + 0.1, plan["joint"] / 2
    big, j0, j1 = r + wide, plan["level"] - half, plan["level"] + half
    foot = low if f["door"] else f["foot"]
    one, two = (arc((m, zs), q, 0, 180, PARTS) for q in (big, r))
    n = PARTS // 2
    out.append(Piece(box(0, long, z0, low), 0.0, "wall"))
    out.append(Piece([(m, j0), (0, j0), (0, foot), (m - big, foot), *one[n:][::-1]], 0.0, "wall"))
    out.append(Piece([(long, foot), (long, j0), (m, j0), *one[: n + 1][::-1], (m + big, foot)],
                     0.0, "wall"))  # fmt: skip
    if not f["door"]:
        out.append(Piece(box(0, long, low, foot), 0.0, "wall"))
    out.append(Piece([(m - big, foot), (m - r, foot), *two[n:][::-1], *one[n:]], deep, "wall"))
    out.append(Piece([(m + r, foot), (m + big, foot), *one[: n + 1], *two[: n + 1][::-1]],
                     deep, "wall"))  # fmt: skip
    g = plan["glazing"]
    out += bays.fan((m, zs), r, f["foot"], f["posts"], f["rails"], f["ring"], g, PARTS)
    if f["door"]:
        out += bays.moved(doors(plan, f, low), m)
    out += [
        Piece(box(a, b, j0, j1), d, "wall")
        for a, b, d in (
            (0, 0.03, 0.0),
            (0.03, long - 0.03, plan["groove"]),
            (long - 0.03, long, 0.0),
        )
    ]
    w, h = plan["windows"], f["upper"]["half"]
    (h0, h1) = w["z"]
    out += [Piece(box(0, long, j1, h0), 0.0, "wall"), Piece(box(0, long, h1, z1), 0.0, "wall")]
    out += [Piece(box(0, m - h, h0, h1), 0.0, "wall"), Piece(box(m + h, long, h0, h1), 0.0, "wall")]
    return out + bays.moved(
        bays.window((-h, h), w["z"], f["upper"]["posts"], w["rails"], w["g"]), m
    )


def doors(plan, f, low):
    """What fills the opening under the glazing: the sill, two pairs of glazed leaves and the
    frame round them."""
    d, back, r = plan["door"], plan["glazing"]["back"], f["radius"]
    z0, z1, gap = d["sill"], d["head"], d["gap"] / 2
    out = [Piece(box(-r, r, low, z0), 0.0, "cap"), Piece(box(-r, r, z1, f["foot"]), back, "frame")]
    edges = [-r, *(v for leaf in d["leaves"] for v in leaf), r]
    for a, b in zip(edges[::2], edges[1::2], strict=True):
        if b - a > 0.01:
            out.append(Piece(box(a, b, z0, z1), back, "frame"))
    for a, b in d["leaves"]:
        for x, y in ((a, a + gap), (b - gap, b)):
            out.append(Piece(box(x, y, z0, z1), back + 0.08, "black"))
        a, b, s = a + gap, b - gap, d["stile"]
        out += [Piece(box(x, y, z0, z1), d["back"], "frame") for x, y in ((a, a + s), (b - s, b))]
        levels = [z0, *(v for h in d["lights"] for v in h), z1]
        for h, k in zip(levels[::2], levels[1::2], strict=True):
            out.append(Piece(box(a + s, b - s, h, k), d["back"], "frame"))
        for h, k in d["lights"]:
            out.append(Piece(box(a + s, b - s, h, k), d["back"] + d["deep"], "glass", "frame"))
    return out


def pulls(plan, line, m):
    """An upright bar on each leaf, on the side where the pair meets."""
    d, rods = plan["door"], []
    for k, (a, b) in enumerate(d["leaves"]):
        x = (b - 0.07) if k % 2 == 0 else (a + 0.07)
        z0, z1 = d["pull"]
        out = d["back"] - 0.05
        rods.append(("pull", 0.012, (*line.at(m + x, out), z0), (*line.at(m + x, out), z1)))
        for z in (z0 + 0.04, z1 - 0.04):
            foot, head = line.at(m + x, d["back"] + 0.005), line.at(m + x, out)
            rods.append(("pull", 0.009, (*foot, z), (*head, z)))
    return rods


def sconces(plan, line, s0):
    c, out = plan["sconces"], {"round lamp_glass": [], "lamp_glass": [], "round red": [], "red": []}
    for s in c["at"]:
        at = line.at(s - s0, -c["off"])
        for key, r, spans in (("lamp_glass", c["radius"], c["tubes"]),
                              ("red", c["radius"] + 0.006, c["ends"])):  # fmt: skip
            for z in spans:
                skin, ends = blocks.turned(at, [(r, z[0]), (r, z[1])], 14)
                out["round " + key] += skin
                out[key] += ends
        half, z0, z1 = c["plate"]
        out["red"] += masonry.block(line, (s - s0 - half, s - s0 + half), (-0.03, 0.01), (z0, z1))
    return out


def base(plan):
    """The high base round the front's corners and beside the main wall, and the low one between
    them, under the glazing of the two sides."""
    (s0, u0), (s1, _) = plan["ring"][:2]
    f, g = plan["faces"][:2]
    edge = f["radius"] + f["surround"][0] + walls.SHY
    jamb = u0 + g["at"] - g["radius"] - g["surround"][0] - walls.SHY
    far = 2 * (u0 + g["at"]) - jamb
    m, stone, cap = s0 + f["at"], [], []
    runs = [([(s0, jamb), (s0, u0), (m - edge, u0)], plan["base"]),
            ([(m + edge, u0), (s1, u0), (s1, jamb)], plan["base"]),
            ([(s0, 2.3), (s0, far)], plan["base"]),
            ([(s1, far), (s1, 2.3)], plan["base"]),
            ([(s0, far + 0.05), (s0, jamb - 0.05)], plan["low_base"]),
            ([(s1, jamb - 0.05), (s1, far + 0.05)], plan["low_base"])]  # fmt: skip
    for path, b in runs:
        one, two = walls.stones(path, b)
        stone, cap = stone + one, cap + two
    return stone, cap


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    ring = [tuple(p) for p in plan["ring"]]
    skins = {}
    for f in plan["faces"]:
        line, long = blocks.side(ring, f["side"])
        skins[f["side"]] = patchwork.skin(line, face(plan, f, long))
    skins = walls.stitched(skins, ring)
    body = blocks.shell(ring, *plan["z"], skins)
    body["wall"] += body.pop("dark")
    front = Line(ring[0], 0)
    stone, cap = base(plan)
    v = plan["sill"]
    for f in plan["faces"]:
        if not f["door"]:
            line, _ = blocks.side(ring, f["side"])
            h = f["radius"] + v["over"]
            cap += masonry.block(line, (f["at"] - h, f["at"] + h), v["d"], v["z"])
    t = plan["letters"]
    name = []
    for text, a, b in t["words"]:
        name += letters.word(
            front, (a - ring[0][0], b - ring[0][0]), t["z"], t["off"], text, t["gap"]
        )
    return [
        ("", list(body.items()), pulls(plan, front, plan["faces"][0]["at"])),
        ("_base", [("stone", stone), ("cap", cap)], []),
        ("_letters", [("black", name)], []),
        ("_sconces", list(sconces(plan, front, ring[0][0]).items()), []),
    ]
