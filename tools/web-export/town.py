"""The town and the woods round the campus: every house that stands there with its own roof, and every wood and yard tree
where the laser scan has canopy. Writes
  OUT/far_trees.bin       Float32 [x, y, z, crown radius, height] per tree (three.js axes)
  RAW/far_houses.raw.glb  houses, which build_web.sh compresses into far_houses.glb

- A house comes from OpenStreetMap, or from Microsoft's Global ML Building Footprints (ODbL, both credited in the viewer)
  where that has none. Its walls and roof are fitted to USGS 3DEP LiDAR (farhouse.py); with no scan over it, its height
  comes from the map's tags or from the footprint's own estimate, and it goes into a mesh named UNVERIFIED.
- A tree comes from the same scan (fartree.py): patches of canopy off the buildings, small ones near the campus and wide
  ones far off (SPACING). The scan is of 2017 (2014 in the south-west); the kind of each tree is the viewer's choice.
- Nothing stands inside the outline of a scripted area (blender/scripted/<area>/footprint.json), which builds its own
  houses and trees, and no building inside the university's outline on the map: the tiles have all of them. In the site
  build ground_far.mjs asks the tiles themselves, so a house or tree that a later area builds leaves the town by itself.
- A cemetery beside the campus gets rows of plain stones off its lanes (farstone.py), in the same UNVERIFIED mesh.
- A roof has the tone that the state's 2020 aerial shows, held against the streets in it (farhouse.py `tone`). Beyond the
  aerial, a roof's tone, and every wall's, is a choice by place in the shares of the houses that were looked at: UNVERIFIED.

usage: OSM=folder FOOTPRINTS=footprints.geojsonl NDSM=ndsm_b17.npz,ndsm_b14.npz ORTHO=ortho2020 OUT=models/main RAW=folder
       python town.py
OSM: map extracts (.osm); FOOTPRINTS: GeoJSON lines; NDSM: grids of ndsm_ept.py, the first that has a value counts
(town_fetch.py gets all of them); ORTHO: an aerial as tools/evidence/fetch.py writes it, NAME.png with its box in NAME.json
(left out: every roof by place). Run with a Python that has pyproj, shapely, numpy and Pillow.
"""

import json
import math
import os
import struct
import sys
import zlib
from pathlib import Path

import farhouse
import farstone
import fartree
import numpy as np
from osm_read import read_osm, to_model
from PIL import Image
from shapely import (
    STRtree,
    contains_xy,
    get_coordinates,
    line_interpolate_point,
    line_locate_point,
    points,
    unary_union,
)
from shapely.geometry import LineString, Polygon

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "blender" / "scripted"))
import layout  # noqa: E402

HALF, EDGE = 2000.0, 1960.0  # the skirt's half side, and how far out a house or tree stands on it
AXIS = ((-50.0, -300.0), (0.0, 1000.0))  # the middle line of the campus, for distances from it
SPACING = (
    (620.0, 9.0),
    (1000.0, 12.0),
    (9999.0, 16.0),
)  # up to so far from it, patches of this side (m)
PLAIN = 900.0  # from here on a house is one rectangle, without its wings
STONES = 260.0  # up to here a cemetery has headstones: farther off nobody sees one
BESIDE = (
    45.0  # m from a scripted area's ground, where a visitor walks: up to here a headstone is a slab
)
CORNER = (
    8.0  # m, the radius of the corners where two lanes of a cemetery meet, as on the 2020 aerial
)
LEAST = 14.0  # m2: smaller footprints are sheds
NEWER = 100.0  # m2: from here on an outline that the scan does not show is a house built after it
# m, the carriageway of a street by its kind on the map (landcover.py draws the same)
ROADS = {
    "motorway": 14,
    "trunk": 12,
    "primary": 11,
    "secondary": 9,
    "tertiary": 8,
    "residential": 6.5,
    "unclassified": 6,
    "service": 4,
    "living_street": 5,
}
CLEAR = 1.2  # m from a wall to the middle of a trunk
SINK = 0.3  # how far a wall goes into the ground (ground_far.mjs)
# mesh by where the footprint comes from; a height that no scan measured goes into the last
OSM_MESH, MS_MESH, GUESS = "far_houses_osm", "far_houses_microsoft", "far_houses_height_UNVERIFIED"
# roof tones (farhouse.py ROOFS) where no aerial is, so many of each as it shows round the campus: houses, large buildings
SHARES = [0] * 7 + [1] * 8 + [2] * 3 + [3, 4], [0] * 4 + [1] * 5 + [2] * 5 + [5] * 6


