# ws415 f415b (CHAIN): Smooth-shade QM_terrain_band_underlay_UNVERIFIED (was 100% flat-shaded,
# causing diagonal faceted bands across the Speech/Memorial East Lawn) and apply gentle
# clamped Laplacian smoothing on interior East Lawn slope vertices (x 98..126, y 98..146)
# while clamping z >= orig_z - 0.05m so no underlying Terrain_LiDAR_DTM_1m spikes are uncovered.
import bpy, bmesh

o = bpy.data.objects['QM_terrain_band_underlay_UNVERIFIED']
me = o.data
mw = o.matrix_world
mi = mw.inverted()
assert me.users == 1

bm = bmesh.new()
bm.from_mesh(me)
bm.verts.ensure_lookup_table()

orig_z = {}
smooth_ids = []
for v in bm.verts:
    if v.is_boundary:
        continue
    p = mw @ v.co
    if 98.0 <= p.x <= 126.0 and 98.0 <= p.y <= 146.0:
        orig_z[v.index] = p.z
        smooth_ids.append(v.index)

for _ in range(6):
    updates = {}
    for idx in smooth_ids:
        v = bm.verts[idx]
        nbrs = [e.other_vert(v) for e in v.link_edges]
        if not nbrs:
            continue
        cur_z = (mw @ v.co).z
        avg_z = sum((mw @ n.co).z for n in nbrs) / len(nbrs)
        nz = cur_z + 0.35 * (avg_z - cur_z)
        oz = orig_z[idx]
        if nz < oz - 0.05:
            nz = oz - 0.05
        elif nz > oz + 0.20:
            nz = oz + 0.20
        updates[idx] = nz
    for idx, z in updates.items():
        v = bm.verts[idx]
        p = mw @ v.co
        p.z = z
        v.co = mi @ p

for f in bm.faces:
    f.smooth = True

bm.normal_update()
bm.to_mesh(me)
bm.free()
me.update()

n_smooth = sum(1 for p in me.polygons if p.use_smooth)
assert n_smooth == len(me.polygons), "Expected all polys smooth"
o['mx_note_ws415b'] = 'ws415: smooth-shaded all %d polygons of QM_terrain_band_underlay_UNVERIFIED and applied gentle clamped Laplacian smoothing to %d interior East Lawn vertices (x 98..126, y 98..146, grade UNVERIFIED)' % (n_smooth, len(smooth_ids))
print("F415B done: smooth-shaded %d polys, smoothed %d East Lawn verts" % (n_smooth, len(smooth_ids)), flush=True)
