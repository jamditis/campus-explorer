"""The streets and car parks past campus, as a map of distances (models/main/streetmap.webp).

    python tools/web-export/streetmap.py OUT.webp DUMP_DIR OSM.json...
    python tools/web-export/streetmap.py --box X0,Y0,X1,Y1 OUT.webp DUMP_DIR OSM.json...

With --box only that box (model metres) is made anew and OUT keeps the rest: for a new area whose
streets must go. The dump and the extract then need to hold only the box and what lies near it.

The viewer (look.js) draws asphalt on the open ground where this map is above zero. One grey pixel
holds the distance to the nearest street edge, positive on the street, so a street has an even width
and a sharp edge at any zoom from a map of 2 m cells: a picture of the streets at that size came out
as a row of blots.

OSM.json: OpenStreetMap (ODbL) from tools/evidence/fetch.py osm; several files may overlap.
DUMP_DIR: the tiles of a built site (site.sh), from `tools/evidence/dump_tiles.mjs DUMP_DIR -2000
-2000 2000 2000 SITE/models/main --no-instances` (tiles.json, tiles.bin). A street the model
draws itself is left out, and so is all that lies on campus or in a scripted area.
Widths are the `width` tag, else from the lanes, else from the kind of street: UNVERIFIED.
Needs numpy and Pillow.
"""

import json
import math
import re
import sys
from pathlib import Path

import numpy as np

HALF, RES = 2000.0, 2048  # metres either way of the origin, pixels: as landcover.webp
REACH = 4.0  # metres kept either side of an edge: two cells, what the texture filter reads
ZERO, SCALE = 128, 31.75  # the pixel value at the edge, and per metre
LANE = 3.65
# metres, kerb to kerb, for a street with no width and no lanes on record. UNVERIFIED: read off
# common local widths, not measured here
WIDTH = {
    "motorway": 14.0,
    "trunk": 11.0,
    "primary": 13.0,
    "secondary": 12.0,
    "tertiary": 10.5,
    "residential": 8.5,
    "unclassified": 8.0,
    "living_street": 7.0,
    "service": 5.0,
}
SMALL = {"driveway": 3.0, "parking_aisle": 6.0, "alley": 4.0}  # service=*
STEP, SHORT = 2.0, 16.0  # metres: samples along a street, and the shortest piece worth drawing
TOUCH = 0.4  # share of a car park's edge that may lie on what the model draws


def width(tags):
    """The street's width in metres, or None for what is no street on the ground."""
    kind = tags.get("highway", "").removesuffix("_link")
    if kind not in WIDTH or tags.get("tunnel", "no") != "no" or tags.get("covered") == "yes":
        return None
    if re.fullmatch(r"\d+(\.\d+)?( ?m)?", tags.get("width", "")):
        return float(tags["width"].removesuffix("m"))
    if kind in ("motorway", "trunk") or tags["highway"].endswith("_link"):
        lanes = tags.get("lanes", "")
        if lanes.isdigit():
            return int(lanes) * LANE + 3.0  # and its shoulders
        if tags["highway"].endswith("_link"):
            return LANE + 3.0
    if kind == "service":
        return SMALL.get(tags.get("service"), WIDTH[kind])
    return WIDTH[kind]


def missing(line, have):
    """The parts of `line` where `have(x, y)` says that the model has no street."""
    pts = []
    for a, b in zip(line, line[1:], strict=False):
        n = max(1, math.ceil(math.dist(a, b) / STEP))
        pts += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    pts.append(line[-1])
    parts, run = [], []
    for p in pts:
        if have(*p):
            parts.append(run)
            run = []
        else:
            run.append(p)
    parts.append(run)
    long = lambda r: sum(math.dist(a, b) for a, b in zip(r, r[1:], strict=False))  # noqa: E731
    # a short whole street (a drive) stays; a short leftover of a longer one does not
    return [r for r in parts if len(r) > 1 and (len(r) == len(pts) or long(r) >= SHORT)]


def open_lot(ring, have):
    """Whether the car park `ring` (its first point not said again) is one that the model does not
    have. A corner of it may touch a road that the model has; its middle and most of its edge may not."""
    mid = [sum(v) / len(ring) for v in zip(*ring, strict=True)]
    edge = []
    for a, b in zip(ring, ring[1:] + ring[:1], strict=True):
        n = max(1, math.ceil(math.dist(a, b) / STEP))
        edge += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    return not have(*mid) and sum(have(*p) for p in edge) < TOUCH * len(edge)


