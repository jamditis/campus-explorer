"""The city round downtown (far.py's plan) as faces: ground, main streets, parks and river in one
net, and plain bodies for the buildings, the taller ones with a dark band for each row of windows.
Colours and roofs are UNVERIFIED: they give a city of brick and concrete, no building its own."""

import math
import zlib

import mesh as mesh_math
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapely.prepared import prep
from shapes import faces_of

MATS = {
    "river": ("water", "far_river", "#3d4a49"),
    # by these kinds and names the viewer gives them the snow, the rain and the grain of the town's
    "road": ("asphalt", "far_road", mesh_math.ROAD["road"]),
    "line": ("", "far_line_yellow", "#c9a437"),
    "walk": ("concrete", "far_walk", "#b5aa99"),
    "green": ("grass", "far_green", "#5f7a43"),
    "town": ("", "far_town", "#7d786f"),
}
WALLS = ["#8a5f50", "#7d5548", "#93705a", "#a08a74", "#a39d90", "#8e8a82", "#b0a893", "#6f5a50"]
ROOFS = ["#6d6b68", "#58585a", "#7f7c76", "#4c4d50"]
BLEND, SINK = 160.0, 0.35
WIDE = {"motorway": 15, "trunk": 14, "primary": 14, "secondary": 13, "tertiary": 11,
        "residential": 9}  # fmt: skip
WALKED = {"primary", "secondary", "tertiary", "residential", "unclassified", "living_street"}
VERGE, WALK, SEEN = 1.2, 1.5, 260  # m: grass beside the kerb, a walk, how far out walks are drawn
IN = 0.3  # m inside the town's edge: there the width of its roadway is read
LINED = 390  # m round the town in which far.json has a line for each street (far.py, NEAR)


class Land:
    """Ground heights outside the plan: the elevation model, led over to the plan's at its edge.
    `rim`: the heights of the ground as it is drawn there (seam.py). `more`: modules of the place
    that stand outside its plan; `ground` of one puts the land right where the model is too coarse.
    """

    def __init__(self, p, far, rim=None, more=()):
        self.p, self.f, self.rim, self.more = p, far, rim, more
        self.x0, self.y0 = p.x0 - far["reach"], p.y0 - far["reach"]
        z, n = far["z"], far["nx"]
        low = min(v for v in z if v is not None)
        self.grid = [[z[j * n + i] if z[j * n + i] is not None else low for i in range(n)]
                     for j in range(far["ny"])]  # fmt: skip

    def dem(self, x, y):
        s, g = self.f["step"], self.grid
        u = min(max((x - self.x0) / s, 0), len(g[0]) - 1.001)
        v = min(max((y - self.y0) / s, 0), len(g) - 1.001)
        i, j = int(u), int(v)
        a, b = u - i, v - j
        low = g[j][i] * (1 - a) + g[j][i + 1] * a
        return low * (1 - b) + (g[j + 1][i] * (1 - a) + g[j + 1][i + 1] * a) * b

    def z(self, x, y):
        out = self.coarse(x, y)
        for own in self.more:
            out = own.ground(x, y, out)
        return out

    def coarse(self, x, y):
        p = self.p
        cx, cy = min(max(x, p.x0), p.x1), min(max(y, p.y0), p.y1)
        w = max(0.0, 1 - math.hypot(x - cx, y - cy) / BLEND)
        if self.rim:
            return self.dem(x, y) + w * (self.rim.z(x, y) - self.dem(cx, cy))
        return self.dem(x, y) + w * (p.z(cx, cy) - self.dem(cx, cy)) - SINK * w


def leaves(row, edge):
    """[(the point where a street leaves the town, the way it goes on from there)]."""
    out = []
    for q, r in ((row[0], row[1]), (row[-1], row[-2])):
        if edge.distance(Point(q)) < 0.5:
            d = math.dist(q, r)
            out.append((Point(q), ((r[0] - q[0]) / d, (r[1] - q[1]) / d)))
    return out


def crossings(lines):
    """The points where three or more arms of streets meet. A street that only goes on in a second
    row of the map has two."""
    tree, found = STRtree(lines), []
    at = [Point(q) for g in lines for q in (g.coords[0], g.coords[-1])]
    for i, j in zip(*tree.query(lines, predicate="intersects"), strict=True):
        if i < j:
            both = lines[i].intersection(lines[j])
            at += [q for q in getattr(both, "geoms", [both]) if q.geom_type == "Point"]
    for q in at:
        arms = 0
        for i in tree.query(q.buffer(0.5), predicate="intersects"):
            c = lines[i].coords
            arms += sum(q.distance(Point(e)) < 0.5 for e in (c[0], c[-1])) or 2
        if arms > 2:
            found.append(q)
    return found


