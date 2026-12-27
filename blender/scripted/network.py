"""Streets as one network: the carriageway, walks, curbs and paint of the public streets in the
streets area, made from centre lines and cross sections and joined at the junctions by true
curb-return arcs. The carriageway is one outline (the union of every street's ribbon, less the
raised islands), so a junction has one owner and one triangulation, not strips that stop short of
each other.

usage: python3 blender/scripted/network.py [AREA ...]      (system Python with shapely 2)

Reads blender/scripted/AREA/network.json (every area that has one when none is named); writes
footprint.json and <prefix>_roads.json beside it, plan files in the format of README.md, each with
the sha256 of this file and of network.json (tests/py/test_network.py fails when they are stale:
run this again). CI has no shapely: Frame and
the path helpers are pure (geom.py only) and tested there; the union runs here only.

network.json, in model metres (x east, y north):
  prefix   the area's short name: its zones and object names start with it.
  frames   name -> {"centre": path}: a street's centre line, straight runs and true arcs. A frame
           measures s along the centre (0 at its first point; before 0 and past the end it goes
           on along the end runs) and t to its right (negative: left).
  streets  [{name, frame?, left, right, group?, profile?, evidence, unverified}]: the carriageway
           of one street, the strip between its left and right edge paths. Streets of one `group`
           join into one outline. The default group, `carriageway`, must be one piece; any other
           (a highway and its ramps) may be several, and gets no painted sheets.
  fills    [{name, ring, group?, profile?, ends?}]: paving that no ribbon covers. Inside a
           junction, keep its outline inside the ribbons, so it never shows as an edge; a traced
           road may be a fill of its own, with the `ends` (two points each) that get no curb.
  islands  [{name, ring, kind?, group?}]: raised islands, cut out of the group's carriageway,
           curbed all round.
  returns  {"default": r, "at": [{"xy": [x, y], "r": r}]}: the curb-return radius where two
           streets' edges meet (the nearest "at" within 15 m, else the default); shrunk to fit.
  dropped  [{at: [x, y], width, evidence}]: places where people cross (a ramp, a cut through an
           island): the curb nearest `at`, within 1 m, is open for `width` metres there.
  walks    [{name, frame, s: [a, b], t: [t0, t1], ...}]: concrete under the carriageway (layer
           2.9), so a mouth or an apron crosses it.
  areas    [{name, kind, frame?, ring, ...}]: other surfaces as in a plan file (aprons).
  paint    markings as in a plan file, with "frame": their points in (s, t); an arrow or a text
           with "heading" (degrees from the frame's direction at its s) instead of "angle".
  outline  {"bands": [{frame, s: [a, b], left: [[s0, s1, t]], right: [[s0, s1, t]]}],
           "rings": [path], "gap": metres}: the footprint, the union of bands and rings, kept
           `gap` clear of every area the streets area does not claim and that does not claim it.
  roadworks  {profiles, walls, graded, unders, bridges, barriers, lines}: roads at heights of
           their own and what stands on them (README, grades.py, roadworks.py). `profile` in a
           street or fill names its height line in `profiles`; the plan gets a `roads` list of
           their rings.
  rules    footprint.json's supersede rules (not "supersede": layout.load reads every file here);
  notes, footprint_notes, own_tiles_why: copied to the plan files.

A point in a path is [x, y] or [x, y, r]; ["st", s, t] or ["st", s, t, r] in the street's (or
item's) frame; ["run", s0, s1, t] the offset t of the frame from s0 to s1, one rounded corner per
arc of the centre it passes.
"""

import hashlib
import itertools
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import geom  # noqa: E402

# metres of straight run left between two tangent points, so rounding cannot break a fit
SLACK = 0.002
REACH = 15.0  # metres: a return radius given "at" a point applies to returns this near it
REACH_DROP = 1.0  # metres: a place to cross opens the curb that runs this near it


