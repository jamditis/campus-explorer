"""One seamless ground for the southwest build: terrain, paving and turf cut from a single
triangulation.

Every surface outline in the plan is a constraint of one Delaunay triangulation of the footprint, so
neighbouring surfaces share their edge vertices: no overlaps, no gaps and nothing to flicker.
Heights come
from the 3DEP LiDAR ground (class 2) returns, smoothed; near the footprint edge they blend into the
ground
the published tiles already have there, so the seam to the other source models is flush.
"""

import math
import sys
from pathlib import Path

import bmesh
import bpy
import court_steps
import gaps
import geom
import kit
import layout
import numpy as np
import seam as seam_mod
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
from terrain import EDGE_TUCK, Terrain, _edge_distance, _inside, flood  # noqa: F401

GRID = 2.0  # spacing of the points that make the ground follow the terrain, metres
# the web export files an object under the tile that holds its centre: one object per tile
TILE = 160.0
LIP = 0.6  # depth of the skirt that closes any crack along the footprint edge
CURB_H, CURB_W = 0.15, 0.15
CURB_FLAT = 0.01  # metres: a roadworks curb keeps the points that hold it this close to its road
# base colours, linear RGB. Asphalt without a paint texture is retoned by the viewer (look.js); a
# painted
# sheet carries its own tone (paint.py), chosen to come out the same.
COLOUR = {
    # Mulch, concrete and pavers: the tones the campus shows in photographs, the same numbers as
    # MEASURED in viewer/tone.js, which gives them to the tiles exported before (docs/VIEWER.md,
    # "Daylight against the photographs"; tests/look.test.mjs holds the two together). The others
    # are matched to the neighbouring models as the viewer shows them: lawn = their grey lawns
    # after the viewer's lawn tint; asphalt above 0.45 comes out at the viewer's top asphalt tone
    # (0.19), the tone of the main model's College Avenue
    "lawn": (0.312, 0.356, 0.184),
    "mulch": (0.062, 0.054, 0.0415),
    "gravel": (0.23, 0.21, 0.19),
    "river_stone": (0.27, 0.27, 0.27),  # rounded pale grey stones, 5 to 15 cm (Joe's photo)
    "asphalt": (0.5, 0.5, 0.49),
    "turf": (0.03, 0.12, 0.04),
    "concrete": (0.425, 0.378, 0.32),  # a warm sand grey
    "concrete_worn": (0.28, 0.25, 0.2),  # old concrete, two thirds as light in the 2020 ortho
    "brick": (0.32, 0.11, 0.07),
    "pavers": (0.33, 0.27, 0.235),  # the tan and grey blocks of the theatre's drive
    "brick_pavers": (0.6, 0.24, 0.1),  # red brick laid flat: the plaza of the Alumni Green
    "flagstone": (0.36, 0.31, 0.235),  # tan and grey natural stone (photographs of the stage)
    "water": (0.02, 0.045, 0.045),  # dark blue-green; the viewer sets its own (look.js, water)
}
ROUGH = {
    "lawn": 1.0,
    "mulch": 1.0,
    "gravel": 0.95,
    "river_stone": 0.9,
    "asphalt": 0.92,
    "turf": 0.9,
    "concrete": 0.85,
    "concrete_worn": 0.88,
    "brick": 0.88,
    "pavers": 0.88,
    "brick_pavers": 0.88,
    "flagstone": 0.85,
    "water": 0.06,
}
PAVED = {
    "asphalt", "turf", "concrete", "concrete_worn", "brick", "pavers", "brick_pavers", "flagstone",
}  # fmt: skip


def _densify(ring, step):
    return [(p[0], p[1]) for p in geom.resample(ring, step, True)]