def joints_of(arms):
    """A round piece where the ends of two streets [(line, half its width)] meet: each ends square,
    and at a bend a wedge of grass would stay open between them."""
    ends = [(Point(q), half) for g, half in arms for q in (g.coords[0], g.coords[-1])]
    tree, out = STRtree([q for q, _ in ends]), []
    for i, (q, half) in enumerate(ends):
        for j in tree.query(q.buffer(0.1), predicate="intersects"):
            if j > i:
                out.append(q.buffer(min(half, ends[j][1]), quad_segs=4))
    return out


def eased(row, to, over=40.0):
    """A street's line (from the edge outward) that starts at `to`, the middle of the town's own
    roadway there, and comes to the map's line within `over` metres: the two lie up to some metres
    apart, and one side of the street would run into the town's walk. A shorter row comes to it at
    its end, where the next row goes on."""
    line = LineString(row)
    over = min(over, line.length)
    dx, dy = to.x - row[0][0], to.y - row[0][1]
    at = {line.project(Point(q)) for q in row} | {5.0 * k for k in range(int(over / 5) + 1)}
    out = []
    for s in sorted(a for a in at if a <= line.length):
        q, t = line.interpolate(s), max(0.0, 1 - s / over)
        t = t * t * (3 - 2 * t)
        out.append((q.x + dx * t, q.y + dy * t))
    return out


def opening(edge, road, q, upright, slant):
    """(from, to) along `edge`, a line just inside the town's: the roadway that ends there at `q`,
    or None. Its painted lines divide it, so what lies within 10 cm is one. 5 m: a street of the
    map that starts at a crossing's corner leaves through the crossing."""
    at = edge.intersection(road).intersection(q.buffer(30 / slant))
    rows = sorted((g.bounds[1], g.bounds[3]) if upright else (g.bounds[0], g.bounds[2])
                  for g in getattr(at, "geoms", [at]) if g.length > 0)  # fmt: skip
    whole = []
    for a, b in rows:
        if whole and a - whole[-1][1] < 0.1:
            whole[-1][1] = max(whole[-1][1], b)
        else:
            whole.append([a, b])
    here = q.y if upright else q.x
    a, b = min(whole, key=lambda w: max(w[0] - here, here - w[1]), default=(here + 9, here + 9))
    return (a, b) if max(a - here, here - b) < 5 else None


def painted(row, q, marks, upright, way):
    """The way of the yellow line: it goes on from the town's own, which need not be in the
    middle, and comes to the middle of the street `row`. None when the town's is not at `q`."""
    near = marks.intersection(q.buffer(3))
    if near.is_empty:
        return None
    x0, y0, x1, y1 = near.bounds
    dx, dy = way
    if upright:
        to = Point(q.x, (y0 + y1) / 2 + IN * dy / max(abs(dx), 0.1))
    else:
        to = Point((x0 + x1) / 2 + IN * dx / max(abs(dy), 0.1), q.y)
    first = q.distance(Point(row[1])) < 1e-6  # row[0] lies inside the town
    line = row[1:] if first else row[-2::-1]
    return eased(line, to)


def streets(lanes, core, road=None, yellow=None):
    """{"road", "line", "walk"}: the streets that leave the town, as wide as its own at the edge,
    with their walks and with the middle line of those that have one there. Widths of the others,
    the walks and how far the line goes are UNVERIFIED."""
    # on the edge itself a curb that runs along it can lie to either side
    just_in = core.buffer(-IN, join_style="mitre").exterior
    edge, out, arms = core.exterior, {"road": [], "line": [], "walk": []}, []
    for kind, row in lanes:
        wide, mid = WIDE.get(kind, 7), kind in ("primary", "secondary", "tertiary")
        ruled = None  # where the yellow line goes, when it is not the street's middle
        for q, (dx, dy) in leaves(row, edge):
            upright = min(abs(q.x - edge.bounds[0]), abs(q.x - edge.bounds[2])) < 0.5
            slant = max(abs(dx if upright else dy), 0.1)  # 1: straight out, near 0: along the edge
            if road is not None:
                ends = opening(just_in, road, q, upright, slant)
                if ends:  # from there out to the edge, along the street
                    on = IN * (dy if upright else dx) / slant
                    ends = ends[0] + on, ends[1] + on
                # the edge cuts a street at a slant: its width is across it, not along the edge
                size = (ends[1] - ends[0]) * slant if ends else 0
                if size > 3:
                    middle = sum(ends) / 2
                    if size < 1.6 * wide:
                        wide = size
                    else:  # a crossing lies on the edge: its streets share the opening
                        here, half = q.y if upright else q.x, wide / 2 / slant
                        middle = min(max(here, ends[0] + half), ends[1] - half)
                    first = q.equals(Point(row[0]))
                    to = Point(q.x, middle) if upright else Point(middle, q.y)
                    row = eased(row if first else row[::-1], to)
                    row = row if first else row[::-1]
                    q = Point(row[0] if first else row[-1])
                mid = yellow is not None and yellow.distance(q) < 3
            # from inside the town, so that no corner of its end stays open at a slant
            deep = 1 + (wide / 2 + VERGE + WALK) / slant
            back = (q.x - dx * deep, q.y - dy * deep)
            row = [back, *row] if q.equals(Point(row[0])) else [*row, back]
            if mid and road is not None:
                ruled = painted(row, q, just_in.intersection(yellow), upright, (dx, dy))
        line = LineString(row)
        out["road"].append(line.buffer(wide / 2, cap_style="flat", join_style="mitre"))
        if mid and not kind.startswith("motorway"):
            out["line"] += [LineString(ruled or row).offset_curve(d).buffer(0.053, cap_style="flat")
                            for d in (-0.108, 0.108)]  # as the town's own  # fmt: skip
        if kind in WALKED:
            far = line.intersection(core.buffer(SEEN))
            a, b = (far.buffer(wide / 2 + VERGE + w, cap_style="flat") for w in (WALK, 0))
            out["walk"].append(a.difference(b))
        arms.append((line, wide / 2))
    out["road"] += joints_of(arms)
    out = {k: unary_union(v) for k, v in out.items()}
    cross = out["road"].buffer(1.0)  # no line over a crossing, no walk over a street
    joints = unary_union([q.buffer(9) for q in crossings([LineString(row) for _, row in lanes])])
    out["line"], out["walk"] = out["line"].difference(joints), out["walk"].difference(cross)
    return {k: v.difference(core) for k, v in out.items()}


