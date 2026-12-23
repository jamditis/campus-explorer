"""The Kasser Theater's terrace: its floor of slabs, the stair round the plaza and the ramp in three
runs. Pure: rings, lines and heights, tested in tests/py/test_terrace.py; model.py makes the meshes.

Everything is in the terrace's own frame: `s` metres from the theatre toward the plaza, `u` metres
to the left of that (north, along the terrace), `z` up. `t` is the plan entry of style kasser_access
in footprint.json: it holds measured numbers only, and what follows from them is worked out here.

The stair runs straight along the plaza and then in a true arc round the plaza's middle. A *line* of
it is known by `off`, how far it lies below the terrace's edge in plan (negative: back on the
terrace), and a *place* on a line is ("u", metres), ("bearing", degrees from the plaza's middle) or
("mitre", 0), where straight and arc meet. The same places on two lines face each other.
"""

import math

import geom
from panelrail import BAR, BOTTOM, LOW, MID, POST, SECOND, TOP, climb

LAP = 0.15  # how far the plaza's paving runs in under the stair and the walls, metres
JOINT = 0.007  # half the width of a joint between slabs


def place(t, s, u):
    """The point (x, y) of the model at (s, u)."""
    (x, y), (dx, dy) = t["frame"]["origin"], t["frame"]["toward"]
    n = math.hypot(dx, dy)
    return x + (s * dx - u * dy) / n, y + (s * dy + u * dx) / n


def floor_level(t, s):
    f = t["floor"]
    return f["level"] + f["fall"] * (f["edge"] - s)


# --- the stair ---------------------------------------------------------------------------------


def _at(t, off, where):
    st, (kind, v) = t["stair"], where
    (cs, cu), r, s = st["centre"], st["radius"] - off, t["floor"]["edge"] + off
    mitre = cu - math.sqrt(r * r - (cs - s) ** 2)
    if kind == "bearing":
        return cs - r * math.cos(math.radians(v)), cu - r * math.sin(math.radians(v))
    if kind == "mitre":
        return s, mitre
    return (s, v) if v < mitre else (cs - math.sqrt(r * r - (cu - v) ** 2), v)


def _places(t):
    """The places at which the stair's faces meet, from south to north: both southern ends, the
    mitre, the arc in steps of a degree that hit every end of a step, the strip, the north end."""
    st, back = t["stair"], -t["stair"]["band"]
    s, _ = _at(t, back, ("mitre", 0))
    first = math.degrees(math.acos((st["centre"][0] - s) / (st["radius"] - back)))
    last = math.degrees(math.asin((st["centre"][1] - st["strip"][1]) / st["radius"]))
    end = st["ends"][-1]
    arc = [end + n for n in range(90, -90, -1) if last + 0.5 < end + n < first - 0.3]
    south = [("u", u) for u in st["south"]]
    return [
        *south,
        ("mitre", 0),
        *(("bearing", b) for b in arc),
        ("u", st["strip"][1]),
        ("u", st["north"]),
    ]


def _spans(t, places):
    """The first and the last place of every step, from the lowest up."""
    st, out = t["stair"], []
    for k in range(1, st["risers"] + 1):
        end = ("u", st["north"])
        if k == 1:
            end = ("mitre", 0)
        elif k - 2 < len(st["ends"]):
            end = ("bearing", st["ends"][k - 2])
        out.append((0 if k <= st["landing"] else 1, places.index(end)))
    return out


def _off(t, k):
    return t["stair"]["tread"] * (t["stair"]["risers"] - k)


def _tread(t, k):
    return t["stair"]["foot"] + t["stair"]["rise"] * k


def nosings(t):
    """The front edge of every step, lowest first: its `line` from south to north, and `top`."""
    places = _places(t)
    return [
        {
            "line": [_at(t, _off(t, k), p) for p in places[a : b + 1]],
            "top": _tread(t, k) if k < t["stair"]["risers"] else t["floor"]["level"],
        }
        for k, (a, b) in enumerate(_spans(t, places), 1)
    ]


