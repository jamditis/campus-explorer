# ws295 probe295a (read only, never saves): the Kasser amphitheatre's outer rim (#295 spot 2, #228). Where the bowl's top
# meets a side face that drops, and no bowl surface lies just outside, the rim stands over the ground outside it. For each
# such rim edge, sample the ground (terrain and walks, evaluated, so the geometry-node re-snap counts) 1 m and 2 m out and
# write the apron strip that brings the lawn up to the rim. Only the bowl, the terrain and the walks are evaluated.
# argv after --: file out.json
import json
import sys
from collections import Counter

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

f, out = sys.argv[sys.argv.index("--") + 1:][:2]
BOWL, GROUND = "Kasser_amphitheater_bowl_hl", ["Terrain_LiDAR_DTM_1m", "Footpaths_OSM"]
SLOPE, W_MIN, W_MAX, MIN_STEP, LIFT = 2.5, 1.0, 4.0, 0.05, 0.02  # berm: 2.5 m out per metre of step
bpy.ops.wm.open_mainfile(filepath=f, load_ui=False)
for o in bpy.data.objects:
    if o.name not in [BOWL] + GROUND:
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
grounds = [(n, *tree(n)) for n in GROUND]


def ground(x, y, z0):
    best = None
    for n, t, mats in grounds:
        loc, nrm, idx, _ = t.ray_cast(Vector((x, y, z0 + 5)), Vector((0, 0, -1)), 20)
        if loc is not None and (best is None or loc.z > best[0]):
            best = (loc.z, n, mats[idx])
    return best


ob = bpy.data.objects[BOWL]
bm = bmesh.new()
bm.from_mesh(ob.data)
bm.transform(ob.matrix_world)
bm.normal_update()
bm.verts.ensure_lookup_table()
mats = Counter()
rim, vn = [], {}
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
        continue  # another part of the bowl lies just outside: an inner riser, not the rim
    rim.append(e)
    for v in e.verts:
        vn[v.index] = vn.get(v.index, Vector((0, 0, 0))) + n
# one row per rim vertex, shared by the strips on both sides of it, so neighbouring strips never leave a slit
row = {}
for i, acc in vn.items():
    v = bm.verts[i].co
    n = Vector((acc.x, acc.y, 0))
    if n.length < 1e-6:
        continue
    n.normalize()
    g0 = ground(*(v + n * W_MIN).xy, v.z)
    if g0 is None:
        continue
    W = min(W_MAX, max(W_MIN, SLOPE * (v.z - g0[0])))
    d = 0.25
    while d <= W:  # stop short of a walk: the berm never buries a path
        g = ground(*(v + n * d).xy, v.z)
        if g is not None and g[1] == "Footpaths_OSM":
            W = max(0.5, d - 0.2)
            break
        d += 0.25
    g1, g2 = ground(*(v + n * (W / 2)).xy, v.z), ground(*(v + n * W).xy, v.z)
    if g1 is None or g2 is None or v.z - g2[0] < MIN_STEP:
        continue
    m, o = v + n * (W / 2), v + n * W
    zm = max((v.z + g2[0]) / 2, g1[0] + LIFT)  # straight slope, never under the ground half way
    row[i] = [[v.x, v.y, v.z - 0.01], [m.x, m.y, zm], [o.x, o.y, g2[0] + LIFT]]
    mats[g2[2]] += 1
strips = [[row[e.verts[0].index], row[e.verts[1].index]] for e in rim if e.verts[0].index in row and e.verts[1].index in row]
steps = [s[0][0][2] - s[0][2][2] for s in strips]
json.dump({"strips": strips, "material": mats.most_common(1)[0][0] if mats else ""}, open(out, "w"))
print("PROBE295A rim edges", len(strips), "steps %.2f..%.2f m" % (min(steps), max(steps)) if steps else "", "ground materials", mats.most_common(4))