class Frame:
    """s along a centre path of straight runs and true arcs, t to its right."""

    def __init__(self, centre):
        pts = [tuple(p) for p in centre]
        self.pieces = []  # (s0, s1, "line", (start, u)) or (s0, s1, "arc", (start, u, R, turn))
        s, start = 0.0, pts[0][:2]
        for i in range(1, len(pts)):
            a, b = pts[i - 1][:2], pts[i][:2]
            u, d = _unit(a, b)
            r = pts[i][2] if len(pts[i]) > 2 and i < len(pts) - 1 else 0.0
            t_len, turn = 0.0, 0.0
            if r:
                w, _ = _unit(b, pts[i + 1][:2])
                turn = math.atan2(u[0] * w[1] - u[1] * w[0], u[0] * w[0] + u[1] * w[1])
                t_len = r * math.tan(abs(turn) / 2)
            end = (b[0] - u[0] * t_len, b[1] - u[1] * t_len)
            run = math.dist(start, end)
            self.pieces.append((s, s + run, "line", (start, u)))
            s += run
            if r:
                self.pieces.append((s, s + r * abs(turn), "arc", (end, u, r, turn)))
                s += r * abs(turn)
                start = (b[0] + w[0] * t_len, b[1] + w[1] * t_len)
            else:
                start = end  # a corner drawn without a radius: the next run starts at it
        self.length = s

    def pose(self, s):
        """Point on the centre at s and the unit direction there."""
        for s0, s1, kind, d in self.pieces:
            last = (s0, s1) == self.pieces[-1][:2]
            if s > s1 + 1e-9 and not last:
                continue
            if kind == "line":
                (o, u) = d
                return (o[0] + u[0] * (s - s0), o[1] + u[1] * (s - s0)), u
            o, u, r, turn = d
            # before an arc that starts the path: cannot happen (a path starts with a run)
            if s < s0:
                raise ValueError(s)
            a = math.copysign((min(s, s1) - s0) / r, turn)
            side = math.copysign(1.0, turn)  # the centre of curvature is on the left of a left turn
            c = (o[0] - u[1] * r * side, o[1] + u[0] * r * side)
            ca, sa = math.cos(a), math.sin(a)
            v = (o[0] - c[0], o[1] - c[1])
            p = (c[0] + v[0] * ca - v[1] * sa, c[1] + v[0] * sa + v[1] * ca)
            h = (u[0] * ca - u[1] * sa, u[0] * sa + u[1] * ca)
            if s > s1:  # past an arc that ends the path: on along its end tangent
                return (p[0] + h[0] * (s - s1), p[1] + h[1] * (s - s1)), h
            return p, h
        raise ValueError(s)

    def xy(self, s, t):
        p, h = self.pose(s)
        return (p[0] + t * h[1], p[1] - t * h[0])

    def heading(self, s):
        """Degrees anticlockwise from east of the direction of travel at s."""
        _, h = self.pose(s)
        return math.degrees(math.atan2(h[1], h[0]))

    def st(self, x, y):
        """(s, t) of the nearest point of the centre (to the end runs carried on)."""
        best = (math.inf, 0.0, 0.0)
        for s0, s1, kind, d in self.pieces:
            if kind == "line":
                o, u = d
                f = (x - o[0]) * u[0] + (y - o[1]) * u[1]
                first, last = s0 == 0, s1 == self.length
                f = min(max(f, -math.inf if first else 0.0), math.inf if last else s1 - s0)
                q = (o[0] + u[0] * f, o[1] + u[1] * f)
                dist = math.hypot(x - q[0], y - q[1])
                if dist < best[0]:
                    best = (dist, s0 + f, (x - q[0]) * u[1] - (y - q[1]) * u[0])
            else:
                lo, hi = s0, s1
                for _ in range(60):  # the nearest point of an arc: golden-section on s
                    m1, m2 = lo + (hi - lo) * 0.382, lo + (hi - lo) * 0.618
                    d1 = math.dist(self.pose(m1)[0], (x, y))
                    d2 = math.dist(self.pose(m2)[0], (x, y))
                    lo, hi = (lo, m2) if d1 < d2 else (m1, hi)
                p, h = self.pose(lo)
                dist = math.dist(p, (x, y))
                if dist < best[0]:
                    best = (dist, lo, (x - p[0]) * h[1] - (y - p[1]) * h[0])
        return best[1], best[2]

    def run(self, sa, sb, t):
        """Path along offset t from sa to sb: its two ends, and one corner per arc of the centre
        it passes, where the tangents at the arc's ends meet, radius R + t on the outside of a
        turn (R - t inside), rounded down so the fit survives rounding."""
        if sb < sa:
            return self.run(sb, sa, t)[::-1]
        out = [[*_r6(self.xy(sa, t))]]
        for s0, s1, kind, d in self.pieces:
            if kind != "arc":
                continue
            a, b = max(sa, s0), min(sb, s1)
            if b - a < 0.3:
                continue  # a sliver of an arc: straight within millimetres
            _, h1 = self.pose(a)
            _, h2 = self.pose(b)
            q1, q2 = self.xy(a, t), self.xy(b, t)
            c = _meet(q1, h1, q2, h2)
            r = d[2] + t * math.copysign(1.0, d[3])
            if r <= 0:
                raise ValueError(f"offset {t} is past the centre of an arc of radius {d[2]}")
            out.append([*_r6(c), math.floor(r * (1 - 1e-4) * 1000) / 1000])
        out.append([*_r6(self.xy(sb, t))])
        return out


