"""The marked crossings of a town, as its model draws them: the plan gives each crossing of the
map bars (`white` in plan.json), the main streets have theirs by hand as places along the street
(`MARKED` of a module in the town's folder), and the middle of the town as lines (`CROSSINGS`, each
with its two ends and a way). Read as data: the modules that draw them need libraries that a build
of the paths does not have.
"""

import ast
import json
import math
from pathlib import Path


def constants(path: Path) -> dict:
    """The constants of a module that are plain data."""
    out = {}
    for node in ast.parse(path.read_text()).body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            out[node.targets[0].id] = node.value
    return out


def value(node, names: dict):
    """A literal; a name in it gives the module's own data, or None."""
    if isinstance(node, ast.List | ast.Tuple):
        return [value(v, names) for v in node.elts]
    if isinstance(node, ast.Dict):
        return {
            value(k, names): value(v, names) for k, v in zip(node.keys, node.values, strict=True)
        }
    if isinstance(node, ast.Name):
        return value(names[node.id], names) if node.id in names else None
    try:
        return ast.literal_eval(node)
    except ValueError:
        return None


def off(p: tuple, a: tuple, b: tuple) -> float:
    """Metres from p to the line from a to b."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / ((dx * dx + dy * dy) or 1)
    t = max(0.0, min(1.0, t))
    return math.dist(p, (a[0] + t * dx, a[1] + t * dy))


def barred(white: list) -> list:
    """[(one end, the other)] of each crossing that the plan draws with bars."""
    groups: list = []
    for polygon in white:
        ring = polygon[0]
        p = [q for i, q in enumerate(ring) if math.dist(q, ring[i - 1]) > 0.02]
        if len(p) != 4:
            continue
        sides = math.dist(p[0], p[1]), math.dist(p[1], p[2])
        if not 1.3 < sides[0] * sides[1] < 1.6:
            continue
        k = 0 if sides[0] < sides[1] else 1
        u = tuple((p[k + 1][i] - p[k][i]) / sides[k] for i in (0, 1))  # across the street
        c = tuple(sum(q[i] for q in p) / 4 for i in (0, 1))
        near = [
            g
            for g in groups
            if any(math.dist(c, d) < 1.45 and abs(u[0] * v[0] + u[1] * v[1]) > 0.97 for d, v in g)
        ]
        groups = [g for g in groups if g not in near] + [[(c, u), *(b for g in near for b in g)]]
    out = []
    for g in groups:
        (x, y), u = g[0]
        by = sorted(((c[0] - x) * u[0] + (c[1] - y) * u[1], c) for c, _u in g)
        if len(g) > 2:
            out.append((by[0][1], by[-1][1]))
    return out


class Way:
    """A street's line, joined from its pieces as streetlines.py does it."""

    def __init__(self, streets: list, name: str, part: int | None):
        lines = [[tuple(p) for p in s["line"]] for s in streets if s["name"] == name]
        while True:
            pair = next(
                (
                    (a, b, c)
                    for i, a in enumerate(lines)
                    for b in lines[i + 1 :]
                    for c in (self.joined(lines, a, b),)
                    if c
                ),
                None,
            )
            if not pair:
                break
            lines = [g for g in lines if g is not pair[0] and g is not pair[1]] + [pair[2]]
        lines = [g if g[0][1] < g[-1][1] else g[::-1] for g in lines]
        if part is None:
            self.line = max(lines, key=self.long)
        else:
            self.line = sorted((g for g in lines if self.long(g) > 100), key=self.order)[part]

    @staticmethod
    def long(g: list) -> float:
        return sum(math.dist(p, q) for p, q in zip(g, g[1:], strict=False))

    @staticmethod
    def joined(lines: list, a: list, b: list) -> list | None:
        for p in (a[0], a[-1]):
            if p in (b[0], b[-1]) and sum(p in (g[0], g[-1]) for g in lines) == 2:
                one = a if a[-1] == p else a[::-1]
                return one + (b if b[0] == p else b[::-1])[1:]
        return None

    def order(self, g: list) -> tuple:
        x, y = self.point(g, self.long(g) / 2)[0]
        return round(g[0][1]), -round(x), y

    @staticmethod
    def point(g: list, s: float) -> tuple:
        """(the place `s` metres along, the way on there)."""
        for p, q in zip(g, g[1:], strict=False):
            d = math.dist(p, q)
            if d and (s <= d or q is g[-1]):
                k = max(0.0, min(1.0, s / d))
                u = ((q[0] - p[0]) / d, (q[1] - p[1]) / d)
                return (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k), u
            s -= d
        return g[-1], (1.0, 0.0)

    def at(self, s: float, v: float) -> tuple:
        (x, y), u = self.point(self.line, s)
        return x - u[1] * v, y + u[0] * v


def same(one: tuple, two: tuple) -> bool:
    """Is a crossing the one that a later line draws."""
    (a, b) = one
    return off(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), *two) < 3


def crosswalks(folder: Path, white: list) -> list:
    """[(one end, the other)] of the marked crossings, in metres of the plan: their middle lines."""
    out = barred(white)
    hand, middle = [], []
    for path in sorted(folder.glob("*.py")):
        names = constants(path)
        for name, rows in value(names["MARKED"], names) if "MARKED" in names else ():
            streets = json.loads((folder / "streets.json").read_text())["streets"]
            way = Way(streets, name, rows.get("part"))
            bars = [[way.at(*p) for p in (r[0], r[-1])] for r in rows.get("bar", ())]
            # two lines, one after the other along the street, are one crossing
            for one, two in zip(bars[::2], bars[1::2], strict=True):
                ends = zip(one, two, strict=True)
                hand.append(tuple(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2) for p, q in ends))
            hand += [(way.at(*a), way.at(*b)) for a, b, _wide in rows.get("rungs", ())]
        for row in value(names["CROSSINGS"], names) if "CROSSINGS" in names else ():
            if isinstance(row[0], list | tuple):  # a place with a name has the same list name
                middle.append((tuple(row[0]), tuple(row[1])))
    hand = [m for m in hand if not any(same(m, n) for n in middle)] + middle
    out += hand
    return [
        m
        for i, m in enumerate(out)
        if not any(same(m, n) for n in out[max(i + 1, len(out) - len(hand)) :])
    ]
