"""The two wings: closed bodies with every window, the bands, the end walls with their stair
windows and doors, and the bays that rise into parapets with a round louvre. Pure; every number
stands in wings.json, in the south wing's plan."""

import math
from itertools import pairwise

from facade import blocks, framed, lowroof, moulding, patchwork
from facade.lines import Line
from facade.mass import Mass
from facade.outline import course
from facade.patchwork import Piece, arc, around

from .common import Twin


def parts(plan):
    out = []
    for name, north in (("_south", False), ("_north", True)):
        wing = Wing(plan, north)
        wing.front()
        wing.end()
        wing.rear()
        out += [
            (name, [*wing.body.faces("wall", "wall").items()], []),
            (name + "_bands", [("trim", wing.bands()), ("wall", wing.belts())], []),
            (name + "_bay", wing.bay(), []),
            (name + "_door_lamps", wing.lamps(), []),
            (name + "_fixtures", wing.fixtures(), []),
            (name + "_rear_UNVERIFIED", wing.back_wall(), []),
        ]
    return [*out, ("_flues", flues(plan), [])]


def flues(p):
    """The pipes that come through the south end wall: four short dark ones on plates over
    four white elbows."""
    dark, white = [], []
    for u, z in p["flues"]["dark"]:
        path = lowroof.rounded([(0.1, u, z), (-0.2, u, z), (-0.29, u, z - 0.14)], 0.06)
        skin, ends = lowroof.pipe(path, 0.12, 10)
        dark += [*skin, *ends]
        dark += blocks.box((-0.03, 0.05), (u - 0.19, u + 0.19), (z - 0.17, z + 0.17))
    for u, z in p["flues"]["white"]:
        path = lowroof.rounded([(0.1, u, z), (-0.24, u, z), (-0.32, u, z - 0.3)], 0.1)
        skin, ends = lowroof.pipe(path, 0.115, 10)
        white += [*skin, *ends]
    return [("bronze", dark), ("vent", white)]