def roadway(rough, road, core):
    """The far roadway: near the town only the streets, which fit its openings. The map's rough
    shape has one width for each kind of street and would lie before the town's kerbs there."""
    return rough.difference(core.buffer(LINED, join_style="mitre")) | road


def wanted(area, away):
    """A small house far off is under a pixel: it stays out."""
    return area > (45 if away < 450 else 110 if away < 900 else 260)


def homes(m, ring, foot, eaves, wall, roof):
    """A house of four corners with a ridge along it."""
    if math.dist(ring[0], ring[1]) < math.dist(ring[1], ring[2]):
        ring = [*ring[1:], ring[0]]
    a, b, c, d = ring
    rise = 0.38 * math.dist(b, c)
    s = ((a[0] + d[0]) / 2, (a[1] + d[1]) / 2, eaves + rise)
    e = ((b[0] + c[0]) / 2, (b[1] + c[1]) / 2, eaves + rise)
    m.prism(ring, foot, eaves, wall, False, False)
    m.poly([(*a, eaves), (*b, eaves), e, s], roof)
    m.poly([(*c, eaves), (*d, eaves), s, e], roof)
    m.poly([(*d, eaves), (*a, eaves), s], wall)
    m.poly([(*b, eaves), (*c, eaves), e], wall)


def panes(m, ring, z, eaves):
    """The windows of a house beside the plan, two rows of them, of the town's glass: some of
    them have light at night."""
    floors = max(1, min(round((eaves - z) / 2.9), int((eaves - z) / 2.45)))  # the top row fits
    high = (eaves - z) / floors
    for (ax, ay), (bx, by) in zip(ring, [*ring[1:], ring[0]], strict=True):
        d = math.hypot(bx - ax, by - ay)
        n = int(d / 3.2)
        if not n:
            continue
        ux, uy = (bx - ax) / d, (by - ay) / d
        for k in range(floors):
            for j in range(n):
                s = d * (j + 0.5) / n
                a, b = ((ax + ux * q + uy * 0.05, ay + uy * q - ux * 0.05)
                        for q in (s - 0.45, s + 0.45))  # fmt: skip
                lo, hi = z + high * k + 1.0, z + high * k + 2.4
                m.poly([(*a, lo), (*b, lo), (*b, hi), (*a, hi)], ("glass", "window", "#2b3640"))


def garden(rows, blocked, land, inner):
    """Trees between the houses of the far streets, by the numbers of the houses: how many stand
    there is what the scan shows in the town itself, where each stands is UNVERIFIED."""
    out, shut = [], prep(blocked)
    for i, (x, y) in enumerate(rows):
        for k in range(3):
            h = zlib.crc32(f"{i}/{k}/{x:.0f}".encode())
            turn, off = h % 628 / 100, 9 + h // 700 % 11
            q = (x + math.cos(turn) * off, y + math.sin(turn) * off)
            if shut.contains(Point(q)) or inner.contains(Point(q)):
                continue
            tall = 9 + h // 9000 % 11
            out.append([round(q[0], 1), round(q[1], 1), tall, round(1.6 + 0.2 * tall, 1), h % 4,
                        round(land.z(*q), 2)])  # fmt: skip
    return out