def _band(t):
    """The inner edge of the white band along the stair, from the ramp to the strip."""
    return [_at(t, -t["stair"]["band"], p) for p in _places(t)[1:-1]]


def stair(t):
    """The stair's faces, rings of (s, u, z) that look out: risers, treads, the square end of each
    step, the ramp's east landing (a tread that runs on), the band and the strip behind the top."""
    st, places, out = t["stair"], _places(t), []
    n, under, spans = st["risers"], st["under"], _spans(t, places)
    pt = [[_at(t, _off(t, k), p) for p in places] for k in range(1, n + 1)]
    z = lambda k, p: _tread(t, k) if k < n else floor_level(t, p[0])  # noqa: E731
    for k in range(1, n + 1):
        line, (first, last) = pt[k - 1], spans[k - 1]
        before = spans[k - 2][1] if k > 1 else first  # as far as the step below lies in front
        for i in range(first, last):
            a, b = line[i], line[i + 1]
            low = _tread(t, k - 1) if i < before else under
            ring = [(*a, low), (*b, low), (*b, z(k, b)), (*a, z(k, a))]
            if k > 1 and i == before:
                ring.append((*a, _tread(t, k - 1)))
            out.append(ring)
        if k == n:
            break
        for i in range(first, last):
            ring = [line[i], line[i + 1], pt[k][i + 1], pt[k][i]]
            if k == st["landing"] and i == 0:
                back, (u0, u1) = st["landing_from"], st["south"]
                ring = [line[0], line[1], pt[k][1], (back, u1), (back, u0)]
            out.append([(*p, _tread(t, k)) for p in ring])
        a, b, top = line[last], pt[k][last], _tread(t, k)
        ring = [(*a, under), (*b, under), (*b, top), (*a, top)]
        if k > 1 and before == last:
            ring.append((*a, _tread(t, k - 1)))
        out.append(ring)
    top, back, (west, _) = pt[n - 1], _band(t), st["strip"]
    north = (west, st["north"])
    rings = [[top[i], top[i + 1], back[i], back[i - 1]] for i in range(1, len(back))]
    rings.append([top[-2], top[-1], north, tuple(st["strip"]), back[-1]])
    out += [[(*p, floor_level(t, p[0])) for p in ring] for ring in rings]
    a, h = top[-1], floor_level(t, top[-1][0])
    out.append(
        [
            (*a, under),
            (*north, under),
            (*north, floor_level(t, west)),
            (*a, h),
            (*a, _tread(t, n - 1)),
        ]
    )
    return out


def on_outline(t, p, tol=2e-3):
    """Whether a corner of the stair lies on its rim: at a wall, at an end or at the floor."""
    st, (s, u) = t["stair"], p[:2]
    if (
        min(abs(u - v) for v in (*st["south"], st["north"])) < tol
        or abs(s - st["landing_from"]) < tol
    ):
        return True
    return min(math.dist((s, u), q) for q in [*_band(t), st["strip"]]) < tol


def foot(t):
    """The line where the stair comes out of the plaza's paving, from south to north: the exposed
    risers and the square ends between them."""
    places, out = _places(t), []
    spans, first = _spans(t, places), 0
    for k, (_, last) in enumerate(spans, 1):
        out += [_at(t, _off(t, k), p) for p in places[first : last + 1]]
        first = last
    return out


# --- the floor ---------------------------------------------------------------------------------


def floor(t):
    """The outline of the slab floor, anticlockwise: the band's inner edge, then a little way into
    the theatre's walls and the ramp's."""
    return [*_band(t), *(tuple(p) for p in t["floor"]["walls"])]


