"""One block of Dinallo Heights: a flat-roofed wing of white stucco on a tan base, its rows of
windows, raised bays, strings, water table, flat eave and parapet. The four halls repeat one
design, and the links between them and the tower are made of the same members; a plan file for each
gives the outline, the columns and which window stands where. Pure.

The frame of a block: s runs along it and u into it from its first long wall.
"""

import math
from itertools import pairwise

from facade import blocks, relief, sashes
from facade.masonry import block
from facade.outline import Outline
from facade.relief import Patch

from . import lamps, letters
from .panes import half_round, level, muntins, upright

LINE = 0.003  # m: how far a score line in the stucco, a thin dark bar, stands before the wall


def parts(plan):
    wing = Wing(plan)
    out = [
        ("_walls", wing.shell(), []),
        ("_mouldings", [m for m in (("wall", wing.trim), ("tan", wing.tan)) if m[1]], []),
        ("_eave", wing.top(), []),
    ]
    if plan.get("name_on_wall"):
        out.append(("_name", [("letter", wing.name())], []))
    if "on_walls" in plan:
        out.append(("_on_the_walls", wing.on_walls(), []))
    if wing.unseen:
        out.append(("_court_windows_UNVERIFIED", [*wing.unseen.items()], []))
    return toned(plan, [part for part in out if part[1]])


def toned(plan, parts):
    """The parts in the tones of this block: `tones` names the stucco that stands for another."""
    tones = plan.get("tones", {})
    return [(at, [(tones.get(key, key), faces) for key, faces in p], r) for at, p, r in parts]


def shorter(p, q, by=0.02):
    """The end `q` of the line from p, drawn back a little: a strip in another ends inside it."""
    k = 1 - by / math.dist(p, q)
    return p[0] + k * (q[0] - p[0]), p[1] + k * (q[1] - p[1])


def clipped(face):
    """A face without the points where its edge turns straight back on itself, as it does where a
    parapet ends at a side that is open to the next roof."""
    out = []
    for p, q, v in zip([face[-1], *face[:-1]], face, [*face[1:], face[0]], strict=True):
        a, b = math.dist(p, q), math.dist(q, v)
        if min(a, b) < 1e-6 or abs(a - b) + 1e-6 < math.dist(p, v):
            out.append(q)
    return out


