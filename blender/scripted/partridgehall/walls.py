"""The four walls of Partridge Hall as one closed body with all windows and doors, and the
mouldings on it. Pure; every number stands in walls.json."""

import math
from itertools import pairwise

from facade.blocks import strip
from facade.mass import Mass
from facade.outline import Outline, course
from facade.patchwork import Piece, around, box

from . import leanto, lights


def parts(plan):
    work = Walls(plan)
    work.long_fronts()
    work.south_ground()
    for side in ("east_s", "east_n", "west_s", "west_n"):
        work.gable(side)
    work.east()
    work.west()
    work.arcade_doors()
    work.porch_doors()
    work.no_slivers()
    trim = work.trim + work.courses()
    return [
        ("_walls", [*work.body.faces("wall", "wall").items()], []),
        ("_mouldings", [("trim", trim), ("cap", work.caps()), ("sheet", work.sheet)], []),
        ("_south_door_lamps", work.door_lamps(), []),
        ("_north_ground_windows_UNVERIFIED", [*work.north_ground().items()], []),
        ("_west_high_windows_UNVERIFIED", [*work.hidden().items()], []),
        ("_south_west_porch_door_UNVERIFIED", [*work.hidden_door().items()], []),
    ]


def leaves(body, side, places, z, posts, d, window, glazed=True):
    """A dark red door frame with a leaf between each two posts, glazed or solid."""
    body.patch(side, places, z, 0.1, "maroon")
    at, h = [places[0] + 0.03, *posts, places[1] - 0.03], d["frame"] / 2
    g = {"back": 0.1, "step": 0.03, "leaf": "maroon", "stile": d["stile"], "deep": 0.02}
    spans = [(z[0] + d["foot"], d["rail"][0]), (d["rail"][1], z[1] - d["head"])] if glazed else []
    for v0, v1 in zip(at, at[1:], strict=False):
        body.leaf(side, (v0 + h, v1 - h), (z[0] + 0.01, z[1] - 0.07),
                  {**g, "pane": window["pane"]}, spans)  # fmt: skip


def joints(b, places, top, h):
    """The joints between the blocks of the base below `top`, each `h` to both sides of its middle:
    (its two ends along the wall, its two heights)."""
    (a0, a1), courses = places, [z for z in b["courses"] if z < top - 0.05]
    out = [((a0, a1), (z - h, z + h)) for z in courses]
    levels = [courses[0] - 0.3, *courses, top]
    for k, (low, high) in enumerate(zip(levels, levels[1:], strict=False)):
        v = a0 + b["block"] * (0.5 if k % 2 else 1)
        while v < a1 - 0.2:
            out.append(((v - h, v + h), (low + h, high - h)))
            v += b["block"]
    return out


