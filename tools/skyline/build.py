"""Build what one sees from the campus toward New York, as two compact files: the skyline, the
towers of New York, Jersey City and the Palisades, and the plain before it, its large buildings,
its masts and rows of its houses and trees.

    python3 tools/skyline/build.py DATA_DIR OUT_DIR

DATA_DIR: what fetch.py, terraces.py and roofs.py wrote. Writes OUT_DIR/skyline.glb and
OUT_DIR/plain.glb without compression; tools/web-export/skyline_pack.mjs packs them into
models/main.

The towers stand in the model's frame (metres; x east, y north, z over the sea). The model's far
ground sinks with the earth's curve, so the towers sink with it (DROP). Needs duckdb, numpy,
Pillow, pyproj and shapely.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import glb
import heights
import kinds
import lights
import made
import numpy as np
import order
import plain
import prisms
import sources
from fetch import BOX
from shapely.geometry import Polygon

HERE = Path(__file__).parent
DROP = 6.83e-8  # metres for each metre of distance squared: the earth's curve less refraction
NEAR = 10_000.0  # metres: nearer buildings are in the context model (farcut.mjs, FAR_M)
GROUND = (-1414.0, 23336.0, -17910.0, 3330.0)  # west, east, south, north: the
# far ground's ends when the towers were chosen. It reaches 10 km west and north since
# tools/farview/build_west.py: put that here with the next build of the towers
ALOFT = 0.0025  # radians: a wider gap between that end and a building's foot shows from the campus
LOW = 30.0  # metres over the ground: a lower building shows from nowhere
TOLERANCE = 1.0  # metres: a corner that moves the outline by less goes
SLIM = 4.5  # metres: a narrower part is a mast
EYES = [  # where people look from: the east edge of the campus, then the air over it
    (200, -60, 127),
    (60, -30, 165),
    (-41, 47, 250),
    (1300, 1200, 400),
    (1300, -1400, 400),
    (-1300, 1200, 600),
    (-1300, -1400, 600),
    (0, 0, 600),
]
# and how many picture points of 0.1 milliradians a face must show from each
LEAST = [6, 6, 11, 11, 11, 18, 18, 18]
PLACES = [  # and what the order of the near plain is right for
    (0, 0),
    (1500, 0),
    (900, -1300),
    (1000, 1200),
    (-900, 1300),
    (-1100, -1000),
]
BRIDGE = (21139, -957), (20103, -702), 184.0, 85.0  # George Washington Bridge: towers, top, sag


def drop(x, y):
    return DROP * (x * x + y * y)


def aloft(x: float, y: float, high: float) -> float:
    """How high a place past the end of the model's ground hangs over that end, in radians, seen
    from `high` metres over the campus (viewer/skyline-math.js aloft): 0 on the ground."""
    west, east, south, north = GROUND
    ends = ((x, east if x > 0 else west), (y, north if y > 0 else south))
    k = min([1.0, *(end / v for v, end in ends if v)])
    d = math.hypot(x, y)
    return (1 - k) * (high / (k * d) - DROP * d)


def gather(folder: Path) -> list[dict]:
    """The towers with their corrected heights and shapes."""
    ground = sources.Ground(folder)
    own = json.loads((HERE / "towers.json").read_text())
    known = json.loads((HERE / "known.json").read_text())["towers"]
    for e in known:
        e["x"], e["y"] = map(float, sources.to_model(*e["at"]))
    towers = made.correct(
        sources.towers(folder, BOX, low=True), own["towers"], sources.to_model, ground
    )
    heights.measured_roofs(towers, json.loads((folder / "roofs.json").read_text()))
    heights.raise_blanks(towers, known, sources.obstacles(folder))
    heights.fill_blanks(towers)
    made.looks(towers, own["looks"])
    for line in heights.settle(towers, known):
        print(f"no building for {line}")
    cut = json.loads((folder / "terraces.json").read_text())
    for t in towers:
        if t["id"] in cut and len(t["parts"]) == 1 and not t.get("made"):
            heights.step(t, cut[t["id"]])
        settle_down(t["parts"])
    towers += sources.masts(sources.obstacles(folder), towers, own.get("masts", ()))
    for t in towers:
        t["foot"] = t["ground"] - drop(t["x"], t["y"])
    return towers


def settle_down(parts: list[dict]) -> None:
    """A part with nothing under it goes down to what is there: no tower hangs in the air."""
    shapes = [Polygon(p["ring"]).buffer(0) for p in parts]
    for p, s in zip(parts, shapes, strict=True):
        if p["low"] <= 1:
            continue
        middle = s.representative_point()
        under = [
            q["top"]
            for q, r in zip(parts, shapes, strict=True)
            if q is not p and q["low"] < p["low"] and r.contains(middle)
        ]
        p["low"] = min(p["low"], max(under, default=0.0))


def split(face, z: float):
    """A flat face cut at a height: what is under it and what is over it."""
    out = []
    for sign in (1, -1):
        ring = []
        for a, b in zip(face, face[1:] + face[:1], strict=True):
            da, db = sign * (z - a[2]), sign * (z - b[2])
            if da >= -1e-6:
                ring.append(a)
            if (da > 1e-6 and db < -1e-6) or (da < -1e-6 and db > 1e-6):
                f = da / (da - db)
                ring.append((*(a[i] + f * (b[i] - a[i]) for i in (0, 1)), z))
        out.append(ring if len(ring) > 2 else None)
    return out


def body(p: dict, fine=TOLERANCE) -> list:
    """The faces of one part, heights over the tower's ground. A slim part gives none."""
    ring = prisms.tidy(p["ring"], min(fine, 0.12 * math.sqrt(abs(prisms.area(p["ring"])))))
    if len(ring) < 3 or p["top"] - p["low"] < 0.5:
        return []
    low = p["low"] if p["low"] > 0 else -12.0  # under the ground of a sloping site
    if "upper" in p:
        return prisms.taper(p["ring"], low, p["upper"], p["top"])
    if p.get("under"):
        return prisms.folded(p["ring"], low, p["top"], p["under"])
    return prisms.solid(ring, low, p["top"], p["shape"], p["rise"], p["toward"])


