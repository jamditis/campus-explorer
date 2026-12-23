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
from panelrail import BAR, BOTTOM, LOW, MID, PITCH, POST, SECOND, TOP, climb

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
    if kind == "between":
        own, (share, to) = math.degrees(math.asin((cu - mitre) / r)), v
        kind, v = "bearing", own + (to - own) * share
    if kind == "bearing":
        return cs - r * math.cos(math.radians(v)), cu - r * math.sin(math.radians(v))
    if kind == "mitre":
        return s, mitre
    return (s, v) if v < mitre else (cs - math.sqrt(r * r - (cu - v) ** 2), v)


def _places(t):
    """The places at which the stair's faces meet, from south to north: both southern ends, the
    mitre, the arc in steps of about half a degree between the ends of the steps, the strip, the
    north ends of the terrace and of the step under it. The lower a step, the further its mitre
    lies from the arc's first place, so that way is parted on each step by itself."""
    st, back, (floor_end, step_end) = t["stair"], -t["stair"]["band"], t["stair"]["north"]
    s, _ = _at(t, back, ("mitre", 0))
    first = math.degrees(math.acos((st["centre"][0] - s) / (st["radius"] - back)))
    last = math.degrees(math.asin((st["centre"][1] - st["strip"][1]) / st["radius"]))
    arc, stops = [], [first, *st["ends"], last]
    for a, b in zip(stops, stops[1:], strict=False):
        n = round((a - b) / 0.5)
        arc += [a + (b - a) * i / n for i in range(n)]
    south = [("u", u) for u in st["south"]]
    return [
        *south,
        ("mitre", 0),
        *(("between", (share, arc[1])) for share in (0.25, 0.5, 0.75)),
        *(("bearing", b) for b in arc[1:]),
        ("u", st["strip"][1]),
        ("u", (st["strip"][1] + floor_end) / 2),
        ("u", floor_end),
        ("u", step_end),
    ]


def _spans(t, places):
    """The first and the last place of every step, from the lowest up."""
    st, out = t["stair"], []
    for k in range(1, st["risers"] + 1):
        end = ("u", st["north"][k < st["risers"]])
        if k == 1:
            end = ("mitre", 0)
        elif k - 2 < len(st["ends"]):
            end = ("bearing", st["ends"][k - 2])
        out.append((0 if k <= st["landing"] else 1, places.index(end)))
    return out


def _off(t, k):
    return t["stair"]["tread"] * (t["stair"]["risers"] - k)


def _tread(t, k, where=("mitre", 0)):
    """The height of step `k` at a place. All risers are equal, so round the arc the steps climb
    with the terrace's edge, which is the last of them."""
    return floor_level(t, _at(t, 0, where)[0]) - t["stair"]["rise"] * (t["stair"]["risers"] - k)


def _edge(t, k, where):
    """The rounded front edge of step `k` at a place, from the riser up and back to the tread."""
    r, z = t["stair"]["edge"], _tread(t, k, where)
    return [
        (*_at(t, _off(t, k) - r * (1 - math.cos(a)), where), z - r * (1 - math.sin(a)))
        for a in (0, math.pi / 4, math.pi / 2)
    ]


def nosings(t):
    """The front of every step, lowest first: its `line` from south to north, and the height of
    the tread at each point of that (`top`)."""
    places = _places(t)
    return [
        {
            "line": [_at(t, _off(t, k), p) for p in places[a : b + 1]],
            "top": [_tread(t, k, p) for p in places[a : b + 1]],
        }
        for k, (a, b) in enumerate(_spans(t, places), 1)
    ]


def _band(t):
    """The inner edge of the white band along the stair, from the ramp to the strip."""
    return [_at(t, -t["stair"]["band"], p) for p in _places(t)[1:-3]]


