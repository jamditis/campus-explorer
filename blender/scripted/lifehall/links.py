"""The two low links beside the tower: white walls with tall windows of sixteen lights between a
stone base and a stepped stone coping. The north one is straight, the south one bends on a true
circle to the College of Communication and Media. Pure."""

import math

from facade import blocks, bow, relief
from facade.lines import Line
from facade.masonry import prism
from facade.mass import Mass
from facade.relief import Patch

from .common import WEST, base, coping, coping_joint, upright, window


def _between(ends, windows, half):
    """The stretches of a wall between its windows, from left to right."""
    stops = [ends[0], *(v for w in windows for v in (w - half, w + half)), ends[1]]
    return list(zip(stops[::2], stops[1::2], strict=True))


def _north(plan):
    n, w = plan["north"], plan["window"]
    b = Mass(n["s"], n["u"], (plan["foot"], plan["coping"]["z"][-1] - 0.03))
    for at in n["windows"]:
        window(b, WEST, at, w, plan["frame_of_window"])
    wide = plan["coping"]["wide"]
    faces = b.faces(top="deck", roof=n["roof"], inset=[wide, 0, n["curb"], 0])
    (s0, s1), u = n["s"], n["u"][0]
    out = [*faces.items(), *coping([(s0 - 0.03, u), (s1 + 0.03, u)], plan["coping"], wide)]
    side = plan["base"]["cap_out"]  # the neighbours' bases come round the corners
    ends = s0 + side, s1 - side
    path, ways = [(s, u) for s in ends], _between(ends, n["windows"], w["half"] + 0.02)
    return out + base(path, plan["base"], plan["foot"] + 0.03, [[(a, u), (c, u)] for a, c in ways])


class Curve:
    """The south link's front: a straight piece from the tower and the round one after it."""

    def __init__(self, n):
        self.n, self.bow = n, bow.Bow(n["centre"], n["radius"])
        centre, r = n["centre"], n["radius"]
        self.ends = [math.degrees(math.asin((s - centre[0]) / r)) for s in (n["bend"], n["s"][1])]
        self.u = self.point(self.ends[0])[1]  # of the straight piece
        self.line = Line((n["s"][0], self.u), 0)
        self.scale = 180 / math.pi / r  # degrees for a metre along the wall

    def bearing(self, turn):
        """The kit's bearing of a place `turn` degrees south of the circle's middle."""
        return turn - 90

    def point(self, turn, d=0.0):
        return self.bow.at(self.bearing(turn), d)

    def patches(self, at, w, g):
        """A window on the round wall as patches of the kit, bearings for places."""
        k, half, (z0, z1) = self.scale, w["half"], w["z"]
        top, low, bar, back = w["lintel"], w["sill"], g["bar"], g["back"]
        x = lambda v: self.bearing(at) + k * v  # noqa: E731  metres from the window's middle

        def patch(a, z, d, what):
            return Patch(x(a[0]), x(a[1]), *z, d, what)

        out = [patch((-top["half"], top["half"]), (z1, top["top"]), -top["out"], "wall")]
        out.append(patch((-low["half"], low["half"]), (low["foot"], z0), -low["out"], "stone"))
        out.append(patch((-half, half), w["z"], back, g["frame"]))
        across = [bar / 2 - half, *w["posts"], half - bar / 2]
        up = [z0 + bar / 2, *w["rails"], z1 - bar / 2]
        for a, c in zip(across, across[1:], strict=False):
            for h, e in zip(up, up[1:], strict=False):
                light = (a + bar / 2, c - bar / 2), (h + bar / 2, e - bar / 2)
                out.append(patch(*light, back + g["deep"], g["pane"]))
        return out

    def path(self, ends=None, most=1.5):
        """The front's corners in plan from the tower to the College, or a stretch of the round."""
        first, last = ends or self.ends
        round_ = [self.point(b + 90) for b in self.bow.points(first - 90, last - 90, most)]
        return round_ if ends else [(self.n["s"][0], self.u), *round_]


def _to_the_college(n, c, last, wide, top):
    """The roof runs on to the College's wall, over the ground floor of that building, and the
    parapet's back goes on beside it."""
    slab, (s0, u0) = n["college"], n["behind"][1]
    ring = [(s0, u0), (slab["s"], u0), (slab["s"], slab["u"]), (s0, slab["u"])]
    low, first = n["roof"] - slab["thick"], c.ends[1] - 1.75 * c.scale
    ends = -wide + 0.02, -wide + 0.045
    back = [(ends[0], low), (ends[1], low), (ends[1], top - 0.01), (ends[0], top - 0.01)]
    path = [*c.path((first, c.ends[1]))[:-1], last]
    return [
        ("deck", prism(ring, low, n["roof"])),
        ("wall", blocks.strip(path, back)),
    ]


