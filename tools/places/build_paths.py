"""Build viewer/paths.json, the walkable path network the viewer routes on.

Reads OpenStreetMap for the area the campus tiles cover (the same OSM API calls and cache as
build_places.py), keeps the ways a person can walk (footways, paths, steps, crossings, pedestrian
areas and, at a cost, streets), joins them into one graph clipped to the campus, and finds the
building entrances. Ground heights for the slope check come from the USGS 3DEP 1 m bare-earth DEM
(the public 3DEPElevation image service). Standard library only.

Usage:
    python3 tools/places/build_paths.py --cache /some/dir/outside/the/repo
    python3 tools/places/build_paths.py --cache DIR --offline   # use cached responses only
    python3 tools/places/build_paths.py --cache DIR --place bloomfield   # a town of tools/town/
        (town_walks.py), to viewer/paths-bloomfield.json

Output (three.js metres, the frame of places.json):
    nodes      flat [x0, z0, x1, z1, ...], 0.1 m
    edges      [[a, b, flags, grade], ...]  flags: 1 steps, 2 steep, 4 street, 8 crossing
               grade: steepest 20 m stretch along the edge (end to end when shorter), percent,
               rounded; 0 on bridges; -1 where the DEM gave no height (unknown)
    entrances  [{"osm": "way/..", "node": i, "mapped": bool}, ...] for every building in places.json
               that the graph reaches; mapped is false where no entrance is in OSM and the point is
               a footway dead end or path point at the outline, else the nearest path (UNVERIFIED)

Housing (AGENTS.md rule 16): indoor ways and corridors are dropped everywhere, so routes end at a
building's entrance and never go inside.

Data (c) OpenStreetMap contributors, ODbL 1.0. Heights: USGS 3DEP, public domain.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_places as bp  # noqa: E402
import town_walks  # noqa: E402

DEM = "https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/getSamples"
FOOT = {"footway", "path", "pedestrian", "steps", "cycleway", "living_street", "track", "bridleway"}
STREET = {
    "residential",
    "service",
    "unclassified",
    "tertiary",
    "secondary",
    "primary",
    "road",
    "tertiary_link",
    "secondary_link",
    "primary_link",
}
NO = {"no", "private"}
SIMPLIFY_M = 0.6  # shape points closer than this to the straight run are dropped
STEEP_PCT = 8.33  # 1:12, the steepest ramp the ADA standards allow
TAGGED_STEEP = 16  # while building: the steep flag is from an OSM incline tag, not from the DEM
MEASURED = 512  # a slope measured on the walk itself (known_walks.json): the DEM does not change it
GRADE_STEP_M = 10.0  # heights are sampled this far apart along each path
GRADE_RUN_M = 20.0  # slope is measured over stretches this long
SHORT_RUN_M = 2.0  # shorter edges count as level
MIN_PIECE_M = 60.0  # disconnected pieces shorter than this in total are dropped
ENTRANCE_REACH_M = 25.0  # how far from a building outline a path may be to count as its way in
DOOR_M = 6.0  # a path dead end this close to a building outline is taken as a door (UNVERIFIED)
WALL_M = 3.0  # any path point this close to the outline is taken as a way in too (UNVERIFIED)
CLOSED_M = 1.0  # a path this close to a closed line of known_walks.json all along is that line
WALK_JOIN_M = 2.0  # a known walk's end lies this close to a path point
DOOR_REACH_M = (
    15.0  # how far a known door (known_doors.json) may be from the path point its routes end at
)
TOWN_DOOR_REACH_M = 40.0  # a town's doors stand farther back: its lawns and yards have few paths
SAMPLE_BATCH = 400
# Fenced sites no route may cross, read from the scripted plans (file, fence name): a construction
# site's fence stands across paths OpenStreetMap still maps, and the viewer collides with it.
CLOSED_FENCES = (
    ("blender/scripted/webster/wb_buildings.json", "WB_site_ISB_construction_fence_UNVERIFIED"),
)


def walkable(tags: dict) -> int | None:
    """Edge flags for a way a person may walk on, or None."""
    hw = tags.get("highway")
    if (
        tags.get("indoor") == "yes"
        or hw == "corridor"
        or tags.get("level", "0") not in ("0", "0;1", "-1;0")
    ):
        return None
    if tags.get("foot") in NO or (
        tags.get("access") in NO and tags.get("foot") not in ("yes", "designated")
    ):
        return None
    if hw in FOOT:
        if hw == "cycleway" and tags.get("foot") not in ("yes", "designated"):
            return None
        flags = 1 if hw == "steps" else 0
    elif hw in STREET:
        if tags.get("sidewalk") == "no" and hw in ("primary", "secondary"):
            return None
        flags = 4
    else:
        return None
    if tags.get("footway") == "crossing" or tags.get("crossing"):
        flags |= 8
    incline = tags.get("incline", "").rstrip("%")
    try:
        if abs(float(incline)) > STEEP_PCT:
            flags |= 2
    except ValueError:
        if incline in ("up", "down") and hw != "steps":
            flags |= 2
    return flags


def build_graph(data: bp.OsmData, tiles: list):
    """Ways split at shared nodes into edges: {(a, b): (flags, [node ids])}, OSM node ids."""
    uses: dict[int, int] = {}
    kept = []
    for wid, nds in data.ways.items():
        flags = walkable(data.way_tags.get(wid, {}))
        if flags is None or len(nds) < 2 or any(n not in data.nodes for n in nds):
            continue
        kept.append((wid, flags, nds))
        for i, n in enumerate(nds):
            uses[n] = uses.get(n, 0) + (2 if i in (0, len(nds) - 1) else 1)
    joints = {n for n, c in uses.items() if c > 1}
    joints |= {
        n for n in data.node_tags if "entrance" in data.node_tags[n] or "door" in data.node_tags[n]
    }
    edges = {}
    way_of = {}
    for wid, flags, nds in kept:
        run = [nds[0]]
        for n in nds[1:]:
            run.append(n)
            if n in joints or n == nds[-1]:
                a, b = run[0], run[-1]
                if a != b:
                    # two ways between the same junctions (stairs and a ramp) both stay
                    key = ((a, b) if a < b else (b, a)) + (len(edges),)
                    edges[key] = (flags, run if a < b else run[::-1])
                    way_of[key] = wid
                run = [n]
    # clip: both ends on the campus tiles (with build_places' margin)
    local = {n: bp.to_local(*data.nodes[n]) for e in edges.values() for n in e[1]}
    reach = bp.TILE_HALF + bp.MARGIN
    near = {
        n: any(abs(x - cx) <= reach and abs(z - cz) <= reach for cx, cz in tiles)
        for n, (x, z) in local.items()
    }
    edges = {k: v for k, v in edges.items() if near[k[0]] and near[k[1]]}
    return edges, local, way_of


def inside(p, ring) -> bool:
    """Even-odd point in polygon."""
    x, z = p
    hit = False
    for (x0, z0), (x1, z1) in zip(ring, ring[1:] + ring[:1], strict=False):
        if (z0 > z) != (z1 > z) and x < x0 + (z - z0) * (x1 - x0) / (z1 - z0):
            hit = not hit
    return hit


def crosses(a, b, c, d) -> bool:
    """True when segments ab and cd cross inside both (touching at an end does not count)."""

    def side(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    d1, d2, d3, d4 = side(c, d, a), side(c, d, b), side(a, b, c), side(a, b, d)
    return d1 * d2 < 0 and d3 * d4 < 0


def drop_indoors(edges: dict, local: dict, data: bp.OsmData, way_of: dict) -> dict:
    """Drop edges that run inside a building outline or a fenced site (CLOSED_FENCES), unless OSM
    maps them as a passage through it. Routes end at a building's entrance (and AGENTS.md rule 16
    bars any route inside housing)."""
    buildings = []  # (box, outer rings, inner rings)

    def add(outers, inners):
        rings = [[bp.to_local(*data.nodes[n]) for n in r] for r in outers + inners]
        if not outers or any(len(r) < 3 for r in rings):
            return
        xs = [q[0] for r in rings for q in r]
        zs = [q[1] for r in rings for q in r]
        box = (min(xs), max(xs), min(zs), max(zs))
        buildings.append((box, rings[: len(outers)], rings[len(outers) :]))

    for wid, tags in data.way_tags.items():
        nds = data.ways[wid]
        if "building" in tags and len(nds) > 3 and all(n in data.nodes for n in nds):
            add([nds], [])
    for rid, tags in data.relation_tags.items():
        if "building" not in tags or tags.get("type") != "multipolygon":
            continue
        members = data.relations[rid]
        ways = {
            role: [
                data.ways[r] for t, r, rl in members if t == "way" and rl == role and r in data.ways
            ]
            for role in ("outer", "inner")
        }
        outers, inners = bp.join_rings(ways["outer"]), bp.join_rings(ways["inner"])
        if all(n in data.nodes for r in outers + inners for n in r):
            add(outers, inners)
    repo = Path(__file__).resolve().parents[2]
    for plan, name in CLOSED_FENCES:
        fences = json.loads((repo / plan).read_text())["fences"]
        fence = next(f for f in fences if f["name"] == name)
        # plan frame (x east, y north) to the viewer's (x east, -z north)
        add_ring = [(x, -y) for x, y in fence["path"]]
        xs, zs = [q[0] for q in add_ring], [q[1] for q in add_ring]
        buildings.append(((min(xs), max(xs), min(zs), max(zs)), [add_ring], []))
    kept = {}
    for key, (flags, shape) in edges.items():
        tags = data.way_tags.get(way_of[key], {})
        if tags.get("tunnel") == "building_passage" or tags.get("covered") == "yes":
            kept[key] = (flags, shape)
            continue
        pts = [local[n] for n in shape]
        segs = list(zip(pts, pts[1:], strict=False))
        if not any(enters(a, b, b_) for a, b in segs for b_ in buildings):
            kept[key] = (flags, shape)
    return kept


def enters(a, b, building) -> bool:
    """True when segment ab runs inside a building: its middle is inside an outer ring and not in a
    courtyard (inner ring), or it crosses any wall."""
    (x0, x1, z0, z1), outers, inners = building
    if max(a[0], b[0]) < x0 or min(a[0], b[0]) > x1 or max(a[1], b[1]) < z0 or min(a[1], b[1]) > z1:
        return False
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    if any(inside(mid, r) for r in outers) and not any(inside(mid, r) for r in inners):
        return True
    return any(
        crosses(a, b, c, d) for r in outers + inners for c, d in zip(r, r[1:] + r[:1], strict=False)
    )


def simplify(points: list[tuple[float, float]], tol: float) -> list[int]:
    """Douglas-Peucker: indices of points kept (always the two ends)."""
    if len(points) < 3:
        return list(range(len(points)))
    keep = {0, len(points) - 1}
    stack = [(0, len(points) - 1)]
    while stack:
        i, j = stack.pop()
        (x0, z0), (x1, z1) = points[i], points[j]
        dx, dz = x1 - x0, z1 - z0
        length = math.hypot(dx, dz) or 1e-9
        best, at = -1.0, -1
        for k in range(i + 1, j):
            x, z = points[k]
            d = abs(dz * (x - x0) - dx * (z - z0)) / length
            if d > best:
                best, at = d, k
        if best > tol:
            keep.add(at)
            stack += [(i, at), (at, j)]
    return sorted(keep)


def drop_small_pieces(edges: dict, local: dict, largest: bool = False) -> dict:
    """Keep connected pieces whose total length is at least MIN_PIECE_M, or the largest alone."""
    adj: dict[int, list] = {}
    for a, b, _ in edges:
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    piece: dict[int, int] = {}
    for start in adj:
        if start in piece:
            continue
        piece[start] = start
        todo = [start]
        while todo:
            for m in adj[todo.pop()]:
                if m not in piece:
                    piece[m] = start
                    todo.append(m)
    length: dict[int, float] = {}
    for (a, _b, _), (_f, shape) in edges.items():
        pts = [local[n] for n in shape]
        length[piece[a]] = length.get(piece[a], 0) + sum(
            math.dist(p, q) for p, q in zip(pts, pts[1:], strict=False)
        )
    least = max(length.values()) if largest else MIN_PIECE_M
    return {k: v for k, v in edges.items() if length[piece[k[0]]] >= least}


class Heights:
    """Bare-earth heights from the 3DEP 1 m DEM, sampled in batches and cached outside the repo."""

    def __init__(self, cache: Path, offline: bool):
        self.cache, self.offline, self.last = cache, offline, 0.0
        cache.mkdir(parents=True, exist_ok=True)

    def sample(self, points: list[tuple[float, float]]) -> list[float | None]:
        out: list[float | None] = []
        for i in range(0, len(points), SAMPLE_BATCH):
            out += self._batch(points[i : i + SAMPLE_BATCH])
        return out

    def _batch(self, pts):
        lonlat = [[round(lon, 7), round(lat, 7)] for lat, lon in pts]
        geometry = json.dumps(
            {"points": lonlat, "spatialReference": {"wkid": 4326}}, separators=(",", ":")
        )
        file = self.cache / f"dem_{hashlib.sha256(geometry.encode()).hexdigest()[:20]}.json"
        if file.exists():
            body = file.read_bytes()
        elif self.offline:
            raise SystemExit("offline and DEM samples not cached")
        else:
            wait = 1.0 - (time.monotonic() - self.last)
            if wait > 0:
                time.sleep(wait)
            form = urllib.parse.urlencode(
                {
                    "geometry": geometry,
                    "geometryType": "esriGeometryMultipoint",
                    "returnFirstValueOnly": "true",
                    "f": "json",
                }
            ).encode()
            body = b"{}"
            for attempt in range(3):
                req = urllib.request.Request(DEM, data=form, headers={"User-Agent": bp.USER_AGENT})
                try:
                    with urllib.request.urlopen(req, timeout=120) as resp:
                        body = resp.read()
                except (urllib.error.URLError, TimeoutError) as err:
                    print(f"DEM request failed ({err}), retrying", file=sys.stderr)
                    body = b"{}"
                self.last = time.monotonic()
                if self._complete(body, len(pts)):
                    file.write_bytes(body)  # only a full answer is cached
                    break
                time.sleep(2 * (attempt + 1))
            else:
                # a failed batch would turn measured grades into unknown ones (and drop their
                # steep flag): stop; answered batches stay cached, so a rerun asks only for the rest
                raise SystemExit(f"DEM: no full answer for {len(pts)} heights; run again")
            print(f"sampled {len(pts)} heights", file=sys.stderr)
        values: list[float | None] = [None] * len(pts)
        try:
            samples = json.loads(body).get("samples", [])
        except (ValueError, AttributeError):
            samples = []  # not JSON after every retry: these heights are unknown
        for s in samples:
            try:
                values[s["locationId"]] = float(s["value"])
            except (KeyError, TypeError, ValueError):
                pass
        return values

    @staticmethod
    def _complete(body: bytes, n: int) -> bool:
        """A DEM answer with a numeric height for every point (no ArcGIS error object)."""
        try:
            got = json.loads(body)
            ok = {
                s["locationId"]
                for s in got.get("samples", [])
                if float(s["value"]) == float(s["value"])
            }
        except (ValueError, KeyError, TypeError):
            return False
        return "error" not in got and ok == set(range(n))


def resample(pts: list[tuple[float, float]], step: float) -> list[tuple[float, float]]:
    """Points every `step` metres along a polyline, ends included."""
    out = [pts[0]]
    carry = 0.0
    for p, q in zip(pts, pts[1:], strict=False):
        seg = math.dist(p, q)
        d = step - carry
        while d < seg:
            t = d / seg
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
            d += step
        carry = (carry + seg) % step
    if out[-1] != pts[-1]:
        out.append(pts[-1])
    return out


def steepest(samples: list[tuple[float, float]], heights: list[float | None]) -> float | None:
    """Steepest grade in percent over any GRADE_RUN_M of path; an edge shorter than that is
    measured end to end (down to SHORT_RUN_M). The window keeps one noisy DEM cell (a wall, a
    kerb) from marking a level path steep. None when the heights needed are missing: unknown."""
    along = [0.0]
    for p, q in zip(samples, samples[1:], strict=False):
        along.append(along[-1] + math.dist(p, q))
    if along[-1] < GRADE_RUN_M:
        if along[-1] < SHORT_RUN_M:
            return 0.0  # too short to have a slope worth routing around
        if heights[0] is None or heights[-1] is None:
            return None
        return abs(heights[-1] - heights[0]) / along[-1] * 100
    best, measured = 0.0, False
    j = 0
    for i in range(len(samples)):
        while j < len(samples) - 1 and along[j] - along[i] < GRADE_RUN_M:
            j += 1
        if along[j] - along[i] < GRADE_RUN_M or heights[i] is None or heights[j] is None:
            continue
        best = max(best, abs(heights[j] - heights[i]) / (along[j] - along[i]) * 100)
        measured = True
    # a window that ends at the last sample, which may fall between the 10 m steps
    k = next(
        (i for i in range(len(samples) - 1, -1, -1) if along[-1] - along[i] >= GRADE_RUN_M), None
    )
    if k is not None and heights[k] is not None and heights[-1] is not None:
        best = max(best, abs(heights[-1] - heights[k]) / (along[-1] - along[k]) * 100)
        measured = True
    return best if measured else None


def outline(data: bp.OsmData, osm: str) -> list[tuple[float, float]] | None:
    """Local outline of a building way, or the outer rings of a relation joined, or None."""
    kind, oid = osm.split("/")
    oid = int(oid)
    if kind == "way" and oid in data.ways:
        nds = data.ways[oid]
    elif kind == "relation" and oid in data.relations:
        outers = [
            data.ways[r]
            for t, r, role in data.relations[oid]
            if t == "way" and role == "outer" and r in data.ways
        ]
        nds = [n for ring in bp.join_rings(outers) for n in ring]
    else:
        return None
    if any(n not in data.nodes for n in nds) or len(nds) < 3:
        return None
    return [bp.to_local(*data.nodes[n]) for n in nds]


def point_segment(p, a, b) -> float:
    ax, az = a
    dx, dz = b[0] - ax, b[1] - az
    t = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - az) * dz) / ((dx * dx + dz * dz) or 1e-9)))
    return math.hypot(p[0] - ax - t * dx, p[1] - az - t * dz)


def nearest_on_edges(nodes, edges, ring, segs, near, limit=ENTRANCE_REACH_M):
    """(edge index, t) of the point on an edge nearest the outline within `limit` m, or None.
    Candidates per edge: its ends and the feet of the outline's corners on it."""
    cx, cz, reach = near
    best, dist = None, limit
    for k, (a, b, _f, _g) in enumerate(edges):
        (ax, az), (bx, bz) = nodes[a], nodes[b]
        if min(ax, bx) > cx + reach or max(ax, bx) < cx - reach:
            continue
        if min(az, bz) > cz + reach or max(az, bz) < cz - reach:
            continue
        dx, dz = bx - ax, bz - az
        len2 = dx * dx + dz * dz or 1e-9
        for t in [0.0, 1.0] + [((vx - ax) * dx + (vz - az) * dz) / len2 for vx, vz in ring]:
            t = max(0.0, min(1.0, t))
            p = (ax + t * dx, az + t * dz)
            d = min(point_segment(p, c, e) for c, e in segs)
            if d < dist:
                best, dist = (k, t), d
    return best


