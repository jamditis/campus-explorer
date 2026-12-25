"""The tiled roofs of the Feliciano School of Business: the strips that hide the flat roof, the two
hipped pavilions, the lean-tos over the ground floor, with their boxed eaves, brackets and snow
guards. Pure; roofs.json gives every slope as a polygon that begins with its eave.

A part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that looks
out.
"""

import math
from itertools import pairwise

from facade import blocks, lowroof, tiled, unseen
from facade.lines import Line
from facade.mass import upright
from facade.relief import merged


def parts(plan):
    return unseen.apart(whole(plan), plan["unseen"])


def whole(plan):
    """The parts before what no photograph shows is taken out of them."""
    out, guards, points = [], [], []
    for r in plan["roofs"]:
        roof = Roof(plan, r)
        out.append(("_" + r["name"], *roof.made()))
        guards += roof.guards(seen=False)
        points += roof.points("rods_unseen")
    out.append(("_guards_north_and_west_UNVERIFIED", [("red", guards)], []))
    out.append(("_lightning_rods_UNVERIFIED", [], points))
    brackets = [f for b in plan["brackets"] for f in arms(plan, b)]
    out.append(("_brackets", [("soffit", brackets)], []))
    return out


def arms(plan, b):
    """The curved arms under an eave, along one wall; the high ones carry a beam of their own."""
    line, z = Line(b["wall"][0], b["wall"][1]), b["z"]
    shape = plan["arms"][b["kind"]]
    ring = [(o, z + h) for o, h in shape["ring"]]
    k = 0 if abs(line.w[0]) > 0.5 else 1
    places = [(v - line.start[k]) * line.w[k] for v in b["at"]]
    out = [f for a in places for f in lowroof.bracket(line, a, shape["wide"], ring)]
    if "beam" in shape:
        (far, low, high), wide = shape["beam"], shape["wide"] + 0.04
        ring = [(-0.03, z + low), (far, z + low), (far, z + high), (-0.03, z + high)]
        out += [f for a in places for f in lowroof.bracket(line, a, wide, ring)]
    return out


class Roof:
    def __init__(self, plan, r):
        self.p, self.r = plan, r
        self.slopes = [[tuple(p) for p in ring] for ring in r["slopes"]]
        self.closed = self.slopes[0][0] == self.slopes[-1][1]
        self.tiled = [_over(ring, plan["eaves"][r["eave"]]["tiles"]) for ring in self.slopes]
        self.hips, self.ridges, self.tops = [], [], []
        self.sort()

    def sort(self):
        """Which edges are hips, ridges or valleys, and which are free at the top."""
        owner = {e: k for k, ring in enumerate(self.tiled) for e in _edges(ring)}
        eave = {p for ring in self.tiled for p in ring[:2]}
        for (p, q), k in owner.items():
            other = owner.get((q, p))
            if other is None:
                if not {p, q} & eave:
                    self.tops.append((p, q))
            elif abs(p[2] - q[2]) < 1e-6:
                if k < other:
                    self.ridges.append((p, q))
            elif p == self.tiled[k][1] and self.convex(k, other):
                self.hips.append((p, q))

    def convex(self, k, other):
        (a, b), (c, d) = self.tiled[k][:2], self.tiled[other][:2]
        turn = (b[0] - a[0]) * (d[1] - c[1]) - (b[1] - a[1]) * (d[0] - c[0])
        return b == c and turn > 0

    def path(self):
        """The eave from left to right as seen from outside."""
        points = [ring[0][:2] for ring in self.slopes]
        return points if self.closed else [*points, self.slopes[-1][1][:2]]

    def made(self):
        t, r = self.p["tiles"], self.r
        laid = tiled.laid(self.tiled, self.hips, t, bare=r.get("bare", ()))
        crests = [*self.ridges, *(self.tops if r.get("back") else ())]
        for p, q in crests:
            laid += tiled.crown([p, q], t)
        out = [dict([one]) for one in laid]
        out += [dict([one]) for one in self.boards()]
        out.append({"red": self.backs()})
        out.append({"red": self.guards(seen=True)})
        if r.get("flashing"):
            out.append({"soffit": self.flashing()})
        made = [(key, faces) for key, faces in merged(*out).items() if faces]
        return made, self.points("rods")

    def boards(self):
        """The wide gutter before the tiles, the board under it and the soffit, from numbers that
        count from the gutter's lip."""
        n, z = self.p["eaves"][self.r["eave"]], self.slopes[0][0][2]
        path, out = self.path(), []
        for key, more, ring in eave(n):
            ring = [(d, z + h) for d, h in ring]
            if self.closed:
                faces = blocks.loop(path, ring)
            else:
                more = [0 if end in self.r.get("flush", ()) else more for end in (0, 1)]
                faces = blocks.strip(_longer(path, more), ring)
            out.append((key, faces))
        return out

    def backs(self):
        """The metal wall behind a crest, down to the flat roof."""
        foot, out = self.r.get("back"), []
        if foot is None:
            return out
        for p, q in self.tops:  # against the way the crest runs, so that `d` counts to the inside
            line, long = blocks.side([q[:2], p[:2]], 0)
            d = (-0.02, 0.05) if p[2] == q[2] else (-0.035, 0.035)  # where one passes the next
            ring = [(-0.05, foot), (long + 0.05, foot), (long + 0.05, p[2] - 0.04)]
            out += upright(line, [*ring, (-0.05, q[2] - 0.04)], d)
        return out

    def flashing(self):
        """The metal strip over the tiles where a roof ends at a wall."""
        n, out = self.p["flashing"], []
        for p, q in self.tops:
            line, long = blocks.side([q[:2], p[:2]], 0)
            if long > 0.5 and p[2] == q[2]:
                z0, z1 = (p[2] + z for z in n["z"])
                ring = [(0.0, z0), (long, z0), (long, z1), (0.0, z1)]
                out += upright(line, ring, (-n["out"] - 0.02 * (len(out) > 0), 0.03))
        return out

    def guards(self, seen):
        """The snow guards on the slopes that photographs show, east and south, or on the others."""
        g, out = self.p["guards"], []
        for ring in self.slopes:
            (p, q), z0 = (p[:2] for p in ring[:2]), ring[0][2]
            line, long = blocks.side([p, q], 0)
            if seen != (q[1] - p[1] + q[0] - p[0] > 0):  # an eave runs with the wall on its left
                continue
            fall = tiled.fall(ring[0], ring[1], ring[-1])
            flat = [line.reach(p[:2]) for p in ring]
            for n, e in enumerate(self.r.get("guards", ()) if long > 3 else ()):
                if e + 0.2 > max(d for _, d in flat):
                    continue
                a = _across(flat, e)
                z, phase = z0 + fall * e, self.r.get("phase", g["phase"]) + n % 2 * g["pitch"] / 2
                out += rail(g, line, (a[0] + 0.3, a[1] - 0.3), e, z, fall, phase)
        return out

    def points(self, key):
        """Lightning rods at the given places on the roof."""
        n = self.p["rods"]
        return [
            ("galvanised", n["radius"], (*p[:2], p[2]), (*p[:2], p[2] + n["high"]))
            for p in self.r.get(key, ())
        ]


