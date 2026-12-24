"""The entrance of the Ice Arena: the white gable box with its deep arch and the fan window on two
round columns, the red roof behind it, the sign, and in the shade under it the wall with the second
fan window and the two pairs of red doors.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out.
"""

import math

from facade import blocks, fanlight, lowroof, moulding, relief
from facade.carved import shell
from facade.drawn import drawn
from facade.lines import Line
from facade.mass import upright
from facade.patchwork import Piece, arc, skin

from .wings import column

LOW = 0.02  # m: how far a solid reaches into its neighbour


def gable(plan):
    """The outline of the gable's white wall from its right foot over the ridge to its left one."""
    g = plan["gable"]
    m, w, flat = g["middle"], g["half"], g["shoulder"]
    right = [(m + w, g["foot"]), (m + w, g["eave"]), (m + w - flat, g["eave"])]
    return [*right, (m, g["ridge"]), *((2 * m - s, z) for s, z in reversed(right))]


def _between(p, q, off):
    """The place `off` metres from p toward q."""
    k = off / math.dist(p, q)
    return p[0] + k * (q[0] - p[0]), p[1] + k * (q[1] - p[1])


def front(plan):
    """The gable wall as one closed body: its face with the arch, the wall set back in the arch
    down to the sign, two slanting joints through both, the window's bars and its panes."""
    g, a, w, j = plan["gable"], plan["arch"], plan["window"], plan["joint"]
    m, z, half, low, t = g["middle"], g["foot"], a["radius"], a["foot"], j["wide"] / 2
    arch = arc((m, a["centre"]), half, 0, 180, 36)
    arch[0], arch[-1] = (m + half, z), (m - half, z)
    at = (m, w["foot"])
    hole = fanlight.hole(at, w["radius"])
    n, k = len(arch) // 4, len(hole) // 4  # where 45 degrees are
    right = gable(plan)[:3]

    def ray(side):
        """The joint's ends on the slope, on the arch and round the window, low side first."""
        fall = (g["ridge"] - g["eave"]) / (g["half"] - g["shoulder"])
        x = (g["ridge"] - a["centre"]) / (1 + fall)
        slope = m + x, a["centre"] + x
        far = _between(slope, right[-1], t), _between(slope, (m, g["ridge"]), t)
        near = _between(arch[n], arch[n - 1], t), _between(arch[n], arch[n + 1], t)
        inner = _between(hole[k], hole[k - 1], t), hole[k], _between(hole[k], hole[k + 1], t)
        if side > 0:
            return far, near, inner
        return tuple(tuple((2 * m - s, h) for s, h in row) for row in (far, near, inner))

    (p0, p1), (a0, a1), (h0, h1, h2) = ray(1)
    (q0, q1), (b0, b1), (i0, i1, i2) = ray(-1)
    top, left = arch[n + 1 : -n - 1], [(2 * m - s, h) for s, h in reversed(right)]
    deep, cut, crown = a["deep"], j["deep"], hole[k + 1 : -k - 1]
    made = [
        Piece([*right, p0, a0, *reversed(arch[:n])], 0.0, "white"),
        Piece([p1, (m, g["ridge"]), q1, b1, *reversed(top), a1], 0.0, "white"),
        Piece([q0, *left, *reversed(arch[-n:]), b0], 0.0, "white"),
        Piece([p0, p1, a1, a0], cut, "joint"),
        Piece([q1, q0, b0, b1], cut, "joint"),
        Piece(
            [(m, low), (m + half, low), *arch[:n], a0, h0, *reversed(hole[:k]), at], deep, "white"
        ),
        Piece([a1, *top, b1, i2, *reversed(crown), h2], deep, "white"),
        Piece(
            [b0, *arch[-n:], (m - half, low), (m, low), at, *reversed(hole[-k:]), i0], deep, "white"
        ),
        Piece([a0, a1, h2, h1, h0], deep + cut, "joint"),
        Piece([b1, b0, i0, i1, i2], deep + cut, "joint"),
    ]
    made += fanlight.pieces(at, w["radius"], w, a["deep"] + w["back"], "orange", "glass")
    return skin(Line((0.0, g["face"]), 0), made, plan["wall"], "white")


def under(plan, off):
    """The level just under the tiles, `off` to the side of the ridge."""
    r = plan["roof"]
    return r["ridge"] - r["thick"] - 0.012 - r["slope"] * abs(off)


