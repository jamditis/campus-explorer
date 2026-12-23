"""The low roof over the front porch: clay tiles on a cone that is concentric with the arches, a hip
at each end, and the gutter, fascia, brackets, pipes and flashing. Pure, like porch.py."""

from facade import lowroof, masonry
from facade.lines import mitre, steps

from .porch import IN, inset

CAPS = 0.334, 0.125, 0.05  # on the hips: from one to the next, half their width, over the hip
SHORT = 0.08  # how far before the ends of its lowest tiles the roof's body stops


class Roof:
    def __init__(self, sh):
        self.sh, self.r = sh, sh.plan["roof"]
        self.at_wall = {k: inset(v, IN) for k, v in sh.tower.items()} | {"main": inset(sh.wall, IN)}

    def hang(self, side):
        """How far the tiles go out over the wall under them."""
        return self.r["eave_out"] * self.sh.plan.get(side, {}).get("over", 1.0)

    def height(self, side, p):
        """The tiles' height at a point on the front's cone or on the plane of an end."""
        line = {"front": self.sh.front, "south": self.sh.south, "north": self.sh.north}[side]
        return self.r["eave"] + self.r["falls"][side] * (line.reach(p)[1] + self.hang(side))

    def level(self, p):
        """The roof's height at a point: the lowest of its three faces."""
        return min(self.height(k, p) for k in ("front", "south", "north"))

    def _zero(self, a, f):
        """How far behind the arches' face `f`, which is linear along the radius at `a`, is 0."""
        v0, v1 = (f(self.sh.front.at(a, d)) for d in (0, 1))
        return -v0 / (v1 - v0)

    def ridge(self, a, side):
        d = self._zero(a, lambda p: self.height("front", p) - self.height(side, p))
        return self.sh.front.at(a, d)

    def apex(self, side, line, lo, hi):
        """Where a hip meets the wall `line`, between two places on it: found by halving."""

        def gap(x):
            return self.height("front", line.at(x)) - self.height(side, line.at(x))

        low = gap(lo)
        for _ in range(50):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if (gap(mid) > 0) == (low > 0) else (lo, mid)
        return line.at((lo + hi) / 2)


def eave(sh, ends=0.02):
    """The path of everything that follows the eave, on the walls' outer faces. The eaves of the end
    walls stand out a little less than the front's: `over` times as far."""
    path = []
    ways = [sh.front.outward(sh.a0), sh.front.outward(sh.a1)]
    south, north = sh.south.outward(0), sh.north.outward(0)

    def end(line, stop, over):
        q, r = (line.at(line.cross(stop, -o), -o) for o in (0, over))
        return q, (r[0] - q[0], r[1] - q[1]), 0.0

    over = [sh.plan[k]["over"] for k in ("south", "north")]
    path.append(end(sh.south, inset(sh.tower["front"], ends), over[0]))
    path.append((sh.south.start, mitre(south, ways[0], over[0]), 0.0))
    for a in steps(sh.a0, sh.a1, 0.4)[1:-1]:
        path.append((sh.front.at(a), sh.front.outward(a), 0.0))
    path.append((sh.north.start, mitre(north, ways[1], over[1]), 0.0))
    path.append(end(sh.north, inset(sh.wall, ends), over[1]))
    return path


def tops(sh):
    """The tiled faces: {"south": ring, "front": strips, "north": ring} and both hips from below."""
    roof, path = Roof(sh), eave(sh, IN)
    edge = roof.r["eave_out"] - SHORT
    tower, nook, main = (roof.at_wall[k] for k in ("front", "north", "main"))
    ends = [lowroof.out(path[i], edge)[:2] for i in (0, 1, -2, -1)]
    peaks = [
        roof.apex("south", tower, 0.0, tower.cross(nook)),
        roof.apex("north", main, main.cross(nook), sh.north.start[1]),
    ]
    turn = [
        sh.front.reach(p)[0]
        for p in (ends[1], peaks[0], tower.at(tower.cross(nook)), nook.at(nook.cross(main)),
                  peaks[1], ends[2])
    ]  # fmt: skip
    over = [
        lambda a: roof.ridge(a, "south"),
        *(lambda a, w=w: sh.front.at(a, roof._zero(a, lambda p: w.reach(p)[1]))
          for w in (tower, nook, main)),
        lambda a: roof.ridge(a, "north"),
    ]  # fmt: skip

    def lift(p, side="front"):
        return (*p, roof.height(side, p))

    low, high, starts = [], [], []
    for a, b, top in zip(turn, turn[1:], over, strict=False):
        starts.append(len(low))
        for x in steps(a, b, 0.4)[:-1]:
            low.append(lift(sh.front.at(x, -edge)))
            high.append(lift(top(x)))
    low[0] = high[0] = lift(ends[1])  # both hips end in the corners of the eave
    low.append(lift(ends[2]))
    high.append(low[-1])
    strips = []
    for j in range(len(low) - 1):
        ring = [low[j], low[j + 1], high[j + 1], high[j]]
        strips.append([p for k, p in enumerate(ring) if p != ring[k - 1]])
    hips = high[: starts[1] + 1], high[starts[4] :][::-1]
    south = [lift(ends[0], "south"), *hips[0]]
    north = [lift(ends[3], "north"), *reversed(hips[1])]
    return {"south": south, "front": strips, "north": north}, hips