class Wing:
    def __init__(self, plan):
        self.p, self.g, self.unseen = plan, plan["window"], {}
        names = {name: k for k, name in enumerate(plan["sides"]) if name}
        self.body = Outline(plan["ring"], (plan["foot"], plan["top"]), names)
        self.trim, self.tan, self.bars, self.scores = [], [], [], {}
        for side, wall in plan["walls"].items():
            self.wall(side, wall)
        for run in plan["runs"]:
            path = run["path"] if run.get("straight") else self.jogged(run["path"])
            band = blocks.strip(path, run["profile"])
            (self.tan if run.get("tan") else self.trim).extend(band)

    def shell(self):
        p = self.p
        faces = self.body.faces("wall", p.get("cover", "roof"), p["parapet"]["wide"], p["roof"])
        if "paths" in p["parapet"]:
            faces["wall"] = [clipped(f) for f in faces["wall"]]
        for more in ({self.g["frame"]: self.bars} if self.bars else {}, self.scores):
            faces = relief.merged(faces, more)
        return [*faces.items()]

    # a wall and its windows

    def place(self, side, v):
        """Where a value of the frame lies along a side."""
        return self.body.a(side, v, v)[0]

    def patch(self, side, *a_z_d_what):
        self.body.patches.setdefault(side, []).append(Patch(*a_z_d_what))

    def wall(self, side, w):
        """The colours, joints, raised bays and windows of one side, from the ground of the relief
        up: a later patch lies over an earlier one. `scores` are upright lines at the edges of the
        windows and halfway between them, `strokes` level ones beside their sills."""
        _, long = blocks.side(self.p["ring"], self.p["sides"].index(side))
        if "tan" in w:
            left, right = self.met(side, w["tan"])
            self.patch(side, left, long - right, self.p["foot"], w["tan"], 0.0, "tan")
        half, bay = self.g["joint"] / 2, self.p.get("bay", {}) | w.get("bay", {})
        for z in w.get("grooves", ()):
            self.patch(side, 0.02, long - 0.02, z - half, z + half, 0.0, "tan_joint")
        for z in w.get("levels", ()):
            self.patch(side, 0.02, long - 0.02, z - half, z + half, 0.0, "joint")
        raised = [self.place(side, w["columns"][k]) for k in w.get("bays", ())]
        for a in raised:
            self.bay(side, a, bay)
        for at0, at1, z0, z1, d, what in w.get("fields", ()):
            self.patch(side, *self.body.a(side, at0, at1), z0, z1, d, what)
        rows = [(row["z"], self.row(side, w, row)) for row in w["rows"]]
        if w.get("muntins", True):
            self.bars += muntins(self.body.line(side), rows, self.g)
        for score in w.get("scores", ()):
            for v in score["at"]:
                bar = upright(
                    self.body.line(side), self.place(side, v), half, score["z"], 0.0, LINE
                )
                self.scores.setdefault(score["what"], []).extend(bar)
        for one in w.get("strokes", ()):
            for v0, v1 in one["spans"]:
                span = self.body.a(side, v0, v1)
                bar = level(self.body.line(side), span, one["z"], half, 0.0, LINE)
                self.scores.setdefault(one["what"], []).extend(bar)
        for one in w.get("half_rounds", ()):
            self.bars += half_round(self.body, side, one, self.g)

    def met(self, side, tan):
        """How far the tan stops before the two ends of a side: it runs up to a corner where the
        next side is as tan, or bare, so that both have the same points there."""
        order, n = self.p["sides"], len(self.p["sides"])
        near = (self.p["walls"].get(order[(order.index(side) + k) % n]) for k in (-1, 1))
        return [0.0 if w is None or w.get("tan") == tan else 0.02 for w in near]

    def bay(self, side, a, n):
        """A strip that stands out over all storeys above the water table, its field a little back,
        with a moulding under each window."""
        (z0, z1), top = n["z"], n["field_top"]
        self.patch(side, a - n["half"], a + n["half"], z0, z1, -n["out"], "wall")
        self.patch(side, a - n["field"], a + n["field"], z0, top, n["back"] - n["out"], "wall")
        line, w = self.body.line(side), n["half"] + n["longer"]
        for z in n["mouldings"]:
            profile = [(o, z + h) for o, h in n["moulding"]]
            self.trim += blocks.strip([line.at(a - w), line.at(a + w)], profile)

    def dress(self, side, openings, z, n):
        """What the field of a raised bay has round its window: the sill, and score lines that part
        off the lintel over it and the panels above and below."""
        line, d, f = self.body.line(side), n["back"] - n["out"], n["field"]
        a0, a1 = openings[0][0][0], openings[-1][0][1]
        a, (tall, out) = (a0 + a1) / 2, n["sill"]
        lintel = z[1] + n["lintel"]
        over = min(m for m in (*n["mouldings"], n["string"], n["field_top"]) if m > z[1])
        foot = z[0] - 0.03  # a little under the opening, whose reveal ends at its foot
        strokes = [(a - f, a + f, lintel), (a - f, a0, z[1] + 0.02), (a1, a + f, z[1] + 0.02)]
        bars = [(v, (lintel, over + 0.01)) for v in (a0, a, a1)]
        if z[0] - n["z"][0] > 0.3:  # else the window stands on the water table
            sill = (a0 - 0.03, a1 + 0.03), (d - out, d + 0.02), (z[0] - tall, foot + 0.015)
            self.trim += block(line, *sill)
            for h in (foot, z[0] - tall):
                strokes += [(a - f, a0, h), (a1, a + f, h)]
            bars += [(v, (z[0] - 0.65, z[0] - tall)) for v in (a0, a - 0.07, a + 0.07, a1)]
        half, lines = self.g["joint"] / 2, self.scores.setdefault("joint", [])
        for v0, v1, h in strokes:
            lines += level(line, (v0, v1), h, half, d, LINE)
        for v, h in bars:
            lines += upright(line, v, half, h, d, LINE)

    def framed(self, side, openings, z, g):
        """The surround and the sill of a window that stands before a wall with no opening."""
        line, (wide, _), (tall, out, longer) = self.body.line(side), g["surround"], g["sill"]
        a0, a1 = openings[0][0][0], openings[-1][0][1]
        faces = self.unseen.setdefault("wall", [])
        faces += block(line, (a0 - wide, a1 + wide), (-0.015, 0.05), (z[0], z[1] + wide))
        faces += block(line, (a0 - longer, a1 + longer), (-out, 0.05), (z[0] - tall, z[0]))

    def row(self, side, w, row):
        """One storey's windows, as [(openings, how far the wall there stands back), ...]. `band`
        is a sill that runs on under several windows, or, empty, a string that serves as one."""
        placed = []
        band, g = row.get("band"), self.g | row.get("unit", {})
        for a0, a1 in band["a"] if band else ():
            a0, a1 = self.body.a(side, a0, a1)
            self.patch(side, a0, a1, *band["z"], -band["out"], "wall")
        for k, (v, kind) in enumerate(zip(w["columns"], row["kinds"], strict=True)):
            if kind == ".":
                continue
            openings = sashes.lights(kind, self.place(side, v), g["kinds"])
            if w.get("inferred"):
                made = sashes.proud(self.body.line(side), openings, row["z"], g)
                for key, faces in made.items():
                    self.unseen.setdefault(key, []).extend(faces)
                self.framed(side, openings, row["z"], g)
                continue
            raised = k in w.get("bays", ()) and not row.get("base")
            face = self.p["bay"]["back"] - self.p["bay"]["out"] if raised else 0.0
            served = band and (not band["a"] or any(a0 < v < a1 for a0, a1 in band["a"]))
            look = {"trim": not raised, "sill": not (served or row.get("base"))}
            look["what"] = "tan" if row.get("base") else "wall"
            found = self.body.patches.setdefault(side, [])
            if "apron" in row:
                found += self.apron(openings, row, g)
            if raised:  # its window stands deep behind the field
                self.dress(side, openings, row["z"], self.p["bay"] | w.get("bay", {}))
                face += self.p["bay"]["recess"] - g["back"]
            found += sashes.patches(openings, row["z"], g, face, **look)
            placed.append((openings, face))
        return placed

    @staticmethod
    def apron(openings, row, g):
        """The surround's legs run down past the sill round a panel. `apron` has the heights of
        their foot and of the panel's: with the panel higher, a rail joins the legs."""
        (a0, a1), (wide, proud) = (openings[0][0][0], openings[-1][0][1]), g["surround"]
        foot, low = row["apron"]
        z = row["z"][0]
        return [
            Patch(a0 - wide, a1 + wide, foot, z, -proud, "wall"),
            Patch(a0, a1, low, z, 0.0, "wall"),
        ]

    # what runs along the walls

    def jogged(self, path):
        """The path with its steps round the raised bays of the walls that it runs along."""
        out, bay = [path[0]], self.p.get("bay")
        for p, q in pairwise(path):
            long, found = math.dist(p, q), []
            for side, w in self.p["walls"].items():
                line = self.body.line(side)
                (a0, d0), (a1, d1) = line.reach(p), line.reach(q)
                if abs(d0) > 1e-6 or abs(d1) > 1e-6 or a1 < a0:
                    continue
                for k in w.get("bays", ()):
                    a = self.place(side, w["columns"][k])
                    for e, d in ((-1, 0), (-1, 1), (1, 1), (1, 0)):
                        found.append(line.at(a + e * bay["half"], -d * bay["out"]))
            inside = [v for v in found if math.dist(p, v) < long and math.dist(q, v) < long]
            out += [*sorted(inside, key=lambda v: self.order(p, q, v)), q]
        return out

    @staticmethod
    def order(p, q, v):
        return (v[0] - p[0]) * (q[0] - p[0]) + (v[1] - p[1]) * (q[1] - p[1])

    def top(self):
        """The parapet's cap, and on the halls the flat slab round the wing."""
        cap = [("coping", self.cap(self.p["ring"], self.p["parapet"]))]
        return [*self.eave(self.p["eave"]), *cap] if "eave" in self.p else cap

    @staticmethod
    def cap(ring, p):
        """All round, or along the `paths` that leave out where the roof runs on into another."""
        if "paths" not in p:
            return blocks.loop(ring, p["cap"])
        return [f for path in p["paths"] for f in blocks.strip(path, p["cap"])]

    @staticmethod
    def eave(e):
        """The slab, the stained lower edge under its lip and the joints of its soffit."""
        joints, (o0, o1), half = [], e["joints"]["out"], e["joints"]["wide"] / 2
        for p, q in pairwise(e["path"]):
            long, z = math.dist(p, q), e["joints"]["z"]
            count = round(long / e["joints"]["step"])
            line = blocks.side([p, q], 0)[0]
            for k in range(1, count):
                a = k * long / count
                ring = [
                    line.at(a + x, -o)
                    for x, o in ((-half, o1), (half, o1), (half, o0), (-half, o0))
                ]
                joints += [*blocks.shell(ring, z, z + 0.03)["wall"], [(*v, z + 0.03) for v in ring]]
        inner = [shorter(*e["path"][1::-1]), *e["path"][1:-1], shorter(*e["path"][-2:])]
        return [
            ("eave", blocks.strip(e["path"], e["profile"])),
            ("stain", blocks.strip(inner, e["edge"])),
            ("joint", joints),
        ]

    def on_walls(self):
        """The lamps and boxes on the walls."""
        out = []
        for one in self.p["on_walls"]:
            line, a = self.body.line(one["side"]), self.place(one["side"], one["at"])
            if one["is"] == "dome":
                out += lamps.dome(line, a, one["z"])
            elif one["is"] == "lantern":
                out += lamps.lantern(line, a, one["z"])
            else:
                out += lamps.box(line, a, one["z"], one["wide"], one["out"], one["is"])
        return out

    def name(self):
        n = self.p["name_on_wall"]
        line = self.body.line(n["side"])
        a = self.body.a(n["side"], *n["at"])
        return letters.word(line, a, n["z"], (-0.005, 0.035), n["text"])
