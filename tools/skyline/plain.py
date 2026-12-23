"""The plain between the campus and New York, as one sees it from the ridge: its large buildings,
its stacks, water towers and pylons, and rows of the houses and trees that fill it.

Seen from the ridge the plain lies almost edge on: a tree 5 km away hides 500 m of the ground
behind it, so what shows is one row of crowns and house fronts behind the other. A row here is one
upright sheet along the far side of a real street, or across the view in a wood, as high as the
LiDAR found the trees and houses there (roofs.py, crowns.npz). The viewer draws the crowns and the
fronts on it (viewer/skyline-math.js rowPixels): which house and which tree stands where in its row
is UNVERIFIED.

In the 4 km square round the campus the houses are modelled one by one. There stand only rows of
the trees behind them, and none within 450 m of the campus itself.
Needs duckdb, numpy, pyproj and shapely.
"""

from __future__ import annotations

import math
from pathlib import Path

import kinds
import numpy as np
import prisms
import shapely
import sources

EDGE = 1985.0  # metres: half the square round the campus (models/main/skirt.glb)
CAMPUS = [  # x0, y0, x1, y1: the squares of the campus's own tiles, which have their own lamps
    (-320, -640, 0, -480),
    (-640, -480, 0, -320),
    (-640, -320, 320, -160),
    (-480, -160, 320, 320),
    (-480, 320, 480, 640),
    (-480, 640, 640, 800),
    (-320, 800, 640, 960),
    (-480, 960, 1120, 1120),
    (-640, 1120, 960, 1280),
    (-640, 1280, 800, 1440),
    (-480, 1440, 480, 1600),
]
REACH = 17_000.0  # metres: what is farther out is in the skyline's own file
HIGH, LARGE = 18.0, 900.0  # metres; square metres at 5 km: a building over one of them is drawn
FINE = 0.0004  # radians: a corner that moves an outline by less goes

LONGEST, SHORTEST = 110.0, 35.0  # metres of a row at 5 km
ACROSS = 0.5  # the least share of its length a row shows to the campus
SETBACK = 13.0  # metres from the middle of a street to its house fronts
DEEP = 30.0  # metres: the trees behind the houses that make the row's height
GARDEN = 34.0  # metres from the middle of a street to the trees behind the houses of the square
CLEAR = 450.0  # metres from the campus: nearer no row stands; the viewer drops one at 220 to 420
THICK = 0.8  # of a row's height hides what is behind it: its crowns have gaps
LOWEST, TALLEST = 6.0, 24.0  # metres: lower land has no row; no row is higher
SUBURB = 0.10  # the share of the LiDAR's points higher than a house, from which trees line a street
WOOD = 0.45  # and from which the place is a wood
PARK = 0.30  # and from which land without a street has rows of trees: parks, golf courses
GAP = 70.0  # metres between the rows of a wood
WOODS, HOUSES, TOWN = 0, 1, 2  # what a row shows
FEW = [30, 30, 60, 120, 120, 180, 180, 180]  # picture points a face shows from build.EYES, at least
WEIGHT = [3, 3, 1.5, 1, 1, 0.5, 0.5, 0.5]  # what a row's points count from each of them
ROWS = 5600  # drawn
# what the light file of phones keeps (tools/web-export/plain_lite.mjs)
LITE_ROWS, LITE_FACES, LITE_LAMPS = 2300, 3500, 3500
BALANCE = 1.07, 0.94, 0.95  # the state's picture of 2020 is a little green
TINTS = {  # the house fronts of a row
    WOODS: ["#C9C4B8"],
    HOUSES: "#E4E1D8 #DCD8CC #D8CFB8 #C9CDD0 #C8B79C #A07060 #E0DCD2 #B9A98F #CFC8B4".split(),
    TOWN: "#A0705C #B4846C #D2C9B6 #B9B4AA #CFCBC2 #8C6A58 #C2A98C".split(),
}


def footprint(t: dict) -> float:
    return sum(abs(prisms.area(p["ring"])) for p in t["parts"] if p["low"] <= 1)


def on_plain(x: float, y: float) -> bool:
    return max(abs(x), abs(y)) > EDGE and math.hypot(x, y) < REACH


def in_town(x: float, y: float) -> bool:
    """Whether a place lies in the square round the campus but not on the campus."""
    inside = any(x0 < x < x1 and y0 < y < y1 for x0, y0, x1, y1 in CAMPUS)
    return max(abs(x), abs(y)) <= EDGE and not inside


