"""The gable wing toward the Alumni Green: the block at its end with the great arch, the glass wall
in it, the doors and the coping, and the wing's two long sides with three tall windows each. Pure.

`x` counts from the gable's middle toward the east; the front's `a` runs from its east corner.
"""

import math

from facade import blocks, lowroof, masonry, patchwork
from facade.corners import Cornered
from facade.patchwork import Piece, around, box

from . import brows, capitals, curtain, roofs, sashes, walllamps, wingwall
from .arches import Arch
from .wingwall import WINGS, layers


class Voussoirs(Arch):
    """A round arch whose curves have their points where the joints of its stones begin and end:
    `turns` are the joints' angles in degrees from the right, `wide` their width."""

    def __init__(self, c, half, foot, spring, turns, wide):
        super().__init__(c, half, foot, spring)
        edge = math.degrees(wide / 2 / half)
        self.cuts = [(t - edge, t + edge) for t in turns]
        even = (i * 6.0 for i in range(31))
        self.all = sorted(
            [*(t for c in self.cuts for t in c), *(t for t in even if t not in turns)]
        )

    def _turns(self, r):
        return self.all

    def over(self, r, _z):
        return self.curve(r, 0.0, 180.0)

    def curve(self, r, low, high):
        return [self._on(r, t) for t in self.all if low - 1e-6 <= t <= high + 1e-6]

    def stones(self, r0, r1, levels, d, joint):
        """The ring between two half widths, stone by stone, with the joints `joint` deeper."""
        gap, out = levels["gap"] / 2, []
        for t in (1, -1):
            inner, outer = self.c + t * r0, self.c + t * r1
            a0, a1 = sorted((inner, outer))
            cuts = [self.foot, *(z + s * gap for z in levels["z"] for s in (-1, 1)), self.spring]
            for i, (z0, z1) in enumerate(zip(cuts, cuts[1:], strict=False)):
                out.append(Piece(box(a0, a1, z0, z1), d + joint * (i % 2), "stone"))
        cuts = [0.0, *(t for cut in self.cuts for t in cut), 180.0]
        for i, (low, high) in enumerate(zip(cuts, cuts[1:], strict=False)):
            ring = [*self.curve(r1, low, high), *reversed(self.curve(r0, low, high))]
            out.append(Piece(ring, d + joint * (i % 2), "stone"))
        return out


