"""An aluminium stand measured row by row: planks and risers, aisles with hoops to hold on to,
places for wheelchairs, the open frame under it, its guards, and a cabin with a railed roof.

`stand.py` guesses a stand from its outline. This one takes what a scan of the seats gives: the
place and level of the first seat, the rise and the tread. Heights are NAVD88 metres; `u` runs along
the front edge, `v` back from it. `parts` is pure and tested (tests/py/test_seating.py); `build`
writes the meshes in Blender.

A plan's entry (`"style": "planks"`):
    rows, rise, tread     the seats
    first                 [v, level] of the first seat: its middle, its top
    floor                 level of the walk in front, where the first row has its feet
    aisles, aisle_width   the middles of the aisles along the front; 1.2 m wide unless given
    bays                  [[u0, u1], ...]: no seats in the first two rows (wheelchairs)
    rail                  level of the rail along the back
    back, ends            "mesh", "rails" (two more rails and nothing between them), "cloth" (a
                          black windscreen down to the ground) or "wall" (a wall of a building
                          stands there: no guard); ends = [left, right]
    closed                true: walls close the stand all round, so no frame shows and none is drawn
    seat                  colour of the seats where they are not bare aluminium
    backs                 height of the seats' backs, where they have some
    top_plank             [v0, v1, level] of a plank behind the last row
    banner                {"height", "spacing"}: red cloth with white marks on the back rail
    cabin                 {"u", "v", "floor", "roof", "rail", "landings", "landing_v"}
"""

import math

try:
    import details
    import kit
    import stand
except ImportError:  # outside Blender: the tests use the pure part
    details = kit = stand = None

KNEE = 0.43  # a seat over the plank for the feet
SEAT, FOOT = 0.24, 0.045  # width of a seat plank; thickness of every plank
GUARD = 1.07  # a guard over the plank beside it (IBC 1015)
HOOP = 0.86  # an aisle rail over the steps
COVERS = ("mesh", "cloth", "rails", "wall")
NUMBERS = ("rows", "rise", "tread", "floor", "rail")


def check(spec, length, depth):
    """Refuse a stand that could not stand or could not be used."""
    name = spec.get("name")

    def no(words):
        raise ValueError(f"stand {name!r}: {words}")

    for key in NUMBERS:
        v = spec.get(key)
        if isinstance(v, bool) or not isinstance(v, int | float) or not math.isfinite(v):
            no(f"{key} must be a number, not {v!r}")
    v0, z0 = spec["first"]
    if not 0.3 <= z0 - spec["floor"] <= 0.55:
        no(f"the first seat is {z0 - spec['floor']:.2f} m over the walk")
    last = v0 + (spec["rows"] - 1) * spec["tread"]
    if last + SEAT / 2 > depth + 1e-6:
        no(f"the last seat is at {last:.2f} m, past the depth {depth:.2f} m")
    half = spec.get("aisle_width", 1.2) / 2
    if any(not half <= u <= length - half for u in spec.get("aisles", ())):
        no("an aisle runs off the end")
    if spec.get("back") != "wall" and spec["rail"] < _foot(spec, spec["rows"] - 1) + GUARD:
        no("the rail at the back is too low")
    for key, got in (("back", spec.get("back", "mesh")), *(("ends", e) for e in _ends(spec))):
        if got not in COVERS:
            no(f"{key} must be one of {COVERS}, not {got!r}")


def _ends(spec):
    return spec.get("ends", ("mesh", "mesh"))


def _seat(spec, i):
    """(v, level) of the seat of row `i`."""
    return spec["first"][0] + i * spec["tread"], spec["first"][1] + i * spec["rise"]


def _foot(spec, i):
    """Level of the plank under the feet of row `i`; the first row's is the walk."""
    return spec["floor"] if i == 0 else _seat(spec, i)[1] - KNEE


def _front(spec, i):
    """Where the plank for the feet of row `i` begins: behind the seat before it."""
    return _seat(spec, i - 1)[0] + 0.03


def step_under(spec, v):
    """Level of the step a person stands on at `v` in an aisle."""
    i = 0
    while i + 1 < spec["rows"] and v >= _front(spec, i + 1) - 1e-9:
        i += 1
    return _foot(spec, i)


def free(length, holes):
    """The runs of 0 … length that the `holes` [(u0, u1), ...] leave."""
    out, u = [], 0.0
    for a, b in sorted(holes):
        if a > u + 0.05:
            out.append((u, a))
        u = max(u, b)
    if length > u + 0.05:
        out.append((u, length))
    return out


