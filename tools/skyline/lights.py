"""The lamps of the view at night: street lamps along the real roads (past the plain the main ones
only), the red lights on the real tops, the lamps on the cables of the George Washington Bridge.

A lamp: x, y, z (metres in the model's frame, on the sunken ground), colour, code. The code is how
bright a steady lamp is (0 to 127), or 128 and more for a red light that pulses, each in its own
time. Which main road has which lamps is not known: their spacing, colours and the choice of the
few that are kept are UNVERIFIED, set by the night photograph of 2019-11-13. Needs numpy and
shapely.
"""

from __future__ import annotations

import math

import numpy as np
import shapely
from shapely.geometry import LineString

LAMPS = [  # share of the lamps, colour
    (0.40, (1.0, 0.62, 0.26)),  # sodium
    (0.26, (1.0, 0.84, 0.62)),
    (0.22, (0.93, 0.96, 1.0)),
    (0.07, (0.66, 0.92, 1.0)),
    (0.05, (1.0, 0.24, 0.16)),
]
RED = (1.0, 0.13, 0.07)
STEP = 45.0  # metres from lamp to lamp along a road
POLE = 10.0  # metres
SECTOR = (62.0, 176.0)  # degrees of bearing: where the towers are, and the plain before them
REACH = (4000.0, 22500.0)  # metres
# one lamp is kept in each piece of the picture so many degrees wide and high: out to so many metres
PIECES = [
    (9_500.0, 0.36, 0.09),
    (13_000.0, 0.15, 0.03),
    (18_000.0, 0.065, 0.011),
    (1e9, 0.15, 0.02),
]
LAND = [  # the same for the plain
    (3_500.0, 0.34, 0.070),
    (6_000.0, 0.21, 0.035),
    (10_000.0, 0.16, 0.025),
    (1e9, 0.14, 0.021),
]
TOWN = [(1e9, 0.02, 0.005)]  # and round the campus, where each one shows
CORE = (102.0, 143.0)  # degrees of bearing: under the great towers
ASIDE = 3.0  # to the sides of that the pieces are so much wider
DISTRICT = 700.0  # metres: a quarter's streets mostly have lamps of one kind
SAME = 0.7  # the share of its lamps that are of that kind
EYE = (60.0, -30.0, 165.0)
BEHIND = 900.0  # metres: a house that far in front of a lamp can still hide it
FEW = (0.16, 3)  # the faintest lamp against the brightest; the power: how few of them blaze
ALIKE = (0.4, 2)  # the same near by, where the lamps of one street show side by side
LIT = set("RDHMSLWCF")  # the obstacle file's codes for a structure with lights
TALL = 200.0  # metres: a tower as high as this has a light, in the file or not
FAINT = 0.12  # the light on a tower of 60 m against that on one of 300 m or a mast


def along(line: np.ndarray, step: float, start: float) -> np.ndarray:
    """Points every `step` metres along a line of corners, the first one `start` metres in."""
    size = np.hypot(*np.diff(line, axis=0).T)
    at = np.concatenate([[0], np.cumsum(size)])
    s = np.arange(start, at[-1], step)
    return np.column_stack([np.interp(s, at, line[:, 0]), np.interp(s, at, line[:, 1])])


def thin(points: np.ndarray, eye=EYE, pieces=PIECES) -> tuple[np.ndarray, np.ndarray]:
    """The points that are kept, one for each small piece of the picture seen from `eye`, and how
    many each of them stands for."""
    d = points - eye
    flat = np.hypot(d[:, 0], d[:, 1])
    turn, high = np.degrees(np.arctan2(d[:, 0], d[:, 1])), np.degrees(np.arctan2(d[:, 2], flat))
    zone = np.searchsorted([p[0] for p in pieces], flat)
    wide, tall = np.array(pieces)[zone, 1:].T
    wide = np.where((turn > CORE[0]) & (turn < CORE[1]), wide, ASIDE * wide)
    key = np.column_stack([zone, np.floor(turn / wide), np.floor(high / tall)])
    _, first, many = np.unique(key, axis=0, return_index=True, return_counts=True)
    order = np.argsort(first)
    return first[order], many[order]