def _unit(a, b):
    d = math.dist(a, b)
    return ((b[0] - a[0]) / d, (b[1] - a[1]) / d), d


def _meet(p1, d1, p2, d2):
    den = d1[0] * d2[1] - d1[1] * d2[0]
    lam = ((p2[0] - p1[0]) * d2[1] - (p2[1] - p1[1]) * d2[0]) / den
    return (p1[0] + d1[0] * lam, p1[1] + d1[1] * lam)


def _r6(p):
    return [round(p[0], 6), round(p[1], 6)]


def resolve(items, frame=None):
    """A path of plain points, ["st", ...] and ["run", ...] items, as plain [x, y(, r)] points."""
    out = []
    for it in items:
        if isinstance(it[0], str):
            if frame is None:
                raise ValueError(f"{it} needs a frame")
            if it[0] == "st":
                pts = [[*_r6(frame.xy(it[1], it[2])), *it[3:]]]
            elif it[0] == "run":
                pts = frame.run(it[1], it[2], it[3])
            else:
                raise ValueError(f"unknown path item {it}")
        else:
            pts = [list(it)]
        for p in pts:
            if out and math.dist(out[-1][:2], p[:2]) < 1e-6:
                if len(p) > 2:  # the same point twice: keep the one with a corner
                    out[-1] = p
                continue
            out.append(p)
    return out


def fit(path, closed, shrink):
    """Shrink the radii at the indices `shrink` (curb returns) until every run keeps SLACK metres
    of straight between its two tangent points. Other corners are as drawn: a misfit is an error."""
    path = [list(p) for p in path]
    n = len(path)
    for _ in range(50):
        moved = False
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            used = [_used(path, k, closed) for k in (i, j)]
            run = math.dist(path[i][:2], path[j][:2])
            free = [k for k in (i, j) if k in shrink and _used(path, k, closed) > 0]
            if used[0] + used[1] <= run - SLACK or not free:
                continue
            fixed = sum(u for k, u in zip((i, j), used, strict=True) if k not in free)
            room = max(0.0, run - SLACK - fixed)
            scale = room / sum(_used(path, k, closed) for k in free)
            for k in free:
                path[k][2] = math.floor(path[k][2] * scale * 1000) / 1000
            moved = True
        if not moved:
            break
    geom.expand(path, closed)  # raises where a drawn corner does not fit
    return path


def _used(path, k, closed):
    n = len(path)
    if len(path[k]) < 3 or not path[k][2] or (not closed and k in (0, n - 1)):
        return 0.0
    return geom.tangent(path[k - 1], path[k], path[(k + 1) % n], path[k][2])


def digest(*paths):
    return {Path(p).name: hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in paths}


# ---------------------------------------------------------------- the union (shapely)


