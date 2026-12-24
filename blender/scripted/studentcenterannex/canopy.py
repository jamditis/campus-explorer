"""The canopy of dark glass that leans against the terrace and the Student Center's south-west wing
along the lower walk: two slopes with white bars that meet at a hip, a front of dark panes between
white posts, a white kerb above and a white ledge at the wing. Pure; `parts` as in
panzercenter/front.py; the numbers are in canopy.json and places are (s, u) in the Student Center's
frame."""

import math

from facade import blocks
from facade.mass import extruded


def _beam(p, q, wide, low, high):
    """A closed straight bar from p to q, `wide` across, from `low` to `high` over the two."""
    n = math.dist(p[:2], q[:2])
    x, y = (p[1] - q[1]) / n * wide / 2, (q[0] - p[0]) / n * wide / 2
    a, b = (
        [
            (v[0] - x, v[1] - y, v[2] + low),
            (v[0] + x, v[1] + y, v[2] + low),
            (v[0] + x, v[1] + y, v[2] + high),
            (v[0] - x, v[1] - y, v[2] + high),
        ]
        for v in (p, q)
    )
    return [a[::-1], b, *([a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]] for i in range(4))]


def _prism(tops, foot):
    """A closed upright solid under a flat slope, its corners anticlockwise from above."""
    low, n = [(*q[:2], foot) for q in tops], len(tops)
    sides = [[low[i], low[(i + 1) % n], tops[(i + 1) % n], tops[i]] for i in range(n)]
    return [low[::-1], tops, *sides]


class Slope:
    """A slope over a straight eave: places on it are (a, d), along the eave and up from it."""

    def __init__(self, at, way, eave, rise):
        self.at, self.way, self.eave, self.rise = at, way, eave, rise

    def __call__(self, a, d, z=None):
        (s, u), (x, y) = self.at, self.way
        high = self.eave + self.rise * d if z is None else z
        return s + a * x - d * y, u + a * y + d * x, high


def _slopes(p):
    """The slope along the way to the Annex and the one along the wing, from the hip's foot."""
    turn = math.radians(p["turn"])
    way = (math.cos(turn), math.sin(turn))
    (s, u), long = p["hip"], p["west"]["long"]
    west = Slope((s - long * way[0], u - long * way[1]), way, p["eave"], p["rise"])
    return west, Slope((s, u), (1.0, 0.0), p["eave"], p["rise"])


def _rows(ends, pitch, first):
    out = []
    while first < ends[1]:
        if first > ends[0]:
            out.append(first)
        first += pitch
    return out


def _front(slope, ends, posts, p, lift=0.0):
    """What stands under an eave: posts in a row, the eave's beam and the kerb on the walk. `lift`
    keeps the two fronts' beams out of one plane where they cross."""
    f, out = p["front"], []
    for a in posts:
        s, u, _ = slope(a, 0.0)
        w, d = f["post"] / 2, f["proud"]
        x, y = slope.way
        foot = [(s + i * x * w + j * y, u + i * y * w - j * x)
                for i, j in ((-1, d), (1, d), (1, -0.02), (-1, -0.02))]  # fmt: skip
        out += [*blocks.shell(foot, p["foot"] + 0.01, p["eave"] - 0.05)["wall"]]
        out.append([(*v, p["eave"] - 0.05) for v in foot])
    for (low, high), wide in ((f["beam"], f["broad"]), (f["kerb"], f["broad"] + 0.06)):
        a, b = (slope(v, 0.0, 0.0) for v in ends)
        out += _beam(a, b, wide, low + lift, high + lift)
    return out


def parts(p):
    west, east = _slopes(p)
    g, long, deep = p["bars"], p["west"]["long"], p["west"]["deep"]
    lean = math.tan(
        math.radians(p["turn"]) / 2
    )  # how far the hip runs along an eave, by the way up
    wing, end, near = (p["east"][k] for k in ("wing", "end", "deep"))
    slant = math.tan(math.radians(p["turn"]))

    def reach(a):  # how far up the east slope goes: to the terrace's kerb, or to the wing's ledge
        return near if a > wing else deep + slant * (a + lean * deep)

    glass = _prism([west(0, 0), west(long, 0), west(long + lean * deep, deep), west(0, deep)],
                   p["foot"])  # fmt: skip
    glass += _prism([east(0, 0), east(wing, 0), east(wing, reach(wing)), east(-lean * deep, deep)],
                    p["foot"])  # fmt: skip
    glass += _prism([east(wing, 0), east(end, 0), east(end, near), east(wing, near)], p["foot"])

    low, high = -0.03, g["high"]
    rows = _rows((0.05, long - 0.3), g["pitch"], p["west"]["first"])
    more = _rows((0.3, end - 0.3), g["pitch"], p["east"]["first"])
    white = []
    for a in rows:
        white += _beam(west(a, 0.0), west(a, deep), g["wide"], low, high)
    for a in more:
        if not p["east"]["strip"][0] - 0.1 < a < p["east"]["strip"][1] + 0.1:
            white += _beam(east(a, 0.0), east(a, reach(a)), g["wide"], low, high)
    white += _beam(east(0, 0), east(-lean * deep, deep), g["broad"], low, high + 0.02)
    for (a0, a1), d0, d1 in (
        (p["east"]["strip"], 0.0, p["east"]["turns"]),
        (p["east"]["narrow"], p["east"]["turns"], reach(p["east"]["narrow"][0])),
    ):  # the broad strip of white sheet up to the kerb
        white += _beam(
            east((a0 + a1) / 2, d0), east((a0 + a1) / 2, d1), a1 - a0, low - 0.01, high + 0.03
        )
    for d in g["rows"]:
        if d < deep - 0.2:
            white += _beam(west(-0.04, d), west(long + lean * d, d), g["thin"], low, high - 0.02)
        start = max(-lean * d, (d - deep) / slant - lean * deep)
        stop = end - 0.1 if d < near - 0.1 else p["east"]["strip"][0] + 0.05
        if stop - start > 0.5:
            white += _beam(east(start, d), east(stop, d), g["thin"], low, high - 0.02)
    kerb = p["kerb"]
    white += _beam(west(-0.05, deep), west(long + lean * deep, deep), kerb["wide"], *kerb["z"])
    white += _beam(
        east(-lean * deep, deep), east(wing + 0.05, reach(wing)), kerb["wide"], *kerb["z"]
    )
    for n in (p["ledge"], p["steps"]):
        sides, caps = extruded(n["section"], n["s"])
        white += [*sides, *caps]
    a, e = east(end, 0.0), p["gable"]  # the open end, framed in white
    white += _beam(a, east(end, near + 0.05), e["wide"], *e["edge"])
    white += _beam(east(end, 0.1, 0.0), east(end, near + 0.05, 0.0), e["wide"] - 0.04, *e["tie"])
    front = _front(west, (-0.06, long), [*rows, long - 0.04], p, 0.015)
    front += _front(east, (0.0, end + 0.055), [*more, end], p)
    return [("", [("glass", glass), ("white", white), ("white", front)], [])]
