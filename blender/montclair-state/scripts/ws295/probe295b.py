# ws295 probe295b (read only, never saves): the Kasser amphitheatre berm as one continuous height field (#295 spot 2).
# probe295a's per-edge strips overlapped at the seat rows' stepped ends (review of the first PR head). Here every rim
# vertex (where the bowl's top meets a side face that drops, with no bowl just outside) casts a cone down at 1 in SLOPE;
# on a GRID-metre grid round the bowl the berm's height is the highest cone, kept where it stands over the ground and off
# the walks. Under the bowl it stays 5 cm under the bowl's surface, so its edge never shows at the joint. Only the bowl,
# the terrain and the walks are evaluated. argv after --: file out.json
import json
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

f, out = sys.argv[sys.argv.index("--") + 1:][:2]
BOWL, TERRAIN, WALKS = "Kasser_amphitheater_bowl_hl", "Terrain_LiDAR_DTM_1m", "Footpaths_OSM"
APRON = "WS60_terrain_edge_apron_LiDAR_to_skirt"  # lies over the terrain in places: the ground is the higher of the two
SLOPE, REACH, GRID, LIFT, UNDER, CLEAR = 2.5, 8.0, 0.25, 0.01, 0.05, 1.0  # REACH: the highest step (2.56 m) needs 6.4 m
bpy.ops.wm.open_mainfile(filepath=f, load_ui=False)
for o in bpy.data.objects:
    if o.name not in (BOWL, TERRAIN, WALKS, APRON):
        o.hide_viewport = True
dg = bpy.context.evaluated_depsgraph_get()


def tree(name):
    ob = bpy.data.objects[name]
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    mw = ob.matrix_world
    mats = [(me.materials[p.material_index].name if me.materials and me.materials[p.material_index] else "") for p in me.polygons]
    t = BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons])
    ev.to_mesh_clear()
    return t, mats


bowl_t, _ = tree(BOWL)
terr_t, terr_m = tree(TERRAIN)
walk_t, _ = tree(WALKS)
apron_t, _ = tree(APRON)
ob = bpy.data.objects[BOWL]
bm = bmesh.new()
bm.from_mesh(ob.data)
bm.transform(ob.matrix_world)
bm.normal_update()
rim = set()
for e in bm.edges:
    if len(e.link_faces) != 2:
        continue
    fa, fb = e.link_faces
    top, side = (fa, fb) if fa.normal.z > fb.normal.z else (fb, fa)
    if top.normal.z < 0.8 or abs(side.normal.z) > 0.35 or side.calc_center_median().z > min(v.co.z for v in e.verts):
        continue
    n = Vector((side.normal.x, side.normal.y, 0))
    if n.length < 1e-6:
        continue
    n.normalize()
    mid = (e.verts[0].co + e.verts[1].co) / 2
    probe = mid + n * 0.3
    hit, *_ = bowl_t.ray_cast(Vector((probe.x, probe.y, mid.z + 1)), Vector((0, 0, -1)), 30)
    if hit is not None and hit.z > mid.z - 3:
        continue
    for v in e.verts:
        rim.add((round(v.co.x, 4), round(v.co.y, 4), round(v.co.z, 4)))
R = np.array(sorted(rim))
x0, x1 = R[:, 0].min() - REACH, R[:, 0].max() + REACH
y0, y1 = R[:, 1].min() - REACH, R[:, 1].max() + REACH
xs, ys = np.arange(x0, x1 + GRID / 2, GRID), np.arange(y0, y1 + GRID / 2, GRID)
Z = np.full((len(ys), len(xs)), np.nan)
G = np.full((len(ys), len(xs)), np.nan)  # the ground's height
K = np.zeros((len(ys), len(xs)), dtype=int)  # 1 berm, 2 under the bowl, 3 the ground (higher than the cones), 4 a walk
cats = {"berm": 0, "under_bowl": 0, "walk": 0, "ground_higher": 0}
for j, y in enumerate(ys):
    d = np.hypot(R[None, :, 0] - xs[:, None], R[None, :, 1] - y)  # (nx, nrim)
    env = (R[None, :, 2] - d / SLOPE).max(axis=1)
    near_rim = d.min(axis=1)
    for i, x in enumerate(xs):
        top = float(env[i])
        b, *_ = bowl_t.ray_cast(Vector((x, y, top + 30)), Vector((0, 0, -1)), 60)
        g, gn, gi, _ = terr_t.ray_cast(Vector((x, y, top + 30)), Vector((0, 0, -1)), 80)
        a, *_ = apron_t.ray_cast(Vector((x, y, top + 30)), Vector((0, 0, -1)), 80)
        if a is not None and (g is None or a.z > g.z):
            g = a
        if g is None:
            continue
        G[j, i] = g.z
        if b is not None:
            Z[j, i] = min(top, b.z - UNDER)
            K[j, i] = 2
            cats["under_bowl"] += 1
            continue
        w, *_ = walk_t.ray_cast(Vector((x, y, top + 30)), Vector((0, 0, -1)), 80)
        if w is not None and w.z > g.z - 0.05:  # a walk: no berm
            K[j, i] = 4
            cats["walk"] += 1
            continue
        # where the ground falls away faster than the cones, the berm still comes down to it before REACH, 1 in 1 at the end
        top = min(top, g.z + LIFT + max(0.0, REACH - 0.5 - float(near_rim[i])))
        if top <= g.z + LIFT:  # the ground is higher: kept at the ground, so the berm's outer edge lies on it
            Z[j, i] = g.z + LIFT
            K[j, i] = 3
            cats["ground_higher"] += 1
            continue
        Z[j, i] = top
        K[j, i] = 1
        cats["berm"] += 1
# near a walk the berm lies on the ground (within CLEAR of it) and rises 1 in SLOPE beyond, so it never meets a path
wk = np.argwhere(K == 4)
if len(wk):
    WP = np.column_stack([xs[wk[:, 1]], ys[wk[:, 0]]])
    for j, i in np.argwhere(K == 1):
        d = np.hypot(WP[:, 0] - xs[i], WP[:, 1] - ys[j]).min()
        cap = G[j, i] + LIFT + max(0.0, d - CLEAR) / SLOPE
        if cap < Z[j, i]:
            Z[j, i] = cap
mat = terr_m[terr_t.ray_cast(Vector((R[0, 0] + 3, R[0, 1], 300)), Vector((0, 0, -1)), 400)[2]] if len(R) else ""
json.dump({"x0": float(x0), "y0": float(y0), "step": GRID, "z": [[None if np.isnan(v) else round(float(v), 3) for v in r] for r in Z],
           "k": K.tolist(), "material": "COLE_lawn_post2020_bs", "ground_material_sample": mat}, open(out, "w"))
edge = np.concatenate([K[0, :], K[-1, :], K[:, 0], K[:, -1]])
if (edge == 1).any():
    raise SystemExit(f"PROBE295B berm cells on the grid's border: {int((edge == 1).sum())} (the berm would end in mid-air)")
print("PROBE295B rim verts", len(R), "grid", Z.shape, cats, flush=True)