def slim(p: dict) -> tuple | None:
    """(x, y, half width at the foot, half width at the top) of a mast."""
    if "strip" in p:
        return (*prisms.middle(p["ring"]), *p["strip"])
    _, along, left = prisms.box(p["ring"])
    long, wide = along[1] - along[0], left[1] - left[0]
    if long > SLIM or p["top"] - p["low"] < 2 * long:
        return None
    half = (long + wide) / 4
    thin = 0.25 * half if p["shape"] in ("pyramidal", "dome", "onion") else half
    return (*prisms.middle(p["ring"]), half, thin)


def at_height(bands, z: float) -> dict:
    """The last of the bands (towers.json: tints, glow) that a height lies in."""
    found = {}
    for g in bands or ():
        if g.get("above", 0) <= z <= g.get("below", 1e9):
            found = g
    return found


def dressed(t: dict, own: dict, z: float, level=False) -> dict:
    """A part's look at one height: its tint there, and the light on it at night."""
    tint, glow = at_height(t.get("tints"), z), at_height(t.get("glow"), z)
    out = {**own, **{k: tint[k] for k in ("colour", "glass") if k in tint}}
    if level:
        out |= {"use": kinds.NONE, "glass": 0.0}
        glow = {}
    out["glow"] = (*glow["colour"], glow["share"]) if glow else (0.0, 0.0, 0.0, 0.0)
    return out | {"ground": t["ground"]}


