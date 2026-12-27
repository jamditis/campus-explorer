"""Pure geometry of building interiors drawn from a floor plan: wall runs with door openings as
boxes, cut out of the parts another model already has (`keep_out`) and kept inside the shell
(`inside`); prisms for slabs, stairs, lift shafts and piers; room labels. No bpy.

Coordinates are model metres (x east, y north, z NAVD88), as everywhere in blender/scripted.
"""

import math

import geom

DOOR_HEAD = 2.1  # metres above the floor: a door's head when the plan gives none (UNVERIFIED)
WALL = 0.15  # partition thickness when the plan gives none
LEAF = 0.05  # a door's leaf (UNVERIFIED)
PAIR = 1.3  # an open door wider than this has two leaves
# a wall end that stops this short (clear gap, metres) of a wall, the shell, a pier or a keep-out
# it points at is carried on to meet it: narrower than any door, so the gap is a drawing error
MEET = 0.8
CEILING_DROP = 0.01  # a floor's ceiling hangs this far under its `ceiling`, clear of the slab above
CEILING_IN = 0.12  # and goes this far into the outer walls, so that no crack is left along them


def _cuts(p, q, ring):
    """Fractions along p->q where the segment crosses the edges of `ring`."""
    out = []
    dx, dy = q[0] - p[0], q[1] - p[1]
    for a, b in zip(ring, ring[1:] + ring[:1], strict=True):
        ex, ey = b[0] - a[0], b[1] - a[1]
        den = dx * ey - dy * ex
        if abs(den) < 1e-12:
            continue
        t = ((a[0] - p[0]) * ey - (a[1] - p[1]) * ex) / den
        u = ((a[0] - p[0]) * dy - (a[1] - p[1]) * dx) / den
        if 0 < t < 1 and 0 <= u <= 1:
            out.append(t)
    return out


def clip(seg, keep_out=(), inside=None):
    """The parts of segment `seg` ((x, y), (x, y)) that lie inside `inside` (when given) and
    outside every ring of `keep_out`, in order along the segment."""
    p, q = seg
    rings = list(keep_out) + ([inside] if inside else [])
    ts = sorted({0.0, 1.0, *[t for r in rings for t in _cuts(p, q, r)]})
    out = []
    for t0, t1 in zip(ts, ts[1:], strict=False):
        if t1 - t0 < 1e-9:
            continue
        tm = (t0 + t1) / 2
        mx, my = p[0] + (q[0] - p[0]) * tm, p[1] + (q[1] - p[1]) * tm
        if inside and not geom.inside(inside, mx, my):
            continue
        if any(geom.inside(r, mx, my) for r in keep_out):
            continue
        a = (p[0] + (q[0] - p[0]) * t0, p[1] + (q[1] - p[1]) * t0)
        b = (p[0] + (q[0] - p[0]) * t1, p[1] + (q[1] - p[1]) * t1)
        if out and math.dist(out[-1][1], a) < 1e-9:
            out[-1] = (out[-1][0], b)  # touching pieces are one piece
        else:
            out.append((a, b))
    return out


def _along(path, pt):
    """Distance along the polyline `path` of the point on it nearest to `pt`."""
    best, at, run = None, 0.0, 0.0
    for a, b in zip(path, path[1:], strict=False):
        ux, uy, d = b[0] - a[0], b[1] - a[1], math.dist(a, b)
        t = max(0.0, min(1.0, ((pt[0] - a[0]) * ux + (pt[1] - a[1]) * uy) / (d * d or 1.0)))
        e = math.dist(pt, (a[0] + ux * t, a[1] + uy * t))
        if best is None or e < best:
            best, at = e, run + t * d
        run += d
    return at


def _point(path, s):
    """The point at distance `s` along the polyline `path`."""
    for a, b in zip(path, path[1:], strict=False):
        d = math.dist(a, b)
        if s <= d or b is path[-1]:
            t = s / d if d else 0.0
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        s -= d
    return tuple(path[-1][:2])


