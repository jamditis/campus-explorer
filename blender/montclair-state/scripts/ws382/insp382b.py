# ws382 insp382b (read-only): vertices of the wall faces seen at the NW corner sliver (ray382a: OSM walls f94, QF skin f17)
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
for n,fi in (('Center for Computing and Information Science walls',94),('QF_CCIS_stucco_skin_recessed_openings_photo',17)):
    o=bpy.data.objects[n]; mw=o.matrix_world; f=o.data.polygons[fi]
    print('I382B',n,fi,[('%d'%i,'%.2f,%.2f,%.3f'%uvz(mw@o.data.vertices[i].co)) for i in f.vertices],flush=True)
