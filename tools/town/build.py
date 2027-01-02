"""A place of the town kit: its plan (plan.py) as a model.

usage: python tools/town/build.py PLACE_DIR OUT_DIR

PLACE_DIR/own.py builds what is particular to the place, PLACE_DIR/hand/ holds its hand-made
buildings, one module each (byhand.py). PLACE_DIR/looks.json and PLACE_DIR/looks/ (a file for each
square of the map) hold what each building looks like, by its OpenStreetMap id; PLACE_DIR/years.json
when each was built. What they do not hold gets a usual look for its year, height and use
(UNVERIFIED). Needs shapely; tools/web-export/town_pack.mjs makes the file small.
"""

import collections
import copy
import importlib
import json
import math
import os
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import blas  # noqa: F401, before numpy
import boards
import byhand
import crowns
import cuttings
import dips
import driveways
import facade
import fronts
import frontwalks
import gaps
import grades
import hanging
import houses
import letters
import looks
import loose
import mesh as mesh_math
import outskirts
import outward
import paving
import plants
import porches
import props
import rooftops
import seam
import shapely
import shut
import sides
import sidewalls
import skyholes
import strips
import treebeds
import trunks
import verges
import woods
from cuttings import deck_heights
from shapely.affinity import affine_transform
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapely.strtree import STRtree
from shapes import cdt, edges, faces_of, fine, scraps

FORK = get_context("fork")
KERB, CELL = 0.15, 15.0
TOP = 0.15  # how broad the top of a kerb is, level with the walk or the lawn behind it
GROUND = {
    **{k: ("asphalt", "painted_street", c) for k, c in mesh_math.ROAD.items()},
    "stall": ("asphalt", "painted_street", mesh_math.ROAD["white"]),
    "pave": ("concrete", "sidewalk", "#8d8982"),
    "lawn": ("grass", "city_lawn", "#4b5d2c"),
    "yard": ("concrete", "yard_worn", "#77736c"),
    "kerb": ("concrete", "kerb", "#8f8c85"),
}
DECK = {
    "rail": ("gravel", "track_ballast", "#77716a"),
    "freeway": ("asphalt", "freeway_asphalt", "#5d5e60"),
    "wall": ("plaster", "bank_wall", "#8f897e"),
    "girder": ("metal", "bridge_girder", "#4b5a52"),
    "under": ("concrete", "bridge_under", "#7f857d"),  # painted steel that no sky shines on
    "steel": ("metal", "rail_steel", "#6f665d"),
    "tie": ("concrete", "rail_tie", "#7d776d"),
}


class Plan:
    """The plan with its heights as functions."""

    def __init__(self, data, own):
        self.d, self.own = data, own  # own: the module of the place's own buildings
        if hasattr(own, "mend"):  # what the survey has wrong
            own.mend(data)
        if hasattr(own, "streetscape"):
            paving.apart(data["white"])
        self.level = getattr(own, "level", None)  # ground that the net of heights is too coarse for
        self.grades = None  # and the streets' own levels
        self.x0, self.y0, self.x1, self.y1 = data["box"]
        self.window = box(*data["box"])  # what of it is built (square.py: one square)
        self.homes = []  # (id, the front wall's ends, its door) of each house (buildings)
        self.fronts = []  # outlines of their porches and bays
        self.laid = {}  # walks and lawns as `ground` laid them, those drawn by hand too
        self.sunk = None  # the roadway and how far it lies under the walks (`ground`)
        self.net = None  # the ground as drawn (`dips.Net`)
        self.gates = ()  # the ways in for cars: [(middle, the way out, width)] (main)
        self.sheets = Polygon()  # where modules by hand lay a thin sheet over the ground (surfaces)
        self.ramps = None  # where a freeway's surface goes over into a street's, and the streets
        self.dip = None  # how far the walks go down to it at a spot (`dips.Dips`)
        self.props = None  # props.Props (main)
        self.hung = []  # (x, y) of what the mesh has hanging from a prop, as a name from a mast

        if rows := getattr(own, "GRADES", None):
            paved = unary_union([self.shape(k) for k in ("road", "white", "yellow", "pave")])
            self.grades = grades.Grades(rows, paved, self.coarse, data["box"])

    def z(self, x, y):
        z = self.coarse(x, y)
        z = self.grades(x, y, z) if self.grades else z
        return self.level(x, y, z) if self.level else z

    def coarse(self, x, y):
        """The height in the plan's net."""
        g, s = self.d["ground"], self.d["step"]
        u = min(max((x - self.x0) / s, 0), len(g[0]) - 1.001)
        v = min(max((y - self.y0) / s, 0), len(g) - 1.001)
        i, j = int(u), int(v)
        a, b = u - i, v - j
        low = g[j][i] * (1 - a) + g[j][i + 1] * a
        return low * (1 - b) + (g[j + 1][i] * (1 - a) + g[j + 1][i + 1] * a) * b

    def drawn(self, x, y):
        """The top of the ground, or of its drawn triangle where that lies higher: what is laid on
        it thinner than two centimetres starts here."""
        z = float(self.top(x, y))
        return max(z, self.net.z(x, y, z) or z) if self.net else z

    def top(self, x, y):
        """The height of the walks and lawns: `z`, and lower where the kerb goes down."""
        return self.z(x, y) - (self.dip(x, y) if self.dip else 0.0)

    def up(self, x, y):
        """The ground's normal."""
        dx, dy = self.z(x + 3, y) - self.z(x - 3, y), self.z(x, y + 3) - self.z(x, y - 3)
        n = math.sqrt(dx * dx + dy * dy + 36)
        return -dx / n, -dy / n, 6 / n

    def shape(self, key, src=None):
        all_ = [Polygon(p[0], p[1:]).buffer(0) for p in (src or self.d)[key]]
        if self.window.area < 1e6:
            all_ = [g.intersection(self.window) for g in all_ if g.intersects(self.window)]
        return unary_union(all_)


def lay(m, face, mat, z, up=None, net=None, way=None):
    """A face of the net as triangles on its heights. Returns the point that gives its cell. `net`:
    a list that takes the triangles."""
    pts, idx, k = [], [], {}
    for t in cdt(face):
        f = []
        for p in t:
            q = (round(p[0], 3), round(p[1], 3))
            if q not in k:
                k[q] = len(pts)
                pts.append((*q, z(*q)))
            f.append(k[q])
        idx.append(f)
    m.tris(pts, idx, mat, [up(p[0], p[1]) for p in pts] if up else None, way=way)
    if net is not None:
        net += [[pts[i] for i in f] for f in idx]
    return pts[idx[0][0]] if idx else None