def _tagged(path, tag):
    """Dense points of a closed path, each with (tag, vertex index, its arc point count or 0)."""
    n, out = len(path), []
    for i, v in enumerate(path):
        r = v[2] if len(v) > 2 else 0
        arc = geom.fillet(path[i - 1], v, path[(i + 1) % n], r) if r else []
        out += [((q[0], q[1]), (tag, i, len(arc))) for q in arc] or [((v[0], v[1]), (tag, i, 0))]
    return out


def outline(paths, cut, returns):
    """The union of the closed `paths` less the `cut` ones, as rings of [x, y(, r)]: each stretch
    of a path's edge keeps its own points and corners, and where two edges meet (a point no path
    has) the corner gets a curb-return radius. Returns one [outer ring, *hole rings] per piece,
    the largest first, the outer ring anticlockwise and the holes clockwise."""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union

    tags, shapes = {}, []
    for name, path in paths + cut:
        pts = _tagged(path, name)
        for q, tag in pts:
            tags.setdefault((round(q[0], 6), round(q[1], 6)), (tag, path))
        shapes.append((name, Polygon([q for q, _ in pts]).buffer(0)))
    keep = {n for n, _ in paths}
    union = unary_union([s for n, s in shapes if n in keep])
    union = union.difference(unary_union([s for n, s in shapes if n not in keep]))
    out = []
    for piece in sorted(getattr(union, "geoms", [union]), key=lambda g: -g.area):
        rings = []
        for k, coords in enumerate([piece.exterior.coords, *(h.coords for h in piece.interiors)]):
            pts = list(coords)[:-1]
            if (geom.area(pts) > 0) != (k == 0):
                pts = pts[::-1]
            rings.append(_rebuild(pts, tags, returns))
        out.append(rings)
    return out


def _rebuild(pts, tags, returns):
    look = [tags.get((round(x, 6), round(y, 6))) for x, y in pts]

    def key(t):
        return None if t is None else t[0][:2]

    # start where one corner's points end, so no arc is split across the ring's start
    start = next(
        (i for i in range(len(pts)) if key(look[i]) != key(look[i - 1]) or look[i] is None), 0
    )
    pts, look = pts[start:] + pts[:start], look[start:] + look[:start]
    ring, shrink, i = [], set(), 0
    while i < len(pts):
        t = look[i]
        if t is None:  # two edges meet here: a curb return
            shrink.add(len(ring))
            ring.append([*_r6(pts[i]), returns(pts[i])])
            i += 1
            continue
        (name, k, count), path = t
        if count == 0:
            ring.append(list(path[k]))
            i += 1
            continue
        j = i
        while j < len(pts) and look[j] is not None and look[j][0][:2] == (name, k):
            j += 1
        if j - i == count:  # the whole arc: the corner as drawn
            ring.append(list(path[k]))
        else:  # an edge of another street cuts this arc: its points, as plain corners
            print(
                f"network: {name} corner {k} is cut by another street:"
                f" {j - i} of {count} points kept"
            )
            ring += [[*_r6(q)] for q in pts[i:j]]
        i = j
    clean = []
    for p in ring:  # a return within a centimetre of a drawn point is that point
        if clean and math.dist(clean[-1][:2], p[:2]) < 0.01:
            continue
        clean.append(p)
    shrink = {k for k, p in enumerate(clean) if any(p is ring[m] for m in shrink)}
    return fit(clean, True, shrink)


def return_radius(spec):
    def r(q):
        near = [(math.dist(a["xy"], q), a["r"]) for a in spec.get("at", [])]
        near = [x for x in near if x[0] <= REACH]
        return min(near)[1] if near else spec["default"]

    return r


def clear_of(area, claim):
    """The areas whose ground this one's footprint keeps clear of: all but those it claims and
    those that claim it, whose cut takes its ground out of theirs (supersede.mjs)."""
    import layout

    dirs = [d for d in layout.areas() if d.name not in (area, *claim)]
    return [d for d in dirs if (d / "footprint.json").exists()
            and area not in layout.load(d)["claim"]]