def clear(x, y):
    """Which places lie in that square and far enough from the campus for a row of trees."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    away = np.full(x.shape, np.inf)
    for x0, y0, x1, y1 in CAMPUS:
        beside = (
            np.maximum(np.maximum(x0 - x, x - x1), 0),
            np.maximum(np.maximum(y0 - y, y - y1), 0),
        )
        away = np.minimum(away, np.hypot(*beside))
    return (np.maximum(abs(x), abs(y)) <= EDGE) & (away > CLEAR)


def shows(t: dict) -> bool:
    """Whether a building of the plain is high or large enough to be drawn on its own."""
    away = max(0.7, math.hypot(t["x"], t["y"]) / 5000)
    big = t["height"] >= HIGH or (t["height"] > 4 and footprint(t) > LARGE * away)
    return big and on_plain(t["x"], t["y"])


def stands_out(t: dict) -> bool:
    """The masts and the two apartment towers at the campus square's edge are not modelled there."""
    return t["height"] >= 35 and 1500 < math.hypot(t["x"], t["y"]) < 3000


def pick(towers: list[dict]) -> list[dict]:
    """The buildings of the plain that are drawn on their own, their outlines the plainer the
    farther out they stand."""
    found = [t for t in towers if _open(t["x"], t["y"]) and (stands_out(t) or shows(t))]
    found = single(found)
    for t in found:
        t["fine"] = max(1.0, FINE * math.hypot(t["x"], t["y"]))
        t["plain"] = footprint(t)
    return found


def single(towers: list[dict]) -> list[dict]:
    """The buildings without those the map has twice: one that stands in another as high."""
    plans = [shapely.union_all([shapely.Polygon(p["ring"]) for p in t["parts"]]) for t in towers]
    tree = shapely.STRtree(plans)
    inner, outer = tree.query(plans, predicate="intersects")
    twice = set()
    for i, j in zip(inner.tolist(), outer.tolist(), strict=True):
        a, b = plans[i], plans[j]
        if (a.area, i) >= (b.area, j) or towers[i].get("mast"):
            continue
        same = towers[i]["height"] < 1.1 * towers[j]["height"] + 2
        if same and a.intersection(b).area > 0.8 * a.area:
            twice.add(i)
    return [t for i, t in enumerate(towers) if i not in twice]


def roof_tones(towers: list[dict], picture, west: float, north: float, pixel: float) -> None:
    """Each roof takes its mean colour in the aerial photograph (`picture`: rows from the north,
    `pixel` metres a dot), its cast taken out; a roof under two dots wide is left as it is."""
    from PIL import Image, ImageDraw

    rows_, cols, _ = picture.shape
    for t in towers:
        for p in t["parts"]:
            if p.get("roof") or "strip" in p:
                continue
            i = (np.array(p["ring"])[:, 0] - west) / pixel
            j = (north - np.array(p["ring"])[:, 1]) / pixel
            i0, j0 = int(np.floor(i.min())), int(np.floor(j.min()))
            i1, j1 = int(np.ceil(i.max())), int(np.ceil(j.max()))
            if i0 < 0 or j0 < 0 or i1 > cols or j1 > rows_ or min(i1 - i0, j1 - j0) < 2:
                continue
            mask = Image.new("1", (i1 - i0, j1 - j0))
            ring = np.column_stack([i - i0 - 0.5, j - j0 - 0.5]).ravel().tolist()
            ImageDraw.Draw(mask).polygon(ring, fill=1)
            inside = picture[j0:j1, i0:i1][np.array(mask)]
            if len(inside) > 3:
                tone = np.minimum(np.median(inside, axis=0) * BALANCE, 255)
                p["roof"] = "#" + "".join(f"{round(c):02X}" for c in tone)


def cut(line, longest: float) -> list[tuple]:
    """The straight pieces of a street, none longer than `longest`."""
    s = np.asarray(shapely.LineString(line).simplify(6).coords)
    out = []
    for a, b in zip(s[:-1], s[1:], strict=True):
        long = math.dist(a, b)
        if long < SHORTEST:
            continue
        n = math.ceil(long / longest)
        out += [(a + (b - a) * k / n, a + (b - a) * (k + 1) / n) for k in range(n)]
    return out


def scale(x: float, y: float) -> float:
    """How much longer rows may be there: farther out a pixel holds more."""
    return max(0.8, min(2.2, math.hypot(x, y) / 5000))