def hidden(points: np.ndarray, towers, eye=EYE, reach=BEHIND) -> np.ndarray:
    """Which points have a building close in front of them, seen from `eye`."""
    parts = [(shapely.Polygon(p["ring"]), t["foot"] + p["top"]) for t in towers for p in t["parts"]]
    tree = shapely.STRtree([a for a, _ in parts])
    tops = np.array([b for _, b in parts])
    way = np.asarray(eye) - points
    k = np.minimum(1.0, reach / np.hypot(way[:, 0], way[:, 1]))[:, None]
    near = points + way * (6.0 / np.hypot(way[:, 0], way[:, 1]))[:, None]
    end = points + way * k
    lines = shapely.linestrings(np.stack([near[:, :2], end[:, :2]], 1))
    point, part = tree.query(lines, predicate="intersects")
    # the sight line rises or falls little over so short a way: its height at the lamp will do
    over = tops[part] > points[point, 2] + 1.0
    out = np.zeros(len(points), bool)
    out[point[over]] = True
    return out


def in_sight(points: np.ndarray, ridge, eye=EYE) -> np.ndarray:
    """Which points the ground in front of them leaves in sight (`ridge`: build.py cover)."""
    d = points - eye
    flat = np.hypot(d[:, 0], d[:, 1])
    return d[:, 2] / flat > ridge(None, np.arctan2(d[:, 0], d[:, 1]), flat)


def streets(
    roads,
    ground,
    drop,
    towers,
    ridge,
    *,
    reach=REACH,
    sector=SECTOR,
    pieces=PIECES,
    bright=FEW,
):
    """Lamps along the roads (arrays of corners in the model's frame), those seen from the
    campus: `reach` metres from it, at bearings in the `sector`."""
    chance = np.random.default_rng(7)
    found = [along(r, STEP, chance.uniform(0, STEP)) for r in roads]
    p = np.vstack([f for f in found if len(f)])
    away, turn = np.hypot(p[:, 0], p[:, 1]), np.degrees(np.arctan2(p[:, 0], p[:, 1]))
    p = p[(away > reach[0]) & (away < reach[1]) & (turn > sector[0]) & (turn < sector[1])]
    p += chance.uniform(-7, 7, p.shape)
    p = np.column_stack([p, ground(p[:, 0], p[:, 1]) - drop(p[:, 0], p[:, 1]) + POLE])
    p = p[chance.permutation(len(p))]
    p = p[in_sight(p, ridge)]
    p = p[~hidden(p, towers)]
    kept, many = thin(p, pieces=pieces)
    p = p[kept]
    kind, shine = kinds_of(p, chance, *bright)
    # one that stands for a whole quarter shines more than one alone on a country road
    shine = np.clip(shine * np.sqrt(many / np.median(many)), 12, 127) if len(p) else shine
    return [(*q, LAMPS[k][1], int(b)) for q, k, b in zip(p.tolist(), kind, shine, strict=True)]


def kinds_of(p: np.ndarray, chance, least=FEW[0], power=FEW[1]) -> tuple[np.ndarray, np.ndarray]:
    """For each lamp the number of its kind (LAMPS), mostly its quarter's own, and how bright it
    is, 0 to 127: most are faint, a few (a yard, a sign, a lamp that faces the campus) blaze."""
    share = np.cumsum([s for s, _ in LAMPS])[:-1]
    place = np.floor(p[:, :2] / DISTRICT).astype(int)
    _, quarter = np.unique(place, axis=0, return_inverse=True)
    # no quarter has red lamps: a red one is a sign or a car's
    own = np.searchsorted(share, chance.random(quarter.max() + 1) * share[-1])[quarter.ravel()]
    any_kind = np.searchsorted(share, chance.random(len(p)))
    kind = np.where(chance.random(len(p)) < SAME, own, any_kind)
    bright = least + (1 - least) * chance.random(len(p)) ** power
    return kind, np.round(127 * bright).astype(int)