def footprint(area, spec, frames, claim):
    """The footprint: bands along frames and rings, kept spec["gap"] clear of every area in
    clear_of, simplified to 2 cm."""
    import layout
    from shapely.geometry import Polygon
    from shapely.ops import unary_union

    parts = []
    for b in spec.get("bands", []):
        f, (a, z) = frames[b["frame"]], b["s"]
        ss = sorted({*[a + k * 0.5 for k in range(int((z - a) / 0.5) + 1)], z})

        def side(runs, s):
            return next(t for s0, s1, t in runs if s0 - 1e-9 <= s <= s1 + 1e-9)

        right = [f.xy(s, side(b["right"], s)) for s in ss]
        left = [f.xy(s, side(b["left"], s)) for s in ss]
        parts.append(Polygon(right + left[::-1]).buffer(0))
    parts += [Polygon(geom.expand(resolve(r), True)).buffer(0) for r in spec.get("rings", [])]
    shape = unary_union(parts)
    gap = spec["gap"]
    for d in clear_of(area, claim):
        ring = layout.load(d)["footprint"]
        if ring:
            shape = shape.difference(Polygon(ring).buffer(gap, join_style=2))
    pieces = sorted(getattr(shape, "geoms", [shape]), key=lambda g: -g.area)
    keep = pieces[0].simplify(0.02)
    ring = [[round(x, 2), round(y, 2)] for x, y in list(keep.exterior.coords)[:-1]]
    return ring if geom.area(ring) > 0 else ring[::-1]


# ---------------------------------------------------------------- the plan


def paint_mark(m, frames):
    out = {k: v for k, v in m.items() if k not in ("frame", "heading")}
    f = frames[m["frame"]] if "frame" in m else None
    for key in ("path", "line", "ring"):
        if key in m:
            out[key] = resolve(m[key], f)
    if "at" in m:
        out["at"] = resolve([m["at"]], f)[0][:2]
    if "heading" in m:
        s = f.st(*out["at"])[0]
        out["angle"] = round((f.heading(s) + m["heading"]) % 360, 2)
    return out


def plan(net):
    frames = {k: Frame(v["centre"]) for k, v in net["frames"].items()}
    ribbons, ends = {}, set()
    for st in net["streets"]:
        f = frames.get(st.get("frame"))
        right, left = resolve(st["right"], f), resolve(st["left"], f)
        for edge in (right, left):  # an open path's end corner: the ribbon's end is square
            edge[0], edge[-1] = edge[0][:2], edge[-1][:2]
        ribbons.setdefault(st.get("group", "carriageway"), []).append(
            (st["name"], right + left[::-1])
        )
        for a, b in ((right[-1], left[-1]), (left[0], right[0])):
            ends |= {(tuple(_r6(a)), tuple(_r6(b))), (tuple(_r6(b)), tuple(_r6(a)))}
    for x in net.get("fills", []):
        ribbons.setdefault(x.get("group", "carriageway"), []).append(
            (x["name"], resolve(x["ring"]))
        )
        ends |= {tuple(tuple(_r6(p)) for p in e[::k]) for e in x.get("ends", []) for k in (1, -1)}
    up = net["prefix"].upper()
    ev = net["evidence"]
    unv = net["unverified"]
    surfaces, outers, holes = [], [], []
    for group, paths in ribbons.items():
        cut = [(x["name"], resolve(x["ring"])) for x in net.get("islands", [])
               if x.get("group", "carriageway") == group]
        pieces = outline(paths, cut, return_radius(net["returns"]))
        if group == "carriageway" and len(pieces) > 1:
            raise SystemExit("the streets do not make one carriageway")
        for k, (outer, *inner) in enumerate(pieces):
            name = f"{up}_{group}" + (f"_{k + 1}" if k else "")
            surfaces.append(dict(name=name, kind="asphalt", road=True, ring=outer, holes=inner,
                                 evidence=ev, unverified=unv))
            if group != "carriageway":
                surfaces[-1]["paint"] = False
            outers.append(outer)
            holes += inner
    for x in net.get("islands", []):
        if x.get("kind"):
            surfaces.append(dict(name=f"{up}_{x['name']}", kind=x["kind"], layer=5,
                                 ring=resolve(x["ring"]), evidence=x.get("evidence", ev),
                                 unverified=x.get("unverified", unv)))
    for w in net.get("walks", []):
        f = frames[w["frame"]]
        (a, b), (t0, t1) = w["s"], w["t"]
        extra = {k: v for k, v in w.items() if k not in ("name", "frame", "s", "t")}
        surfaces.append(dict(name=f"{up}_{w['name']}", kind=extra.pop("kind", "concrete"),
                             layer=2.9, road=True,
                             ring=fit(f.run(a, b, t0) + f.run(a, b, t1)[::-1], True, ()),
                             **extra))
    for x in net.get("areas", []):
        f = frames[x["frame"]] if "frame" in x else None
        extra = {k: v for k, v in x.items() if k not in ("name", "frame", "ring")}
        surfaces.append(dict(name=f"{up}_{x['name']}", ring=fit(resolve(x["ring"], f), True, ()),
                             **extra))
    curbs = _curbs(outers, holes, ends, net)
    markings = [paint_mark(m, frames) for m in net.get("paint", [])]
    for m in markings:
        if m.pop("patch", False):
            # a marking on a road with no painted sheet: a small patch of asphalt that has one
            surfaces.append(dict(name=f"{up}_{m['name']}", kind="asphalt", layer=3.1, road=True,
                                 patch=True, ring=_patch(m), holes=[],
                                 evidence=m.get("evidence", ev),
                                 unverified=m.get("unverified", unv)))
    out = dict(surfaces=surfaces, curbs=curbs, markings=markings)
    if "roadworks" in net:
        # the ground follows every street with a profile (grades.py)
        roads = [dict(ring=path, profile=st["profile"])
                 for st in [*net["streets"], *net.get("fills", [])] if "profile" in st
                 for name, path in ribbons[st.get("group", "carriageway")] if name == st["name"]]
        out["roadworks"] = dict(net["roadworks"], roads=roads)
    return frames, out