def pick(x, y, n, salt):
    """A number below n that a place always gets."""
    return zlib.crc32(struct.pack("<iii", round(x), round(y), salt)) % n


def off_axis(x, y):
    """Distance from the campus's middle line."""
    (ax, ay), (bx, by) = AXIS
    dx, dy = bx - ax, by - ay
    t = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0, 1)
    return np.hypot(x - ax - t * dx, y - ay - t * dy)


def grids(files):
    """(top, roof, ground) in metres, NaN where no scan has a value: highest return, highest last return (a crown over a
    roof mostly lets it through), and ground with its holes filled from round about."""
    out = [None] * 3
    for f in files:
        with np.load(f) as z:
            for i, k in enumerate(("b", "bl", "g")):
                a = np.where(z[k] == -32768, np.nan, z[k] / np.float32(100)).astype("f4")
                out[i] = a if out[i] is None else np.where(np.isfinite(out[i]), out[i], a)
    g = out[2]
    step, coarse = 1, [g]
    while (
        step < 128
    ):  # means of twice the cell each time: a hole takes the finest one that has a value
        a = coarse[-1]
        a = a[: a.shape[0] // 2 * 2, : a.shape[1] // 2 * 2].reshape(
            a.shape[0] // 2, 2, a.shape[1] // 2, 2
        )
        n = np.isfinite(a).sum((1, 3))
        coarse.append(
            np.where(n > 0, np.nansum(a, axis=(1, 3)) / np.maximum(n, 1), np.nan).astype("f4")
        )
        step *= 2
    for a in reversed(range(len(coarse) - 1)):
        up = np.repeat(np.repeat(coarse[a + 1], 2, 0), 2, 1)
        up = np.pad(
            up, [(0, s - t) for s, t in zip(coarse[a].shape, up.shape, strict=True)], mode="edge"
        )
        coarse[a] = np.where(np.isfinite(coarse[a]), coarse[a], up)
    return out[0], out[1], coarse[0]


def footprints(osm, lines):
    """[(Polygon, tags, mesh)]: the map's buildings, and the footprint layer's where the map has none."""
    ways, _ = osm
    out = []
    for pts, t in ways.values():
        if "building" in t and len(pts) > 3 and pts[0] == pts[-1]:
            p = Polygon(pts)
            if p.is_valid and p.area >= LEAST:
                out.append((p, t, OSM_MESH))
    tree, mapped = STRtree([p for p, *_ in out]), [p for p, *_ in out]
    rows = [json.loads(line) for line in lines]
    for f in rows:
        if f["geometry"]["type"] != "Polygon":
            continue
        ring = f["geometry"]["coordinates"][0]
        x, y = to_model([c[0] for c in ring], [c[1] for c in ring])
        p = Polygon(list(zip(x, y, strict=True)))
        if not p.is_valid or p.area < LEAST:
            continue
        if any(
            p.intersection(mapped[i]).area > 0.3 * min(p.area, mapped[i].area)
            for i in tree.query(p)
        ):
            continue
        h = f["properties"].get("height") or 0
        out.append((p, {"ms_height": h} if h > 0 else {}, MS_MESH))
    return out


