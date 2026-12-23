"""The gymnasium's north gable: a grid of aluminium columns with grey panels, a middle column of
folded silver pyramids, small windows, louvres and blinds. Everything stands on one slab whose face
is the panels. Pure; `parts` as in front.py, the numbers are in gable.json."""

import json
import math
from pathlib import Path

from facade import masonry
from facade.lines import Line
from facade.mass import upright

from . import gym

GYM = json.loads((Path(__file__).parent / "gym.json").read_text())["buildings"][0]
NORTH = 90.0  # the way of a wall that faces north; its places are then the frame's own u


class Grid:
    def __init__(self, p):
        self.p, self.line = p, Line((p["plane"], 0.0), NORTH)
        self.u, self.half = p["posts"]["u"], p["posts"]["wide"] / 2

    def cell(self, column):
        """The clear width of a column, counted from 1 in the east."""
        return self.u[column - 1] + self.half, self.u[column] - self.half

    def top(self, column):
        """The lower edge of the roof over a column."""
        return min(gym.under(GYM, u) for u in self.cell(column)) - 0.1


def _slab(g):
    """The panels: one closed slab under the roof."""
    p, m = g.p, GYM["roof"]["ridge"]["u"]
    (u0, u1), foot = (g.u[0] - 0.02, g.u[-1] + 0.02), p["base"]["z"][0]
    ring = [(u0, foot), (u1, foot), *((u, gym.under(GYM, u)) for u in (u1, m, u0))]
    return upright(g.line, ring, (p["back"], p["thick"]))


def _grid(g):
    """The posts and the staggered bars between them."""
    p, r = g.p, g.p["rails"]
    out, half = [], r["high"] / 2
    for u in g.u:
        z = p["foot"] - 0.02, gym.under(GYM, u)
        out += masonry.block(
            g.line, (u - g.half, u + g.half), (-p["posts"]["out"], p["back"] + 0.02), z
        )
    e, m = p["rail"], GYM["roof"]["ridge"]["u"]
    (low, high), way = e["below"], (g.u[0], m, g.u[-1])
    edge = [(u, gym.roof_height(GYM, u) - low) for u in way]
    edge += [(u, gym.roof_height(GYM, u) - high) for u in way[::-1]]
    out += upright(g.line, edge, (-e["out"], p["back"] + 0.02))
    middle, doors = p["middle"]["column"], [d["column"] for d in p["doors"]["at"]]
    for column in range(1, len(g.u)):
        if column == middle:
            continue
        levels = [*r["low"][column in doors :], *r["main"]]  # no bar crosses a door
        z = r["odd"] if column % 2 else r["even"]
        while z < g.top(column) - 0.5:
            levels.append(z)
            z += r["pitch"]
        for h in levels:
            out += masonry.block(g.line, g.cell(column), r["d"], (h - half, h + half))
    return out


def _windows(g):
    w, white, glass = g.p["window"], [], []
    for group in g.p["windows"]:
        for column in group["columns"]:
            a, z = g.cell(column), group["z"]
            white += sum(masonry.frame(g.line, (*a, *z), w["frame"], w["bar"]), [])
            b = w["bar"] - 0.01
            glass += masonry.block(g.line, (a[0] + b, a[1] - b), w["glass"], (z[0] + b, z[1] - b))
    return white, glass


def blades(line, a, z, b):
    """Slanted blades that fill an opening, as closed bars."""
    n = round((z[1] - z[0]) / b["pitch"])
    step, (d0, d1), out = (z[1] - z[0]) / n, b["d"], []
    for k in range(n):
        h = z[0] + k * step
        section = [(d0, h), (d1, h + step), (d1, h + step + b["thick"]), (d0, h + b["thick"])]
        left, right = ([(*line.at(x, d), v) for d, v in section] for x in a)
        out += [[left[i], right[i], right[i - 3], left[i - 3]] for i in range(4)]
        out += [left, right[::-1]]
    return [ring[::-1] for ring in out]


