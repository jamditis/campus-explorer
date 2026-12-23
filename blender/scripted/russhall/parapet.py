"""The gable over Russ Hall's portal: a white wall with a carved frieze and a cornice, on it a low
parapet with urns in square panels, and in its middle a niche with a shell under a round arch. Pure;
the numbers are in bay.json.
"""

import math

from facade import blocks, patchwork
from facade.lines import Line
from facade.masonry import block
from facade.patchwork import Piece, arc, arched, around, box

from . import carving

PARTS = 36  # pieces in the half circle: its second point lies on the shoulders


def _half(centre, r0, r1, first=0):
    """Half a ring, from `first` degrees over the level on both sides."""
    turn = first, 180 - first, PARTS - first // 5 * 2
    return [*arc(centre, r1, *turn), *arc(centre, r0, *turn)[::-1]]


def _mirror(ring):
    return [(-a, z) for a, z in reversed(ring)]


def _niche(a, line):
    """The field under the arch with its niche, the shell in it and the corbel under it."""
    n, r = a["niche"], a["arch"]["bands"][-1]
    z, foot = a["arch"]["top"] - a["arch"]["radius"], a["foot"]
    field = [(-r, foot), (r, foot), *arc((0, z), r, 0, 180, PARTS)]
    half, (z0, z1), crown = n["half"], n["z"], n["crown"]
    top = [(x, y) for x, y in arched(-half, half, z0, crown, 20) if y >= z1]
    low = box(-half, half, z0, z1)
    pieces = [Piece(q, 0.03, "wall") for q in around(field, [[*low[:2], *top[0:1], *top[1:]]])]
    pieces += [Piece(low, 0.07, "wall"), Piece(top, 0.13, "carving")]
    sheet = carving.on(line, -0.13)
    shell = carving.fan((0, z1 + 0.02), crown - z1 - 0.035, 8, 172, 9, 0.105, 0.06)
    shell.append(
        carving.ribbon([(-half + 0.01, z1 + 0.015), (half - 0.01, z1 + 0.015)], 0.05, 0.07)
    )
    made = carving.laid(shell, sheet)
    rim = arc((0, crown - half), half + 0.02, 0, 180, 16)
    made += carving.laid([carving.ribbon(rim, 0.05, 0.025)], carving.on(line, -0.03))
    (c0, c1), w = n["corbel"], n["corbel_half"]
    shape = [(0.03, c0), (0.1, c0 + 0.03), (0.13, c0 + 0.08, 0.02), (0.26, c0 + 0.16, 0.03),
             (0.3, c0 + 0.19), (w - 0.03, c1 - 0.055), (w - 0.03, c1 - 0.03), (w, c1 - 0.02),
             (w, c1)]  # fmt: skip
    skin, lids = carving.lathe(line.at(0, 0.03), shape, 24, 0.42)
    return pieces, [("round carving", made + skin), ("carving", lids)]


def _flower(x, z0, z1, wide, high=0.02):
    """A chain of buds and leaves that fills a tall narrow panel."""
    n, out = max(1, round((z1 - z0) / 0.16)), []
    step = (z1 - z0) / n
    for k in range(n):
        z = z0 + (k + 0.5) * step
        out.append(
            carving.dome((x, z), [(0.028, carving.SUNK), (0.024, high), (0.01, 1.3 * high)], 6)
        )
        for e in (-1, 1):
            for up in (-1, 1):
                tip = x + e * wide * 0.46, z + up * step * 0.46
                out.append(carving.leaf((x + e * 0.02, z + up * 0.015), tip, 0.045, high))
    return out


def wall(b, line):
    """The gable's wall over the third window with its frieze and cornice."""
    p = b["parapet"]
    half, (z0, z1), top = p["half"], p["frieze"], p["cornice"][1]
    back = b["wall"] - p["u"][0] - 0.02
    white = block(line, (-half, half), (0.0, back), (p["wall_foot"], top - 0.01))
    way = [
        line.at(x, d) for x, d in ((-half, back - 0.02), (-half, 0), (half, 0), (half, back - 0.02))
    ]
    white += blocks.strip(way, [
        (-0.05, z0 - 0.015), (0.03, z0 - 0.01), (0.035, z0), (0.035, z0 + 0.012),
        (0.02, z0 + 0.018),
        (0.02, z1 - 0.018), (0.04, z1 - 0.005), (0.05, z1 + 0.03), (0.085, z1 + 0.05),
        (0.1, z1 + 0.085), (0.12, z1 + 0.09), (0.12, z1 + 0.14), (0.135, z1 + 0.18),
        (0.135, top), (-0.05, top + 0.03),
    ])  # fmt: skip
    sheet = carving.on(line, 0.02, lambda x, y: (x - half, (z0 + z1) / 2 + y))
    relief = carving.laid(carving.vine(2 * half, z1 - z0 - 0.03, 0.225, 0.025), sheet)
    f, dark = p["flashing"], []
    for e in (-1, 1):  # the dark metal where the eaves' ends run into the wall
        low, high = ((e * a, z) for a, z in f["line"])
        ring = [low, high, (high[0], high[1] + f["high"]), (low[0], low[1] + f["high"])]
        dark += _plate(line, ring if e > 0 else ring[::-1], f["out"])
    return [
        ("wall", white), ("spout_dark", dark),
        ("round carving", relief + cartouche(b["cartouche"], line)),
    ]  # fmt: skip