def _taken(spec, v0, v1):
    """The runs along the front that the cabin and its landings take between `v0` and `v1`."""
    c = spec.get("cabin")
    if not c:
        return []
    out = [c["u"]] if v0 < c["v"][1] and v1 > c["v"][0] else []
    lv = c.get("landing_v", c["v"])
    if v0 < lv[1] and v1 > lv[0]:
        out += c.get("landings", [])
    return [tuple(q) for q in out]


def _planks(spec, length):
    half = spec.get("aisle_width", 1.2) / 2
    aisles = [(u - half, u + half) for u in spec.get("aisles", ())]
    bays = [tuple(b) for b in spec.get("bays", ())]
    for i in range(spec["rows"]):
        v, z = _seat(spec, i)
        a, b = v - SEAT / 2, v + SEAT / 2
        for run in free(length, aisles + (bays if i < 2 else []) + _taken(spec, a, b)):
            yield dict(part="seat", row=i, box=(run, (a, b), (z - FOOT, z)))
            if "backs" in spec:
                box = (run, (b - 0.02, b + 0.02), (z, z + spec["backs"]))
                yield dict(part="back", row=i, box=box)
        if i == 0:
            continue
        a, top, low = _front(spec, i), _foot(spec, i), _foot(spec, i - 1)
        holes = _taken(spec, a - 0.02, v - 0.1)
        for run in free(length, (bays if i == 1 else []) + holes):
            yield dict(part="foot", row=i, box=(run, (a, v - 0.1), (top - FOOT, top)))
            yield dict(part="riser", row=i, box=(run, (a - 0.02, a), (low - FOOT, top)))
        front = spec["cabin"]["v"][0] if holes else a
        if front > a + 0.05:  # the row that runs under the cabin's wall goes on to it
            run = tuple(spec["cabin"]["u"])
            yield dict(part="foot", row=i, box=(run, (a, front), (top - FOOT, top)))
            yield dict(part="riser", row=i, box=(run, (a - 0.02, a), (low - FOOT, top)))
        if i == 2:  # a wheelchair stands on the walk: the riser behind it is two steps high
            for run in bays:
                yield dict(
                    part="riser", row=i, box=(run, (a - 0.021, a - 0.001), (low - 0.25, top))
                )
    if "top_plank" in spec:
        v0, v1, z = spec["top_plank"]
        for run in free(length, _taken(spec, v0, v1)):
            yield dict(part="foot", row=spec["rows"], box=(run, (v0, v1), (z - FOOT, z)))


def _hoops(spec):
    """Aisle rails: a hoop over two rows, then room to change sides, up to the last row."""
    for u in spec.get("aisles", ()):
        for i in range(1, spec["rows"] - 1, 3):
            a = _front(spec, i) + 0.12
            b = a + 1.5 * spec["tread"]
            if _taken(spec, a, b) and any(q0 < u < q1 for q0, q1 in _taken(spec, a, b)):
                continue
            wa, wb = step_under(spec, a), step_under(spec, b)
            top = [wa + HOOP + (v - a) * spec["rise"] / spec["tread"] for v in (a, b)]
            line = [(u, a, wa), (u, a, top[0]), (u, b, top[1]), (u, b, wb)]
            yield dict(part="hoop", pipe=line)  # its corners are rounded in `build`


