"""The three portals of the Feliciano School of Business: a wall with a curved gable before a block
with a flat roof, on stone feet, with a round arch or a quatrefoil, glazed doors, the name in gold
and two lanterns. Pure; the numbers are in portals.json, places count from each portal's middle.
"""

import math

from chapinhall import quatrefoil
from facade import clip, moulding, unseen
from facade.lines import Line
from facade.masonry import block
from facade.mass import upright
from facade.outline import Outline
from facade.patchwork import Piece, around, box, skin
from panzercenter.lantern import lantern

from . import coursing, gable, glazing, lattice, letters, windows

IRON = {"amber": "lamp_glass", "iron": "black", "round iron": "round black"}


def parts(plan):
    return unseen.apart(whole(plan), plan["unseen"])


def whole(plan):
    """The parts before what no photograph shows is taken out of them."""
    out = []
    for p in plan["portals"]:
        made = Portal(plan, p)
        label = "_" + p["name"]
        out.append((label + "_front", made.front(), []))
        out.append((label + "_block", made.block(), []))
        out.append((label + "_copings", [("cap", made.copings())], []))
        if "doors" in p:
            out.append((label + "_doors" + p["doors"].get("mark", ""), made.doors(), []))
        lamps, rods = made.lanterns()
        out.append((label + "_lanterns", lamps, rods))
        if "sign" in p:
            out.append((label + "_letters", [("gold", made.letters())], []))
    return out


