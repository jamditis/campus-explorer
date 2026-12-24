"""The two gate pavilions: four square piers under round arches, stone bases, an open eave with
rafters and a gutter, a hipped roof of S tiles and a lantern under the ceiling. Pure. Every number
counts from the middle of the pavilion and from its floor; the two differ in their downspout and in
the fall of their roof."""

import math

from facade import blocks, eaves, lowroof, masonry, stiles
from facade.lines import Line
from facade.patchwork import Piece, around, box, skin
from redhawkdeck.tiles import eaves as sides


class Pavilion:
    def __init__(self, at, fall, n):
        (self.s, self.u, self.z), self.fall, self.n = at, fall, n

    def square(self, half):
        s, u = self.s, self.u
        return [
            (s - half, u - half),
            (s + half, u - half),
            (s + half, u + half),
            (s - half, u + half),
        ]

    def walls(self, half):
        """The four sides of a square: [(line, length)], south first and on to the right."""
        s, u = self.s, self.u
        found = sides((s - half, s + half, u - half, u + half))
        return [found[k] for k in ("south", "east", "north", "west")]


def _arch(p, long):
    """The edge of an opening from the foot of its left side to the foot of its right one. The curve
    begins and ends with two short pieces: the first is flat, the second tells the smooth faces to
    start upright, so that light runs on without a step where the curve meets the straight sides."""
    b, z = p.n["body"], p.z
    r, step = long / 2 - b["pier"], 180 / b["parts"]
    turn = [180, 178.5, 177, *(180 - step * i for i in range(1, b["parts"])), 3, 1.5, 0]
    curve = [
        (long / 2 + r * math.cos(math.radians(t)), z + b["spring"] + r * math.sin(math.radians(t)))
        for t in turn
    ]
    return [(b["pier"], z - b["foot"]), *curve, (long - b["pier"], z - b["foot"])]


def body(p):
    """The walls as one closed shell {what: faces}, with the joints beside the arches cut in."""
    b, j, out = p.n["body"], p.n["joint"], {}
    foot, top, deep = p.z - b["foot"], p.z + b["top"], b["pier"]
    ceiling, long = p.z + b["ceiling"], 2 * b["half"]
    edge = _arch(p, long)
    outline = [(0, foot), *edge, (long, foot), (long, top), (0, top)]
    w = j["wide"] / 2
    cuts = [box(a - w, a + w, p.z + j["z"][0], p.z + j["z"][1]) for a in (j["a"], long - j["a"])]
    pieces = [Piece(ring, 0.0, "wall") for ring in around(outline, cuts)]
    pieces += [Piece(ring, j["deep"], "joint", side="wall") for ring in cuts]

    def add(key, *rings):
        out.setdefault(key, []).extend(rings)

    for line, _ in p.walls(b["half"]):
        for key, faces in skin(line, pieces).items():
            add(key, *faces)

        def at(q, d, line=line):
            return (*line.at(q[0], d), q[1])

        for k, (q, r) in enumerate(zip(edge, edge[1:], strict=False)):
            # The first piece of the curve is flat: two arches meet in its corner, and smooth faces
            # would share the way they shade there.
            add(
                "wall" if min(k, len(edge) - 2 - k) < 2 else "round wall",
                [at(r, 0), at(q, 0), at(q, deep), at(r, deep)],
            )
        back = [*edge[-2:0:-1], (deep, ceiling), (long - deep, ceiling)]
        add("wall", [at(q, deep) for q in back])
    for s, u in p.square(b["half"] - deep / 2):
        h = deep / 2
        ring = [(s - h, u - h), (s + h, u - h), (s + h, u + h), (s - h, u + h)]
        add("wall", [(*q, foot) for q in ring[::-1]])
    add("wall", [(*q, top) for q in p.square(b["half"])])
    add("soffit", [(*q, ceiling) for q in p.square(b["half"] - deep)[::-1]])
    return out


def _notched(corners, out, n):
    """A square moved out by `out`, with an upright joint cut in near both ends of every side."""
    ring = []
    (x0, y0), (x1, y1) = corners
    square = [
        (x0 - out, y0 - out),
        (x1 + out, y0 - out),
        (x1 + out, y1 + out),
        (x0 - out, y1 + out),
    ]
    for q, r in zip(square, [*square[1:], square[0]], strict=True):
        line, long = Line(q, math.degrees(math.atan2(r[1] - q[1], r[0] - q[0]))), math.dist(q, r)
        ring.append(q)
        for a in (n["joint"] + out, long - n["joint"] - out):
            w = n["wide"] / 2
            ring += [
                line.at(a - w),
                line.at(a - w, n["deep"]),
                line.at(a + w, n["deep"]),
                line.at(a + w),
            ]
    return ring