def stair(t):
    """The stair's faces, rings of (s, u, z) that look out: risers, their rounded edges, treads, the
    square end of each step, the ramp's east landing (a tread that runs on), the band and the strip
    behind the top. The step under the top turns the corner in the north and runs along the
    terrace's side to the theatre."""
    st, places, out = t["stair"], _places(t), []
    n, under, spans = st["risers"], st["under"], _spans(t, places)
    pt = [[_at(t, _off(t, k), p) for p in places] for k in range(1, n + 1)]
    edge = [[_edge(t, k, p) for p in places] for k in range(1, n + 1)]
    z = lambda k, i: _tread(t, k, places[i])  # noqa: E731
    west, (floor_end, step_end) = st["strip"][0], st["north"]
    side, beside = floor_level(t, west), floor_level(t, west) - st["rise"]
    for k in range(1, n + 1):
        line, front, (first, last) = pt[k - 1], edge[k - 1], spans[k - 1]
        before = spans[k - 2][1] if k > 1 else first  # as far as the step below lies in front
        for i in range(first, last):
            a, b = front[i], front[i + 1]
            low = [z(k - 1, j) if i < before else under for j in (i, i + 1)]
            ring = [(*line[i], low[0]), (*line[i + 1], low[1]), b[0], a[0]]
            if k > 1 and i == before:
                ring.append((*line[i], z(k - 1, i)))
            out.append(ring)
            out += [[a[j], b[j], b[j + 1], a[j + 1]] for j in range(len(a) - 1)]
        if k == n:
            break
        inner = [(*p, z(k, i)) for i, p in enumerate(pt[k])]
        outer = [corner[-1] for corner in front]
        for i in range(first, last):
            ring = [outer[i], outer[i + 1], inner[i + 1], inner[i]]
            if k == st["landing"] and i == 0:
                back, (u0, u1) = st["landing_from"], st["south"]
                ring = [*outer[:2], inner[1], (back, u1, z(k, 0)), (back, u0, z(k, 0))]
            elif k == n - 1 and i == last - 1:
                ring[2:3] = [(west, step_end, beside), (west, floor_end, beside)]
            out.append(ring)
        a, b = line[last], (west, step_end, beside) if k == n - 1 else inner[last]
        ring = [(*a, under), (*b[:2], under), b, *front[last][::-1]]
        if k > 1 and before == last:
            ring.append((*a, z(k - 1, last)))
        out.append(ring)
    top = [corner[-1] for corner in edge[n - 1][:-1]]
    last, back = len(top) - 1, [(*p, floor_level(t, p[0])) for p in _band(t)]
    out += [[top[i], top[i + 1], back[i], back[i - 1]] for i in range(1, len(back))]
    strip = (*st["strip"], floor_level(t, st["strip"][0]))
    out.append([*top[-3:], (west, floor_end, side), strip, back[-1]])
    out.append(
        [
            (*pt[n - 1][last], z(n - 1, last)),
            (west, floor_end, beside),
            (west, floor_end, side),
            *edge[n - 1][last][::-1],
        ]
    )
    return out


def on_outline(t, p, tol=2e-3):
    """Whether a corner of the stair lies on its rim: at a wall, at an end or at the floor."""
    st, (s, u) = t["stair"], p[:2]
    ends, sides = (*st["south"], st["north"][1]), (st["landing_from"], st["strip"][0])
    if min(abs(u - v) for v in ends) < tol or min(abs(s - v) for v in sides) < tol:
        return True
    return min(math.dist((s, u), q) for q in _band(t)) < tol


def foot(t):
    """The line where the stair comes out of the plaza's paving, from south to north and on along
    the terrace's side to the theatre: the exposed risers and the square ends between them."""
    places, out, first = _places(t), [], 0
    for k, (_, last) in enumerate(_spans(t, places)[:-1], 1):
        out += [_at(t, _off(t, k), p) for p in places[first : last + 1]]
        first = last
    return [*out, (t["stair"]["strip"][0], t["stair"]["north"][1])]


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
    bearing, (west, inner), (floor_end, step_end) = (
        math.degrees(math.atan2(cu - u, cs - s)),
        st["strip"],
        st["north"],
    )
    round_ = st["radius"] - math.hypot(s - cs, u - cu)
    off, where = max((s - edge, ("mitre", 0)), (round_, ("bearing", bearing)))
    if off <= 0 and u <= floor_end:
        white = u1 <= u and s >= west and (off >= -st["band"] or u >= inner)
        return floor_level(t, s) if white or geom.inside(floor(t), s, u) else None
    if off <= 0:  # the step along the terrace's north side
        return floor_level(t, s) - st["rise"] if u <= step_end and s >= west else None
    k = st["risers"] - math.ceil(off / st["tread"] - 1e-9)
    if k < 1 or not u0 <= u <= step_end:
        return None
    if 2 <= k <= 1 + len(st["ends"]) and bearing < st["ends"][k - 2]:
        return None  # the paving has climbed past this step
    if k == 1 and u > _at(t, _off(t, 1), ("mitre", 0))[1]:
        return None
    return _tread(t, k, where)


