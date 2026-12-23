"""Settle each tower's height: the checked list (known.json) over New York's own records over the
roofs the LiDAR measured over the FAA's measured tops over the number of floors over the open map.

West of the Hudson the open map has heights from pictures, which stop at about 40 m. There a
building takes its height and its steps from the LiDAR (roofs.py). One put up since that was flown
(2014, 2017) takes it from the obstacle file or from its floors, and if it is drawn as the outline
of its whole block it gets a slender tower on that block (its place and form are UNVERIFIED).
Needs shapely.
"""

from __future__ import annotations

import math

import prisms
import shapely
from shapely.geometry import Point, Polygon

FLOOR = 3.1  # metres from floor to floor in an apartment house
OFFICE = 3.9  # and in an office tower
TALLEST = 7.0  # metres: no building has higher floors on average (an office tower has 5)
MARK = 6.0  # metres: how far from its outline a mark of the FAA's may lie and still be its own
NEAR = 45.0  # metres from a listed place to its tower's outline
SAME = 0.03  # a height this close to the list's is left as it is
OTHER = 0.30  # a building this far off is another building
BLOCK = 1700.0  # square metres: a larger apartment house is a tower on a block
PLAN = (24.0, 960.0)  # metres deep, square metres: such a tower's own plan
PODIUM = 20.0  # metres
NEWER = 0.6  # a roof measured at less of the height than this was another building's
FLAT = {"parking", "train_station", "transportation", "civic", "stadium", "roof", "church"}
HALL = 1500.0  # square metres: a building without any height is drawn from this size
TODAY = {"warehouse": 12.0, "apartments": 16.0, "parking": 12.0}  # metres, else ANY
ANY = 8.0


def stretch(t: dict, height: float) -> None:
    """Every part of the tower raised or lowered in the same proportion."""
    k = height / t["height"]
    for p in t["parts"]:
        p["low"], p["top"], p["rise"] = p["low"] * k, p["top"] * k, p["rise"] * k
    t["height"] = height


def on_block(ring, at=None):
    """The plan of a tower that stands on a block: a rectangle in line with it, as near to `at`
    as the block allows, or in its middle."""
    u, along, left = prisms.box(ring)
    deep = min(PLAN[0], left[1] - left[0])
    long = min(PLAN[1] / deep, along[1] - along[0])
    x, y = at or prisms.middle(ring)
    s = min(max(x * u[0] + y * u[1], along[0] + long / 2), along[1] - long / 2)
    r = min(max(y * u[0] - x * u[1], left[0] + deep / 2), left[1] - deep / 2)
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    out = []
    for a, b in corners:
        p, q = s + a * long / 2, r + b * deep / 2
        out.append((p * u[0] - q * u[1], p * u[1] + q * u[0]))
    return out


def by_floors(floors: int | None, office: bool) -> float:
    return floors * (OFFICE if office else FLOOR) + 4 if floors and floors >= 12 else 0.0


def too_high(t: dict, height: float) -> bool:
    """Whether a height is more than the number of its floors allows: then it is a neighbour's."""
    return bool(t["floors"]) and height > TALLEST * t["floors"] + 10


def step(t: dict, levels: list) -> None:
    """A plain block cut into the steps its roof has, its height kept; a church's tower ends in a
    spire."""
    k = t["height"] / levels[-1][0]
    body = t["parts"][0]
    low, parts = 0.0, []
    for height, ring, *spire in levels:
        parts.append({**body, "ring": [tuple(p) for p in ring], "low": low, "top": height * k})
        if spire:
            parts[-1].update(shape="pyramidal", rise=spire[0] * k)
        low = height * k
    t["parts"] = parts


def measured_roofs(towers, roofs: dict) -> None:
    """Heights and steps from roofs.json for the buildings no city record covers."""
    for t in towers:
        levels = roofs.get(t["id"])
        if not levels or t["mapped"] or "bin" in t or t.get("made"):
            continue
        office = t["use"] in ("office", "commercial")
        if levels[-1][0] < NEWER * max(t["height"], by_floors(t["floors"], office)):
            continue
        if too_high(t, levels[-1][0]):
            continue
        t["height"] = levels[-1][0]
        step(t, levels)
        t["flown"] = True


