# ws391 insp391c (read-only): rays from the ws390 close-up camera at the dark sliver; first hits with face normals/backface flag.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def W(u,v,z): return O+U*u+V*v+Vector((0,0,z))
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
cam=W(28,14,146.5); tgt=W(18.2,24,154)
fw=(tgt-cam).normalized()
import math
# camera frame
right=fw.cross(Vector((0,0,1))).normalized(); up=right.cross(fw).normalized()
# scan grid of rays around the sliver region: target points u 17.25..18.6, v 20.3..22, z 150..155
for z in (155,154.5,154,153,152,151,150.5,150):
  for (u,v) in ((17.3,20.45),(17.6,20.4),(18.0,20.4),(18.4,20.4),(17.3,21.2),(17.6,21.0)):
    t=W(u,v,z); d=(t-cam).normalized(); st=cam; out=[]
    for _ in range(3):
        h,loc,n,i,ob,m=sc.ray_cast(dg,st,d,distance=60)
        if not h: break
        nn=ob.matrix_world.to_3x3()@n
        out.append('%.2f,%.2f,%.2f %s f%d n(%.2f,%.2f,%.2f)%s'%(*uvz(loc),ob.name[:26],i,nn.dot(U),nn.dot(V),nn.z,' BACK' if nn.dot(d)>0 else '')); st=loc+d*0.003
    print('INSP391C tgt(%.2f,%.2f,%.1f): %s'%(u,v,z,' | '.join(out)),flush=True)