def joints(t):
    """The joints between the slabs, which lie at 45 degrees: two lists of lines."""
    f, ring, h = t["floor"], floor(t), math.sqrt(0.5)
    pq = [((s + u) * h, (u - s) * h) for s, u in ring]
    size, out = f["slab"], []
    reach = [(min(v[k] for v in pq), max(v[k] for v in pq)) for k in (0, 1)]
    for k in (0, 1):
        (lo, hi), (a, b), first = reach[k], reach[1 - k], f["joints"][k]
        lines = []
        for i in range(math.ceil((lo - first) / size), math.floor((hi - first) / size) + 1):
            c = first + i * size
            ends = [(c, v) if k == 0 else (v, c) for v in (a, b)]
            lines.append(tuple(((p - q) * h, (p + q) * h) for p, q in ends))
        out.append(lines)
    return out


def slab(t, s, u):
    """What the floor shows at (s, u): "joint", or the slab's tone 0 (dark), 1 or 2 (light). The
    tones are the photographed ones; a slab the photograph does not show has one by turns."""
    f, h = t["floor"], math.sqrt(0.5)
    a, b = (((s + u) * h - f["joints"][0]) / f["slab"], ((u - s) * h - f["joints"][1]) / f["slab"])
    if min(abs(v - round(v)) for v in (a, b)) * f["slab"] < JOINT:
        return "joint"
    i, j, (i0, j0), rows = math.floor(a), math.floor(b), f["tones"]["first"], f["tones"]["rows"]
    if 0 <= j - j0 < len(rows) and 0 <= i - i0 < len(rows[0]) and rows[j - j0][i - i0] != ".":
        return int(rows[j - j0][i - i0])
    return (1, 1, 2, 1, 0, 1, 2)[(3 * i + 5 * j) % 7]


def level(t, s, u):
    """The height of what a person stands on at (s, u): ramp, landing, step or floor. None where
    there is nothing of the terrace."""
    st = t["stair"]
    for p in t["plates"]:
        (s0, s1), (u0, u1), (z0, z1) = p["s"], p["u"], p["z"]
        if min(s0, s1) <= s <= max(s0, s1) and u0 <= u <= u1:
            return z0 + (z1 - z0) * (s - s0) / (s1 - s0)
    (cs, cu), (u0, u1), edge = st["centre"], st["south"], t["floor"]["edge"]
    if st["landing_from"] <= s <= edge + _off(t, st["landing"]) and u0 <= u <= u1:
        return _tread(t, st["landing"])
    off = max(s - edge, st["radius"] - math.hypot(s - cs, u - cu))
    if off <= 0:
        on = -st["band"] <= off and u1 <= u <= st["north"] and s >= st["strip"][0]
        return floor_level(t, s) if on or geom.inside(floor(t), s, u) else None
    k = st["risers"] - math.ceil(off / st["tread"] - 1e-9)
    if k < 1 or not u0 <= u <= st["north"]:
        return None
    bearing = math.degrees(math.atan2(cu - u, cs - s))
    if 2 <= k <= 1 + len(st["ends"]) and bearing < st["ends"][k - 2]:
        return None  # the paving has climbed past this step
    if k == 1 and u > _at(t, _off(t, 1), ("mitre", 0))[1]:
        return None
    return _tread(t, k)


# --- walls, rails, grips -----------------------------------------------------------------------


def walls(t):
    return t["walls"]


def copings(t):
    """The flat stones on the walls as boxes ((s0, s1), (u0, u1), (z0, z1)), laid from the plaza
    end, with a narrow joint between two stones."""
    c, out = t["coping"], []
    for w in walls(t):
        (s0, s1), (u0, u1), over = w["s"], w["u"], c["over"]
        across = s1 - s0 < u1 - u0
        lo, hi = (u0, u1) if across else (s0, s1)
        end = hi + over
        while end > lo - over + 0.05:
            start = max(lo - over, end - c["stone"])
            if start - (lo - over) < 0.25:
                start = lo - over
            stone = (start + (c["joint"] if start > lo - over else 0), end)
            side = (s0 - over, s1 + over) if across else (u0 - over, u1 + over)
            ends = (side, stone) if across else (stone, side)
            out.append((*ends, (w["top"] - c["thick"], w["top"])))
            end = start
    return out


