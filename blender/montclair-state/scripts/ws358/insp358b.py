# ws358 insp358b: the coping edges that cross from the eave region (u>17.25, v 8.4-20.3) to verts far away, on ws358a
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return tuple(round(x,2) for x in (d.dot(U),d.dot(V),p.z))
for nm in ('ek coping caps','el coping strips'):
    c=[o for o in bpy.data.objects if o.name.startswith(nm) and 'Computing' in o.name][0]; mw=c.matrix_world
    P=[uvz(mw@v.co) for v in c.data.vertices]
    ins=lambda i: P[i][0]>17.25 and 8.4<P[i][1]<20.3 and 154.0<P[i][2]<154.7
    for ed in c.data.edges:
        a,b=ed.vertices
        if ins(a)!=ins(b): print(nm,P[a],P[b])
    fr=[p for p in c.data.polygons if all(ins(i) for i in p.vertices)]; mx=[p for p in c.data.polygons if any(ins(i) for i in p.vertices) and not all(ins(i) for i in p.vertices)]
    print(nm,'faces all-in',len(fr),'mixed',len(mx),'total',len(c.data.polygons))
