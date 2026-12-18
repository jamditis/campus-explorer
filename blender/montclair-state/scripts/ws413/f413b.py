# ws413 f413b (CHAIN): Remove floating polygons from 'Footpath control + expansion joints (3h)' in the Speech/Memorial
# west courtyard (x 50..90, y 105..140).
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

dg = bpy.context.evaluated_depsgraph_get()
to = bpy.data.objects['Terrain_LiDAR_DTM_1m']
tmw = to.matrix_world; tmi = tmw.inverted()
tt = BVHTree.FromObject(to, dg)

def terrain_z(x, y):
    loc, nor, idx, dist = tt.ray_cast(tmi @ Vector((x, y, 180.0)), (tmi.to_3x3() @ Vector((0, 0, -1))).normalized(), 250.0)
    return (tmw @ loc).z if loc is not None else None

fc = bpy.data.objects['Footpath control + expansion joints (3h)']
me = fc.data; mw = fc.matrix_world
assert me.users == 1

bm = bmesh.new()
bm.from_mesh(me)
to_del = []
for f in bm.faces:
    c = mw @ f.calc_center_median()
    if 50.0 <= c.x <= 90.0 and 105.0 <= c.y <= 140.0:
        tz = terrain_z(c.x, c.y)
        if tz is not None and (c.z - tz) > 0.35:
            to_del.append(f)

n_del = len(to_del)
if to_del:
    bmesh.ops.delete(bm, geom=to_del, context='FACES')
bm.to_mesh(me)
bm.free()
me.update()

print("F413B removed %d floating footpath joint faces in Speech/Memorial west court" % n_del, flush=True)
assert n_del >= 20, n_del
fc['mx_note_ws413b'] = 'ws413: removed floating undraped footpath joint faces (>0.35 m above DTM) in Speech/Memorial west court (x 50..90, y 105..140)'