def rails(t):
    """The maroon panel rails on the walls: `bars` as (from, to, thickness) and the feet of the
    `posts`. In each bay the bars climb from both posts to a thin one in the middle."""
    out = []
    for r in t["rails"]:
        (s0, u0), (s1, u1), top = r["from"], r["to"], r["top"]
        length = math.dist((s0, u0), (s1, u1))
        ds, du, bay = (s1 - s0) / length, (u1 - u0) / length, length / r["bays"]
        at = lambda d, z, s0=s0, u0=u0, ds=ds, du=du: (s0 + ds * d, u0 + du * d, z)  # noqa: E731
        base = max(w["top"] for w in walls(t) if _on(w, s0, u0))
        rail, second, low = top - TOP / 2, top - SECOND, base + BOTTOM
        bars = [(at(0, rail), at(length, rail), TOP)]
        bars += [(at(0, h), at(length, h), LOW) for h in (second, low)]
        posts = [at(i * bay, base) for i in range(r["bays"] + 1)]
        bars += [(p, (*p[:2], rail), POST) for p in posts]
        for i in range(r["bays"]):
            a, m, b = i * bay + POST / 2, (i + 0.5) * bay, (i + 1) * bay - POST / 2
            bars.append((at(m, low), at(m, second), MID))
            for half in (climb(a, m, low, second), climb(b, m, low, second)):
                bars += [(at(*p), at(*q), BAR) for p, q in half]
        out.append({"name": r["name"], "bars": bars, "posts": posts})
    return out


def _on(w, s, u):
    return w["s"][0] - 0.05 <= s <= w["s"][1] + 0.05 and w["u"][0] - 0.05 <= u <= w["u"][1] + 0.05


HOLD, LOOP = 0.88, 0.3  # a grip's height over the floor and how far its end turns down


def grips(t):
    """The pipe grips in the ramp's lanes, each a line of points: along the lane a hand's width off
    the wall, turned down and back to the wall at both ends; and the brackets that hold them."""
    out = []
    for g in t["grips"]:
        s0, s1 = g["s"]
        u, way, inside = g["u"], 1 if s1 > s0 else -1, g["u"] * 0.35 + g["wall"] * 0.65
        z = lambda s, u=u: (level(t, s, u) or level(t, _near(t, s, u), u)) + HOLD  # noqa: E731
        bend = [s for p in t["plates"] for s in p["s"] if min(s0, s1) + 0.3 < s < max(s0, s1) - 0.3]
        inner = sorted({s for s in bend if _reaches(t, s, u)}, reverse=way < 0)
        run = [(s, u, z(s)) for s in (s0, *inner, s1)]
        ends = []
        for s, back in ((s0, way), (s1, -way)):
            h = z(s)
            ends.append(
                [
                    (s, u, h),
                    (s, u, h - LOOP),
                    (s + back * 0.3, u, h - LOOP),
                    (s + back * 0.3, inside, h - LOOP),
                ]
            )
        out.append([*ends[0][::-1], *run[1:-1], *ends[1]])
        length, top = abs(s1 - s0), max(w["top"] for w in walls(t)) - 0.16
        for i in range(1, max(2, round(length / 1.6))):
            s = s0 + way * length * i / max(2, round(length / 1.6))
            h = min(z(s) - 0.07, top)
            out.append([(s, u, z(s)), (s, u, h), (s, inside, h)])
    return out


def _reaches(t, s, u):
    return any(min(p["s"]) <= s <= max(p["s"]) and p["u"][0] <= u <= p["u"][1] for p in t["plates"])


def _near(t, s, u):
    """The nearest place along the lane that has a floor (a grip runs on past the ramp's foot)."""
    ends = [v for p in t["plates"] if p["u"][0] <= u <= p["u"][1] for v in p["s"]]
    return min(ends, key=lambda v: abs(v - s))