def covering(sh):
    """Tiles, their ends along the eave, the caps on the hips, and the ceiling under them."""
    r, p, roof = sh.plan["roof"], sh.plan, Roof(sh)
    faces, hips = tops(sh)
    tiled = [faces["south"], *faces["front"], faces["north"]]
    sides, under = lowroof.body(tiled, p["ceiling"])
    path, tiles = eave(sh, 0.0), []
    for side, line in (("south", sh.south), ("front", sh.front), ("north", sh.north)):
        i, j = {"south": (0, 1), "front": (1, -2), "north": (-2, -1)}[side]
        a, b = (line.reach(lowroof.out(path[k], r["eave_out"])[:2])[0] for k in (i, j))
        tiles += lowroof.ends(line, a, b, roof.hang(side), r["eave"], r["falls"][side], r["tile"])
    return [("tile", [*tiled, *sides]), ("wall", under), *clay(tiles, hips)]


def clay(tiles, hips):
    """The faces of single tiles and of the caps on `hips`; the lowest cap of a hip is closed."""
    skin, shut, dark = [], [], []
    for hip in hips:
        first, *more = lowroof.ridge(hip, *CAPS)
        skin, shut = skin + first[0], [*shut, *first[1], first[2]]
        tiles = tiles + more
    for a, b, c in map(lowroof.opened, tiles):
        skin, shut, dark = skin + a, shut + b, [*dark, c]
    return [("round tile", skin), ("tile", shut), ("shade", dark)]


def edges(sh):
    """The soffit, the fascia, the gutter and the flashing along the walls above."""
    r, path = sh.plan["roof"], eave(sh)
    soffit, board, gutter = lowroof.boards(r)
    metal, white = flashing(sh, lowroof.out(path[-1], r["fascia_out"])[:2])
    return [
        ("soffit", lowroof.sweep(path, soffit)),
        ("maroon", lowroof.sweep(path, board)),
        ("gutter", lowroof.sweep(eave(sh, -0.1), gutter)),
        ("zinc", metal),
        ("wall", white),
    ]


def flashing(sh, stop):
    """The metal where the tiles meet the walls above, and the white band that follows the south
    slope under the tower's big window; the metal is turned up higher below that band."""
    roof, r, (front, side, wall) = Roof(sh), sh.plan["roof"], (
        sh.tower["front"], sh.tower["north"], sh.wall,
    )  # fmt: skip

    metal, band, level = r["flashing"], r["band"], roof.level
    hip = front.reach(tops(sh)[1][0][-1][:2])[0]
    under = [(front, band["from"], band["to"])]
    rest = [
        (front, band["to"], hip),
        (front, hip, front.cross(side)),
        (side, side.cross(front), side.cross(wall)),
        (wall, wall.cross(side), wall.reach(stop)[0]),
    ]
    faces = lowroof.apron(under + rest, level, metal["apron"])
    faces += lowroof.flash(under, level, -0.12, metal["tower"], 0.02)
    faces += lowroof.flash(rest, level, -0.12, metal["wall"], 0.02)
    return faces, lowroof.flash(under, level, *band["over"], 0.035)


ARM = (  # the ogee of a bracket: out from the wall, under the soffit
    (-0.03, -0.34), (0.03, -0.335), (0.1, -0.30), (0.2, -0.22), (0.3, -0.15), (0.37, -0.09),
    (0.45, -0.03), (0.57, -0.008), (0.57, 0.02), (0.37, 0.02), (0.3, -0.04), (0.2, -0.09),
    (0.1, -0.14), (-0.03, -0.165),
)  # fmt: skip


def brackets(sh):
    """An arm at every pier, a second one round each corner, and one on each end's stub."""
    arms = [(o, h + sh.plan["roof"]["soffit"]) for o, h in ARM]
    places = [(sh.front, (a + b) / 2) for a, b in sh.piers[1:-1]]
    for line, k, sign, corner in (
        (sh.south, "south", -1, sh.a0),
        (sh.north, "north", 1, sh.a1),
    ):
        front, near, far = sh.plan[k]["arms"]
        places += [(sh.front, corner - sign * front), (line, sign * near), (line, sign * far)]
    faces = [f for line, a in places for f in lowroof.bracket(line, a, 0.14, arms)]
    return [("maroon", faces)]


def pipes(sh):
    """The downspouts, each a run of points and the wall's direction beside it: at every second
    pier, and at each end of the gutter down the corner between the end wall and the wall behind,
    with a kick away from both at the foot. With them the white boots they end in and what holds
    them to the piers."""
    p, front, off = sh.plan, sh.front, sh.plan["downspouts"]["off"]
    top, elbow, foot = p["roof"]["gutter"]["z"][0], 134.87, 132.04
    lip, runs, boots, straps = p["roof"]["gutter"]["out"] - 0.07, [], [], []

    def boot(line, a, half, d):
        boots.extend(masonry.block(line, (a - half, a + half), d, (p["foot"], 132.08)))

    for i in p["downspouts"]["piers"]:
        a = sum(sh.piers[i - 1]) / 2
        out, low = front.at(a, -lip), front.at(a, -off)
        run = [(*out, top + 0.02), (*out, top - 0.22), (*low, elbow), (*low, foot)]
        x, y = front.outward(a)
        runs.append((run, (-y, x)))
        boot(front, a, 0.085, (-off - 0.085, 0.0))
        straps += masonry.strap(front, a, p["impost"])
    for line, k, sign in ((sh.south, "south", -1), (sh.north, "north", 1)):
        out, low = (line.at(sign * p[k][q][0], -p[k][q][1]) for q in ("outlet", "pipe"))
        end, (high, deep) = tuple(p[k]["foot"]), p[k]["kick"]
        run = [
            (*out, top + 0.02), (*out, top - 0.27), (*low, elbow), (*low, high),
            (*end, deep), (*end, foot),
        ]  # fmt: skip
        runs.append((run, line.w))
        a, d = line.reach(end)
        boot(line, a, 0.065, (d - 0.065, d + 0.065))
    return runs, boots, straps
