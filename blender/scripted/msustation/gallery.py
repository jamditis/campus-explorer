"""The glazed halls that bridge, stairs and towers of the station are made of. Pure; faces are rings
of (s, u, z) that look out, bars are (material, radius, foot, head).

A hall runs along a straight axis; `x` counts along it and `y` to its left. Its floor line `base`
and its roof's `ridge` are [[x, z], ...], level or falling between their points. A room has four
upright walls over a rectangle (s0, s1, u0, u1) and heights of its own.
"""

from itertools import pairwise

from facade import blocks, cells, lowroof
from facade.lines import Line
from facade.relief import merged

STEEP = {"west": 180, "south": 270, "east": 0, "north": 90}  # which way a wall runs, from +s


def level(points, x):
    """The height of a line of points at `x`, level before its first and after its last."""
    if x <= points[0][0]:
        return points[0][1]
    for (a, p), (b, q) in pairwise(points):
        if x <= b:
            return p + (q - p) * (x - a) / (b - a)
    return points[-1][1]


def turned_out(faces):
    """The faces of a closed body, turned to look out if they look in."""
    at, size = faces[0][0], 0.0
    for ring in faces:
        a, *rest = [[p - q for p, q in zip(v, at, strict=True)] for v in ring]
        for b, c in pairwise(rest):
            size += a[0] * (b[1] * c[2] - b[2] * c[1])
            size += a[1] * (b[2] * c[0] - b[0] * c[2])
            size += a[2] * (b[0] * c[1] - b[1] * c[0])
    return faces if size > 0 else [ring[::-1] for ring in faces]


def side_walls(hall, n):
    """Both long walls of a hall, from `foot` under its floor line up to under its eaves."""
    axis, rows, base, ridge = Line(hall["start"], hall["toward"]), n["rows"], *_lines(hall)
    high = rows["head"] + 1.0
    drop = n["roof"]["drop"] + n["roof"]["ceiling"]
    made = []
    for side in (-1, 1):
        name = "left" if side > 0 else "right"
        w = n["wall"]
        x0, x1 = hall.get("walls_" + name, hall["walls"])
        body = [((x0, x1), (0.0, w["thick"]), (rows["foot"], high), "panel")]
        for a, b, lites in hall.get("windows_" + name, hall.get("windows", [])):
            body += cells.glazed((a, b), (rows["sill"], rows["head"]), w, lites, [rows["rail"]])
        for a, b in hall.get("open_" + name, []):
            body.append(((a, b), (0.0, w["thick"]), (rows["open"], rows["head"]), None))

        def at(x, d, z, side=side):
            z = level(ridge, x) - drop if z > rows["head"] + 0.5 else level(base, x) + z
            return (*axis.at(x, side * (hall["half"] - d)), z)

        faces = cells.body(body, at, [p[0] for p in (*base, *ridge)])
        if side > 0:
            faces = {what: [ring[::-1] for ring in rings] for what, rings in faces.items()}
        made.append(faces)
    return merged(*made)


def _lines(hall):
    return hall["base"], hall["ridge"]


def _sweep(hall, points, profile):
    """A profile of (y, z) carried along the hall through `points`, z counted from theirs."""
    axis = Line(hall["start"], hall["toward"])
    rows = [[(*axis.at(x, y), h + z) for y, z in profile] for x, h in points]
    return turned_out(lowroof.tube(rows))


def _stretch(points, ends):
    """The points of a line between two places, with those places."""
    a, b = ends
    inner = [p for p in points if a < p[0] < b]
    return [[a, level(points, a)], *inner, [b, level(points, b)]]


def roof(hall, n):
    """The gable roof of a hall between the two places `roof`: sheet with seams square to the
    ridge, a ridge cap, gutters with a fascia behind, and the ceiling."""
    r, ends = n["roof"], hall["roof"]
    half, drop = r["half"], r["drop"]
    line = _stretch(hall["ridge"], ends)
    e, t = half - 0.03, r["sheet"]
    q = drop / half
    sheet = [(-e, -q * e - t), (e, -q * e - t), (e, -q * e), (0.0, 0.0), (-e, -q * e)]
    out = {"red": _sweep(hall, line, sheet), "ceiling": [], "gutter": []}
    cap, high = r["cap"]
    past = _stretch(hall["ridge"], (ends[0] + 0.02, ends[1] - 0.02))
    out["red"] += _sweep(
        hall, past, [(-cap, -q * cap - 0.02), (cap, -q * cap - 0.02), (cap, -q * cap + high),
                     (0.0, high), (-cap, -q * cap + high)])  # fmt: skip
    axis = Line(hall["start"], hall["toward"])
    count = max(1, round((ends[1] - ends[0]) / r["pitch"]))
    for k in range(count):
        x = ends[0] + (k + 0.5) * (ends[1] - ends[0]) / count
        if any(abs(x - p[0]) < 0.03 for p in line):
            x += 0.05
        for side in (-1, 1):
            rows = [
                [
                    (*axis.at(x + a, side * y), level(line, x + a) - q * y + h)
                    for a, h in ((-0.02, -0.02), (0.02, -0.02), (0.0, r["seam"]))
                ]
                for y in (cap - 0.02, e - 0.03)
            ]
            out["red"] += turned_out(lowroof.tube(rows))
    wide, tall = r["gutter"]
    for side in (-1, 1):
        gutter = [(half - wide, -drop - tall), (half - 0.03, -drop - tall),
                  (half, -drop - tall + 0.04), (half, -drop + 0.012),
                  (half - 0.026, -drop + 0.012), (half - 0.026, -drop - t - 0.012),
                  (half - wide, -drop - t - 0.012)]  # fmt: skip
        near, far = half - wide, half - wide - 0.03
        low, high = -drop - r["board"], 0.03 - drop - tall
        board = [(far, low), (near, low), (near, high), (far, high)]
        for stretch in hall.get("gutters", [ends]):
            run = _stretch(hall["ridge"], stretch)
            for profile in (gutter, board):
                out["gutter"] += _sweep(hall, run, [(side * y, z) for y, z in profile])
    c = half - wide - 0.034
    z = -drop - r["ceiling"]
    out["ceiling"] += _sweep(hall, line, [(-c, z), (c, z), (c, z + 0.04), (-c, z + 0.04)])
    return out