def run_pieces(run, z0, z1, keep_out=(), inside=None):
    """A wall run as straight pieces {p, q, t, z0, z1}.

    `run`: {"path": [[x, y], ...], "thickness" (default WALL), "openings": [{"at": [x, y],
    "to": [x, y], "head": metres above z0 (default DOOR_HEAD; null for an opening to the
    ceiling), "sill": metres above z0 (default 0: a door), "shut": true for a door that stays
    closed (a leaf LEAF metres thick fills it up to its head, as a piece with `door` and the
    wall's thickness `wall`), "leaf": "left" or "right" for one that stands open (`leaves`),
    "s0"/"s1": its ends as distances along
    the path, which win over `at` and `to` (a closed path's start and end are the same point)}]}.
    Each piece of the path is carried on by half the thickness past an inner corner, so the corners
    close. An opening leaves a lintel
    from its head to z1 and, with a sill (a window), a wall from z0 to the sill. Pieces are then
    cut to lie inside `inside` and outside every `keep_out` ring.
    """
    path = [tuple(v[:2]) for v in run["path"]]
    t = run.get("thickness", WALL)
    spans = []  # (s0, s1, z0, z1) along the path
    total = sum(math.dist(a, b) for a, b in zip(path, path[1:], strict=False))
    gaps = sorted(
        (
            sorted((o.get("s0", _along(path, o["at"])), o.get("s1", _along(path, o["to"])))),
            o.get("head", DOOR_HEAD),
            o.get("sill", 0.0),
            bool(o.get("shut")),
        )
        for o in run.get("openings", [])
    )
    s = 0.0
    shut = []  # (s0, s1, z0, z1) of the closed door leaves
    for (g0, g1), head, sill, closed in gaps:
        if g0 > s:
            spans.append((s, g0, z0, z1))
        if head is not None and z0 + head < z1:
            spans.append((g0, g1, z0 + head, z1))
        if sill > 0:
            spans.append((g0, g1, z0, min(z0 + sill, z1)))
        elif closed:  # a shut door: a leaf in the opening, up to its head
            shut.append((g0, g1, z0, z1 if head is None else min(z0 + head, z1)))
        s = max(s, g1)
    if s < total:
        spans.append((s, total, z0, z1))
    spans = [(*sp, False) for sp in spans] + [(*sp, True) for sp in shut]
    corners = []  # distances along the path of the inner corners
    run_len = 0.0
    for a, b in zip(path[:-1], path[1:-1], strict=False):
        run_len += math.dist(a, b)
        corners.append(run_len)
    out = []
    for s0, s1, za, zb, leaf in spans:
        # split the span at the corners, so every piece is straight
        cuts = [s0] + [c for c in corners if s0 < c < s1] + [s1]
        for c0, c1 in zip(cuts, cuts[1:], strict=False):
            p, q = _point(path, c0), _point(path, c1)
            d = math.dist(p, q)
            if d < 1e-6:
                continue
            ux, uy = (q[0] - p[0]) / d, (q[1] - p[1]) / d
            if any(abs(c0 - c) < 1e-9 for c in corners):
                p = (p[0] - ux * t / 2, p[1] - uy * t / 2)
            if any(abs(c1 - c) < 1e-9 for c in corners):
                q = (q[0] + ux * t / 2, q[1] + uy * t / 2)
            for a, b in clip((p, q), keep_out, inside):
                if leaf:
                    out.append(dict(p=a, q=b, t=LEAF, z0=za, z1=zb, door=True, wall=t))
                else:
                    out.append(dict(p=a, q=b, t=t, z0=za, z1=zb))
    return out


def standing(f, piece, reach=0.4):
    """The parts of a wall piece that stand on the floor of `f`, for the base along them: none of a
    piece over a door, and beside a stairwell (a `stair` block that comes up from the floor below,
    within `reach` of the wall) only the half of the wall on its other side."""
    if piece["z0"] > f["floor"] + 0.01:
        return []
    wells = [b["ring"] for b in f["blocks"] if b["kind"] == "stair" and b["z0"] < f["floor"] - 1]
    p, q, t = piece["p"], piece["q"], piece["t"]
    d = math.dist(p, q)
    n = (-(q[1] - p[1]) / d, (q[0] - p[0]) / d)

    def at(s, off):
        return tuple(p[k] + (q[k] - p[k]) * s + n[k] * off for k in (0, 1))

    cuts = [_cuts(at(0, o), at(1, o), w) for o in (reach, -reach) for w in wells]
    ts = sorted({0.0, 1.0, *[s for c in cuts for s in c]})
    out = []
    for s0, s1 in zip(ts, ts[1:], strict=False):
        if (s1 - s0) * d < 1e-6:
            continue
        free = [
            side
            for side in (1, -1)
            if not any(geom.inside(w, *at((s0 + s1) / 2, side * reach)) for w in wells)
        ]
        off = free[0] * t / 4 if len(free) == 1 else 0.0
        if free:
            out.append(dict(piece, p=at(s0, off), q=at(s1, off), t=t * len(free) / 2))
    return out


