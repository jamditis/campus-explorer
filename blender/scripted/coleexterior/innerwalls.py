"""The walls of the main bar and of the wings toward the garden and the courts: three rows of
windows over a base, or one great window. Pure.

The plan gives a wall of the eastern half by where it starts, which way it runs as seen from
outside, and the middles of its windows as lengths from its start. The western wall is its mirror
image.
"""

import math

from facade.corners import Cornered
from facade.patchwork import Piece, box

from . import brows, front, gardendoor, louvre, outerwall, roofs, sashes, wingwall
from .wingwall import WINGS, layers


class Side:
    """A wall of one half: its line, and what turns a length in the plan into the line's `a`."""

    def __init__(self, p, east):
        (a, u), way, n, ends = p["start"], p["way"], p["long"], p["ends"]
        w = math.cos(math.radians(way)), math.sin(math.radians(way))
        self.long, self.east = n, east
        if east:
            self.line = Cornered((roofs.MIDDLE + a, u), way, n, ends)
        else:
            start = roofs.MIDDLE - a - n * w[0], u + n * w[1]
            self.line = Cornered(start, -way, n, ends[::-1])

    def a(self, v):
        return v if self.east else self.long - v

    def all(self, values):
        return sorted(self.a(v) for v in values)

    def skin(self, pieces):
        band = wingwall.plinth(self.line, 0, self.long)
        return [*wingwall.skin(self.line, pieces).items(), ("wall", band)]


def _shades(p, side):
    """{(a, row): how far down its blind hangs}: as the photographs show them, row 1 on top, for the
    windows in the plan's order; the hall's noise for the others."""
    seen = p.get("blinds", {}).get("east" if side.east else "west", [[], [], []])
    out = {}
    for row, shares in enumerate(seen, 1):
        key = "ground" if row == 3 else "at"
        spots = [side.a(c) for g in p["groups"] for c in g.get(key, g["at"])]
        out |= {(a, row): v for a, v in zip(spots, shares or [None] * len(spots), strict=True)}
    return lambda a, row: out[a, row] if seen[row - 1] else front.blind(a, row)


def _segment(half, rise):
    return (half * half + rise * rise) / (2 * rise)


def _top(c, half, r, shade):
    """A window of the top storey: its pieces, those of the wall beside its head, and the hole."""
    a, top = (c - half, c + half), {**r["top"], "radius": _segment(half, r["top"]["rise"])}
    blind = shade(c, 1)
    pieces = brows.window(a, top["z"], top["meet"], r["front"], WINGS["high"], top["radius"], blind)
    return pieces + outerwall.beside_head(a, top), (*a, WINGS["string"]["z"][1], top["z"][1] + 0.02)


def _low(c, half, r, shade):
    """A window of the middle storey and its hole."""
    a, low = (c - half, c + half), r["square"]
    blind = shade(c, 2)
    out = sashes.window(a, low["z"], low["meet"], r["front"], WINGS["high"], False, blind)
    return out, (*a, *low["z"])


def _base(c, half, r, shade):
    a, g, d = (c - half, c + half), r["ground"], -WINGS["wall"]["out"]
    out = sashes.window(a, g["z"], g["meet"], d + g["front"], WINGS["sash"], False, shade(c, 3))
    return out, (*a, *g["z"])


def _slab(spots, half, z, tall, more, long, d):
    """The apron under a group's windows and its hole."""
    a0, a1 = max(spots[0] - half - more, 0.0), min(spots[-1] + half + more, long)
    hole = (a0, a1, z - tall, z)
    return Piece(box(*hole), d, "wall"), hole


def rows(p, plan, east):
    """A wall with three rows of windows in groups: [(material key, faces), ...]."""
    side, s, wall, v = Side(p, east), WINGS["string"], WINGS["wall"], plan["label"]
    r = {**plan["rows"], **(p.get("east", {}) if east else {})}
    pieces, holes, under, mould, bows, ends = [], [], [], [], [], []
    slab, n, shade = r["apron"], side.long, _shades(p, side)
    for group in p["groups"]:
        spots, half = side.all(group["at"]), group["half"]
        for c in spots:
            for made, hole in (_top(c, half, r, shade), _low(c, half, r, shade)):
                pieces, holes = pieces + made, holes + [hole]
        piece, hole = _slab(
            spots, half, r["square"]["z"][0], slab["tall"], slab["more"], n, -slab["out"]
        )
        pieces, holes = [*pieces, piece], [*holes, hole]
        skin, more = brows.scallops(side.line, spots, r["top"]["z"][1], group["brow"])
        bows, ends = bows + skin, ends + more
        hood = spots[0] - half - v["more"], spots[-1] + half + v["more"]
        mould += brows.label(side.line, hood, r["square"]["label"], v)
        low = side.all(group.get("ground", group["at"]))
        for c in low:
            made, hole = _base(c, half, r, shade)
            pieces, under = pieces + made, [*under, hole]
        for run in [low] if "ground" not in group else [[c] for c in low]:
            g = r["ground"]
            piece, hole = _slab(
                run, half, g["z"][0], g["apron"], slab["more"], n, -wall["out"] - slab["out"]
            )
            pieces, under = [*pieces, piece], [*under, hole]
    out = []
    if "door" in p:
        made, cut, out = gardendoor.door(
            side.line, side.a(p["door"]), plan["door"], wall["out"], east
        )
        pieces, under = pieces + made, under + cut
    pieces += layers((0, n), (p["foot"], wall["join"]), under, -wall["out"])
    pieces += layers((0, n), (wall["join"], s["z"][0]), holes, 0.0)
    pieces += layers((0, n), s["z"], [], -s["out"])
    pieces += layers((0, n), (s["z"][1], wall["top"]), holes, 0.0)
    return [*side.skin(pieces), ("wall", [*mould, *ends]), ("round wall", bows), *out]


def hall(p, _plan, east):
    """A wing's wall in a court with its one great window and, in the base, a louvre or a window."""
    side = Side(p, east)
    pieces, holes = wingwall.hall(p["long"], [side.a(p["great"])], [p["blind"]]), []
    for vent in p["vents"]:
        a, out = side.all(vent["a"]), -WINGS["wall"]["out"]
        pieces += louvre.louvre(a, vent["z"], out + vent["front"], vent)
        holes.append((*a, *vent["z"]))
    small = [(side.a(c), *rest) for c, *rest in p["small"]]
    return side.skin(pieces + wingwall.base(p["long"], small, p["foot"], holes))


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    made = []
    for p in plan["walls"]:
        for name in p.get("sides", ["east", "west"]):
            build = hall if "great" in p else rows
            sure = "_UNVERIFIED" if name in p.get("guess", []) else ""
            made.append((f"_{p['label']}_{name}{sure}", build(p, plan, name == "east"), []))
    return made
