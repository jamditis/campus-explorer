"""The roofs of the two wings: hipped at the outer end, against tower and core at the other, with
the bays' parapets and the small saddles behind them, caps, seams, snow rails, the bracketed eave
and the downpipes. Pure; every number stands in roofs.json, in the south wing's plan."""

import math
from itertools import pairwise

from facade import blocks, lowroof, metalroof, seams
from facade.lines import Line

from .common import Twin


def parts(plan):
    out = []
    for name, north in (("_south", False), ("_north", True)):
        roof = Roof(plan, north)
        out += [
            (name, roof.sheet(), roof.rods()),
            (name + "_eave", roof.eave(), []),
            (name + "_brackets", [("bronze", roof.brackets(False))], []),
            (name + "_downpipes", roof.pipes(False), []),
            (name + "_rear_brackets_UNVERIFIED", [("bronze", roof.brackets(True))], []),
            (name + "_rear_downpipes_UNVERIFIED", roof.pipes(True), []),
        ]
    return out


class Roof:
    def __init__(self, plan, north):
        self.p, self.twin = plan, Twin(plan, north)
        o, r = plan["lip"]["out"], plan["ridge"]
        self.q = (r["z"] - plan["lip"]["z"]) / (r["at"] + o)  # the rise per metre
        self.o = o - plan["edge"]  # the sheet ends a little inside the gutter's lip

    def z(self, u):
        """The height of the front slope over the line `u`; the rear slope mirrors it."""
        return self.p["lip"]["z"] + self.q * (u + self.p["lip"]["out"])

    def planes(self):
        """The three slopes: the front one leaves out the bay's parapet, and passes the tower's
        front wall to run on to the walls of its upper stage. Behind that both end in the core."""
        p, r, o, w = self.p, self.p["ridge"], self.o, self.p["wing"]
        (b0, b1), t, u1 = p["bay"]["at"], p["tower"], p["deep"]
        back = p["bay"]["back"]
        end = r["end"], r["at"]
        stage = t["back"] - self.twin.back
        front = [(-o, -o), (b0, -o), (b0, back), (b1, back), (b1, -o), (w, -o), (w, t["front"]),
                 (t["to"], t["front"]), (t["to"], stage), (w + 0.1, stage), (w + 0.1, r["at"]),
                 end]  # fmt: skip
        rear = [(w + 0.1, u1 + o), (b1, u1 + o), (b1, u1 - back), (b0, u1 - back), (b0, u1 + o),
                (-o, u1 + o), end, (w + 0.1, r["at"])]  # fmt: skip
        slopes = [
            [(s, u, self.z(u)) for s, u in front],
            [(s, u, self.z(2 * r["at"] - u)) for s, u in rear],
        ]
        top, low = self.z(r["at"]), self.z(-o)
        slopes.append([(-o, u1 + o, low), (-o, -o, low), (*end, top)])
        return [self.twin.ring(f) for f in slopes]

    def saddles(self):
        """What sheds the water behind each parapet: two small slopes under a level ridge."""
        n, r = self.p["bay"]["saddle"], self.p["ridge"]["at"]
        m, h, foot, sink = n["at"], n["half"], n["foot"], 0.04
        base = self.z(foot)
        tops, bodies = [], []
        for rear in (False, True):
            a, b = (m - h, foot, base), (m + h, foot, base)
            c, d = (m, foot, n["z"]), (m, n["to"], n["z"])
            low = [(*v[:2], v[2] - sink) for v in (a, b, d)]
            faces = [[a, c, d], [b, d, c], [low[0], low[1], b, c, a], low[::-1]]
            faces += [[a, d, low[2], low[0]], [d, b, low[1], low[2]]]
            made = [[(s, 2 * r - u, z) for s, u, z in f][::-1] if rear else f for f in faces]
            made = [self.twin.ring(f) for f in made]
            tops += made[:2]
            bodies += made
        return tops, bodies

    def sheet(self):
        n, planes = self.p["sheet"], self.planes()
        made = metalroof.sheet(planes, n)
        tops, bodies = self.saddles()
        red, clamps = [*made["red"], *bodies, *self.caps(planes)], []
        for ring in tops:
            red += seams.ribs(ring, n["pitch"], n["rib"], n["high"], 0.03)
        for p, q in self.lips(0.0, self.z(-self.o)):
            bars, held = metalroof.rail_apart(p, q, self.q, self.p["rail"], 0.5)
            red, clamps = red + bars, clamps + held
        return [("red", red), ("clamp", clamps), ("soffit", made["soffit"]), ("vent", self.vents())]

    def caps(self, planes):
        c, r = self.p["caps"], self.p["ridge"]
        o, top, low = self.o, self.z(r["at"]), self.z(-self.o)
        end = (*self.twin.at(r["end"], r["at"]), top)
        inner = (*self.twin.at(self.p["wing"] + 0.02, r["at"]), top)
        faces = metalroof.cap(end, inner, *c["ridge"], past=(c["past"], 0.0))
        for u in (-o, self.p["deep"] + o):
            faces += metalroof.cap((*self.twin.at(-o, u), low), end, *c["hip"], past=(-0.05, 0.0))
        n = self.p["bay"]["saddle"]
        for u in (lambda v: v, lambda v: 2 * r["at"] - v):
            p, q = ((*self.twin.at(n["at"], u(v)), n["z"]) for v in (n["foot"] + 0.03, n["to"]))
            faces += metalroof.cap(p, q, 0.16, 0.03, 0.05)
        return faces

    # the eave

    def paths(self, out):
        """The runs of the eave, `out` before the walls: round the end between the bays, and from
        each bay to the tower."""
        (b0, b1), w, u1 = self.p["bay"]["at"], self.p["wing"] - 0.02, self.p["deep"]
        b0, b1 = b0 - 0.02, b1 + 0.02  # a little inside the sheet's own ends
        runs = [
            [(b0, u1 + out), (-out, u1 + out), (-out, -out), (b0, -out)],
            [(b1, -out), (w, -out)],
            [(w, u1 + out), (b1, u1 + out)],
        ]
        return [self.twin.path(r) for r in runs]

    def lips(self, off, z):
        """The straight pieces of the sheet's edge, from left to right as seen from outside."""
        for path in self.paths(self.o - off):
            yield from (((*p, z), (*q, z)) for p, q in pairwise(path))

    def eave(self):
        n, z, o = self.p["eave"], self.p["lip"]["z"], self.p["lip"]["out"]
        bronze, soffit = [], []
        for path in self.paths(o):
            made = metalroof.eave(path, z, n)
            bronze, soffit = bronze + made["bronze"], soffit + made["soffit"]
        # a broad metal edge closes each free end of the eave and stands a little over the sheet
        b0, b1 = self.p["bay"]["at"]
        n = self.p["edging"]
        ring = [(-0.03, z - n["under"]), (o - 0.05, z - n["under"]),
                (o - 0.05, self.z(0.05 - o) + n["over"]),
                (-0.03, self.z(0.0) + n["over"])]  # fmt: skip
        wide, slim = n["wide"]
        ends = [(k, s, wide) for s in (b0 - n["in"], b1 + n["in"]) for k in ("front", "rear")]
        if not self.twin.north:  # the north wing's front eave ends at the tower's side
            ends.append(("front", self.p["wing"], slim))
        for side, s, across in ends:
            line, a = self.wall(side, s)
            bronze += lowroof.bracket(line, a, across, ring)
        return [("bronze", bronze), ("soffit", soffit)]

    def brackets(self, rear):
        b, u1, z = self.p["bracket"], self.p["deep"], self.p["lip"]["z"]
        ring = [(o, z + h) for o, h in b["ring"]]
        faces = []
        for s in b["front"]:
            line, a = self.wall("rear" if rear else "front", s)
            faces += lowroof.bracket(line, a, b["wide"], ring)
        for u in b["end"]:
            if rear == (u > u1 - 0.5):
                line, a = self.wall("end", u)
                faces += lowroof.bracket(line, a, b["wide"], ring)
        return faces

    def wall(self, side, v):
        """The wall `side` as a line, and the place `v` of the south wing's plan along it."""
        if side == "end":
            s, u = self.twin.at(0.0, v)
            return (Line((s, 0), 90), u) if self.twin.north else (Line((s, 0), -90), -u)
        s, u = self.twin.at(v, self.p["deep"] if side == "rear" else 0.0)
        return (Line((0, u), 180), -s) if side == "rear" else (Line((0, u), 0), s)

    def pipes(self, rear):
        """Square downpipes from the gutter's board back to the wall, each in a rusty iron boot."""
        n, z = self.p["pipe"], self.p["lip"]["z"]
        places = [("rear" if rear else "front", s) for s in n["front"]]
        if not rear:
            places += [("end", u) for u in n["end"]]
        bronze, rust = [], []
        (high, low), (foot, boot), half = n["bend"], n["boot"], n["wide"] / 2
        for side, v in places:
            line, a = self.wall(side, v)

            def on(o, h, line=line, a=a):
                return (*line.at(a, -o), h)

            path = [on(n["drop"], z - 0.2), on(n["drop"], high), on(n["gap"], low)]
            path += [on(n["gap"], boot - 0.03)]
            bronze += lowroof.square_pipe(path, n["wide"], line.w)
            for h in (130.0, 125.6, 121.2, 116.6):  # straps
                strap = [(0.0, h), (n["gap"] + half + 0.02, h),
                         (n["gap"] + half + 0.02, h + 0.05), (0.0, h + 0.05)]  # fmt: skip
                bronze += lowroof.bracket(line, a, n["wide"] + 0.04, strap)
            end = [on(n["gap"], boot), on(n["gap"], foot)]
            rust += lowroof.square_pipe(end, n["wide"] + 0.04, line.w)
        return [("bronze", bronze), ("rust", rust)]

    # small things on the sheet

    def vents(self):
        r, faces = self.p["ridge"]["at"], []
        for s, u in self.p["vents_north" if self.twin.north else "vents"]:
            z = self.z(2 * r - u)
            skin, ends = blocks.turned(self.twin.at(s, u), [(0.07, z - 0.08), (0.07, z + 0.4)], 10)
            faces += [*skin, *ends]
        return faces

    def rods(self):
        n, r, w = self.p["rods"], self.p["ridge"], self.p["wing"]
        feet = [((s, r["at"]), self.z(r["at"])) for s in (r["end"], (r["end"] + w) / 2, w - 1)]
        for s, z in n["bay"]:
            feet += [((s, u), z) for u in (0.17, self.p["deep"] - 0.17)]
        for s, u in ((-1, -1), (-1, self.p["deep"] + 1)):
            feet.append(((s, u), self.z(-1)))
        return [
            ("steel", n["radius"], (*self.twin.at(*at), z), (*self.twin.at(*at), z + n["ridge"]))
            for at, z in feet
        ]


def rise(plan):
    """The slope of the sheet in degrees."""
    return math.degrees(math.atan(Roof(plan, False).q))
