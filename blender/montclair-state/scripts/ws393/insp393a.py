# ws393 insp393a (read-only): list downpipe / gutter / bracket objects near the CCIS (u -40..40, v -10..80) with u/v/z bounds.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
for o in bpy.data.objects:
  n=o.name.lower()
  if o.type!='MESH': continue
  if not any(k in n for k in ('pipe','gutter','leader','downspout','bracket','scupper')): continue
  pts=[uvz(o.matrix_world@Vector(c)) for c in o.bound_box]
  us=[p[0] for p in pts]; vs=[p[1] for p in pts]; zs=[p[2] for p in pts]
  if max(us)<-40 or min(us)>40 or max(vs)<-10 or min(vs)>80: continue
  print('INSP393A %s | u %.2f..%.2f v %.2f..%.2f z %.2f..%.2f | mats %s'%(o.name,min(us),max(us),min(vs),max(vs),min(zs),max(zs),[s.material.name if s.material else None for s in o.material_slots][:4]),flush=True)
# CCIS walls overview
for o in bpy.data.objects:
  if o.type=='MESH' and ('CCIS' in o.name or 'Computing' in o.name):
    pts=[uvz(o.matrix_world@Vector(c)) for c in o.bound_box]
    us=[p[0] for p in pts]; vs=[p[1] for p in pts]; zs=[p[2] for p in pts]
    print('INSP393A-C %s | u %.2f..%.2f v %.2f..%.2f z %.2f..%.2f'%(o.name,min(us),max(us),min(vs),max(vs),min(zs),max(zs)),flush=True)
