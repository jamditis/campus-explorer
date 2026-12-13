# ws371 insp371b (read-only): exact corners of the faces at the brick block's NW coping end (CCIS roof), u -9..-7.4, v 21.5..22.8
import bpy
from mathutils import Vector
FILE='/workspace/nj-scenes/montclair-state/montclair_state.blend'
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
with bpy.data.libraries.load(FILE) as (a,b):
    b.objects=['Center for Computing and Information Science roof (LiDAR)','Center for Computing and Information Science walls']
for o in b.objects:
    me=o.data; mw=o.matrix_world
    for p in me.polygons:
        vs=[uvz(mw@me.vertices[i].co) for i in p.vertices]
        cu=sum(x[0] for x in vs)/len(vs); cv=sum(x[1] for x in vs)/len(vs); cz=sum(x[2] for x in vs)/len(vs)
        if -9.1<cu<-7.3 and 21.4<cv<22.9 and cz>153.5:
            mat=me.materials[p.material_index].name[:26]
            print(o.name[-12:],'f%d'%p.index,mat,' '.join('v%d(%.2f,%.2f,%.2f)'%(i,*x) for i,x in zip(p.vertices,vs)))
