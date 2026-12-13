# ws383 f383c: test 0246 / ray383a.out: the white strip left beside the red cheek is the WS379 refit stucco (step wall faces at
# u 3.00, v 52.8..54.3, z up to 156.6), the upper part of the same step south of the WS378 cheek. Same treatment as f383b: dark red
# eave material, so the whole step edge reads as one dark red verge. UNVERIFIED: no photo of the step.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
red=bpy.data.materials['WS375_CCIS_high_block_eave_darkred']
o=bpy.data.objects['WS379_CCIS_high_block_N_hip_W_part_refit_LIDAR_UNVERIFIED']; me=o.data; mw=o.matrix_world
if me.users>1: o.data=me.copy(); me=o.data
names=[m.name if m else None for m in me.materials]
if red.name not in names: me.materials.append(red); names.append(red.name)
ri=names.index(red.name); si=names.index('WS379_CCIS_refit_stucco'); n=0
for f in me.polygons:
    u,v,z=uvz(mw@f.center)
    if f.material_index==si and 2.99<u<3.11: f.material_index=ri; n+=1
print('F383C step wall stucco faces -> red',n,'of',sum(1 for f in me.polygons if f.material_index in (si,ri)),flush=True)