def largest(nodes, edges) -> float:
    """Keeps the edges of the largest connected piece (by length). Returns the metres that go."""
    root = list(range(len(nodes)))

    def top(n):
        while root[n] != n:
            root[n] = root[root[n]]
            n = root[n]
        return n

    for a, b, _f, _g in edges:
        root[top(a)] = top(b)
    metres = {}
    for a, b, _f, _g in edges:
        metres[top(a)] = metres.get(top(a), 0.0) + math.dist(nodes[a], nodes[b])
    most = max(metres, key=metres.get)
    edges[:] = [e for e in edges if top(e[0]) == most]
    return sum(metres.values()) - metres[most]


def split_edge(nodes, edges, k, t) -> int:
    """The node at t along edge k: an end within 1 m, else a new node that splits the edge."""
    a, b, flags, grade = edges[k]
    length = math.dist(nodes[a], nodes[b])
    if t * length < 1:
        return a
    if (1 - t) * length < 1:
        return b
    (ax, az), (bx, bz) = nodes[a], nodes[b]
    nodes.append((ax + t * (bx - ax), az + t * (bz - az)))
    m = len(nodes) - 1
    edges[k] = [a, m, flags, grade]
    edges.append([m, b, flags, grade])
    return m


def join(nodes, edges, p) -> int | None:
    """The path point a known walk's end `p` joins: one within WALK_JOIN_M, else a new one on the
    nearest path that near. None when no path lies so near."""
    n = min(range(len(nodes)), key=lambda i: math.dist(nodes[i], p))
    if math.dist(nodes[n], p) <= WALK_JOIN_M:
        return n
    at = nearest_on_edges(nodes, edges, [p], [(p, p)], (*p, WALK_JOIN_M), WALK_JOIN_M)
    return split_edge(nodes, edges, *at) if at else None