class Wing:
    def __init__(self, plan, north):
        self.p, self.twin = plan, Twin(plan, north)
        self.far = "north" if north else "south"
        s, split = (0, plan["wing"]), plan["deep"] - plan["rear"]
        self.body = Mass(self.twin.s(*s), self.twin.u(0, split), plan["z"])
        self.wall = Mass(self.twin.s(*s), self.twin.u(split, plan["deep"]), plan["z"])
        self.gaps = {"band": [], "belt": []}  # along the way round from the front to the rear
        self.lit = []
        for body, sides in ((self.body, ("east", self.far)), (self.wall, ("west", self.far))):
            for side in sides:
                self.base(body, side)

    def base(self, body, side):
        """The grey storey and the footing under it, over the whole length of a wall."""
        k = 1 if side in ("north", "south") else 0
        places = sorted({p[k] for p in body.ring})
        body.patch(side, places, (self.p["z"][0], self.p["footing"]), 0.0, "footing")
        body.patch(side, places, (self.p["footing"], self.p["grey"]), 0.0, "grey")

    def gap(self, kind, side, a, b):
        """A band stops at an opening's surround, `a` to `b` along the south wing's front, end
        wall or rear."""
        k = {"front": 0, "end": 3, "rear": 2}[side]
        long = {"front": self.p["wing"], "end": self.p["deep"], "rear": self.p["wing"]}[side]
        if side != "front":  # counted the way round
            a, b = long - b, long - a
        self.gaps[kind].append((k, a, b))

    # the front and the rear, which repeats it

    def rows(self, body, side):
        w, rows = self.p["window"], self.p["rows"]
        # in a bay the bands beside the windows run on from the second row to the last
        tall = min(rows) - w["tall"], sorted(rows)[-2] + w["tall"]
        for c in self.p["bay"]["columns"]:
            for k in (-1, 1):
                strip = self.twin.s(c + k * w["half"], c + k * (w["half"] + w["side"]))
                body.patch(side, strip, tall, -w["proud"], w["trim"])
        for c in self.p["columns"]:
            for z in self.p["rows"]:
                places = self.twin.s(c - w["half"], c + w["half"])
                framed.window(body, side, places, (z - w["tall"], z + w["tall"]), w)

    def low(self, body, side, name, windows):
        b, foot = self.p["base"], self.p["band"]["foot"]
        w = {**self.p["window"], "trim": b["trim"]}
        for c in windows:
            places = self.twin.s(c - b["half"], c + b["half"])
            if c in b["louvre"] and not self.twin.north:
                framed.louvre(
                    body, side, places, b["window"], {**w, "pane": "slat"}, b["slats"], foot
                )
            else:
                framed.window(body, side, places, b["window"], w, foot=foot)
            self.gap("band", name, c - b["half"] - w["side"], c + b["half"] + w["side"])

    def plaques(self, body, side, places):
        q = self.p["base"]["plaque"]
        (z0, z1), h, r = q["z"], q["half"], q["rim"]
        for c in places:
            body.patch(side, self.twin.s(c - h, c + h), (z0, z1), -q["out"], "trim")
            inner = self.twin.s(c - h + r, c + h - r)
            body.patch(side, inner, (z0 + r, z1 - r), -q["out"] + 0.015, "trim")

    def joints(self, body, side):
        """The joints in the plaster: upright ones midway between the columns of windows, from the
        band over the footing to the roof, and level ones between the storeys."""
        b, j, p = self.p["belt"], self.p["joint"], self.p
        if side in ("east", "west"):
            long, seen = p["wing"], p["wing"]
            if self.twin.north and side == "east":  # the low wing hides the rest of the base
                seen = p["base"]["seen"]
            uprights = [m for m in _between(p["columns"]) if m < long]
        else:
            long, seen, uprights = p["deep"] - p["rear"], 0.0, []
        lowest, (foot, top) = p["band"]["z"][1], sorted(b["z"])
        for m in uprights:
            places = self.twin.s(m - j["wide"] / 2, m + j["wide"] / 2)
            for what, low, high in (("grey", lowest, foot), ("wall", foot + b["tall"], top),
                                    ("wall", top + b["tall"], p["z"][1] - 0.2)):  # fmt: skip
                if what == "wall" or m < seen:
                    body.patch(side, places, (low + 0.02, high - 0.02), j["deep"], what)
        w = p["window"]
        edges = [0.03, long - 0.03]
        if side in ("east", "west"):  # a joint stops at the bands of the bays
            edges += [c + k * (w["half"] + e * w["side"]) for c in p["bay"]["columns"]
                      for k in (-1, 1) for e in (0, 1)]  # fmt: skip
            level = self.twin.s
        else:  # and at the band round the stair window
            strip = p["end"]["strip"]["at"]
            edges += [strip[0] - w["side"], strip[1] + w["side"]]
            level = self.twin.u
        edges.sort()
        for z in j["z"]:
            for i, (a, c) in enumerate(pairwise(edges)):
                on_band = i % 2 == 1
                if side in ("east", "west") or not on_band:
                    d = j["deep"] - (w["proud"] if on_band else 0.0)
                    places = level(a, c)
                    body.patch(side, places, (z - j["wide"] / 2, z + j["wide"] / 2), d, "wall")

    def front(self):
        p, b, far = self.p, self.p["base"], self.far
        self.rows(self.body, "east")
        self.joints(self.body, "east")
        self.low(self.body, "east", "front", [*b[far], *(b["louvre"] if far == "south" else [])])
        seen = [c for c in b["plaque"]["plaques"] if far == "south" or c < max(b["north"]) + 0.1]
        self.plaques(self.body, "east", [*seen, *([p["columns"][0]] if far == "north" else [])])
        if far == "south":
            self.front_door()

    def front_door(self):
        """The glazed door at the south wing's inner end: a light beside a leaf."""
        d, g = self.p["base"]["door"], self.p["door"]
        w = {**self.p["window"], "trim": self.p["base"]["trim"]}
        places, z = self.twin.s(*d["at"]), d["z"]
        framed.surround(self.body, "east", places, z, w, foot=0.0)
        self.body.window("east", places, z, w, [d["post"]], d["rails"])
        leaf = self.twin.s(d["post"] + 0.02, d["at"][1] - 0.04)
        edges = [z[0] + 0.2, *d["rails"], z[1] - 0.1]
        lights = [(low + 0.03, high - 0.03) for low, high in pairwise(edges)]
        self.body.leaf("east", leaf, (z[0] + 0.02, z[1] - 0.05), self.leaf_of(g, "bronze"), lights)
        self.gap("band", "front", places[0] - w["side"], places[1] + w["side"])
        self.lit.append(("front", sum(d["at"]) / 2, z[1]))

    def leaf_of(self, g, what):
        return {
            "back": self.p["window"]["back"],
            "step": -0.02,
            "leaf": what,
            "stile": g["stile"],
            "deep": g["deep"],
            "pane": "glass",
        }

    # the end wall

    def end(self):
        e, body, side = self.p["end"], self.body, self.far
        strip, top, w = e["strip"], e["top"], self.p["window"]
        places = self.twin.u(*strip["at"])
        framed.surround(body, side, places, strip["z"], w)
        rails = [r for r in self.levels() if strip["z"][0] + 0.2 < r < strip["z"][1] - 0.2]
        body.window(side, places, strip["z"], w, [sum(places) / 2], rails)
        framed.window(body, side, self.twin.u(*top["at"]), top["z"], w)
        self.gap("belt", "end", strip["at"][0] - w["side"], strip["at"][1] + w["side"])
        self.joints(body, side)
        for name, leaves in (("double", 2), ("single", 1)):
            self.end_door(e[side][name], leaves)
        if "vent" in e[side]:
            v = e[side]["vent"]
            body.patch(side, self.twin.u(*v["at"]), v["z"], -0.03, "bronze")

    def levels(self):
        """Where the bars of the tall windows lie: at every storey as in its windows, and one
        midway between."""
        t = self.p["window"]["tall"]
        rows = [z + k * t for z in self.p["rows"] for k in (-1, -1 / 3, 1 / 3, 1)]
        heads = sorted(self.p["rows"])
        between = [(a + b) / 2 for a, b in zip(heads, heads[1:], strict=False)]
        return sorted([*rows, *between])

    def end_door(self, d, leaves):
        g, side = self.p["door"], self.far
        w = {**self.p["window"], "trim": self.p["base"]["trim"]}
        (u0, u1), z = d["at"], d["z"]
        places = self.twin.u(u0, u1)
        framed.surround(self.body, side, places, z, w, foot=0.0)
        self.body.patch(side, places, z, g["back"], "bronze")
        f = g["frame"]
        wide = (u1 - u0 - 2 * f) / leaves
        for i in range(leaves):
            a = u0 + f + i * wide
            leaf = self.twin.u(a + 0.004, a + wide - 0.004)
            self.body.patch(side, leaf, (z[0] + 0.02, z[1] - f), g["back"] + g["step"], "door")
            # a narrow light on the lock's side, and the pull under it
            lock, way = (a + wide, -1) if i == 0 else (a, 1)
            (near, far), (low, high) = g["light"]["at"], g["light"]["z"]
            places = self.twin.u(lock + way * near, lock + way * far)
            deep = g["back"] + g["step"] + g["deep"]
            self.body.patch(side, places, (z[0] + low, z[0] + high), deep, "glass")
            low, high = g["pull"]["z"]
            places = self.twin.u(lock + way * 0.06, lock + way * 0.13)
            self.body.patch(side, places, (z[0] + low, z[0] + high), g["back"] - 0.01, "steel")
        self.gap("band", "end", u0 - w["side"], u1 + w["side"])
        self.lit.append(("end", (u0 + u1) / 2, z[1]))

    # the rear wall

    def rear(self):
        self.rows(self.wall, "west")
        self.joints(self.wall, "west")
        if self.twin.north:  # behind the south wing the ground stands as high as the grey storey
            columns = self.p["columns"]
            self.low(self.wall, "west", "rear", columns)
            self.plaques(self.wall, "west", columns)

    def back_wall(self):
        made, p = self.wall.faces("wall", "wall"), self.p
        # a core behind the upright seam between the photographed part of the end wall and this one
        split = p["deep"] - p["rear"]
        core = blocks.box(self.twin.s(0.02, 0.3), self.twin.u(split - 0.1, split + 0.1),
                          (p["z"][0] + 0.05, p["z"][1] - 0.05))  # fmt: skip
        return [
            *made.items(),
            ("wall", core),
            ("trim", self.bands("rear")),
            ("wall", self.belts("rear")),
            *self.bay(True),
        ]

    # what runs round

    def _round(self, kind, z, tall, out, rear):
        """A band round the front and the end wall, or along the rear, without its gaps."""
        p = self.p
        s0, s1, u0, u1 = 0.0, p["wing"], 0.0, p["deep"]
        ring = [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]  # front, inner end, rear, end wall
        gaps = [(0, s1 - 0.02, s1), (1, 0.0, u1), *self.gaps[kind]]
        # what runs round the front and the end turns the rear corner and meets the rear's there
        gaps += [(0, 0.0, s1), (2, s1 - 0.02, s1), (3, 0.0, u1)] if rear else [(2, 0.0, s1 - 0.02)]
        if self.twin.north and not rear and (kind == "band" or z < p["grey"]):
            gaps.append((0, p["base"]["seen"], s1))  # behind the low wing
        shape = [(-0.05, z), (out, z), (out, z + tall), (-0.05, z + tall)]
        keep = _joined([g for g in gaps if g[2] - g[1] > 0.01])
        return [self.twin.ring(f) for f in course(ring, shape, keep)]

    def bands(self, side=None):
        b = self.p["band"]
        if side == "rear" and not self.twin.north:
            return []
        z0, z1 = b["z"]
        return self._round("band", z0, z1 - z0, b["out"], side == "rear")

    def belts(self, side=None):
        b = self.p["belt"]
        return [
            f for z in b["z"] for f in self._round("belt", z, b["tall"], b["out"], side == "rear")
        ]

    def lamps(self):
        """The flat lamps over the doors, and the white box near the front one."""
        g, white, opal = self.p["lamps"], [], []
        for where, c, z in self.lit:
            low, h = z + g["over"], g["wide"] / 2
            if where == "front":
                s, u = self.twin.s(c - h, c + h), self.twin.u(-g["out"], 0.05)
                lens = self.twin.s(c - h + 0.03, c + h - 0.03), self.twin.u(-g["out"] + 0.03, 0.0)
            else:
                s, u = self.twin.s(-g["out"], 0.05), self.twin.u(c - h, c + h)
                lens = self.twin.s(-g["out"] + 0.03, 0.0), self.twin.u(c - h + 0.03, c + h - 0.03)
            white += blocks.box(s, u, (low, low + g["tall"]))
            opal += blocks.box(*lens, (low - 0.03, low + 0.02))
        if not self.twin.north:  # a white box on the wall beside the front door
            n = self.p["box"]
            white += blocks.box(n["s"], (-n["out"], 0.05), n["z"])
        return [("vent", white), ("opal", opal)]

    def fixtures(self):
        """The small things on the walls: a camera's dome over a window of each bay, and at the
        south wing's front a bell, a lamp and outlets."""
        n, out = self.p["fixtures"], {"vent": [], "bronze": [], "alarm": []}
        (c, z), r = n["dome"], 0.17
        (s,), (u,) = self.twin.s(c), self.twin.u(0.0)
        skin, ends = blocks.turned((s, u - 0.15), [(0.05, z - 0.13), (0.13, z - 0.08), (r, z),
                                                  (r, z + 0.05), (0.05, z + 0.09)], 12)  # fmt: skip
        out["vent"] += [*skin, *ends, *blocks.box((s - 0.05, s + 0.05), (u - 0.15, u + 0.03),
                                                  (z + 0.02, z + 0.08))]  # fmt: skip
        if not self.twin.north:
            for what, half, deep, places, z in n["boxes"]:
                for s in places:
                    out[what] += blocks.box((s - half, s + half), (-deep, 0.05), z)
        return [(key, faces) for key, faces in out.items() if faces]

    # the bays

    def bay(self, rear=False):
        """The wall of a bay over the eave: a slab with a low gable, its coping and its louvre."""
        p, b, v = self.p, self.p["bay"], self.p["bay"]["louvre"]
        (s0, s1), (side, crown), foot = b["at"], b["top"], self.p["z"][1]
        a0, a1 = self.twin.s(s0, s1)
        if rear:
            line, a0, a1 = Line((0, self.twin.u(self.p["deep"])[0]), 180), -a1, -a0
        else:
            line = Line((0, self.twin.u(0)[0]), 0)
        m = (a0 + a1) / 2
        edge = [(a0, foot), (a1, foot), (a1, side), (m, crown), (a0, side)]
        outer, inner = (arc((m, v["z"]), r, 0, 360, 40)[:-1] for r in (v["ring"], v["hole"]))
        pieces = [Piece(r, 0.0, "wall") for r in around(edge, [outer])]
        pieces += [Piece(r, -v["out"], "trim") for r in around(outer, [inner])]
        pieces.append(Piece(inner, v["deep"], "bronze", "trim"))
        made = patchwork.skin(line, pieces, b["back"])
        c = b["coping"]
        o, t = c["out"], c["tall"]
        shape = [(-o, -0.02), (b["back"] + o, -0.02), (b["back"] + o, t), (-o, t)]
        path = [(a0 - o, side), (m, crown), (a1 + o, side)]
        cap = moulding.along(line, path, shape)
        # a core behind the seam between the wing's top and the slab, so that no light comes through
        u = self.twin.u(p["deep"] - 0.3, p["deep"] - 0.02) if rear else self.twin.u(0.02, 0.3)
        ends = self.twin.s(s0 + 0.03, s1 - 0.03)
        core = blocks.box(ends, u, (foot - 0.08, foot + 0.08))
        return [*made.items(), ("wall", core), ("white", cap), ("bronze", self._slats(line, m, v))]

    @staticmethod
    def _slats(line, m, v):
        faces, r = [], v["hole"] - 0.005
        pitch = 2 * v["hole"] / v["slats"]
        for i in range(v["slats"]):
            z = v["z"] - v["hole"] + (i + 0.5) * pitch
            half = math.sqrt(max(r * r - (abs(z - v["z"]) + 0.03) ** 2, 0.0))
            if half < 0.05:
                continue
            ring = [(-0.05, z - 0.03), (-0.035, z - 0.03), (-0.1, z + 0.03), (-0.115, z + 0.03)]
            faces += lowroof.bracket(line, m, 2 * half, ring)
        return faces


def _between(columns):
    """The middles between neighbouring columns of windows."""
    return [(a + b) / 2 for a, b in pairwise(columns)]


def _joined(gaps):
    """Gaps (side, from, to) that touch or overlap taken as one."""
    out = []
    for k, a, b in sorted(gaps):
        if out and out[-1][0] == k and a <= out[-1][2] + 0.02:
            out[-1] = (k, out[-1][1], max(b, out[-1][2]))
        else:
            out.append((k, a, b))
    return out
