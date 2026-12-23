"""The front porch of the Kasser Theater: six round arches on a true circle, the open bays at both
ends, the wall with the lobby's windows behind and the glass vestibule. Pure; lowroof.py and
porchroof.py put the roof on. A part is a list of (material key, faces)."""

import math

from facade import masonry
from facade.lines import Arc, Line, grown, heading, steps

from . import tower

IN = 0.05  # how far the parts run into the walls that end them
PROUD = 0.015  # how far a wall under a ceiling stands before the house's wall over it


class Shape:
    """The lines the porch follows, from the plan's measured numbers."""

    def __init__(self, plan):
        p, t = plan["porch"], plan["tower"]
        self.plan, self.thick = p, p["thick"]
        self.front = Arc(p["centre"], p["radius"])
        self.piers = [(self.front.along(s), self.front.along(n)) for s, n in p["piers"]]
        self.a0, self.a1 = self.piers[0][0], self.piers[-1][1]
        self.south = Line(self.front.at(self.a0), p["south"]["heading"])
        self.north = Line(self.front.at(self.a1), p["north"]["heading"] + 180)
        self.wall = Line((p["wall"], 0.0), 90)
        self.tower = {k: tower_face(t, k) for k in ("front", "north", "south")}

    def back(self, side, d):
        """Where the face of an end wall, `d` inside it, meets the arched wall's back: its `a`."""
        (s, u), (x, y) = side.at(0, d), side.w
        v = (s - self.front.centre[0], u - self.front.centre[1])
        half, r = v[0] * x + v[1] * y, self.front.radius + self.thick
        root = math.sqrt(half * half - (v[0] ** 2 + v[1] ** 2 - r * r))
        return min((-half - root, -half + root), key=abs)


def tower_face(t, side, inset=0.0):
    """A face of the tower as a line: `a` is 0 in its middle."""
    turn = {"front": 0, "north": 90, "south": -90}[side]
    (x, y), h = heading(t["turn"] + turn), t["half"] - inset
    return Line((t["centre"][0] + h * x, t["centre"][1] + h * y), t["turn"] + turn + 90)


def inset(line, d):
    """The same wall line `d` further in."""
    out = Line(line.at(0, d), 0)
    out.w, out.into = line.w, line.into
    return out


def arches(sh):
    """The openings of the arched wall from south to north."""
    ends = zip(sh.piers, sh.piers[1:], strict=False)
    return [masonry.arch(left[1], right[0], sh.plan["crown"]) for left, right in ends]


def walls(sh):
    """The arched wall and the two end walls as one closed shell, and what stands proud of them."""
    p, t, z = sh.plan, sh.thick, (sh.plan["foot"], sh.plan["top"])
    s, n = (
        {"line": e, "out": sh.back(e, 0), "in": sh.back(e, t), **p[k]}
        for k, e in (("south", sh.south), ("north", sh.north))
    )
    skew = [sh.front.reach(e["line"].at(e["out"], 0))[0] - a for e, a in ((s, sh.a0), (n, sh.a1))]
    inner = [sh.front.reach(e["line"].at(e["in"], t))[0] for e in (s, n)]
    rounds = []
    faces = masonry.wall(
        sh.front, (sh.a0, sh.a1), z, t, arches(sh), skew=skew, caps=(False, False),
        joints=[(sh.a0, inner[0]), (inner[1], sh.a1)], rounds=rounds,
    )  # fmt: skip
    # the ends of the arched wall lie in the end walls' faces
    for e, a, look in ((s, sh.a0, -1), (n, sh.a1, 1)):
        ring = [(*sh.front.at(a), z[0]), (*e["line"].at(e["out"]), z[0])]
        ring += [(*q[:2], z[1]) for q in reversed(ring)]
        faces.append(ring[::-1] if look < 0 else ring)
    hold = inset(sh.tower["front"], 0.1), inset(sh.wall, 0.1)
    for e, stop, left in ((s, hold[0], False), (n, hold[1], True)):
        line, far = e["line"], [e["line"].cross(stop, d) for d in (0, t)]
        sign = 1 if left else -1
        gap = sorted((sign * e["leg"], sign * (e["leg"] + e["opening"])))
        ends = (e["out"], far[0]) if left else (far[0], e["out"])
        lean = (e["in"] - e["out"], far[1] - far[0])
        faces += masonry.wall(
            line, ends, z, t, [masonry.flat(*gap, p["crown"])], most=1.0,
            skew=lean if left else lean[::-1], caps=(not left, left),
        )  # fmt: skip
        e["stub"] = [line.at(gap[1 if left else 0], d) for d in (0, t)]
        e["stub"] += [line.at(far[1] - far[0] + far[0], t), line.at(far[0], 0)]
    rings = [corner(sh, s, 0), *(between(sh, i) for i in range(1, 6)), corner(sh, n, 1)]
    proud = [masonry.prism(grown(r, p["impost"]["out"]), *p["impost"]["z"]) for r in rings]
    stubs = [s["stub"], [n["stub"][0], n["stub"][3], n["stub"][2], n["stub"][1]]]
    plinth = p["plinth"]
    proud += [
        masonry.prism(grown(r, plinth["out"]), p["foot"], plinth["top"]) for r in [*rings, *stubs]
    ]
    return [("wall", [*faces, *(f for solid in proud for f in solid)]), ("round wall", rounds)]


def between(sh, i):
    """The outline of a pier between two arches."""
    (a, b), at, t = sh.piers[i], sh.front.at, sh.thick
    return [at(a), at(b), at(b, t), at(a, t)]


