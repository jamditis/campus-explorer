"""The roofs of a house as planes over level eaves, so that walls, boards and gutters can ask how
high a roof lies over a point. Pure; a side of a house is named by the way it looks: the front on
Normal Avenue looks north."""

import math

from facade.carved import Side
from facade.lapped import Slope, kept

LOOKS = {"north": 0, "west": 90, "south": 180, "east": 270}  # s runs west, u runs south
SLAB = 0.06  # m: the thickness of a roof's boards and shingles


def add(made, key, faces):
    """Put faces to the others of their material in {material key: faces}."""
    made.setdefault(key, []).extend(faces)


def side(look, place):
    """The wall that looks one way, at its place across the house."""
    return Side(place, LOOKS[look])


class Shed:
    """One slope: its eave looks `side` and lies at `edge`, `z` high; it rises `pitch` a metre over
    the plan between the two `ends`. `run` is the part of the slope that is there, in metres in
    plan from the eave. Of slopes that meet in a hip (`meets`) each is there where it is lowest."""

    def __init__(self, n):
        self.n, self.face = n, side(n["side"], n["edge"])
        self.a = self.face.a(n["ends"])
        self.pitch, self.z, self.run = n["pitch"], n["z"], n["run"]
        self.slope = Slope(self.face.line, self.z, self.pitch)
        turned = self.face.sign < 0
        self.meets = []
        self.verge = tuple(n.get("verge", (True, True))[:: -1 if turned else 1])

    def over(self, s, u):
        """The height of the slope's plane over a point."""
        return self.z + self.pitch * self.face.line.reach((s, u))[1]

    def under(self, s, u):
        """The height of its underside there."""
        return self.over(s, u) - SLAB * math.hypot(1, self.pitch)

    def outline(self):
        """The slope as a ring of (a, h), h measured up the slope."""
        (a0, a1), (h0, h1) = self.a, (r / self.slope.cos for r in self.run)
        ring = [(a0, h0), (a1, h0), (a1, h1), (a0, h1)]
        for other in self.meets:
            ring = kept(ring, lambda a, h, o=other: self._below(o, a, h))
        return ring

    def _below(self, other, a, h):
        s, u, z = self.slope.at(a, 0.0, h)
        return other.over(s, u) - z


def sheds(plan):
    """{name: [Shed, ...]}: a gable is two of them that meet in a ridge."""
    made = {name: _parts(n) for name, n in plan["roofs"].items()}
    for name, n in plan["roofs"].items():
        for shed in made[name]:
            shed.meets = [other for m in n.get("meets", ()) for other in made[m]]
    return made


GABLES = {"east-west": ("north", "south"), "north-south": ("east", "west")}


def _parts(n):
    if "ridge" not in n:
        return [Shed(n)]
    middle, top = n["ridge"]
    out = []
    for k, look in enumerate(GABLES[n["along"]]):
        run = abs(middle - n["edges"][k])
        part = {"side": look, "edge": n["edges"][k], "pitch": n["pitch"][k], "run": [0, run]}
        part |= {"z": top - n["pitch"][k] * run, "ends": n["ends"], "verge": n["verge"]}
        part |= {key: n[key] for key in ("barge", "reach", "flat") if key in n}
        for key in ("walls", "gutters"):
            if key in n:
                part[key[:-1]] = n[key][k]
        out.append(Shed(part))
    return out