def measured(t: dict, points, tree) -> tuple[bool, float, tuple | None]:
    """The height measured on the tower's own outline and where: the checked list's (True) before
    the highest of the obstacle file's. A tower the FAA only knows from its plans counts where the
    map has a high building already: else it may not be built."""
    outline = Polygon(t["parts"][0]["ring"]).buffer(0)
    best = (False, 0.0, None)
    for i in tree.query(outline.buffer(12)):
        o = points[i]
        if "agl" in o and too_high(t, o["agl"]):
            continue
        if o.get("planned") and not by_floors(t["floors"], False):
            continue
        if outline.distance(Point(o["x"], o["y"])) < (MARK if "agl" in o else 3):
            listed = "agl" not in o
            best = max(best, (listed, o["height"] if listed else o["agl"], (o["x"], o["y"])))
    return best


def unexplained(towers, points) -> list[dict]:
    """The measured points no tower near them already reaches."""
    parts = [(Polygon(p["ring"]), p["top"]) for t in towers for p in t["parts"] if p["top"] > 40]
    tree = shapely.STRtree([a for a, _ in parts])
    out = []
    for o in points:
        here, goal = Point(o["x"], o["y"]), o.get("height") or o["agl"]
        near = tree.query(here.buffer(NEAR), predicate="intersects")
        if not any(abs(parts[i][1] - goal) < 0.15 * goal for i in near):
            out.append(o)
    return out


def raise_blanks(towers, known, obstacles) -> None:
    """Heights for the plain buildings no city record covers."""
    points = known + [o for o in obstacles if o["type"].startswith("BLDG")]
    points = unexplained(towers, points)
    tree = shapely.STRtree([Point(o["x"], o["y"]) for o in points])
    for t in towers:
        if t["mapped"] or "bin" in t or t.get("made") or t["use"] in FLAT:
            continue
        office = t["use"] in ("office", "commercial")
        listed, height, at = measured(t, points, tree)
        height = height or by_floors(t["floors"], office)
        # a mark a third over a measured roof is a mast's; far over it, a new tower's on its site
        if height < max(45.0, (1.7 if t.get("flown") and not listed else 1.25) * t["height"]):
            continue
        body = t["parts"][0]
        ring = body["ring"]
        if listed and t.get("flown") and t["height"] > NEWER * height:  # it was going up then
            t["parts"][-1]["top"] = t["height"] = height
            continue
        if not office and abs(prisms.area(ring)) > BLOCK:
            block = {**body, "top": min(PODIUM, 0.3 * height)}
            t["parts"] = [block, {**body, "ring": on_block(ring, at), "top": height}]
            t["guess"] = "a tower on its block"
        else:
            t["parts"] = [{**body, "top": height}]
        t["height"] = height


def fill_blanks(towers) -> None:
    """A large building no source has a height for, mostly put up since the LiDAR was flown, is as
    high as its kind is built today (UNVERIFIED)."""
    for t in towers:
        ring = t["parts"][0]["ring"]
        if t["height"] <= 1.0 and not t.get("made") and abs(prisms.area(ring)) > HALL:
            t["height"] = t["parts"][0]["top"] = TODAY.get(t["use"], ANY)
            t["guess"] = "its height"


def settle(towers, known) -> list[str]:
    """Heights of the listed towers. Returns a line for every listed tower that has no building."""
    polys, owner = [], []
    for i, t in enumerate(towers):
        for p in t["parts"]:
            polys.append(Polygon(p["ring"]))
            owner.append((i, p["top"]))
    tree = shapely.STRtree(polys)
    lost = []
    for e in known:
        here = Point(e["x"], e["y"])
        goals = [e["height"], *(e[k] for k in ("tip", "roof") if k in e)]
        tops = {}
        for k in tree.query(here.buffer(NEAR)):
            if polys[k].distance(here) < NEAR:
                i, top = owner[k]
                tops[i] = max(tops.get(i, 0.0), top)
        off = {i: min(abs(top - g) / g for g in goals) for i, top in tops.items()}
        away = {i: math.dist((e["x"], e["y"]), (towers[i]["x"], towers[i]["y"])) for i in off}
        best = min(off, key=lambda i: (round(off[i], 2), away[i]), default=None)
        if best is None or off[best] > OTHER:
            lost.append(f"{e['name']} ({e['height']:.0f} m) at {e['x']:.0f}, {e['y']:.0f}")
            continue
        towers[best].setdefault("known", e["name"])
        if off[best] > SAME and not towers[best].get("made"):
            stretch(towers[best], e["height"])
    return lost