class Front:
    def __init__(self, g):
        self.g, self.c, self.half = g, g["middle"], g["half"]
        self.line = Cornered((self.c + self.half, g["face"]), 180, 2 * self.half)
        a = g["arch"]
        self.axis = self.half - g["axis"]  # the openings' common middle, as a length on the line
        t = g["coping"]
        self.turn = (t["apex"] - t["shoulder"]) / t["slope"]  # how far out the coping gets level
        self.arch = Voussoirs(self.axis, a["half"], g["foot"], a["spring"], a["turns"], a["gap"])

    def under(self, x):
        """The lower edge of the coping over the front."""
        t = self.g["coping"]
        return max(t["apex"] - t["slope"] * abs(x), t["shoulder"]) - t["tall"]

    def wall(self):
        """The plastered wall round the windows and the great arch, with the level joint at the
        windows' heads and the upright ones beside the arch."""
        g, c, r, h = self.g, self.axis, self.g["arch"]["ring"], self.half
        foot, long, spring, joint = g["base"]["cap"][1], 2 * h, self.arch.spring, g["joint"]
        pieces, w, s = [], g["windows"], g["lintel"]
        head = w["z"][1]
        rows = [(foot, head, 0.0), (head, head + joint["wide"], joint["deep"]),
                (head + joint["wide"], spring, 0.0)]  # fmt: skip
        holes = [(c - r, c + r, foot, spring)]
        for x in (-w["at"], w["at"]):
            wide = c + x - s["half"], c + x + s["half"], head, s["top"]
            holes += [(c + x - w["half"], c + x + w["half"], *w["z"]), wide]
            pieces.append(Piece(box(*wide), -s["out"], "stone"))
            pieces += curtain.square(c + x, w, w["front"])
        for z0, z1, d in rows:
            pieces += layers((0.0, long), (z0, z1), holes, d)
        t = g["coping"]
        turn = (t["apex"] - t["shoulder"]) / t["slope"]

        def top(a0, a1):
            """The wall's upper edge, hidden in the coping, from the right to the left."""
            inside = (a for a in (h + turn, h, h - turn) if a0 < a < a1)
            return [(a, self.under(a - h) + 0.12) for a in (a1, *inside, a0)]

        x = joint["at"], joint["at"] + joint["wide"]
        for a0, a1, d in ((0.0, c - x[1], 0.0), (c - x[1], c - x[0], joint["deep"]),
                          (c + x[0], c + x[1], joint["deep"]), (c + x[1], long, 0.0)):  # fmt: skip
            pieces.append(Piece([(a0, spring), (a1, spring), *top(a0, a1)], d, "wall"))
        way = self.arch.over(r, spring)
        mid = len(way) // 2
        right, left = way[: mid + 1], way[mid:]
        pieces += [
            Piece([(c - x[0], spring), *reversed(left), *top(c - x[0], c)], 0.0, "wall"),
            Piece([*reversed(right), (c + x[0], spring), *top(c, c + x[0])], 0.0, "wall"),
        ]
        return pieces

    def opening(self):
        """What stands in the arch: threshold, doors, the stone with the name, the glass wall."""
        g, d, c, r = self.g, self.g["doors"], self.axis, self.arch.half
        sill, head, name = d["z"][0], d["z"][1], g["name"]["top"]
        pieces = [Piece(box(c - r, c + r, g["foot"], sill), 0.05, "stone")]
        z0, z1 = sill + 0.03, d["leaf"][1]
        pairs = [box(c + min(x), c + max(x), z0, z1)
                 for t in (1, -1) for x in [(t * d["post"], t * d["pair"])]]  # fmt: skip
        sides = [box(c + min(x), c + max(x), *d["side_z"])
                 for t in (1, -1) for x in [(t * d["side"][0], t * d["side"][1])]]  # fmt: skip
        frame = around(box(c - r, c + r, sill, head), [*pairs, *sides])
        pieces += [Piece(p, d["front"], "frame") for p in frame]
        pieces += [Piece(p, d["front"] + 0.05, "glass") for p in sides]
        for t in (1, -1):
            for (x0, x1), pane in (((d["post"], d["meet"]), d["panes"][0]),
                                   ((d["meet"], d["pair"]), d["panes"][1])):  # fmt: skip
                a, b = sorted((c + t * x0, c + t * x1)), sorted((c + t * pane[0], c + t * pane[1]))
                pieces += curtain.fill(
                    box(*a, z0, z1), [box(*b, *d["pane_z"])], d["front"] + 0.03, 0.03
                )
        pieces.append(Piece(box(c - r, c + r, head, name), 0.02, "stone"))
        return pieces + curtain.arched(self.arch, name, g["glass"], g["glass"]["front"])

    def stone(self):
        """The ring round the arch, which stands on the ground, and the base beside it."""
        g, c, v, b = self.g, self.axis, self.g["arch"], self.g["base"]
        r, joint, levels = v["ring"], b["joint"], {"gap": v["gap"], "z": v["levels"]}
        edge = r - v["edge"]
        out = self.arch.stones(self.arch.half, edge, levels, -v["out"], joint)
        out += self.arch.stones(edge, r, levels, -v["edge_out"], joint)
        first, wide, n = b["slabs"]
        cuts = [r + first + i * wide for i in range(n)]
        for t, end in ((1, 2 * self.half - c), (-1, c)):
            for at, z, d in ((cuts, (g["foot"], b["cap"][0]), b["out"]),
                             (cuts[::2], b["cap"], b["cap_out"])):  # fmt: skip
                rows = [r, *(x + s * v["gap"] / 2 for x in at for s in (-1, 1)), end]
                for i, (x0, x1) in enumerate(zip(rows, rows[1:], strict=False)):
                    a = sorted((c + t * x0, c + t * x1))
                    out.append(Piece(box(*a, *z), joint * (i % 2) - d, "stone"))
        return out

    def skins(self):
        """The front, the block's two short sides, which draw back over the tiles, and its back over
        the roof, as closed bodies."""
        g, b, back = self.g, self.g["base"], self.g["back"]
        out = [patchwork.skin(self.line, [*self.stone(), *self.wall(), *self.opening()], 0.35)]
        long, top = g["face"] - back["wall"], self.under(self.half) + 0.12
        less, z = back["over"] - back["wall"], back["tiles"]
        outline = [(0, b["cap"][1]), (long, b["cap"][1]), (long, z), (long - less, z)]
        outline += [(long - less, top), (0, top)]
        for turn in (1, -1):
            s = self.c + turn * self.half
            if turn > 0:
                line = Cornered((s, back["wall"]), 90, long, (False, True))
                wall = [(long - a, h) for a, h in reversed(outline)]
            else:
                line = Cornered((s, g["face"]), -90, long, (True, False))
                wall = outline
            pieces = [
                Piece(box(0, long, g["foot"], b["cap"][0]), -b["out"], "stone"),
                Piece(box(0, long, *b["cap"]), -b["cap_out"], "stone"),
                Piece(wall, 0.0, "wall"),
            ]
            out.append(patchwork.skin(line, pieces, 0.35))
        return [*out, {"wall": self.behind(), "lead": self.caps()}]

    def behind(self):
        """What closes the block over the roof, from under the tiles into the coping."""
        far = self.half - 0.33
        xs = [-far, -self.turn, 0.0, self.turn, far]
        ring = [(x, self.under(x) - 0.7) for x in xs]
        ring += [(x, self.under(x) + 0.05) for x in reversed(xs)]
        u = self.g["back"]["over"] + 0.005
        return lowroof.tube([[(self.c + x, v, z) for x, z in ring] for v in (u, u + 0.15)])

    def caps(self):
        """The metal over the tiles where the eave runs past the block's back corners."""
        b, s, u = self.g["back"], self.half - 0.05, roofs.ROOFS["ends"]["gable"]
        (out, tall), z = b["cap"], b["tiles"]
        return [
            f
            for t in (1, -1)
            for f in blocks.box(
                sorted((self.c + t * s, self.c + t * (self.half + out))),
                (b["over"] - 0.01, u),
                (z - tall, z),
            )
        ]

    def coping(self):
        """The stone band over the block, the flat slabs that lie on it one over the other like
        shingles, and the metal on its level ends: {what: faces}."""
        g, t, c = self.g, self.g["coping"], self.c
        k, wide = t["slope"], self.half + t["out"]
        turn = self.turn

        def band(xs, inset=0.0):
            low = [(x, self.under(x) + inset) for x in xs]
            return [*low, *((x, z + t["tall"] - 2 * inset) for x, z in reversed(low))]

        first, apart, count = t["joints"]
        cuts = [first + apart * i for i in range(count)]
        cuts = [-wide, *(-x for x in reversed(cuts)), *cuts, wide]
        core = band((-wide + 0.014, -turn, 0.0, turn, wide - 0.014), 0.014)
        u0, u1 = g["face"] + t["out"], g["back"]["coping"]

        def solid(ring, near, far):
            return lowroof.tube([[(c + x, u, z) for x, z in ring] for u in (far, near)])

        stones = []
        for x0, x1 in zip(cuts, cuts[1:], strict=False):
            x0, x1 = x0 + (0.004 if x0 > -wide else 0), x1 - (0.004 if x1 < wide else 0)
            stones += solid(band([x0, *(x for x in (-turn, 0.0, turn) if x0 < x < x1), x1]), u0, u1)
        n, (lip, thin) = t["slabs"], t["slab"]
        half = []
        for i in range(n):
            x0, x1 = (turn - 0.03) * (1 - i / n), (turn - 0.03) * (1 - (i + 1) / n)
            half += [(x0, t["apex"] - k * x0 + lip), (x1, t["apex"] - k * x1 + thin)]
        slabs = [*half, *((-x, z) for x, z in reversed(half[:-1]))]
        x0 = half[0][0]
        slabs += [(-x0, t["apex"] - k * x0 - 0.03), (0.0, t["apex"] - 0.03),
                  (x0, t["apex"] - k * x0 - 0.03)]  # fmt: skip
        z = t["shoulder"]
        ends = [
            f
            for w in (1, -1)
            for f in solid(
                _sheet(w * (turn - 0.02), w * (wide - 0.03), z),
                u0 - 0.03, u1 + 0.03,
            )
        ]  # fmt: skip
        return {
            "stone": [*solid(core, u0 - 0.014, u1 + 0.014), *stones],
            "slab": solid(slabs, u0 - 0.04, u1 + 0.02),
            "zinc": ends,
        }

    def fittings(self):
        """The name, the lanterns, door handles, the horn and the small boxes on the front."""
        g, c, line = self.g, self.axis, self.line
        n, d, out, rods = g["name"], g["doors"], {}, []
        out["letter"] = capitals.word(
            line, n["text"], (c - n["half"], c + n["half"]), n["z"], (-0.03, 0.02)
        )
        iron = []
        front, (h0, h1) = d["front"] + 0.03, d["handles"]["z"]
        for t in (1, -1):
            for x in (d["meet"] - d["handles"]["off"], d["meet"] + d["handles"]["off"]):
                a = c + t * x
                iron += masonry.block(
                    line, (a - 0.013, a + 0.013), (front - 0.07, front - 0.045), (h0, h1)
                )
                for z in (h0 + 0.03, h1 - 0.05):
                    iron += masonry.block(
                        line, (a - 0.01, a + 0.01), (front - 0.05, front + 0.01), (z, z + 0.02)
                    )
        out["iron"] = iron
        for what, x, z, half, tall, deep in g["boxes"]:
            faces = masonry.block(
                line, (c - x - half, c - x + half), (-deep, 0.02), (z - tall / 2, z + tall / 2)
            )
            out.setdefault(what, []).extend(faces)
        v = g["lantern"]
        for x in v["at"]:
            made, more = walllamps.standing(line, c - x, v)
            rods += more
            for what, faces in made:
                out.setdefault(what, []).extend(faces)
        bars = curtain.grid(line, self.arch, n["top"], g["glass"], g["glass"]["front"])
        out["frame"] = bars
        rods += [
            ("iron", 0.008, (self.c, u, z - 0.1), (self.c, u, z + tall))
            for u, z, tall in g["spikes"]
        ]
        return out, rods


