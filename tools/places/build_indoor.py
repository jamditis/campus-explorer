"""Build viewer/indoor.json: the walking graph inside each building with a published interior.

Reads the same interior plans as build_rooms.py (blender/scripted/<area>/interior.json, rough
entries expanded by blender/scripted/rough.py, only plans whose objects are in the published
tiles). For each floor it lays a grid of 0.2 m cells over the plan and marks a cell walkable when
it lies inside the shell's inner line (`inside`, else the outline), on a slab of that floor (the
lowest floor stands on the ground everywhere; a floor above stands only on its slabs, so an
atrium void is not walkable), and at least CLEAR metres from every obstacle a person meets
between knee and head height: wall pieces (rooms.run_pieces, so door openings stay open and
lintels do not block), the leaves of open doors, glazing, stair and lift blocks, piers and
fitted items. It then finds the shortest walks on the grid from every entrance and every stair
or lift landing of the floor to every room and landing, joins them into one graph, cuts the cell
steps into straight runs by line of sight, and links the landings of each stair and lift core
from floor to floor.

Entrances: each door cut into the published model near the plan's outline (the door index the
export writes beside the tiles, models/main/doors/<tile>.json, #119: `cut: true`) and each rough
entry's `entrances` with no such door within CUT_NEAR metres (`cut: false`: the model's wall there
is not open). Each entrance has an inside node and an outside point (OUT metres out from the
door's middle) where the outdoor route ends. Everything is UNVERIFIED: walls, doors and rooms are
read off plans.

Coordinates are written in the viewer frame: x east, z = -model y, metres; floors by number.

Usage:
    python3 tools/places/build_indoor.py           # writes viewer/indoor.json
"""

from __future__ import annotations

import argparse
import heapq
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "places"))

import build_rooms  # noqa: E402
import rooms  # noqa: E402  (blender/scripted, on the path through build_rooms)
import rough  # noqa: E402

CELL = 0.2  # grid cell, metres
CLEAR = 0.2  # a walker's half width: walkable cells keep this far from obstacles
BODY = (0.3, 1.8)  # an obstacle blocks when it reaches into this band above the floor
SLAB_NEAR = 0.6  # a slab carries a floor when its top lies this near the floor level
SNAP = 3.0  # a room, door or landing joins the nearest walkable cell within this many metres
LANDING = 1.0  # a stair or lift landing is a walkable cell this near the core's ring
INWARD = 1.0  # a door's inside node starts this far in from the door's middle
OUT = 1.5  # and its outside point lies this far out
CUT_NEAR = 4.0  # a rough entrance with a cut door this near is open
NO_DOOR = (
    10.0  # a room with no way in on the plan ends at a reachable cell this near (`door: false`)
)
WALK, STAIR, LIFT = 0, 1, 2


def _seg_dist(x, y, p, q):
    """Distance from (x, y) to the segment p-q."""
    vx, vy = q[0] - p[0], q[1] - p[1]
    t = max(0.0, min(1.0, ((x - p[0]) * vx + (y - p[1]) * vy) / (vx * vx + vy * vy or 1e-12)))
    return math.hypot(x - p[0] - t * vx, y - p[1] - t * vy)


