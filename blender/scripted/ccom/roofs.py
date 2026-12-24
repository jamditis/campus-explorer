"""The tiled roofs of the College round their flat middle: planes at one pitch whose crest is the
top of a white wall round the flat roof, hips and valleys where they meet, the hipped bay to the
east, gutters and boards along the eaves, cap tiles, snow guards. Pure."""

import math

from facade import blocks, lowroof
from facade.lines import Line

TILE = {"pitch": 0.2115, "radius": 0.082, "low": 0.02, "reach": 0.36}
CAP = {"length": 0.42, "radius": 0.115, "high": 0.12, "parts": 3}


def closed(tops, z):
    """The sides and the underside at the level `z` of a roof."""
    return lowroof.body(tops, z)


def slab(tops, thick):
    """The sides and the underside of a roof as thick everywhere as it says."""
    down = [[(s, u, z - thick) for s, u, z in ring] for ring in tops]
    count = {}
    for ring in tops:
        for p, q in zip(ring, [*ring[1:], ring[0]], strict=True):
            if count.pop((q, p), None) is None:
                count[p, q] = True
    sides = [[(*p[:2], p[2] - thick), (*q[:2], q[2] - thick), q, p] for p, q in count]
    return sides, [ring[::-1] for ring in down]


def gutter(lip, z0, z1, wide=0.17, t=0.014):
    """The profile of a gutter with a bent front whose lip lies `lip` out."""
    back = lip - wide
    out = [(back, z0 + 0.02), (back + 0.02, z0), (lip - 0.05, z0), (lip, z0 + 0.06), (lip, z1)]
    out += [(lip - t, z1), (lip - t, z0 + 0.06 + t / 2), (lip - 0.05 - t / 2, z0 + t)]
    return [
        *out,
        (back + 0.02 + t / 2, z0 + t),
        (back + t, z0 + 0.02 + t / 2),
        (back + t, z1),
        (back, z1),
    ]


def put(tile, clay, dark):
    """Add a tile's faces to the clay and what closes it, and its low end to the dark ones."""
    round_, rest, low = tile
    clay += [*round_, *rest]
    dark.append(low)


class Outline:
    """The corners of the roofs in plan and the height of a point on each."""

    def __init__(self, plan):
        self.plan, self.lip = plan, plan["lips"]
        self.run = (plan["crest"] - plan["eave"]) / plan["pitch"]

    def corners(self):
        """The places where eaves, hips, valleys and crests end: {name: (s, u, z)}."""
        n, r, p, bay = self.lip, self.run, self.plan, self.plan["bay"]
        low, high, (mid, top) = p["eave"], p["crest"], bay["ridge"]
        east = n["east"] - r
        meet = n["east"] - (top - low) / p["pitch"]  # where the bay's ridge meets the east slope
        return {
            "nw": (n["north"], n["west"], low), "NW": (n["north"] + r, n["west"] + r, high),
            "ne": (n["north"], p["north_end"], low), "NE": (n["north"] + r, p["north_end"], high),
            "sw": (n["south"], n["west"], low), "SW": (n["south"] - r, n["west"] + r, high),
            "sv": (n["south"], n["court"], low), "SV": (n["south"] - r, n["court"] + r, high),
            "cw": (n["south_east"], n["court"], low),
            "CW": (n["south_east"] - r, n["court"] + r, high),
            "ce": (n["south_east"], n["east_south"], low),
            "CE": (n["south_east"] - r, n["east_south"] - r, high),
            "vs": (n["corner"], n["east_south"], low),
            "VS": (n["corner"] - r, n["east_south"] - r, high),
            "es": (n["corner"], n["east"], low), "ES": (n["corner"] - r, east, high),
            "ev": (bay["south"], n["east"], low), "EV": (mid, meet, top), "EN": (mid, east, high),
            "bs": (bay["south"], bay["east"], low), "bn": (bay["north"], bay["east"], low),
            "BE": (mid, bay["hip"], top), "BW": (mid, east, top), "bw": (bay["north"], east, low),
        }  # fmt: skip

    SLOPES = (
        ("nw", "NW", "NE", "ne"),
        ("nw", "sw", "SW", "NW"),
        ("sw", "sv", "SV", "SW"),
        ("sv", "cw", "CW", "SV"),
        ("cw", "ce", "CE", "CW"),
        ("ce", "vs", "VS", "CE"),
        ("vs", "es", "ES", "VS"),
        ("es", "ev", "EV", "EN", "ES"),
        ("ev", "bs", "BE", "EV"),
        ("bs", "bn", "BE"),
        ("bn", "bw", "BW", "EV", "BE"),
    )

    def slopes(self):
        c = self.corners()
        return [[c[k] for k in ring] for ring in self.SLOPES]

    def hips(self):
        """The lines under cap tiles, each from its low end."""
        c = self.corners()
        pairs = ("nw", "NW"), ("sw", "SW"), ("cw", "CW"), ("ce", "CE"), ("es", "ES")
        pairs += ("bs", "BE"), ("bn", "BE"), ("EV", "BE")
        return [(c[a], c[b]) for a, b in pairs]

    def crests(self):
        """The top edges beside the flat roof."""
        c = self.corners()
        names = ("NE", "NW", "SW", "SV", None, "CW", "CE", "VS", "ES", "EN")
        pairs = zip(names, names[1:], strict=False)
        return [(c[a], c[b]) for a, b in pairs if a and b]

    def eaves(self):
        """The paths of the eaves to the right as seen from outside: [[(s, u), ...]]. The second
        begins inside the entrance gable."""
        c = {k: v[:2] for k, v in self.corners().items()}
        west = self.lip["west"]
        names = ("sw", "sv", "cw", "ce", "vs", "es", "ev", "bs", "bn", "bw")
        first = [c["ne"], c["nw"], (self.plan["tower"], west)]
        return [first, [(self.plan["gable"], west), *(c[k] for k in names)]]

    def gutters(self):
        """The same for the gutters: beside the entrance gable theirs turns in to the wall."""
        first, (_, *rest) = self.eaves()
        end = self.plan["turn"]
        return [first, [(end, 3.3), (end, self.lip["west"]), *rest]]