def rail(g, line, a, e, z, fall, phase):
    """One row of snow guards between `a[0]` and `a[1]`, `e` up the slope: pointed fins and the two
    thin rails that run through them, three-sided bars."""
    (deep, high), pitch, r, out = g["fin"], g["pitch"], g["radius"], []
    fin = [(0.03 - e, z - 0.05 - 0.03 * fall), (-e, z + high), (-e - deep, z - 0.05 + deep * fall)]
    for k in range(math.ceil((a[0] - phase) / pitch), math.floor((a[1] - phase) / pitch) + 1):
        out += lowroof.bracket(line, phase + k * pitch, g["thick"], fin)
    for y in g["rails"]:
        bar = [(r - e, z + y - r), (-e, z + y + r), (-e - r, z + y - r)]
        out += lowroof.bracket(line, sum(a) / 2, a[1] - a[0], bar)
    return out


def eave(n):
    """The closed bars along an eave: [(material, how much longer than the path, profile)]."""
    back, (low, rim), (d, foot), e = n["back"], n["gutter"], n["board"], -n["lip"]
    front = [(d, low), (e - 0.07, low), (e - 0.05, low + 0.05), (e - 0.005, low + 0.1)]
    trough = [*front, (e + 0.02, low + 0.12), (e + 0.02, rim), (e, rim), (e - 0.02, rim - 0.06)]
    trough.append((back + 0.05, rim - 0.06))
    trough += [(back + 0.05, n["behind"]), (back, n["behind"])]  # up into the tiles' board
    inner, wall = n["wall"]
    return [
        ("red", 0.03, [(back, low + 0.02), (d, low + 0.02), *trough]),
        ("red", 0.015, [(d - 0.04, foot), (d, foot), (d, low + 0.01), (d - 0.04, low + 0.01)]),
        ("soffit", -0.02, [(inner, wall), (d - 0.03, foot + 0.02), (d - 0.03, low), (inner, low)]),
    ]


def _over(ring, up):
    """A slope from the height `up` over its eave on: its tiles end there, before the gutter."""
    z = ring[0][2] + up

    def meet(p, q):
        k = (z - p[2]) / (q[2] - p[2])
        return tuple(round(a + k * (b - a), 6) for a, b in zip(p, q, strict=True))

    return [meet(ring[0], ring[-1]), meet(ring[1], ring[2]), *ring[2:]]


def _edges(ring):
    return pairwise([*ring, ring[0]])


def _longer(path, more):
    """A path with its ends moved on by the two values of `more`."""
    out = list(path)
    for i, j, far in ((0, 1, more[0]), (-1, -2, more[1])):
        p, q = path[i], path[j]
        k = far / math.dist(p, q)
        out[i] = tuple(a + k * (a - b) for a, b in zip(p, q, strict=True))
    return out


def _across(ring, e):
    """Where a level line `e` up a slope begins and ends; `ring` is the slope in (a, d)."""
    found = []
    for (a, d), (b, f) in _edges(ring):
        if (d > e) != (f > e):
            found.append(a + (e - d) / (f - d) * (b - a))
    return min(found), max(found)
