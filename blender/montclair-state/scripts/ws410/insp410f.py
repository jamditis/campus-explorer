# ws410 inspect f (no save): vertices of Speech roof slope faces, grouped; neighbours
import bpy, os, math, collections
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
o=bpy.data.objects['Speech Building roof (LiDAR)']; me=o.data; mw=o.matrix_world
A=math.radians(65.4-90); U=Vector((math.cos(A),math.sin(A),0)); V=Vector((-math.sin(A),math.cos(A),0))
P=[mw@v.co for v in me.vertices]
sv=set()
for p in me.polygons:
    n=(mw.to_3x3()@p.normal).normalized()
    if 0.1<=abs(n.z)<=0.95: sv.update(p.vertices)
print('I410F slope verts',len(sv),flush=True)
for i in sorted(sv,key=lambda i:(round(P[i].z,2),P[i].dot(U),P[i].dot(V))):
    p=P[i]; print('I410F v%d u %.2f v %.2f z %.2f'%(i,p.dot(U),p.dot(V),p.z),flush=True)