def apron(m, a, b, z, mat, at, beyond, deep=0.12):
    """A face down from an edge of a square: each square's file is rounded by itself, which leaves
    a hair's breadth open between two of them. It is lit as the ground it hangs from. It reaches
    under the ground `beyond`, so that an eye right above meets it; where that lies lower, it
    stays behind the kerb."""
    u = (0.02 if beyond(*a) < z(*a) - 0.01 else -0.02) / math.dist(a, b)
    foot = [(x - (b[1] - a[1]) * u, y + (b[0] - a[0]) * u, z(x, y) - deep) for x, y in (a, b)]
    pts = [*foot, (*b, z(*b)), (*a, z(*a))]
    m.tris(pts, [(0, 1, 2), (0, 2, 3)], mat, [(0.0, 0.0, 1.0)] * 4, at)


def edge(m, a, b, low, top, mat, lean=0.5):
    """The face of a kerb, the roadway on the left of a to b. It is lit a little as the ground is
    (`lean`): a kerb in its own shade would stand there as a dark wall."""
    d = math.dist(a, b) or 1.0
    n = ((a[1] - b[1]) / d * lean, (b[0] - a[0]) / d * lean, math.sqrt(1 - lean * lean))
    pts = [(*a, low(*a)), (*a, top(*a)), (*b, top(*b)), (*b, low(*b))]
    m.tris(pts, [(0, 1, 2), (0, 2, 3)], mat, [n] * 4)


def areas(g):
    """The polygons of a shape without the loose lines and points that an overlay leaves."""
    return unary_union([q for q in shapely.get_parts(g, return_index=False)
                        if q.geom_type == "Polygon"])  # fmt: skip


# whose courts are no drives, by their use
CIVIC = ("college", "school", "government", "library", "church", "retail", "commercial",
         "fire_station")  # fmt: skip


def surfaces(p, hand=(), gates=()):
    """{kind: area} of the ground: the survey with what the place draws by hand in its stead, and in
    a place with a streetscape the faults mended (paving.py)."""
    d = {k: p.shape(k) for k in ("white", "yellow", "road", "lawn", "pave", "stall", "lot", "yard")}
    if hasattr(p.own, "redraw"):  # ground drawn by hand in place of the survey's
        d = p.own.redraw(p, d)
    plaza = p.own.plaza() | byhand.shapes(hand, "plaza")
    d["pave"], d["lawn"] = d["pave"].union(plaza), d["lawn"].difference(plaza)
    if hasattr(p.own, "stalls"):
        d["stall"] = d["stall"].union(p.own.stalls())
    d["lawn"], d["yard"] = scraps(d["lawn"], d["yard"], d["road"] | d["pave"] | d["lot"])
    green = byhand.shapes(hand, "green")
    p.sheets = byhand.shapes([*hand, *getattr(p.own, "SHEETS", ())], "sheets")
    if hasattr(p.own, "green"):
        green = green | p.own.green()
    d["lawn"] = d["lawn"].union(green.difference(d["road"] | d["pave"] | d["lot"]))
    if hasattr(p.own, "streetscape"):
        walls = [footprint(b) for b in p.d["buildings"]]
        civic = [w for w, b in zip(walls, p.d["buildings"], strict=True) if b.get("use") in CIVIC]
        named = getattr(p, "drives", ())
        if named:  # before the faults are mended, so that no rule leads a second one to the garage
            driveways.lay(d, named, walls)
        for line in paving.mend(p, d, walls, gates, civic):
            print(line)
        if named:
            driveways.lay(d, named, walls)
        if p.window.area > 1e6:
            FORK.Process(target=report, args=(d, p.d["white"])).start()
    return d


def report(d, white):
    """Prints the faults that are left in the ground, beside the build: it takes a minute."""
    for name, at in paving.faults(d, white).items():
        print("left:", len(at), name, *(f"{x:.0f},{y:.0f}" for x, y in at[:8]), flush=True)