def corner(sh, end, north):
    """The outline of a corner pier: a leg of the arched wall and a leg of the end wall."""
    t, line, leg = sh.thick, end["line"], end["leg"]
    if north:
        a = sh.piers[-1][0]
        return [
            sh.front.at(a), line.at(0), line.at(leg), line.at(leg, t),
            line.at(end["in"], t), sh.front.at(a, t),
        ]  # fmt: skip
    b = sh.piers[0][1]
    return [
        line.at(0), sh.front.at(b), sh.front.at(b, t), line.at(end["in"], t),
        line.at(-leg, t), line.at(-leg),
    ]  # fmt: skip


def lobby(sh):
    """The wall behind the arches with its windows, the tower's two faces under the porch, and the
    grey base course along them."""
    p, z, v = sh.plan, (sh.plan["foot"], sh.plan["top"]), sh.plan["vestibule"]
    front, side, wall = (inset(e, -PROUD) for e in (sh.tower["front"], sh.tower["north"], sh.wall))
    edge, nook = side.cross(front), wall.cross(side)
    z0, z1 = p["sill"], p["head"]
    look = {"z": (z0, z1), "back": 0.09, "bar": 0.055, "rail": (z0 + z1) / 2}
    lights = [{"a": a, **look} for a in p["windows"]]
    panels = [
        (wall, (nook - 0.2, wall.cross(inset(sh.north, 0.1))), lights, True),
        (front, (0.3, -edge), p["tower_windows"], False),
        (side, (edge + 0.3, -1.0), [], False),
    ]
    plaster, glass, frames, metal = [], [], [], []
    for line, ends, windows, split in panels:
        # an opening goes on under its sill, so that the wall ends below the sill's top
        drop = [PROUD if split else w["sill"]["tall"] - 0.03 for w in windows]
        cut = [(*w["a"], w["z"][0] - x, w["z"][1]) for w, x in zip(windows, drop, strict=True)]
        made = masonry.panel(line, ends, z, 0.3, cut, 0.15)
        plaster, glass = plaster + made["wall"], glass + made["glass"]
        for w in windows:
            (a, b), posts = w["a"], [sum(w["a"]) / 2] if split else []
            deep = (w["back"], 0.16)
            bars = masonry.frame(line, (a, b, *w["z"]), deep, w["bar"], posts, [w["rail"]])
            frames += [f for bar in bars for f in bar]
            if split:
                plaster += masonry.block(line, (a - 0.02, b + 0.02), (-0.03, 0.1), (z0 - 0.05, z0))
            else:  # the tower's windows have the sills of those outside the porch
                kind = plaster if w["sill"].get("white") else metal
                kind += tower.sill(front, w, a, b)
    base, screen = p["base"], Line((v["front"], 0.0), 90)
    past = inset(sh.south, sh.thick + p["plinth"]["out"]), inset(sh.north, sh.thick)
    courses = (
        (wall, v["side"], wall.cross(past[1]), base["top"]),
        (front, front.cross(past[0]), -edge + base["out"], p["plinth"]["top"]),
        (side, edge + 0.1, side.cross(screen), p["plinth"]["top"]),
    )
    stone = []
    for line, a, b, top in courses:
        cuts = steps(a, b, base["stone"])
        for x, y in zip(cuts, cuts[1:], strict=False):
            joint = (x + 0.004, y - 0.004)
            stone += masonry.block(line, joint, (-base["out"], 0.1), (z[0], top))
    return [
        ("wall", plaster),
        ("glass", glass),
        ("maroon", frames),
        ("silver", metal),
        ("base", stone),
    ]


def fittings(sh):
    """The lights in the ceiling, the lamps on the piers' backs, the plates on the wall."""
    p, t, front, wall = sh.plan, sh.thick, sh.front, inset(sh.wall, -PROUD)
    bronze, lens, dark = [], [], []
    for a in [(a + b) / 2 for a, b in sh.piers[2:6]]:
        way = front.outward(a)
        x = Line(front.at(a, t), math.degrees(math.atan2(*reversed(way))) - 90)
        lamp, z = lambda w, d, h, x=x: masonry.block(x, (-w, w), d, h), p["sconces"]
        bronze += lamp(0.09, (-0.11, 0.02), (z - 0.05, z + 0.07))
        lens += lamp(0.075, (-0.1, -0.01), (z - 0.075, z - 0.05))
    for left, right in zip(sh.piers, sh.piers[1:], strict=False):
        a = (left[1] + right[0]) / 2
        d = front.at(a, t)[0] - p["wall"]
        s, u = front.at(a, t + d / 2)
        if u < p["vestibule"]["side"] + 0.5:
            s, u = front.at(a, t + 0.9)
        for r, h, out in ((0.1, 0.012, bronze), (0.075, 0.027, lens)):
            ring = [(s + r * x, u + r * y) for x, y in (heading(30 * i) for i in range(12))]
            out += masonry.prism(ring, p["ceiling"] - h, p["ceiling"] + 0.01)
    for u, z in p["plates"]:  # a louvred plate, a box beside it, two sockets below
        for x, y, w, h in ((-0.1, 0, 0.1, 0.045), (0.16, 0.02, 0.055, 0.06)):
            dark += masonry.block(
                wall, (u + x - w, u + x + w), (-0.02, 0.02), (z + y - h, z + y + h)
            )
        for x in (-0.12, 0.1):
            low = z - 0.89
            dark += masonry.block(
                wall, (u + x - 0.04, u + x + 0.04), (-0.03, 0.02), (low - 0.06, low + 0.06)
            )
    return [("bronze", bronze), ("lens", lens), ("bronze", dark)]