def _middle(g):
    """The folded pyramids of the middle column and the flat plates between them."""
    m, out = g.p["middle"], []
    a0, a1 = g.cell(m["column"])
    up, low = m["pyramids"], m["low"]
    feet = [up["from"] + k * up["high"] for k in range(up["count"])]
    rows = [(z, z + up["high"]) for z in feet]
    rows += [
        (low["to"] - (k + 1) * low["high"], low["to"] - k * low["high"])
        for k in range(low["count"])
    ]
    for z0, z1 in rows:
        base = [(a0, z0), (a1, z0), (a1, z1), (a0, z1)]
        ring = [(*g.line.at(a, g.p["back"] - 0.03), z) for a, z in base]
        tip = (*g.line.at((a0 + a1) / 2, -m["out"]), (z0 + z1) / 2)
        out += [[ring[i - 1], ring[i], tip] for i in range(4)]
        back = [(*g.line.at(a, g.p["back"] + 0.02), z) for a, z in base]
        out += [[back[i - 1], back[i], ring[i], ring[i - 1]] for i in range(4)] + [back[::-1]]
    for z in m["plates"]:
        out += masonry.block(g.line, (a0, a1), (0.03, g.p["back"] + 0.02), z)
    return out


def _lower(g):
    """The panes, blinds, doors and panels of the ground floor: {material: faces}."""
    p, r = g.p, g.p["rails"]
    half, out = r["high"] / 2, {}
    levels = [p["foot"], *r["low"], r["main"][0]]
    for column, cells in enumerate(p["lower"], 1):
        rows = zip(levels, levels[1:], strict=False)
        for what, (z0, z1) in zip(cells or (), rows, strict=False):
            if what not in ("panel", "door"):
                z = z0 + (half if z0 > p["foot"] else 0), z1 - half
                piece = masonry.block(g.line, g.cell(column), (0.055, p["back"] + 0.02), z)
                out.setdefault(what, []).extend(piece)
    return out


def _doors(g):
    """The white doors in their frames, each with a slit of glass and a lever."""
    d, white, glass, iron = g.p["doors"], [], [], []
    z = g.p["foot"], g.p["rails"]["low"][1] - g.p["rails"]["high"] / 2
    b, front = d["bar"] - 0.01, d["leaf"][0]
    for door in d["at"]:
        a = g.cell(door["column"])
        white += sum(masonry.frame(g.line, (*a, *z), d["frame"], d["bar"]), [])
        white += masonry.block(g.line, (a[0] + b, a[1] - b), d["leaf"], (z[0] + b, z[1] - b))
        light, lever = ([a[0] + v for v in door[k]] for k in ("light", "lever"))
        glass += masonry.block(g.line, light, (front - 0.017, front + 0.02), d["light_z"])
        iron += masonry.block(g.line, lever, (front - 0.05, front + 0.02), d["lever_z"])
    return [("white", white), ("glass", glass), ("iron", iron)]


def _vents(g):
    """The round vents beside the blinds."""
    v, front, rings = g.p["vents"], 0.055, []
    for middle in v["u"]:
        turn = [2 * math.pi * i / 20 for i in range(20)]
        ring = [
            (middle + v["radius"] * math.cos(t), v["z"] + v["radius"] * math.sin(t)) for t in turn
        ]
        rings += upright(g.line, ring, (front - v["out"], front + 0.02))
    return [("iron", rings)]


def parts(p):
    g = Grid(p)
    white, glass = _windows(g)
    dark = [
        ring
        for group in p["louvres"]
        for column in group["columns"]
        for ring in blades(g.line, g.cell(column), group["z"], p["blades"])
    ]
    b = p["base"]
    base = masonry.block(g.line, (g.u[0], g.u[-1]), b["d"], b["z"])
    return [
        ("_panels", [("panel", _slab(g)), ("endwall", base)], []),
        ("_grid", [("alu", _grid(g))], []),
        ("_windows", [("white", white), ("glass", glass), ("louvre", dark)], []),
        ("_middle_column", [("silver", _middle(g))], []),
        ("_ground_floor", [*_lower(g).items(), *_doors(g), *_vents(g)], []),
    ]