def build(m, p, far, lay, drawn=None, rim=None, town=()):
    """Returns the number of buildings, the trees: [x, y, height, radius, kind, ground], and the
    kit's things out there (props.py `listed`).
    `drawn`: what the place's own modules cover; a body that they draw already stays out. `rim`:
    the town's ground along its edge, for the land to meet. `town`: its roadway and its yellow
    lines, which the streets that leave it go on from."""
    own = getattr(p.own, "FAR", {})
    mats, walls = MATS | own.get("mats", {}), own.get("walls", WALLS)
    more = own.get("more", ())  # what stands out there and has a module of its own
    land, core = Land(p, far, rim, more), box(p.x0, p.y0, p.x1, p.y1)
    reach, inner = far["reach"], core.buffer(-1.0, join_style="mitre")
    shapes = {"core": inner}
    for key in ("river", "road", "green"):
        shapes[key] = p.shape(key, far)
    if far.get("lanes"):
        out = streets(far["lanes"], core, *town)
        whole = roadway(shapes["road"], out["road"], core)
        shapes |= {"line": out["line"].intersection(whole), "road": whole}
        order = ("core", "river", "line", "road", "walk", "green")
        shapes["walk"] = out["walk"].difference(whole)
        shapes = {k: shapes[k] for k in order}
    old, m.cell = m.cell, 1500.0
    bounds = (p.x0 - reach, p.y0 - reach, p.x1 + reach, p.y1 + reach)
    disc = core.buffer(reach, quad_segs=6)
    shapes["out"] = box(*bounds).difference(disc)
    creases = [*(rim.creases(1.0) if rim else ()), *(g for o in more for g in o.net())]
    for face, name in faces_of(shapes, bounds, far["step"], creases):
        if name not in ("core", "out"):
            drop = 1.2 if name == "river" else 0.0
            lay(m, face, mats[name or "town"], lambda x, y, d=drop: land.z(x, y) - d)
    for o in more:
        o.build(m, land.z, shapes["road"])
    rail = unary_union([LineString(r).buffer(12) for r in p.d["rails"]]
                       + [o.footprint() for o in more])  # fmt: skip
    n, near = 0, []
    for i, (ring, tall) in enumerate(far["buildings"]):
        poly = Polygon(ring)
        c = poly.centroid
        if not wanted(poly.area, core.distance(Point(c))) or poly.intersects(rail):
            continue
        if drawn is not None and poly.intersection(drawn).area > 0.6 * poly.area:
            continue
        n += 1
        foot = min(land.z(*q) for q in ring) - 0.5
        top = land.z(c.x, c.y) + tall
        wall = ("", "wall_far", walls[(i * 7 + i // 5) % len(walls)])
        roof = ("", "roof_far", ROOFS[(i * 5 + i // 3) % len(ROOFS)])
        close = core.distance(Point(c)) < own.get("near", 0)  # one sees them from the town's edge
        if close:
            pale = own["pale"]
            wall = ("", "wall_far", pale[(i * 7 + i // 5) % len(pale)])
        if own and len(ring) == 4 and poly.area < 420:
            homes(m, ring, foot, top - 1.5, wall, roof)
            if close:
                panes(m, ring, land.z(c.x, c.y), top - 1.5)
            near.append((c.x, c.y))
            continue
        m.prism(ring, foot, top, wall, False, False)
        m.poly([(*q, top) for q in ring], roof)
        if tall > 13:
            bands(m, ring, land.z(c.x, c.y), tall)
        elif close:  # a shop or a workshop beside a street that one can walk
            panes(m, ring, land.z(c.x, c.y), top)
    m.cell = old
    shut = [Polygon(r).buffer(2) for r, _ in far["buildings"]] if near else []
    shut += [o.footprint(23) for o in more]
    blocked = unary_union([shapes["road"].buffer(1.5), shapes["river"], rail, *shut])
    trees = garden(near, blocked, land, core) + [t for o in more for t in o.trees(land.z)]
    return n, trees, [row for o in more for row in o.shrubs(land.z)]


def bands(m, ring, z, tall):
    """The rows of windows of a tall far building: one dark strip for each floor and wall."""
    floors = round(tall / 3.6)
    for (ax, ay), (bx, by) in zip(ring, [*ring[1:], ring[0]], strict=True):
        d = math.hypot(bx - ax, by - ay)
        if d < 8:
            continue
        ux, uy = (bx - ax) / d, (by - ay) / d
        nx, ny = uy * 0.2, -ux * 0.2
        a, b = (ax + ux * 1.5 + nx, ay + uy * 1.5 + ny), (bx - ux * 1.5 + nx, by - uy * 1.5 + ny)
        for k in range(floors):
            low = z + tall * (k + 0.32) / floors
            high = low + tall * 0.38 / floors
            m.poly([(*a, low), (*b, low), (*b, high), (*a, high)], ("", "trim_far", "#4b5157"))
