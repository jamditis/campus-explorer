"""The long tiled roofs of Cole Hall: their faces as one closed body, tile ends along the eaves,
round caps on ridges and hips, metal in the valleys, snow guards and the wings' flat decks.

Pure: everything is worked out for the half where s grows, as points (a, u, z) with `a` counted
from the hall's middle, and mirrored; faces are rings of (s, u, z) that look out.
"""

import math

from facade import lowroof

from . import rake, roofs


def both(faces):
    """Faces of the eastern half and their mirror images in the western one, in (s, u, z)."""
    m = roofs.MIDDLE
    east = [[(m + a, u, z) for a, u, z in ring] for ring in faces]
    return east + [[(m - a, u, z) for a, u, z in reversed(ring)] for ring in faces]


def level(name, h):
    """Where a plane has the height `h`: the value of `a` or of `u`."""
    _, way = roofs.FALL[name]
    return way * (h - roofs.ROOFS["planes"][name]) / roofs.ROOFS["slope"]


def lines(back):
    """Where each plane comes down to its eave, `back` metres before the gutter's lip."""
    h = roofs.ROOFS["eave_line"] + back * roofs.ROOFS["slope"]
    names = ("south", "north", "gable", "outer", "inner", "hip", "leg", "foot")
    return {name: level(name, h) for name in names}


def knots():
    """The places (a, u) where ridges, hips and valleys meet over the eaves."""
    p, k, deck = roofs.ROOFS["planes"], roofs.ROOFS["slope"], roofs.ROOFS["deck"]
    u, _ = roofs.ridge()
    leg, h = (p["outer"] - p["leg"]) / (2 * k), (p["outer"] + p["leg"]) / 2
    west, east = level("inner", deck), level("outer", deck)
    south, north = level("south", deck), level("hip", deck)
    return {
        "bar": (0.0, u),
        "bar end": ((p["south"] - p["inner"]) / k + u, u),
        "green": (0.0, level("north", p["gable"])),
        "front": (0.0, level("south", p["front"])),
        "leg": (leg, level("south", h)),
        "leg end": (leg, level("foot", h)),
        "deck": [(west, south), (east, south), (east, north), (west, north)],
    }


def _corners(v):
    """The eave's corners (a, u) from the tower round the wing to the Alumni Green wing's front."""
    return [
        (v["leg"], v["south"]), (v["leg"], v["foot"]), (v["outer"], v["foot"]),
        (v["outer"], v["hip"]), (v["inner"], v["hip"]), (v["inner"], v["north"]),
        (v["gable"], v["north"]),
    ]  # fmt: skip


def faces(c):
    """[(plane, ring of (a, u)), ...] of the eastern half. Two roofs run on to where the wall of
    their front stands; beside the block toward the Green the rest of the eave is `rake`'s."""
    k, v, t, ends = knots(), lines(roofs.ROOFS["edge"]), c["tower"], roofs.ROOFS["ends"]
    r = c["rake"]
    sw, se, ne, nw = k["deck"]
    leg0, leg1, out0, out1, in0, in1, gable = _corners(v)
    valley = (t["out"], k["front"][1] - t["out"])
    return [
        ("south", [k["bar"], k["front"], valley, (t["out"], v["south"]), leg0, k["leg"], se, sw,
                   k["bar end"]]),
        ("north", [k["green"], k["bar"], k["bar end"], in1, gable]),
        ("gable", [k["green"], gable, (v["gable"], r["back"]), (r["white"], r["back"]),
                   (r["in"], r["back"]), (r["in"], ends["gable"]), (0.0, ends["gable"])]),
        ("front", [k["front"], (0.0, ends["front"]), (t["in"], ends["front"]),
                   (t["in"], t["back"]), (t["out"], t["back"]), valley]),
        ("inner", [in1, k["bar end"], sw, nw, in0]),
        ("hip", [in0, nw, ne, out1]),
        ("outer", [se, k["leg"], k["leg end"], out0, out1, ne]),
        ("leg", [leg0, leg1, k["leg end"], k["leg"]]),
        ("foot", [leg1, out0, k["leg end"]]),
        ("deck", k["deck"]),
    ]  # fmt: skip


def rise(name, a, u):
    return roofs.ROOFS["deck"] if name == "deck" else roofs.plane(name, a, u)


