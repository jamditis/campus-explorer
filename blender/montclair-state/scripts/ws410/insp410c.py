# ws410 inspect c (no save): Speech roof step faces: endpoints, normals, level either side
import bpy, os, math, collections
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=os.environ['INF'])
o=bpy.data.objects['Speech Building roof (LiDAR)']; me=o.data; mw=o.matrix_world
A=math.radians(65.4-90)  # building axis: walls run along 65.4 deg normal -> axis 65.4-90
U=Vector((math.cos(A),math.sin(A),0)); V=Vector((-math.sin(A),math.cos(A),0))
print('I410C U',tuple(round(x,4) for x in U),'V',tuple(round(x,4) for x in V),flush=True)
bvh=BVHTree.FromPolygons([mw@v.co for v in me.vertices],[list(p.vertices) for p in me.polygons])
for p in me.polygons:
    n=(mw.to_3x3()@p.normal).normalized()
    if abs(n.z)>=0.3: continue
    vs=[mw@me.vertices[i].co for i in p.vertices]
    c=mw@p.center
    # sample above on both sides of the face
    side=[]
    for s in (1,-1):
        q=c+n*0.35*s
        h=bvh.ray_cast(Vector((q.x,q.y,150)),Vector((0,0,-1)),10)
        side.append(None if h[0] is None else round(h[0].z,2))
    uv=[(round(v.dot(U),2),round(v.dot(V),2),round(v.z,2)) for v in vs]
    print('I410C f%d n(u %.2f v %.2f) c(u %.2f v %.2f z %.2f) sides %s mat %d verts %s'%(p.index,n.dot(U),n.dot(V),c.dot(U),c.dot(V),c.z,side,p.material_index,uv),flush=True)