def bases(p):
    """The stone round the foot of every pier: slabs that lean in a little, chamfered on top."""
    b, n, out = p.n["body"], p.n["base"], []
    for s, u in p.square(b["half"] - b["pier"] / 2):
        h = b["pier"] / 2
        corners = (s - h, u - h), (s + h, u + h)
        rows = [
            [(*q, p.z + z) for q in _notched(corners, o, n)]
            for z, o in ((-n["foot"], n["out"][0]), (0.0, n["out"][0]), *n["rows"])
        ]
        out += lowroof.tube(rows[::-1])
    return out


def _caps(p):
    """The round tiles on the four hips and the mortar in which they lie: (round, ends, mortar).
    The lowest tile of a hip reaches down to the gutter and `under` the next one; the others ride on
    the barrels beside them, `lift` over the bed."""
    r, z = p.n["roof"], p.z + p.n["roof"]["eave"]
    n, fall, skins, clay, mortar = r["cap"], p.fall, [], [], []
    apex = (p.s, p.u, z + fall * r["half"] + n["tip"])
    for s, u in p.square(r["half"] + n["past"]):
        foot = (s, u, z - fall * n["past"])
        step, end = (
            tuple(a + (b - a) * d / math.dist(foot, apex) for a, b in zip(foot, apex, strict=True))
            for d in (n["length"], n["length"] + n["under"])
        )
        upper = [(*q[:2], q[2] + n["lift"]) for q in (step, apex)]
        rows = (([foot, end], n["first"]), (upper, n["high"]))
        for points, high in rows:
            for a, b, end in lowroof.ridge(points, n["length"], n["radius"], high, n["slim"], 0.0):
                skins, clay = skins + a, [*clay, *b, end]
        mortar += _bar(foot, apex, n["mortar"], (-0.02, n["lift"] - 0.01), 0.12)
    return skins, clay, mortar


def roof(p):
    """{what: faces} of the tiles, the round tiles on the hips, the deck and the rafters."""
    r, half, z = p.n["roof"], p.n["roof"]["half"], p.z + p.n["roof"]["eave"]
    fall, dark = p.fall, []
    skins, clay, mortar = _caps(p)
    for line, long in p.walls(half):
        slope = stiles.Slope(line, z, fall)
        # The corners stay free under the lowest round tiles: splinters of tiles would stick out.
        up, free = half / slope.level, r["free"]
        hip = [(free, up * free / half), (half, up), (long - free, up * free / half)]
        made = stiles.field(slope, r["tile"], (free, long - free), up, (None, hip))
        skins, clay = skins + made[0], clay + made[1]
    deck, under = r["deck"], 0.015 + r["deck"]["thick"]
    e = deck["half"]

    def tent(low):
        tip = (p.s, p.u, z + fall * half - low)
        ring = [(*q, z + fall * (half - e) - low) for q in p.square(e)]
        return [[a, b, tip] for a, b in zip(ring, [*ring[1:], ring[0]], strict=True)]

    tops, unders = tent(0.015), tent(under)
    boards = tops + [f[::-1] for f in unders]
    boards += [[g[0], g[1], f[1], f[0]] for f, g in zip(tops, unders, strict=True)]
    t = r["rafter"]
    for line, long in p.walls(half):
        count = round((long - 2 * (half - t["from"])) / t["step"])
        for k in range(count + 1):
            a = half - t["from"] + k * (long - 2 * (half - t["from"])) / count
            rows = []
            for d in (half - t["to"], half - t["from"]):
                h, w = z + fall * d - under + 0.004, t["wide"] / 2
                rows.append([(*line.at(a + x, d), h + y) for x, y in
                             ((-w, -t["high"]), (w, -t["high"]), (w, 0), (-w, 0))])  # fmt: skip
            dark += lowroof.tube(rows)
    return {"round tile": skins, "tile": clay, "mortar": mortar, "dark": dark, "deck": boards}


def _bar(foot, head, wide, z, short):
    """A beam between two points, `wide` on either side of their line and between the heights `z`
    over it; it ends `short` of the lower one."""
    n = math.dist(foot[:2], head[:2])
    x, y = (head[1] - foot[1]) / n, (foot[0] - head[0]) / n
    foot = [a + (b - a) * short / n for a, b in zip(foot, head, strict=True)]
    rows = [
        [(q[0] + k * wide * x, q[1] + k * wide * y, q[2] + h)
         for k, h in ((-1, z[0]), (1, z[0]), (1, z[1]), (-1, z[1]))]
        for q in (foot, head)
    ]  # fmt: skip
    return lowroof.tube(rows)


