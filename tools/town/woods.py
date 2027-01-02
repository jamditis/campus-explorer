"""The trees of the land round a place, past its own plan, from the laser scan.

usage: python tools/town/woods.py PLACE_DIR NDSM.npz      (writes PLACE_DIR/woods.json)
NDSM.npz: the grid of tools/web-export/ndsm_ept.py round the place, CENTER=east,north of its frame
in the campus's and HALF metres each way.

The same rules as for the land round the campus (tools/web-export/fartree.py): one tree for each
patch of canopy, as high and as wide as the scan has it there. The scan is of the bare season, years
before the map, so a tree can be gone since; the kind of each is the viewer's choice: UNVERIFIED.
outskirts.py stands them on the land as it is drawn (`stand`), none on a street, a track, in water
or in a house.
"""

import base64
import json
import sys
from pathlib import Path

import blas  # noqa: F401, before numpy
import numpy as np
import shapely

ABOUT = "Trees round the place from the USGS 3DEP laser scan (tools/town/woods.py)"
SPACING = (400.0, 9.0), (900.0, 12.0), (9999.0, 16.0)  # so far from the place, patches of this side
RECORD = np.dtype([("x", "<u2"), ("y", "<u2"), ("r", "u1"), ("h", "u1")])
STEP, RADIUS, HIGH = 10, 8, 4  # steps in a metre: of a place, a crown's radius, a height
NEAR = 60.0  # metres from the place: so close to a walker a tree is one of the town's, which grows
ASIDE = 4.0  # metres: the scan's crown hangs over a street, its trunk stands beside it
FILL = 1.3  # trees.js CROWN_FILL: the crown that is drawn, over the radius in the list
SINK = 0.3  # metres: the net of the land has steps of 120 m, and a foot goes into it
ROOM = 0.5  # metres from a trunk to what it may not stand on


def pack(rows, corner) -> str:
    """Rows of (x, y, radius, height) as text, six bytes each, from the south-west `corner` on."""
    rows = np.asarray(rows, float)
    out = np.zeros(len(rows), RECORD)
    for k, name in enumerate("xy"):
        out[name] = np.clip(np.round((rows[:, k] - corner[k]) * STEP), 0, 65535)
    out["r"] = np.clip(np.round(rows[:, 2] * RADIUS), 0, 255)
    out["h"] = np.clip(np.round(rows[:, 3] * HIGH), 0, 255)
    return base64.b64encode(out.tobytes()).decode()


def unpack(text, corner) -> np.ndarray:
    a = np.frombuffer(base64.b64decode(text), RECORD)
    return np.stack([a["x"] / STEP + corner[0], a["y"] / STEP + corner[1],
                     a["r"] / RADIUS, a["h"] / HIGH], 1)  # fmt: skip


def raw(rows, origin) -> bytes:
    """Rows of (x, y, ground, radius, height) as the campus's far_trees.bin has them: float32 x, up,
    south, radius, height in the campus's frame."""
    x, y, z, r, h = np.array(rows, float).T
    return np.stack([x + origin[0], z, -y - origin[1], r, h], 1).astype("<f4").tobytes()


def read(folder):
    """The trees of a place's woods.json, or None when it has none."""
    path = Path(folder) / "woods.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text())
    return unpack(data["trees"], data["corner"])


def stand(rows, blocked, core, reach):
    """The trees that stand outside `core` and up to `reach` metres from it, with no trunk on what
    is `blocked`: one that the scan puts there goes to its edge, or out when that is far."""
    at = shapely.points(rows[:, :2])
    away = shapely.distance(core, at)
    keep = (away > 0) & (away < reach)
    rows, at = rows[keep].copy(), at[keep]
    wide = blocked.buffer(ROOM)
    shapely.prepare(wide)
    on = np.flatnonzero(shapely.contains(wide, at))
    if len(on):
        short = shapely.shortest_line(at[on], wide.boundary)
        rows[on, :2] = shapely.get_coordinates(shapely.get_point(short, 1))
        gone = on[shapely.length(short) > ASIDE]
        rows = np.delete(rows, gone, 0)
    return rows[shapely.distance(core, shapely.points(rows[:, :2])) > 0]


def measure(folder, grid):
    """The trees of the grid, in the place's frame."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "web-export"))
    import fartree

    place = json.loads((Path(folder) / "place.json").read_text())
    far = json.loads((Path(folder) / "far.json").read_text())
    data = np.load(grid)
    top, ground = (np.where(data[k] > -32768, data[k] / 100, np.nan) for k in ("b", "g"))
    half = len(top) / 2
    if "cell" in data and data["cell"] != 1:
        raise SystemExit("woods.py needs a grid with cells of 1 m (ndsm_ept.py without CELL)")
    middle = data["center"] - np.array(place["origin"])
    land = filled(ground)
    solid = roofs(far["buildings"], middle, half, top.shape)
    h = fartree.canopy(top, land, solid)
    core, out, inner = shapely.box(*place["box"]), [], 0.0
    for outer, side in SPACING:
        a = fartree.treetops(h, 1.0, half, side)
        a[:, :2] += middle
        away = shapely.distance(core, shapely.points(a[:, :2]))
        out.append(a[(away >= inner) & (away < min(outer, far["reach"])) & (away > 0)])
        inner = outer
    print("trees", [len(a) for a in out], "canopy", round(float((h > 0).mean()), 3))
    return np.concatenate(out), (middle - half).tolist()


def filled(a):
    """The grid with each hole (a house, water) at the height of the ground beside it."""
    for _ in range(400):
        if not np.isnan(a).any():
            break
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a = np.where(np.isnan(a), moved(a, dy, dx), a)
    return a


def moved(a, dy, dx):
    out = np.full_like(a, np.nan)
    n, m = a.shape
    to = np.s_[max(0, dy) : n + min(0, dy), max(0, dx) : m + min(0, dx)]
    out[to] = a[max(0, -dy) : n + min(0, -dy), max(0, -dx) : m + min(0, -dx)]
    return out


def roofs(buildings, middle, half, shape):
    """Which cells of the grid lie under a building, or beside its wall."""
    from PIL import Image, ImageDraw

    image = Image.new("1", shape[::-1])
    pen = ImageDraw.Draw(image)
    for ring, _ in buildings:
        wide = shapely.Polygon(ring).buffer(1.5, join_style="mitre")
        pen.polygon([(x - middle[0] + half, half - y + middle[1])
                     for x, y in wide.exterior.coords], fill=1)  # fmt: skip
    return np.array(image)


def main(folder, grid):
    rows, corner = measure(folder, grid)
    data = {"about": ABOUT, "source": "USGS 3DEP, public domain", "corner": corner,
            "trees": pack(rows, corner)}  # fmt: skip
    path = Path(folder) / "woods.json"
    path.write_text(json.dumps(data, separators=(",", ":")) + "\n")
    print(len(rows), "trees,", path.stat().st_size, "bytes")


if __name__ == "__main__":
    main(*sys.argv[1:])
