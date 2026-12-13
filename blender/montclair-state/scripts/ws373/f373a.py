# ws373 f373a: CCIS north stair tower top, stucco sliver (STATE NEXT 4; ws370 close-up 2246, ws373 before renders/test 20261212-0437).
# probe373a: from the NE close-up the white sliver above the tower's north wall top is 'Center for Computing and Information Science walls'
# face 1 (Wall_stucco_mission, plane v 56.30 just behind the QF skin, top z 154.67), 0.35 m above the skin top (154.32). It is a doubled wall
# 1 cm behind the skin (rule 4a). Fix: lower-only, the walls object's top vertices on v 56.30 (|v-56.30|<0.06, u -3.7..1.5, z > 154.33)
# to 154.30 so the old wall stays hidden behind the skin. The tile shard next to it (roof mesh tile ring, u -0.5..0, z 154.4..154.65) is
# left: the 2017 LiDAR (lid373b.out) shows the real roof continuing north over the tower to an eave at v ~58.5, so it belongs to the
# north-end hip rebuild, not a delete.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uv(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V)
ob=bpy.data.objects['Center for Computing and Information Science walls']
me=ob.data; mw=ob.matrix_world; inv=mw.inverted(); moved=[]
for vx in me.vertices:
    w=mw@vx.co; u,v=uv(w)
    if abs(v-56.30)<0.06 and -3.7<u<1.5 and w.z>154.33:
        moved.append((vx.index,round(u,2),round(w.z,2))); w.z=154.30; vx.co=inv@w
me.update()
print('F373A walls top verts lowered',moved,flush=True)
assert 0<len(moved)<=8