def gutter(p):
    """{what: faces} of the gutter, the board under the eave and the pale strip behind the tiles."""
    g, half, z = p.n["gutter"], p.n["roof"]["half"], p.z
    ring = p.square(half)
    metal = blocks.loop(
        ring, eaves.gutter(g["lip"] - half, z + g["z"][0], z + g["z"][1], g["wide"])
    )

    def band(name):
        (a, b), (c, d) = g[name]
        outline = [(a - half, z + c), (b - half, z + c), (b - half, z + d), (a - half, z + d)]
        return blocks.loop(ring, outline)

    return {"gutter": [*metal, *band("board"), *band("fascia")], "strip": band("strip")}


def downspout(p, side):
    """The round pipe from the gutter to the ground on one side, `side` its name and
    the place there: (its round, its ends and clamps)."""
    d, (way, a) = p.n["downspout"], side
    line, _ = p.walls(p.n["body"]["half"])[("south", "east", "north", "west").index(way)]
    points = [(*line.at(a, -o), p.z + z) for o, z in d["path"]]
    skin_, ends = lowroof.pipe(points, d["radius"], 10)
    clamps = []
    for z, o in d["clamps"]:
        clamps += masonry.block(
            line, (a - 0.061, a + 0.061), (-o - 0.012, -o + 0.007), (p.z + z, p.z + z + 0.022)
        )
        clamps += masonry.block(
            line, (a - 0.061, a - 0.046), (-o + 0.007, 0.01), (p.z + z, p.z + z + 0.022)
        )
        clamps += masonry.block(
            line, (a + 0.046, a + 0.061), (-o + 0.007, 0.01), (p.z + z, p.z + z + 0.022)
        )
    return skin_, [*ends, *clamps]


def lantern(p):
    """(metal, clear panes, what shines) of the lantern: a square case that narrows below, on a
    plate under the ceiling."""
    n = p.n["lantern"]
    s, u = p.s + n["off"][0], p.u + n["off"][1]

    def at(half, z):
        ring = [
            (s - half, u - half),
            (s + half, u - half),
            (s + half, u + half),
            (s - half, u + half),
        ]
        return [(*q, p.z + z) for q in ring]

    metal = [f for rows in n["cases"] for f in lowroof.tube([at(h, z) for h, z in rows[::-1]])]
    (z0, z1), h, w = n["panes"], n["half"], n["bar"]
    for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        x, y = s + i * (h - w / 2), u + j * (h - w / 2)
        metal += _post(x, y, w / 2, p.z + z0, p.z + z1)
    c = p.z + n["cross"]
    for q, r in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        x, y = s + q * (h - w / 3), u + r * (h - w / 3)
        metal += _post(x, y, 0.006, c + 0.008, p.z + z1)
        ring = blocks.box(
            *(
                ((x - 0.006, x + 0.006), (y - h + w, y + h - w))
                if q
                else ((x - h + w, x + h - w), (y - 0.006, y + 0.006))
            ),
            (c - 0.008, c + 0.008),
        )
        metal += ring
    glass, e, long = [], h - w - 0.0015, h - w + 0.005  # the panes stand behind the bars
    for q, r in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        x, y = (0.0015, long) if q else (long, 0.0015)
        a, b = s + q * e, u + r * e
        glass += blocks.box((a - x, a + x), (b - y, b + y), (p.z + z0 - 0.005, p.z + z1 + 0.005))
    r, (b0, b1) = n["bulb"]
    skin_, ends = blocks.turned(
        (s, u),
        [(0.6 * r, p.z + b0), (r, p.z + b0 + 0.02), (r, p.z + b1 - 0.02), (0.6 * r, p.z + b1)],
        10,
    )
    return metal, glass, [*skin_, *ends]


def _post(x, y, w, z0, z1):
    return masonry.prism([(x - w, y - w), (x + w, y - w), (x + w, y + w), (x - w, y + w)], z0, z1)


def parts(plan):
    made = []
    for q in plan["pavilions"]:
        p, name = Pavilion(q["at"], q["fall"], plan), q["name"]
        made.append((f"{name}_walls", [*body(p).items(), ("base", bases(p))], []))
        made.append((f"{name}_roof", [(k, f) for k, f in roof(p).items() if f], []))
        pipe, ends = downspout(p, q["downspout"])
        made.append(
            (f"{name}_eaves", [*gutter(p).items(), ("round pipe", pipe), ("pipe", ends)], [])
        )
        metal, glass, bulb = lantern(p)
        made.append(
            (
                f"{name}_lantern_lamp{q['lantern']}",
                [("black", metal), ("pane", glass), ("lamp", bulb)],
                [],
            )
        )
    return made