class Scan:
    """The grids round one place."""

    def __init__(self, top, roof, ground):
        self.top, self.roof, self.ground = top, roof, ground

    def round(self, box):
        """x, y, roof height and ground height of every cell in the box (x0, y0, x1, y1)."""
        c0, c1 = (int(np.clip(math.floor(v + HALF), 0, 2 * HALF - 1)) for v in (box[0], box[2]))
        r0, r1 = (int(np.clip(math.floor(HALF - v), 0, 2 * HALF - 1)) for v in (box[3], box[1]))
        s = np.s_[r0 : r1 + 1, c0 : c1 + 1]
        y, x = np.mgrid[r0 : r1 + 1, c0 : c1 + 1]
        return x + 0.5 - HALF, HALF - y - 0.5, self.roof[s], self.ground[s]

    def at(self, x, y):
        """The ground's height at a place."""
        r, c = (int(np.clip(v, 0, 2 * HALF - 1)) for v in (HALF - y, x + HALF))
        return float(self.ground[r, c])


class Aerial:
    """The roofs' tones in a picture of the land from straight above."""

    def __init__(self, name, ways):
        self.box = json.loads(Path(name + ".json").read_text())
        with Image.open(name + ".png") as im:
            self.rgb = np.asarray(im.convert("RGB"))
        streets = [
            self.of(LineString(p).buffer(2.0))
            for p, t in ways.values()
            if t.get("highway") in ("residential", "secondary", "tertiary") and len(p) > 1
        ]
        self.street = np.median([c for c in streets if c is not None], 0)

    def of(self, poly):
        """The middle colour inside an outline, or None where the picture does not reach."""
        b, (x0, y0, x1, y1) = self.box, poly.bounds if not poly.is_empty else (0, 0, 0, 0)
        if x0 >= x1 or x0 < b["x0"] or y0 < b["y0"] or x1 > b["x1"] or y1 > b["y1"]:
            return None
        k = b["mpp"]
        r, c = np.mgrid[
            int((b["y1"] - y1) / k) : int((b["y1"] - y0) / k),
            int((x0 - b["x0"]) / k) : int((x1 - b["x0"]) / k),
        ]
        on = contains_xy(poly, b["x0"] + (c + 0.5) * k, b["y1"] - (r + 0.5) * k)
        return np.median(self.rgb[r[on], c[on]], 0) if on.sum() > 12 else None

    def tone(self, poly):
        """The number of its roof's tone (farhouse.py ROOFS), or None."""
        c = self.of(poly.buffer(-1.5))
        return None if c is None else farhouse.tone(c, self.street)


def tagged(t, area, scale):
    """A height without a scan: (metres, is it stated on the map?)."""
    try:
        if t.get("height"):
            return float(t["height"].split()[0]), True
        if t.get("building:levels"):
            return float(t["building:levels"]) * 3.1 + 1, True
    except ValueError:
        pass
    if t.get("ms_height"):
        return max(2.5, float(t["ms_height"]) * scale), False
    return (7.5 if area < 300 else 10.0), False


def tallest(area, t):
    """The mean height of a roof that a footprint of that size can have: more is a crown over it, or another year's."""
    said = [
        f(float(t[k].split()[0]))
        for k, f in (("building:levels", lambda v: v * 3.5 + 4), ("height", lambda v: v + 2))
        if t.get(k, "").split()[:1] and t[k].split()[0].replace(".", "", 1).isdigit()
    ]
    return (
        max(said) if said else 11 if area < 250 else 15 if area < 600 else 24 if area < 2500 else 45
    )