def triangulate(lay):
    """Constrained triangulation of the footprint. Returns (xy array, triangles, surface index per
    triangle).
    """
    # an area with roadworks is ten times the size of the others and its roads are even slopes: a
    # coarser grid inside, the same points along its edge; a long area of woods and verges asks for
    # one itself (`grid` in footprint.json)
    grid = lay.get("grid") or (2 * GRID if lay.get("roadworks") else GRID)
    foot = _densify(lay["footprint"], GRID)
    # the edge samples either side of a step in the neighbour's ground (Terrain.break_points):
    # vertices there put this ground's step where the neighbour's is, not across a grid gap
    foot = geom.insert_on_ring(foot, lay.get("edge_points", ()))
    # the points another scripted area puts on an edge shared with it (seam.py): both meshes then
    # have their vertices there at the same places
    foot = geom.insert_on_ring(foot, lay.get("seam_points", ()))
    pts, edges = [], []

    def add_ring(ring):
        base = len(pts)
        pts.extend(ring)
        edges.extend((base + i, base + (i + 1) % len(ring)) for i in range(len(ring)))

    add_ring(foot)
    for s in lay["surfaces"]:
        add_ring(_densify(s["ring"], grid))
        for h in s["holes"]:
            add_ring(_densify(h, grid))
    # a seating bowl's outline: the ground held under the bowl (terrain caps) ends exactly on it,
    # so no triangle runs from the concourse over the rows
    for ring in lay.get("caps", ()):
        add_ring(_densify(ring, GRID))
    # lines in from a step in the neighbour's ground (Terrain.break_lines): each side of the
    # step takes only its own heights inside the edge too
    for line in lay.get("edge_lines", ()):
        base = len(pts)
        pts.extend(tuple(p) for p in line)
        edges.extend((base + i, base + i + 1) for i in range(len(line) - 1))
    for line in lay.get("cap_lines", ()):  # and on its risers, so no triangle spans a step
        dense = [(p[0], p[1]) for p in geom.resample(list(line), GRID, False)] + [tuple(line[-1])]
        base = len(pts)
        pts.extend(dense)
        edges.extend((base + i, base + i + 1) for i in range(len(dense) - 1))
    # terrain-following points on a staggered grid, kept clear of the outlines so no slivers form
    b = geom.bounds(foot)
    cons = np.array(pts)
    cells = {}
    for x, y in cons:
        cells.setdefault((int(x // 1), int(y // 1)), []).append((x, y))
    row = 0
    y = b[1] + grid / 2
    while y < b[3]:
        x = b[0] + (grid / 2 if row % 2 else grid)
        while x < b[2]:
            near = False
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for q in cells.get((int(x // 1) + dx, int(y // 1) + dy), ()):
                        if (q[0] - x) ** 2 + (q[1] - y) ** 2 < 0.49:
                            near = True
            if not near and geom.inside(foot, x, y):
                pts.append((x, y))
            x += grid
        y += grid * 0.866
        row += 1
    res = delaunay_2d_cdt([Vector(p) for p in pts], edges, [], 0, 1e-5)
    xy = np.array([(v.x, v.y) for v in res[0]])
    tris = np.array([f for f in res[2] if len(f) == 3], int)
    cx, cy = xy[tris].mean(1).T
    keep = _inside(foot, cx, cy)
    tris, cx, cy = tris[keep], cx[keep], cy[keep]
    owner = np.full(len(tris), -1)  # -1 = base ground (lawn)
    for i, s in enumerate(lay["surfaces"]):  # already sorted by layer: later entries win
        bb = geom.bounds(s["ring"])
        m = (cx >= bb[0]) & (cx <= bb[2]) & (cy >= bb[1]) & (cy <= bb[3])
        if not m.any():
            continue
        idx = np.nonzero(m)[0]
        hit = _inside(s["ring"], cx[idx], cy[idx])
        for h in s["holes"]:
            hit &= ~_inside(h, cx[idx], cy[idx])
        owner[idx[hit]] = i
    return xy, tris, owner


def without_openings(lay, xy, tris, owner):
    """The triangles less those of a surface marked `opening` (a flight of steps stands there), and
    the rims of the openings: edges with ground on one side only that get no skirt, since the
    flight's risers close them."""
    shut = np.array([o >= 0 and bool(lay["surfaces"][o].get("opening")) for o in owner])
    rims = {
        (min(a, b), max(a, b)) for t in tris[shut] for a, b in zip(t, np.roll(t, -1), strict=True)
    }
    return tris[~shut], owner[~shut], rims


def level_fields(lay, terrain, xy, tris, owner, z):
    """Paving on a level of its own (`field`, court_steps.Field) takes that level's heights, blended
    at the footprint edge as other paving is."""
    for i, s in enumerate(lay["surfaces"]):
        if "field" in s and (owner == i).any():
            v = np.unique(tris[owner == i])
            x, y = xy[v].T
            z[v] = terrain.blend(x, y, court_steps.Field(s["field"])(x, y))
    return z


def heights(lay, terrain, xy, tris, owner):
    """
    Vertex heights: smoothed ground on paving, lighter smoothing elsewhere, blended at the footprint
    edge.
    """
    kinds = np.array([lay["surfaces"][o]["kind"] if o >= 0 else "lawn" for o in owner])
    paved = np.zeros(len(xy), bool)
    graded = np.array(
        [o >= 0 and lay["surfaces"][o].get("grade", True) for o in owner]
    )  # a pad on a bank follows the bank
    paved[np.unique(tris[np.isin(kinds, list(PAVED)) & graded])] = True
    # every paving vertex, graded or not ("grade": false walks follow the ground), meets the
    # neighbour flush; the rest (lawn, mulch, gravel, water) meets it EDGE_TUCK under it
    paving = np.zeros(len(xy), bool)
    paving[np.unique(tris[np.isin(kinds, list(PAVED))])] = True
    z = terrain.surface(xy[:, 0], xy[:, 1], paved, capped=False, soft=~paving)
    z = level_fields(lay, terrain, xy, tris, owner, z)
    flights = [b for b in lay.get("buildings", []) if b.get("style") == "court_steps"]
    if flights:  # not on the footprint's edge, which belongs to the neighbour's ground as well
        inner = np.clip(_edge_distance(lay["footprint"], xy[:, 0], xy[:, 1]) / 0.5, 0, 1)
        z += (court_steps.meet_ends(xy[:, 0], xy[:, 1], z, flights) - z) * inner
    # under a seating bowl the ground is held below the rows (terrain caps); the ground outside
    # keeps its own height on the bowl's outline, so a vertex there has both
    zc = terrain.cap(xy[:, 0], xy[:, 1], z)
    # water is one level sheet; the ground round it meets it at the shore vertices it shares
    levels = {}
    for i, s in enumerate(lay["surfaces"]):
        if s["kind"] == "water" and (owner == i).any():
            levels[i] = s["level"] if "level" in s else terrain.water_level(s["ring"])
            print(f"SW water {s['name']}: level {levels[i]:.2f} m")
        elif "level" in s and (owner == i).any():  # paving held at another model's level
            levels[i] = s["level"]
    return flood(zc, tris, owner, levels), flood(z, tris, owner, levels)


def build(lay, terrain, image_dir=None, seam=None):
    """Make the ground objects (one per kind, verified and UNVERIFIED apart). Returns them.
    `seam` (seam.Seam) holds the heights of outline vertices of the areas built before this one."""
    lay["edge_points"], lay["edge_lines"] = terrain.break_points(), terrain.break_lines()
    xy, tris, owner = triangulate(lay)
    tris, owner, rims = without_openings(lay, xy, tris, owner)
    zcap, zfree = heights(lay, terrain, xy, tris, owner)
    if seam is not None:  # vertices on an edge shared with an area built before take its heights
        # (only vertices the mesh uses: the triangulation also holds points of surface outlines
        # that end just outside the footprint, and a later area took such a point for a vertex)
        used = np.unique(tris)
        on = used[_edge_distance(lay["footprint"], xy[used, 0], xy[used, 1]) < 0.005]
        known = seam.take(xy[on])
        # a vertex the first area has none at lies on its mesh's edge there (seam.Seam)
        miss = np.isnan(known)
        # both meshes had the vertex before (sw17's seam): a vertex of the first area this mesh
        # has without the first area's vertices it took (`seam_new`), not one met on its edge
        old = ~miss
        if lay.get("seam_new") and old.any():
            took = {tuple(p) for p in lay["seam_new"]}
            before = [p for p in lay["seam_points"] if tuple(p) not in took]
            xy0, tris0, _owner0 = triangulate(dict(lay, seam_points=before))
            u0 = np.unique(tris0)
            v0 = xy0[u0[_edge_distance(lay["footprint"], xy0[u0, 0], xy0[u0, 1]) < 0.005]]
            for k, (x, y) in enumerate(xy[on]):
                if old[k]:
                    old[k] = bool(len(v0)) and np.hypot(v0[:, 0] - x, v0[:, 1] - y).min() < 0.021
        known[miss] = seam.along(xy[on[miss]])
        # lot paving is only raised: a vertex only one of the two meshes had before (sw17 kept its
        # own height there) keeps that where the shared one is lower (seam.taken)
        lot = np.zeros(len(xy), bool)
        for t, o in zip(tris, owner, strict=True):
            if o >= 0:
                s = lay["surfaces"][o]
                if s["kind"] in PAVED and s.get("grade", True) and not s.get("road"):
                    lot[t] = True
        # paving held at a `level` keeps it on the shared edge too (seam.taken)
        level = np.zeros(len(xy), bool)
        for t, o in zip(tris, owner, strict=True):
            if o >= 0 and "level" in lay["surfaces"][o] and lay["surfaces"][o]["kind"] != "water":
                level[t] = True
        got = seam_mod.taken(known, zfree[on], lot[on], old, level[on])
        held = zcap[on] < zfree[on] - 1e-6  # held under a bowl in this area: it keeps that
        zfree[on[got]] = known[got]
        zcap[on[got & ~held]] = known[got & ~held]
        # this mesh's outline edges (used by one triangle) between those vertices
        index = {int(v): k for k, v in enumerate(on)}
        uses = {}
        for t in tris:
            for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                key = (min(a, b), max(a, b))
                uses[key] = uses.get(key, 0) + 1
        rim = [
            (index[a], index[b])
            for (a, b), n in uses.items()
            if n == 1 and a in index and b in index
        ]
        seam.record(xy[on], zfree[on], rim)
    met = np.unique(tris)
    terrain.check(*xy[met].T, zfree[met])
    capped = terrain.under_caps(*xy[tris].mean(1).T)  # triangles under a bowl
    groups = {}
    for t, o, under in zip(tris, owner, capped, strict=True):
        s = lay["surfaces"][o] if o >= 0 else dict(kind="lawn", name="Ground", sheets=None)
        cx, cy = xy[t].mean(0)
        key = (s["kind"], bool(s.get("unverified")), math.floor(cx / TILE), math.floor(cy / TILE))
        groups.setdefault(key, []).append((t, s, under))
    if lay["own_tiles"]:  # a few triangles past a grid line stay with the tile beside them
        for kind in {k[:2] for k in groups}:
            cells = {
                k[2:]: {(k, n) for n in range(len(v))} for k, v in groups.items() if k[:2] == kind
            }
            for cell, tri in layout.join_few(cells).items():
                groups[kind + cell] = [groups[k][n] for k, n in sorted(tri)]
                for k in {k for k, _ in tri} - {kind + cell}:
                    del groups[k]
    # triangles on the footprint edge get a skirt: an edge used by one triangle only
    count = {}
    for t in tris:
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            count[(min(a, b), max(a, b))] = count.get((min(a, b), max(a, b)), 0) + 1
    objects = []
    for (kind, unverified, tx, ty), items in sorted(groups.items()):
        name = f"SW_ground_{lay['area']}_{kind}_{tx}_{ty}" + ("_UNVERIFIED" if unverified else "")
        bm = bmesh.new()
        uv = bm.loops.layers.uv.new("UVMap")
        mats, vmap, now = [], {}, {}

        def vert(i, bm=bm, vmap=vmap, now=now):
            key = (i, now["under"])
            if key not in vmap:
                vmap[key] = bm.verts.new((xy[i, 0], xy[i, 1], now["z"][i]))
            return vmap[key]

        def slot(material, mats=mats):
            if material not in mats:
                mats.append(material)
            return mats.index(material)

        for t, s, under in items:
            rgb = kit.srgb(s["colour"]) if "colour" in s else COLOUR[kind]
            plain = kit.mat(kind, layout.tone(s), rgb, ROUGH[kind])
            z = zcap if under else zfree  # read by the skirt below, and by vert() through `now`
            now.update(z=z, under=under)
            # anticlockwise seen from above, so the face looks up and its skirt looks outward
            (ax, ay), (bx, by), (cx, cy) = xy[t]
            if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) < 0:
                t = t[::-1]
            face = bm.faces.new([vert(i) for i in t])
            face.smooth = True
            sheet = None
            if s.get("sheets"):
                to_local = geom.frame((0.0, 0.0), s["sheets"][0]["angle"])[0]
                cu = to_local(*xy[t].mean(0))[0]
                sheet = next(
                    (sh for sh in s["sheets"] if sh["cut0"] <= cu <= sh["cut1"]), s["sheets"][-1]
                )
                for loop, i in zip(face.loops, t, strict=True):
                    u, v = to_local(xy[i, 0], xy[i, 1])
                    loop[uv].uv = (
                        (u - sheet["u0"]) / (sheet["u1"] - sheet["u0"]),
                        (v - sheet["v0"]) / (sheet["v1"] - sheet["v0"]),
                    )
            face.material_index = slot(sheet_material(kind, sheet, image_dir) if sheet else plain)
            for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                edge = (min(a, b), max(a, b))
                if count[edge] == 1 and edge not in rims:  # outer edge: skirt down, facing outward
                    up = terrain.neighbour_z(xy[[a, b], 0], xy[[a, b], 1])
                    # down to the neighbour's ground where that lies deeper than the lip
                    foot = np.fmax(np.fmin(z[[a, b]] - LIP, up - EDGE_TUCK), z[[a, b]] - 2)
                    lo = [bm.verts.new((*xy[i], h)) for i, h in zip((a, b), foot, strict=True)]
                    lip = bm.faces.new([vert(b), vert(a), lo[0], lo[1]])
                    lip.material_index = slot(plain)
                    # beside a neighbour with tiles of its own: on across the gap, under its edge
                    over = [gaps.across(xy[i], lay["beside"], gaps.UNDER) for i in (a, b)]
                    if all(over):
                        ends = [
                            bm.verts.new((x, y, z[i] - gaps.SINK))
                            for i, (x, y) in zip((a, b), over, strict=True)
                        ]
                        reach = bm.faces.new([vert(b), vert(a), ends[0], ends[1]])
                        reach.material_index = slot(plain)
                    # where the neighbour's ground stands higher (a bank beside a road), a face up
                    # to
                    # it, seen from this side: without it you would look under the neighbour's edge
                    if terrain.stands_over(up, z[[a, b]]):
                        hi = [
                            bm.verts.new((xy[i, 0], xy[i, 1], max(z[i], h) + 0.02))
                            for i, h in zip((a, b), up, strict=True)
                        ]
                        bank = bm.faces.new([vert(a), vert(b), hi[1], hi[0]])
                        bank.material_index = slot(
                            kit.mat("lawn", "bank_edge", COLOUR["lawn"], 1.0)
                        )
        # no recalc_face_normals here: on an open sheet it flips whole patches face down
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        for m in mats:
            me.materials.append(m)
        ob = bpy.data.objects.new(name, me)
        kit.collection().objects.link(ob)
        objects.append(ob)
    objects.extend(curbs(lay, terrain))
    return objects


def sheet_material(kind, sheet, image_dir):
    """Material that shows one authored paint sheet through the UV map."""
    # painted natural grass goes to the viewer as turf: no lawn tint over the chalk, no grass tufts
    shown = "turf" if kind == "lawn" else kind
    m = kit.mat(shown, sheet["name"].replace("authored_", "painted_"), COLOUR[kind], ROUGH[kind])
    nt = m.node_tree
    # a missing sheet would export the surface with no paint and no error (#388: the road went out
    # without its lines), so stop the build and name the step that draws the sheets
    png = f"{image_dir}/{sheet['name']}.png"
    if not image_dir or not Path(png).exists():
        sys.exit(f"paint sheet {png} is missing: run blender/scripted/paint.py DATA_DIR")
    if not any(n.type == "TEX_IMAGE" for n in nt.nodes):
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(png, check_existing=True)
        nt.links.new(tex.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    return m


def sheet_uvs(b, material, sheet):
    """Map the faces of `material` onto a paint sheet: plan metres to the sheet's 0..1."""
    uv = b.bm.loops.layers.uv.get("UVMap") or b.bm.loops.layers.uv.new("UVMap")
    k = b.slot(material)
    for f in b.bm.faces:
        if f.material_index == k:
            for loop in f.loops:
                loop[uv].uv = layout.sheet_uv(sheet, loop.vert.co.x, loop.vert.co.y)


def curbs(lay, terrain):
    """Sweep a 0.15 m curb along every curb line, on the side away from the carriageway."""
    asphalt = [s for s in lay["surfaces"] if s["kind"] == "asphalt"]

    def on_road(x, y):
        return any(geom.inside(s["ring"], x, y) for s in asphalt)

    own = court_steps.own_level(lay["surfaces"])
    out = {}
    for c in lay["curbs"]:
        line = c["line"]
        closed = c.get("closed", False)
        pts = geom.resample(line, 4.0 if lay["roadworks"] else 1.5, closed)
        if closed:
            pts.append(pts[0])
        mid = pts[len(pts) // 2]
        nxt = pts[min(len(pts) - 1, len(pts) // 2 + 1)]
        prv = pts[len(pts) // 2 - 1]
        tx, ty = nxt[0] - prv[0], nxt[1] - prv[1]
        ln = math.hypot(tx, ty) or 1.0
        left = (-ty / ln, tx / ln)
        # the curb body goes to the side that is not carriageway
        side = (
            -1.0
            if on_road(mid[0] + left[0] * 0.4, mid[1] + left[1] * 0.4)
            and not on_road(mid[0] - left[0] * 0.4, mid[1] - left[1] * 0.4)
            else 1.0
        )
        dense = [(p[0], p[1]) for p in pts]
        if closed:  # offset the ring as a ring, so its two ends get the same normal and meet
            back = geom.offset(dense[:-1], side * CURB_W, True)
            back.append(back[0])
        else:
            back = geom.offset(dense, side * CURB_W, False)
        kind = c.get("kind", "concrete")
        key = (kind, bool(c.get("unverified")))
        b = out.get(key)
        if b is None:
            b = out[key] = kit.Builder(
                f"SW_curbs_{lay['area']}_{kind}" + ("_UNVERIFIED" if key[1] else "")
            )
        m = kit.mat(
            "concrete" if kind == "concrete" else "stone",
            f"curb_{kind}",
            (0.40, 0.39, 0.37) if kind == "concrete" else (0.45, 0.44, 0.43),
            0.8,
        )
        zf = terrain.surface(np.array([p[0] for p in dense]), np.array([p[1] for p in dense]), True)
        zf = court_steps.beside(dense, side, own, zf, terrain.blend)
        if lay["roadworks"]:  # long, straight and even: a face as long as the curb stays so
            at = [(*p, float(z)) for p, z in zip(dense, zf, strict=True)]
            keep = geom.thin(at, CURB_FLAT)
            dense, back, zf = ([v[i] for i in keep] for v in (dense, back, zf))
        up = [CURB_H * k for k in geom.taper(dense, *c.get("fall", (0, 0)))]
        verts, faces = [], []
        for i, (f, bk) in enumerate(zip(dense, back, strict=True)):
            verts += [
                (f[0], f[1], zf[i] - 0.05),
                (f[0], f[1], zf[i] + up[i]),
                (bk[0], bk[1], zf[i] + up[i]),
                (bk[0], bk[1], zf[i] - 0.05),
            ]
            if i:
                a, d = (i - 1) * 4, i * 4
                quads = [
                    (a, d, d + 1, a + 1),
                    (a + 1, d + 1, d + 2, a + 2),
                    (a + 2, d + 2, d + 3, a + 3),
                ]
                faces += quads if side > 0 else [q[::-1] for q in quads]
        n = len(dense)
        if not closed:  # end caps
            faces += [
                (0, 1, 2, 3) if side > 0 else (3, 2, 1, 0),
                ((n - 1) * 4 + 3, (n - 1) * 4 + 2, (n - 1) * 4 + 1, (n - 1) * 4)
                if side > 0
                else ((n - 1) * 4, (n - 1) * 4 + 1, (n - 1) * 4 + 2, (n - 1) * 4 + 3),
            ]
        b.faces(verts, faces, m)
    return [b.finish(weld=0.0) for b in out.values()]