class Portal:
    def __init__(self, plan, p):
        self.p, self.n = p, plan
        self.line, self.z0 = Line(*p["line"]), p["foot"]

    def front(self):
        """The gabled wall as one closed slab, its stone feet and what lies in relief on it."""
        p, n, z0 = self.p, self.n, self.z0
        o, low, up = p["opening"], p["base"]["cap"][0] + 0.05, gable.edge(p["gable"])
        relief, inner, cross = gable.medallion(p["medallion"], n["medallion"])
        holes, pieces = [relief], []
        if "r" in o:
            pieces, foot = self.arch(o, low)
        else:
            (a0, a1), head = o["a"], o["head"]
            foot = [(a0, low), (a0, head), (a1, head), (a1, low)]
        h = p["gable"]["half"]
        if "quatrefoil" in p:
            q = n["quatrefoil"]
            wide = quatrefoil.ring(q["at"], q, -q["surround"])
            whole = quatrefoil.ring(q["at"], q)
            holes.append(wide)
            pieces += [Piece(r, -q["out"], "wall") for r in around(wide, [whole])]
            pieces += self.rose(whole)
        grooves = [box(*g) for g in p["grooves"]]
        outline = [(-h, low), *foot, (h, low), *self.sides(up)]
        pieces += [Piece(r, 0.0, "wall") for r in around(outline, holes + grooves)]
        pieces += [Piece(g, n["groove"], "wall") for g in grooves]
        pieces += [Piece(r, -n["medallion"]["out"], "wall") for r in around(relief, [inner])]
        pieces.append(Piece(inner, n["medallion"]["deep"], "wall"))
        ends = [-h, foot[0][0], foot[-1][0], h]
        for k in (0, 2):
            pieces += self.stones(ends[k : k + 2], (z0, low))
        made = skin(self.line, pieces, p["thick"])
        d = n["medallion"]["deep"]
        one, two = (upright(self.line, r, (d - 0.045, d + 0.02)) for r in cross)
        made["wall"] = made["wall"] + one + deeper(two, self.line)
        return [*made.items(), *self.base(), *self.corners()]

    def stones(self, places, z):
        """The stone of a pier flush with the wall; where they show, in its courses."""
        if not self.p["base"].get("coursed"):
            return [Piece(box(*places, *z), 0.0, "stone")]
        n, mid = self.n["courses"], sum(places) / 2
        ground = n["ground"]  # no joints under it
        pieces = coursing.filled(n, places, (ground, z[1]), lambda v: v + mid)
        return [Piece(box(*places, z[0], ground), 0.0, "stone"), *pieces]

    def arch(self, o, low):
        """The bands of a round-headed opening that step back into it, and its outline over the
        stone from left to right."""
        z0, r, bead, pieces = self.z0, o["r"], o.get("bead", 0.0), []
        whole = windows.Arch(0.0, r, low, o["crown"])
        if bead:
            pieces.append(Piece(whole.head(0.0, bead, low), -0.02, "wall"))
            for ends in ((-r - bead, -r), (r, r + bead)):
                pieces.append(Piece(box(*ends, z0, low), 0.0, "stone"))
        if "band" in o:
            narrow = windows.Arch(0.0, r - o["band"], z0, o["crown"] - o["band"])
            pieces.append(Piece(narrow.head(0.0, o["band"], z0), o["deep"], "wall"))
        left, right, *curve = whole.ring(bead, low)
        return pieces, [left, *reversed(curve), right]

    def sides(self, up):
        """From the right foot over the gable to the left foot, with the notches where the corners
        are bevelled."""
        c = self.p.get("bevel")
        if not c:
            return up[::-1]
        h, (z0, _, z1), e = self.p["gable"]["half"], c["z"], c["wide"]
        right = [(h, z0), (h - e, z0), (h - e, z1), (h, z1)]
        return [*right, *up[::-1], *((-a, z) for a, z in right[::-1])]

    def corners(self):
        """The bevelled corners as solids: the bevel runs out in a point over them."""
        c = self.p.get("bevel")
        if not c:
            return []
        out, h, e, t, (z0, z1, z2) = [], self.p["gable"]["half"], c["wide"], self.p["thick"], c["z"]
        for k in (-1, 1):

            def at(a, d, z, k=k):
                return (*self.line.at(k * a, d), z)

            low, mid = (
                [at(h - e, 0, z), at(h, e, z), at(h, t, z), at(h - e, t, z)] for z in (z0, z1)
            )
            top = [at(h - e, 0, z2), at(h, 0, z2), at(h, t, z2), at(h - e, t, z2)]
            faces = [low[::-1], top, [low[0], low[1], mid[1], mid[0]], [mid[0], mid[1], top[1]],
                     [mid[0], top[1], top[0]], [low[1], low[2], top[2], top[1], mid[1]],
                     [low[2], low[3], top[3], top[2]],
                     [low[3], low[0], mid[0], top[0], top[3]]]  # fmt: skip
            out += faces if k > 0 else [f[::-1] for f in faces]
        return [("wall", out)]

    def base(self):
        """Stone feet that stand out from the wall, and the caps round them."""
        b, t = self.p["base"], self.p["thick"]
        stone, caps, (z0, z1) = [], [], b["cap"]
        for n, (a0, a1, d) in enumerate(b["feet"]):
            low, high = z0 + 0.012 * n, z1 - 0.012 * n  # so that no two lie in one plane
            mid = low + 0.45 * (high - low)
            foot = self.z0 - 0.03 * (n + 1)
            for k in (-1, 1):
                ends = tuple(sorted((k * a0, k * a1)))
                if "year" in b and n == 0:
                    for key, faces in self.year(ends, d, (foot, low + 0.02)).items():
                        (caps if key == "cap" else stone).extend(faces)
                elif d:
                    stone += block(self.line, ends, (d, t), (foot, low + 0.02))
                for e, z in ((0.05, (low, mid)), (0.1, (mid, high))):
                    caps += block(self.line, (ends[0] - e, ends[1] + e), (d - e, t), z)
        return [("stone", stone), ("cap", caps)] if stone else [("cap", caps)]

    def year(self, ends, d, z):
        """A foot in its courses, with the year cut into the stone that has room for it."""
        y, right = self.p["base"]["year"], ends[0] > 0
        n, a = self.n["courses"] | y["courses"], y["at"][right]
        courses = coursing.filled(n, ends, (n["ground"], z[1]), lambda v: -v if right else v)
        pieces = [Piece(box(*ends, z[0], n["ground"]), d, "stone")]
        for p in courses:
            (a0, z0), _, (a1, z1), _ = p.ring
            if a0 < a < a1 and z0 < y["z"][0] < z1:
                pieces += letters.cut(p.ring, y["text"], a, y["z"], d, y["deep"], "stone")
            else:
                pieces.append(Piece(p.ring, d, p.what))
        return skin(self.line, pieces, self.p["thick"], "stone")

    def rose(self, whole):
        """The quatrefoil window: a square of lattice and a lobe on each side."""
        q, d = self.n["quatrefoil"], self.n["quatrefoil"]["deep"]
        panes = lattice.panes(q)
        out = [Piece(r, d, "frame") for r in around(whole, panes)]
        return out + [Piece(r, d + 0.04, "glass") for r in panes]

    def block(self):
        """The body behind the gabled wall with its flat roof."""
        out = {}
        for b in self.p["bodies"]:
            foot = b.get("foot", self.z0)
            body = Outline(
                b["ring"], (foot, b["top"]), dict(zip("swne", (0, 3, 2, 1), strict=True))
            )
            for d in b.get("doors", ()):
                windows.door(body, d, self.n["side_door"])
            for key, faces in body.faces("wall", "roof", b.get("inset", 0), b.get("roof")).items():
                out.setdefault(key, []).extend(faces)
        for w in self.p.get("side_walls", ()):
            line, (a0, a1), low = Line(*w["line"]), w["ends"], w["gable"]["low"]
            up = [(a, z) for a, z in gable.edge(w["gable"]) if a0 < a < a1]
            ring = [(a0, self.z0), (a1, self.z0), (a1, low), *reversed(up), (a0, low)]
            out["wall"] += upright(line, ring, (0.0, w["thick"]))
            out["stone"] = block(
                line, w["stone"], (-0.02, 0.1), (self.z0, self.p["base"]["cap"][1])
            )
        return [*out.items()]

    def copings(self):
        """The copings over the front and over the side walls."""
        c, out = self.n["coping"], []
        out += gable.copings(self.line, self.p["gable"], self.shape(self.p["thick"]), c)
        for w in self.p.get("side_walls", ()):
            shape = self.shape(w["thick"], w["over"])
            out += gable.copings(Line(*w["line"]), w["gable"], shape, c, w["coping_ends"])
        for w in self.p.get("side_copings", ()):
            path = [(a, w["z"]) for a in w["ends"]]
            out += moulding.along(Line(*w["line"]), path, self.shape(w["thick"], w["over"]))
        return out

    def shape(self, thick, over=(1, 1)):
        """The coping's section over a wall: it stands out before and behind."""
        rows = self.n["coping"]["rows"]
        near = [(-o * over[0], e) for o, e in reversed(rows)]
        return [(thick + o * over[1], e) for o, e in rows] + near

    def doors(self):
        """The wall of glass and doors in the opening."""
        n, w = self.n["glazing"], self.p["doors"]
        d, (z0, z1), half, panes = w["d"], w["z"], w["half"], []
        foot = z0 - 0.03  # under the leaves, inside the sill
        if "arch" in w:
            arch = windows.Arch(0.0, half, foot, w["arch"]["crown"])
            outline = arch.ring()
            disc = windows.Arch(0.0, half, arch.spring, arch.spring + half, 64)
            inner = disc.ring(-w["arch"]["edge"], arch.spring - 5)
            for a, z, *count in w["arch"]["lights"]:
                for pane in glazing.lights(a, z, n, *count):
                    (x0, y0), (x1, y1) = pane[0], pane[2]
                    if ring := clip.between(inner, (x0, x1), (y0, y1)):
                        panes.append(ring)
        else:
            outline = box(-half, half, foot, z1)
        for a, z, *count in w["lights"]:
            panes += glazing.lights(a, z, n, *count)
        leaves = [(tuple(a), tuple(w["leaf"])) for a in w["leaves"]]
        pieces = glazing.screen(outline, d, n, leaves, panes)
        made = skin(self.line, pieces, w["thick"], "frame")
        posts = []
        if "field" in w:
            ring = field(w["field"], w["posts"], arch.spring, half - w["arch"]["edge"])
            posts = upright(self.line, ring, (d - w["field"]["out"], d + 0.02))
        steel = []
        for a in w["pulls"]:
            z = w["pull"]
            steel += block(self.line, (a - 0.035, a + 0.035), (d - 0.01, d + 0.04), z)
            steel += block(self.line, (a - 0.015, a + 0.015), (d - 0.075, d - 0.05),
                           (z[0] + 0.03, z[1] - 0.03))  # fmt: skip
            for y in (z[0] + 0.045, z[1] - 0.06):
                steel += block(self.line, (a - 0.01, a + 0.01), (d - 0.06, d), (y, y + 0.015))
        sill = block(self.line, (-half, half), (w["sill"], d + 0.1), (self.z0 + 0.03, z0 + 0.02))
        out = [*made.items(), ("steel", steel), ("cap", sill)]
        return [*out, ("frame", posts)] if posts else out

    def lanterns(self):
        """The two black lanterns, in the numbers of one that hangs at height 0."""
        v, at, pieces, rods = self.n["lantern"], self.p["lanterns"], [], []
        k, z = at["scale"], at["z"]
        own = {
            key: [(k * r, z + k * h) for r, h in v[key]] for key in ("arm", "cup", "glass", "cap")
        }
        own["plate"] = {"z": [z + k * h for h in v["plate"]["z"]], "wide": k * v["plate"]["wide"]}
        for a in at["a"]:
            made, bars = lantern(self.line, a, {"out": k * v["out"], **own})
            pieces += [(IRON[key], faces) for key, faces in made]
            rods += [("black", *rest) for _, *rest in bars]
        return pieces, rods

    def letters(self):
        s, out = self.p["sign"], []
        for text, a, z in s["lines"]:
            out += letters.line_of(self.line, text, a, z, (0.01 - s["d"], 0.045 - s["d"]))
        return out


def field(n, posts, spring, r):
    """The red field that carries the name, in one plate with the broad posts under it and over it;
    those over it end on the arch `r` round the wall's middle at the height `spring`."""
    (z0, z1), h, foot = n["z"], n["half"], n["foot"]
    ring = [(-h, z0)]
    for a0, a1 in posts:
        ring += [(a0, z0), (a0, foot), (a1, foot), (a1, z0)]
    ring += [(h, z0), (h, z1)]
    for a0, a1 in reversed(posts):
        tops = [(a, spring + math.sqrt(r * r - a * a)) for a in (a1, (a0 + a1) / 2, a0)]
        ring += [(a1, z1), *tops, (a0, z1)]
    return [*ring, (-h, z1)]


def deeper(faces, line, by=0.012):
    """Faces moved a little into the wall, so that two bars that cross share no plane."""
    x, y = line.into
    return [[(p[0] + by * x, p[1] + by * y, p[2]) for p in f] for f in faces]
