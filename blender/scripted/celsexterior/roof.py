"""The hipped tile roof round its flat well: the slopes with their hips, valleys and crest, a
crossing roof behind each gable, the eave with gutter, soffit and brackets, and the lowest tiles.
Pure: a part is (label, [(material key, faces), ...], rods).

`eave` is the edge of the tiles as an anticlockwise ring; a slope belongs to each of its sides and
rises by `fall` per metre to the lines it shares with the others. Places on a slope are (a, d): the
distance along the eave from its start and that up the slope in plan.
"""

import math

from facade import blocks, lowroof, masonry, steelwork
from facade.lines import grown
from facade.outline import course
from russhall import slopes


class Roof:
    def __init__(self, plan):
        self.plan, self.ring = plan, [tuple(p) for p in plan["eave"]]
        self.points = {**{f"e{k}": p for k, p in enumerate(self.ring)}, **plan["points"]}
        self.sides = [blocks.side(self.ring, k) for k in range(len(self.ring))]
        self.well = [tuple(plan["points"][n]) for n in plan["well"]]

    def z(self, k, p):
        """The height of the slope over the eave's side `k`."""
        return self.plan["z"] + self.plan["fall"] * self.sides[k][0].reach(p)[1]

    def at(self, k, a, d, over=0.0):
        """A point on that slope, or a little over it."""
        return (*self.sides[k][0].at(a, d), self.plan["z"] + self.plan["fall"] * d + over)

    def notches(self, k):
        """Where a gable stands in this eave: [(a0, a1, depth), ...] along it."""
        line, out = self.sides[k][0], []
        for g in self.plan["gables"]:
            if g["side"] == k:
                a = line.reach(g["at"])[0]
                out.append((a - g["half"], a + g["half"], g["deep"]))
        return sorted(out)

    def slope(self, k):
        """The top of a slope with its notches, from its left foot round."""
        names = self.plan["slopes"][k]
        line = self.sides[k][0]
        ring = [line.reach(self.points[n]) for n in names]
        cut = [p for a, b, d in self.notches(k) for p in ((a, 0.0), (a, d), (b, d), (b, 0.0))]
        return [self.at(k, *p) for p in [ring[0], *cut, *ring[1:]]]


def tops(roof):
    return [roof.slope(k) for k in range(len(roof.ring))]


def body(roof):
    """The roof as one solid, its eave and the walls of its well, and the well's floor."""
    n = roof.plan
    up = tops(roof)
    sides, under = lowroof.body(up, n["foot"])
    crest = max(p[2] for ring in up for p in ring)
    inside = [f for f in sides if max(p[2] for p in f) > crest - 1e-3]
    outside = [f for f in sides if max(p[2] for p in f) <= crest - 1e-3]
    floor = masonry.prism(grown(roof.well, 0.05), n["deck"] - 0.3, n["deck"])
    return [("tile", up), ("frame", [*outside, *under]), ("deck", [*inside, *floor, *rim(roof)])]


def crossing(roof, g):
    """The small roof behind a gable, which runs level into the slope behind it, and the sheet metal
    on its ridge and in its two valleys."""
    k, a = g["side"], roof.sides[g["side"]][0].reach(g["at"])[0]
    fall, z = roof.plan["fall"], g["ridge"]
    tip = (z - roof.plan["z"]) / fall
    front = g["deep"] - 0.05
    half, low = tip - front, 0.06
    line = roof.sides[k][0]

    def at(x, d, h):
        return (*line.at(a + x, d), h)

    head, end = at(0, front, z), at(0, tip, z)
    foot = roof.plan["z"] + fall * front
    left, right = at(-half, front, foot), at(half, front, foot)
    down = [(*p[:2], p[2] - low) for p in (left, right, end)]
    up = [[left, head, end], [head, right, end]]
    rest = [[left, down[0], down[1], right, head], [down[0], left, end, down[2]],
            [right, down[1], down[2], end], [down[0], down[2], down[1]]]  # fmt: skip

    def over(p):
        return z - fall * abs(line.reach(p)[0] - a)

    n = roof.plan["ridge"]
    sheet = folded([[at(x, d, z - fall * abs(x) + n["out"]) for x in (n["wide"], 0.0, -n["wide"])]
                    for d in (front, tip)], n["out"] + 0.03)  # fmt: skip
    return up, rest, sheet + [f for p in (left, right) for f in valley(roof, p, end, k, over)]