def _guards(spec, length, depth, ground):
    last, slope = spec["rows"] - 1, spec["rise"] / spec["tread"]

    def over(v):  # a line that is a guard's height over every step below it
        return _foot(spec, 1) + (v - _front(spec, 1)) * slope + GUARD + 0.02

    vb = depth - 0.03
    for side, u in (("left", -0.04), ("right", length + 0.04)):
        a = _front(spec, 1)
        kind = _ends(spec)[side == "right"]
        if kind == "wall":
            continue
        ends = [(u, a, over(a)), (u, vb, max(over(vb), spec["rail"] - 0.01))]
        yield dict(part="guard", side=side, top=True, beam=ends)
        n = max(2, round((vb - a) / 1.8))
        for k in range(n + 1):
            v = a + (vb - a) * k / n
            w = ends[0][2] + (ends[1][2] - ends[0][2]) * k / n
            yield dict(
                part="guard", side=side, beam=[(u, v, step_under(spec, v) - 0.2), (u, v, w + 0.02)]
            )
        low = [(a, step_under(spec, a) - 0.15), (vb, _foot(spec, last) - 0.05)]
        if kind == "cloth":
            low = [(a, ground(u, a) + 0.05), (vb, ground(u, vb) + 0.05)]
        if kind == "rails":
            for f in (1 / 3, 2 / 3):
                line = [
                    (u, v, hi - f * (hi - w)) for (_, v, hi), (_, w) in zip(ends, low, strict=True)
                ]
                yield dict(part="guard", side=side, beam=line)
            continue
        yield dict(part=kind, side=side, u=u, plate=[*low, (vb, ends[1][2]), (a, ends[0][2])])
    holes = _taken(spec, depth - 0.2, depth + 0.2)
    foot, rail, kind = _foot(spec, last), spec["rail"], spec.get("back", "mesh")
    if kind == "wall":
        return

    def hem(u):  # a cloth hangs to the ground, a mesh ends at the last plank
        return ground(u, vb) + 0.05 if kind == "cloth" else foot - 0.05

    for a, b in free(length, holes):
        yield dict(part="guard", side="back", top=True, beam=[(a, vb, rail), (b, vb, rail)])
        n = max(1, round((b - a) / 2.4))
        us = [a + (b - a) * k / n for k in range(n + 1)]
        for u in us:
            yield dict(part="guard", side="back", beam=[(u, vb, foot - 0.2), (u, vb, rail + 0.02)])
        if kind == "rails":
            for w in (foot + (rail - foot) / 3, foot + (rail - foot) * 2 / 3):
                yield dict(part="guard", side="back", beam=[(a, vb, w), (b, vb, w)])
        for u0, u1 in zip(us, us[1:], strict=False) if kind != "rails" else ():
            sheet = [(u0, hem(u0)), (u1, hem(u1)), (u1, rail), (u0, rail)]
            yield dict(part=kind, side="back", v=vb + 0.03, sheet=sheet)
        if "banner" in spec:
            low = rail - spec["banner"]["height"]
            yield dict(part="banner", box=((a, b), (vb - 0.07, vb - 0.05), (low, rail)))


def _frame(spec, length, depth, ground):
    """Sloped bearers about 1.9 m apart on posts that stand on the ground, tied along the back."""
    if spec.get("closed"):
        return
    slope, last = spec["rise"] / spec["tread"], spec["rows"] - 1
    n = max(1, round(length / 1.9))
    vs = [_front(spec, 1) + 0.3]
    end = _seat(spec, last)[0] - 0.1
    k = max(2, round((end - vs[0]) / 2.6))
    vs = [vs[0] + (end - vs[0]) * j / k for j in range(k + 1)]

    def under(v):  # the top of a bearer: below the lowest edge of the planks at v
        return _foot(spec, 1) + (v - _seat(spec, 1)[0]) * slope - FOOT - 0.02

    for j in range(n + 1):
        u = 0.12 + (length - 0.24) * j / n
        yield dict(
            part="bearer", beam=[(u, vs[0], under(vs[0]) - 0.07), (u, end, under(end) - 0.07)]
        )
        for v in vs:
            if under(v) - 0.14 > ground(u, v) + 0.05:
                yield dict(part="post", beam=[(u, v, ground(u, v) - 0.05), (u, v, under(v) - 0.05)])
        for i in range(spec["rows"]):  # what carries each seat
            v, z = _seat(spec, i)
            if any(a < u < b for a, b in _taken(spec, v - 0.1, v + 0.1)):
                continue
            yield dict(part="bracket", row=i, u=u, at=(v, z - FOOT), foot=_foot(spec, i))
        if j % 4 == 0 and j < n:  # a cross between two back posts
            u1 = 0.12 + (length - 0.24) * (j + 1) / n
            lo, hi = ground(u, end) + 0.3, under(end) - 0.3
            if hi - lo > 0.8:
                yield dict(part="brace", beam=[(u, end, lo), (u1, end, hi)])
                yield dict(part="brace", beam=[(u1, end + 0.03, lo), (u, end + 0.03, hi)])
    mid = (ground(length / 2, end) + under(end)) / 2
    yield dict(part="brace", beam=[(0.12, end, mid), (length - 0.12, end, mid)])


def _cabin(spec):
    c = spec.get("cabin")
    if not c:
        return
    lv = c.get("landing_v", c["v"])
    for a, b in c.get("landings", ()):
        yield dict(part="landing", box=((a, b), tuple(lv), (c["floor"] - 0.05, c["floor"])))
    yield dict(part="cabin", box=(tuple(c["u"]), tuple(c["v"]), (c["floor"] - 0.05, c["roof"])))


def parts(spec, length, depth, ground):
    """Everything of the stand as boxes, beams, pipes and plates in (u, v, level). `ground(u, v)`
    is the level of the ground under it."""
    check(spec, length, depth)
    return [
        *_planks(spec, length),
        *_hoops(spec),
        *_guards(spec, length, depth, ground),
        *_frame(spec, length, depth, ground),
        *_cabin(spec),
    ]


