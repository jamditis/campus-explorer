# ws359 insp359d: the stucco polygons the rays hit at u ~17.33 (z 154.10-154.25): their vertices, island size
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def P(u,v,z): return O+U*u+V*v+Vector((0,0,z))
def uvz(p): d=Vector((p.x,p.y,0))-O; return tuple(round(x,3) for x in (d.dot(U),d.dot(V),p.z))
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene; seen=set()
for v in (16.6,17.0,17.78,18.6):
    for z in (154.12,154.22):
        hit,loc,nor,idx,o,mx=sc.ray_cast(dg,P(19.5,v,z),-U)
        if hit and (o.name,idx) not in seen:
            seen.add((o.name,idx)); p=o.data.polygons[idx]
            print('H',o.name[:40],idx,[uvz(o.matrix_world@o.data.vertices[i].co) for i in p.vertices])