def _patch(m, margin=0.3):
    """The box round a crosswalk's bars, `margin` metres clear of them."""
    (ax, ay), (bx, by) = m["line"][0][:2], m["line"][1][:2]
    size = math.dist((ax, ay), (bx, by))
    ux, uy = (bx - ax) / size, (by - ay) / size
    out = m["width"] / 2 + margin
    return [_r6((x + s * ux * margin - t * uy * out, y + s * uy * margin + t * ux * out))
            for x, y, s, t in ((ax, ay, -1, -1), (bx, by, 1, -1), (bx, by, 1, 1), (ax, ay, -1, 1))]


def opened(path, closed, gaps):
    """The pieces of a curb's path with an opening of `width` metres round the place nearest each
    of `gaps` ([(x, y, width)]) that lies within REACH_DROP of it; None where no gap touches it."""
    line = [tuple(p[:2]) for p in geom.expand(path, closed)]
    if closed:
        line.append(line[0])
    at = [0.0]
    for a, b in itertools.pairwise(line):
        at.append(at[-1] + math.dist(a, b))
    size, holes = at[-1], []
    for x, y, width in gaps:
        best = (REACH_DROP, None)
        for k, ((ax, ay), (bx, by)) in enumerate(itertools.pairwise(line)):
            run = at[k + 1] - at[k]
            if run < 1e-9:
                continue
            t = max(0.0, min(1.0, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / run**2))
            best = min(best, (math.dist((x, y), (ax + t * (bx - ax), ay + t * (by - ay))),
                              at[k] + t * run))
        if best[1] is not None:
            holes.append((best[1] - width / 2, best[1] + width / 2))
    if not holes:
        return None
    holes.sort()
    if closed:  # start the path behind the first opening: it is an open path from there
        turn = holes[0][1]
        spans = [(b - turn, a - turn) for (_, b), (a, _) in
                 zip(holes, [*holes[1:], (holes[0][0] + size, 0)], strict=True)]
    else:
        turn = 0.0
        spans = list(zip([0.0, *[b for _, b in holes]], [*[a for a, _ in holes], size],
                         strict=True))

    def point(s):
        s = s % size if closed else min(max(s, 0.0), size)
        k = max(i for i in range(len(line) - 1) if at[i] <= s + 1e-9)
        t = (s - at[k]) / ((at[k + 1] - at[k]) or 1.0)
        return _r6([line[k][i] + t * (line[k + 1][i] - line[k][i]) for i in (0, 1)])

    pieces = []
    for a, b in spans:
        if b - a < 0.3:
            continue
        a, b = a + turn, b + turn
        marks = [s for lap in ((0, size) if closed else (0,)) for s in
                 [v + lap for v in at[: len(at) - (1 if closed else 0)]] if a + 0.01 < s < b - 0.01]
        pieces.append([point(s) for s in [a, *marks, b]])
    return pieces