def faces_of(towers: list[dict]):
    """Every face that turns to one of the eyes: corners, looks, and the number of its tower."""
    faces, looks, group = [], [], []
    for number, t in enumerate(towers):
        base = kinds.look(t)
        foot = t["foot"]
        bands = [*t.get("glow", ()), *t.get("tints", ())]
        cuts = sorted({g[k] for g in bands for k in ("above", "below") if g.get(k)})
        found, dress = [], []
        for p in t["parts"]:
            own = kinds.part_look(t, base, p)
            mast = slim(p) if "upper" not in p else None
            if p.get("air"):
                own = {**own, "glass": p["air"]}
            if mast:
                found.append(("mast", mast, p["low"], p["top"]))
                dress.append(dressed(t, own, (p["low"] + p["top"]) / 2))
                continue
            for face in body(p, t.get("fine", TOLERANCE)):
                pieces = [face]
                for z in cuts:
                    pieces = [q for f in pieces for q in split(f, z) if q]
                for f in pieces:
                    n = prisms.normal(f)
                    size = math.hypot(*n)
                    if size < 1.0:
                        continue
                    here, slope = own, n[2] / size
                    if p.get("roof") and slope > 0.2:
                        here = {**own, "colour": kinds.tame(kinds.rgb(p["roof"]))}
                    middle = sum(c[2] for c in f) / len(f)
                    here = dressed(t, here, middle, level=slope > 0.9)
                    if p.get("shine") and ("upper" in p or 0.2 < slope <= 0.9):
                        colour, share = p["shine"]
                        here["glow"] = (*kinds.rgb(colour), share)
                    found.append([(x, y, z + foot) for x, y, z in f])
                    dress.append(here)
        for f, d in zip(found, dress, strict=True):
            if f[0] == "mast":
                (x, y, wide, thin), low, top = f[1:]
                f = [(x, y, low + foot), (x, y, top + foot)]
                d = {**d, "mast": (wide, thin)}
            faces.append(f)
            looks.append(d)
            group.append(number)
    return faces, looks, group


def cover(ground, eye, reach=33_000.0, step=100.0):
    """The height angle of the ground in front of a place, as order.seen asks for it."""
    away = np.arange(1500.0, reach, step)
    fine = np.radians(0.1)
    round_ = np.arange(0, 2 * np.pi, fine)
    x = eye[0] + np.outer(np.sin(round_), away)
    y = eye[1] + np.outer(np.cos(round_), away)
    z = ground(x, y) - drop(x, y)
    high = np.maximum.accumulate((z - eye[2]) / away, axis=1)

    def ridge(_, bearings, distances):
        i = np.round(np.mod(bearings, 2 * np.pi) / fine).astype(int) % len(round_)
        j = np.clip((np.asarray(distances) - 1500 - 2 * step) / step, 0, len(away) - 1).astype(int)
        return high[i, j]

    return ridge


def mast_face(line, wide, thin):
    """A mast as a flat face square to the view from the campus, for order and sight."""
    (x, y, low), (_, _, top) = line
    d = math.hypot(x, y)
    rx, ry = y / d, -x / d
    wide, thin = max(wide, 0.6), max(thin, 0.6)
    return [
        (x - rx * wide, y - ry * wide, low),
        (x + rx * wide, y + ry * wide, low),
        (x + rx * thin, y + ry * thin, top),
        (x - rx * thin, y - ry * thin, top),
    ]


def turned(faces, looks, group, eyes=((0, 0),)) -> list[tuple]:
    """The faces that turn to someone, from far to near for every one of `eyes`: each with its
    flat form for sight and order, its look and its number."""
    flat = [
        mast_face(f, *d["mast"]) if "mast" in d else d.get("flat", f)
        for f, d in zip(faces, looks, strict=True)
    ]
    toward = order.turned(flat, EYES) | np.array(["mast" in d for d in looks])
    at = np.flatnonzero(toward)
    line = order.painter([flat[i] for i in at], np.asarray(group)[at], eyes)
    return [(faces[i], flat[i], looks[i], int(group[i])) for i in at[line]]


def points(drawn, ground) -> np.ndarray:
    """How many picture points each face shows from each of the EYES (a row for each)."""
    flat, line = [f for _, f, _, _ in drawn], np.arange(len(drawn))
    return np.array([order.seen(flat, line, eye, cover(ground, eye)) for eye in EYES])