class Land:
    """crowns.npz: how high the trees and houses stand, and which share of them is trees."""

    def __init__(self, folder: Path):
        with np.load(Path(folder) / "crowns.npz") as f:
            self.high, self.trees = f["high"], f["trees"]
            self.x0, self.y0, self.cell = (float(f[k]) for k in ("x0", "y0", "cell"))

    def at(self, x, y):
        """Height and share at places, zero outside the grid."""
        i = np.floor((np.asarray(x) - self.x0) / self.cell).astype(int)
        j = np.floor((np.asarray(y) - self.y0) / self.cell).astype(int)
        rows, cols = self.high.shape
        ok = (i >= 0) & (j >= 0) & (i < cols) & (j < rows)
        i, j = np.where(ok, i, 0), np.where(ok, j, 0)
        return np.where(ok, self.high[j, i], 0.0), np.where(ok, self.trees[j, i], 0.0)


def row(a, b, land, name: str, kind=None, least=0.0) -> dict | None:
    """The row that stands on the line from a to b, by what the LiDAR found there and just behind
    it (`kind` where that is known); None on open land and where fewer than the share `least` are
    trees. Its face looks to the campus."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    middle = (a + b) / 2
    away = middle / np.hypot(*middle)
    side = np.array([a[1] - b[1], b[0] - a[0]])  # to the left of a to b
    if side @ away < 0:
        a, b = b, a  # so that a lies left and b right, seen from the campus
    t = np.linspace(0.1, 0.9, 5)[:, None]
    line = a + (b - a) * t
    places = np.vstack([line + away * d for d in (0.0, DEEP / 2, DEEP)])
    high, trees = land.at(places[:, 0], places[:, 1])
    covered = high >= LOWEST - 1
    if covered.mean() < 0.4:
        return None
    tall = float(np.clip(high[covered].mean() * 1.1, LOWEST, TALLEST))
    share = float(trees.mean())
    if share < least:
        return None
    if kind is None:
        kind = WOODS if share >= WOOD else HOUSES if share >= SUBURB else TOWN
    tint = kinds.rgb(kinds.pick("tint" + name, TINTS[kind]))
    look = {"kind": kind, "tint": tint, "long": math.dist(a, b), "tall": tall}
    return {"a": tuple(a), "b": tuple(b), **look, "seed": kinds.number("row" + name)}


def along_streets(lines, land, where=on_plain, back=SETBACK, **known) -> list[dict]:
    """A row of houses and trees on the far side of every street that runs across the view, `back`
    metres from its middle. `known`: what the row is said to be."""
    out = []
    for n, line in enumerate(lines):
        x, y = line[len(line) // 2]
        if not where(x, y):
            continue
        for k, (a, b) in enumerate(cut(line, LONGEST * scale(x, y))):
            middle = (a + b) / 2
            if not where(*middle):
                continue
            away = middle / np.hypot(*middle)
            u = (b - a) / math.dist(a, b)
            if abs(u[0] * away[1] - u[1] * away[0]) < ACROSS:
                continue
            side = np.array([-u[1], u[0]])
            side *= math.copysign(back, side @ away)
            found = row(a + side, b + side, land, f"s{n}-{k}", **known)
            if found:
                out.append(found)
    return out


def gardens(lines, land) -> list[dict]:
    """The trees behind the houses of the square round the campus. The houses are modelled; the
    LiDAR finds crowns of 15 to 25 m over and behind them."""
    return along_streets(lines, land, clear, GARDEN, kind=WOODS, least=SUBURB * 2)


def woods(land, rows: list[dict], solid) -> list[dict]:
    """Rows across the view in the woods and parks no street row stands in."""
    taken = shapely.STRtree([shapely.LineString([r["a"], r["b"]]) for r in rows])
    j, i = np.nonzero(land.trees >= PARK)
    x, y = land.x0 + (i + 0.5) * land.cell, land.y0 + (j + 0.5) * land.cell
    chance = np.random.default_rng(3)
    order = chance.permutation(len(x))
    x, y = x[order], y[order]
    away = np.hypot(x, y)
    ok = (np.maximum(abs(x), abs(y)) > EDGE + 40) & (away < REACH) & _open(x, y) | clear(x, y)
    x, y, away = x[ok], y[ok], away[ok]
    near, _ = taken.query(shapely.points(x, y), predicate="dwithin", distance=45)
    free = np.ones(len(x), bool)
    free[near] = False
    hit, _ = solid.query(shapely.points(x, y), predicate="dwithin", distance=20)
    free[hit] = False
    # one row to each piece of the wood: GAP deep, a row's length wide
    long = LONGEST * np.clip(away / 5000, 0.8, 2.2)
    turn = np.arctan2(x, y)
    key = np.column_stack([np.floor(away / (GAP * long / LONGEST)), np.floor(turn * away / long)])
    out, done = [], set()
    for n in np.flatnonzero(free):
        k = tuple(key[n])
        if k in done:
            continue
        lean = turn[n] + chance.uniform(-0.35, 0.35)
        u = np.array([math.cos(lean), -math.sin(lean)]) * long[n] / 2
        here = np.array([x[n], y[n]])
        found = row(here - u, here + u, land, f"w{x[n]:.0f},{y[n]:.0f}", WOODS)
        if found:
            done.add(k)
            out.append(found)
    return out


def _open(x, y):
    from build import GROUND

    west, east, south, north = GROUND
    return (x > west) & (x < east) & (y > south) & (y < north)


def free_of(rows: list[dict], solid) -> list[dict]:
    """The rows that do not run through a building drawn on its own."""
    lines = [shapely.LineString([r["a"], r["b"]]) for r in rows]
    hit, _ = solid.query(lines, predicate="intersects")
    gone = set(hit.tolist())
    return [r for k, r in enumerate(rows) if k not in gone]


def rows(folder: Path, towers: list[dict]) -> list[dict]:
    """Every row of the plain, streets first."""
    land = Land(folder)
    solid = shapely.STRtree([shapely.Polygon(t["parts"][0]["ring"]) for t in towers])
    small = sources.roads(folder, "streets")
    found = along_streets(small, land) + gardens(small, land)
    found += along_streets(sources.roads(folder, rows="class <> 'residential'"), land)
    found = [r for r in free_of(found, solid) if _open(*r["a"])]
    return found + woods(land, found, solid)


def sheet(r: dict, ground, drop, share=1.0) -> list:
    """The face of a row: its two ends on the ground, then their tops, `share` of its height."""
    out = []
    for (x, y), k in ((r["a"], 0), (r["b"], 0), (r["b"], 1), (r["a"], 1)):
        foot = float(ground(x, y)) - drop(x, y) - 1.0  # the model's ground is coarse
        out.append((x, y, foot + k * (1.0 + share * r["tall"])))
    return out


def choose(drawn, shown, solids_: int, few=FEW, most=ROWS) -> list[tuple]:
    """The faces of the buildings that show `few` picture points from one of the eyes, and the
    `most` rows that show most. What shows most of all is marked for the light file (`lite`)."""
    keep = (shown >= np.array(few)[:, None]).any(axis=0)
    number = np.array([g for *_, g in drawn])
    row_ = number >= solids_
    score = (shown * np.array(WEIGHT)[:, None]).sum(axis=0)
    best = np.argsort(-np.where(row_, score, 0.0), kind="stable")[:most]
    keep[row_] = False
    keep[best[(score * row_)[best] > 0]] = True
    lite = set(best[:LITE_ROWS].tolist()) | whole(number, np.where(keep & ~row_, score, 0.0))
    for k in np.flatnonzero(keep):
        drawn[k][2]["lite"] = int(k) in lite
    return [(f, d, g) for (f, _, d, g), k in zip(drawn, keep, strict=True) if k]


def whole(number, score, most=None) -> set[int]:
    """The faces of the buildings that show most, whole buildings, `most` faces or fewer."""
    total = np.bincount(number, score)
    faces = np.bincount(number, score > 0)
    order = np.argsort(-total, kind="stable")
    kept = order[np.cumsum(faces[order]) <= (LITE_FACES if most is None else most)]
    return set(np.flatnonzero(np.isin(number, kept) & (score > 0)).tolist())


def bright(lamps: list[tuple], most=None) -> list[tuple]:
    """The lamps with their codes odd where the light file keeps them: the red ones, and the
    steady ones that shine most."""
    most = LITE_LAMPS if most is None else most
    steady = sorted((p[4] for p in lamps if p[4] < 128), reverse=True)
    least = steady[most - 1] if len(steady) >= most else 0
    return [(*p[:4], p[4] | 1 if p[4] >= least else p[4] & ~1) for p in lamps]