def ground(m, p, d, holes, hidden, walks=None, square=0, laid=None, lines=()):
    """Streets, walks, lawns and yards (`d`: surfaces) as one net, the roadway a kerb's height under
    the rest; `square`: the side of the squares that get a file each; `laid`: {(kind, colour): the
    walks to doors that are of it}, where a look says so."""
    paving.fill(d, p.window.difference(unary_union([*d.values(), holes, hidden])))
    if p.gates:  # what the fill laid as lawn right before a way in for cars
        hard = unary_union([d[k] for k in ("road", "pave", "yard", "lot")])
        sills = strips.sills(p.gates, hard, d["lawn"])
        d["yard"], d["lawn"] = d["yard"] | sills, d["lawn"].difference(sills)
    gone = paving.no_yards(d, unary_union([holes, hidden]), p.window)
    print(gone, "pieces of asphalt too small for a car are walk or lawn", flush=True)
    if walks is not None:
        d["lawn"] = d["lawn"].difference(walks)
    street = d["road"] | d["white"] | d["yellow"]  # it lies over the others (faces_of)
    p.laid = {k: d[k].difference(street) for k in ("pave", "lawn")} | {"road": street}  # for props
    p.laid["yard"], p.laid["lot"] = (d[k].difference(street) for k in ("yard", "lot"))
    if walks is not None:
        # to the millimetre: edges that nearly lie on each other break the exact overlay
        taken, walks = areas(d["road"] | d["lot"] | d["yard"]), areas(walks)
        new = areas(walks.difference(taken, grid_size=0.001))
        d["pave"] = areas(d["pave"]).union(new, grid_size=0.001)
        own = {k: areas(areas(w).intersection(new, grid_size=0.001))
               for k, w in (laid or {}).items()}  # fmt: skip
    else:
        own = {}
    of = driveways.kinds(getattr(p, "drives", ()))
    of = {("drive", k): areas(g.intersection(d["yard"]).difference(street)) for k, g in of.items()}
    shapes = {"hole": unary_union([holes, hidden]), **own, **of, **d}
    low = {"road", "white", "yellow"} | getattr(p.own, "SUNK", set())
    # kerbs, widths of streets, lane lines and what a yard is paved with are guesses (plan.py)
    look = GROUND | getattr(p.own, "GROUND", {})
    look = look | {k: (looks.CAT[k[0]], f"walk_{k[0]}_{k[1][1:]}", k[1]) for k in own}
    look = look | {k: driveways.MATS[k[1]] for k in of}
    lower = unary_union([d[k] for k in low]).buffer(0.01)
    if hasattr(p.own, "streetscape"):
        yards = d["yard"] | d["lot"]
        p.dip = dips.find(lower, d["pave"], d["lawn"], yards, p.d["white"], props.thin, KERB,
                          p.gates)  # fmt: skip
    creases = [*p.dip.lines()] if p.dip else []
    creases += p.own.creases() if hasattr(p.own, "creases") else []
    creases += fine(p.sheets.intersection(p.window))
    if "kerb" in getattr(p.own, "GROUND", {}):  # a place that knows its stone has the top too
        stone = lower.buffer(TOP, join_style="mitre", mitre_limit=2.0).difference(lower)
        stone = areas(stone.intersection(box(p.x0, p.y0, p.x1, p.y1)))  # none across a street's end
        first = [k for k in shapes if k == "hole" or k in low]
        shapes = {k: shapes[k] for k in first} | {"kerb": stone} | shapes

    def sunk(x, y):
        return p.z(x, y) - KERB

    with m.inferred(lambda mat: mat != GROUND["lawn"]):
        side, whose, net = {}, {}, []
        plan = box(p.x0, p.y0, p.x1, p.y1)
        runs = [r for r in verges.runs(lower) if r.length > 6]
        tree, rolled = STRtree(runs), paving.rolled(lines)
        for f, name in faces_of(shapes, p.window.bounds, CELL, creases):
            if name == "hole":
                continue
            if name is None:  # past the plan's edge a walk or a street goes on over the grass
                name = "yard" if plan.contains(f.representative_point()) else "lawn"
                if f.area < 2 and p.laid["pave"].distance(f) < 0.02:  # a gap in a walk is walk
                    name = "pave"
            level = sunk if name in low else p.top
            way = None
            if name == "pave" and look[name][1] == "walk_squares" and runs:
                way = dips.joints(f, runs, tree)
            if name == "white":
                way = rolled(f)
            at = lay(m, f, look[name], level, p.up, net, way)
            for a, b in edges(f):
                side[(a, b)] = name in low
                if square and at and a != b:
                    whose[(a, b)] = (at[0] // square, at[1] // square), at, level, look[name]
        for (a, b), (own, at, level, mat) in whose.items():
            other = whose.get((b, a))
            if other and other[0] != own:
                apron(m, a, b, level, mat, at, other[2])
        inside = p.window.buffer(-0.1)
        shapely.prepare(lower)
        p.sunk = lower, KERB
        p.net = dips.Net(net)

        def ends(a, b):
            """Whether the roadway ends at an edge that has only a sliver beside it."""
            u = 0.04 / (math.dist(a, b) or 1.0)
            c = Point((a[0] + b[0]) / 2 + (b[1] - a[1]) * u, (a[1] + b[1]) / 2 - (b[0] - a[0]) * u)
            return inside.contains(c) and not lower.contains(c)

        for (a, b), is_low in side.items():
            other = side.get((b, a))
            # the kerb looks at the roadway, on the left
            if is_low and (other is False or (other is None and ends(a, b))):
                edge(m, a, b, sunk, p.top, look["kerb"])


FOOT = 1.0  # metres that a bank's wall goes on down: dips cut the ground there later (dips.py)


def decks(m, p, streets, ways):
    """Banks, cuttings and bridges of the railway and the freeway; the streets' bridges over them.
    Returns what hides the ground."""
    hidden, raised = [], p.own.raised()
    for kind, d in p.d["decks"].items():
        shape = p.shape("area", d)
        d["z"], high = cuttings.lowered(d["z"])
        known = p.own.bridges() if kind == "freeway" and hasattr(p.own, "bridges") else None
        over = cuttings.crossing(high, ways, shape, known)
        z, ramps = deck_heights(d["z"]), Polygon()
        if kind == "freeway":
            road = p.shape("road")
            on = lambda x, y, r=road: p.z(x, y) - KERB * (r.distance(Point(x, y)) < 0.01)  # noqa: E731
            z, ramps = cuttings.joined(z, ways, over, shape, on)
            p.ramps = ramps.buffer(0.5), road
            shape = cuttings.dense(shape, *p.ramps)
        span(m, p, over, shape)
        both = streets.intersection(shape)
        under = [g for g in getattr(both, "geoms", [both])
                 if g.geom_type == "Polygon" and g.area > 20
                 and z(*g.centroid.coords[0]) - p.z(*g.centroid.coords[0]) > 3.4]  # fmt: skip
        gap = unary_union(under)
        shapes = {"gap": gap, "bank": shape} if not gap.is_empty else {"bank": shape}
        lines = p.own.paint(kind) if hasattr(p.own, "paint") else {}  # lane lines of the freeway
        shapes = {k: g.intersection(shape).difference(gap) for k, g in lines.items()} | shapes
        side, thick = {}, 1.5
        for f, name in faces_of(shapes, p.d["box"], CELL):
            if name is None:
                continue
            lay(m, f, GROUND[name] if name in lines else DECK[kind], z)
            name = "bank" if name in lines else name
            if name == "gap":
                for t in cdt(f):
                    m.poly([(a, b, z(a, b) - thick) for a, b in reversed(t)], DECK["under"])
            for a, b in edges(f):
                side[(a, b)] = name
        rows = [(a, b, name, side.get((b, a)), z(*a), z(*b)) for (a, b), name in side.items()]
        rows = [q for q in rows if q[3] != q[2] and not (q[2] == "gap" and q[3])]
        for a, b, name, other, za, zb in cuttings.at_ramps(rows, ramps.buffer(0.3)):
            ga, gb = p.z(*a) - 0.3, p.z(*b) - 0.3
            fa, fb = ga - FOOT, gb - FOOT
            if other == "gap":  # an abutment under the bridge
                m.poly([(*a, fa), (*b, fb), (*b, zb - thick), (*a, za - thick)], DECK["wall"])
            elif name == "gap":
                low = thick + (0.42 if kind == "rail" else 0)  # below the beams of `steelwork`
                m.poly([(*a, za - low), (*b, zb - low), (*b, zb + 0.9), (*a, za + 0.9)],
                       DECK["girder"])  # fmt: skip
                if low > thick:
                    m.poly([(*b, zb - low), (*a, za - low), (*a, za - thick), (*b, zb - thick)],
                           DECK["under"])  # fmt: skip
                m.poly([(*b, zb), (*a, za), (*a, za + 0.9), (*b, zb + 0.9)], DECK["girder"])
            elif a[0] not in (p.x0, p.x1) or b[0] != a[0]:
                top = 0.9 if kind == "freeway" else 0.25
                mid = Point((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                if raised.distance(mid) < 0.6:
                    # a platform stands there, or a deck that slopes to the ground, or it ends here:
                    # the wall goes up to the bed and no further (hanging.py)
                    if min(ga, gb) < min(za, zb) - 0.01:
                        m.poly([(*a, min(fa, za)), (*b, min(fb, zb)), (*b, zb), (*a, za)],
                               DECK["wall"])  # fmt: skip
                    continue
                if ramps.distance(mid) < 0.3:  # a ramp goes on: only what closes the joint
                    edge(m, a, b, lambda x, y, z=z: z(x, y) - 0.3, z, DECK[kind], 0.05)
                    edge(m, b, a, lambda x, y, z=on: z(x, y) - 0.3, on, DECK[kind], 0.05)
                    continue
                # in a cutting the wall goes up to the ground, under a bridge to its underside
                lip = 0.1 if over.distance(mid) < 0.1 else 0.4
                ta, tb = max(za + top, ga + lip), max(zb + top, gb + lip)
                m.poly([(*a, min(fa, za)), (*b, min(fb, zb)), (*b, tb), (*a, ta)], DECK["wall"])
                m.poly([(*b, zb), (*a, za), (*a, ta), (*b, tb)], DECK["wall"])
        if kind == "rail":
            steelwork(m, under, p.d["rails"], lambda x, y, z=z, low=thick: z(x, y) - low)
        hidden.append(shape.difference(unary_union([gap, over]).buffer(0.01)))
    return unary_union(hidden)


def steelwork(m, spans, rails, z):
    """What one sees from the street under a railway bridge: floor beams from girder to girder, and
    the ribs on the girders' outside. UNVERIFIED: a plate girder bridge's usual parts."""
    for g in spans:
        c = g.centroid
        line = min((LineString(r) for r in rails), key=c.distance)
        s = line.project(c)
        a, b = (line.interpolate(s + k).coords[0] for k in (-1, 1))
        u = ((b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b))
        way, at = (-u[1], u[0]), line.interpolate(s).coords[0]
        reach = math.hypot(g.bounds[2] - g.bounds[0], g.bounds[3] - g.bounds[1])
        put = lambda t, v, at=at, u=u, way=way: (at[0] + u[0] * t + way[0] * v,  # noqa: E731
                                                 at[1] + u[1] * t + way[1] * v)  # fmt: skip
        with m.inferred():
            for k in range(-int(reach / 1.5), int(reach / 1.5) + 1):
                beam = LineString([put(k * 1.5, -reach), put(k * 1.5, reach)]).buffer(
                    0.14, cap_style="flat"
                )
                part = beam.intersection(g.buffer(-0.12))
                for f in getattr(part, "geoms", [part]):
                    if f.geom_type == "Polygon" and f.area > 0.3:
                        top = min(z(*q) for q in f.exterior.coords)
                        ring = list(f.simplify(0.01).exterior.coords)[:-1]
                        m.prism(ring, top - 0.38, top + 0.05, DECK["under"], True, False)
            for a, b in edges(g):
                n = (b[1] - a[1], a[0] - b[0])
                long = math.hypot(*n)
                if abs(n[0] * u[0] + n[1] * u[1]) > 0.5 * long:
                    continue  # over an abutment
                d = (-n[1] / long, n[0] / long)
                for k in range(1, int(long / 1.5) + 1):
                    x, y = a[0] + d[0] * 1.5 * (k - 0.5), a[1] + d[1] * 1.5 * (k - 0.5)
                    spot = (x + n[0] / long * 0.07, y + n[1] / long * 0.07)
                    m.box(spot, d, (0.03, 0.07), z(x, y) - 0.42, z(x, y) + 2.35, DECK["girder"])


def span(m, p, over, track):
    """A street's bridge over a track: the ground is its top, this the rest of it."""
    for g in getattr(over, "geoms", [over]):
        if g.is_empty:
            continue
        for t in cdt(g):
            m.poly([(*q, p.z(*q) - 1.2) for q in reversed(t)], DECK["girder"])
        for a, b in edges(g):
            mid = Point((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            if mid.distance(track.boundary) < 0.05:
                continue  # it goes on beside the track
            za, zb = p.z(*a), p.z(*b)
            m.poly([(*a, za - 1.2), (*b, zb - 1.2), (*b, zb + 1.1), (*a, za + 1.1)], DECK["wall"])
            m.poly([(*b, zb - 0.2), (*a, za - 0.2), (*a, za + 1.1), (*b, zb + 1.1)], DECK["wall"])


def tracks(m, p):
    """Rails and ties."""
    z = deck_heights(p.d["decks"]["rail"]["z"])
    for line in p.d["rails"]:
        s = LineString(line)
        for off in (-0.7175, 0.7175):
            path = s.parallel_offset(abs(off), "left" if off > 0 else "right")
            for part in getattr(path, "geoms", [path]):
                c = [part.interpolate(k).coords[0] for k in steps(part.length, 6.0)]
                for a, b in zip(c, c[1:], strict=False):
                    beam(m, a, b, z(*a) + 0.02, z(*b) + 0.02, 0.19)
        for k in steps(s.length, 0.62):
            q, r = s.interpolate(k), s.interpolate(min(s.length, k + 0.3))
            if math.dist((q.x, q.y), p.own.CENTRE) > 190 or q.distance(r) < 0.1:
                continue
            u = ((r.x - q.x) / q.distance(r), (r.y - q.y) / q.distance(r))
            zz = z(q.x, q.y)
            with m.inferred():  # their spacing
                m.box((q.x, q.y), u, (0.12, 1.25), zz - 0.1, zz + 0.05, DECK["tie"])
    return z


def steps(length, step):
    n = max(1, round(length / step))
    return [length * i / n for i in range(n + 1)]


def beam(m, a, b, za, zb, tall, wide=0.07):
    """A rail: top and both sides."""
    d = math.dist(a, b)
    if d < 1e-3:
        return
    n = (-(b[1] - a[1]) / d * wide / 2, (b[0] - a[0]) / d * wide / 2)
    la, lb = (a[0] + n[0], a[1] + n[1]), (b[0] + n[0], b[1] + n[1])
    ra, rb = (a[0] - n[0], a[1] - n[1]), (b[0] - n[0], b[1] - n[1])
    s, ta, tb = DECK["steel"], za + tall, zb + tall
    m.poly([(*ra, ta), (*rb, tb), (*lb, tb), (*la, ta)], s)
    m.poly([(*ra, za), (*rb, zb), (*rb, tb), (*ra, ta)], s)
    m.poly([(*lb, zb), (*la, za), (*la, ta), (*lb, tb)], s)


def pieces(a, b, others):
    """The parts of a wall by the neighbour that stands against each: [(a, b, its top)]."""
    length = math.dist(a, b)
    u = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
    line = LineString([(a[0] + u[1] * 0.7, a[1] - u[0] * 0.7),
                       (b[0] + u[1] * 0.7, b[1] - u[0] * 0.7)])  # fmt: skip
    cuts, spans = {0.0, length}, []
    for ring, top in others:
        hit = ring.intersection(line)
        for g in getattr(hit, "geoms", [hit]):
            if g.geom_type != "LineString" or g.length < 0.6:
                continue
            s = sorted((q[0] - a[0]) * u[0] + (q[1] - a[1]) * u[1] for q in g.coords)
            s0, s1 = max(0.0, s[0]), min(length, s[-1])
            s0, s1 = (0.0 if s0 < 0.8 else s0), (length if length - s1 < 0.8 else s1)
            spans.append((s0, s1, top))
            cuts |= {s0, s1}
    cuts = sorted(cuts)
    for s0, s1 in zip(cuts, cuts[1:], strict=False):
        if s1 - s0 > 1e-6:
            mid = (s0 + s1) / 2
            top = max((t for c0, c1, t in spans if c0 <= mid <= c1), default=None)
            yield ((a[0] + u[0] * s0, a[1] + u[1] * s0), (a[0] + u[0] * s1, a[1] + u[1] * s1), top)


def roof(m, ring, z, top, mat, coping):
    """A flat roof behind its parapet."""
    outer = Polygon(ring)
    inner = outer.buffer(-0.3, join_style="mitre")
    if inner.is_empty or inner.geom_type != "Polygon" or top - z < 0.05:
        for t in cdt(outer):
            m.poly([(*q, top) for q in t], mat)
        return
    for t in cdt(inner):
        m.poly([(*q, z) for q in t], mat)
    for t in cdt(outer.difference(inner)):
        m.poly([(*q, top) for q in t], coping)
    for a, b in edges(inner):
        m.poly([(*b, z), (*a, z), (*a, top), (*b, top)], coping)


def spare(p):
    """A plan that may be spoiled."""
    trial = copy.copy(p)
    for key, value in vars(p).items():
        if isinstance(value, dict | list | set):
            setattr(trial, key, copy.deepcopy(value))
    return trial


def rehearse(p, table, hand):
    """(plan, mesh) with all houses built, which nobody keeps: the ground is laid before them, their
    doors are known after."""
    trial, m = spare(p), mesh_math.Mesh()
    buildings(m, trial, table, p.shape("road"), LineString(p.own.ROUTE))
    for q in hand:
        q.build(m, trial)
    enter(trial, m.houses)
    return trial, m


def mended(holes, own, once, bounds):
    """The cuts in the ground without those that nothing in the rehearsal `once` covers: under a
    part that a house does not draw the ground goes on. What the place builds itself (`own`) is not
    in the rehearsal and stays cut, or a brook or a pool would be laid over."""
    left = skyholes.left_open(once, holes.difference(own), bounds)
    return holes.difference(left.buffer(0.02).difference(own))


def front_walks(p, trial, d):
    """The walks to the doors of all houses (frontwalks.py), and why a door has none."""
    paved = [d[k] for k in ("pave", "yard", "lot")]
    outlines = {b["id"]: footprint(b) for b in p.d["buildings"]}
    shut = {b["id"] for b in p.d["buildings"] if b.get("use") in ("garage", "shed")}
    homes = [h for h in trial.homes if h[0] not in shut]
    road = unary_union([d[k] for k in ("road", "white", "yellow")])
    return frontwalks.plan(homes, trial.fronts, outlines, paved, road, p.d["trees"])


def uncovered(hand, p):
    """The places inside the outlines of the modules by hand over which they draw nothing: a court,
    the foot of a stair. The ground goes on there. Each module builds once into a mesh that nobody
    keeps, with a plan of its own."""
    bare.all = [q for q in hand if hasattr(q, "footprint")], p
    with ProcessPoolExecutor(min(12, os.cpu_count() or 1), FORK) as pool:
        return unary_union(list(pool.map(bare, range(len(bare.all[0])))))


def bare(k):
    """What the module number `k` of `bare.all` leaves open inside its outline. Only in a process of
    its own: a module may spoil the plan."""
    hand, p = bare.all
    q, m = hand[k], mesh_math.Mesh()
    q.build(m, p)
    faces = [Polygon([pos[k][:2] for k in idx[i : i + 3]])
             for pos, nrm, idx in m.parts.values() for i in range(0, len(idx), 3)
             if nrm[idx[i]][2] > 0.05]  # fmt: skip
    over = unary_union([f.buffer(0.02) for f in faces if f.area > 1e-5])
    return q.footprint().difference(over).buffer(-0.04).buffer(0.06)


def planted(p, table, road):
    """The plants that looks name; no rule sets bushes before those houses (props.yard)."""
    count = 0
    for b in p.d["buildings"]:
        known = table.get(b["id"]) or {}
        edge = known.get("edge")
        if edge is None and any(q.get("side", "front") == "front" for q in known.get("fences", ())):
            edge = ""  # the look has its own fence there
        if edge is not None:
            p.props.edges[b["id"]] = edge
        if rows := known.get("plants"):
            foot = footprint(looks.shaped(b, known))  # the walls as they are drawn
            ring = max(getattr(foot, "geoms", [foot]), key=lambda g: g.area).exterior.coords
            count += plants.place(
                p, p.props, rows, ring, heading(b, known, road), known.get("porches", ())
            )
            p.props.planted.add(b["id"])
    return count


def enter(p, houses_):
    """The doors and porches of the houses drawn, for what stands round them (props.py)."""
    known = [q[1:] for q in p.homes]
    for h in houses_:
        if h.doorway and tuple(h.doorway) not in known:
            p.homes.append((h.row.get("id"), *h.doorway))
        p.fronts += [q for q in h.fronts if q not in p.fronts]


def off_the_porches(p):
    """No tree stands in a porch or a bay: their outlines are known when the houses are built."""
    if p.fronts:
        fronts_ = unary_union([Polygon(q).buffer(0) for q in p.fronts]).buffer(0.3)
        p.d["trees"] = [t for t in p.d["trees"] if not fronts_.contains(Point(t[0], t[1]))]


def buildings(m, p, table, road, route):
    """Every body of every building: walls by the side they look at, a roof, its plant."""
    rows = [b for b in p.d["buildings"] if b["id"] not in p.taken]
    solid = []
    for b in rows:
        look = looks.of(b, table.get(b["id"]))
        b["look"] = look
        whole, *more = b["body"]  # a strip up to 2 m wide is a neighbour's edge in the scan
        b["body"] = [whole, *(q for q in more if not Polygon(q[0]).buffer(-1).is_empty)]
        for body in b["body"]:
            if body[1] is None or look.get("top"):
                body[1] = b["low"] + (look.get("top") or 7.0)
                b["body"] = [body]
                break
        solid.append((Polygon(b["body"][0][0]).buffer(0), b["body"][0][1]))
    tree = STRtree([s for s, _ in solid])
    count = {}
    for n, b in enumerate(rows):
        look, first = b["look"], solid[n][0]
        count[look["kind"]] = count.get(look["kind"], 0) + 1
        if b.get("parts"):
            known = table.get(b["id"])
            home = houses.House(m, b, looks.home_mats(b, known), p.z,
                                lambda x, y: road.distance(Point(x, y)))  # fmt: skip
            with m.inferred(looks.guessed(b, known).__contains__):
                home.build(p.own.detail(first))
            continue
        far = first.distance(route)
        near = [solid[i] for i in tree.query(first.buffer(2)) if i != n]
        done, roofs = [], []
        known = table.get(b["id"])
        if known and fronts.KEYS & set(known):
            done = block(m, p, b, known, look, near, road, 2 if far < p.own.NEAR else 1)
            if far < 260:
                units(m, first, first_roof(b, known), b["id"], [s for s, _ in done[1:]])
            continue
        sure = known and not known.get("unverified")
        # a known building's windows are guesses too: how many, and where in the wall
        with m.inferred((lambda mat: mat[0] == "glass") if sure else (lambda mat: True)):
            for ring, top in b["body"]:
                shape = Polygon(ring)
                c = shape.representative_point()
                under = [k for k, (s, t) in enumerate(done) if s.contains(c) and t < top]
                under = max(under, key=lambda k: done[k][1], default=None)
                low = None if under is None else done[under][1]
                plant = low is not None and is_plant(top - low, shape, first)
                style = looks.PLANT if plant else look["style"]
                mats = looks.PLANT_MATS if plant else look["mats"]
                r = list(shapely.geometry.polygon.orient(shape).exterior.coords)
                for a, bb in zip(r, r[1:], strict=False):
                    if math.dist(a, bb) < 0.05:
                        continue
                    for s, e, party in pieces(a, bb, near if low is None else []):
                        mid = Point((s[0] + e[0]) / 2, (s[1] + e[1]) / 2)
                        foot = roofs[under] if low is not None else min(p.z(*s), p.z(*e)) - 0.3
                        side = "party" if party else "back" if plant else "street" if (
                            low is not None or mid.distance(road) < 13) else "back"  # fmt: skip
                        away = mid.distance(route)
                        lod = 2 if away < 45 and side == "street" else 1 if away < 120 else 0
                        if b.get("use") == "college":
                            lod = 2  # the campus is what one comes to see
                        if math.dist(a, bb) > look.get("by_hand", math.inf):
                            if look.get("open"):
                                continue
                            side, party = "party", math.inf  # the place builds this side itself
                        use = style if low is None else style | {"shop": False}
                        if low is None:
                            level = max(p.z(*s), p.z(*e))
                            facade.Wall(m, s, e, mats).flat(0, math.dist(s, e), foot, level, "base")
                            foot = level
                        facade.wall(m, s, e, foot, top, mats, use, side, lod,
                                    look.get("floors") if len(b["body"]) == 1 else None,
                                    party)  # fmt: skip
                par = (facade.STYLE | style)["parapet"]
                roof(m, r[:-1], top - par, top, look["roof"], mats["trim"])
                done.append((shape, top))
                roofs.append(top - par)  # what stands on it begins there, not at the parapet's top
                if not plant and far < 260:
                    units(m, shape, top - par, b["id"], [s for s, _ in done[1:]])
    return count


def is_plant(tall, shape, whole):
    """Whether a body that stands on another is a machine or a stair house, not a storey."""
    small = shape.area < 0.3 * whole.area
    return shape.area < 60 or tall < 2.4 or (small and tall < 6.5)


def heading(b, known, road):
    """The way a building's front looks: as the look says, else the long wall nearest a street. A
    point of the compass means the longest wall that looks about there: windows laid along another
    line slip off a wall that stands askew. Degrees are taken as they are."""
    r = list(shapely.geometry.polygon.orient(Polygon(b["body"][0][0])).exterior.coords)
    if known and known.get("front") is not None:
        x, y = way = sides.compass(known["front"])
        long = {}
        for a, c in zip(r, r[1:], strict=False) if isinstance(known["front"], str) else ():
            d = math.dist(a, c)
            n = ((c[1] - a[1]) / max(d, 0.01), -(c[0] - a[0]) / max(d, 0.01))
            if d > 1 and n[0] * x + n[1] * y > 0.77:  # within 40 degrees
                key = round(math.degrees(math.atan2(*n)) / 3)
                long[key] = max(long.get(key, (0.0, n)), (long.get(key, (0.0,))[0] + d, n))
        return max(long.values())[1] if long else way
    best = None
    for a, c in zip(r, r[1:], strict=False):
        d = math.dist(a, c)
        if d < 2.5:
            continue
        off = road.distance(Point((a[0] + c[0]) / 2, (a[1] + c[1]) / 2))
        if best is None or off - 0.02 * d < best[0]:
            best = (off - 0.02 * d, ((c[1] - a[1]) / d, -(c[0] - a[0]) / d))
    return best[1] if best else (0.0, -1.0)


def first_roof(b, known):
    return b["body"][0][1] - known.get("parapet", 0.6)


def block(m, p, b, known, look, near, road, detail):
    """A building with a flat roof as its look says it (fronts.py): [(outline, top)]."""
    front, done, mats = (
        heading(b, known, road),
        [],
        look["mats"]
        | {k: looks.paint(known[k], "metal") for k in ("door", "garage", "rail") if k in known},
    )
    roofs = []  # how high the roof of each body lies
    if "sill" in known:
        mats["sill"] = looks.paint(known["sill"])
    if "pier" in known:
        mats["pier"] = looks.material(*known["pier"])
    tall = [t for r, t in b["body"] if Polygon(r).area >= 60]
    whole = max(tall, default=b["body"][0][1])
    for ring, top in b["body"]:
        shape = Polygon(ring)
        c = shape.representative_point()
        under = [k for k, (s, t) in enumerate(done) if s.contains(c) and t < top]
        under = max(under, key=lambda k: done[k][1], default=None)
        low = None if under is None else done[under][1]
        plant = low is not None and known.get("plant", is_plant(top - low, shape, done[0][0]))
        r = list(shapely.geometry.polygon.orient(shape).exterior.coords)
        names = {"wall": "wall", "walls": "wall", "windows": "window", "trim": "trim"}
        unsure = looks.unsure(known, ())
        guess = tuple(names[k] for k in unsure if k in names)
        leaf = mats.get("door") if "door" in unsure else None
        with m.inferred(
            lambda mat, plant=plant, guess=guess, leaf=leaf: plant
            or mat == leaf
            or known.get("unverified") is True
            or (mat[1].startswith(guess))
        ):
            own = {"cornices": [], "parapet": 0.05, "windows": {k: {"+": []} for k in sides.ORDER}}
            body = fronts.Block(m, r, b["low"], top, own | {"levels": [0]} if plant else known,
                                looks.PLANT_MATS if plant else mats, front,
                                None if plant else whole)  # fmt: skip
            body.number, body.key = len(done), b["id"]
            # on the roof below, which lies lower than the top of its parapet
            flat = None if low is None else roofs[under]
            foot = lambda s, e, flat=flat: flat if flat is not None else (  # noqa: E731
                min(p.z(*s), p.z(*e)) - 0.3)  # fmt: skip
            hem = near if low is None else []
            body.build(lambda s, e, hem=hem: pieces(s, e, hem), foot, detail, low is None)
            par = 0.05 if plant else known.get("parapet", 0.6)
            roof(m, r[:-1], top - par, top, look["roof"], mats["trim"])
        if not done:
            for q in known.get("fences", []):
                with m.inferred(lambda mat, unsure=unsure: "fences" in unsure):
                    porches.fence_of_flat(body, q, p.z, detail)
        done.append((shape, top))
        roofs.append(top - par)
    return done


def units(m, shape, z, key, taken):
    """Air handlers on a large roof, set by the building's number (UNVERIFIED)."""
    if shape.area < 260:
        return
    x0, y0, x1, y1 = shape.bounds
    for k in range(min(6, int(shape.area // 300) + 1)):
        h = zlib.crc32(f"{key}/{k}".encode())
        q = Point(x0 + (x1 - x0) * (h % 997) / 997, y0 + (y1 - y0) * (h // 997 % 991) / 991)
        w = 1.2 + h % 7 * 0.2
        if shape.buffer(-3).contains(q) and all(t.distance(q) > 3 for t in taken):
            a = h % 2 * math.pi / 2
            tall = 1.3 + h % 5 * 0.2
            with m.inferred():
                m.box((q.x, q.y), (math.cos(a), math.sin(a)), (w, w * 0.6), z, z + tall,
                      looks.PLANT_MATS["wall"])  # fmt: skip


def tree_list(p, trees):
    """The trees as the viewer's own list (viewer/trees-math.js rowTrees), y up."""
    kinds = p.d["kinds"]
    rows = []
    for x, y, h, r, k, *at in trees:
        z = at[0] if at else p.z(x, y)
        clear = min(2.6, h * 0.24)
        rows += [k, 0, x, round(z + clear + (h - clear) / 2, 3), -y, r, round((h - clear) / 2, 3),
                 r, x, round(z, 3), -y, h, r, round(clear, 3),
                 round(zlib.crc32(f"{x}{y}".encode()) % 628 / 100, 2)]  # fmt: skip
    return {"kinds": kinds, "rows": rows}


def read(folder, name):
    path = Path(folder) / f"{name}.json"
    return json.loads(path.read_text()) if path.exists() else {}


def footprint(b):
    """The ground that a building covers whole: the walls of a house stand in from its eaves, and
    there is ground between two of its wings."""
    if "parts" not in b:
        return Polygon(b["body"][0][0]).buffer(0)
    (x, y), (ux, uy) = b["at"], b["turn"]
    tall = max(r[5] for r in b["parts"])  # under a porch, which a look may move, the ground goes on
    rows = [
        box(r[0], r[2], r[1], r[3]).buffer(-0.45, join_style="mitre")
        for r in b["parts"]
        if r[5] >= 3.6 or tall < 3.6 or str(r[4]).startswith("gambrel")  # its low eaves are walls
    ]
    return affine_transform(unary_union(rows), [ux, -uy, uy, ux, x, y])


def main(folder, out, window=None):
    """`window`: a box of the place's frame, to build only that, as one file (square.py)."""
    sys.path.insert(0, str(folder))
    where, table, years = read(folder, "place"), looks.table(folder), read(folder, "years")
    p = Plan(read(folder, "plan"), importlib.import_module("own"))
    hand = byhand.modules(folder)
    p.taken = p.own.OWN | set(byhand.owned(hand))
    letters.trades[:] = read(folder, "trades")
    if window:
        p.window = box(*window).intersection(p.window)
        p.d["buildings"] = [
            b for b in p.d["buildings"] if p.window.intersects(Polygon(b["body"][0][0]))
        ]
        hand = [q for q in hand if byhand.ids(q) & {b["id"] for b in p.d["buildings"]}]
    p.d["buildings"] = [looks.shaped(b, table.get(b["id"]), years.get(b["id"]))
                        for b in p.d["buildings"]]  # fmt: skip
    m = mesh_math.Mesh(where["square"], where["name"], where["mark"])
    road = p.shape("road")
    streets = road.buffer(5.2, join_style="mitre")
    hidden = decks(m, p, streets, road.union(p.shape("pave")))
    rail_z = tracks(m, p)
    made = [q.footprint() for q in hand if hasattr(q, "footprint")]
    drawn = {k for q in hand if hasattr(q, "footprint") for k in byhand.ids(q)} | p.own.OWN
    open_ = uncovered([*hand, *getattr(p.own, "BUILT", ())], p)
    made = unary_union([p.own.holes(), *made]).difference(open_)
    own = made.buffer(0.4)  # no tree grows through what the place builds itself
    p.d["trees"] = [t for t in p.d["trees"] if not own.contains(Point(t[0], t[1]))]
    holes = unary_union([made, *(footprint(b) for b in p.d["buildings"] if b["id"] not in drawn)])
    street = p.own.streetscape
    trial, once = rehearse(p, table, hand)
    holes = mended(holes, p.own.holes(), once, p.window.bounds)
    way = lambda b: heading(b, table.get(b["id"]), road)  # noqa: E731
    p.drives = driveways.rows(p.d["buildings"], table, way, road, footprint)
    # the ways in for cars, but for openings that lie over the ground
    p.gates = strips.paired([g for g in once.gates if g[0][2] - p.z(*g[0][:2]) < 0.6])
    d = surfaces(p, hand, p.gates)
    (rows, why), laid = front_walks(p, trial, d), {}
    for key, w in rows:
        if "walk" in (table.get(key) or {}):
            laid.setdefault(tuple(table[key]["walk"]), []).append(w)
    walks = unary_union([w for _, w in rows])
    print(f"walks to house doors: {len(rows)};", dict(collections.Counter(why.values())))
    ends = unary_union([hidden, p.own.raised()]).buffer(-0.02)
    if p.ramps:  # the street has its points where the ramp has them, so that they fit
        ends = cuttings.dense(ends, *p.ramps)
    laid = {k: unary_union(v) for k, v in laid.items()}
    lines = [s["line"] for s in read(folder, "streets").get("streets", ())]
    ground(m, p, d, holes, ends, walks, where["square"], laid, lines)
    p.d["trees"] = [t for t in p.d["trees"] if not p.laid["road"].contains(Point(t[0], t[1]))]
    props.species(p.d, street.MIX)
    p.own.grown(p.d)  # trees whose kind somebody saw
    print("trees in the paving:", treebeds.plant(m, p, holes))
    p.props = m.props = props.Props(p)
    p.props.ready(p.laid["road"], holes)
    n = mesh_math.Mesh.triangles(m)
    print("ground and decks", n)
    route = LineString(p.own.ROUTE)
    print(buildings(m, p, table, road, route), "buildings", m.triangles() - n)
    enter(p, m.houses)
    off_the_porches(p)
    n = m.triangles()
    p.own.build(m, p, rail_z)
    for q in hand:
        q.build(m, p)
    plain = sidewalls.town(m, p.d["buildings"], table, years, p.own.OWN, way)
    print("plain sheets of walls dressed:", len(plain))
    print("flat roofs with parts:", rooftops.town(m, p.d["buildings"], table, p.own.OWN))
    enter(p, m.houses)  # those of the modules by hand too
    off_the_porches(p)
    print("plants of looks", planted(p, table, road))
    with m.inferred():
        print("props", street.build(m, p, read(folder, "streets")))
    print("own buildings", m.triangles() - n)
    crowns.clear(m, p)
    aside, gone = trunks.off(m, p)
    print(f"trees on ground for cars: {aside} moved to a lawn, {gone} taken out")
    print("trees set on the ground as drawn:", trunks.stand(m, p))
    astray = p.props.in_the_road()
    for kind, x, y in astray:
        print(f"stands in the road: {kind} at {x:.1f}, {y:.1f}")
    for kind, x, y in p.props.in_the_paint():
        print(f"lies in the paint of a crossing: {kind} at {x:.1f}, {y:.1f}")
    moved, past = boards.fit(m)
    print("blocks of words fitted to their boards:", len(moved))
    for line in past:
        print("words past their board:", line)
    print("small draws put in others:", mesh_math.gather(m))
    free = [e for e in loose.town(m, p.z) if not held(e[0], p.hung)]
    for at, size in free:
        print("hangs in the air:", " x ".join(map(str, size)), "m, middle at", at)
    turned = outward.town(m)
    for name, at, size in turned:
        print("inside out:", name, " x ".join(map(str, size)), "m, middle at", at)
    known = sum(letters.drawn.values())
    print(f"boards that nobody read: {len(letters.drawn)}, {known} with the map's trade")
    for at, area in skyholes.town(m, p.window.bounds):
        print(f"no surface under the sky: {area} m2 round {at[0]}, {at[1]}")
    new, hang = [], []
    if not window:
        cut = unary_union([holes, p.own.raised()])
        solid = unary_union([Polygon(b["body"][0][0]).buffer(0.2) for b in p.d["buildings"]])
        seen = gaps.town(m, cut, p.top, solid, p.window.bounds)
        with m.inferred():
            many, left = shut.town(m, seen, cut, p.top, solid, p.window.bounds)
        new = gaps.unknown(left, read(folder, "gaps").get("known", ()))
        print(f"gaps at the foot of what stands on a cut: {len(seen)}, {many} closed with wall,",
              f"{len(left)} left, {len(new)} of them new")  # fmt: skip
        for x, y, low, high, n in new:
            print(f"gap: {x}, {y}, {low} to {high} m over the ground, {n} looks")
        hang = hanging.town(m, p.d["rails"], rail_z, road.union(p.shape("pave")), p.d["box"])
        print("metres of track that hang free:", len(hang))
        for x, y, _, low, high in hang:
            print(f"the railway hangs free: {x}, {y}, open {high} to {low} m under its bed")
    if window:
        p.props.keep(lambda row: p.window.intersects(Point(row[1], row[2])))
        extras = {"treeList": tree_list(p, []),
                  "propList": p.props.square(None, None, m.cell, where["origin"])}  # fmt: skip
        mesh_math.write_glb(m.square(None, None, where["origin"]), out, extras,
                            "tools/town/square.py")  # fmt: skip
        return
    far = read(folder, "far")
    if far:
        far["woods"] = woods.read(folder)
    # the river and the parks lie where the map has them
    wide = mesh_math.Mesh(1500.0, where["name"], where["mark"])
    with wide.inferred(lambda mat: mat[1] not in ("far_river", "far_green")):
        houses = [Polygon(b["body"][0][0]).buffer(0) for b in p.d["buildings"]]
        stands = unary_union([own, *houses])  # a house across the plan's edge is the plan's
        rim = seam.Rim(m, p.d["box"], p.z) if far else None
        town = p.laid["road"], d["yellow"]
        made, wild, things, wood = (
            outskirts.build(wide, p, far, lay, stands, rim, town) if far else (0, [], [], [])
        )
    print(made, "far buildings,", len(wild), "+", len(wood), "far trees,", wide.triangles())
    print("all", m.triangles())
    split = seam.cracks(rim, wide) if far else []
    for long, high, a, b in split:
        print(f"crack at the town's edge: {long:.1f} m from {a} to {b}, up to {high} m")
    about = "campus-explorer tools/town"
    trees = tree_list(p, p.d["trees"])
    here = {"about": where["about"]} | p.own.place(p, rail_z)
    # squares of the map: a file for each, in the frame of the campus
    Path(out).mkdir(parents=True, exist_ok=True)
    for i, j in sorted({k[1:3] for k in m.parts}):
        own = squared(trees, i, j, m.cell, where["origin"])
        extras = {"treeList": own} if own["rows"] else {}
        put = p.props.square(i, j, m.cell, where["origin"])
        extras |= {"propList": put} if put["rows"] else {}
        path = Path(out) / f"{where['name']}_{i}_{j}.glb"
        mesh_math.write_glb(m.square(i, j, where["origin"], near=False), path, extras, about)
        fine = m.square(i, j, where["origin"], near=True)
        if fine.parts:  # gutters and the like, which a phone never loads
            path = Path(out) / f"{where['name']}_near_{i}_{j}.glb"
            mesh_math.write_glb(fine, path, None, about)
    if far:
        far_trees = squared(tree_list(p, wild), None, None, m.cell, where["origin"])
        path = Path(out) / f"{where['name']}_far.glb"
        shifted = wide.square(None, None, where["origin"])
        extras = {"treeList": far_trees}
        extras |= {"propList": props.listed(things, where["origin"])} if things else {}
        mesh_math.write_glb(shifted, path, extras, about)
        if wood:
            (Path(out) / "woods.bin").write_bytes(woods.raw(wood, where["origin"]))
    (Path(out) / "place.json").write_text(json.dumps(here))
    finish(free, astray, turned, split, past, new, hang)


def held(at, hung):
    """Whether a part whose middle is `at` hangs from a prop, which the mesh does not have."""
    return any(math.dist(at[:2], q) < 0.3 for q in hung)


def finish(free, astray, turned=(), split=(), past=(), gap=(), hang=()):
    """A town with parts that hang in the air or with a pole in the roadway is not done."""
    if free:
        sys.exit(f"{len(free)} parts touch nothing that stands on the ground (loose.py)")
    if astray:
        sys.exit(f"{len(astray)} props and trees stand in the road (props.py)")
    if turned:
        sys.exit(f"{len(turned)} closed bodies are inside out (outward.py)")
    if split:
        sys.exit(f"{len(split)} cracks between the town and the land round it (seam.py)")
    if past:
        sys.exit(f"{len(past)} signs have words past their board (boards.py): {'; '.join(past)}")
    if gap:
        sys.exit(f"{len(gap)} gaps at the foot of buildings that gaps.json does not have (gaps.py)")
    if hang:
        sys.exit(f"{len(hang)} metres of track hang free where no bridge is (hanging.py)")


def squared(trees, i, j, cell, origin):
    """The trees of one square, moved by `origin` (rows of 15 numbers, y up: tree_list)."""
    rows, (x, y) = [], origin
    for k in range(0, len(trees["rows"]), 15):
        r = trees["rows"][k : k + 15]
        if i is None or (math.floor(r[8] / cell), math.floor(-r[10] / cell)) == (i, j):
            r[2], r[8], r[4], r[10] = r[2] + x, r[8] + x, r[4] - y, r[10] - y
            rows += [round(v, 3) for v in r]
    return {"kinds": trees["kinds"], "rows": rows}


if __name__ == "__main__":
    main(*sys.argv[1:3])