COLOURS = {
    "plank": "#d6d8db",
    "cloth": "#1b1c20",
    "banner": "#b5262d",
    "badge": "#f0ece8",
    "wall": "#eceae6",
    "band": "#55514d",
    "door": "#8d9194",
}


def _materials():
    c = {k: kit.srgb(v) for k, v in COLOURS.items()}
    old = stand.materials()
    return {
        "plank": kit.mat("metal", "aluminium_plank_pale", c["plank"], 0.5, 0.5),
        "frame": old["frame"],
        "mesh": old["chain"],
        "cloth": kit.mat("plastic", "windscreen_black", c["cloth"], 0.9),
        "banner": kit.mat("plastic", "banner_red", c["banner"], 0.8),
        "badge": kit.mat("paint", "banner_white", c["badge"], 0.8),
        "wall": kit.mat("paint", "cabin_white", c["wall"], 0.7),
        "band": kit.mat("metal", "cabin_edge_dark", c["band"], 0.6, 0.2),
        "door": kit.mat("metal", "cabin_door_grey", c["door"], 0.5, 0.3),
        "glass": kit.mat("glass", "cabin_window_dark", kit.srgb("#23292d"), 0.1),
    }


def _sheet(lc, outline, v, m):
    """A thin upright sheet along the stand at `v`; `outline` = [(u, w), ...] from the front."""
    n = len(outline)
    pts = [lc.p(u, q, w) for q in (v - 0.006, v + 0.006) for u, w in outline]
    f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    lc.b.faces(pts, f + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], m)


def _badges(lc, p, spacing, m):
    """White marks on a banner, by turns a round seal and a hawk's head: plain shapes, no logo."""
    (u0, u1), (v0, _), (w0, w1) = p["box"]
    n, mid, r = max(1, round((u1 - u0) / spacing)), (w0 + w1) / 2, (w1 - w0) * 0.33
    head = ((-1.25, -0.1), (-0.5, -0.8), (0.9, -0.85), (1.3, 0.1), (0.5, 0.8), (-0.6, 0.75))
    for k in range(n):
        u = u0 + (u1 - u0) * (k + 0.5) / n
        ring = [(math.cos(math.pi * i / 6), math.sin(math.pi * i / 6)) for i in range(12)]
        _sheet(lc, [(u + r * a, mid + r * b) for a, b in (head if k % 2 else ring)], v0 - 0.008, m)


def _cabin_mesh(lc, rl, spec, m):
    """The press box: white walls, a door at each end, a dark edge round a deck with a rail."""
    c = spec["cabin"]
    (u0, u1), (v0, v1), zf, zr = c["u"], c["v"], c["floor"], c["roof"]
    t, sill, head, edge = 0.08, zf + 0.95, zf + 1.95, zr - 0.22
    lc.box(u0, u1, v0, v1, zf - 0.12, zf, m["wall"])
    lc.box(u0, u1, v1 - t, v1, zf, edge, m["wall"])
    door = (v0 + 0.2, v0 + 1.1, zf + 2.05)
    for a in (u0, u1 - t):
        lc.box(a, a + t, v0, door[0], zf, edge, m["wall"])
        lc.box(a, a + t, door[1], v1 - t, zf, edge, m["wall"])
        lc.box(a, a + t, door[0], door[1], door[2], edge, m["wall"])
        lc.box(a + 0.02, a + t - 0.02, door[0], door[1], zf, door[2], m["door"])
    low = step_under(spec, v0) - FOOT  # the wall to the field goes down to the planks
    lc.box(u0, u1, v0, v0 + t, low, zf - 0.12, m["wall"])
    lc.box(u0 + t, u1 - t, v0, v0 + t, zf, sill, m["wall"])
    lc.box(u0 + t, u1 - t, v0, v0 + t, head, edge, m["wall"])
    lc.box(u0 + t, u1 - t, v0 + 0.03, v0 + 0.05, sill, head, m["glass"])
    n = max(2, round((u1 - u0) / 1.2))
    for k in range(n + 1):
        u = u0 + t + (u1 - u0 - 2 * t) * k / n
        lc.box(u - 0.03, u + 0.03, v0 + 0.01, v0 + 0.07, sill, head, m["wall"])
    lc.box(u0 - 0.1, u1 + 0.1, v0 - 0.1, v1 + 0.1, edge, zr, m["band"])
    lc.box(u0 - 0.04, u1 + 0.04, v0 - 0.04, v1 + 0.04, zr, zr + 0.02, m["plank"])
    ring = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    for (a, b), (e, f) in zip(ring, ring[1:] + ring[:1], strict=True):
        n = max(1, round(math.dist((a, b), (e, f)) / 1.6))
        for k in range(n):
            u, v = a + (e - a) * k / n, b + (f - b) * k / n
            rl.beam((u, v, zr), (u, v, c["rail"]), m["frame"], 0.045)
        rl.beam((a, b, c["rail"]), (e, f, c["rail"]), m["frame"], 0.045)
        rl.beam((a, b, zr + 0.1), (e, f, zr + 0.1), m["frame"], 0.03)
        if b == f:
            _sheet(lc, [(a, zr + 0.1), (e, zr + 0.1), (e, c["rail"]), (a, c["rail"])], b, m["mesh"])
        else:
            lc.plate(
                [a - 0.006, (b, zr + 0.1), (f, zr + 0.1), (f, c["rail"]), (b, c["rail"])],
                0.012,
                m["mesh"],
            )


