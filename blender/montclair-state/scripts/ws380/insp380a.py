import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
for n in ['Center for Computing and Information Science walls','el coping strips Center for Computing and Information Science (']:
    o=bpy.data.objects[n]; mw=o.matrix_world
    for f in o.data.polygons:
        ps=[uvz(mw@o.data.vertices[i].co) for i in f.vertices]
        if any(-7<a[0]<0.5 and 50<a[1]<57.5 and a[2]>153.0 for a in ps):
            print('INSP',n[:12],f.index,' '.join('(%.2f,%.2f,%.2f)'%a for a in ps),flush=True)