def _body(o):
    """The slopes and their closed body. Its underside is the white ceiling of the lobby."""
    p, tops = o.plan, o.slopes()
    sides, under = closed(tops, p["foot"])
    white = [r for r in sides if max(q[2] for q in r) > p["eave"] + 0.5]
    dark = [r for r in sides if max(q[2] for q in r) <= p["eave"] + 0.5]
    return [("tile", tops), ("wall", white), ("frame", dark), ("wall", under)]


def _flat(o):
    """The flat roof in the middle, with a low parapet where no slope bounds it."""
    p, c = o.plan, o.corners()
    (s1, u), (s0, _) = p["flat"]["low"]
    ring = [c[k][:2] for k in ("NW", "SW", "SV")]
    ring += [(c["CW"][0], c["CW"][1]), *(c[k][:2] for k in ("CE", "VS", "ES"))]
    ring += [(s1, c["ES"][1]), (s1, u), (s0, u), (s0, c["NE"][1]), c["NE"][:2]]
    faces = blocks.shell(ring, p["foot"], p["deck"])
    z0, z1 = p["foot"] - 0.25, p["flat"]["parapet"]  # it covers the shell's top
    path = [(s1, c["bw"][1] - 0.03), (s1, u), (s0, u), (s0, c["NE"][1] - 0.4)]
    low = blocks.strip(path, [(-0.25, z0), (0.02, z0), (0.02, z1), (-0.25, z1)])
    return [("deck", faces["dark"]), ("wall", faces["wall"] + low)]


def _longer(path, more):
    """A path whose two ends reach `more` further, so that what runs along it does not end flush."""
    (a, b), (y, z) = path[:2], path[-2:]
    way = math.dist(a, b), math.dist(y, z)
    first = tuple(p + (p - q) * more / way[0] for p, q in zip(a, b, strict=True))
    last = tuple(q + (q - p) * more / way[1] for p, q in zip(y, z, strict=True))
    return [first, *path[1:-1], last]


