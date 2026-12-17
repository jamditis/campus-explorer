# ws410 inspect j (no save): Speech roof faces in the north strip v 163.5..166.5: verts, normal, material
import bpy, os, math
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
A=math.radians(65.4-90); U=Vector((math.cos(A),math.sin(A),0)); V=Vector((-math.sin(A),math.cos(A),0))
o=bpy.data.objects['Speech Building roof (LiDAR)']; me=o.data; mw=o.matrix_world
for p in me.polygons:
    c=mw@p.center; v=c.dot(V)
    if not (163.3<v<166.6): continue
    n=(mw.to_3x3()@p.normal).normalized()
    print('I410J f%d mi%d n %.2f %.2f %.2f c(u %.2f v %.2f z %.2f) %s'%(p.index,p.material_index,n.dot(U),n.dot(V),n.z,c.dot(U),v,c.z,[(round((mw@me.vertices[i].co).dot(U),2),round((mw@me.vertices[i].co).dot(V),2),round((mw@me.vertices[i].co).z,2)) for i in p.vertices]),flush=True)