def body(plan):
    """The box behind the gable wall, open underneath, with what fills it up to the roof."""
    g, p = plan["gable"], plan["porch"]
    m, u0, u1 = g["middle"], g["face"] + plan["wall"] - 0.004, p["wall"] + 0.004
    low, top, out, j = g["foot"], g["eave"] - 0.01, {"white": [], "joint": []}, plan["joint"]
    cuts = [(u - j["wide"] / 2, u + j["wide"] / 2) for u in j["side"]]
    for side in (1, -1):
        wide, slim = (sorted((m + side * p["void"], m + side * v)) for v in (g["half"], p["body"]))
        face = m + side * g["half"]
        rim, bed = (sorted((face, face - side * d)) for d in (j["deep"], j["deep"] + 0.01))
        made = shell([
            (wide, (u0, p["box_end"]), (low, top), "white"),
            (slim, (p["box_end"], u1), (low - 0.02, top), "white"),
            *((bed, run, (low, top), "joint") for run in cuts),
            *((rim, run, (low, top), None) for run in cuts),
        ])  # fmt: skip
        out["white"] += made["white"]
        out["joint"] += made["joint"]
        inner, outer, step = m + side * (p["void"] + 0.03), m + side * p["body"], top - 0.05
        ring = [(m, p["ceiling"]), (inner, p["ceiling"]), (inner, step), (outer, step)]
        ring += [(outer, under(plan, p["body"])), (m, under(plan, 0.0))]
        out["white"] += upright(
            Line((0.0, u0), 0), ring if side > 0 else ring[::-1], (0.0, u1 - u0)
        )
    return out


def rear(plan):
    """The building behind the porch up to the hall, with the second fan window in its front."""
    g, p, w = plan["gable"], plan["porch"], plan["window"]
    m, b, foot, at = g["middle"], p["body"], plan["foot"], (g["middle"], p["sill"])
    hole = fanlight.hole(at, w["radius"])
    k, side, ridge = len(hole) // 2, under(plan, b), (m, under(plan, 0.0))
    right = [(m, foot), (m + b, foot), (m + b, side), ridge, *reversed(hole[: k + 1]), at]
    left = [(m - b, foot), (m, foot), at, *reversed(hole[k:]), ridge, (m - b, side)]
    made = [Piece(ring, 0.0, "white") for ring in (right, left)]
    made += fanlight.pieces(at, w["radius"], w, w["back"], "orange", "glass")
    return skin(Line((0.0, p["wall"]), 0), made, LOW - p["wall"], "white")


def roof(plan):
    """The red tiled slopes from the gable to the hall, the red caps on the shoulders and along the
    gable, the fascia of the eaves and the flashing on the hall's wall."""
    g, p, r = plan["gable"], plan["porch"], plan["roof"]
    m, u0, u1 = g["middle"], g["face"] + 0.09, -0.028
    o, h, t = r["cap_out"], r["cap"], r["thick"]
    low = r["ridge"] - r["slope"] * r["half"]
    tiles, red, rows = [], [], []
    for side in (1, -1):
        foot = m + side * r["half"]
        ring = [(m, r["ridge"] - t), (foot, low - t), (foot, low), (m, r["ridge"])]
        tiles += upright(Line((0.0, u0), 0), ring if side > 0 else ring[::-1], (0.0, u1 - u0))
        line = Line((foot, 0.0), 90 if side > 0 else 270)
        ends = sorted(line.reach((foot, u))[0] for u in (u0 + 0.05, u1 - 0.05))
        z = low - 0.045 * r["slope"]
        rows += lowroof.ends(line, *ends, 0.045, z, r["slope"], r["tile"], tongues=True)
        s = sorted((m + side * (p["body"] - LOW), foot + side * 0.016))
        red += blocks.box(s, (p["box_end"] - LOW, -0.034), (low - t - 0.1, low - 0.04))
        s = sorted((foot - side * 0.02, m + side * (g["half"] + o)))
        up = (g["face"] + 0.126, p["box_end"] + 0.02)
        red += blocks.box(s, up, (g["eave"] - 0.008, g["eave"] + h - 0.006))
    path = [(s, z) for s, z in reversed(gable(plan)[1:6])]
    path[0], path[-1] = (path[0][0] - o, path[0][1]), (path[-1][0] + o, path[-1][1])
    profile = [(-o, -0.004), (0.13, -0.004), (0.13, h - 0.006), (-o, h - 0.006)]
    red += moulding.along(Line((0.0, g["face"]), 0), path, profile)
    ridge = [(m, u0 + 0.08, r["ridge"]), (m, u1, r["ridge"])]
    rows += lowroof.ridge(ridge, 0.42, 0.11, 0.05, slim=0.7, rise=0.0)
    tiles += [f for curve, more, end in rows for f in [*curve, *more, end]]
    f, hall, d = r["flash"], Line((0.0, -0.03), 0), -r["flash"]["out"]
    edge = [(m + s, r["ridge"] - r["slope"] * abs(s)) for s in (-f["half"], 0.0, f["half"])]
    red += moulding.along(hall, edge, [(d, -0.03), (LOW, -0.03), (LOW, f["high"]), (d, f["high"])])
    lip = [(-0.014, -0.004), (LOW, -0.004), (LOW, 0.03), (-0.014, 0.03)]
    lip = [(d + e, f["high"] + z) if e < 0 else (e, f["high"] + z) for e, z in lip]
    return {"tile": tiles, "coping": red, "trim": moulding.along(hall, edge, lip)}