def pier_base(ring, proud):
    """The ring of the dark base round a pier: its outline, `proud` metres further out."""
    return geom.offset(ring, proud if geom.area(ring) < 0 else -proud, closed=True)


def leaves(run, z0, keep_out=(), inside=None):
    """The leaves of a run's doors that stand open: an opening with `leaf` "left" or "right" (of
    the path) has one, hung on its first jamb and swung back square to the wall on that side; one
    wider than PAIR has two, a leaf on each jamb. Pieces as in `run_pieces`, with `door`."""
    path = [tuple(v[:2]) for v in run["path"]]
    t, out = run.get("thickness", WALL), []
    for o in run.get("openings", []):
        if o.get("leaf") not in ("left", "right"):
            continue
        g0, g1 = sorted((_along(path, o["at"]), _along(path, o["to"])))
        p, q = _point(path, g0), _point(path, g1)
        d = math.dist(p, q)
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        if (inside and not _within(mid, inside)) or any(_within(mid, k) for k in keep_out):
            continue
        ux, uy = (q[0] - p[0]) / d, (q[1] - p[1]) / d
        side = 1 if o["leaf"] == "left" else -1
        nx, ny = -uy * side, ux * side
        z1 = z0 + (o.get("head") or DOOR_HEAD)
        pair = d > PAIR
        wide = (d / 2 if pair else d) - 0.04
        for (jx, jy), way in ((p, 1), (q, -1)) if pair else ((p, 1),):
            jx, jy = jx + ux * way * (LEAF / 2 + 0.02), jy + uy * way * (LEAF / 2 + 0.02)
            a = (jx + nx * t / 2, jy + ny * t / 2)
            b = (a[0] + nx * wide, a[1] + ny * wide)
            out.append(dict(p=a, q=b, t=LEAF, z0=z0, z1=z1, door=True, wall=t))
    return out


def door_frames(run, z0, keep_out=(), inside=None):
    """The openings of a run's open doors as pieces {p, q, z0, z1, wall}, for a frame round each."""
    path = [tuple(v[:2]) for v in run["path"]]
    out = []
    for o in run.get("openings", []):
        if not o.get("leaf"):
            continue
        g0, g1 = sorted((_along(path, o["at"]), _along(path, o["to"])))
        z1 = z0 + (o.get("head") or DOOR_HEAD)
        for a, b in clip((_point(path, g0), _point(path, g1)), keep_out, inside):
            out.append(dict(p=a, q=b, z0=z0, z1=z1, wall=run.get("thickness", WALL)))
    return out


BAR, BASE, HEAD = 0.06, 0.12, 0.1  # a glass wall's posts and transoms; its foot and head rails
STILE, KICK = 0.07, 0.2  # a glass door's stiles and top rail; its bottom rail


def _stretch(piece, s0, s1, z0, z1, t):
    """The part of a piece between two distances along it and two heights, `t` thick."""
    (px, py), (qx, qy) = piece["p"], piece["q"]
    d = math.dist((px, py), (qx, qy))
    ux, uy = (qx - px) / d, (qy - py) / d
    p, q = ((px + ux * s, py + uy * s) for s in (s0, s1))
    return dict(p=p, q=q, t=t, z0=z0, z1=z1)