# --- walls, rails, grips -----------------------------------------------------------------------


def walls(t):
    return t["walls"]


def blocks(t):
    """The walls under their copings as boxes ((s0, s1), (u0, u1), (z0, z1)): of `wall`, and of the
    `shade` in the joint under a coping. A wall with joints is its stones and a core a little behind
    their faces, which closes the joints and reaches into the arcade's wall before it."""
    out = {"wall": [], "shade": []}
    for w in walls(t):
        (s0, s1), (u0, u1) = w["s"], w["u"]
        foot, top, j = w["foot"], w["top"] - t["coping"]["thick"], w.get("joints")
        if not j:
            out["wall"].append(((s0, s1), (u0, u1), (foot, top)))
            continue
        half, head = j["wide"] / 2, top - j["bed"]
        n = math.ceil((s1 - s0) / j["every"] - 1e-6)
        ends = [s0 + i * j["every"] for i in range(n)] + [s1 + half]
        stones = [(a + half, b - half) for a, b in zip(ends, ends[1:], strict=False)]
        out["wall"] += [(s, (u0, u1), (foot, head)) for s in stones]
        for what, deep, z in (
            ("wall", j["deep"], (foot, head - 0.005)),
            ("shade", 0.03, (head - 0.05, top + 0.03)),
        ):
            out[what].append(((s0 - j["wide"], s1 - deep), (u0 + deep, u1 - deep), z))
    return out


def copings(t):
    """The flat stones on the walls as boxes ((s0, s1), (u0, u1), (z0, z1)), laid from the plaza
    end, with a narrow joint between two stones. They reach a little past a wall's ends, or stop
    short (`past`) where another coping goes on."""
    c, out = t["coping"], []
    for w in walls(t):
        (s0, s1), (u0, u1), over = w["s"], w["u"], c["over"]
        across, (before, beyond) = s1 - s0 < u1 - u0, w.get("past", (over, over))
        lo, hi = (u0, u1) if across else (s0, s1)
        lo, end = lo - before, hi + beyond
        while end > lo + 0.05:
            start = max(lo, end - c["stone"])
            if start - lo < 0.25:
                start = lo
            stone = (start + (c["joint"] if start > lo else 0), end)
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
        stood = [q[:2] for other in out for q in other["posts"]]  # a corner has one post
        posts = [at(i * bay, base) for i in range(r["bays"] + 1)]
        posts = [p for p in posts if all(math.dist(p[:2], q) > 1e-3 for q in stood)]
        bars += [(p, (*p[:2], rail), POST) for p in posts]
        for i in range(r["bays"]):
            a, m, b = i * bay + POST / 2, (i + 0.5) * bay, (i + 1) * bay - POST / 2
            bars.append((at(m, low), at(m, second), MID))
            pitch = r.get("pitch", PITCH)
            for half in (climb(a, m, low, second, pitch), climb(b, m, low, second, pitch)):
                bars += [(at(*p), at(*q), BAR) for p, q in half]
        out.append({"name": r["name"], "bars": bars, "posts": posts})
    return out


def _on(w, s, u):
    return w["s"][0] - 0.05 <= s <= w["s"][1] + 0.05 and w["u"][0] - 0.05 <= u <= w["u"][1] + 0.05


HOLD = 0.88  # a grip's height over the floor
OUT, DOWN = 0.31, 0.27  # a pipe's end: how far it runs on, and how far down it turns back


