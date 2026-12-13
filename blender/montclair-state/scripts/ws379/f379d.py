# ws379 f379d: few-pixel white notch at the eave west of the old step (STATE NEXT 6). ray379b.out: the WS370 stair tower top wall
# (top 154.32, v 55.95..56.58) stands ~10 cm above the north hip slab at v 55.95..56.2 (slab top ~154.22 there) at u ~1.5; the coping
# cap covers it only from v 56.2. Its top verts inside the roof (v < 56.19, z > 154.0) go down to 154.12, under the slab.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
o=bpy.data.objects['WS370_CCIS_N_stair_tower_top_wall_UNVERIFIED']; mw=o.matrix_world; mwi=mw.inverted(); n=0
for v in o.data.vertices:
    p=mw@v.co; u,vv,z=uvz(p)
    if vv<56.19 and z>154.0 and 1.0<u<3.1:
        v.co=mwi@Vector((p.x,p.y,154.12)); n+=1
o.data.update(); print('F379D WS370 top verts lowered',n,flush=True)