def body(c):
    """The roofs as one closed body: tiles, decks, and what closes them below."""
    rings = [(n, [(a, u, rise(n, a, u)) for a, u in ring]) for n, ring in faces(c)]
    tiles = both([r for n, r in rings if n != "deck"])
    decks = both([r for n, r in rings if n == "deck"])
    sides, under = lowroof.body([*tiles, *decks], c["under"])
    made = {"tile": tiles, "deck": decks, "wood": sides, "shade": under}
    white = [f for f in sides if _white(f, c["rake"])]
    made |= {"wood": [f for f in sides if f not in white], "wall": white}
    for key, more in rake.end(c["rake"], lines(roofs.ROOFS["edge"])["gable"]).items():
        made[key] = [*made.get(key, []), *both(more)]
    return made


def _white(face, r):
    """Whether a side of the roof is the plastered end of the eave behind the open rake."""
    far = max(abs(s - roofs.MIDDLE) for s, _, _ in face)
    return far < r["white"] + 0.001 and all(abs(u - r["back"]) < 1e-6 for _, u, _ in face)


def eaves(c):
    """The tiles' lower edges, from the tower to the Green: [((a, u), (a, u), way out), ...]"""
    v = lines(roofs.ROOFS["edge"])
    at = [(c["tower"]["out"], v["south"]), *_corners(v), (v["gable"], roofs.ROOFS["ends"]["gable"])]
    ways = [((q[1] - p[1]), (p[0] - q[0])) for p, q in zip(at, at[1:], strict=False)]
    lengths = [math.hypot(*w) for w in ways]
    return [
        (p, q, (x / n, y / n)) for p, q, (x, y), n in zip(at, at[1:], ways, lengths, strict=False)
    ]


def tile_ends(c):
    """A round tile end at every wave of the eaves."""
    t, k, out = c["tile"], roofs.ROOFS["slope"], []
    z = roofs.ROOFS["eave_line"] + roofs.ROOFS["edge"] * k - t["low"]
    for (a0, u0), (a1, u1), (x, y) in eaves(c):
        n = round(math.dist((a0, u0), (a1, u1)) / t["pitch"])
        at = [(i + 0.5) / n for i in range(n)]
        points = [(a0 + (a1 - a0) * f - 0.005 * x, u0 + (u1 - u0) * f - 0.005 * y, z) for f in at]
        out += lowroof.row(points, [(x, y)] * n, k, t["reach"], t["radius"], t["low"])
    return out


def ridges():
    """The lines under round caps, from their low ends: [[(a, u, z), ...], ...]. The two on the
    hall's middle come last."""
    k, v, ends = knots(), lines(roofs.ROOFS["edge"]), roofs.ROOFS["ends"]
    _, se, ne, nw = k["deck"]
    leg1, out0, out1, in0 = _corners(v)[1:5]

    def at(name, p):
        return (*p, rise(name, *p))

    half = [
        [at("foot", leg1), at("foot", k["leg end"])],
        [at("foot", out0), at("foot", k["leg end"])],
        [at("outer", k["leg end"]), at("outer", k["leg"])],
        [at("outer", k["leg"]), at("outer", se)],
        [at("outer", out1), at("outer", ne)],
        [at("inner", in0), at("inner", nw)],
        [at("south", (2.4, k["bar"][1])), at("south", k["bar end"])],
    ]
    middle = [
        [at("gable", (0.0, ends["gable"])), at("gable", k["green"])],
        [at("front", (0.0, ends["front"])), at("front", k["front"])],
    ]
    return half, middle


def caps(c):
    """Round tiles over ridges and hips: [(skin, rest, end), ...] of the half and of the middle."""
    p = c["cap"]

    def row(line):
        return lowroof.ridge(line, p["length"], p["radius"], p["high"], parts=p["parts"])

    half, middle = ridges()
    return [t for r in half for t in row(r)], [t for r in middle for t in row(r)]


def valleys(c):
    """The metal in the valleys: a strip folded along the line where two faces meet."""
    k, v, w = knots(), lines(roofs.ROOFS["edge"]), c["valley"]
    corner, (x, d) = _corners(v), (w["wide"], w["thick"])
    t = (c["tower"]["out"], k["front"][1] - c["tower"]["out"])
    # each from its low end, with the plane on its left and the one on its right on the way up
    rows = [
        (corner[0], k["leg"], "south", "leg"),
        (corner[5], k["bar end"], "inner", "north"),
        (corner[6], k["green"], "north", "gable"),
        (t, k["front"], "south", "front"),
    ]
    out = []
    for p, q, left, right in rows:
        n = math.dist(p, q)
        f = 1 - w["short"] / n  # ends under the round caps, without coming out on their far side
        q = p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f
        n *= f
        a, b = (p[1] - q[1]) / n * x, (q[0] - p[0]) / n * x  # to the left in plan
        ring = [
            (-1, right, d),
            (0, right, d),
            (1, left, d),
            (1, left, -d),
            (0, left, -d),
            (-1, right, -d),
        ]
        rows_ = [
            [
                (e[0] + f * a, e[1] + f * b, rise(n_, e[0] + f * a, e[1] + f * b) + h)
                for f, n_, h in ring
            ]
            for e in (p, q)
        ]
        out += lowroof.tube(rows_)
    return out