def enough(drawn, shown, least=LEAST) -> list[tuple]:
    """The faces someone can see: face, look, number."""
    few = [[1 if "mast" in d else n for _, _, d, _ in drawn] for n in least]
    keep = (shown >= np.array(few)).any(axis=0)
    return [(f, d, g) for (f, _, d, g), k in zip(drawn, keep, strict=True) if k]


def shows(x: float, y: float, beyond=NEAR) -> bool:
    """Whether a place is far, and stands on the ground or the horizon for who is on the campus."""
    return math.hypot(x, y) > beyond and aloft(x, y, EYES[0][2]) < ALOFT


def far(towers: list[dict], least: float, beyond=NEAR) -> list[dict]:
    return [t for t in towers if t["height"] >= least and shows(t["x"], t["y"], beyond)]


def lamps(towers: list[dict], low: list[dict], folder: Path, ground) -> list[tuple]:
    """The lamps of the view at night: streets, tops, and the great bridge's cables. `low`: the
    buildings of the plain."""
    ridge = cover(ground, lights.EYE)
    main, small = sources.roads(folder), sources.roads(folder, "streets")
    past, near = (plain.REACH, lights.REACH[1]), (plain.EDGE, plain.REACH)
    found = lights.streets(main, ground, drop, far(towers, 25.0), ridge, reach=past)
    land = [r for r in main + small if math.hypot(*r[len(r) // 2]) < plain.REACH]
    ways = {"sector": (-180, 180), "pieces": lights.LAND}
    found += lights.streets(land, ground, drop, low, ridge, reach=near, **ways)
    found = [p for p in found if not plain.in_town(*p[:2])]
    # round the campus one sees each lamp, and no ridge stands before it
    ways |= {"reach": (0, 1.5 * plain.EDGE), "pieces": lights.TOWN, "bright": lights.ALIKE}
    town = lights.streets(land, ground, drop, low, lambda _, turn, away: 0 * turn - 9, **ways)
    found += [p for p in town if plain.in_town(*p[:2])]
    high = far(towers, 12.0, plain.REACH) + low
    marks = sources.obstacles(folder)
    found += lights.tops(marks, high, drop) + lights.halfway(marks, high)
    found += lights.necklace(*BRIDGE, drop=drop)
    return [p for p in found if aloft(*p[:2], EYES[0][2]) < ALOFT]


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    folder, out = Path(sys.argv[1]), Path(sys.argv[2])
    ground = sources.Ground(folder)
    every = gather(folder)
    towers = far(every, LOW, plain.REACH)
    city = turned(*faces_of(towers))
    low = plain.pick(every)
    plain.roof_tones(low, *sources.aerial(folder))
    rows = plain.rows(folder, low)
    faces, looks, group = faces_of(low)
    faces += [plain.sheet(r, ground, drop) for r in rows]
    looks += [{"row": r, "flat": plain.sheet(r, ground, drop, plain.THICK)} for r in rows]
    group += range(len(low), len(low) + len(rows))
    land = turned(faces, looks, group, PLACES)
    shown = points(city + land, ground)
    lights_ = lamps(every, low, folder, ground)
    chosen = enough(city, shown[:, : len(city)])
    print(report(towers, chosen))
    print(glb.write(out / "skyline.glb", chosen, [p for p in lights_ if beyond(p)]))
    chosen = plain.choose(land, shown[:, len(city) :], len(low))
    print(report(low, chosen))
    near = plain.bright([p for p in lights_ if not beyond(p)])
    print(glb.write(out / "plain.glb", chosen, near, "plain"))


def beyond(p) -> bool:
    return math.hypot(p[0], p[1]) > plain.REACH


def report(towers, chosen) -> str:
    shown = {g for _, _, g in chosen if g < len(towers) and not towers[g].get("mast")}
    rows = sum("row" in d for _, d, _ in chosen)
    size = sum(2 if "mast" in d else len(f) - 2 for f, d, _ in chosen)
    tall = sum(towers[g]["height"] >= 60 for g in shown)
    return f"{len(shown)} buildings ({tall} of 60 m or more), {rows} rows, {size} triangles"


if __name__ == "__main__":
    main()