def house(poly, t, mesh, scan, scale, far):
    """The faces of one house, its mesh and how its height was found; no face for a small outline over ground that the scan
    shows bare: a pool, a deck or a van. A large one there is a house built since."""
    ring = farhouse.straight(poly.exterior.coords, 0.5)
    x, y, roof, ground = scan.round(poly.buffer(8).bounds)
    on = contains_xy(poly, x, y) & np.isfinite(roof)
    round_it = contains_xy(poly.buffer(6), x, y) & ~contains_xy(poly.buffer(1), x, y)
    lie = float(np.median(ground[round_it])) if round_it.any() else float(np.median(ground))
    foot = min(lie, *(scan.at(*p) for p in ring)) - SINK
    base = (
        lie - foot
    )  # the heights of the roof count from the ground's middle; the wall reaches down to the lowest corner
    z = roof[on] - lie
    x, y = x[on], y[on]
    hit = len(z) > 0.6 * poly.area
    seen = hit and np.percentile(z, 40) > 2.0
    if hit and not seen and poly.area < NEWER:
        return [], mesh, "none"
    cap = tallest(poly.area, t)
    how = "scan"
    if seen:
        mean = float(np.percentile(z, 40))
        if mean > cap:
            mean, mesh, how, seen = cap, GUESS, "scan, held to a house's height", False
    else:
        mean, said = tagged(t, poly.area, scale)
        how = "map" if said else "estimate"
        mesh = mesh if said else GUESS
    big = poly.area > 420 or len(ring) > 14
    if big:
        return farhouse.slab(ring, mean + base, foot), mesh, how
    parts = [farhouse.whole(ring)] if far else (farhouse.rectangles(ring) or [farhouse.whole(ring)])
    if parts[0].half * parts[0].side * 4 < 0.55 * poly.area:
        parts = [farhouse.whole(ring)]
    faces, main = [], None
    for r in parts:
        found = farhouse.roof_of(r, x, y, np.minimum(z, cap + 4)) if seen else None
        r, roof_ = found or (r, farhouse.guess_roof(r, mean))
        roof_ = farhouse.Roof(roof_.kind, roof_.eave + base, roof_.ridge + base)
        end = 0
        if main is None:
            main = (r, roof_)
        elif roof_.kind == "gable" and roof_.ridge <= main[1].ridge + 0.5:
            r, end = farhouse.joined(main[0], r)
            roof_ = farhouse.Roof("gable", roof_.eave, min(roof_.ridge, main[1].ridge - 0.1))
        faces += farhouse.block(r, roof_, foot, end)
    return faces, mesh, how


def off_roads(trees, ways):
    """The trees with every trunk that the scan's patch put into a street moved to the street's edge: a crown reaches over
    it, a trunk does not stand in it."""
    lines, half = [], []
    for pts, t in ways.values():
        w = ROADS.get(t.get("highway"))
        if w and len(pts) > 1 and t.get("tunnel") != "yes":
            lines.append(LineString(pts))
            half.append(w / 2 + 0.8)
    lines, half = np.array(lines), np.array(half)
    for _ in range(2):  # twice: the edge of one street can lie in another one
        p = points(trees[:, :2])
        i, k = STRtree(lines).query(p, predicate="dwithin", distance=half.max())
        on = line_locate_point(lines[k], p[i])
        q = get_coordinates(line_interpolate_point(lines[k], on))
        d = np.hypot(*(trees[i, :2] - q).T)
        near = (d < half[k]) & (d > 0.05)
        i, k, q, d = i[near], k[near], q[near], d[near]
        trees[i, :2] = q + (trees[i, :2] - q) * (half[k] / d)[:, None]
    return trees


def off_houses(trees, houses):
    """The trees with every trunk that stands in a house, or less than CLEAR from its wall, moved out to there: a crown over a
    roof hangs over it from beside."""
    rims = np.array([p.buffer(CLEAR).exterior for p in houses])
    i, k = STRtree([p.buffer(CLEAR) for p in houses]).query(
        points(trees[:, :2]), predicate="within"
    )
    trees[i, :2] = get_coordinates(
        line_interpolate_point(rims[k], line_locate_point(rims[k], points(trees[i, :2])))
    )
    return trees


