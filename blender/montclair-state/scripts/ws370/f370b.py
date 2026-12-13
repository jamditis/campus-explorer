# ws370 f370b (after f370a): the west eave lip on the CCIS high block (QF_CCIS_windows_red_frames_spandrels_brackets_photo faces
# 1028..1033, u -4.82..-3.79, v 34.19..57.21, z ~154) ran 0.63 m past the north stair tower's north face (v 56.58) and showed as a
# red-edged blade sticking out at the tower's NW top corner in the ws370a close-up (probe370c, insp370b). Its north end is pulled back to
# the wall face plane v 56.58. Only the 4 north-end vertices of that box move.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
o=bpy.data.objects['QF_CCIS_windows_red_frames_spandrels_brackets_photo']; me=o.data; mw=o.matrix_world; mwi=mw.inverted()
vids=set()
for i in range(1028,1034):
    p=me.polygons[i]; assert me.materials[p.material_index].name.startswith(('Roof_tile_or_membrane','Eave_tile')), p.index
    vids|=set(p.vertices)
n=0
for i in vids:
    w=mw@me.vertices[i].co; d=Vector((w.x,w.y,0))-O; v=d.dot(V)
    if v>57.0:
        w2=w-V*(v-56.58); me.vertices[i].co=mwi@w2; n+=1
me.update()
print('F370B west eave lip north-end verts moved',n,'of',len(vids),flush=True)