def glass_wall(run, pieces, z0):
    """A glazed run's pieces with its frame: (panes, bars, wall). `bars` on the run is the widest
    gap between two posts; there are posts at the ends and beside the doors, a rail at the foot, one
    at the head and one at the doors' height. With `top` (metres over the floor `z0`) the glass ends
    there and wall stands on it. A run without either is glass from floor to ceiling."""
    gap, top = run.get("bars"), run.get("top")
    limit = z0 + top if top else math.inf
    head = z0 + min(
        (o.get("head") or DOOR_HEAD for o in run.get("openings", [])), default=DOOR_HEAD
    )
    panes, bars, wall = [], [], []
    for pc in pieces:
        if pc["z1"] > limit:
            over = max(pc["z0"], limit)
            wall.append(dict(pc, t=run.get("over", WALL), z0=over))
            if pc["z0"] >= limit:
                continue
            pc = dict(pc, z1=limit)
        panes.append(pc)
        if not gap:
            continue
        d, foot = math.dist(pc["p"], pc["q"]), pc["z0"] <= z0 + 0.01
        n, t = max(1, math.ceil((d - BAR) / gap - 1e-9)), pc["t"] + 0.05
        for i in range(n + 1):
            s = i * (d - BAR) / n
            bars.append(_stretch(pc, s, s + BAR, pc["z0"], pc["z1"], t))
        bars.append(_stretch(pc, 0, d, pc["z1"] - HEAD, pc["z1"], t))
        bars.append(_stretch(pc, 0, d, pc["z0"], pc["z0"] + (BASE if foot else BAR), t))
        if foot and head < pc["z1"] - HEAD - BAR:
            bars.append(_stretch(pc, 0, d, head, head + BAR, t))
    return panes, bars, wall


def glass_leaf(leaf):
    """An open door's leaf as (panes, frame, handles): glass in a painted frame."""
    d, z0, z1, t = math.dist(leaf["p"], leaf["q"]), leaf["z0"] + 0.01, leaf["z1"], leaf["t"]
    pane = _stretch(leaf, STILE, d - STILE, z0 + KICK, z1 - STILE, 0.012)
    frame = [
        _stretch(leaf, 0, STILE, z0, z1, t),
        _stretch(leaf, d - STILE, d, z0, z1, t),
        _stretch(leaf, STILE, d - STILE, z0, z0 + KICK, t),
        _stretch(leaf, STILE, d - STILE, z1 - STILE, z1, t),
    ]
    return [pane], frame, [_stretch(leaf, d - 0.055, d - 0.03, z0 + 0.8, z0 + 1.2, t + 0.09)]


def knob(leaf):
    """The knobs on both faces of an open door's leaf, as one piece through it."""
    d, z = math.dist(leaf["p"], leaf["q"]), leaf["z0"] + 0.95
    return _stretch(leaf, d - 0.09, d - 0.04, z, z + 0.05, leaf["t"] + 0.12)


def _within(p, ring):
    return geom.inside([tuple(v[:2]) for v in ring], *p)


def _ray(o, d, a, b):
    """Distance along the ray from `o` in unit direction `d` to segment a-b, or None."""
    ex, ey = b[0] - a[0], b[1] - a[1]
    den = d[0] * ey - d[1] * ex
    if abs(den) < 1e-12:
        return None
    t = ((a[0] - o[0]) * ey - (a[1] - o[1]) * ex) / den
    u = ((a[0] - o[0]) * d[1] - (a[1] - o[1]) * d[0]) / den
    return t if t > 1e-9 and -1e-9 <= u <= 1 + 1e-9 else None


def _edges(ring):
    ring = [tuple(p[:2]) for p in ring]
    return list(zip(ring, ring[1:] + ring[:1], strict=True))


def shell(f):
    """The line the walls of a floor end at: the outer wall's own inner face and its glass (`shell`)
    where the plan gives one, else its inner line `inside`."""
    return f.get("shell") or f.get("inside")


def met_runs(f, reach=MEET):
    """The floor's wall runs, each open end that stops short of what it points at carried on to it.

    An end of an open run (not a closed path, not inside a keep-out) is moved along its last
    segment to the first thing the ray meets: another run's centre line (only its pieces that
    stand on the floor, so a door opening is passed by), the outer wall (`shell`), the
    edge of a pier, a block or a keep-out. It moves only when the clear gap (to the other wall's
    face) is under `reach`; a wider gap is a passage and stays."""
    keep = [k["ring"] for k in f.get("keep_out", [])]
    inside = shell(f)
    z = f["floor"]
    standing = [
        [
            (pc["p"], pc["q"], pc["t"] / 2)
            for pc in run_pieces(run, z, f["ceiling"], keep, inside)
            if pc["z0"] <= z + 1e-6
        ]
        for run in f["walls"]
    ]
    rings = keep + [s["ring"] for s in f.get("solids", []) + f.get("blocks", [])]
    if inside:
        rings.append(inside)
    out = []
    for k, run in enumerate(f["walls"]):
        drawn = [list(v[:2]) for v in run["path"]]
        path = [list(v) for v in drawn]
        if len(path) < 2 or math.dist(path[0], path[-1]) < 1e-6:  # closed: no ends
            out.append(run)
            continue
        for end, prev in ((len(path) - 1, len(path) - 2), (0, 1)):
            o, back = tuple(path[end]), path[prev]
            if any(geom.inside(r, *o) for r in keep) or (inside and not geom.inside(inside, *o)):
                continue
            n = math.dist(o, back)
            d = ((o[0] - back[0]) / n, (o[1] - back[1]) / n)
            hits = [
                (t, t - h)
                for j, pcs in enumerate(standing)
                if j != k
                for p, q, h in pcs
                if (t := _ray(o, d, p, q)) is not None
            ]
            hits += [
                (t, t) for r in rings for a, b in _edges(r) if (t := _ray(o, d, a, b)) is not None
            ]
            if not hits:
                continue
            t, gap = min(hits)
            if 1e-3 < gap < reach:
                path[end] = [round(o[0] + d[0] * t, 3), round(o[1] + d[1] * t, 3)]
        out.append(run if path == drawn else dict(run, path=path))
    return out


