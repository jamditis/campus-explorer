"""The drives that a look names at its house, each where somebody saw it:

"drive": {"side": "left", "wide": 2.8, "out": 0.4, "to": 0.9, "mat": "concrete"}

`side`: left or right of the house seen from the street, or front, a drive to a garage in the front
wall at the share `at`. `out`: metres from the wall. `to`: the share of the side that the drive
reaches back, or the id of the garage where it ends. `mat`: asphalt, concrete, gravel or brick.
"drive": "" says that the house has none. With the word no other asphalt lies before the house: the
scan takes the shade of a tree for a drive, and the way to a garage found by a rule (strips.py)
can cross a lawn. Pure."""

WORDS = {"side", "wide", "out", "at", "to", "mat"}
MATS = {  # what a drive is of; asphalt is the ground's own "yard"
    "concrete": ("concrete", "drive_concrete", "#b5b0a5"),
    "gravel": ("concrete", "drive_gravel", "#a59c8b"),
    "brick": ("brick", "drive_brick", "#8f5a48"),
}
FAR = 45.0  # metres from a house to its street at most
COURT = 5.0  # metres before a garage that stands beside the drive's line


def check(name, row):
    if row == "":
        return
    if not isinstance(row, dict) or set(row) - WORDS:
        raise ValueError(f"{name}: `drive` cannot read {row!r}")
    if row.get("side", "right") not in ("left", "right", "front"):
        raise ValueError(f"{name}: no side {row['side']!r} for a drive")
    if row.get("mat", "asphalt") not in ("asphalt", *MATS):
        raise ValueError(f"{name}: no drive of {row['mat']!r}: asphalt, {', '.join(MATS)}")


def plan(ring, way, row, road, garage=None):
    """(the drive or None, the ground before the house up to the street, on which no other asphalt
    lies). `ring`: the walls, `way`: where the front looks, `garage`: the ring of the garage."""
    from shapely.geometry import LineString, Point, Polygon  # only here: looks.py is without it
    from shapely.ops import unary_union

    n, u = way, (-way[1], way[0])  # u: to the right, seen from outside
    span = lambda r, v: (min(q), max(q)) if (q := [a * v[0] + b * v[1] for a, b in r]) else None  # noqa: E731
    lo, hi = span(ring, u)
    back, front = span(ring, n)

    def bar(s, t, f, g):
        return Polygon([(u[0] * a + n[0] * b, u[1] * a + n[1] * b)
                        for a, b in ((s, f), (t, f), (t, g), (s, g))])  # fmt: skip

    def street(s):
        """How far the street is before the front, in line with `s`."""
        foot = (u[0] * s + n[0] * front, u[1] * s + n[1] * front)
        ray = LineString([foot, (foot[0] + n[0] * FAR, foot[1] + n[1] * FAR)])
        cut = ray.intersection(road)
        return None if cut.is_empty else front + Point(foot).distance(cut)

    end = street((lo + hi) / 2)
    before = bar(lo, hi, front - 0.3, end + 0.5) if end else Polygon()
    if row == "":
        return None, before
    wide, out = row.get("wide", 2.8), row.get("out", 0.4)
    side = row.get("side", "right")
    if side == "front":
        c = lo + (hi - lo) * row.get("at", 0.5)
        s, start = (c - wide / 2, c + wide / 2), front - 0.3
    else:
        s = (hi + out, hi + out + wide) if side == "right" else (lo - out - wide, lo - out)
        to = row.get("to", 1.0)
        start = front - (0 if isinstance(to, str) else to) * (front - back)
    end = street((s[0] + s[1]) / 2)
    if end is None:
        return None, before
    court = Polygon()
    if garage is not None:
        a, b = span(garage, u)
        start = span(garage, n)[1]
        if a < s[0] or b > s[1]:  # it stands beside the drive's line: a court before its doors
            court = bar(min(a, s[0]), max(b, s[1]), start, start + COURT)
    return unary_union([bar(*s, start - 0.05, end + 0.5), court]), before


def rows(buildings, table, way, road, shape):
    """[(drive or None, ground before the house, mat)] of all looks that have the word. `way(b)`:
    where a front looks; `shape(b)`: the outline of a building as it is drawn."""
    out, by_id = [], {b["id"]: b for b in buildings}
    for b in buildings:
        row = (table.get(b["id"]) or {}).get("drive")
        if row is None:
            continue
        ring = whole(shape(b))
        to = row.get("to") if row else None
        if isinstance(to, str) and to not in by_id:
            continue  # its garage is not in this window
        garage = whole(shape(by_id[to])) if isinstance(to, str) else None
        out.append((*plan(ring, way(b), row, road, garage), row and row.get("mat", "asphalt")))
    return out


def whole(shape):
    return list(max(getattr(shape, "geoms", [shape]), key=lambda g: g.area).exterior.coords)


def lay(d, rows, walls):
    """Lays the drives into the surfaces `d` and takes other asphalt from before those houses."""
    from shapely.ops import unary_union

    built = unary_union(walls)
    hard = unary_union([d["road"], d["pave"], d["lot"]])
    drives = unary_union([q for q, _, _ in rows if q is not None]).difference(built)
    bare = common(unary_union([f for _, f, _ in rows]).difference(drives), d["yard"])
    new = common(drives, d["lawn"])
    d["yard"] = d["yard"].difference(bare) | new
    d["lawn"] = (d["lawn"].difference(new) | bare).difference(hard)


def common(a, b):
    """What `a` and `b` share. GEOS stops where an empty `a` meets areas with stray lines in `b`."""
    return a if a.is_empty else a.intersection(b)


def kinds(rows):
    """{mat: area} of the drives that are not of asphalt."""
    out = {}
    for q, _, mat in rows:
        if q is not None and mat in MATS:
            out[mat] = out[mat].union(q) if mat in out else q
    return out
