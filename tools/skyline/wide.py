"""The lamps of the country round the plain: thin lights along the real roads to the west, north and
south, where the lamps of lights.py end (fetch.py BOX, and what an eye on the campus sees).

    python tools/skyline/wide.py DATA HEIGHTS.tif PLAIN_LAMPS.json OUT.glb

DATA/roads_wide.parquet: the roads of fetch.py's map in the box WIDE (fetched once).
HEIGHTS.tif: the heights of tools/town/horizon.py (fetched once). PLAIN_LAMPS.json: where the plain
has lamps, [x, z] in the viewer's frame (tools/web-export/lamps_out.mjs).
tools/web-export/skyline_pack.mjs puts OUT.glb into plain.glb as a mesh of its own,
BD_plain_lamps_wide.

Near a place as many lamps stand on a square kilometre as at the edge of the plain (NEAR), farther
out fewer, and none past END. Where the roads lie thin, so do the lamps. How many there are, their
colours and which ones are kept are UNVERIFIED, as in lights.py. Needs duckdb, numpy, pyproj,
shapely and Pillow.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import glb
import lights
import numpy as np
import plain
import shapely
import sources

sys.path.insert(0, str(Path(__file__).parents[1] / "town"))
import horizon  # noqa: E402

WIDE = -74.58, -73.93, 40.55, 41.14  # degrees: west, east, south, north
KINDS = "motorway", "trunk", "primary", "secondary", "tertiary", "residential", "unclassified"
PLACES = (0.0, 0.0), (-80.0, -7040.0)  # Montclair's campus and Bloomfield, metres east and north
NEAR = 40.0, 3000.0  # lamps on a square kilometre, so many metres from a place; fewer by the square
TOWN = 200.0  # lamps on a square kilometre of a town whose every road has its lamps (lights.STEP)
END = 15_000.0, 24_000.0  # metres from a place: they thin out to none
AROUND = 600.0  # metres: the plain's own lamps so near count
LITE = 1300  # lamps that the light file keeps


def fetch(folder: Path) -> None:
    import duckdb
    from fetch import OVERTURE

    for key in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN"):
        os.environ.pop(key, None)  # the bucket refuses a signed request it does not know
    con = duckdb.connect()
    con.execute(f"SET home_directory='{folder}'; INSTALL httpfs; LOAD httpfs; INSTALL spatial")
    con.execute("LOAD spatial; SET s3_region='us-west-2'; SET threads=2; SET memory_limit='2GB'")
    west, east, south, north = WIDE
    con.execute(
        f"""COPY (SELECT class, ST_AsWKB(geometry) AS wkb
        FROM read_parquet('{OVERTURE}transportation/type=segment/*', hive_partitioning=1)
        WHERE bbox.xmin > {west} AND bbox.xmax < {east} AND bbox.ymin > {south}
        AND bbox.ymax < {north} AND class IN {KINDS})
        TO '{folder / "roads_wide.parquet"}' (FORMAT PARQUET)"""
    )


def wanted(away: np.ndarray) -> np.ndarray:
    """Lamps on a square kilometre of a town, so many metres from the nearest place."""
    many, near = NEAR
    t = np.clip((away - END[0]) / (END[1] - END[0]), 0, 1)
    return many * np.minimum(1.0, near / np.maximum(away, 1.0)) ** 2 * (1 - t * t * (3 - 2 * t))


def has(points: np.ndarray, plains: np.ndarray, around=AROUND) -> np.ndarray:
    """How many of the plain's own lamps stand on a square kilometre round each point."""
    tree = shapely.STRtree(shapely.points(plains))
    at, _ = tree.query(shapely.points(points), predicate="dwithin", distance=around)
    return np.bincount(at, minlength=len(points)) / (np.pi * (around / 1000) ** 2)


def choose(points: np.ndarray, plains: np.ndarray, chance) -> tuple[np.ndarray, np.ndarray]:
    """Which of the lamps along the roads are kept, and how far each is from the nearest place."""
    away = np.min([np.hypot(points[:, 0] - x, points[:, 1] - y) for x, y in PLACES], axis=0)
    some = wanted(away) / TOWN > chance.random(len(points))
    some &= np.abs(points).max(axis=1) > plain.EDGE  # round the campus the plain has every lamp
    at = np.flatnonzero(some)
    left = 1 - has(points[at], plains) / wanted(away[at])
    at = at[left > chance.random(len(at))]
    return at, away[at]


def heights(points: np.ndarray, cache: Path) -> np.ndarray:
    """The ground under each point, or the net of the viewer where that lies higher."""
    xs, zs = horizon.axis(*horizon.X), horizon.axis(*horizon.Z)
    flat = [(x, -y) for x, y in points]
    low = np.maximum(horizon.samples(flat, cache), 0) - horizon.DROP * (points**2).sum(axis=1)
    corners = horizon.net(xs, zs, horizon.samples([(x, z) for z in zs for x in xs], cache))
    y = np.reshape(corners, (len(zs), len(xs)))
    i = np.clip(np.searchsorted(xs, points[:, 0]) - 1, 0, len(xs) - 2)
    j = np.clip(np.searchsorted(zs, -points[:, 1]) - 1, 0, len(zs) - 2)
    s = (points[:, 0] - np.take(xs, i)) / (np.take(xs, i + 1) - np.take(xs, i))
    t = (-points[:, 1] - np.take(zs, j)) / (np.take(zs, j + 1) - np.take(zs, j))
    a, b, c, d = y[j, i], y[j, i + 1], y[j + 1, i], y[j + 1, i + 1]
    # the two triangles of a cell meet on the line from b to c (viewer/horizon-math.js netOf)
    upper, lower = a + s * (b - a) + t * (c - a), d + (1 - s) * (c - d) + (1 - t) * (b - d)
    return np.maximum(low, np.where(s + t < 1, upper, lower))


def lamps(roads, plains: np.ndarray, cache: Path) -> list[tuple]:
    chance = np.random.default_rng(11)
    found = [lights.along(r, lights.STEP, chance.uniform(0, lights.STEP)) for r in roads]
    points = np.vstack([f for f in found if len(f)])
    kept, away = choose(points, plains, chance)
    at = points[kept] + chance.uniform(-7, 7, (len(kept), 2))
    at = np.column_stack([at, heights(at, cache) + lights.POLE])
    kind, shine = lights.kinds_of(at, chance)
    # one far out stands for a whole quarter, as the plain's do
    shine = np.clip(shine * np.sqrt(np.maximum(1.0, away / NEAR[1])), 12, 127).astype(int)
    found = zip(at.tolist(), kind, shine, strict=True)
    return plain.bright([(*p, lights.LAMPS[k][1], int(b)) for p, k, b in found], LITE)


def main(folder: str, cache: str, own: str, out: str) -> None:
    if not (Path(folder) / "roads_wide.parquet").exists():
        fetch(Path(folder))
    if not Path(cache).exists():
        horizon.fetch(cache)
    plains = np.array(json.loads(Path(own).read_text()), float) * (1, -1)
    found = lamps(sources.roads(Path(folder), "roads_wide"), plains, Path(cache))
    print(glb.write_lamps(Path(out), found, "BD_plain_lamps_wide"))


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    main(*sys.argv[1:])
