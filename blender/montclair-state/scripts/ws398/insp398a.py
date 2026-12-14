# ws398 insp398a (read-only, on main): inventory for moving the CCIS high block south wall from v 8.30 to about v 9.1 (prep/ws398_south_face/README.md).
# Lists, per object, every vertex in the CCIS frame box u -1.5..15.8, v 7.8..9.6, z 145.5..155.5, grouped by rounded v, plus faces whose centre is in the box.
# Run: CHAIN=ws398/insp398a.py OUT=/tmp/none.blend WD_MIN=1500 bash scripts/ws33/wd.sh /workspace/opt/blender/blender -b --factory-startup --python-exit-code 1 --python scripts/ws208/merge208.py
import bpy, os, sys
from collections import defaultdict
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def inb(u,v,z): return -1.5<u<15.8 and 7.8<v<9.6 and 145.5<z<155.5
for o in bpy.data.objects:
  if o.type!='MESH' or not o.data.vertices: continue
  mw=o.matrix_world; P=[uvz(mw@v.co) for v in o.data.vertices]
  hit=[i for i,p in enumerate(P) if inb(*p)]
  if not hit: continue
  byv=defaultdict(list)
  for i in hit: byv[round(P[i][1],2)].append(i)
  nf=sum(1 for f in o.data.polygons if inb(*uvz(mw@f.center)))
  zs=[P[i][2] for i in hit]; us=[P[i][0] for i in hit]
  print('INSP398A obj %r verts %d faces %d u %.2f..%.2f z %.2f..%.2f'%(o.name,len(hit),nf,min(us),max(us),min(zs),max(zs)))
  for vv in sorted(byv): print('INSP398A   v %.2f n %d z %s'%(vv,len(byv[vv]),sorted(set(round(P[i][2],2) for i in byv[vv]))[:8]))
sys.stdout.flush(); os._exit(0)
