"""The glazed bridge from Schmitt Hall to the Center for Computing and Information Science: a white
tube on square piers with stone bases, five windows of four lights on each side, a dark red coping
round its white roof. Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring
of (s, u, z) that looks out."""

from facade import blocks, patchwork
from facade.patchwork import Piece, box

from . import bays, walls


def side(plan, places):
    """The pieces of a long side; `places` are the windows' ends on the wall."""
    w, (z0, z1) = plan["windows"], plan["z"]
    (h0, h1), long = w["z"], plan["s"][1] - plan["s"][0]
    out = [Piece(box(0, long, z0, h0), 0.0, "wall"), Piece(box(0, long, h1, z1), 0.0, "wall")]
    edges = [0, *(v for p in sorted(places) for v in p), long]
    out += [Piece(box(a, b, h0, h1), 0.0, "wall")
            for a, b in zip(edges[::2], edges[1::2], strict=True)]  # fmt: skip
    for a, b in places:
        half = (b - a) / 2
        posts, rails = [[0, w["g"]["bar"]]], [[w["rail"], w["g"]["bar"]]]
        pieces = bays.window((-half, half), w["z"], posts, rails, w["g"])
        out += bays.moved(pieces, (a + b) / 2)
    return out


def piers(plan):
    """The piers with their bases: (on the two sides, in the middle of the passage)."""
    p, (u0, u1) = plan["piers"], plan["u"]
    e, d, m, z = p["proud"], p["deep"], p["middle"], p["z"]
    outer = [((u0 - e, u0 + d), z), ((u1 - d, u1 + e), z)]
    middle = [((m - d / 2, m + d / 2), (z[0], plan["z"][0] + 0.05))]
    out = []
    for rows in (outer, middle):
        made = {"wall": [], "link_stone": [], "cap": []}
        for s, (u, tall) in ((s, row) for s in p["s"] for row in rows):
            ring = [(s[0], u[0]), (s[1], u[0]), (s[1], u[1]), (s[0], u[1])]
            one, two = stones(ring, plan["base"])
            faces = blocks.box(s, u, tall), one, two
            for key, more in zip(made, faces, strict=True):
                made[key] += more
        out.append(made)
    return out


def stones(ring, b):
    (z0, z1, z2), o, w = b["z"], b["out"], b["over"]
    block = [(-0.03, z0), (o, z0), (o, z1), (-0.03, z1)]
    top = [(-0.03, z1), (w, z1), (w, z2 - 0.05), (w - 0.03, z2), (-0.03, z2 + 0.01)]
    return blocks.loop(ring, block), blocks.loop(ring, top)


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    (s0, s1), (u0, u1), w = plan["s"], plan["u"], plan["windows"]["s"]
    ring = [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]
    skins = {}
    for k, places in ((0, [(a - s0, b - s0) for a, b in w]), (2, [(s1 - b, s1 - a) for a, b in w])):
        skins[k] = patchwork.skin(blocks.side(ring, k)[0], side(plan, places))
    body = blocks.shell(ring, *plan["z"], walls.stitched(skins, ring))
    body["white_roof"] = body.pop("dark")
    outer, middle = piers(plan)
    body["wall"] += outer.pop("wall")
    c = plan["coping"]
    (z0, z1, z2), (o0, o1), rim = c["z"], c["out"], c["rim"]
    profile = [(-rim, z0), (o0, z0), (o0, z1), (o1, z1 + 0.02), (o1, z2 - 0.02), (o1 - 0.02, z2),
               (-rim, z2)]  # fmt: skip
    red = [f for path in ([ring[0], ring[1]], [ring[2], ring[3]])
           for f in blocks.strip(path, profile)]  # fmt: skip
    roof = blocks.box((s0, s1), (u0 + 0.1, u1 - 0.1), (z0 + 0.02, c["roof"]))
    v, lamp = plan["lamps"], []
    for s in v["s"]:
        for u in v["u"]:
            a, b = (x / 2 for x in v["size"])
            z = plan["z"][0]
            lamp += blocks.box((s - a, s + a), (u - b, u + b), (z - v["proud"], z + 0.03))
    body["white_roof"] += roof
    return [
        ("", [*body.items(), ("red", red)], []),
        ("_bases", list(outer.items()), []),
        ("_passage_UNVERIFIED", [*middle.items(), ("lamp_glass", lamp)], []),
    ]