def peak(part: dict) -> tuple[float, float]:
    """Where a part is highest: the high corner of a folded roof, the upper end of one that leans,
    else its middle."""
    if part.get("under"):
        return tuple(part["ring"][int(np.argmin(part["under"]))])
    c = shapely.Polygon(part.get("upper") or part["ring"]).representative_point()
    return c.x, c.y


def tops(obstacles, towers, drop, least=60.0) -> list[tuple]:
    """A red light on every structure the obstacle file has with lights, set on the very top of
    the tower it belongs to, and on every tower of TALL or more."""
    shapes, owner = [], []
    for i, t in enumerate(towers):
        for p in t["parts"]:
            if p["top"] > 0.97 * t["height"]:
                shapes.append(shapely.Polygon(p["ring"]))
                owner.append(i)
    tree = shapely.STRtree(shapes)
    found, done = [], set()
    for o in obstacles:
        if not set(o["light"]) & LIT or o["agl"] < least:
            continue
        here = shapely.Point(o["x"], o["y"])
        near = [k for k in tree.query(here.buffer(60)) if shapes[k].distance(here) < 60]
        near = [k for k in near if abs(towers[owner[k]]["height"] - o["agl"]) < 25]
        if near:
            done.add(owner[min(near, key=lambda k: shapes[k].distance(here))])
        elif math.hypot(o["x"], o["y"]) > 1500 and not o["type"].startswith("BLDG"):
            found.append((o["x"], o["y"], o["amsl"] - drop(o["x"], o["y"]), 1.0))
    done |= {i for i, t in enumerate(towers) if t["height"] >= TALL}
    for i in sorted(done):
        t = towers[i]
        x, y = peak(max(t["parts"], key=lambda p: p["top"]))
        strong = 1.0 if t.get("mast") else min(1.0, max(0.0, (t["height"] - 60) / 240))
        found.append((x, y, t["foot"] + t["height"] + 1.0, FAINT + (1 - FAINT) * strong))
    p = np.array(found)
    turn = np.degrees(np.arctan2(p[:, 0], p[:, 1])) % 360
    away = np.hypot(p[:, 0], p[:, 1])
    p = p[(away < 31_000) & (turn > SECTOR[0]) & (turn < SECTOR[1] + 14)]
    p = p[~hidden(p[:, :3], towers, reach=4000.0)]
    return [
        (*q, tuple(c * strong for c in RED), 128 + (37 * k) % 128)
        for k, (*q, strong) in enumerate(p.tolist())
    ]


def halfway(obstacles, towers) -> list[tuple]:
    """The steady red light at half the height of each mast that has lights in the obstacle file, as
    the FAA asks for from 150 feet (46 m) on."""
    lit = {o["id"] for o in obstacles if set(o["light"]) & LIT and o["agl"] > 46}
    masts = [t for t in towers if t.get("mast") and t["id"] in lit]
    return [(t["x"], t["y"], t["foot"] + t["height"] / 2, RED, 127) for t in masts]


def necklace(a, b, top, low, drop, step=45.0, side=16.0) -> list[tuple]:
    """Lamps on the two cables between two bridge towers: they hang from `top` to `low`."""
    line = LineString([a, b])
    u = ((b[0] - a[0]) / line.length, (b[1] - a[1]) / line.length)
    out = []
    for s in np.arange(step / 2, line.length, step):
        k = 2 * s / line.length - 1
        x, y = a[0] + u[0] * s, a[1] + u[1] * s
        z = low + (top - low) * k * k - drop(x, y)
        for w in (-side, side):
            out.append((x - u[1] * w, y + u[0] * w, z, (1.0, 0.93, 0.8), 50))
    return out