def _plate(line, ring, out):
    """A plate over a ring of (a, z), from inside the wall to `out` before it."""
    near, far = ([(*line.at(a, -o), z) for a, z in ring] for o in (out, -0.02))
    n = len(ring)
    return [
        near,
        far[::-1],
        *([near[k], far[k], far[(k + 1) % n], near[(k + 1) % n]] for k in range(n)),
    ]


def cartouche(c, line):
    """The shield over the window between the two ends of a broken pediment."""
    (x, z), r, (vx, vz) = c["arcs"]["in"], c["arcs"]["radius"], c["volute"]
    centre, (z0, z1), half = (x, z - r), c["z"], c["half"]
    end = math.degrees(math.asin((c["arcs"]["foot"] - centre[1]) / r))
    shapes = []
    for e in (-1, 1):
        run = [(e * px, pz) for px, pz in arc(centre, r, 90, end, 10)]
        shapes.append(carving.ribbon(run, 0.05, 0.075))
        inner = [(e * px, pz) for px, pz in arc(centre, r - 0.06, 88, end + 5, 8)]
        shapes.append(carving.ribbon(inner, 0.035, 0.04))
        curl = 180 if e > 0 else 0
        tail = [(e * x, z - 0.04)]
        shapes.append(carving.scroll((e * vx, vz), 0.075, curl, 1.2 * e, 0.045, 0.05, tail))
        # the garland between the shield and the scroll
        for k, (gx, gz, gr) in enumerate(
            ((0.27, 135.24, 0.07), (0.42, 135.21, 0.075), (0.53, 135.14, 0.05))
        ):
            shapes.append(carving.scroll((e * gx, gz), gr, 90, (-1) ** k * e, 0.04, 0.035))
        for gx, gz, tx, tz in ((0.3, 135.32, 0.47, 135.34), (0.34, 135.16, 0.5, 135.09),
                               (0.2, 135.16, 0.32, 135.09),
                               (0.47, 135.28, 0.6, 135.22)):  # fmt: skip
            shapes.append(carving.leaf((e * gx, gz), (e * tx, tz), 0.06, 0.03))
        shapes.append(carving.scroll((e * 0.115, z0 + 0.31), 0.07, 90, -1.1 * e, 0.045, 0.06))
        shapes.append(carving.leaf((e * 0.05, z0 + 0.12), (e * 0.17, z0 + 0.02), 0.07, 0.04))
    tall = z1 - z0
    shapes += carving.fan((0, z0 + 0.62 * tall), 0.4 * tall, 25, 155, 7, 0.07, 0.05)
    body = [(0, z0), (0, z0 + 0.1), (0, z0 + 0.22), (0, z0 + 0.34), (0, z0 + 0.42)]
    shapes.append(
        carving.ribbon(
            body, [0.04, half * 0.8, half, half * 0.8, 0.06], [0.03, 0.06, 0.075, 0.06, 0.04]
        )
    )
    return carving.laid(shapes, carving.on(line))


def _front(b):
    """The parapet's face, left and right of the niche: pieces, and what is carved on them."""
    p, a = b["parapet"], b["aedicule"]
    half, (s0, s1), (z0, z1), top = p["half"], p["post"], p["base"], p["top"]
    end, panels = half - p["end_post"], p["panels"]
    c0, c1 = a["shoulder"]
    centre, r = (0, a["arch"]["top"] - a["arch"]["radius"]), a["arch"]["radius"]
    wide = panels["wide"] / 2
    sunk = [box(x - wide, x + wide, *panels["z"]) for x in panels["at"]]
    slim = [box(s0 + 0.045, s1 - 0.045, *panels["z"]), box(end + 0.07, half - 0.07, *panels["z"]),
            box(s0 + 0.045, s1 - 0.045, top + 0.05, c0 - 0.05)]  # fmt: skip
    ring = [(s0, c0), (s1, c0), (s1, c1), *arc(centre, r, 0, 180, PARTS)[2::-1], (s0, centre[1])]
    one = [Piece(box(s0, half, z0, z1), -0.03, "wall"), Piece(ring, 0.0, "wall")]
    for outline, d, holes in (
        (box(s0, s1, z1, top), -0.02, slim[:1]), (box(end, half, z1, top), -0.02, slim[1:2]),
        (box(s1, end, z1, top), 0.0, sunk), (box(s0, s1, top, c0), -0.02, slim[2:]),
    ):  # fmt: skip
        one += [Piece(q, d, "wall") for q in around(outline, holes)]
        one += [Piece(q, d + 0.02, "carving") for q in holes]
    out = [*one, *(Piece(_mirror(q.ring), q.d, q.what) for q in one)]
    flat, shallow = [], []
    for e in (-1, 1):
        for x in panels["at"]:
            foot = e * x, panels["z"][0] + 0.02
            flat += carving.vase(
                foot, panels["z"][1] - panels["z"][0] - 0.04, 2 * wide - 0.03, 0.03
            )
        for q in slim:
            (x0, y0), (x1, y1) = q[0], q[2]
            shallow += _flower(e * (x0 + x1) / 2, y0 + 0.01, y1 - 0.01, x1 - x0)
    return out, (flat, shallow)


