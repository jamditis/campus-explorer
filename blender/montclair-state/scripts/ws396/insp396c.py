# ws396 insp396c (read-only): geometry of the south cover wall and the raw roof faces behind it.
import bpy, os, sys
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0)); Z=Vector((0,0,1))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
o=bpy.data.objects['QE_CCIS_drape_cover_wall_south_UNVERIFIED']; mw=o.matrix_world
print('INSP396C cover wall mats',[m.name if m else None for m in o.data.materials])
for f in o.data.polygons:
  P=[uvz(mw@o.data.vertices[i].co) for i in f.vertices]
  print('INSP396C cw f%d mat%d n=%s '%(f.index,f.material_index,tuple(round(x,2) for x in (mw.to_3x3()@f.normal))),' '.join('(%.2f,%.2f,%.2f)'%p for p in P))
w=bpy.data.objects['QF_qe_cover_wall_windows_kept_red_UNVERIFIED']; mw=w.matrix_world
import collections
vs=[uvz(mw@v.co) for v in w.data.vertices]
h=collections.Counter(round(p[1]*2)/2 for p in vs); print('INSP396C windows verts by v',sorted(h.items()))
print('INSP396C windows u range',min(p[0] for p in vs),max(p[0] for p in vs))
r=bpy.data.objects['Center for Computing and Information Science roof (LiDAR)']; mw=r.matrix_world
print('INSP396C roof mats',[ (i,m.name if m else None) for i,m in enumerate(r.data.materials)])
cnt=collections.Counter(); sel=[]
for f in r.data.polygons:
  P=[uvz(mw@r.data.vertices[i].co) for i in f.vertices]; c=[sum(p[k] for p in P)/len(P) for k in range(3)]
  if -2<c[0]<16 and 5<c[1]<8.6 and c[2]>145.5: cnt[f.material_index]+=1; sel.append((f.index,f.material_index,c))
print('INSP396C roof faces u-2..16 v5..8.6 by mat',dict(cnt),len(sel))
cnt2=collections.Counter()
for f in r.data.polygons:
  P=[uvz(mw@r.data.vertices[i].co) for i in f.vertices]; c=[sum(p[k] for p in P)/len(P) for k in range(3)]
  if -2<c[0]<16 and 8.6<=c[1]<11 and c[2]>145.5: cnt2[f.material_index]+=1
print('INSP396C roof faces v8.6..11 by mat',dict(cnt2))
print('INSP396C sel',[ (i,m,tuple(round(x,1) for x in c)) for i,m,c in sel][:80])
# coping objects near the south end
for nm in ('el coping strips Center for Computing and Information Science (ge','ek coping caps Center for Computing and Information Science (ge'):
  oo=next(x for x in bpy.data.objects if x.name.startswith(nm[:40])); mw=oo.matrix_world
  for f in oo.data.polygons:
    P=[uvz(mw@oo.data.vertices[i].co) for i in f.vertices]; c=[sum(p[k] for p in P)/len(P) for k in range(3)]
    if -4<c[0]<17 and 7<c[1]<11.2: print('INSP396C %s f%d c=(%.2f,%.2f,%.2f) uext %.2f..%.2f vext %.2f..%.2f'%(oo.name[:6],f.index,*c,min(p[0] for p in P),max(p[0] for p in P),min(p[1] for p in P),max(p[1] for p in P)))
sys.stdout.flush(); os._exit(0)