def folded(rows, thick):
    """A strip folded along its middle, from its near row of three points to its far one."""
    (a0, a1, a2), (b0, b1, b2) = rows
    up = [[a0, b0, b1, a1], [a1, b1, b2, a2]]
    under, edges = slopes.slab(up, thick)
    return [*up, *under, *edges]


def valley(roof, foot, head, k, other):
    """The sheet metal in a valley from `foot` to `head`: a folded strip that lies on the slope `k`
    and on the one whose height `other` tells."""
    n = roof.plan["valley"]
    length = math.dist(foot[:2], head[:2])
    way = [(b - a) / length for a, b in zip(foot[:2], head[:2], strict=True)]
    right = (way[1], -way[0])
    rows = []
    for p, w in ((foot, n["wide"]), (head, 0.2 * n["wide"])):
        row = []
        for x in (w, 0.0, -w):
            q = p[0] + x * right[0], p[1] + x * right[1]
            row.append((*q, max(roof.z(k, q), other(q)) + n["out"]))
        rows.append(row)
    return folded(rows, n["out"] + 0.03)


def valleys(roof):
    out = []
    for v in roof.plan["valleys"]:
        (k, j), (p, q) = v["slopes"], (roof.points[n] for n in v["line"])
        head = tuple(a + v["to"] * (b - a) for a, b in zip(p, q, strict=True))
        ends = [(*e, roof.z(k, e)) for e in (p, head)]
        out += valley(roof, *ends, k, lambda p, j=j: roof.z(j, p))
    return out


def caps(roof):
    """The round tiles on hips, ridges and crest."""
    n, out = roof.plan["cap"], []
    lines = [(a, b) for a, b in roof.plan["hips"]]
    well = roof.plan["well"]
    lines += list(zip(well, [*well[1:], well[0]], strict=True))
    for a, b in lines:
        ends = []
        for name in (a, b):
            p = roof.points[name]
            on = [k for k, s in enumerate(roof.plan["slopes"]) if name in s]
            ends.append((*p[:2], min(roof.z(k, p) for k in on)))
        out += lowroof.ridge(ends, n["length"], n["radius"], n["high"], n["slim"], 0.0, 4)
    return out


def strips(roof):
    """The pale metal on the slopes just under the crest."""
    n, out = roof.plan["strip"], []
    rows = [grown(roof.well, d) for d in n["from_crest"]]
    names = roof.plan["well"]
    for i, (a, b) in enumerate(zip(names, [*names[1:], names[0]], strict=True)):
        k = next(k for k, s in enumerate(roof.plan["slopes"]) if a in s and b in s)
        j = (i + 1) % len(names)
        ring = (rows[0][i], rows[0][j], rows[1][j], rows[1][i])
        up = [[(*p, roof.z(k, p) + n["out"]) for p in ring]]
        under, edges = slopes.slab(up, n["out"] + 0.03)
        out += [*up, *under, *edges]
    return out


def rim(roof):
    """The upstand round the well that carries the crest's tiles."""
    n = roof.plan["rim"]
    return blocks.loop(roof.well, n)


def feet(roof):
    """The round ends of the lowest tiles."""
    n, out = roof.plan["tiles"], []
    for k, (line, long) in enumerate(roof.sides):
        hips = [f"e{(k + j) % len(roof.ring)}" in {h for h, _ in roof.plan["hips"]} for j in (0, 1)]
        cuts = roof.notches(k)

        def free(s, u, line=line, cuts=cuts):
            a = line.reach((s, u))[0]
            return all(not lo - n["radius"] < a < hi + n["radius"] for lo, hi, _ in cuts)

        out += slopes.tile_ends(line, 0, long, roof.plan["z"], roof.plan["fall"], n, free, hips)
    return out