def _curbs(outers, holes, ends, net):
    """A curb along every edge of the carriageway but the ends of a street at the area's edge
    (`ends`: an edge between the two end points of one ribbon), with the carriageway on its right
    (the build's curb side: ground.py), so round an island it runs anticlockwise."""
    up = net["prefix"].upper()
    ev, unv = net["evidence"], "curb assumed all round the carriageway (dropped curbs not drawn)"
    curbs = []
    for outer in outers:
        rev = outer[::-1]  # clockwise: the carriageway on the right
        n = len(rev)
        cuts = [i for i in range(n)
                if (tuple(_r6(rev[i])), tuple(_r6(rev[(i + 1) % n]))) in ends]
        if not cuts:
            curbs.append(dict(name=f"{up}_curb_{len(curbs)}", path=rev, closed=True, evidence=ev,
                              unverified=unv))
        for k, i in enumerate(cuts):
            j = cuts[(k + 1) % len(cuts)]
            idx = list(range(i + 1, (j if j > i else j + n) + 1))
            path = [list(rev[m % n]) for m in idx]
            if len(path) > 1:
                path[0], path[-1] = path[0][:2], path[-1][:2]
                curbs.append(dict(name=f"{up}_curb_{len(curbs)}", path=path, evidence=ev,
                                  unverified=unv))
    for k, h in enumerate(holes):
        curbs.append(dict(name=f"{up}_island_curb_{k}", path=h[::-1], closed=True, evidence=ev,
                          unverified=unv))
    gaps = [(*g["at"], g["width"]) for g in net.get("dropped", [])]
    if not gaps:
        return curbs
    out = []
    for c in curbs:
        pieces = opened(c["path"], c.get("closed", False), gaps)
        if pieces is None:
            out.append(c)
            continue
        said = "curb assumed all round the carriageway but where a ramp or a cut is seen"
        for k, path in enumerate(pieces):
            out.append(dict(name=f"{c['name']}_{k + 1}", path=path, evidence=ev, unverified=said))
    return out


def write(area):
    here = HERE / area
    net = json.loads((here / "network.json").read_text())
    frames, roads = plan(net)
    stamp = digest(here / "network.json", Path(__file__))
    prefix = net["prefix"]
    foot = dict(
        zone=f"{prefix}_footprint",
        made_by="blender/scripted/network.py",
        made_from=stamp,
        notes=net["footprint_notes"],
        footprint=footprint(area, net["outline"], frames, net["rules"].get("claim", [])),
        own_tiles=True,
        own_tiles_why=net["own_tiles_why"],
        supersede=net["rules"],
    )
    roads = dict(zone=f"{prefix}_roads", made_by="blender/scripted/network.py", made_from=stamp,
                 notes=net["notes"], **roads)
    (here / "footprint.json").write_text(json.dumps(foot, indent=1) + "\n")
    (here / f"{prefix}_roads.json").write_text(json.dumps(roads, indent=1) + "\n")
    print(f"{area}: {len(roads['surfaces'])} surfaces, {len(roads['curbs'])} curbs, "
          f"{len(roads['markings'])} markings, footprint {len(foot['footprint'])} points")


def main():
    for area in sys.argv[1:] or sorted(f.parent.name for f in HERE.glob("*/network.json")):
        write(area)


if __name__ == "__main__":
    main()