class Grid:
    """A floor's cells: origin (x0, y0) model metres, nx by ny cells of CELL. A mask is a bytearray
    of nx * ny, cell (j, i) at j * nx + i."""

    def __init__(self, ring):
        xs = [p[0] for p in ring]
        ys = [p[1] for p in ring]
        self.x0, self.y0 = min(xs) - 1.0, min(ys) - 1.0
        self.nx = int(math.ceil((max(xs) + 1.0 - self.x0) / CELL))
        self.ny = int(math.ceil((max(ys) + 1.0 - self.y0) / CELL))

    def mask(self, fill=0):
        return bytearray([fill]) * (self.nx * self.ny)

    def window(self, pts, grow):
        """Row and column ranges of the cells within `grow` of the points' box."""
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        i0 = max(0, int((min(xs) - grow - self.x0) / CELL))
        i1 = min(self.nx, int((max(xs) + grow - self.x0) / CELL) + 2)
        j0 = max(0, int((min(ys) - grow - self.y0) / CELL))
        j1 = min(self.ny, int((max(ys) + grow - self.y0) / CELL) + 2)
        return range(j0, j1), range(i0, i1)

    def fill_ring(self, mask, ring, value=1):
        """Set the cells whose centres lie inside `ring` (even-odd rule) to `value`, row by row."""
        pts = [tuple(p[:2]) for p in ring]
        rows, _cols = self.window(pts, 0)
        for j in rows:
            y = self.y0 + (j + 0.5) * CELL
            xs = sorted(
                ax + (y - ay) * (bx - ax) / (by - ay)
                for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1], strict=True)
                if (ay > y) != (by > y)
            )
            for x0, x1 in zip(xs[::2], xs[1::2], strict=False):
                i0 = max(0, math.ceil((x0 - self.x0) / CELL - 0.5))
                i1 = min(self.nx - 1, math.ceil((x1 - self.x0) / CELL - 0.5) - 1)
                if i1 >= i0:
                    mask[j * self.nx + i0 : j * self.nx + i1 + 1] = bytes([value]) * (i1 - i0 + 1)

    def block_segment(self, mask, p, q, half):
        rows, cols = self.window([p, q], half + CLEAR)
        for j in rows:
            y = self.y0 + (j + 0.5) * CELL
            for i in cols:
                if _seg_dist(self.x0 + (i + 0.5) * CELL, y, p, q) <= half + CLEAR:
                    mask[j * self.nx + i] = 0

    def block_ring(self, mask, ring):
        pts = [tuple(p[:2]) for p in ring]
        self.fill_ring(mask, pts, 0)
        for a, b in zip(pts, pts[1:] + pts[:1], strict=True):
            self.block_segment(mask, a, b, 0.0)

    def near_ring(self, ring, reach):
        """The cells within `reach` of the ring's edges, as a set of flat indices."""
        pts = [tuple(p[:2]) for p in ring]
        rows, cols = self.window(pts, reach)
        out = set()
        for j in rows:
            y = self.y0 + (j + 0.5) * CELL
            for i in cols:
                x = self.x0 + (i + 0.5) * CELL
                if (
                    min(_seg_dist(x, y, a, b) for a, b in zip(pts, pts[1:] + pts[:1], strict=True))
                    <= reach
                ):
                    out.add(j * self.nx + i)
        return out

    def cell(self, x, y):
        return int((y - self.y0) / CELL), int((x - self.x0) / CELL)

    def centre(self, j, i):
        return (self.x0 + (i + 0.5) * CELL, self.y0 + (j + 0.5) * CELL)


def _blocks_body(z0, z1, floor):
    return z0 < floor + BODY[1] and z1 > floor + BODY[0]


def walkable(f, grid, lowest, blocks=None):
    """The floor's walkable cells (a mask). `blocks`: the stair and lift cores of every floor (a
    core is listed on the floor it starts from; default: this floor's)."""
    z = f["floor"]
    mask = grid.mask()
    grid.fill_ring(mask, f.get("inside") or f["outline"])
    if not lowest:
        on = grid.mask()
        for s in f.get("slabs", []):
            if abs(s["z1"] - z) <= SLAB_NEAR:
                grid.fill_ring(on, s["ring"])
        mask = bytearray(a & b for a, b in zip(mask, on, strict=True))
    keep = [k["ring"] for k in f.get("keep_out", [])]
    for run in rooms.met_runs(f):  # the walls as the build makes them (ends carried on)
        for piece in rooms.run_pieces(run, z, f["ceiling"], keep, rooms.shell(f)):
            if _blocks_body(piece["z0"], piece["z1"], z):
                grid.block_segment(mask, piece["p"], piece["q"], piece["t"] / 2)
        for leaf in rooms.leaves(run, z, keep, rooms.shell(f)):  # doors that stand open
            grid.block_segment(mask, leaf["p"], leaf["q"], leaf["t"] / 2)
    for b in f.get("blocks", []) if blocks is None else blocks:
        if _blocks_body(b["z0"], b["z1"], z):
            grid.block_ring(mask, b["ring"])
    for s in f.get("solids", []):
        grid.block_ring(mask, s["ring"])
    for item in f.get("items", []):
        for ring, z0, z1 in rooms.copies(item):
            if _blocks_body(z0, z1, z):
                grid.block_ring(mask, ring)
    return mask