def _eaves(o):
    """Gutters, boards and soffits along every eave, and the trim on the west and north walls."""
    n, out = o.plan["eaves"], []
    (d1, a0, a1), (d2, b0, b1) = n["boards"]
    inner, wall = n["wall"]
    box = [(inner, wall), (d2 - 0.034, b0 + 0.01), (d2 - 0.034, a1), (inner, a1)]
    flat = [
        (d2 - 0.04, a0 + 0.012),
        (d1 - 0.034, a0 + 0.012),
        (d1 - 0.034, a1 - 0.01),
        (d2 - 0.04, a1 - 0.01),
    ]
    boards = [
        [(d - 0.035, z0), (d, z0), (d, z1), (d - 0.035, z1)]
        for d, z0, z1 in ((d1, a0, a1), (d2, b0, b1))
    ]
    z = o.plan["foot"]  # under the gutter and in the gap behind it the roof's white body is dark
    under = [
        (
            "soffit",
            [(d1 - 0.01, z - 0.02), (-0.13, z - 0.02), (-0.13, z + 0.01), (d1 - 0.01, z + 0.01)],
        ),
        ("frame", [(-0.13, z - 0.02), (0.015, z - 0.02), (0.015, z + 0.02), (-0.13, z + 0.02)]),
    ]
    pipe = gutter(0.02, *n["gutter"])
    for path in o.eaves():
        out.append(("soffit", blocks.strip(_longer(path, -0.02), box)))
        out.append(("soffit", blocks.strip(_longer(path, -0.04), flat)))
        out += [(key, blocks.strip(_longer(path, -0.03), ring)) for key, ring in under]
        out += [("frame", blocks.strip(_longer(path, 0.02), ring)) for ring in boards]
    out += [("frame", blocks.strip(_longer(path, 0.04), pipe)) for path in o.gutters()]
    return out


def _tiles(o):
    clay, dark, p = [], [], o.plan
    for path in o.eaves():
        for a, b in zip(path, path[1:], strict=False):
            if a[0] == p["gable"]:
                a = (p["turn"], a[1])
            line = Line(a, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))
            pitch = p["pitch"]
            row = lowroof.ends(
                line, 0.05, math.dist(a, b) - 0.05, 0.03, p["eave"], pitch, TILE, tongues=True
            )
            for tile in row:
                put(tile, clay, dark)
    for low, high in o.hips():
        for tile in lowroof.ridge(
            [low, high], CAP["length"], CAP["radius"], CAP["high"], rise=0.0, parts=3
        ):
            put(tile, clay, clay)
    for a, b in o.crests():
        for tile in lowroof.ridge(
            [a, b], CAP["length"], CAP["radius"], CAP["high"] * 0.8, 0.9, 0.0, 3
        ):
            put(tile, clay, clay)
    return [("tile", clay), ("soffit", dark)]


def _guards(o):
    """Rows of small upright plates low on the slopes that hold the snow."""
    p, faces = o.plan, []
    g, slope = p["guards"], p["pitch"]
    for path in o.eaves():
        for a, b in zip(path[:4], path[1:5], strict=False):
            line, long = (
                Line(a, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))),
                math.dist(a, b),
            )
            for k, up in enumerate(g["rows"]):
                x = 0.5 + up + (k % 2) * g["pitch"] / 2
                # near the tower the rows go on to its wall, elsewhere they stop at a hip or valley
                end = long - (0.3 if b[0] == p["tower"] else up + 0.4)
                while x < end:
                    s = line.at(x, up)[0]
                    if not (abs(line.into[1]) > 0.5 and -7.0 < s < 4.9 + -1.05 * up):
                        faces += guard(line, x, up, p["eave"] + slope * up, slope, g)
                    x += g["pitch"]
    return [("frame", faces)]


def guard(line, a, d, z, slope, g):
    w, h, t = g["wide"] / 2, g["high"], g["deep"]
    low = [(*line.at(a + x, d), z - 0.02) for x in (-w, w)]
    top = [(*line.at(a + x, d + 0.02), z + h) for x in (-w * 0.6, w * 0.6)]
    back = [(*line.at(a + x, d + t), z + slope * t - 0.02) for x in (-w, w)]
    return [
        [low[0], low[1], top[1], top[0]], [low[1], back[1], top[1]], [back[0], low[0], top[0]],
        [back[1], back[0], top[0], top[1]], [low[1], low[0], back[0], back[1]],
    ]  # fmt: skip


def parts(plan):
    o = Outline(plan)
    trim = plan["eaves"]["trim"]
    ring = [
        (-0.03, trim["z"][0]),
        (trim["out"], trim["z"][0]),
        (trim["out"], trim["z"][1]),
        (-0.03, trim["z"][1]),
    ]
    faces = blocks.strip([(-29.2, 12.8), (-29.2, 3.388), (plan["tower"], 3.388)], ring)
    faces += blocks.strip([(plan["gable"], 3.388), (24.42, 3.388), (24.42, 3.75)], ring)
    faces += blocks.strip([(27.33, 14.5), (27.33, 45.98), (19.7, 45.98)], ring)
    return [
        ("_roofs", _body(o) + _flat(o), []),
        ("_roof_tiles", _tiles(o), []),
        ("_eaves", [*_eaves(o), ("frame", faces)], []),
        ("_snow_guards", _guards(o), []),
    ]