def _sheet(x0, x1, z):
    """A thin level sheet between two values of x, anticlockwise."""
    a, b = sorted((x0, x1))
    return [(a, z - 0.03), (b, z - 0.03), (b, z + 0.02), (a, z + 0.02)]


class Side:
    """One of the wing's long sides; `turn` is 1 on the west, -1 on the east. Lengths count from
    the block toward the bar."""

    def __init__(self, g, turn):
        self.g, self.turn, w = g, turn, g["sides"]
        self.long = w["from"] - w["to"]
        s = g["middle"] - turn * w["half"]
        start, way = ((s, w["from"]), -90) if turn > 0 else ((s, w["to"]), 90)
        self.line = Cornered(start, way, self.long, (False, False))
        self.behind = Cornered(self.line.at(0, w["step"]), way, self.long, (False, False))

    def a(self, u):
        v = self.g["sides"]["from"] - u
        return v if self.turn > 0 else self.long - v

    def span(self, u0, u1):
        return tuple(sorted((self.a(u0), self.a(u1))))

    def pieces(self):
        w, wall, s = self.g["sides"], WINGS["wall"], WINGS["string"]
        step, foot, top = w["step"], w["foot"], wall["top"]
        north, south = self.span(w["from"], w["turn"]), self.span(w["turn"], w["to"])
        out, holes, low = [], [], ([], [])
        t, sill = w["windows"], w["sill"]
        for i, u in enumerate(t["at"]):
            c, dark = self.a(u), [4, 3, 5] if i == t["panel"] else []
            out += curtain.square(c, t, step + t["front"], dark)
            slab = (
                c - t["half"] - sill["more"],
                c + t["half"] + sill["more"],
                sill["z"],
                t["z"][0],
            )
            out.append(Piece(box(*slab), step - sill["out"], "stone"))
            holes += [(c - t["half"], c + t["half"], *t["z"]), slab]
        v = w["small"]
        a = self.span(v["at"] + v["half"], v["at"] - v["half"])
        out += sashes.window(a, v["z"], v["meet"], 0.10, WINGS["sash"], blind=v["blind"])
        tall, more = v["apron"]
        apron = (a[0] - more, a[1] + more, v["z"][0] - tall, v["z"][0])
        out.append(Piece(box(*apron), -s["out"], "wall"))
        near = [(*a, *v["z"]), apron]
        for u0, u1, z0 in w["louvres"]:
            deep = -0.1 if u0 < w["turn"] else 0.0
            b = self.span(u0, u1)
            out += _louvre((*b, z0, wall["join"]), deep + 0.07, w["slat"])
            low[deep < 0].append((*b, z0, wall["join"]))
        out += layers(north, (foot, wall["join"]), low[0], step - wall["out"])
        out += layers(south, (foot, wall["join"]), low[1], -wall["out"])
        out += layers(north, (wall["join"], top), holes, step)
        out += layers(south, (wall["join"], s["z"][0]), near, 0.0)
        out += layers(south, s["z"], [], -s["out"])
        return out + layers(south, (s["z"][1], top), [], 0.0)

    def faces(self):
        w, v = self.g["sides"], self.g["sides"]["small"]
        north, south = self.span(w["from"], w["turn"]), self.span(w["turn"], w["to"])
        a = self.span(v["at"] + v["half"], v["at"] - v["half"])
        m = v["label"]
        return [
            *patchwork.skin(self.line, self.pieces(), 0.35).items(),
            ("wall", wingwall.plinth(self.behind, *north)),
            ("wall", wingwall.plinth(self.line, *south)),
            ("wall", brows.label(self.line, (a[0] - m["more"], a[1] + m["more"]), m["z"], m)),
        ]


def _louvre(cell, d, slat):
    """Slats one over the other in an opening: each a strip that stands out over a deeper gap."""
    a0, a1, z0, z1 = cell
    n = round((z1 - z0) / slat)
    out = []
    for i in range(n):
        low, high = (z0 + (z1 - z0) * j / n for j in (i, i + 1))
        mid = low + 0.35 * (high - low)
        out.append(Piece(box(a0, a1, low, mid), d + 0.05, "frame"))
        out.append(Piece(box(a0, a1, mid, high), d, "frame"))
    return out


def parts(g):
    """[(label, [(material key, faces), ...], rods), ...]"""
    front = Front(g)
    walls = [item for skin in front.skins() for item in skin.items()]
    more, rods = front.fittings()
    out = [
        ("_green_front", walls, []),
        ("_green_coping", list(front.coping().items()), []),
        ("_green_fittings", list(more.items()), rods),
    ]
    for turn, name in ((1, "_green_west"), (-1, "_green_east_UNVERIFIED")):
        out.append((name, Side(g, turn).faces(), []))
    return out