def doors(plan):
    """The red frame between the block walls with two pairs of glazed doors and the lights beside
    them, its pulls and the bright strips beside the frames."""
    d, u = plan["doors"], plan["porch"]["wall"]
    (s0, s1), (z0, z1), out = d["s"], d["z"], d["out"]
    boxes = [((s0, s1), (u - out, u + LOW), (z0, z1), "maroon")]

    def cut(s, z, back):
        boxes.append((s, (u - out - 0.01, u - out + back), z, None))
        boxes.append((s, (u - out + back, u - out + back + 0.02), z, "glass"))

    for a in d["lights"]:
        for z in d["light_z"]:
            cut(a, z, 0.03)
    for pair in d["pairs"]:
        (a, b), mid, g = pair, sum(pair) / 2, d["gap"]
        for p, q in ((a, mid), (mid, b)):  # the leaf a little behind the frame, a gap round it
            boxes.append(((p, q), (u - out - 0.01, u - out + 0.012), (d["sill"], d["head"]), None))
            for z in d["leaf_z"]:
                cut((p + g + d["stile"], q - g - d["stile"]), z, 0.036)
        boxes.append(((mid - g, mid + g), (u - out, u - out + 0.024), (d["sill"], d["head"]), None))
    made = shell(boxes)
    pulls, y, (z0, z1) = [], u - out + 0.012, d["pull"]
    for pair in d["pairs"]:
        for side in (-1, 1):  # a bow on each leaf: its feet beside the gap, the grip farther out
            (foot, grip), v = (sum(pair) / 2 + side * k for k in (0.03, 0.105)), y - 0.055
            at = [(foot, y + 0.01, z0), (foot, v, z0), (grip, v, z0)]
            at += [(s, u, z0 + z1 - z) for s, u, z in reversed(at)]
            curve, ends = lowroof.pipe(lowroof.rounded(at, 0.025), 0.0125, 6)
            pulls += [*curve, *ends]
    for s in d["strips"]["s"]:
        across = (s - 0.014, s + 0.014), (u - out - 0.02, u - out + 0.005)
        pulls += blocks.box(*across, d["strips"]["z"])
    made["pull"] = pulls
    return made


def sign(plan):
    """The red box with its raised rim and the white letters on the face inside it."""
    v = plan["sign"]
    (s0, s1), (u0, u1), (z0, z1), rim, deep = v["s"], v["u"], v["z"], v["rim"], v["deep"]
    made = shell([
        ((s0, s1), (u0, u1), (z0, z1), "sign"),
        ((s0 + rim, s1 - rim), (u0 - 0.01, u0 + deep), (z0 + rim, z1 - rim), None),
    ])  # fmt: skip
    face = Line((0.0, u0 + deep), 0)
    made["letter"] = drawn(face, plan["letters"], (0.001, 0.015))
    return made


def parts(plan):
    made = [front(plan), body(plan), rear(plan), roof(plan), doors(plan), sign(plan)]
    made += [column(c) for c in plan["columns"]]
    small = {}
    for f in plan["fittings"]:
        small.setdefault(f["what"], []).extend(blocks.box(f["s"], f["u"], f["z"]))
    return [("", list(relief.merged(*made, small).items()), [])]
