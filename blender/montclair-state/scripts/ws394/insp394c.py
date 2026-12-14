# ws394 insp394c (read-only): faces of the CCIS LiDAR roof mesh near the W9 corner (u -3..1.5, v 4..13, z > 153.5) and whether
# other (modelled) geometry covers them from above.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0)); Z=Vector((0,0,1))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
ob=bpy.data.objects['Center for Computing and Information Science roof (LiDAR)']; mw=ob.matrix_world; me=ob.data
print('INSP394C obj verts %d faces %d mods %s hide_render %s'%(len(me.vertices),len(me.polygons),[m.type for m in ob.modifiers],ob.hide_render))
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
cnt=0
for p in me.polygons:
  cs=[uvz(mw@me.vertices[i].co) for i in p.vertices]
  cu=sum(c[0] for c in cs)/len(cs); cv=sum(c[1] for c in cs)/len(cs); cz=sum(c[2] for c in cs)/len(cs)
  if -3<cu<1.5 and 4<cv<13 and cz>153.5:
    cnt+=1
    c=mw@p.center; h=sc.ray_cast(dg,c+Z*0.002,Z,distance=5)
    cov=('%s z%.2f'%(h[4].name[:30],h[1].z)) if h[0] else 'open'
    print('INSP394C f%d n%d c u%.2f v%.2f z%.2f | u[%.2f,%.2f] v[%.2f,%.2f] z[%.2f,%.2f] nz %.2f | above: %s'%(p.index,len(cs),cu,cv,cz,min(c[0] for c in cs),max(c[0] for c in cs),min(c[1] for c in cs),max(c[1] for c in cs),min(c[2] for c in cs),max(c[2] for c in cs),(mw.to_3x3()@p.normal).normalized().z,cov))
print('INSP394C count',cnt)