def region(include, exclude=(), within=None):
    """The area inside `include`, outside every `exclude` ring and (when given) inside at least one
    `within` ring, as anticlockwise trapezoids that tile it exactly: the plane is cut into strips
    at every vertex and every crossing of two edges, and in a strip the area between two edges is
    kept or not as a whole. Adjacent strips between the same two edges are one piece."""
    rings = [[tuple(p[:2]) for p in r] for r in [include, *exclude, *(within or [])]]
    edges = [(a, b) for r in rings for a, b in _edges(r) if abs(a[0] - b[0]) > 1e-9]
    xs = {p[0] for r in rings for p in r}
    for i, (a, b) in enumerate(edges):
        for c, e in edges[i + 1 :]:
            n = math.dist(a, b)
            t = _ray(a, ((b[0] - a[0]) / n, (b[1] - a[1]) / n), c, e)
            if t is not None and t < n:
                xs.add(a[0] + (b[0] - a[0]) * t / n)
    xs = sorted(xs)

    def keep(x, y):
        return (
            geom.inside(include, x, y)
            and not any(geom.inside(r, x, y) for r in exclude)
            and (within is None or any(geom.inside(r, x, y) for r in within))
        )

    def y_at(e, x):
        (ax, ay), (bx, by) = e
        return ay + (by - ay) * (x - ax) / (bx - ax)

    out, open_ = [], {}  # open_: (lower edge, upper edge) -> its piece, still growing east
    for xa, xb in zip(xs, xs[1:], strict=False):
        if xb - xa < 1e-7:
            continue
        xm = (xa + xb) / 2
        span = sorted(
            (
                e
                for e in edges
                if min(e[0][0], e[1][0]) <= xa + 1e-9 and max(e[0][0], e[1][0]) >= xb - 1e-9
            ),
            key=lambda e: y_at(e, xm),
        )
        now = {}
        for lo, hi in zip(span, span[1:], strict=False):
            if y_at(hi, xm) - y_at(lo, xm) < 1e-9 or not keep(
                xm, (y_at(lo, xm) + y_at(hi, xm)) / 2
            ):
                continue
            piece = open_.get((lo, hi))
            if piece is None:
                piece = [(xa, y_at(lo, xa)), None, None, (xa, y_at(hi, xa))]
                out.append(piece)
            piece[1], piece[2] = (xb, y_at(lo, xb)), (xb, y_at(hi, xb))
            now[(lo, hi)] = piece
        open_ = now
    rings_out = []
    for piece in out:
        ring = [p for i, p in enumerate(piece) if math.dist(p, piece[i - 1]) > 1e-9]
        if len(ring) >= 3 and geom.area(ring) > 1e-6:
            rings_out.append([(round(x, 3), round(y, 3)) for x, y in ring])
    return rings_out