def _south(plan):
    n, w, g = plan["south"], plan["window"], plan["frame_of_window"]
    c, z = Curve(n), (plan["foot"], plan["coping"]["z"][-1] - 0.03)
    straight = Mass((n["s"][0], n["bend"]), (c.u, c.u + 2.0), z)
    first = dict(w, half=n["first"]["half"], lintel=dict(w["lintel"], half=n["first"]["lintel"]))
    first["sill"] = dict(w["sill"], half=n["first"]["half"] + 0.02)
    first["posts"] = [p * first["half"] / w["half"] for p in w["posts"]]
    window(straight, WEST, n["first"]["at"], first, g)
    long = n["bend"] - n["s"][0]
    skins = {0: relief.skin(c.line, (0.0, long), z, straight.patches[WEST])}
    joint = math.degrees(math.asin((n["joint"] - n["centre"][0]) / n["radius"]))
    cut = 0.015 * c.scale
    patches = [Patch(joint - cut - 90, joint + cut - 90, z[0] + 0.02, z[1] - 0.005, 0.03, "joint")]
    for at in n["windows"]:
        patches += c.patches(at, w, g)
    marks = [v for p in patches for v in p.a]
    stops = c.bow.points(c.ends[0] - 90, c.ends[1] - 90, 1.0, marks)
    # shaded flat: the round is fine enough, and smooth shading would run into the windows' reveals
    round_ = bow.skin(c.bow, stops, z, patches)
    skins[1] = relief.merged(*({key.split()[-1]: faces} for key, faces in round_.items()))
    sides = len(stops) - 1
    skins |= {k: {} for k in range(2, sides + 1)}
    ring = [(n["s"][0], c.u), *(c.bow.at(b) for b in stops), *n["behind"]]
    wide = plan["coping"]["wide"]
    inset = [wide] * (sides + 1) + n["curbs"]
    made = blocks.shell(ring, *z, skins, inset, n["roof"])
    out = [({"dark": "deck"}.get(k, k), faces) for k, faces in made.items()]
    last = c.point(c.ends[1] + 0.04 * c.scale)  # a little into the College, along the curve
    out += _to_the_college(n, c, last, wide, z[1])
    path = [(n["s"][0] - 0.03, c.u), *c.path()[1:-1], last]
    out += coping(path, plan["coping"], wide)
    half = (w["half"] + 0.026) * c.scale
    ways = _between(c.ends, n["windows"], half)
    path[0] = (n["s"][0] + plan["base"]["cap_out"], c.u)  # the tower's base comes round the corner
    first_at, reach = n["first"]["at"], first["half"] + 0.02
    upper = [
        [path[0], (first_at - reach, c.u)],
        [(first_at + reach, c.u), *c.path(ways[0])],
        *(c.path(way) for way in ways[1:-1]),
        [*c.path(ways[-1])[:-1], last],
    ]
    return out + base(path, plan["base"], plan["foot"] + 0.03, upper)


def _joints(plan):
    """The upright joints between the blocks of the base and between the lengths of coping."""
    b, stones, n = plan["base"], plan["coping"], plan["north"]
    long, low = stones["length"], (plan["foot"] + 0.03, b["seam"] - 0.005)

    def straight(a):
        return [(a - 0.005, n["u"][0]), (a + 0.005, n["u"][0])]

    spots = [at + a for at in n["windows"] for a in b["blocks"]]
    out = [upright(straight(a), b["out"], low) for a in spots]
    count = int((n["s"][1] - n["first"]) / long) + 1
    out += [coping_joint(straight(n["first"] + k * long), stones) for k in range(count)]
    c = Curve(plan["south"])

    def bent(turn):
        return c.path((turn - 0.005 * c.scale, turn + 0.005 * c.scale))

    spots = [at + a * c.scale for at in plan["south"]["windows"] for a in b["blocks"]]
    out += [upright(bent(v), b["out"], low) for v in spots]
    count, step = int((c.ends[1] - c.ends[0]) / long / c.scale), long * c.scale
    return out + [coping_joint(bent(c.ends[0] + (k + 0.5) * step), stones) for k in range(count)]


def parts(plan):
    made = ("_north", _north(plan)), ("_south", _south(plan)), ("_joints", _joints(plan))
    return [(label, faces, []) for label, faces in made]