def crown(b):
    """The parapet with its niche as one closed body, what caps it, and its carving."""
    p, a = b["parapet"], b["aedicule"]
    line = Line((b["axis"], p["u"][1]), 180)
    thick = p["u"][1] - p["u"][0]
    front, (flat, shallow) = _front(b)
    field, niche = _niche({**a, "foot": p["base"][0]}, line)
    centre, radius = (0, a["arch"]["top"] - a["arch"]["radius"]), a["arch"]["radius"]
    bands = [radius, *a["arch"]["bands"]]
    rings = [Piece(_half(centre, r0, r1), d, "wall")
             for r1, r0, d in zip(bands[:3], bands[1:], (-0.06, -0.035, -0.01),
                                  strict=True)]  # fmt: skip
    made = list(patchwork.skin(line, [*front, *field, *rings], thick).items())
    relief = carving.laid(flat, carving.on(line, -0.02)) + carving.laid(shallow, carving.on(line))
    white = []
    r = (bands[1] + bands[2]) / 2 + 0.012  # small teeth in the arch
    for k in range(3, 28):  # those below stand in the shoulders
        t = 180 * k / 30
        x, z = arc(centre, r, t, t, 1)[0]
        white += carving.laid([_tooth((x, z), t)], carving.on(line, 0.035))
    metal = [*patchwork.skin(line, [Piece(_half(centre, radius - 0.006, radius + 0.02, 10),
                                          -0.09, "x")],
                             thick + 0.035).values()]  # fmt: skip
    metal = [ring for faces in metal for ring in faces]
    half, (s0, s1), top, (c0, c1) = p["half"], p["post"], p["top"], a["shoulder"]
    mould = [
        (-0.03, -0.09),
        (0.0, -0.09),
        (0.012, -0.08),
        (0.02, -0.05),
        (0.05, -0.035),
        (0.05, -0.012),
        (-0.03, -0.008),
    ]
    end = half - p["end_post"]
    for e in (-1, 1):
        run = [(half, thick - 0.03), (half, -0.02), (end, -0.02), (end, 0.0), (s1 - 0.05, 0.0)]
        metal += block(
            line,
            sorted((e * (s1 - 0.02), e * (half + 0.07))),
            (-0.09, thick + 0.02),
            (top - 0.02, top + 0.014),
        )
        side = [(s1, 0.05), (s1, -0.02), (s0, -0.02), (s0, 0.02)]
        cap = [(s1, thick - 0.03), (s1, -0.02), (s0 + 0.03, -0.02), (s0 + 0.03, 0.03)]
        o = a["cap_out"]
        deep = [(-0.03, c0 - 0.02), (0.01, c0 - 0.02), (0.015, c0), (0.04, c0 + 0.03),
                (0.045, c0 + 0.06),
                (0.08, c0 + 0.08), (o - 0.01, c0 + 0.13), (o - 0.01, c1 - 0.025),
                (-0.03, c1 - 0.015)]  # fmt: skip
        for way, ring in (
            (run, [(x, top + z - 0.015) for x, z in mould]),
            (side, [(x, top + z + 0.02) for x, z in mould]),
            (cap, deep),
        ):
            way = [line.at(e * x, d) for x, d in way]
            white += blocks.strip(way[::-1] if e > 0 else way, ring)
        inner = radius * math.cos(math.radians(10)) - 0.02
        metal += block(
            line,
            sorted((e * inner, e * (s1 + o + 0.01))),
            (-o - 0.03, thick + 0.02),
            (c1 - 0.02, c1 + 0.014),
        )
    return [*made, *niche, ("round carving", relief), ("carving", white), ("flashing", metal)]


def _tooth(at, degrees):
    """One of the small blocks in the arch's moulding."""
    x, y = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    ring = [(at[0] + a * x - b * y, at[1] + a * y + b * x)
            for a, b in ((-0.022, -0.02), (0.022, -0.02), (0.022, 0.02),
                         (-0.022, 0.02))]  # fmt: skip
    low, high = ([(*q, h) for q in ring] for h in (-0.005, 0.02))
    return [
        high,
        low[::-1],
        *([low[k], low[(k + 1) % 4], high[(k + 1) % 4], high[k]] for k in range(4)),
    ]


def parts(b, line):
    return [("_gable", [*wall(b, line), *crown(b)], [])]