RAIL, OVER, PAST = 0.9, 0.45, 0.65  # a stair rail's height, and its reach past the top and bottom


def _under(t, d, where, run, riser):
    """The step (or the floor) under a stair rail, `d` outside the terrace's edge."""
    if d <= 0:
        return floor_level(t, _at(t, d, where)[0])
    if d > run:
        return _tread(t, riser - 1)
    return _tread(t, t["stair"]["risers"] - math.ceil(d / t["stair"]["tread"] - 1e-9))


def handrails(t):
    """The pipe rails down the stair: the `pipe` as a line of points and its `posts` (foot, head).
    They run on level past the top and the bottom step, and each end turns down and back."""
    out = []
    for h in t["handrails"]:
        where = ("u", h["u"]) if "u" in h else ("bearing", h["bearing"])
        run, z0 = _off(t, h["riser"]), _tread(t, h["riser"])
        z1 = floor_level(t, _at(t, 0, where)[0])

        def rail(d, where=where, run=run, z0=z0, z1=z1):
            """The place and height of the pipe `d` outside the edge."""
            fall = (z1 - z0) * min(max(d, 0), run + 0.3) / run
            return (*_at(t, d, where), z1 - fall + RAIL)

        a, b = -OVER, run + PAST
        ends = [(x, y, z - LOOP) for x, y, z in (rail(a + 0.3), rail(a), rail(b), rail(b - 0.3))]
        pipe = [*ends[:2], rail(a), rail(0), rail(run + 0.3), rail(b), *ends[2:]]
        posts = []
        for d in (a + 0.3, run * 0.33, run * 0.67, b - 0.3):
            head = rail(d)
            posts.append(((*head[:2], _under(t, d, where, run, h["riser"]) - 0.05), head))
        out.append({"pipe": pipe, "posts": posts})
    return out


# --- the ground round it -----------------------------------------------------------------------


def opening(t):
    """The outline of the hole in the plaza's ground for the terrace, anticlockwise in (s, u): the
    paving runs LAP in under the stair and the walls and ends at the ramp's foot."""
    st, w = t["stair"], {v["name"]: v for v in walls(t)}
    plaza, court, ledge = w["plaza side"], w["court side"], w["court ledge"]
    divide, lane, places = w["between lanes 1 and 2"], t["plates"][0], _places(t)
    toe, south = lane["s"][0], plaza["u"][0] + LAP
    east, first = plaza["s"][1] - LAP, t["floor"]["edge"] + _off(t, 1) - LAP
    u0, u1 = lane["u"]
    ring = [(east, south), (east, u0), (toe, u0), (toe, u1), (first, u1)]
    ring.append((first, _at(t, _off(t, 1), ("mitre", 0))[1] - LAP))
    turn = math.degrees(LAP / st["radius"])
    ends, begin = [*st["ends"], None], ("mitre", 0)
    for k, end in enumerate(ends, 2):
        off = _off(t, k) - LAP
        last = ("u", st["north"] - LAP) if end is None else ("bearing", end + turn)
        a, b = _at(t, off, begin), _at(t, off, last)
        mid = [p for p in places if p[0] == "bearing" and k > 2 and end is None and p[1] < ends[-2]]
        ring += [a, *(_at(t, off, p) for p in mid[2::3]), b]
        begin = last
    north, west = st["north"] - LAP, st["strip"][0] + LAP
    ring += [(west, north), *(tuple(p) for p in t["floor"]["walls"][:9] if p[1] > court["u"][1])]
    ring += [(court["s"][0], ledge["u"][0] + LAP), (plaza["s"][0] + LAP, ledge["u"][0] + LAP)]
    ring.append((plaza["s"][0] + LAP, south))
    assert divide["s"][1] >= toe - 1e-6  # the paving under this wall's end stays inside it
    return ring
