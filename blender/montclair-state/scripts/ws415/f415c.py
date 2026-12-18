# ws415 f415c (CHAIN): Remove remaining undraped polygons from
# 'Footpath control + expansion joints (3h)' around Speech Building W/N lawn and West Court
# (x 37..95, y 100..155), where 270 of 306 polygons float 0.35..3.76m in midair above
# evaluated Terrain_LiDAR_DTM_1m (visible as black horizontal lines across Speech's west wall).
# OZ_walk_joints_auto_GN_UNVERIFIED already draws properly draped joints on Footpaths_OSM here.
import bpy, bmesh

fc = bpy.data.objects['Footpath control + expansion joints (3h)']
fme = fc.data
fmw = fc.matrix_world
assert fme.users == 1

bm = bmesh.new()
bm.from_mesh(fme)
to_del = []
for f in bm.faces:
    c = fmw @ f.calc_center_median()
    if 37.0 <= c.x <= 95.0 and 100.0 <= c.y <= 155.0:
        to_del.append(f)

n_del = len(to_del)
if to_del:
    bmesh.ops.delete(bm, geom=to_del, context='FACES')
bm.to_mesh(fme)
bm.free()
fme.update()

fc['mx_note_ws415c'] = 'ws415: removed %d undraped footpath joint faces around Speech Building W/N lawn and West Court (x 37..95, y 100..155; 270 floated 0.35..3.76m above evaluated terrain; OZ_walk_joints_auto_GN_UNVERIFIED provides draped joints)' % n_del
print("F415C done: removed %d undraped footpath joint faces around Speech W/N lawn" % n_del, flush=True)
assert 250 <= n_del <= 350, "Unexpected face count %d" % n_del
