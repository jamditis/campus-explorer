# ws395 insp395b (read-only): faces of the coping strips, QF skin, CCIS walls, WS323 patch and the QG pipe near the W9 corner
# (u -3..0.5, v 7..10.5, z 153..155.5), with bounds in the CCIS frame.
import bpy, os
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0)); Z=Vector((0,0,1))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
for nm in ['el coping strips','QF_CCIS_stucco_skin','Center for Computing and Information Science walls','WS323_CCIS_SW_corner','Center for Computing and Information Science roof (LiDAR)']:
  for ob in bpy.data.objects:
    if not ob.name.startswith(nm) or ob.type!='MESH': continue
    mw=ob.matrix_world; me=ob.data; R=mw.to_3x3()
    for p in me.polygons:
      cs=[uvz(mw@me.vertices[i].co) for i in p.vertices]
      us=[c[0] for c in cs]; vs=[c[1] for c in cs]; zs=[c[2] for c in cs]
      if max(us)<-3 or min(us)>0.5 or max(vs)<7 or min(vs)>10.5 or max(zs)<153.0 or min(zs)>155.5: continue
      n=(R@p.normal).normalized(); nu=n.dot(U); nv=n.dot(V)
      print('INSP395B %-12s f%d mat%d n%d u[%.3f,%.3f] v[%.3f,%.3f] z[%.3f,%.3f] n(u%.2f v%.2f z%.2f)'%(ob.name[:12],p.index,p.material_index,len(cs),min(us),max(us),min(vs),max(vs),min(zs),max(zs),nu,nv,n.z))
import sys; sys.stdout.flush(); os._exit(0)