def _components(grid, mask):
    """Label of each walkable cell's 4-connected component (-1 elsewhere) and each label's size."""
    nx, ny = grid.nx, grid.ny
    out = [-1] * len(mask)
    sizes = []
    for start in range(len(mask)):
        if not mask[start] or out[start] >= 0:
            continue
        k = len(sizes)
        out[start] = k
        stack, n = [start], 0
        while stack:
            c = stack.pop()
            n += 1
            j, i = divmod(c, nx)
            for d, ok in (
                (c - 1, i > 0),
                (c + 1, i < nx - 1),
                (c - nx, j > 0),
                (c + nx, j < ny - 1),
            ):
                if ok and mask[d] and out[d] < 0:
                    out[d] = k
                    stack.append(d)
        sizes.append(n)
    return out, sizes


def nearest_cell(grid, mask, x, y, reach=SNAP, allowed=None):
    """The walkable cell nearest to model point (x, y) within `reach`, as a flat index, or None.
    `allowed`: a test of a flat index the cell must also pass."""
    rows, cols = grid.window([(x, y)], reach)
    best, bd = None, reach
    for j in rows:
        cy = grid.y0 + (j + 0.5) * CELL
        for i in cols:
            c = j * grid.nx + i
            if not mask[c] or (allowed is not None and not allowed(c)):
                continue
            d = math.hypot(grid.x0 + (i + 0.5) * CELL - x, cy - y)
            if d <= bd:
                best, bd = c, d
    return best


def _dijkstra(flat, nx, ny, source, targets):
    """Shortest 8-neighbour walks from `source` over walkable cells (no corner cutting): the parent
    of every cell reached, stopping once every target is reached."""
    left = set(targets) - {source}
    dist = {source: 0.0}
    parent = {source: -1}
    q = [(0.0, source)]
    r2 = math.sqrt(2) * CELL
    while q and left:
        d, c = heapq.heappop(q)
        if d > dist[c]:
            continue
        left.discard(c)
        j, i = divmod(c, nx)
        for dj, di, step in (
            (0, 1, CELL), (0, -1, CELL), (1, 0, CELL), (-1, 0, CELL),
            (1, 1, r2), (1, -1, r2), (-1, 1, r2), (-1, -1, r2),
        ):  # fmt: skip
            jj, ii = j + dj, i + di
            if not (0 <= jj < ny and 0 <= ii < nx):
                continue
            n = jj * nx + ii
            if not flat[n]:
                continue
            if dj and di and not (flat[j * nx + ii] and flat[jj * nx + i]):
                continue
            nd = d + step
            if nd < dist.get(n, math.inf):
                dist[n] = nd
                parent[n] = c
                heapq.heappush(q, (nd, n))
    return parent


def _clear_line(grid, mask, a, b):
    """Do all cells on the straight line between cell centres a and b walk clear?"""
    (ax, ay), (bx, by) = a, b
    n = max(1, int(math.dist(a, b) / (CELL / 2)))
    for k in range(n + 1):
        x, y = ax + (bx - ax) * k / n, ay + (by - ay) * k / n
        j, i = grid.cell(x, y)
        if not (0 <= j < grid.ny and 0 <= i < grid.nx) or not mask[j * grid.nx + i]:
            return False
    return True


def _pull(grid, mask, chain):
    """The cell chain cut to its turning points: each kept point sees the next one in a straight
    clear line."""
    pts = [grid.centre(*divmod(c, grid.nx)) for c in chain]
    out, k = [0], 0
    while k < len(pts) - 1:
        far = k + 1
        for m in range(len(pts) - 1, k + 1, -1):
            if _clear_line(grid, mask, pts[k], pts[m]):
                far = m
                break
        out.append(far)
        k = far
    return [chain[i] for i in out]


def floor_graph(grid, mask, sources, targets):
    """The union of the shortest walks from each source to every target (flat cell indices) as
    runs between junctions: (keep cells, [[cell, ...], ...] each run's cells end to end)."""
    flat = mask
    links = set()
    for s in sources:
        parent = _dijkstra(flat, grid.nx, grid.ny, s, targets)
        for t in targets:
            c = t
            if c not in parent:
                continue
            while parent[c] >= 0:
                links.add((min(c, parent[c]), max(c, parent[c])))
                c = parent[c]
    adj = {}
    for a, b in links:
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    keys = set(sources) | set(targets)
    stops = {c for c, n in adj.items() if len(n) != 2 or c in keys}
    runs, seen = [], set()
    for s in stops:
        for n in adj[s]:
            if (s, n) in seen:
                continue
            run, prev, c = [s], s, n
            while c not in stops:
                run.append(c)
                nxt = adj[c][0] if adj[c][0] != prev else adj[c][1]
                prev, c = c, nxt
            run.append(c)
            seen.add((s, n))
            seen.add((c, prev))
            runs.append(_pull(grid, mask, run))
    return keys | stops, runs


