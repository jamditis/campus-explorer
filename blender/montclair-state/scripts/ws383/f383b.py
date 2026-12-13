# ws383 f383b: the step cheek (WS378 m1 faces at u 3.00..3.10, v 54.45..57.20) still read as a white blade above the west roof in
# test 0244. In the architect's 2018 photos (refs/cch_mallory/181018_432, _437) every CCIS roof edge is a dark red fascia/verge band
# over white walls; the cheek is the edge of the higher east hip where it steps down, so all its faces get the WS375 dark red eave
# material. UNVERIFIED: no photo of this step itself.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
red=bpy.data.materials['WS375_CCIS_high_block_eave_darkred']
o=bpy.data.objects['WS378_CCIS_high_block_N_hip_step_u3_LIDAR_UNVERIFIED']; me=o.data; mw=o.matrix_world
ri=[m.name if m else None for m in me.materials].index(red.name); n=0
for f in me.polygons:
    u,v,z=uvz(mw@f.center)
    if f.material_index==1 and 2.99<u<3.11 and 54.4<v<57.21: f.material_index=ri; n+=1
print('F383B cheek faces -> red',n,flush=True)
