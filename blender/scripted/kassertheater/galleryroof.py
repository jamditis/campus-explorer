"""The low roof over the south arcade: one long tiled slope toward the street and a short one toward
the terrace, with the hip between them, and the gutter, fascia, brackets, pipes and flashing. Pure,
like gallery.py."""

from facade import lowroof, masonry
from facade.lines import Line, mitre

from .porch import IN, inset
from .porchroof import ARM, SHORT, clay

PLANE = 60.0  # both slopes are planes: what lies along them needs no joints


class Roof:
    def __init__(self, g):
        self.g, self.r = g, g.plan["roof"]
        self.sides = {"south": g.outer, "east": east(g)}
        self.hall, self.end, self.tower = (inset(e, IN) for e in (g.back, g.hall, g.tower))

    def height(self, side, p):
        """The tiles' height at a point on one of the two slopes."""
        deep = self.sides[side].reach(p)[1] + self.r["eave_out"]
        return self.r["eave"] + self.r["falls"][side] * deep

    def level(self, p):
        return min(self.height(side, p) for side in self.sides)

    def peak(self, line):
        """Where the hip meets the straight wall `line`: its `a`."""
        v0, v1 = (
            self.height("south", line.at(a)) - self.height("east", line.at(a)) for a in (0, 1)
        )
        return -v0 / (v1 - v0)


def east(g):
    """What the short slope and its eave are measured from: a line through the wall's corner that
    is not quite parallel to the end wall."""
    return Line(g.end.start, g.plan["roof"]["east"])


def eave(g, ends=0.02):
    """The path of everything that follows the eave, on the outer face of the arched wall and along
    the end wall: from the deck's stair tower round the corner to the theatre's tower."""
    side, stop = east(g), inset(g.tower, ends)
    q, r = (side.at(side.cross(stop, -o), -o) for o in (0, 1))
    south = g.outer.outward(0)
    return [
        (g.outer.at(g.west + 0.2), south, 0.0),
        (side.start, mitre(south, side.outward(0)), 0.0),
        (q, (r[0] - q[0], r[1] - q[1]), 0.0),
    ]


def tops(g):
    """Both slopes as rings, and the hip from below."""
    roof = Roof(g)
    edge = roof.r["eave_out"] - SHORT
    west, corner, far = (lowroof.out(e, edge)[:2] for e in eave(g, IN))
    hall, end, tower = roof.hall, roof.end, roof.tower
    peak = tower.at(roof.peak(tower))
    behind = [tower.at(tower.cross(end)), end.at(end.cross(hall)), hall.at(g.west + 0.2)]
    south = [(*p, roof.height("south", p)) for p in (west, corner, peak, *behind)]
    return [south, [south[1], (*far, roof.height("east", far)), south[2]]], south[1:3]


def covering(g):
    """Tiles, their ends along both eaves, the caps on the hip, and the ceiling under them."""
    r, path, ends = g.plan["roof"], eave(g, 0.0), []
    hang = r["eave_out"]
    slopes, hip = tops(g)
    sides, under = lowroof.body(slopes, g.plan["ceiling"])
    for i, (side, line) in enumerate((("south", g.outer), ("east", east(g)))):
        a, b = (line.reach(lowroof.out(path[k], hang)[:2])[0] for k in (i, i + 1))
        ends += lowroof.ends(line, a, b, hang, r["eave"], r["falls"][side], r["tile"])
    return [("tile", [*slopes, *sides]), ("wall", under), *clay(ends, [hip])]


def edges(g):
    """The soffit, the fascia, the gutter and the flashing along the walls above."""
    path = eave(g)
    soffit, board, gutter = lowroof.boards(g.plan["roof"])
    metal, white = flashing(g)
    return [
        ("soffit", lowroof.sweep(path, soffit)),
        ("maroon", lowroof.sweep(path, board)),
        ("gutter", lowroof.sweep(eave(g, -0.1), gutter)),
        ("zinc", metal),
        ("wall", white),
    ]


def flashing(g):
    """The metal where the tiles meet the hall and the tower, and the white band over it on the
    tower, which follows the roof's slope under the big window: below that band the metal is turned
    up higher, on the hall's narrow end hardly at all."""
    roof, metal, band = Roof(g), g.plan["roof"]["flashing"], g.plan["roof"]["band"]
    hall, tower, top, level = g.hall, g.tower, roof.peak(g.tower), roof.level
    runs = {
        "wall": [(g.back, g.west + 0.2, g.corner)],
        "end": [(hall, hall.cross(g.back), hall.cross(tower))],
        "beside": [(tower, tower.cross(hall), top), (tower, top, band["from"])],
        "tower": [(tower, band["from"], band["to"])],
    }
    faces = lowroof.apron([r for run in runs.values() for r in run], level, metal["apron"], PLANE)
    for key, run in runs.items():
        faces += lowroof.flash(run, level, -0.12, metal[key], 0.02, PLANE)
    return faces, lowroof.flash(runs["tower"], level, *band["over"], 0.035)


def brackets(g):
    """An arm at every pier, the last one beside the corner."""
    arms = [(o, h + g.plan["roof"]["soffit"]) for o, h in ARM]
    places = [*g.piers, g.middles[-1] + g.plan["arches"]["pitch"] / 2]
    faces = [f for a in places for f in lowroof.bracket(g.outer, a, 0.14, arms)]
    return [("maroon", faces)]


def pipes(g):
    """The downspouts, each a run of points and the wall's direction: at three piers two arms from
    the gutter that join before the wall, and from there one pipe down to the ground."""
    r, off, elbow, out = g.plan["roof"], g.plan["downspouts"]["off"], 134.85, []
    lip, top = r["gutter"]["out"] - 0.07, r["gutter"]["z"][0] + 0.02
    for i in g.plan["downspouts"]["piers"]:
        a, low = g.piers[i - 1], g.outer.at(g.piers[i - 1], -off)
        for side, rest in ((-0.2, [(*low, g.plan["downspouts"]["foot"])]), (0.2, [])):
            arm = g.outer.at(a + side, -lip)
            out.append(([(*arm, top), (*arm, top - 0.2), (*low, elbow), *rest], g.outer.w))
    return out


def straps(g):
    """What holds the downspouts to their piers."""
    d, impost = g.plan["downspouts"], g.plan["impost"]
    places = [g.piers[i - 1] for i in d["piers"]]
    return [f for a in places for f in masonry.strap(g.outer, a, impost)]