def _out_of(ring, mid, normal):
    """`normal` turned to point out of `ring` at `mid`."""
    x = mid[0] + normal[0] * 0.5
    y = mid[1] + normal[1] * 0.5
    inside = build_rooms.inside([tuple(p[:2]) for p in ring], x, y)
    return (-normal[0], -normal[1]) if inside else normal


def _edge_normal(ring, pt):
    """Unit normal of the ring edge nearest to `pt`."""
    best = None
    pts = [tuple(p[:2]) for p in ring]
    for a, b in zip(pts, pts[1:] + pts[:1], strict=True):
        vx, vy = b[0] - a[0], b[1] - a[1]
        l2 = vx * vx + vy * vy or 1e-12
        t = max(0.0, min(1.0, ((pt[0] - a[0]) * vx + (pt[1] - a[1]) * vy) / l2))
        d = math.hypot(pt[0] - a[0] - t * vx, pt[1] - a[1] - t * vy)
        if best is None or d < best[0]:
            ln = math.sqrt(l2)
            best = (d, (vy / ln, -vx / ln))
    return best[1]


def door_index(tiles):
    """The entrance doors cut into the published model: the door index the export writes beside
    the tiles (models/main/doors/<tile>.json, tools/web-export/doors_index.py, #119), which the
    site build merges into viewer/doors.json. One door per id: {id, building, at (model x, y: the
    opening's middle), z (sill)}."""
    doors = {}
    for f in sorted(Path(tiles).glob("doors/*.json")):
        for d in json.loads(f.read_text())["doors"]:
            x, y, z = d["at"]
            doors[d["id"]] = dict(id=d["id"], building=d["building"], at=(x, y), z=z)
    return [doors[k] for k in sorted(doors)]


def _ring_gap(ring, pt):
    pts = [tuple(p[:2]) for p in ring]
    return min(_seg_dist(*pt, a, b) for a, b in zip(pts, pts[1:] + pts[:1], strict=True))


def entrances(plan, doors, outline):
    """Entrances of an area: [{name, level (None: by height), z, mid, out (outwards), cut}]. Each
    door cut into the model (`doors`: door_index) within REACH of the outline is an open entrance.
    A rough entry's entrance is left out when such a door lies within CUT_NEAR of it (that door
    stands for it); else it is closed: the shell's wall there is not cut yet."""
    out = []
    for d in doors:
        if _ring_gap(outline, d["at"]) > rough.REACH:
            continue
        n = _out_of(outline, d["at"], _edge_normal(outline, d["at"]))
        out.append(dict(name=d["id"], level=None, z=d["z"], mid=d["at"], out=n, cut=True))
    cut = [e["mid"] for e in out]
    for r in plan.get("rough", []):
        for k, e in enumerate(r.get("entrances", [])):
            mid = tuple(e["at"][:2])
            if any(math.dist(mid, c) <= CUT_NEAR for c in cut):
                continue
            n = _out_of(r["outline"], mid, _edge_normal(r["outline"], mid))
            name = f"{r['name']}_{k + 1}"
            out.append(dict(name=name, level=e["level"], z=None, mid=mid, out=n, cut=False))
    return out