def grips(t):
    """The pipe grips in the ramp's lanes, each a line of points: along the lane a hand's width off
    the wall, turned down and back at both ends, to the wall or to a post of its own; and the
    posts and the brackets that hold them."""
    out = []
    for g in t["grips"]:
        s0, s1 = g["s"]
        u, way, inside = g["u"], 1 if s1 > s0 else -1, g["u"] * 0.35 + g["wall"] * 0.65
        z = lambda s, u=u: (level(t, s, u) or level(t, _near(t, s, u), u)) + HOLD  # noqa: E731
        bend = [s for p in t["plates"] for s in p["s"] if min(s0, s1) + 0.3 < s < max(s0, s1) - 0.3]
        inner = sorted({s for s in bend if _reaches(t, s, u)}, reverse=way < 0)
        run = [(s, u, z(s)) for s in (s0, *inner, s1)]
        ends = []
        for s, back in ((s0, way * OUT), (s1, -way * OUT)):
            h, low = z(s), z(s) - DOWN
            ends.append([(s, u, h), (s, u, low), (s + back, u, low)])
            if g.get("posts"):
                out.append([(s + back, u, h - HOLD - 0.05), (s + back, u, h)])
            else:
                ends[-1].append((s + back, inside, low))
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


def _under(t, d, where):
    """The step (or the floor) under a stair rail, `d` outside the terrace's edge."""
    if d <= 0:
        return floor_level(t, _at(t, d, where)[0])
    return _tread(t, t["stair"]["risers"] - math.ceil(d / t["stair"]["tread"] - 1e-9), where)


def handrails(t):
    """The pipe rails down the stair: the `pipe` as a line of points and its `posts` (foot, head).
    They run on level past the top and the bottom step to a post, and beyond it turn down and
    back to the post."""
    out = []
    for h in t["handrails"]:
        where = ("u", h["u"]) if "u" in h else ("bearing", h["bearing"])
        (d0, d1), (z0, z1), first, last = h["bends"], h["z"], h["posts"][0], h["posts"][-1]

        def rail(d, where=where, d0=d0, d1=d1, z0=z0, z1=z1):
            """The place and height of the pipe `d` outside the edge."""
            return (*_at(t, d, where), z0 + (z1 - z0) * min(max((d - d0) / (d1 - d0), 0), 1))

        a, b = first - OUT, last + OUT
        ends = [(x, y, z - DOWN) for x, y, z in map(rail, (first, a, b, last))]
        pipe = [*ends[:2], rail(a), rail(d0), rail(d1), rail(b), *ends[2:]]
        feet = [*(_under(t, d, where) for d in h["posts"][:-1]), h["ground"]]
        posts = [((*rail(d)[:2], z - 0.05), rail(d)) for d, z in zip(h["posts"], feet, strict=True)]
        out.append({"pipe": pipe, "posts": posts})
    return out


# --- the ground round it -----------------------------------------------------------------------


def opening(t):
    """The outline of the hole in the plaza's ground for the terrace, anticlockwise in (s, u): the
    paving runs LAP in under the stair and the walls and ends at the ramp's foot."""
    st, w = t["stair"], {v["name"]: v for v in walls(t)}
    side, divide, lane, places = (
        w["south side"],
        w["between lanes 1 and 2"],
        t["plates"][0],
        _places(t),
    )
    toe, south = lane["s"][0], side["u"][0] + LAP
    east, first = side["s"][1] - LAP, t["floor"]["edge"] + _off(t, 1) - LAP
    u0, u1 = lane["u"]
    ring = [(east, south), (east, u0), (toe, u0), (toe, u1), (first, u1)]
    ring.append((first, _at(t, _off(t, 1), ("mitre", 0))[1] - LAP))
    turn = math.degrees(LAP / st["radius"])
    ends, begin = [*st["ends"], None], ("mitre", 0)
    for k, end in enumerate(ends, 2):
        off = _off(t, k) - LAP
        last = ("u", st["north"][1] - LAP) if end is None else ("bearing", end + turn)
        a, b = _at(t, off, begin), _at(t, off, last)
        mid = [p for p in places if p[0] == "bearing" and k > 2 and end is None and p[1] < ends[-2]]
        ring += [a, *(_at(t, off, p) for p in mid[2::3]), b]
        begin = last
    rim = [tuple(p) for p in t["floor"]["walls"]]
    theatre = rim[: rim.index(min(rim))]  # along the theatre, to the way into its south arcade
    ring += [(st["strip"][0] + LAP, st["north"][1] - LAP), *theatre, (theatre[-1][0], south)]
    assert divide["s"][1] >= toe - 1e-6  # the paving under this wall's end stays inside it
    return ring
