"""What stands along a town's streets and before its houses: props of the street kit (tools/kit),
placed by rule from the plan, the map and the place's own `streetscape.py`. Only the places go into
the model (`propList` of each square); the viewer draws the kit's models there (viewer/props.js).

Every spot is asked for: nothing stands in a wall, a door's way, a trunk, a street or another prop.
UNVERIFIED: every spot that is not a thing of the map (`streets.json`), and which car, bush or fence
it is. A choice comes from a number made of its own place, so a build gives the same town again.
"""

import json
import math
import zlib
from pathlib import Path

import dips
import verges
from shapely import prepare
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points, substring, unary_union
from shapely.strtree import STRtree

KIT = Path(__file__).parents[1] / "kit"
ROW = 9  # numbers of a prop in the list (viewer/props-math.js)
# car paint as sold in the 2020s, by share: white, black, greys, silver, blue, red, green, tan
TINTS = ["#e9e9e6"] * 5 + ["#17181a"] * 5 + ["#55585c"] * 4 + ["#8d9196"] * 3 + ["#b9bcbf"] * 3 + [
    "#1f3354", "#2c4a7a", "#7a1518", "#a3231f", "#26382f", "#8a8069", "#3a2b26"]  # fmt: skip
CARS = (["car_sedan"] * 5 + ["car_crossover"] * 7 + ["car_suv"] * 4 + ["car_hatch"] * 3
        + ["car_minivan"] * 2 + ["car_pickup"] * 2)  # fmt: skip
LONG = {"car_van": 6.0, "car_pickup": 5.9, "car_suv": 5.1, "car_minivan": 5.2}

MOUTH = 20.0  # metres: signs of one side that stand nearer and look one way are of one street mouth
SLANTS = [k / 5 for k in range(-4, 5)]  # how far a front walk goes along the street as it goes in


def dice(*key):
    """A number from 0 to 1 of its own for each key."""
    return zlib.crc32("/".join(map(str, key)).encode()) % 99991 / 99991


def pick(rows, *key):
    return rows[int(dice(*key) * len(rows))]


# what belongs in a roadway: cars, covers, the paddles at a crossing, lights over it
ON_ROAD = ("car_", "manhole", "hatch_storm", "sign_centre", "beacon_head")
# half the length and width of what lies flat on the ground (tools/kit)
PLATES = {"hatch_storm": (0.3, 0.6), "manhole": (0.33, 0.33), "grate_tree": (0.75, 0.75)}