class Walls:
    def __init__(self, plan):
        self.p, self.trim, self.low_caps, self.sheet = plan, [], [], []
        self.gaps, self.unseen = {"cap": [], "string": []}, []
        self.body = Outline(plan["ring"], plan["z"], plan["sides"])
        self.g = plan["window"]
        for side in plan["sides"]:
            self.base(side)

    # small things on any wall

    def ends(self, side):
        k = self.body.names[side]
        ring = self.body.ring
        p, q = ring[k], ring[(k + 1) % len(ring)]
        i = 0 if p[1] == q[1] else 1
        return sorted((p[i], q[i]))

    def base(self, side):
        """The blocks under the cap with their joints, every second course shifted by half."""
        b, (v0, v1), z0 = self.p["base"], self.ends(side), self.p["z"][0]
        self.body.patch(side, (v0, v1), (z0, b["top"]), 0.0, "stone")
        h, e = b["joint"] / 2, 0.006
        spans, n = [(v0 + 0.02, v1 - 0.02)], self.p["gable"]
        if side.startswith(("east_", "west_")):  # clear of the panel with the arch
            s, w = n["middles"][0 if side.endswith("s") else 1], n["arch"]["cut"]
            spans = [(v0 + 0.02, s - w - e), (s + w + e, v1 - 0.02)]
        for span in spans:
            for places, z in joints(b, span, b["top"], h):
                self.body.patch(side, places, z, b["deep"], "joint")

    def no_slivers(self):
        """No upright joint stands within a few centimetres of an opening in the base."""
        for side, patches in self.body.patches.items():
            ends = [v for k, *gap in self.gaps["cap"] if k == self.body.names[side] for v in gap]
            self.body.patches[side] = [
                p
                for p in patches
                if p.what != "joint"
                or p.a[1] - p.a[0] > 0.1
                or all(abs(sum(p.a) / 2 - v) > 0.06 for v in ends)
            ]

    def rail(self, side, places, z, out, what=None):
        """A straight moulding with a small step under its top, `out` proud of the wall."""
        line, (a0, a1), (z0, z1) = self.body.line(side), self.body.a(side, *places), z
        ledge = z0 + 0.45 * (z1 - z0)
        profile = [(-0.05, z0), (0.45 * out, z0), (out, ledge), (out, z1), (-0.05, z1)]
        faces = strip([line.at(a0), line.at(a1)], profile)
        (self.trim if what is None else what).extend(faces)

    def gap(self, kind, side, *places):
        """A moulding round the building stops a little short of what interrupts it."""
        a0, a1 = self.body.a(side, *places)
        self.gaps[kind].append((self.body.names[side], a0 - 0.03, a1 + 0.03))

    def window(self, side, c, half, z, posts=(), rails=(), d=0.0, surround=True, foot=0.0):
        """A window about `c` with a flat raised surround on its sides and over it, which reaches
        `foot` below it."""
        s, body = self.p["surround"], self.body
        if surround:
            w = half + s["wide"]
            body.patch(side, (c - w, c + w), (z[0] - foot, z[1] + s["wide"]), d - s["out"], "wall")
        g = {**self.g, "back": self.g["back"] + d}
        body.window(side, (c - half, c + half), z, g, [c + p for p in posts], rails)

    def sill(self, side, c, half, z, what=None):
        s = self.p["sill"]
        w = half + s["over"]
        top = z - 0.016 if what is None else z - s["sheet"]
        self.rail(side, (c - w, c + w), (z - s["tall"], top), s["out"], what)

    # the long fronts to the south and the north

    def long_fronts(self):
        n = self.p["long"]
        half, top = n["half"], n["top"]
        for front in ("south", "north"):
            for end, at in n["pavilions"].items():
                side = f"{front}_{end[0]}"
                for u in at:
                    self.bay(side, u)
            for u in n["centre"]:
                for z in n["rows"]:
                    self.window(front, u, half, z, (0.0,))
                    self.sill(front, u, half, z[0])
            v0, v1 = self.ends(front)
            self.body.patches[front].insert(0, self.groove(front, (v0 + 0.01, v1 - 0.01)))
            for side, at in ((front, n["centre"]), *self.bays(front)):
                for u in at:
                    self.window(side, u, top["half"], top["z"], foot=0.03)
                    w = half + self.p["surround"]["wide"]
                    if front == "north":
                        self.gap("cap", side, u - w, u + w)
                        self.unseen.append((side, (u - w, u + w), u))
                        z = n["ground"][0] - 0.03, n["ground"][1] + self.p["surround"]["wide"]
                        self.body.patch(side, (u - w, u + w), z, n["unseen"], "wall")
                    elif side != front:
                        self.window(side, u, half, n["ground"], (0.0,), foot=0.0)
                        self.gap("cap", side, u - w, u + w)
            self.cornice(front)

    def north_ground(self):
        """The windows on the ground floor to the north, where no photograph shows the wall: each in
        a gap left for it."""
        n, out, s = self.p["long"], {}, self.p["surround"]
        g, (z0, z1) = {**self.g, "back": self.g["back"] + s["out"]}, n["ground"]
        for side, at, u in self.unseen:
            face = self.body.ring[self.body.names[side]][0]
            block = Mass((face - n["unseen"], face + s["out"]), at, (z0 - 0.03, z1 + s["wide"]))
            block.window("north", (u - n["half"], u + n["half"]), (z0, z1), g, (u,))
            for key, faces in block.faces("wall", "wall").items():
                out.setdefault(key, []).extend(faces)
        return out

    def bays(self, front):
        return [(f"{front}_{end[0]}", at) for end, at in self.p["long"]["pavilions"].items()]

    def groove(self, side, places):
        z, e = self.p["long"]["joint"], 0.007
        body = self.body
        body.patch(side, places, (z - e, z + e), 0.01, "wall")
        return body.patches[side].pop()

    def bay(self, side, u):
        """The windows of floors 2 and 3 one over the other in a shallow panel."""
        n = self.p["long"]
        b, half = n["bay"], n["half"]
        self.body.patch(side, (u - b["half"], u + b["half"]), b["z"], b["back"], "wall")
        w, z0, z1 = b["frame"]
        self.body.patch(side, (u - w, u + w), (z0, z1), 0.0, "wall")
        f, f0, f1 = b["field"]
        self.field(side, (u - f, u + f), (f0, f1), b["inner"])
        for z in n["rows"]:
            self.window(side, u, half, z, (0.0,), surround=False)
            self.sill(side, u, w - self.p["sill"]["over"] + 0.02, z[0])
        self.rail(side, (u - w + 0.02, u + w - 0.02), b["lintel"], 0.03)
        for z in (b["head"], b["foot"]):
            self.rail(side, (u - b["half"], u + b["half"]), z, b["out"][z is b["foot"]])

    def field(self, side, places, z, inner):
        """A sunk field with a raised middle."""
        self.body.patch(side, places, z, 0.03, "wall")
        (v0, v1), (z0, z1) = places, z
        within = (v0 + inner, v1 - inner), (z0 + inner, z1 - inner)
        self.body.patch(side, *within, 0.008, "wall")

    def cornice(self, side):
        z, line = self.p["cornice"], self.body.line(side)
        a0, a1 = self.body.a(side, *self.ends(side))
        profile = [(-0.05, z), (0.008, z), (0.05, z + 0.06), (0.05, z + 0.16), (0.034, z + 0.18),
                   (0.06, 154.13), (-0.05, 154.13)]  # fmt: skip
        self.trim += strip([line.at(a0), line.at(a1)], profile)

    def south_ground(self):
        n = self.p["south_ground"]
        for door in n["doors"]:
            u0, u1 = door["u"]
            self.door("south", (u0, u1), n["door_z"], [(u0 + u1) / 2], glazed=False)
        for u0, u1 in n["wide"]:
            c, half = (u0 + u1) / 2, (u1 - u0) / 2
            self.window("south", c, half, n["wide_z"], (-half / 3, half / 3))
            w = self.p["surround"]["wide"]
            self.gap("cap", "south", u0 - w, u1 + w)

    def door_lamps(self):
        """A small dark lamp with a light under it over each door to the south."""
        n, line, iron, opal = self.p["south_ground"], self.body.line("south"), [], []
        z, half = n["lamp"]["z"], n["lamp"]["half"]
        for door in n["doors"]:
            a = sum(self.body.a("south", *door["u"])) / 2
            iron += leanto.box_on(line, a, z, half, 0.12)
            opal += leanto.box_on(line, a, z - half[1] - 0.02, (half[0] - 0.03, 0.02), 0.1)
        return [("iron", iron), ("opal", opal)]

    def door(self, side, places, z, posts=(), glazed=True):
        leaves(self.body, side, places, z, posts, self.p["door"], self.g, glazed)
        self.gap("cap", side, *places)

    # the pavilions' fronts to the east and the west

    def gable(self, side):
        n = self.p["gable"]
        s = n["middles"][0 if side.endswith("s") else 1]
        self.top_window(side, s, n["top"])
        self.pairs(side, s, n["panel"], n["pair"])
        self.ground_arch(side, s, n["arch"])

    def top_window(self, side, s, t):
        """The arched window of two lights in its raised surround with an ear on each side."""
        m, d, r = self.body.a(side, s)[0], t["out"], t["ring"]
        w, foot, (ear, e0, e1) = t["half"], t["foot"], t["ear"]
        ring = lights.cell(-r, r, e1, math.inf, r, t["z"])  # the arc over the ears
        x = max(p[0] for p in ring)
        low = [(-w, foot), (w, foot), (w, e0), (ear, e0), (ear, e1), (x, e1)]
        high = [*ring[2:], (-x, e1), (-ear, e1), (-ear, e0), (-w, e0)]
        outline = lights.moved([*low, *high], m)
        g, i = t["groove"], t["mullion"]
        inner = lights.moved(lights.cell(-g, g, t["sill"] - 0.06, math.inf, g, t["z"]), m)
        arc, glass = (t["radius"], t["z"]), []
        holes = []
        for x in ((-t["radius"], -i), (i, t["radius"])):
            o, made = lights.glazed(m, x, t["sill"], arc, (), [t["bar"]], self.g, 0.06)
            holes.append(o)
            glass += made
        a0, a1, z0, z1 = m - 1.9, m + 1.9, foot - 0.1, 154.05
        pieces = [Piece(p, 0.0, "wall") for p in around(box(a0, a1, z0, z1), [outline])]
        pieces += [Piece(p, -d, "wall") for p in around(outline, [inner])]
        pieces += [Piece(p, -0.02, "wall") for p in around(inner, holes)]
        self.body.panel(side, (s - 1.9, s + 1.9), (z0, z1), pieces + glass)
        self.gap("string", side, s - w, s + w)

    def pairs(self, side, s, n, pair):
        """The pairs of windows of floors 2 and 3 in one tall panel."""
        body, half = self.body, n["half"]
        body.patch(side, (s - half, s + half), n["z"], n["back"], "wall")
        w, z0, z1 = n["frame"]
        body.patch(side, (s - w, s + w), (z0, z1), 0.012, "wall")
        line = n["line"]
        body.patch(side, (s - half, s + half), (line - 0.012, line + 0.012), 0.06, "wall")
        x0, x1 = pair["light"]
        f0, f1, *z = n["field"]
        for k in (-1, 1):
            c = s + k * (x0 + x1) / 2
            for row in pair["rows"]:
                self.window(side, c, (x1 - x0) / 2, row, d=0.03, surround=False)
            self.field(side, sorted((s + k * f0, s + k * f1)), z, n["inner"])
        for z in n["sills"]:
            self.rail(side, (s - w + 0.02, s + w - 0.02), z, 0.05)
        self.rail(side, (s - w + 0.02, s + w - 0.02), n["lintel"], 0.03)
        for z in (n["head"], n["foot"]):
            self.rail(side, (s - half, s + half), z, n["out"][z is n["foot"]])

    def ground_arch(self, side, s, n):
        """The arched recess that stands on the ground, with a window of two lights in it."""
        m, z0, base = self.body.a(side, s)[0], n["foot"], self.p["base"]["top"]
        half, spring, crown, d = n["half"], n["spring"], n["crown"], n["back"]
        wide, high = n["band"]
        opening = lights.arched(m, half, z0, spring, crown)
        upper = [p for p in lights.arched(m, half, base, spring, crown) if p[1] > base]
        outer = lights.arched(m, wide, base, spring, high)
        a0, a1, z1 = m - n["cut"], m + n["cut"], 143.5
        band = [(m + half, base), *outer[1:], outer[0], (m - half, base), *upper[::-1]]
        wall = [(a0, base), (m - wide, base), *outer[:1:-1], (m + wide, base)]
        wall += [(a1, base), (a1, z1), (a0, z1)]
        pieces = [Piece(band, -0.03, "wall"), Piece(wall, 0.0, "wall")]
        for x0, x1 in ((a0, m - half), (m + half, a1)):
            pieces += self.blockwork((x0, x1), (z0, base), 0.0)
        v, sill = n["window"], n["sill"]
        arc, holes = lights.radius(v["half"], v["side"], v["crown"]), []
        for x in ((-v["half"], -v["mullion"]), (v["mullion"], v["half"])):
            o, made = lights.glazed(m, x, sill[1], arc, (), v["bars"], self.g, d + 0.08)
            holes.append(o)
            pieces += made
        plain = [(m - half, sill[0]), (m + half, sill[0]), *(p for p in opening if p[1] > sill[0])]
        pieces += [Piece(p, d, "wall") for p in around(plain, holes)]
        pieces += self.blockwork((m - half, m + half), (z0, sill[0]), d)
        foot = z0 - 0.05
        pieces.append(Piece(box(a0, a1, foot, z0), 0.0, "stone"))
        self.body.panel(side, (s - n["cut"], s + n["cut"]), (foot, z1), pieces)
        self.gap("cap", side, s - half, s + half)
        line = self.body.line(side)
        top = sill[1] - 0.016
        profile = [(-d - 0.02, sill[0]), (0.05 - d, sill[0]), (0.05 - d, top), (-d - 0.02, top)]
        self.low_caps += strip([line.at(m - half), line.at(m + half)], profile)

    def blockwork(self, places, z, d):
        """Blocks of the base as pieces that lie `d` behind the wall's face, row by row."""
        b, (x0, x1), (z0, z1), e, out = self.p["base"], places, z, 0.006, []
        lines = joints(b, (x0 + e, x1 - e), z1 - 0.02, b["joint"] / 2)
        up = sorted({z0, z1, *(v for _, levels in lines for v in levels)})
        for low, high in pairwise(up):
            cuts = [at for at, (v0, v1) in lines if v0 <= low and high <= v1]
            ends = [x0, *(v for at in sorted(cuts) for v in at), x1]
            for k, (v0, v1) in enumerate(pairwise(ends)):
                what, deep = ("joint", d + b["deep"]) if k % 2 else ("stone", d)
                out.append(Piece(box(v0, v1, low, high), deep, what, "stone"))
        return out

    # the middle of the east front, and of the west front

    def east(self):
        n, s, body = self.p["east"], self.p["middle"]["s"], self.body
        for at in n["joints"]:
            body.patch("east", (at - 0.007, at + 0.007), (144.5, 153.3), 0.01, "wall")
        level, (v0, v1) = n["level_joint"], self.ends("east")
        for a, b in ((v0 + 0.01, n["joints"][0]), (n["joints"][1], v1 - 0.01)):
            body.patch("east", (a, b), (level - 0.007, level + 0.007), 0.01, "wall")
        self.bay_and_arch(s, n)
        for at in n["squares"]:
            q = n["square"]
            for z in q["rows"]:
                self.window("east", at, q["half"], z, (0.0,), [sum(z) / 2])
                self.sill("east", at, q["half"], z[0], self.sheet if z is q["rows"][-1] else None)
        for at in n["high"]:
            self.window("east", at, self.p["long"]["top"]["half"], self.p["long"]["top"]["z"],
                        foot=0.03)  # fmt: skip
        self.cornice("east")

    def bay_and_arch(self, s, n):
        """The raised bay with the wide arched window and the small one in its flower."""
        body, b, m = self.body, n["bay"], self.body.a("east", s)[0]
        out = -b["out"]
        body.patch("east", (s - b["half"], s + b["half"]), b["z"], out, "wall")
        self.gap("string", "east", s - b["half"], s + b["half"])
        for k in (-1, 1):
            for x in b["grooves"]:
                v = s + k * x
                body.patch("east", (v - 0.014, v + 0.014), b["groove_z"], 0.0, "wall")
        w = n["arch"]
        arc = lights.radius(w["half"], w["spring"], w["crown"])
        ring, pieces = lights.glazed(
            m, (-w["half"], w["half"]), w["z"], arc, w["posts"], [w["bar"]], self.g, 0.06
        )
        cut = m - 2.38, m + 2.38, w["z"] - 0.1, 151.0
        pieces += [Piece(p, out, "wall") for p in around(box(*cut), [ring])]
        body.panel("east", (s - 2.38, s + 2.38), cut[2:], pieces, out)
        self.rail("east", (s - 2.42, s + 2.42), w["sill"], 0.12)
        low = n["wide"]
        self.rail(
            "east", (s - w["half"] - 0.1, s + w["half"] + 0.1), low["sheet"], 0.07, self.sheet
        )
        self.window("east", s, w["half"], low["z"], low["posts"], d=out, surround=False)
        f = n["flower"]
        ring = lights.flower(m, f["z"], f["square"], f["lobe"], f["chord"])
        window = box(m - f["half"], m + f["half"], f["z"] - f["half"] - 0.03,
                     f["z"] + f["half"] + 0.03)  # fmt: skip
        cut = m - 0.9, m + 0.9, f["z"] - 0.9, f["z"] + 0.9
        pieces = [Piece(p, out, "wall") for p in around(box(*cut), [ring])]
        pieces += [Piece(p, out - f["out"], "wall") for p in around(ring, [window])]
        h, bar = f["half"], self.g["bar"]
        panes = [box(m + x, m + x + h - 1.5 * bar, f["z"] + y, f["z"] + y + h - 1.5 * bar)
                 for x in (bar / 2, bar - h) for y in (bar / 2, bar - h)]  # fmt: skip
        pieces += [Piece(p, 0.05, "maroon") for p in around(window, panes)]
        pieces += [Piece(p, 0.08, "glass") for p in panes]
        body.panel("east", (s - 0.9, s + 0.9), cut[2:], pieces, out)

    def west(self):
        n, q, top = self.p["west"], self.p["east"]["square"], self.p["long"]["top"]
        v0, v1 = self.ends("west")
        self.body.patches["west"].insert(0, self.groove("west", (v0 + 0.01, v1 - 0.01)))
        for s in n["squares"]:
            for z in q["rows"]:
                self.window("west", s, q["half"], z, (0.0,), [sum(z) / 2])
            self.sill("west", s, q["half"], q["rows"][0][0])  # a porch's roof stands at the lower
        for s in n["high"]:
            self.window("west", s, top["half"], top["z"], foot=0.03)
        h = n["hidden"]
        self.body.patch("west", h["s"], h["z"], h["deep"], "wall")
        for z0, z1 in n["louvres"]["z"]:
            s0, s1 = n["louvres"]["s"]
            self.body.patch("west", (s0, s1), (z0, z1), 0.07, "louvre")
            step, wide = (z1 - z0) / 4, (s1 - s0) / 3
            for i in range(3):
                x = s0 + i * wide + 0.05, s0 + (i + 1) * wide - 0.05
                for k in range(3):
                    z = z0 + (k + 0.75) * step
                    self.body.patch("west", x, (z, z + step / 2), 0.04, "louvre")
        self.cornice("west")

    def hidden(self):
        """The part of the west wall whose windows no photograph shows, in a gap left for it."""
        h, top, s = self.p["west"]["hidden"], self.p["long"]["top"], self.p["surround"]
        u = self.p["ring"][12][1]
        block = Mass(h["s"], (u - h["deep"], u), h["z"])
        for c in h["places"]:
            w = top["half"] + s["wide"]
            block.patch("west", (c - w, c + w), (top["z"][0] - 0.02, top["z"][1] + s["wide"]),
                        -s["out"], "wall")  # fmt: skip
            block.window("west", (c - top["half"], c + top["half"]), top["z"], self.g)
        return block.faces("wall", "wall")

    # the doors in the arcade and in the two porches

    def arcade_doors(self):
        n = self.p["arcade_doors"]
        for places in n["singles"]:
            self.door("east", places, n["z"])
        f = n["front"]
        self.door("east", f["s"], f["z"], f["posts"])

    def porch_doors(self):
        """The north porch's doors, and a gap in the wall for the south porch's."""
        n = self.p["porch_doors"]
        self.door("west", n["north"], n["z"], [sum(n["north"]) / 2])
        s, z = self.behind()
        self.body.patch("west", s, z, n["deep"], "wall")
        self.gap("cap", "west", *s)

    def behind(self):
        n = self.p["porch_doors"]
        (s0, s1), (z0, z1) = n["south"], n["z"]
        return (s0 - 0.012, s1 + 0.012), (z0 - 0.1, z1 + 0.012)

    def hidden_door(self):
        """The doors in the south porch, where no photograph looks in: the north ones' twins."""
        n, u = self.p["porch_doors"], self.p["ring"][12][1]
        s, z = self.behind()
        block = Mass(s, (u - n["deep"], u), z)
        leaves(block, "west", n["south"], n["z"], [sum(n["south"]) / 2], self.p["door"], self.g)
        return block.faces("wall", "wall")

    # what runs round the building

    def courses(self):
        b = self.p["string"]
        middle = (b[0] + b[1]) / 2
        profile = [(-0.052, b[0]), (0.03, b[0]), (0.03, middle - 0.02), (0.055, middle),
                   (0.055, b[1]), (-0.052, b[1])]  # fmt: skip
        return course(self.body.ring, profile, self.gaps["string"])

    def caps(self):
        b = self.p["base"]
        (z0, z1), o = b["cap"], b["out"]
        profile = [
            (-0.05, z0),
            (0.6 * o, z0),
            (o, z0 + 0.04),
            (o, z1 - 0.02),
            (0.5 * o, z1),
            (-0.05, z1),
        ]
        return course(self.body.ring, profile, self.gaps["cap"]) + self.low_caps