def headstones(ways, built, areas, scan):
    """[(faces, grey)] of the stones in the map's cemeteries: 2 m inside the outline, off its lanes, its buildings and the scripted ground."""
    lanes = [
        LineString(p).buffer(ROADS[t["highway"]] / 2 + 2.5)
        for p, t in ways.values()
        if t.get("highway") in ROADS and len(p) > 1
    ]
    solid = [*lanes, *(p.buffer(1.5) for p, *_ in built), *areas]
    tree, out, walked = STRtree(solid), [], STRtree(areas)
    for ring, t in ways.values():
        if t.get("landuse") != "cemetery" or len(ring) < 4:
            continue
        ground = Polygon(ring).buffer(-2.0)
        ways_in = (
            unary_union([w for w in lanes if w.intersects(ground)]).buffer(CORNER).buffer(-CORNER)
        )
        ground = ground.difference(ways_in)  # where lanes meet, the asphalt runs round the corner
        edges = farstone.across_rows(ring)
        for edge in [None, *edges] if not ground.is_empty else ():
            row = edge[4] if edge else farstone.ROW
            for x, y, i, j in farstone.places(ground.bounds, row):
                strip = next((e for e in edges if farstone.in_strip(e, x, y)), None)
                if (
                    strip is not edge
                    or off_axis(x, y) >= STONES
                    or not contains_xy(ground, x, y)
                    or len(tree.query(points(x, y), predicate="within"))
                ):
                    continue
                near = len(walked.query(points(x, y), predicate="dwithin", distance=BESIDE)) > 0
                out.append(farstone.stone(x, y, i, j, scan.at(x, y), SINK, row, near))
    return out


def write_glb(path, meshes):
    """`meshes`: name -> ([corner], [colour], [index]) in model metres. No normals: the viewer works them out
    (viewer/scenery.js flatNormals), and every face has corners of its own colour."""
    blobs, acc, out, nodes = [], [], [], []
    for name, (p, c, i) in meshes.items():
        if not i:
            continue
        p = np.asarray(p, "f4")[:, [0, 2, 1]] * np.array([1, 1, -1], "f4")
        n = len(acc)
        for k, (a, kind, ct) in enumerate(
            (
                (p, "VEC3", 5126),
                (np.asarray(c, "f4"), "VEC3", 5126),
                (np.asarray(i, "u4"), "SCALAR", 5125),
            )
        ):
            blobs.append(a.tobytes())
            acc.append(
                {
                    "bufferView": len(blobs) - 1,
                    "componentType": ct,
                    "count": len(a),
                    "type": kind,
                    **({} if k else {"min": p.min(0).tolist(), "max": p.max(0).tolist()}),
                }
            )
        out.append(
            {
                "name": name,
                "primitives": [
                    {
                        "attributes": {"POSITION": n, "COLOR_0": n + 1},
                        "indices": n + 2,
                        "material": 0,
                    }
                ],
            }
        )
        nodes.append({"mesh": len(out) - 1, "name": name})
    at = np.cumsum([0, *map(len, blobs)]).tolist()
    g = {
        "asset": {"version": "2.0", "generator": "campus-explorer town.py"},
        "scene": 0, "scenes": [{"nodes": list(range(len(nodes)))}], "nodes": nodes, "meshes": out, "accessors": acc,
        "materials": [{"name": "far_houses", "pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": 0.9}, "extras": {"cat": ""}}],
        "buffers": [{"byteLength": at[-1]}],
        "bufferViews": [{"buffer": 0, "byteOffset": at[k], "byteLength": len(b)} for k, b in enumerate(blobs)],
    }  # fmt: skip
    js = json.dumps(g).encode()
    js += b" " * (-len(js) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(js) + at[-1]))
        f.write(
            struct.pack("<II", len(js), 0x4E4F534A)
            + js
            + struct.pack("<II", at[-1], 0x004E4942)
            + b"".join(blobs)
        )