def field(streets, lots, half=HALF, res=RES):
    """Metres to the nearest street edge at the middle of each cell, row 0 in the north, within
    REACH. `streets`: (line, width); `lots`: rings."""
    cell = 2 * half / res
    out = np.full((res, res), -REACH, np.float32)

    def window(xs, ys, pad):
        c0, c1 = (
            max(0, int((min(xs) - pad + half) / cell)),
            int((max(xs) + pad + half) / cell) + 1,
        )
        r0, r1 = (
            max(0, int((half - max(ys) - pad) / cell)),
            int((half - min(ys) + pad) / cell) + 1,
        )
        c1, r1 = min(c1, res), min(r1, res)
        if c0 >= c1 or r0 >= r1:
            return None
        x = (np.arange(c0, c1) + 0.5) * cell - half
        y = half - (np.arange(r0, r1) + 0.5) * cell
        return np.s_[r0:r1, c0:c1], *np.meshgrid(x, y)

    def to_segment(x, y, a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = np.clip(((x - a[0]) * dx + (y - a[1]) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
        return np.hypot(x - a[0] - t * dx, y - a[1] - t * dy)

    for line, wide in streets:
        for a, b in zip(line, line[1:], strict=False):
            w = window((a[0], b[0]), (a[1], b[1]), wide / 2 + REACH)
            if w:
                at, x, y = w
                np.maximum(out[at], wide / 2 - to_segment(x, y, a, b), out=out[at])
    for ring in lots:
        w = window([p[0] for p in ring], [p[1] for p in ring], REACH)
        if not w:
            continue
        at, x, y = w
        d, inside = np.full(x.shape, REACH), np.zeros(x.shape, bool)
        for a, b in zip(ring, [*ring[1:], ring[0]], strict=True):
            d = np.minimum(d, to_segment(x, y, a, b))
            if a[1] != b[1]:
                cross = (a[1] > y) != (b[1] > y)
                inside ^= cross & (x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0])
        np.maximum(out[at], np.where(inside, d, -d), out=out[at])
    return np.clip(out, -REACH, REACH)


def encode(d):
    return np.round(ZERO + np.clip(d, -REACH, REACH) * SCALE).astype(np.uint8)


def metres(v):
    """What the viewer reads back from a pixel (look.js)."""
    return (v.astype(np.float32) - ZERO) / SCALE


def patched(old, new, box, half=HALF):
    """`old` with the cells of `new` whose middles lie in the box (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = box
    at = (np.arange(len(old)) + 0.5) * 2 * half / len(old) - half
    rows, cols = (-at >= y0) & (-at <= y1), (at >= x0) & (at <= x1)
    return np.where(np.outer(rows, cols), new, old)


def paved(dump, half=HALF, cell=1.0):
    """A grid of `cell` metres, row 0 in the south: where the model's own tiles have paving."""
    from PIL import Image, ImageDraw

    n = round(2 * half / cell)
    img = Image.new("1", (n, n))
    draw = ImageDraw.Draw(img)
    head = json.loads((dump / "tiles.json").read_text())
    tris = np.fromfile(dump / "tiles.bin", np.float32).reshape(-1, 3, 3)
    far = re.compile(r"^(skirt|far_|farfield)")
    for e in head["entries"]:
        if e.get("cat") not in ("asphalt", "concrete", "pavers", "brick") or far.match(e["tile"]):
            continue
        if re.search(r"terrain|dtm|roof|wall|MID_", e["mesh"], re.I):
            continue
        t = tris[e["offset"] : e["offset"] + e["tris"]]
        nrm = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        for tri in t[np.abs(nrm[:, 2]) > 0.7 * np.linalg.norm(nrm, axis=1)]:
            draw.polygon([((x + half) / cell, (y + half) / cell) for x, y, _ in tri], fill=1)
    return np.array(img)


def main(out, dump, *files, box=None):
    from PIL import Image, ImageDraw

    ways, nodes, rels = {}, {}, {}
    for f in files:
        for e in json.loads(Path(f).read_text())["elements"]:
            if e["type"] == "node":
                nodes[e["id"]] = (e["x"], e["y"])
            elif e.get("tags"):
                (ways if e["type"] == "way" else rels)[e["id"]] = e
            elif e["type"] == "way":
                ways.setdefault(e["id"], e)
    line = lambda w: [nodes[n] for n in w["nodes"] if n in nodes]  # noqa: E731
    have = paved(Path(dump))
    # campus and the scripted areas have streets of their own; what is missing there was left out
    # on purpose, or is known and listed in docs/ROADMAP.md
    ours = Image.new("1", have.shape)
    draw = ImageDraw.Draw(ours)
    rings = [
        line(w)
        for w in ways.values()
        if w.get("tags", {}).get("amenity") == "university" and w["nodes"][0] == w["nodes"][-1]
    ]
    rings += [
        line(ways[m["ref"]])
        for r in rels.values()
        if r["tags"].get("amenity") == "university"
        for m in r["members"]
        if m["type"] == "way" and m["role"] == "outer" and m["ref"] in ways
    ]
    areas = Path(__file__).resolve().parents[2] / "blender/scripted"
    for f in sorted(areas.glob("*/footprint.json")):
        ring = json.loads(f.read_text()).get("footprint")
        if ring:
            rings.append([tuple(p[:2]) for p in ring])
    for ring in rings:
        if len(ring) > 2:
            draw.polygon([(x + HALF, y + HALF) for x, y in ring], fill=1)
    ours = np.array(ours)

    def drawn(x, y):
        c, r = int(x + HALF), int(y + HALF)
        if not (0 <= c < have.shape[1] and 0 <= r < have.shape[0]):
            return False
        return bool(ours[r, c] or have[max(0, r - 3) : r + 4, max(0, c - 3) : c + 4].any())

    streets, lots, total = [], [], 0.0
    for w in ways.values():
        tags, pts = w.get("tags", {}), line(w)
        wide = width(tags)
        if wide and len(pts) > 1:
            parts = missing(pts, drawn)
            streets += [(p, wide) for p in parts]
            total += sum(math.dist(a, b) for p in parts for a, b in zip(p, p[1:], strict=False))
        elif tags.get("amenity") == "parking" and tags.get("parking", "surface") == "surface":
            if len(pts) > 3 and pts[0] == pts[-1]:
                if open_lot(pts[:-1], drawn):
                    lots.append(pts[:-1])
    pixels = encode(field(streets, lots))
    if box:
        pixels = patched(np.array(Image.open(out).convert("L")), pixels, box)
    Image.fromarray(pixels, "L").save(out, quality=90, method=6)  # 6 cm off on average
    print(
        f"street map: {total / 1000:.0f} km of streets, {len(lots)} car parks, {Path(out).stat().st_size} bytes"
    )


if __name__ == "__main__":
    args, part = sys.argv[1:], None
    if args[:1] == ["--box"]:
        part, args = [float(v) for v in args[1].split(",")], args[2:]
    if len(args) < 3:
        sys.exit(__doc__)
    main(*args, box=part)