def connectors(floors):
    """Stair and lift cores: [{kind, ring, levels, land}] (levels: the floors whose level the core
    spans; land: per level, the point where a walker steps on or off, from the block's own `landing`
    on that floor), one per core however many floors list its block."""
    cores = []
    for f in floors:
        for b in f.get("blocks", []):
            if b.get("kind") not in ("stair", "lift"):
                continue
            ring = [tuple(p[:2]) for p in b["ring"]]
            cx = sum(p[0] for p in ring) / len(ring)
            cy = sum(p[1] for p in ring) / len(ring)
            same = next(
                (c for c in cores if c["kind"] == b["kind"] and math.dist(c["at"], (cx, cy)) < 0.5),
                None,
            )
            if same:
                same["z0"], same["z1"] = min(same["z0"], b["z0"]), max(same["z1"], b["z1"])
            else:
                same = dict(kind=b["kind"], ring=ring, at=(cx, cy), z0=b["z0"], z1=b["z1"], land={})
                cores.append(same)
            if "landing" in b:
                same["land"][f["level"]] = tuple(b["landing"][:2])
    for c in cores:
        c["levels"] = [f["level"] for f in floors if c["z0"] - 0.5 <= f["floor"] <= c["z1"] - 1.0]
    return [c for c in cores if len(c["levels"]) > 1]


def building(name, plan, doors, places, parts=()):
    """The indoor graph of one area's interior, or None when it has no room to walk to. `parts`:
    floors of other plans that are part of this building (`part_of`); each joins the floor of its
    level, so a walk leads on where the two plans meet."""
    floors = sorted(rough.expand(plan), key=lambda f: f["level"])
    if not any(f.get("rooms") for f in floors):
        return None
    outline = [tuple(p[:2]) for p in floors[0]["outline"]]
    vol = build_rooms.area(name, floors, places, [])["volumes"][0]
    place = next(
        (p for p in places if p.get("name") == vol["building"] and p.get("kind") == "building"), {}
    )
    grid = Grid([p for f in [*floors, *parts] for p in f["outline"]])
    cores = connectors(floors)
    ents = entrances(plan, doors, outline)
    for e in ents:  # a cut door's floor: the level nearest its sill
        if e["level"] is None:
            e["level"] = min(floors, key=lambda f: abs(f["floor"] - e["z"]))["level"]
    nodes, edges, index = [], [], {}

    def node(level, cell):
        key = (level, cell)
        if key not in index:
            x, y = grid.centre(*divmod(cell, grid.nx))
            index[key] = len(nodes)
            nodes.append((round(x, 2), round(-y, 2) + 0.0, level))
        return index[key]

    landings = {}  # (core index, level) -> node
    room_nodes, ent_nodes = [], []
    for k, f in enumerate(floors):
        lv = f["level"]
        more = [p for p in parts if p["level"] == lv]
        mask = walkable(f, grid, k == 0, [b for g in floors for b in g.get("blocks", [])])
        for p in more:
            other = walkable(p, grid, k == 0)
            mask = bytearray(a | b for a, b in zip(mask, other, strict=True))
        lab, sizes = _components(grid, mask)
        main = max(range(len(sizes)), key=sizes.__getitem__) if sizes else -2
        sources, targets = [], []
        for ci, c in enumerate(cores):
            if lv not in c["levels"]:
                continue
            near = grid.near_ring(c["ring"], LANDING)
            cell = nearest_cell(
                grid,
                mask,
                *c["land"].get(lv, c["at"]),
                reach=NO_DOOR,
                allowed=lambda c, near=near, lab=lab, main=main: c in near and lab[c] == main,
            )
            if cell is not None:
                sources.append(cell)
                landings[(ci, lv)] = cell
        for ei, e in enumerate(ents):
            if e["level"] != lv:
                continue
            x, y = e["mid"][0] - e["out"][0] * INWARD, e["mid"][1] - e["out"][1] * INWARD
            cell = nearest_cell(grid, mask, x, y)
            if cell is not None:
                sources.append(cell)
                ent_nodes.append((ei, lv, cell))
        if not sources:
            continue
        # a room the plan draws with no door (its own cells are walled off from every entrance and
        # landing): the route ends at the nearest reachable point
        reached = {lab[s] for s in sources}
        for r in [r for g in (f, *more) for r in g.get("rooms", [])]:
            own = nearest_cell(grid, mask, *r["at"][:2])
            door = own is not None and lab[own] in reached
            if not door:
                own = nearest_cell(
                    grid,
                    mask,
                    *r["at"][:2],
                    reach=NO_DOOR,
                    allowed=lambda c, lab=lab, reached=reached: lab[c] in reached,
                )
            cell = own
            if cell is not None:
                targets.append(cell)
                room_nodes.append((r["number"], lv, cell, door))
        _keep, runs = floor_graph(grid, mask, sources, sources + targets)
        for s in sources + targets:
            node(lv, s)
        for run in runs:
            ids = [node(lv, c) for c in run]
            for a, b in zip(ids, ids[1:], strict=False):
                if a != b:
                    edges.append([a, b, WALK])
    for ci, c in enumerate(cores):
        ls = [lv for lv in c["levels"] if (ci, lv) in landings]
        for a, b in zip(ls, ls[1:], strict=False):
            kind = STAIR if c["kind"] == "stair" else LIFT
            edges.append([node(a, landings[(ci, a)]), node(b, landings[(ci, b)]), kind])
    level_y = {f["level"]: f["floor"] for f in floors}
    return dict(
        id=name,
        building=vol["building"],
        short=vol["short"],
        osm=place.get("osm", ""),
        levels=[dict(floor=lv, y=y) for lv, y in sorted(level_y.items())],
        nodes=[v for n in nodes for v in n],
        edges=edges,
        entrances=[
            dict(
                name=ents[ei]["name"],
                node=node(lv, cell),
                x=round(ents[ei]["mid"][0] + ents[ei]["out"][0] * OUT, 2),
                z=round(-(ents[ei]["mid"][1] + ents[ei]["out"][1] * OUT), 2) + 0.0,
                cut=ents[ei]["cut"],
            )
            for ei, lv, cell in ent_nodes
        ],
        rooms=[dict(name=n, node=node(lv, cell), door=door) for n, lv, cell, door in room_nodes],
        unverified=vol["unverified"],
    )