def main():
    env = os.environ
    scan = Scan(*grids(env["NDSM"].split(",")))
    osm = read_osm(env["OSM"])
    built = footprints(osm, open(env["FOOTPRINTS"]))
    areas = [
        Polygon(f).buffer(0) for f in (layout.load(d)["footprint"] for d in layout.areas()) if f
    ]
    print("footprints", len(built), "scripted areas with ground", len(areas))
    # footprint-layer heights run low here: scaled by the buildings that the scan has too
    pairs = []
    for p, t, _ in built:
        if t.get("ms_height"):
            x, y, roof, ground = scan.round(p.bounds)
            on = contains_xy(p, x, y) & np.isfinite(roof)
            if on.sum() > 0.6 * p.area:
                pairs.append(float(np.percentile((roof - ground)[on], 40)) / t["ms_height"])
    scale = float(np.median(pairs)) if len(pairs) > 50 else 1.0

    school = [
        Polygon(pts)
        for pts, t in osm[0].values()
        if t.get("amenity") == "university" and len(pts) > 3
    ]
    aerial = Aerial(env["ORTHO"], osm[0]) if env.get("ORTHO") else None
    meshes, count, tris, own, tones = (
        {k: ([], [], []) for k in (OSM_MESH, MS_MESH, GUESS)},
        {},
        0,
        0,
        [0] * len(farhouse.ROOFS),
    )
    tree = STRtree(areas)
    for p, t, mesh in built:
        c = p.centroid
        if max(abs(c.x), abs(c.y)) > EDGE:
            continue
        if any(areas[i].intersection(p).area > 0.3 * p.area for i in tree.query(p)) or any(
            q.contains(c) for q in school
        ):
            own += 1
            continue
        faces, mesh, how = house(p, t, mesh, scan, scale, off_axis(c.x, c.y) > PLAIN)
        count[how] = count.get(how, 0) + 1
        if not faces:
            continue
        tris += farhouse.triangles(faces)
        roof = aerial and aerial.tone(p)
        if roof is None:
            share = SHARES[p.area > 420]
            roof = share[pick(c.x, c.y, len(share), 2)]
        else:
            tones[roof] += 1
        colour = farhouse.WALLS[pick(c.x, c.y, len(farhouse.WALLS), 1)], farhouse.ROOFS[roof]
        P, C, I = meshes[mesh]
        for kind, f in faces:
            n = len(P)
            P += f
            C += [colour[kind]] * len(f)
            I += [k for j in range(1, len(f) - 1) for k in (n, n + j, n + j + 1)]
    stones = headstones(osm[0], built, areas, scan)
    for faces, grey in stones:
        P, C, I = meshes[GUESS]
        for f in faces:
            n = len(P)
            P += f
            C += [grey] * len(f)
            I += [k for j in range(1, len(f) - 1) for k in (n, n + j, n + j + 1)]
    write_glb(Path(env.get("RAW", env["OUT"])) / "far_houses.raw.glb", meshes)
    print(
        f"far houses {sum(count.values()) - count.get('none', 0)}, {tris} triangles, heights {count}, {own} on the campus, footprint heights x {scale:.2f}; {len(stones)} headstones; roof tones read off the aerial {tones}"
    )

    solid = np.zeros(scan.top.shape, bool)
    for p, *_ in built:
        q = p.buffer(1.0)
        x0, y0, x1, y1 = q.bounds
        c0, c1, r0, r1 = int(x0 + HALF), int(x1 + HALF) + 1, int(HALF - y1), int(HALF - y0) + 1
        if c0 < 0 or r0 < 0 or c1 >= solid.shape[1] or r1 >= solid.shape[0]:
            continue
        r, k = np.mgrid[r0:r1, c0:c1]
        solid[r0:r1, c0:c1] |= contains_xy(q, k + 0.5 - HALF, HALF - r - 0.5)
    h = fartree.canopy(scan.top, scan.ground, solid)
    trees, inner = [], 0.0
    for outer, side in SPACING:
        a = fartree.treetops(h, 1.0, HALF, side)
        d = off_axis(a[:, 0], a[:, 1])
        trees.append(a[(d >= inner) & (d < outer) & (np.abs(a[:, :2]).max(1) < EDGE)])
        inner = outer
    a = off_houses(off_roads(np.concatenate(trees), osm[0]), [p for p, *_ in built])
    for ground in areas:
        a = a[~contains_xy(ground, a[:, 0], a[:, 1])]
    z = scan.ground[(HALF - a[:, 1]).astype(int), (a[:, 0] + HALF).astype(int)] - 0.5
    np.stack([a[:, 0], z, -a[:, 1], a[:, 2], a[:, 3]], 1).astype("<f4").tofile(
        Path(env["OUT"]) / "far_trees.bin"
    )
    print(
        "far trees",
        len(a),
        "by ring",
        [len(t) for t in trees],
        "canopy share",
        round(float((h > 0).mean()), 3),
    )


if __name__ == "__main__":
    main()
