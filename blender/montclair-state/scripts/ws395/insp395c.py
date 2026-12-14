# ws395 insp395c (read-only): QF window frames faces under the salmon patch (u -0.6..0.05, v 6..9.6, z 153.0..154.7) and the coping
# face f68 vertices (east side of the rotated coping strip).
import bpy, os
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
for ob in bpy.data.objects:
  if ob.type!='MESH' or not (ob.name.startswith('QF_CCIS_windows') or ob.name.startswith('QG_CCIS_red')): continue
  mw=ob.matrix_world; me=ob.data
  for p in me.polygons:
    cs=[uvz(mw@me.vertices[i].co) for i in p.vertices]; us=[c[0] for c in cs]; vs=[c[1] for c in cs]; zs=[c[2] for c in cs]
    if max(us)<-0.6 or min(us)>0.05 or max(vs)<6 or min(vs)>9.6 or max(zs)<153.0 or min(zs)>154.7: continue
    print('INSP395C %s f%d mat%s u[%.3f,%.3f] v[%.3f,%.3f] z[%.3f,%.3f]'%(ob.name[:14],p.index,ob.material_slots[p.material_index].material.name[:24],min(us),max(us),min(vs),max(vs),min(zs),max(zs)))
cp=next(o for o in bpy.data.objects if o.name.startswith('el coping strips Center for Computing'))
print('INSP395C coping',cp.name,len(cp.data.polygons))
mw=cp.matrix_world
for fi in (65,66,67,68,72,81):
  p=cp.data.polygons[fi]
  print('INSP395C cop f%d'%fi,[tuple(round(x,3) for x in uvz(mw@cp.data.vertices[i].co)) for i in p.vertices])
import sys; sys.stdout.flush(); os._exit(0)