def town(small):
    """The walks in the small rooms that give them (`ways` in viewer/smallrooms.json)."""
    out = []
    for one in json.loads(Path(small).read_text())["rooms"]:
        if ways := one.get("ways"):
            node, x, z = ways["entrance"]
            out.append(
                {key: ways[key] for key in ("building", "levels", "nodes", "edges")}
                | dict(id=one["id"], short="", osm="")
                | dict(
                    entrances=[
                        dict(name=one["id"], node=node, x=x, z=z, cut=True)
                        | (dict(stairs=True) if ways.get("stairs") else {})
                    ]
                )
                | dict(rooms=[dict(name=r["name"], node=r["node"]) for r in ways["rooms"]])
            )
    return out


def build(
    scripted=build_rooms.SCRIPTED,
    places_file=ROOT / "viewer" / "places.json",
    tiles=ROOT / "models" / "main",
    small=ROOT / "viewer" / "smallrooms.json",
):
    """The indoor graphs of every interior plan the tiles carry (as build_rooms.build)."""
    places = json.loads(Path(places_file).read_text())["places"]
    names = build_rooms.tile_names(tiles)
    doors = door_index(tiles)
    out = dict(
        source=(
            "blender/scripted/<area>/interior.json: walls, doors, stairs, lifts and rooms"
            " read off plans (UNVERIFIED)"
        ),
        builder="tools/places/build_indoor.py",
        frame="three.js viewer metres: x east, z = -model y (grid north is -z); floors by number",
        kinds=dict(walk=WALK, stair=STAIR, lift=LIFT),
        buildings=[],
    )
    shut = build_rooms.layout.closed()
    plans, parts = build_rooms.plans(scripted), {}
    for _file, plan in plans:
        floors = rough.expand(plan)
        if "part_of" in plan and build_rooms.exported(floors, names):
            parts.setdefault(plan["part_of"], []).extend(floors)
    for plan_file, plan in plans:
        if plan_file.parent.name in shut:  # a closed building has no way in
            continue
        if "part_of" in plan:
            continue
        floors = rough.expand(plan)
        if not floors or not build_rooms.exported(floors, names):
            continue
        area = plan_file.parent.name
        one = building(area, plan, doors, places, parts.get(area, ()))
        if one:
            out["buildings"].append(one)
    out["buildings"] += town(small)
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=ROOT / "viewer" / "indoor.json")
    args = parser.parse_args(argv)
    out = build()
    args.out.write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False) + "\n")
    for b in out["buildings"]:
        n, e, d, r = len(b["nodes"]) // 3, len(b["edges"]), len(b["entrances"]), len(b["rooms"])
        print(f"{b['id']}: {n} nodes, {e} edges, {d} entrances, {r} rooms")
    return 0


if __name__ == "__main__":
    sys.exit(main())