def drop_closed(nodes, edges, line) -> None:
    """Take out the edges that run along `line` (known_walks.json, "closed"): both ends and the
    middle within CLOSED_M of it, so a path that only crosses it stays."""
    segs = list(zip(line, line[1:], strict=False))

    def along(e):
        a, b = nodes[e[0]], nodes[e[1]]
        middle = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        return all(min(point_segment(p, *s) for s in segs) < CLOSED_M for p in (a, b, middle))

    edges[:] = [e for e in edges if not along(e)]


def regrade(nodes, edges, n, heights: Heights) -> None:
    """Measure each path piece at a known door's node on its own. The DEM is bare earth: past the
    door it is filled in under the building, and a grade taken over the whole path calls the level
    ground before the door steep. A steep flag from OpenStreetMap's incline tag stays."""
    for e in edges:
        a, b, flags, _grade = e
        if n not in (a, b) or flags & (1 | MEASURED):
            continue
        line = resample([nodes[a], nodes[b]], GRADE_STEP_M)
        grade = steepest(line, heights.sample([bp.from_local(x, z) for x, z in line]))
        if not flags & TAGGED_STEEP:
            flags &= ~2
        if grade is not None and grade > STEEP_PCT:
            flags |= 2
        e[2:] = [flags, -1 if grade is None else round(grade)]