def ceilings(floors):
    """Each floor's ceiling as (floor, z, rings): under the next floor up's slabs (an open void goes
    on to the ceiling of the floor above it), and wherever no floor stands above (a top floor, a
    lower wing); never in a keep-out, whose model has its own, except under a slab marked
    `ceiling_below`. Floors are of one building when
    their outlines share area."""
    out = []
    for f in floors:
        keep = [k["ring"] for k in f.get("keep_out", [])]
        shell, walls = f["outline"], None
        if f.get("inside"):
            wide = CEILING_IN if geom.area(f["inside"]) < 0 else -CEILING_IN
            shell, walls = geom.offset(f["inside"], wide, closed=True), [f["outline"]]
        above = [
            g
            for g in floors
            if g["floor"] > f["floor"] + 0.5 and overlaps(g["outline"], [f["outline"]])
        ]
        rings = region(shell, keep + [g.get("inside") or g["outline"] for g in above], walls)
        if above:
            nxt = min(g["floor"] for g in above)
            slabs = [s for g in above if g["floor"] == nxt for s in g["slabs"]]
            rings += region(shell, keep, [s["ring"] for s in slabs])
            # a slab the plan lays over a void of the adopted model (`ceiling_below`): that model
            # has no ceiling under it, so this floor's ceiling goes on under it in the keep-outs too
            over = [s["ring"] for s in slabs if s.get("ceiling_below")]
            if over:
                rings += [r for k in keep for r in region(k, [], over)]
        out.append((f, round(f["ceiling"] - CEILING_DROP, 3), rings))
    return out


def box(piece):
    """Eight corners of a wall piece: bottom four anticlockwise, then the top four."""
    (px, py), (qx, qy), h = piece["p"], piece["q"], piece["t"] / 2
    d = math.dist((px, py), (qx, qy))
    nx, ny = -(qy - py) / d * h, (qx - px) / d * h
    foot = [(px - nx, py - ny), (qx - nx, qy - ny), (qx + nx, qy + ny), (px + nx, py + ny)]
    return [(x, y, piece["z0"]) for x, y in foot] + [(x, y, piece["z1"]) for x, y in foot]


def prism(ring, z0, z1):
    """Vertices and outward faces of a closed vertical extrusion of `ring` from z0 to z1."""
    ring = [tuple(p[:2]) for p in ring]
    if geom.area(ring) < 0:
        ring = ring[::-1]
    n = len(ring)
    verts = [(x, y, z0) for x, y in ring] + [(x, y, z1) for x, y in ring]
    faces = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    faces.append(list(range(n, 2 * n)))
    faces.append(list(range(n - 1, -1, -1)))
    return verts, faces


def copies(item):
    """The boxes of an interior item as (ring, z0, z1): its `boxes` (furniture, fitout.py), one, or
    `repeat` {"count", "step": [dx,
    dy, dz], "keep_base"} copies, each `step` on from the one before (a row of mullions, screens
    or stair treads). With `keep_base` only the top climbs by dz and every copy keeps the bottom
    z0 (a stair's solid body)."""
    if item.get("boxes"):
        return item["boxes"]
    rep = item.get("repeat") or {"count": 1, "step": [0.0, 0.0, 0.0]}
    dx, dy, dz = (list(rep["step"]) + [0.0, 0.0, 0.0])[:3]
    out = []
    for k in range(rep["count"]):
        ring = [(x + k * dx, y + k * dy) for x, y in (p[:2] for p in item["ring"])]
        z1 = item["z1"] + k * dz
        out.append((ring, item["z0"] if rep.get("keep_base") else item["z0"] + k * dz, z1))
    return out


# the outward faces of a box from its eight corners, the lower four first, anticlockwise from above
SIX = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def box_mesh(corners):
    """Vertices and outward faces of a box from `box()`."""
    return prism([c[:2] for c in corners[:4]], corners[0][2], corners[4][2])


def overlaps(ring, rings, step=0.25):
    """Does `ring` share area with any of `rings`? Sampled on a `step` grid inside `ring`, plus
    the vertices of the others: enough for plan checks, not for geometry."""
    x0, y0, x1, y1 = geom.bounds(ring)
    nx, ny = int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1
    for i in range(nx):
        for j in range(ny):
            x, y = x0 + (i + 0.5) * step, y0 + (j + 0.5) * step
            if geom.inside(ring, x, y) and any(geom.inside(r, x, y) for r in rings):
                return True
    return any(geom.inside(ring, *p[:2]) for r in rings for p in r)


def labels(floors):
    """Room numbers as plain label data: name, model x, y, label height z, floor, guess note."""
    out = []
    for f in floors:
        for r in f["rooms"]:
            out.append(
                dict(
                    name=r["number"],
                    x=round(r["at"][0], 2),
                    y=round(r["at"][1], 2),
                    z=round(f["floor"] + 1.6, 2),
                    floor=f["level"],
                    unverified=f["unverified"],
                )
            )
    return out