def eave(roof):
    """Gutter, boards and soffit round the whole roof, stopped at the gables by an upright board."""
    n = roof.plan["profiles"]
    gaps = [(k, a, b) for k in range(len(roof.ring)) for a, b, _ in roof.notches(k)]
    out = {}
    for v in n:
        out.setdefault(v["what"], []).extend(course(roof.ring, v["ring"], gaps))
    end = roof.plan["end"]
    for k, a, b in gaps:
        line = roof.sides[k][0]
        for x, way in ((a, 1), (b, -1)):
            span = sorted((x - 0.02 * way, x + end["thick"] * way))
            out["frame"] += masonry.block(line, span, end["d"], end["z"])
    return out


def beams(roof):
    """The brackets under the soffit, evenly along every straight piece of wall under the eave."""
    n, out, count = roof.plan["beams"], [], len(roof.ring)
    for k, (line, long) in enumerate(roof.sides):
        ends = [roof.ring[k - 1], roof.ring[(k + 2) % count]]
        # round an outer corner they keep to the wall, so that those of two sides do not cross
        lo, hi = (n["corner"] if line.reach(p)[1] > 0 else 0.1 for p in ends)
        stops = [lo, *(x for a, b, _ in roof.notches(k) for x in (a - 0.1, b + 0.1)), long - hi]
        for a, b in zip(stops[::2], stops[1::2], strict=True):
            pieces = max(1, round((b - a) / n["pitch"]))
            for i in range(pieces + 1):
                x = a + i * (b - a) / pieces
                out += masonry.block(line, (x - n["wide"] / 2, x + n["wide"] / 2), n["d"], n["z"])
    return out


def guards(roof):
    """What holds the snow: clips in staggered rows over the walks, and over the terrace a rail on
    brackets of the same shape: ({material key: faces}, the rails' rods)."""
    clips, rails = {}, []
    for v in roof.plan["guards"]:
        k, pitch = v["side"], v["pitch"]
        for row, d in enumerate(v["d"]):
            for a0, a1 in v["spans"]:
                count = int((a1 - a0) / pitch - row % 2 / 2)
                for i in range(count + 1):
                    made = clip(roof, k, a0 + (i + row % 2 / 2) * pitch, d, v)
                    clips.setdefault(v["what"], []).extend(made)
        if "rail" in v:
            (d, over, r), (a0, a1) = v["rail"], v["spans"][0]
            ends = [roof.at(k, a, d, over) for a in (a0 - 0.1, a1 + 0.1)]
            rails += steelwork.rods(ends, "rail", r)
    return clips, rails


def clip(roof, k, a, d, n):
    """A small wedge on the slope `k` with its steep face to the eave."""
    w, h, long = n["wide"] / 2, n["high"], n["long"]
    foot = [roof.at(k, *p, -0.01) for p in ((a - w, d), (a + w, d), (a, d + long))]
    top = roof.at(k, a, d + 0.02, h)
    sides = [[foot[i], foot[(i + 1) % 3], top] for i in range(3)]
    return [*sides, foot[::-1]]


def parts(plan):
    roof = Roof(plan)
    made = dict(body(roof))
    lead = [*valleys(roof), *strips(roof)]
    for g in plan["gables"]:
        up, rest, more = crossing(roof, g)
        made["tile"] = [*made["tile"], *up, *rest]
        lead += more
    ends = slopes.clay(feet(roof))
    clips, rails = guards(roof)
    return [
        ("", list(made.items()), []),
        ("_metal", [("sheet", lead)], []),
        ("_caps", slopes.clay(caps(roof), "tile"), []),
        ("_tile_ends", ends, []),
        ("_eave", list(eave(roof).items()), []),
        ("_brackets", [("frame", beams(roof))], []),
        ("_snow_guards", list(clips.items()), rails),
    ]