class Props:
    def __init__(self, p):
        self.p, self.rows, self.spots, self.last = p, [], {}, None
        self.says = {}  # the number of a row: what its slots for words say (tools/kit/words.py)
        self.kinds = kinds()
        self.planted = set()  # houses whose look names the plants before them (plants.py)
        self.edges = {}  # what a look says of the hedge or fence at the walk: its kind, "" for none

    def ready(self, road, built):
        """The ground is known: what a prop must keep off. `built`: outlines of all buildings."""
        self.road, self.built = road, built
        laid = getattr(self.p, "laid", {})
        self.walk, self.lawn = (laid.get(k) or self.p.shape(k) for k in ("pave", "lawn"))
        for s in (self.road, self.built, self.walk, self.lawn):
            prepare(s)
        for t in self.p.d["trees"]:
            self.hold(t[0], t[1], 0.45)

    def also(self, rings):
        """More walls: the porches and bays of the houses, known when those are built."""
        self.built = unary_union([self.built, *(Polygon(r).buffer(0) for r in rings)])
        prepare(self.built)

    def hold(self, x, y, r):
        self.spots.setdefault((int(x // 8), int(y // 8)), []).append((x, y, r))

    def clear(self, x, y, r):
        """Nothing stands within `r` of the spot, and no wall."""
        i, j = int(x // 8), int(y // 8)
        near = (
            s for a in (-1, 0, 1) for b in (-1, 0, 1) for s in self.spots.get((i + a, j + b), ())
        )
        return all(
            math.dist((x, y), s[:2]) >= r + s[2] for s in near
        ) and not self.built.intersects(Point(x, y).buffer(r))

    def put(self, kind, x, y, turn, r=0.3, scale=1.0, tint=-1, lie=0.0, always=False, on=None):
        """A prop that faces `turn` (radians), if its spot is free. `lie`: over so many metres it
        lies on the slope. `on`: the spot of what carries it, whose ground gives its height."""
        if kind not in self.kinds:
            raise KeyError(f"the kit has no {kind} (viewer/kit.json)")
        if not always and not self.clear(x, y, r):
            return False
        self.hold(x, y, r)
        at = on or (x, y)
        z, pitch, roll = getattr(self.p, "top", self.p.z)(*at), 0.0, 0.0
        roadway, under = getattr(self.p, "sunk", None) or (None, 0.0)
        if roadway is not None and roadway.contains(Point(at)):
            # a car or a drain stands on the roadway, not at the height of the walk
            z = self.p.z(*at) - under
        if lie:
            c, s, e = math.cos(turn), math.sin(turn), lie / 2
            rise = self.p.z(x + c * e, y + s * e) - self.p.z(x - c * e, y - s * e)
            side = self.p.z(x - s * e, y + c * e) - self.p.z(x + s * e, y - c * e)
            pitch, roll = -math.atan2(rise, lie), math.atan2(side, lie)
        net = getattr(self.p, "net", None)
        flat = net and kind in PLATES and net.plate(x, y, turn, PLATES[kind], z)
        if flat:
            z, pitch, roll = flat
        if isinstance(tint, str):
            tint = int(tint[1:], 16)
        self.rows.append([kind, x, y, z, turn, scale, tint, pitch, roll])
        return True

    def grow(self, kind, x, y, z, turn, scale=1.0, tint=-1):
        """A plant of a bed at the height `z`: it asks for no spot and takes none."""
        if kind not in self.kinds:
            raise KeyError(f"the kit has no {kind} (viewer/kit.json)")
        tint = int(tint[1:], 16) if isinstance(tint, str) else tint
        self.rows.append([kind, x, y, z, turn, scale, tint, 0.0, 0.0])

    def in_the_road(self, deep=0.1):
        """[(kind, x, y)] of what stands upright `deep` metres or more inside the roadway."""
        road = self.road.buffer(-deep)
        prepare(road)
        feet = [(*r[:3],) for r in self.rows if not r[0].startswith(ON_ROAD)]
        feet += [("tree", *t[:2]) for t in self.p.d["trees"]]
        return [q for q in feet if road.contains(Point(q[1], q[2]))]

    def in_the_paint(self):
        """[(kind, x, y)] of what lies or stands in the bars of a crossing."""
        bars = [Polygon(r[0]) for r in self.p.d["white"]]
        tree = STRtree([b for b in bars if 1.2 < b.area < 2.2])
        return [r[:3] for r in self.rows
                if len(tree.query(Point(r[1:3]), predicate="dwithin", distance=0.3))]  # fmt: skip

    def car(self, x, y, turn, *key, kind=None):
        kind = kind or pick(CARS, "car", *key)
        tint = "#efefec" if kind == "car_van" else pick(TINTS, "tint", *key)
        if tint == self.last:  # two alike side by side look copied
            tint = pick(TINTS, "again", *key)
        self.last = tint
        e = LONG.get(kind, 4.8) / 2 - 1.0
        c, s = math.cos(turn), math.sin(turn)
        ends = [(x + c * k, y + s * k) for k in (-e, 0, e)]
        if not all(self.clear(*q, 0.95) for q in ends):
            return False
        for q in ends:
            self.hold(*q, 0.95)
        return self.put(kind, x, y, turn, tint=tint, lie=2.7, always=True)

    def keep(self, wanted):
        """Leaves the rows for which `wanted(row)` is true; what they say goes with them."""
        rows = [(n, row) for n, row in enumerate(self.rows) if wanted(row)]
        self.says = {k: self.says[n] for k, (n, _) in enumerate(rows) if n in self.says}
        self.rows = [row for _, row in rows]

    def square(self, i, j, cell, origin):
        """The list of one square of the map, of all with i None, y up, as the viewer reads it."""
        at = lambda row: (math.floor(row[1] / cell), math.floor(row[2] / cell))  # noqa: E731
        own = [n for n, row in enumerate(self.rows) if i is None or at(row) == (i, j)]
        says = {k: self.says[n] for k, n in enumerate(own) if n in self.says}
        return listed([self.rows[n] for n in own], origin) | ({"says": says} if says else {})


def listed(rows, origin):
    """Rows of (kind, x, y, z, turn, scale, tint, pitch, roll) as the viewer reads them, y up."""
    kinds, out = [], []
    for kind, x, y, z, turn, scale, tint, pitch, roll in rows:
        if kind not in kinds:
            kinds.append(kind)
        out += [
            kinds.index(kind),
            round(x + origin[0], 2),
            round(z, 3),
            round(-y - origin[1], 2),
            round(turn % math.tau, 3),
            round(scale, 2),
            tint,
            round(pitch, 3),
            round(roll, 3),
        ]
    return {"kinds": kinds, "rows": out}


class Curb:
    """One run of a street's edge: `at(s, off)` is the point `s` metres along it and `off` metres
    from the roadway (under 0: on it); the traffic beside it runs the same way."""

    def __init__(self, line, street):
        self.line, self.len, self.street = line, line.length, street

    def at(self, s, off=0.0):
        a, b = (self.line.interpolate(min(max(s + e, 0), self.len)) for e in (-0.4, 0.4))
        d = a.distance(b) or 1.0
        u = ((b.x - a.x) / d, (b.y - a.y) / d)
        q = self.line.interpolate(s)
        return (q.x + u[1] * off, q.y - u[0] * off), math.atan2(u[1], u[0])


def curbs(road, streets):
    """The edges of the roadway, each with the street it belongs to."""
    lines = [LineString(s["line"]) for s in streets]
    tree, out = STRtree(lines), []
    rings = [Polygon(r) for g in getattr(road, "geoms", [road]) for r in g.interiors]
    isles = unary_union([r.buffer(0.3) for r in rings if r.area < 700])  # nothing stands on them
    for run in verges.runs(road):
        mid = run.interpolate(run.length / 2)
        if run.length < 6 or isles.contains(mid):
            continue
        i = tree.nearest(mid)
        if lines[i].distance(mid) < 16:
            out.append(Curb(run, streets[i]))
    return out


def inside(p, q):
    return p.x0 < q[0] < p.x1 and p.y0 < q[1] < p.y1


def thin(bar):
    """The direction across a bar of paint: along its short side."""
    q = list(bar.minimum_rotated_rectangle.exterior.coords)
    a, b = min(zip(q, q[1:], strict=False), key=lambda e: math.dist(*e))
    d = math.dist(a, b)
    return (b[0] - a[0]) / d, (b[1] - a[1]) / d


def bits(four, n, k):
    """A four-cornered plate cut in `n` by `k` pieces."""

    def at(a, b):
        (p, q, r, s), (a, b) = four, (a / n, b / k)
        return tuple(
            (1 - a) * ((1 - b) * p[i] + b * s[i]) + a * ((1 - b) * q[i] + b * r[i]) for i in (0, 1)
        )

    for i in range(n):
        for j in range(k):
            yield [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)]


def along(curb, step, first, last):
    s = first
    while s <= curb.len - last:
        yield s
        s += step


def twice(a, b):
    """Whether two signs of a corner (kind, side of the driver, spot, way of the look) are one: the
    map draws a wide street mouth as two lines, and each brings the set that stands there once."""
    along = a[3][0] * b[3][0] + a[3][1] * b[3][1]
    return a[:2] == b[:2] and math.dist(a[2], b[2]) < MOUTH and along > math.cos(math.radians(50))


class Streets:
    """The rules for a street's side. `look`: the place's streetscape module."""

    def __init__(self, props, streets, look):
        self.x, self.p, self.look = props, props.p, look
        self.curbs = curbs(props.road, streets["streets"])
        self.map = streets
        laid = getattr(self.p, "laid", {})  # as drawn, which is not as surveyed
        yards = [laid.get(k) or self.p.shape(k) for k in ("yard", "lot")]
        self.drives = unary_union(yards)
        prepare(self.drives)
        self.corners = [Point(c) for c in streets["crossing"]]
        bars = (Polygon(r[0]) for r in self.p.d["white"])
        self.bars = STRtree([b for b in bars if 1.2 < b.area < 2.2])  # of the crossings
        self.lost = []  # signs of a corner that found no spot
        self.wires, self.no_stop = [], []  # (curb, from, to): where the curb is painted

    def shopping(self, q):
        return self.look.CENTER.contains(Point(q))

    def drive(self, c, s, half=0.0):
        """Whether a driveway meets the curb within `half` metres of `s`, or the curb is low."""
        dip = getattr(self.p, "dip", None)
        if dip and dip.low(c.at(s)[0], half):
            return True
        return any(self.drives.contains(Point(c.at(s + e, 1.2)[0])) for e in {-half, 0.0, half})

    def front(self, c, s, half=0.0):
        """Whether a front walk leads from the street's walk to a building, within `half` metres of
        `s`: paving that goes in, with none beside it (the forecourt of a shop is broad)."""

        def paved(e, k, off, side=0.0):
            return self.paved(c.at(s + e + k * (off - 3) + side, off)[0])

        return any(
            all(paved(e, k, off) for off in (4.0, 5.0, 6.5, 8.0))
            and not (paved(e, k, 6.5, -4.0) or paved(e, k, 6.5, 4.0))
            for e in ((0.0,) if not half else (-half, -half / 2, 0.0, half / 2, half))
            for k in SLANTS
        )

    def fronts(self):
        """The spots at the curb before front walks and house doors, where nothing may stand."""
        n = 0
        for c in self.curbs:
            for s in along(c, 1.0, 2.0, 2.0):
                if self.front(c, s):
                    self.x.hold(*c.at(s, 0.7)[0], 0.8)
                    n += 1
        tree = STRtree([c.line for c in self.curbs])
        for _, a, b, *doors in self.p.homes:
            d = math.dist(a, b) or 1.0
            out = ((b[1] - a[1]) / d, (a[0] - b[0]) / d)  # the front wall looks this way
            for q in doors:
                ray = LineString([q, (q[0] + out[0] * 25, q[1] + out[1] * 25)])
                hits = [(ray.intersection(self.curbs[i].line), i) for i in tree.query(ray)]
                hits = [(Point(q).distance(g), i) for g, i in hits if not g.is_empty]
                if hits:
                    far, i = min(hits)
                    at = Point(q[0] + out[0] * far, q[1] + out[1] * far)
                    c = self.curbs[i]
                    self.x.hold(*c.at(c.line.project(at), 0.7)[0], 0.6)
                    n += 1
        return n

    def crossing(self, q, r):
        return any(math.dist((c.x, c.y), q) < r for c in self.corners)

    def paved(self, q):
        return self.x.walk.contains(Point(q))

    def beside(self, q):
        """Ground beside a street: a walk or its strip of lawn."""
        c = Point(q)
        return self.x.walk.contains(c) or self.x.lawn.contains(c)

    # ---- each thing in its turn: the first ones have the best spots ----
    def lamps(self):
        """The lamps of each street, of the kinds and as far apart as the place says (`look.lamp`
        gets the street's name, a spot, the way its walk looks from the street)."""
        n = 0
        for c in self.curbs:
            (q, t) = c.at(c.len / 2, 0.75)
            step = (self.look.lamp(c.street["name"], q, (math.sin(t), -math.cos(t))) or (0, 20))[1]
            for s in along(c, step, min(7.0, c.len / 2), 5.0):
                q, t = c.at(s, 0.75)
                kinds = self.look.lamp(c.street["name"], q, (math.sin(t), -math.cos(t)))
                if kinds and self.beside(q) and not self.drive(c, s, 1.5):
                    n += self.x.put(pick(kinds[0], "lamp", *q), *q, t + math.pi / 2, 0.5)
        return n

    def nearest(self, q, reach):
        """The curb next to a spot and the metres along it, or None."""
        c = min(self.curbs, key=lambda c: c.line.distance(Point(q)))
        return (c, c.line.project(Point(q))) if c.line.distance(Point(q)) < reach else None

    def known(self, rows):
        """Things at the curb whose spots are known: [(kind, spot, metres from the curb, turn
        against the way to the street)]."""
        n = 0
        for kind, spot, off, turn in rows:
            hit = self.nearest(spot, 14)
            for e in (0, 1, -1, 2, -2, 3, -3, 4, -4) if hit else ():
                q, t = hit[0].at(hit[1] + e, off)
                if self.beside(q) and self.x.put(kind, *q, t + math.pi / 2 + turn, 0.45):
                    if kind.startswith("hydrant"):
                        self.x.hold(*hit[0].at(hit[1] + e, -1.2)[0], 2.4)
                        self.no_stop.append((hit[0], hit[1] + e - 3, hit[1] + e + 3))
                    n += 1
                    break
        return n

    def signs(self, rows):
        """Signs seen beside the road: [(kind, spot, the way the driver looks who reads it)]."""
        n = 0
        for kind, spot, heading in rows:
            hit, face = self.nearest(spot, 14), math.radians(270 - heading)
            for e in (0, 1, -1, 2, -2, 3, -3) if hit else ():
                q = hit[0].at(hit[1] + e, 0.65)[0]
                if self.beside(q) and self.x.put(kind, *q, face, 0.3):
                    n += 1
                    break
            else:
                self.lost.append((kind, *spot, heading))
        return n

    def middle(self, spots):
        """The paddles for people on foot on the centre line."""
        n = 0
        lines = [LineString(s["line"]) for s in self.map["streets"]]
        for spot in spots:
            line = min(lines, key=Point(spot).distance)
            s = line.project(Point(spot))
            a, b = line.interpolate(max(s - 1, 0)), line.interpolate(s + 1)
            q = line.interpolate(s)
            n += self.x.put("sign_centre", q.x, q.y, math.atan2(b.y - a.y, b.x - a.x), 0.3)
        return n

    def border(self, name, box4, toward, rows):
        """A long fence or hedge behind the walk of one side of a street, inside a box of the plan.
        `rows`: [(kind, its length, metres behind the walk)]."""
        n, (x0, y0, x1, y1) = 0, box4
        for c in self.curbs:
            q, t = c.at(c.len / 2)
            if c.street["name"] != name or math.sin(t) * toward[0] - math.cos(t) * toward[1] < 0.5:
                continue
            for kind, long, back in rows:
                for s in along(c, long, long / 2, long / 2):
                    q, t = c.at(s)
                    if not (x0 < q[0] < x1 and y0 < q[1] < y1) or self.drive(c, s, long / 2):
                        continue
                    off = next((o / 4 for o in range(4, 32) if self.x.lawn.contains(
                        Point(c.at(s, o / 4)[0])) and not self.paved(c.at(s, o / 4 + 1.5)[0])
                        and o / 4 > 2.2), None)  # fmt: skip
                    if off:
                        at, _ = c.at(s, off + back)
                        wide = Point(at).buffer(0.36 if "hedge" in kind else 0.05)
                        if self.x.clear(*at, 0.15) and self.x.lawn.contains(wide):
                            n += self.x.put(kind, *at, t + math.pi / 2, 0.0, always=True)
        return n

    def hydrants(self):
        n = 0
        for c in self.curbs:
            for s in along(c, 125.0, min(14.0, c.len / 2), 5.0):
                q, t = c.at(s, 0.65)
                near = any(math.dist(q, k[1]) < 50 for k in self.look.KNOWN if "hydrant" in k[0])
                if self.beside(q) and not near and not self.drive(c, s, 2):
                    if self.x.put(self.look.hydrant(c.street["name"]), *q, t + math.pi / 2, 0.45):
                        self.x.hold(*c.at(s, -1.2)[0], 2.4)  # nobody parks before it
                        self.no_stop.append((c, s - 3, s + 3))
                        n += 1
        return n

    def corner_signs(self):
        """The signs that stand at the corners as somebody saw them (`look.CORNERS`: which, the
        middle of the corner, the way the driver looks), each with the street's name beside it. At
        a row that begins with "at" the STOP sign stands at that very spot, with no name; one that
        begins with "names" is a name sign there, with the driver's street and the one across (None:
        that blade is blank)."""
        n, stand = 0, []
        for which, x, y, heading, *streets in self.look.CORNERS:
            u = math.sin(math.radians(heading)), math.cos(math.radians(heading))
            face = math.atan2(-u[1], -u[0])
            if which == "names":
                if self.x.put(self.name_sign((x, y)), x, y, face, 0.3):
                    n += 1
                    both = zip(("own", "cross"), streets, strict=True)
                    self.x.says[len(self.x.rows) - 1] = {k: v for k, v in both if v}
                else:
                    self.lost.append(("street name", x, y, heading, 1))
                continue
            if which == "at":
                n += self.x.put("sign_stop", x, y, face, 0.3, always=True)
                stand.append(("sign_stop", 1, (x, y), u))
                continue
            way = self.approach((x, y), u)
            kind = "sign_yield" if which == "yield" else "sign_stop"
            for side in (1,) if which == "right" else (1, -1):
                spot = way and self.before_the_corner(way, side)
                if not spot:
                    self.lost.append((which, x, y, heading, side))
                    continue
                q, (c, s) = spot
                if any(twice((kind, side, q, (c, s)), other) for other in stand):
                    self.lost.append(("a second " + kind, x, y, heading, side))
                    continue
                stand.append((kind, side, q, (c, s)))
                face = math.atan2(-s, -c)
                n += self.x.put(kind, *q, face, 0.3, always=True)
                name = (q[0] - c * 1.6 + s * 0.1, q[1] - s * 1.6 - c * 0.1)
                if side > 0 and self.beside(name):
                    own, cross = self.names((x, y), u)
                    if not (own and cross):
                        self.lost.append(("street name", x, y, heading, side))
                    elif self.x.put(self.name_sign(name), *name, face, 0.3):
                        self.x.says[len(self.x.rows) - 1] = {"own": own, "cross": cross}
        return n

    def name_sign(self, at):
        """The kind of street name sign at a spot (`look.name_sign`, where a place has two)."""
        return getattr(self.look, "name_sign", lambda _: "sign_street_name")(at)

    def names(self, corner, u):
        """The names of the street on which a driver comes to `corner` looking along `u`, and of the
        one that crosses it: of the lines of the map near the corner, that most nearly along `u`
        and, of those with another name, that most nearly across."""
        rows = []
        for s in self.map["streets"]:
            line = LineString(s["line"])
            far = line.distance(Point(corner))
            if far > 14 or not s["name"]:
                continue
            at = line.project(Point(corner))
            a, b = line.interpolate(max(at - 9, 0)), line.interpolate(at + 9)
            d = a.distance(b) or 1.0
            rows.append((abs((b.x - a.x) * u[0] + (b.y - a.y) * u[1]) / d, -far, s["name"]))
        if not rows:
            return None, None
        way = self.approach(corner, u, True)
        own = way or max(rows)[2]
        return own, min((r for r in rows if r[2] != own), default=(0, 0, None))[2]

    def approach(self, corner, u, named=False):
        """The street on which a driver comes to `corner` looking along `u`, as a line that begins
        there, or its name."""
        best = None
        for s in self.map["streets"]:
            line = LineString(s["line"])
            if line.distance(Point(corner)) > 6:
                continue
            at = line.project(Point(corner))
            for end in (0, line.length):
                far = line.interpolate(at + max(min(end - at, 25), -25))
                d = math.dist(corner, (far.x, far.y))
                cos = ((corner[0] - far.x) * u[0] + (corner[1] - far.y) * u[1]) / max(d, 0.1)
                if d > 12 and cos > 0.8 and (best is None or cos > best[0]):
                    piece = substring(line, at, end)
                    best = cos, s["name"] if named else piece
        return best and best[1]

    def before_the_corner(self, way, side, back=0.65):
        """The first spot at the right side (`side` 1) of a driver on `way`, or at the left, where
        the curb runs straight again: (spot, the way the driver looks)."""
        rows, bars = [], [self.bars.geometries[i] for i in self.bars.query(way.buffer(2.5))]
        # the far side of the crossing before the corner
        past = max((d for d in (way.project(b.centroid) for b in bars) if d < 24), default=0) + 1.5
        for k in range(8, int(min(way.length, 34) * 2)):
            a, b = way.interpolate(k / 2), way.interpolate(k / 2 + 1)
            d = a.distance(b)
            if d < 0.5:
                break
            u = ((a.x - b.x) / d, (a.y - b.y) / d)  # toward the corner
            r = (u[1] * side, -u[0] * side)
            ray = LineString([(a.x, a.y), (a.x + r[0] * 13, a.y + r[1] * 13)])
            edge = ray.intersection(self.x.road.boundary)
            wide = Point(a).distance(edge) if not edge.is_empty else None
            rows.append((wide, (a.x, a.y), u, r, k / 2))
        for i in range(len(rows) - 12):
            on = [w for w, *_ in rows[i : i + 13] if w is not None]
            if rows[i][0] is None or len(on) < 10:
                continue
            usual = sorted(on)[len(on) // 2]
            if usual < 2 or abs(rows[i][0] - usual) > 0.3:
                continue
            for wide, a, u, r, at in rows[i + 2 :]:  # a metre on
                if wide is None or at < past or abs(wide - usual) > 0.6:
                    continue
                q = (a[0] + r[0] * (wide + back), a[1] + r[1] * (wide + back))
                if self.beside(q) and self.x.clear(*q, 0.3):
                    return q, u
        return None

    def poles(self):
        """Wooden poles along one side of a street: those of the map, and where it has none one
        every 38 m (UNVERIFIED), with their wires."""
        n = 0
        known = [Point(q) for q in self.map["pole"]]
        served = set()

        def side(c):
            """1 on the side of a street where the photographs show its poles."""
            want = self.look.POLES.get(c.street["name"])
            t = c.at(c.len / 2)[1]
            return bool(want and math.sin(t) * want[0] - math.cos(t) * want[1] > 0.4)

        for c in sorted(
            self.curbs,
            key=lambda c: (-side(c), -sum(c.line.distance(k) < 6 for k in known), -c.len),
        ):
            name = c.street["name"]
            mid, t = c.at(c.len / 2)
            half = (round(mid[0] / 90), round(mid[1] / 90))
            if (
                c.len < 34
                or (self.shopping(mid) and not side(c))
                or (name, half) in served
                or not self.look.wired(name, mid)
            ):
                continue
            row = []
            for s in along(c, 38.0, 8.0, 5.0):
                for e in (0, 3, -3, 6, -6):
                    q, t = c.at(min(max(s + e, 1), c.len), 0.7)
                    if not self.look.wired(name, q):
                        continue
                    if self.beside(q) and not self.drive(c, s + e, 1.2) and self.x.clear(*q, 0.45):
                        kind = (
                            "utility_pole_lamp"
                            if len(row) % 2 == 0
                            else (
                                "utility_pole_transformer" if len(row) % 4 == 1 else "utility_pole"
                            )
                        )
                        self.x.put(kind, *q, t, 0.45)
                        row.append((q, t))
                        n += 1
                        break
            for k in range(6):
                served.add(
                    (
                        name,
                        (
                            round(c.at(c.len * k / 5)[0][0] / 90),
                            round(c.at(c.len * k / 5)[0][1] / 90),
                        ),
                    )
                )
            self.wires += [
                (a, b) for a, b in zip(row, row[1:], strict=False) if math.dist(a[0], b[0]) < 58
            ]
        return n

    def parkway(self):
        """Tall lamps on one side of a street without poles that is wider than a side street."""
        n = 0
        for c in self.curbs:
            for s in (
                along(c, 42.0, 12.0, 8.0) if c.street["name"].startswith(self.look.LIT) else ()
            ):
                q, t = c.at(s, 0.9)
                if self.beside(q) and not self.drive(c, s, 1.2):
                    n += self.x.put("lamp_cobra", *q, t + math.pi / 2, 0.5)
        return n

    def string(self, m, points, mat):
        """The wires from pole to pole, hanging 2 % of the way."""
        for (a, ta), (b, tb) in self.wires:
            za, zb = self.p.z(*a), self.p.z(*b)
            for y, z in points:
                e = [
                    (q[0] - math.sin(t) * y, q[1] + math.cos(t) * y, h + z)
                    for q, t, h in ((a, ta, za), (b, tb, zb))
                ]
                d, row = math.dist(a, b), []
                for k in range(7):
                    f = k / 6
                    row.append(
                        (
                            *(e[0][i] + (e[1][i] - e[0][i]) * f for i in (0, 1)),
                            e[0][2] + (e[1][2] - e[0][2]) * f - 0.08 * d * f * (1 - f),
                        )
                    )
                r = 0.011 if z > 7.5 else 0.022
                v = ((b[1] - a[1]) / d, -(b[0] - a[0]) / d)
                ring = [(0.0, 1.0), (0.87, -0.5), (-0.87, -0.5)]
                for p0, p1 in zip(row, row[1:], strict=False):
                    for i in range(3):
                        (s0, h0), (s1, h1) = ring[i], ring[(i + 1) % 3]
                        q = [
                            (p[0] + v[0] * s * r, p[1] + v[1] * s * r, p[2] + h * r)
                            for p, s, h in ((p0, s1, h1), (p1, s1, h1), (p1, s0, h0), (p0, s0, h0))
                        ]
                        m.poly(q, mat)

    def paint(self, m, mat):
        """The yellow curb of the shopping streets: at corners, crossings, hydrants, bus stops."""
        top = getattr(self.p, "top", self.p.z)
        n, whole = 0, [(c, 0, 7) for c in self.curbs] + [(c, c.len - 7, c.len) for c in self.curbs]
        edge = self.x.road.boundary
        for c, s0, s1 in self.no_stop + whole:
            s0, s1 = max(s0, 0), min(s1, c.len)
            k = max(1, math.ceil((s1 - s0) / 0.75))
            rows = []
            for i in range(k + 1):
                s = s0 + (s1 - s0) * i / k
                q, t = c.at(s)
                q = nearest_points(edge, Point(q))[0]  # a run of the curb is a simplified line
                a, b = ((q.x + math.sin(t) * e, q.y - math.cos(t) * e) for e in (-0.02, 0.15))
                yellow = self.shopping(a) and self.paved(c.at(s, 0.4)[0])
                if hasattr(self.look, "PLAIN_CURBS"):
                    yellow = yellow and not self.look.PLAIN_CURBS.contains(Point(a))
                rows.append((a, b) if yellow else None)
            for one, two in zip(rows, rows[1:], strict=False):
                if not one or not two:
                    continue
                (a, b), (d, e) = one, two
                up = [(*q, top(*q) + 0.012) for q in (a, d, e, b)]
                foot = [(*q, self.p.z(*q) - 0.15) for q in (a, d)]
                m.poly([up[3], up[2], up[1], up[0]], mat)
                m.poly([foot[1], foot[0], up[0], up[1]], mat)
                n += 1
        return n

    def plates(self, m, mat):
        """The red plates with domes for the feet at both ends of every marked crossing: where the
        paint of the crossing faces a walk."""
        n, net, dip = 0, getattr(self.p, "net", None), getattr(self.p, "dip", None)

        def top(x, y):  # the ground as drawn, else as it was measured
            z = getattr(self.p, "top", self.p.z)(x, y)
            return (net and net.z(x, y, z)) or z

        for c, u, half in dip.ends if dip else dips.crossings(self.p.d["white"], self.x.road, thin):
            for back in range(8):  # behind the stone of the curb, which may run aslant
                off = 0.17 + back * 0.1
                four = [
                    (c[0] + u[0] * s + u[1] * v, c[1] + u[1] * s - u[0] * v)
                    for v, s in ((off, half), (off + 0.6, half), (off + 0.6, -half), (off, -half))
                ]
                if all(self.paved(e) for e in four):
                    for bit in bits(four, 2, 5):  # it follows the slope down to the roadway
                        m.poly([(*e, top(*e) + 0.012) for e in bit][::-1], mat)
                    n += 1
                    break
        return n

    def shops(self):
        """Pay stations (the township took the meters away in 2019), bins, planters, benches and
        small things on the walks of the shopping streets."""
        n = 0
        for c in self.curbs:
            for s in along(c, 62.0, 19.0, 6.0):
                q, t = c.at(s + 3, 0.7)
                if (
                    self.shopping(q)
                    and self.paved(q)
                    and not self.crossing(q, 9)
                    and not self.drive(c, s + 3, 2)
                ):
                    n += self.x.put("meter_station", *q, t - math.pi / 2, 0.35)
            for s in along(c, 47.0, 4.5, 3.0):
                q, t = c.at(s, 0.8)
                if self.shopping(q) and self.paved(q):
                    n += self.x.put("bin_town", *q, t, 0.5)
            for k, s in enumerate(along(c, 31.0, 15.0, 6.0)):
                q, t = c.at(s, 0.95)
                if not self.shopping(q) or not self.paved(c.at(s, 2.6)[0]) or self.drive(c, s, 2):
                    continue
                kind = pick(
                    ["planter_town"] * 3 + ["bench"] * 2 + ["flowerpot", "bike_rack"],
                    "shop",
                    *q,
                )
                if kind == "bench":  # its back to the street
                    n += self.x.put(kind, *q, t - math.pi / 2, 0.95)
                else:
                    n += self.x.put(kind, *q, t + math.pi / 2, 0.6)
                if k % 4 == 1:
                    q, t = c.at(s + 4.5, 0.8)
                    if self.paved(q):
                        n += self.x.put(
                            pick(
                                ["mailbox_street", "newsbox", "box_signal", "cabinet_utility"],
                                "box",
                                *q,
                            ),
                            *q,
                            t - math.pi / 2,
                            0.5,
                        )
                if k % 3 == 0:  # tables before a shop, at its wall
                    for off in (2.6, 3.2, 3.8, 4.4, 5.0):
                        q, t = c.at(s + 3.0, off)
                        if self.paved(q) and 0.9 < self.x.built.distance(Point(q)) < 1.6:
                            n += self.x.put("cafe_set", *q, t, 0.7)
                            break
        return n

    def stops(self):
        n = 0
        edge = [c.line for c in self.curbs]
        tree = STRtree(edge)
        for b in [*self.map["bus"], *self.look.SHELTERS]:
            i = tree.nearest(Point(b))
            c = self.curbs[i]
            s = c.line.project(Point(b))
            q, t = c.at(s, 0.7)
            if c.line.distance(Point(b)) < 12 and self.beside(q):
                n += self.x.put("sign_bus_stop", *q, t + math.pi, 0.3)
                self.no_stop.append((c, s - 14, s + 3))
                for back in (-3, 0, 3, 6, 9, 12):  # the bus's own piece of curb
                    self.x.hold(*c.at(s - back, -1.4)[0], 1.6)
                q, t = c.at(s - 3.5, 2.0)
                own = any(math.dist(q, k) < 14 for k in self.look.OWN_SHELTERS)
                if not own and self.beside(q) and self.beside(c.at(s - 3.5, 2.8)[0]):
                    ends = [c.at(s - 3.5 + e, 2.0)[0] for e in (-1.4, 1.4)]
                    if all(self.x.clear(*e, 0.8) for e in ends):
                        n += self.x.put("shelter_bus", *q, t + math.pi / 2, 1.0)
                        for e in ends:
                            self.x.hold(*e, 1.1)
        return n

    def small_signs(self):
        n, edge = 0, (getattr(self.p, "sunk", None) or [self.x.road])[0].boundary
        poles = [r[1:3] for r in self.x.rows if r[0].startswith("utility_pole")]
        for c in self.curbs:
            known = c.street["name"] in getattr(self.look, "OWN_SIGNS", ())
            for s in along(c, 44.0, 3.0, 2.0) if not known else ():
                for k in (s, s + 3, s - 3, s + 6):  # not beside a wooden pole
                    q, t = c.at(k, 0.6)
                    if not 1 < k < c.len - 1 or any(math.dist(q, e) < 2.5 for e in poles):
                        continue
                    kind = "sign_parking" if self.lane(c, k) else "sign_no_parking"
                    homes = c.street["kind"] == "residential" and kind == "sign_parking"
                    if homes and dice("sign", *q) < 0.6:  # most streets of houses set no hours
                        break
                    if self.beside(q) and not self.drive(c, k, 0.6):
                        n += self.x.put(kind, *q, t + math.pi - 0.5, 0.3)
                    break
            big = c.street["kind"] in ("primary", "secondary", "tertiary")
            for s in along(c, 260.0, 40.0, 20.0) if big else ():
                q, t = c.at(s, 0.8)
                if self.beside(q):
                    n += self.x.put("sign_speed", *q, t + math.pi, 0.3)
            for s in along(c, 75.0, 5.0, 4.0):  # the drains of the street lie at its edge
                for k in (s, s + 3, s - 3, s + 6):  # before no drive and in no paint of a crossing
                    q, t = c.at(k)
                    q = nearest_points(edge, Point(q))[0]  # the run is a simplified line
                    q = q.x - math.sin(t) * 0.34, q.y + math.cos(t) * 0.34
                    marks = len(self.bars.query(Point(q), predicate="dwithin", distance=1.2))
                    # past the plan's edge a run also goes across a street's end
                    edged = inside(self.p, q) or self.beside(c.at(k, 1.0)[0])
                    if edged and not marks and not self.drive(c, k, 1):
                        lies = {"lie": 1.2, "always": True}
                        n += self.x.put("hatch_storm", *q, t + math.pi / 2, 0.0, **lies)
                        break
        lights = [Point(q) for q in self.p.d["signals"]]
        for q in self.corners:  # a crossing that no signal guards
            if any(k.distance(q) < 30 for k in lights):
                continue
            for c in self.curbs:
                if c.line.distance(q) < 8 and c.street["kind"] not in ("residential", "service"):
                    at, t = c.at(max(c.line.project(q) - 1.8, 0), 0.7)
                    if self.beside(at):
                        n += self.x.put("sign_crossing", *at, t + math.pi, 0.3)
        for i, s in enumerate(self.map["streets"]):
            line = LineString(s["line"])
            if s["oneway"] and line.length > 25 and s["kind"] != "motorway":
                a, b = line.interpolate(9), line.interpolate(10)
                way = math.atan2(b.y - a.y, b.x - a.x)
                near = min(self.curbs, key=lambda c, a=a: c.line.distance(a))
                at, _ = near.at(near.line.project(a), 0.7)
                if self.beside(at):  # its arrow points the way of the street
                    toward = math.atan2(a.y - at[1], a.x - at[0])
                    n += math.sin(way - toward) > 0 and self.x.put(
                        "sign_one_way", *at, way - math.pi / 2, 0.3
                    )
            for k in range(int(line.length // 70)):
                for more in (0, 4, -4):  # in no paint of a crossing
                    q = line.interpolate(35 + 70 * k + 12 * dice("hole", i, k) + more)
                    d = 0.9 if k % 2 else -1.1
                    at = Point(q.x + d, q.y + d)
                    if not len(self.bars.query(at, predicate="dwithin", distance=0.8)):
                        break
                if self.x.road.contains(Point(q.x + d, q.y + d).buffer(0.6)):
                    n += self.x.put(
                        "manhole", q.x + d, q.y + d, dice(i, k) * 6, lie=1.0, always=True
                    )
        return n

    def lane(self, c, s):
        """The share of the curb at `s` metres of the run `c` with cars at it; 0 where the street
        is too narrow, or leaves room on its other side only."""
        t = c.at(s)[1]
        cut = LineString([c.at(s, -0.05)[0], c.at(s, -40.0)[0]]).intersection(self.x.road)
        wide = max((g.length for g in getattr(cut, "geoms", [cut])
                    if g.distance(Point(c.at(s)[0])) < 0.3), default=0)  # fmt: skip
        one = wide < 9.4  # room on one side only: the south or the east one
        if wide < (5.4 if c.street["oneway"] else 7.0) or (one and math.sin(t - 0.6) < 0):
            return 0
        return self.look.parking(c.street, c.at(c.len / 2)[0])

    def parked(self):
        """Cars at the curb. Nobody parks at a crossing, a corner, a drive or a hydrant."""
        n = 0
        for c in self.curbs:
            full, last = self.look.parking(c.street, c.at(c.len / 2)[0]), None
            for s in along(c, 6.5, 9.0, 9.0) if full else ():
                q, t = c.at(s, -1.18)
                if last and math.dist(last, q) < 6.4:  # in a bend the curb is longer than the row
                    continue
                if dice("full", *q) > self.lane(c, s):
                    continue
                if self.crossing(q, 8.5) or self.drive(c, s, 2.4) or self.front(c, s, 3.2):
                    continue
                kind = "car_van" if dice("van", *q) < 0.03 else None
                if c.street["oneway"]:  # all look the way of the street
                    line = LineString(c.street["line"])
                    s0 = line.project(Point(q))
                    a, b = line.interpolate(max(s0 - 1, 0)), line.interpolate(s0 + 1)
                    if math.cos(t) * (b.x - a.x) + math.sin(t) * (b.y - a.y) < 0:
                        t += math.pi
                if self.x.car(*q, t + (dice("askew", *q) - 0.5) * 0.03, *q, kind=kind):
                    n, last = n + 1, q
        return n

    def lots(self, full=0.55):
        """Cars between the painted lines of the lots."""
        lines, n = [], 0
        for ring in self.p.d["stall"]:
            r = Polygon(ring[0]).minimum_rotated_rectangle.exterior.coords
            a, b = sorted((LineString(r[i : i + 2]) for i in (0, 1)), key=lambda e: e.length)
            if b.length > 3.5:
                (x0, y0), (x1, y1) = b.coords
                g = b.length
                c = Polygon(ring[0]).centroid
                lines.append((c.x, c.y, (x1 - x0) / g, (y1 - y0) / g))
        tree = STRtree([Point(q[:2]) for q in lines])
        for i, (x, y, ux, uy) in enumerate(lines):
            for j in tree.query(Point(x, y).buffer(3.3)):
                vx, vy = lines[j][0] - x, lines[j][1] - y
                side, ahead = vx * -uy + vy * ux, vx * ux + vy * uy
                if (
                    j == i
                    or side < 2.2
                    or abs(ahead) > 0.7
                    or abs(ux * lines[j][3] - uy * lines[j][2]) > 0.1
                ):
                    continue
                q = (x + vx / 2, y + vy / 2)
                if dice("stall", *q) < full:
                    turn = math.atan2(uy, ux) + (math.pi if dice("nose", *q) < 0.4 else 0)
                    n += self.x.car(*q, turn, *q)
        return n

    def trees(self, kinds):
        """Young trees in the walks of the shopping streets; `kinds`: [(name, height, crown)]."""
        n, lamps = 0, [r[1:3] for r in self.x.rows if r[0].startswith("lamp")]
        for c in self.curbs:
            for s in along(c, 10.0, 12.0, 6.0):
                q, t = c.at(s, 0.95)
                if not self.shopping(q) or not self.paved(q) or not self.paved(c.at(s, 2.4)[0]):
                    continue
                if (
                    self.drive(c, s, 1.5)
                    or not self.x.clear(*q, 0.8)
                    or self.x.built.distance(Point(q)) < 1.9
                ):
                    continue
                if any(math.dist(q, r[:2]) < 7 for r in self.p.d["trees"]):
                    continue
                if any(math.dist(q, r) < 4.5 for r in lamps):  # no lamp in a crown
                    continue
                n += self.tree(c, s, kinds)
        return n

    def tree(self, c, s, kinds):
        """A young tree in its grate, `s` metres along a curb."""
        q, t = c.at(s, 0.95)
        name, high, crown = pick(kinds, "tree", c.street["name"])
        k = 0.85 + 0.3 * dice("size", *q)
        self.x.put("grate_tree", *q, t, 0.6)
        size = round(q[0], 1), round(q[1], 1), round(high * k, 1), round(crown * k, 1)
        self.p.d["trees"].append([*size, self.p.d["kinds"].index(name)])
        return 1


def species(d, mix, seed="kind"):
    """The kinds of the plan's trees by their shares in the town: `mix` [(name, share, least height,
    most height)]. The survey knows how tall a tree is and not its kind (UNVERIFIED); a tree whose
    kind somebody saw has its name in the row and keeps it."""
    names = [m[0] for m in mix]
    d["kinds"] = names
    for t in d["trees"]:
        if isinstance(t[4], str):
            if t[4] not in names:
                names.append(t[4])
            t[4] = names.index(t[4])
            continue
        fit = [(i, m[1]) for i, m in enumerate(mix) if m[2] <= t[2] < m[3]]
        left = dice(seed, *t[:2]) * sum(w for _, w in fit)
        for i, w in fit:
            left -= w
            t[4] = i
            if left <= 0:
                break


# ---- before the houses ----
YARDS = ["bare", "round", "round", "low", "mixed", "mixed", "hydrangea", "hedge", "tall"]
# what a garden has of each sort: a row keeps one or two, the next house has others
SORTS = {
    "round": ["shrub_round", "shrub_small", "shrub_wide", "shrub_loose", "shrub_gold"],
    "low": ["shrub_low", "shrub_wide", "shrub_small", "shrub_red", "shrub_low"],
    "tall": ["shrub_tall", "shrub_cone", "shrub_loose", "shrub_tall"],
    "mixed": ["shrub_round", "shrub_low", "hydrangea", "shrub_tall", "shrub_wide", "shrub_loose",
              "shrub_small", "shrub_cone", "shrub_red", "shrub_gold"],
}  # fmt: skip


def yard(x, key, a, b, *doors):
    """Bushes at the foot of a house's front, a hedge or a fence at the walk, what stands by the
    first of its doors. `a` and `b`: the front wall's ends, with the outside on their right."""
    d = math.dist(a, b)
    if d < 4:
        return 0
    u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
    n = (u[1], -u[0])
    face = math.atan2(n[1], n[0])
    at = lambda s, o: (a[0] + u[0] * s + n[0] * o, a[1] + u[1] * s + n[1] * o)  # noqa: E731
    ways = [(q[0] - a[0]) * u[0] + (q[1] - a[1]) * u[1] for q in doors] or [d / 2]
    way = ways[0]
    lawn = lambda q, r=0.3: x.lawn.contains(Point(q).buffer(r))  # noqa: E731
    planted = key in x.planted
    look, count = "bare" if planted else pick(YARDS, "yard", key), 0
    for k in range(int((d - 0.8) / 1.25)):
        s = 0.9 + 1.25 * k
        if look == "bare" or any(abs(s - w) < 1.5 for w in ways):
            continue
        deep = (at(s, o) for o in (0.95, 1.6, 2.2, 2.8, 3.4))  # before a porch, if there is one
        q = next((q for q in deep if lawn(q) and x.clear(*q, 0.5)), None)
        if not q:
            continue
        kind = {
            "round": pick(SORTS["round"], key, "sort", dice(key, k, "other") < 0.3),
            "low": pick(SORTS["low"], key, "sort", dice(key, k, "other") < 0.3),
            "hydrangea": "hydrangea",
            "hedge": "shrub_round",
            "tall": pick(SORTS["tall" if k % 2 else "low"], key, "sort"),
            "mixed": pick(SORTS["mixed"], key, k),
        }[look]
        size = 0.7 + 0.5 * dice(key, k, "size")
        count += x.put(kind, *q, dice(key, k) * math.tau, 0.5, scale=size)
    for s in (0.5, d - 0.5):  # an upright one at a corner
        q = at(s, 1.0)
        if not planted and dice("corner", key, s) < 0.16 and lawn(q, 0.4):
            count += x.put(
                "arborvitae", *q, dice(key, s) * 6, 0.55, scale=0.7 + 0.5 * dice(key, "a", s)
            )
    # to the walk
    mid = at(way, 0.2)
    ray = LineString([mid, at(way, 22.0)])
    cut = ray.intersection(x.walk)
    if not cut.is_empty:
        out = Point(mid).distance(cut) + 0.2
        kind = x.edges.get(key)
        if kind is None:
            rows = ["hedge"] * 4 + ["fence_picket", "fence_iron", "fence_chain"] + [None] * 14
            kind = pick(rows, "edge", key)
        step = 2.0 if kind == "hedge" else 2.4
        if kind and out > 3.2:
            for k in range(-int((way + 1) / step) - 1, int((d - way + 1) / step) + 1):
                s = way + (1.0 + step * k if k >= 0 else -1.0 + step * (k + 1) - step) + step / 2
                q, deep = at(s, out - 0.75), 0.36 if kind == "hedge" else 0.05
                e = step / 2 if kind == "hedge" else step / 2 - 0.1
                foot = [(s - e, -deep), (s + e, -deep), (s + e, deep), (s - e, deep)]
                foot = Polygon([at(a, out - 0.75 + b) for a, b in foot])
                if x.lawn.contains(foot) and x.clear(*q, 0.35):  # not over a walk or a drive
                    x.put(
                        kind,
                        *q,
                        face,
                        step / 2 - 0.15,
                        always=True,
                        lie=step,
                    )
                    count += 1
    # the carts, beside the house and off the front, on the side that has no drive or walk
    carts = ((-1.2, "cart_bin"), (-2.0, "cart_recycle"))
    sides = (-0.75, d + 0.75) if dice("bin", key) < 0.5 else (d + 0.75, -0.75)
    side = next((s for s in sides if all(lawn(at(s, o)) for o, _ in carts)), None)
    if side is not None and dice("carts", key) < 0.45:
        for o, kind in carts:
            count += x.put(kind, *at(side, o), face, 0.35)
    if doors and dice("pot", key) < 0.3:
        for e in (-0.85, 0.85):
            count += x.put("steps_pot", *at(way + e, 0.4), 0, 0.2)
    return count


def driveways(x, p, full=0.4):
    """A car in a house's own drive, along its longest edge, nose to the garage."""
    n, laid = 0, getattr(p, "laid", {}).get("yard")
    rows = [Polygon(r[0], r[1:]).buffer(0) for r in p.d["yard"]] if laid is None else [laid]
    for g in (q for r in rows for q in getattr(r, "geoms", [r]) if q.geom_type == "Polygon"):
        if not 16 < g.area < 260 or dice("drive", *(round(v) for v in g.bounds)) > full:
            continue
        ring = list(g.exterior.coords)
        sides = sorted(zip(ring, ring[1:], strict=False), key=lambda s: -math.dist(*s))[:3]
        for a, b in sides:
            long = math.dist(a, b)
            if long < 5.5:
                break
            u = (b[0] - a[0]) / long, (b[1] - a[1]) / long
            sign = 1 if g.exterior.is_ccw else -1
            turn, room = math.atan2(u[1], u[0]), g.buffer(0.1)
            spots = [(long * k / 8, off) for k in (4, 5, 3, 6, 2) for off in (1.4, 1.2)]
            for s, off in spots:
                c = a[0] + u[0] * s - u[1] * off * sign, a[1] + u[1] * s + u[0] * off * sign
                ends = [(c[0] + u[0] * e, c[1] + u[1] * e) for e in (-2.4, 2.4)]
                if room.contains(LineString(ends).buffer(1.0, cap_style="flat")):
                    break
            else:
                continue
            near = nearest_points(x.road, Point(c))[0]
            if u[0] * (near.x - c[0]) + u[1] * (near.y - c[1]) > 0:
                turn += math.pi  # nose to the garage
            n += x.car(*c, turn, round(c[0]), round(c[1]))
            break
    return n


def kinds():
    """The kit's props, from the file the viewer reads."""
    return json.loads((KIT.parents[1] / "viewer" / "kit.json").read_text())["kinds"]
