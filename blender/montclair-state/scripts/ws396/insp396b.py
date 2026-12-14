# ws396 insp396b (read-only): objects near the CCIS high block south end; wall top and wall plane profile.
import bpy, os, sys
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0)); Z=Vector((0,0,1))
def w(u,v,z): return O+U*u+V*v+Z*z
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
print('== objects whose bbox (uvz) overlaps u -3..16 v 4.5..10.5 z 146..156')
for o in bpy.data.objects:
  if o.type!='MESH': continue
  try: pts=[uvz(o.matrix_world@Vector(c)) for c in o.bound_box]
  except Exception: continue
  lo=[min(p[i] for p in pts) for i in range(3)]; hi=[max(p[i] for p in pts) for i in range(3)]
  if hi[0]>-3 and lo[0]<16 and hi[1]>4.5 and lo[1]<10.5 and hi[2]>146 and lo[2]<156 and (hi[0]-lo[0])<200:
    print('INSP396B obj %-70s u %7.2f..%7.2f v %7.2f..%7.2f z %7.2f..%7.2f faces %d'%(o.name[:70],lo[0],hi[0],lo[1],hi[1],lo[2],hi[2],len(o.data.polygons)))
print('== down rays across v at u 2, 5, 8, 11')
for u in (2,5,8,11):
  for v in [x/10 for x in range(52,100,2)]:
    h=sc.ray_cast(dg,w(u,v,170),-Z,distance=40)
    nm=h[4].name[:14].replace(' ','_') if h[0] else '-'
    print('INSP396B down u%4.1f v%5.2f z %s %s'%(u,v,'%.2f'%h[1].z if h[0] else '-',nm))
sys.stdout.flush(); os._exit(0)