def guards(c):
    """The snow guards: three rails in brackets along every eave, short of hips and valleys.
    (rails [(foot, head), ...], brackets [faces, ...])"""
    g, k, edge = c["guard"], roofs.ROOFS["slope"], roofs.ROOFS["edge"]
    rails, brackets, runs = [], [], eaves(c)
    for i, (p, q, (x, y)) in enumerate(runs):
        n = math.dist(p, q)
        t = ((q[0] - p[0]) / n, (q[1] - p[1]) / n)
        turns = []
        for j in (i - 1, i + 1):
            if 0 <= j < len(runs):
                m = runs[j][2]
                turns.append((t[0] * m[0] + t[1] * m[1]) * (1 if j > i else -1))
            else:
                turns.append(None)
        # a hip cuts the row short, a valley lets it run on to the other row
        far = g["in"][1] - edge
        start, stop = (
            0.35 if turn is None else far + g["clear"] if turn > 0 else -far + 0.12
            for turn in turns
        )
        a0, a1 = start, n - stop

        def at(a, inside, over, p=p, t=t, x=x, y=y):
            back = inside - edge
            z = roofs.ROOFS["eave_line"] + inside * k + over
            return p[0] + a * t[0] - back * x, p[1] + a * t[1] - back * y, z

        for inside, over in zip(g["in"], g["over"], strict=True):
            rails.append((at(a0, inside, over), at(a1, inside, over)))
        m = max(1, round((a1 - a0 - 0.3) / g["bracket"]))
        lo, hi, top = g["in"][0] - 0.025, g["in"][-1] + 0.03, g["over"][-1] + 0.022
        ring = [(lo, -0.02), (hi, top), (hi, -0.02)]
        for j in range(m + 1):
            a = a0 + 0.15 + (a1 - a0 - 0.3) * j / m
            sides = [[at(a + e, i_, o) for i_, o in ring] for e in (-0.012, 0.012)]
            brackets += lowroof.tube(sides)
    return rails, brackets


def deck_border(c):
    """The flat metal border round a wing's deck."""
    d, k = c["deck"], knots()["deck"]
    z, inner = roofs.ROOFS["deck"], []
    (a0, u0), (a1, u1), b = k[0], k[2], d["border"]
    ring = [(0.05, -0.06), (0.05, d["tall"]), (-b, d["tall"]), (-b, -0.02)]
    corners = [((a0, u0), (-1, -1)), ((a1, u0), (1, -1)), ((a1, u1), (1, 1)), ((a0, u1), (-1, 1))]
    for (a, u), (x, y) in corners:
        inner.append([(a + o * x, u + o * y, z + h) for o, h in ring])
    n = len(ring)
    return [
        [p[j], q[j], q[(j + 1) % n], p[(j + 1) % n]]
        for p, q in zip(inner, [*inner[1:], inner[0]], strict=True)
        for j in range(n)
    ]


def parts(c):
    """[(label, [(material key, faces), ...], rods), ...]"""
    m, main = roofs.MIDDLE, body(c)
    ends_, (half, middle) = tile_ends(c), caps(c)

    def tiles(pairs, on_middle=()):
        """The skins of round tiles, and what closes them."""
        shift = [[[(m + a, u, z) for a, u, z in f] for f in fs] for fs in on_middle]
        skins, rest = zip(*[(t[0], [*t[1], t[2]]) for t in pairs], strict=True)
        return [both([f for fs in s for f in fs]) for s in (skins, rest)], shift

    (round_, closing), _ = tiles(ends_)
    (cap_round, cap_rest), (more_round, more_rest) = tiles(
        half, ([f for t in middle for f in t[0]], [f for t in middle for f in [*t[1], t[2]]])
    )
    rails, brackets = guards(c)
    rods = [
        ("rail", c["guard"]["rail"], (m + w * p[0], *p[1:]), (m + w * q[0], *q[1:]))
        for p, q in rails
        for w in (1, -1)
    ]
    return [
        (
            "_roof",
            [*main.items(), ("valley", both(valleys(c))), ("copper", both(deck_border(c)))],
            [],
        ),
        ("_eave_tiles", [("round clay", round_), ("clay", closing)], []),
        (
            "_ridge_tiles",
            [("round cap", cap_round + more_round), ("cap", cap_rest + more_rest)],
            [],
        ),
        ("_snow_guards", [("clamp", both(brackets))], rods),
    ]