def door_entrance(osm: str, node: int, door: dict) -> dict:
    """The entrance at a known door. Where the list also says which way the door faces (`out`),
    the door goes with it, and the viewer can stand a visitor before it (viewer/landing.js).
    `from` is the spot to stand on, for a door that a tree hides from the usual ones."""
    entrance = {"osm": osm, "node": node, "mapped": True}
    if "out" in door:
        entrance |= {"door": [door["x"], door["z"]], "out": door["out"]}
        if "from" in door:
            entrance["from"] = door["from"]
    return entrance


def mark_front(entrances: list[dict], nodes: list, door: dict) -> None:
    """A door listed only so that a visitor can be stood before it (`front_only`): it goes onto
    the entrance of its building that lies nearest, and no route changes."""
    own = [e for e in entrances if e["osm"] == door["osm"]]
    if own:
        at = (door["x"], door["z"])
        near = min(own, key=lambda e: math.dist(nodes[e["node"]], at))
        near.update(door_entrance(door["osm"], near["node"], door), mapped=near["mapped"])


def main(argv: list[str] | None = None) -> int:
    repo = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument(
        "--cache",
        type=Path,
        default=Path(tempfile.gettempdir()) / "places-osm-cache",
        help="directory for raw OSM and DEM responses (keep it outside the repository)",
    )
    parser.add_argument("--offline", action="store_true", help="use cached responses only")
    parser.add_argument("--place", help="a town of tools/town/ in place of the campus")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    town = town_walks.Town(repo, args.place) if args.place else None
    args.out = args.out or (town.out if town else repo / "viewer" / "paths.json")

    tiles = town.tiles if town else bp.load_tiles(repo)
    fetcher = bp.Fetcher(args.cache, args.offline)
    data = bp.OsmData()
    bp.fetch_area(fetcher, data, bp.fetch_bbox(tiles))
    places = (
        town.places if town else json.loads((repo / "viewer" / "places.json").read_text())["places"]
    )
    # (a part of a building that has no outline of its own is reached like an open place)
    buildings = [p for p in places if p["kind"] == "building" and "osm" in p]
    bp.complete_relations(
        fetcher,
        data,
        [int(p["osm"].split("/")[1]) for p in buildings if p["osm"].startswith("relation/")],
    )

    edges, local, way_of = build_graph(data, town.round if town else tiles)
    edges = drop_indoors(edges, local, data, way_of)
    if town:
        ways = {k: way for (_a, _b, k), way in way_of.items()}
        edges, metres = town.lay(
            edges, local, {k: data.way_tags.get(way, {}).get("highway") for k, way in ways.items()}
        )
        way_of = {key: ways.get(key[2][0]) for key in edges}
        print(
            f"walks on lawn: {metres['moved']:.0f} m moved to the drawn walk, "
            f"{metres['lawn']:.0f} m stay; "
            f"{metres['added']:.0f} m of drawn walks added beside streets",
            file=sys.stderr,
        )
    # (a town is cut at its limit: no way leads to the other pieces)
    edges = drop_small_pieces(edges, local, largest=town is not None)

    # simplify each edge's shape; the kept shape points become graph nodes of their own
    index: dict[int, int] = {}
    nodes: list[tuple[float, float]] = []

    def node(n: int) -> int:
        if n not in index:
            index[n] = len(nodes)
            nodes.append(local[n])
        return index[n]

    chains = []
    for key, (flags, shape) in sorted(edges.items()):
        pts = [local[n] for n in shape]
        tags = data.way_tags.get(way_of[key], {})
        # the DEM is bare earth: under a bridge or over a tunnel it is not the walking surface
        lifted = tags.get("bridge", "no") != "no" or tags.get("tunnel", "no") != "no"
        chains.append((flags, [shape[i] for i in simplify(pts, SIMPLIFY_M)], pts, lifted))

    heights = Heights(args.cache, args.offline)
    samples = [resample(pts, GRADE_STEP_M) for _f, _keep, pts, _lifted in chains]
    flat = [bp.from_local(x, z) for s in samples for x, z in s]
    values = heights.sample(flat)
    out_edges = []
    at = 0
    for (flags, keep, _pts, lifted), s in zip(chains, samples, strict=False):
        h = values[at : at + len(s)]
        at += len(s)
        grade = 0.0 if lifted else steepest(s, h)
        if flags & 2:
            flags |= TAGGED_STEEP
        if grade is not None and grade > STEEP_PCT and not flags & 1:
            flags |= 2
        ids = [node(n) for n in keep]
        # the grade applies to the whole OSM edge; each simplified piece carries it
        for a, b in zip(ids, ids[1:], strict=False):
            out_edges.append([a, b, flags, -1 if grade is None else round(grade)])
    if town:
        print(f"{town.mark(nodes, out_edges)} crossings on the marked ones", file=sys.stderr)
        loose = largest(nodes, out_edges)
        print(f"{loose:.0f} m of paths lead nowhere after that and go", file=sys.stderr)
        jogs = town.shorten(nodes, out_edges)
        print(f"{jogs} jogs have a straight way past them", file=sys.stderr)

    # walks that OSM does not have, as under a building or over a town's paved court (the campus's
    # list, or a town's own), joined to the nearest path point
    walks = (
        repo
        / "tools"
        / "places"
        / (f"known_walks_{args.place}.json" if town else "known_walks.json")
    )
    known_walks = {"closed": [], "walks": []}
    if walks.exists():
        known_walks = json.loads(walks.read_text())
    # (before the walks join: none may end on a path that goes)
    for c in known_walks["closed"]:
        drop_closed(nodes, out_edges, [tuple(p) for p in c["points"]])
    led: set[int] = set()  # points of the walks to a known door: no other way in is guessed there
    for w in known_walks["walks"]:
        pts = [tuple(p) for p in w["points"]]
        ends = []
        for p in (pts[0], pts[-1]):
            n = join(nodes, out_edges, p)
            if n is None and p is pts[-1] and w.get("free_end"):
                nodes.append(p)
                n = len(nodes) - 1
            if n is None:
                raise SystemExit(f"{w['name']}: no path within {WALK_JOIN_M} m of {p}")
            ends.append(n)
        nodes += pts[1:-1]
        line = resample(pts, GRADE_STEP_M)
        # (level on a bridge, as for the bridges of the map above: the DEM is bare earth; "grade" is
        # the slope measured on the walk itself, where the DEM does not have it: a ramp, an arcade)
        if w.get("bridge") or "grade" in w:
            grade = w.get("grade", 0.0)
        else:
            grade = steepest(line, heights.sample([bp.from_local(x, z) for x, z in line]))
        flags = 2 if grade is not None and grade > STEEP_PCT else 0
        flags = 1 if w.get("steps") else flags
        flags |= 4 if w.get("street") else 0
        flags |= MEASURED if w.get("bridge") or "grade" in w else 0
        ids = [ends[0], *range(len(nodes) - len(pts) + 2, len(nodes)), ends[1]]
        for a, b in zip(ids, ids[1:], strict=False):
            out_edges.append([a, b, flags, -1 if grade is None else round(grade)])
        if w.get("free_end") or w.get("steps"):
            led.update(ids)

    # entrances: OSM entrance nodes on each building's outline, else the nearest graph node to it
    degree = [0] * len(nodes)
    for a, b, _f, _g in out_edges:
        degree[a] += 1
        degree[b] += 1
    entrances = []
    entrance_nodes = {
        n for n, t in data.node_tags.items() if ("entrance" in t or "door" in t) and n in index
    }
    known: dict[str, list] = {}
    # (the campus's list, or a town's own: known_doors_<place>.json)
    name = f"known_doors_{args.place}.json" if town else "known_doors.json"
    listed = json.loads((repo / "tools" / "places" / name).read_text())["doors"]
    for d in listed:
        if not d.get("front_only"):
            known.setdefault(d["osm"], []).append(d)
    # (a parking deck is no building in places.json: only its known doors count)
    decks = [p for p in places if p.get("osm") in known and p not in buildings]
    for b in sorted(buildings + decks, key=lambda p: p["osm"]):
        # a door the model has (known_doors.json): routes end at the path point nearest it,
        # each door found and split in turn, so a later door sees the edges the earlier ones split
        doors, reach = [], TOWN_DOOR_REACH_M if town else DOOR_REACH_M
        for d in known.get(b["osm"], []):
            p = (d["x"], d["z"])
            at = nearest_on_edges(nodes, out_edges, [p], [(p, p)], (*p, reach), reach)
            if at:
                doors.append((split_edge(nodes, out_edges, *at), d))
                regrade(nodes, out_edges, doors[-1][0], heights)
        # beside the usual entrances, where routes the door cannot take (step-free) still end
        entrances += [door_entrance(b["osm"], n, d) for n, d in doors]
        ring = outline(data, b["osm"]) if b not in decks else None
        if ring is None:
            continue
        segs = list(zip(ring, ring[1:] + ring[:1], strict=False))
        mapped = [
            n for n in entrance_nodes if min(point_segment(local[n], a, c) for a, c in segs) < 0.5
        ]
        if mapped:
            entrances += [
                {"osm": b["osm"], "node": index[n], "mapped": True} for n in sorted(mapped)
            ]
            continue
        # a footway that stops at the wall is most likely a way in: every such dead end within
        # DOOR_M of the outline, and every path point that touches the wall (WALL_M); with none,
        # the nearest point on a path within ENTRANCE_REACH_M
        ends = []
        reach = b["r"] + ENTRANCE_REACH_M
        for i, p in enumerate(nodes):
            if i in led or (i < len(degree) and not degree[i]):
                continue
            if abs(p[0] - b["x"]) > reach or abs(p[1] - b["z"]) > reach:
                continue
            d = min(point_segment(p, a, c) for a, c in segs)
            if d < (DOOR_M if i < len(degree) and degree[i] == 1 else WALL_M):
                ends.append(i)
        if not ends:
            # the nearest point on any path, part way along an edge if need be (a long straight
            # path keeps few shape points after simplifying): split the edge there
            at = nearest_on_edges(nodes, out_edges, ring, segs, (b["x"], b["z"], reach))
            if at is not None:
                ends.append(split_edge(nodes, out_edges, *at))
        for i in ends:
            entrances.append({"osm": b["osm"], "node": i, "mapped": False})

    for d in listed:
        if d.get("front_only"):
            mark_front(entrances, nodes, d)

    fetched = sorted(fetcher.fetched_dates)
    flat = [round(v, 1) for p in nodes for v in p]
    lines = [[a, b, f & ~(TAGGED_STEEP | MEASURED), g] for a, b, f, g in out_edges]
    if town:
        town.rooms(list(zip(flat[::2], flat[1::2], strict=True)), lines)
    out = {
        "source": "OpenStreetMap (API 0.6 map calls); heights USGS 3DEP 1 m DEM",
        "licence": "Data (c) OpenStreetMap contributors, ODbL 1.0; 3DEP public domain",
        "fetched": fetched[-1] if fetched else dt.date.today().isoformat(),
        "frame": bp.FRAME,
        "flags": {"steps": 1, "steep": 2, "street": 4, "crossing": 8},
        "steep_pct": STEEP_PCT,
        "nodes": flat,
        "edges": lines,
        "entrances": entrances,
    }
    args.out.write_text(json.dumps(out, separators=(",", ":")) + "\n")
    mapped = sum(e["mapped"] for e in entrances)
    print(
        f"{len(nodes)} nodes, {len(out_edges)} edges, "
        f"{len(entrances)} entrances ({mapped} mapped) -> {args.out}",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
