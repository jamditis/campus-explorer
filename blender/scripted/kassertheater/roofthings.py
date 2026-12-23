"""What stands on the theatre's flat roofs: the air unit, round vents, small boxes, the ladders from
one roof to the next, and the pipes from the hall's gutter. Pure: a part is a list of (material
key, faces); a face is a ring of (s, u, z) that looks out.
"""

import math

from facade import blocks, lowroof

RAIL = [(-0.05, -0.016), (0.05, -0.016), (0.05, 0.016), (-0.05, 0.016)]  # a ladder's rail in plan


def air_unit(p):
    """The unit beside the tower: a case on a dark frame, with fine slats on its front and two
    ribs across its lid."""
    (s0, s1), (u0, u1), (z0, z1), n = p["s"], p["u"], p["z"], p["slats"]
    case = blocks.box((s0, s1), (u0, u1), (z0, z1))
    for k in range(n):
        z = z0 + (k + 0.7) / (n + 0.6) * (z1 - z0)
        case += blocks.box((s0 + 0.08, s1 - 0.08), (u0 - 0.012, u0 + 0.02), (z - 0.018, z + 0.018))
    for s in p["ribs"]:
        case += blocks.box((s - 0.035, s + 0.035), (u0 + 0.03, u1 + 0.02), (z1 - 0.02, z1 + 0.05))
    frame = blocks.box((s0 + 0.2, s1 - 0.2), (u0 + 0.2, u1 - 0.15), (p["roof"] - 0.03, z0 + 0.05))
    return [("panel", case), ("bronze", frame)]


def vents(p):
    """Round vents, each on a dark curb: a square plate, a cone, a wide collar and the cap; and thin
    dark pipes."""
    skin, flat, feet = [], [], []
    for s, u, r, top, base, plate in (
        (*at, v["roof"], v["plate"]) for v in p["vents"] for at in v["at"]
    ):
        z, w = base + plate, 1.12 * r
        feet += blocks.box((s - w, s + w), (u - w, u + w), (base - 0.03, z - 0.02))
        w += 0.05
        flat += blocks.box((s - w, s + w), (u - w, u + w), (z - 0.03, z + 0.01))
        shape = [(0.98 * r, z), (0.98 * r, z + 0.1), (1.3 * r, z + 0.2), (1.3 * r, z + 0.27)]
        shape += [(0.96 * r, z + 0.33), (r, top - 0.05), (0.9 * r, top)]
        sides, ends = blocks.turned((s, u), shape, 20)
        skin, flat = skin + sides, flat + ends
    pipe, mouth = [], []
    for at, r, z in p["pipes"]:
        sides, ends = blocks.turned(at, [(r, v) for v in z], 10)
        pipe, mouth = pipe + sides, mouth + ends
    pipes = [("round bronze", pipe), ("bronze", mouth)]
    return [("round panel", skin), ("panel", flat), ("bronze", feet), *pipes]


def boxes(p):
    """Small boxes on the west roof: one under a dark hood, a hatch with a grey lid on its curb,
    a white step at the back ladder."""
    out = []
    for b in p["small_boxes"]:
        lid = "hood" if "hood" in b else "hatch"
        thick, e, (z0, top) = b.get(lid, 0), 0.04, b["z"]
        body = blocks.box(b["s"], b["u"], (z0, top - thick + (0.01 if thick else 0)))
        out.append(("bronze" if lid in b and lid == "hatch" else "panel", body))
        if thick:
            s, u = ((v[0] - e, v[1] + e) for v in (b["s"], b["u"]))
            cover = blocks.box(s, u, (top - thick, top))
            out.append(("zinc" if lid == "hatch" else "bronze", cover))
    return out


def ladders(p):
    """Upright ladders: two flat rails with rungs, each rail with a hoop at its top that reaches
    over the edge and comes back to it."""
    out = []
    for f in p["ladders"]:
        (z0, z1), rails, (x, y) = f["z"], f["rails"], f["over"]
        far = math.hypot(x, y)
        i, j = x / far, y / far
        for s, u in rails:
            ring = [(s + a * i - b * j, u + a * j + b * i) for a, b in RAIL]
            rail = [(*q, z) for z in (z0, z1) for q in ring]
            low, high = rail[:4], rail[4:]
            sides = [[low[k - 1], low[k], high[k], high[k - 1]] for k in range(4)]
            out.append(("silver", [low[::-1], high, *sides]))
            way = [(s, u, z1 - 0.03), (s + x, u + y, z1 - 0.03)]
            way += [(s + x, u + y, f["joint"]), (s, u, f["joint"])]
            skin, ends = lowroof.pipe(lowroof.rounded(way, 0.12), 0.019, 8)
            out += [("round silver", skin), ("silver", ends)]
        z = z0 + 0.3
        while z < f["joint"]:
            skin, ends = lowroof.pipe([(s, u, z) for s, u in rails], 0.013, 6)
            out += [("round silver", skin), ("silver", ends)]
            z += 0.3
    return out


def downpipes(p, h):
    """The pipes from the hall's north gutter back to the wall and down it."""
    gutter, face = h["north_eave"]["gutter"], h["walls"]["u"][1]
    u, z, out = h["roof"]["eaves"][1] + gutter["out"] - 0.09, gutter["z"][0], []
    for s in p["downpipes"]:
        way = [
            (s, u, z + 0.03),
            (s, u, z - 0.12),
            (s, face + 0.09, z - 0.5),
            (s, face + 0.09, 131.4),
        ]
        skin, ends = lowroof.pipe(lowroof.rounded(way, 0.07), 0.05, 10)
        out += [("round gutter", skin), ("gutter", ends)]
    at, r, (low, high) = p["spout"]  # a short pipe from the south gutter
    skin, ends = blocks.turned(at, [(r, low), (r, high)], 10)
    return [*out, ("round panel", skin), ("shade", ends)]