def treads(hall, n):
    """The floor of a hall as one body, `flights` of [first riser, count] in it, and the bars of the
    handrails along both walls."""
    axis, base, rail = Line(hall["start"], hall["toward"]), hall["base"], n["rail"]
    x0, x1 = hall["floor"]
    y = hall["half"] - n["wall"]["thick"]
    tops, z, bars = [(x0, level(base, x0))], level(base, x0), []
    for first, count in hall.get("flights", []):
        end = level(base, first + (count - 1) * n["going"] + 0.02)
        rise = (z - end) / count
        ends = (first, z), (first + (count - 1) * n["going"], end + rise)
        for k in range(count):
            tops += [(first + k * n["going"], z), (first + k * n["going"], z - rise)]
            z -= rise
        way = [(ends[0][0] - 0.3, ends[0][1]), *ends, (ends[1][0] + n["going"], end)]
        way.append((way[-1][0] + 0.3, end))
        for side in (-1, 1):
            line = [(*axis.at(x, side * (y - rail["off"])), h + rail["high"]) for x, h in way]
            bars += [("rail", rail["radius"], p, q) for p, q in pairwise(line)]
            x, h = (sum(e[i] for e in ends) / 2 for i in (0, 1))
            foot = (*axis.at(x, side * (y + 0.02)), h + rail["high"] - 0.07)
            bars.append(
                ("rail", 0.008, foot, (*axis.at(x, side * (y - rail["off"])), h + rail["high"]))
            )
    tops.append((x1, z))
    under = [(x, h + n["rows"]["foot"]) for x, h in reversed(_stretch(base, (x0, x1)))]
    ring = [*tops, *under]
    right, left = ([(*axis.at(x, e * y), h) for x, h in ring] for e in (-1, 1))
    m, lid = len(tops), len(ring)
    skin = [[right[i], right[(i + 1) % lid], left[(i + 1) % lid], left[i]] for i in range(lid)]
    whole = turned_out([*skin, right[::-1], left])
    return {"tread": [*whole[: m - 1], *whole[-2:]], "panel": whole[m - 1 : -2]}, bars


def hall(plan, n):
    """All parts of a hall: ({what: faces}, bars)."""
    floor, bars = treads(plan, n)
    return merged(side_walls(plan, n), roof(plan, n), floor), bars


def room(plan, w):
    """The upright walls of a room: `sides` of {"foot", "top", "windows": [[lo, hi, lites, z0, z1,
    [rails]], ...], "open": [[lo, hi, z0, z1], ...], "what", "span"}, places in s or u."""
    s0, s1, u0, u1 = plan["rect"]
    ends = {"east": (s0, u0), "north": (s1, u0), "west": (s1, u1), "south": (s0, u1)}
    made = []
    for name, side in plan["sides"].items():
        line, along = Line(ends[name], STEEP[name]), name in ("east", "west")
        far = s1 - s0 if along else u1 - u0
        sign = 1 if name in ("east", "north") else -1
        zero = ends[name][0 if along else 1]

        def places(a, b, sign=sign, zero=zero):
            return tuple(sorted((sign * (a - zero), sign * (b - zero))))

        inset = 0.0 if along else w["thick"]
        whole = places(*side["span"]) if "span" in side else (inset, far - inset)
        body = [(whole, (0.0, w["thick"]), (side["foot"], side["top"]), side.get("what", "panel"))]
        for lo, hi, z0, z1, what in side.get("bands", []):
            body.append((places(lo, hi), (0.0, w["thick"]), (z0, z1), what))
        for lo, hi, lites, z0, z1, rails in side.get("windows", []):
            body += cells.glazed(places(lo, hi), (z0, z1), w, lites, rails)
        for lo, hi, z0, z1 in side.get("open", []):
            body.append((places(lo, hi), (0.0, w["thick"]), (z0, z1), None))
        made.append(cells.body(body, lambda x, d, z, line=line: (*line.at(x, d), z)))
    return merged(*made)


def slab(rect, z, top="tread", under="panel"):
    """A floor over a rectangle: its top in one material and the rest in another."""
    faces = blocks.box(rect[:2], rect[2:], z)
    high = [f for f in faces if all(abs(p[2] - z[1]) < 1e-6 for p in f)]
    return {top: high, under: [f for f in faces if f not in high]}


def around(turn, faces):
    """Faces or bars turned half way round about the point `turn`."""
    s, u = (2 * c for c in turn)

    def at(p):
        return s - p[0], u - p[1], p[2]

    if isinstance(faces, dict):
        return {what: [[at(p) for p in ring] for ring in rings] for what, rings in faces.items()}
    return [(what, radius, at(p), at(q)) for what, radius, p, q in faces]
