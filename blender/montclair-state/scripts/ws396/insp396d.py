# ws396 insp396d (read-only): WS323 corner patch faces, brick block south face objects near v 8.1, link wall bits near the south wall.
import bpy, os, sys
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0)); Z=Vector((0,0,1))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
for nm in ('WS323_CCIS_SW_corner_wall_patch_above_link_UNVERIFIED','WS321_Schmitt_CCIS_link_upper_end_walls_UNVERIFIED','WS322_Schmitt_CCIS_link_roof_fascia_red_PH10_UNVERIFIED'):
  o=bpy.data.objects[nm]; mw=o.matrix_world
  for f in o.data.polygons:
    P=[uvz(mw@o.data.vertices[i].co) for i in f.vertices]
    print('INSP396D %s f%d mat%d '%(nm[:6],f.index,f.material_index),' '.join('(%.2f,%.2f,%.2f)'%p for p in P))
# the wall object 'Center ... walls' faces near the south end
o=bpy.data.objects['Center for Computing and Information Science walls']; mw=o.matrix_world
for f in o.data.polygons:
  P=[uvz(mw@o.data.vertices[i].co) for i in f.vertices]; c=[sum(p[k] for p in P)/len(P) for k in range(3)]
  if -4<c[0]<17 and 4<c[1]<12: print('INSP396D walls f%d mat%d'%(f.index,f.material_index),' '.join('(%.2f,%.2f,%.2f)'%p for p in P))
# roof LiDAR eave faces (mat 1,2) near the south end
r=bpy.data.objects['Center for Computing and Information Science roof (LiDAR)']; mw=r.matrix_world
for f in r.data.polygons:
  if f.material_index in (1,2):
    P=[uvz(mw@r.data.vertices[i].co) for i in f.vertices]; c=[sum(p[k] for p in P)/len(P) for k in range(3)]
    if -4<c[0]<17 and 5<c[1]<9: print('INSP396D roof eave f%d mat%d'%(f.index,f.material_index),' '.join('(%.2f,%.2f,%.2f)'%p for p in P))
sys.stdout.flush(); os._exit(0)