def _landing_rails(rl, p, spec, m):
    """A rail on the open sides of a landing at the cabin's door."""
    (a, b), (v0, v1), (_, w) = p["box"]
    far = a if b <= spec["cabin"]["u"][0] + 0.01 else b
    near = b if far == a else a
    line = [(near, v1), (far, v1)]
    for q in line:
        rl.beam((*q, w), (*q, w + GUARD), m["frame"], 0.045)
    for h in (GUARD, 0.55):
        rl.beam((*line[0], w + h), (*line[1], w + h), m["frame"], 0.045)
    rl.beam((a, v0, w + GUARD), (b, v0, w + GUARD), m["frame"], 0.045)
    rl.beam((far, v0, w), (far, v0, w + GUARD), m["frame"], 0.045)


def build(name, at, angle, length, depth, spec, ground):
    """The meshes of `parts`. `at` = (x, y) of the front-left corner, `angle` = the direction of
    the front edge from east, `ground(x, y)` = the level of the ground. Returns the objects."""
    place, m = kit.placer((at[0], at[1], 0.0), angle), _materials()
    seat = m["plank"]
    if "seat" in spec:
        colour = spec["seat"]
        seat = kit.mat("metal", f"seat_plank_{colour.lstrip('#')}", kit.srgb(colour), 0.5, 0.2)
    got = parts(spec, length, depth, lambda u, v: ground(*place(u, v)[:2]))
    names = ("planks", "rails", "screens", "frame_UNVERIFIED")
    pl, rl, sc, fr = (stand.Local(f"{name}_{q}", place, angle) for q in names)
    flat = stand.Local(f"{name}_brackets_UNVERIFIED", place, angle)
    for p in got:
        kind = p["part"]
        if kind in ("seat", "back", "foot", "riser", "landing"):
            box = p["box"]
            pl.box(*box[0], *box[1], *box[2], seat if kind in ("seat", "back") else m["plank"])
            if kind == "landing":
                _landing_rails(rl, p, spec, m)
        elif kind == "hoop":
            details.pipe(rl.b, [rl.p(*q) for q in p["pipe"]], m["plank"], bend=0.12)
        elif kind == "guard":
            rl.beam(*p["beam"], m["frame"], 0.05)
        elif "plate" in p:
            sc.plate([p["u"] - 0.006, *p["plate"]], 0.012, m[kind])
        elif "sheet" in p:
            _sheet(sc, p["sheet"], p["v"], m[kind])
        elif kind == "banner":
            pl.box(*p["box"][0], *p["box"][1], *p["box"][2], m["banner"])
            _badges(pl, p, spec["banner"].get("spacing", 3.0), m["badge"])
        elif kind == "bearer":
            fr.beam(*p["beam"], m["frame"], 0.06, 0.14)
        elif kind in ("post", "brace"):
            fr.beam(*p["beam"], m["frame"], 0.06 if kind == "post" else 0.04)
        elif kind == "bracket":  # two faces, 8 mm apart
            v, w = p["at"]
            ring = [(v - 0.1, w), (v + 0.1, w), (v - 0.02, p["foot"]), (v - 0.1, p["foot"])]
            for du, turn in ((0.004, 1), (-0.004, -1)):
                pts = [flat.p(p["u"] + du, *q) for q in ring]
                flat.b.faces(pts, [(0, 1, 2, 3)[::-turn]], m["frame"])
    out = [q.finish() for q in (pl, rl, sc, fr)] + [flat.b.finish(recalc=False)]
    if "cabin" in spec:
        cb, cr = (
            stand.Local(f"{name}_{q}", place, angle) for q in ("cabin_UNVERIFIED", "cabin_rail")
        )
        _cabin_mesh(cb, cr, spec, m)
        out += [cb.finish(), cr.finish()]
    return out
