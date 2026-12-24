"""The walls of the Feliciano School of Business: every block of the house as a closed body with
its windows, doors and joints, and the mouldings round it. Pure; the numbers are in walls.json.

A part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that looks
out.
"""

from facade import blocks, courses, unseen
from facade.outline import Outline
from facade.patchwork import Piece, box

from . import arches, windows


def parts(plan):
    return unseen.apart(whole(plan), plan["unseen"])


def whole(plan):
    """The parts before what no photograph shows is taken out of them."""
    out = []
    for b in plan["blocks"]:
        body = Block(plan, b)
        out.append(("_" + b["name"], body.pieces(), []))
        trim = body.mouldings()
        if trim:
            out.append(("_" + b["name"] + "_mouldings", trim, []))
    return out


class Block:
    def __init__(self, plan, b):
        self.p, self.b, self.n, self.loose = plan, b, plan["windows"], []
        self.body = Outline(b["ring"], b["z"], b["names"])
        self.gaps = {}  # where an arch interrupts the cap of the stone base
        self.base()
        for side, j in b.get("joints", {}).items():
            self.joints(side, j)
        for w in b["windows"]:
            self.windows(w)
        for d in b.get("doors", ()):
            self.door(d)
        for a in b.get("arches", ()):
            self.arch(a)
        for r in b.get("recesses", ()):  # room for the windows in the arcade before this wall
            self.body.patch(r["side"], r["at"], r["z"], r["d"], "wall")

    def ends(self, side):
        """The lower and the higher end of a side, on the axis that it runs along."""
        k = self.body.names[side]
        p, q = (self.body.ring[(k + i) % len(self.body.ring)] for i in (0, 1))
        return max((sorted(v) for v in zip(p, q, strict=True)), key=lambda v: v[1] - v[0])

    def base(self):
        """The stone that the wall stands on, flush with it; the cap covers where they meet."""
        g = self.b.get("base")
        for side, k in self.body.names.items():
            if g and k in g["sides"]:
                top = sum(g["cap"]) / 2
                self.body.patch(side, self.ends(side), (g["foot"], top), 0.0, "stone")

    def joints(self, side, j):
        """Thin open joints in the stucco."""
        wide, deep = self.p["joint"]
        for v in j["up"]:
            place = v - wide / 2, v + wide / 2
            low = j.get("foot", self.b["z"][0] + 0.3)
            self.body.patch(side, place, (low, self.b["z"][1] - 0.25), deep, "wall")
        for z in j["level"]:
            (p, q), clear = self.ends(side), 0.03  # the groove ends just before the corner
            place = p + clear, q - clear
            self.body.patch(side, place, (z - wide / 2, z + wide / 2), deep, "wall")

    def windows(self, w):
        for i, group in enumerate(w["groups"]):
            for z in w["z"]:
                if w["kind"] in ("sash", "small"):
                    windows.dressed(self.body, w["side"], group, z, self.n)
                draw, more = getattr(windows, w["kind"]), [w["lights"][i]] if "lights" in w else []
                for places in group:
                    self.loose += draw(self.body, w["side"], places, z, self.n, *more)

    def door(self, d):
        """A door leaf, or two, in a frame, in its raised surround."""
        n, (a0, a1), (z0, z1) = self.n, d["at"], d["z"]
        w, side, leaves = n["side"], d["side"], d.get("leaves", 1)
        self.body.patch(side, (a0 - w, a1 + w), (z0, z1 + n["top"]), -n["proud"], "wall")
        self.body.patch(side, d["at"], d["z"], n["back"], "frame")
        long = (a1 - a0 - 0.12) / leaves
        for i in range(leaves):
            x = a0 + 0.06 + i * long
            leaf = x + 0.01, x + long - 0.01
            self.body.patch(side, leaf, (z0 + 0.02, z1 - 0.06), n["back"] + 0.02, "door")
            if d.get("glazed"):
                for z in ((z0 + 0.25, z0 + 1.0), (z0 + 1.15, z1 - 0.2)):
                    light = leaf[0] + 0.13, leaf[1] - 0.13
                    self.body.patch(side, light, z, n["back"] + 0.045, "glass")

    def arch(self, a):
        """A big round-headed window in the stone base, with the lower one under it."""
        n, g, v, side = self.n, self.b["base"], self.p["archivolt"], a["side"]
        line, back = self.body.line(side), self.p["arch_back"]
        ((mid,),), r = [self.body.a(side, a["mid"])], a["r"]
        arch, band = windows.Arch(mid, r, a["foot"], a["crown"]), v["wide"] + v["bead"]
        top, z1 = sum(g["cap"]) / 2, a["crown"] + band + 0.1
        wide = mid - r - band - 0.1, mid + r + band + 0.1
        pieces, bars = windows.round_head(line, arch, n, back)
        pieces += arches.dressed(arch, v, wide, (top, z1))
        if "lower" in a:
            z0 = a["lower"][0] - 0.5
            bay = {**self.p["bay"], "foot": z0, "lower": a["lower"]}
            more, others = arches.under(arch, n, bay, 0.0, line)
            # the lower window lies as deep in the wall as the arched one
            window, others = windows.square_head(line, (mid - r, mid + r), a["lower"], n, back)
            pieces += [p for p in more if p.what in ("wall", "stone", "cap")] + window
            bars += others
        else:
            z0 = a["foot"] - 0.5
            low = a["foot"] - 0.16
            pieces.append(Piece(box(mid - r, mid + r, low, a["foot"]), -0.08, "cap"))
            pieces.append(Piece(box(mid - r, mid + r, z0, low), 0.0, "stone"))
        for ends in ((wide[0], mid - r), (mid + r, wide[1])):
            pieces.append(Piece(box(*ends, z0, top), 0.0, "stone"))
        places = [line.at(x)[0 if side in ("north", "south") else 1] for x in wide]
        self.body.panel(side, sorted(places), (z0, z1), pieces)
        self.loose += bars
        gap = mid - r - band, mid + r + band
        self.gaps.setdefault(self.body.names[side], []).append(gap)

    def pieces(self):
        b = self.b
        faces = self.body.faces("wall", b.get("top", "roof"), b.get("inset", 0.4), b.get("roof"))
        return [*faces.items(), ("frame", self.loose)] if self.loose else [*faces.items()]

    def mouldings(self):
        ring, out, caps = self.body.ring, [], []
        for c in self.b["cornices"]:
            down = c.get("down", 0)  # where two meet in an inner corner, one runs a little lower
            profile = [(o, z - down) for o, z in self.p["cornice"][c["kind"]]]
            out += self.round(profile, c.get("sides"))
            if c["kind"] == "low":
                z0, z1, far, near = self.p["cap"]
                z0, z1 = z0 - down, z1 - down
                cap = [(-near, z0), (far, z0), (far, z1), (-near, z1)]
                caps += self.round(cap, c.get("sides"))
        g = self.b.get("base")
        if g:
            z0, z1 = g["cap"]
            cap = [
                (-0.03, z0),
                (0.05, z0),
                (0.08, z0 + 0.04),
                (0.08, z1 - 0.03),
                (0.05, z1),
                (-0.03, z1),
            ]
            caps += courses.course(ring, g["sides"], cap, gaps=self.gaps)
        return [(key, faces) for key, faces in (("wall", out), ("cap", caps)) if faces]

    def round(self, profile, sides):
        ring = [tuple(p) for p in self.body.ring]
        if sides is None:
            return blocks.loop(ring, profile)
        return courses.course(ring, sides, profile)
