# ws396 insp396e (read-only, on ws396a): down rays at the south end, WS324 membrane geometry, roof boundary edges near the south edge.
import bpy, bmesh, os, sys
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0)); Z=Vector((0,0,1))
def w(u,v,z): return O+U*u+V*v+Z*z
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
for v in [x/4 for x in range(22,40)]:
  row=[]
  for u in (2,5,8,11):
    h=sc.ray_cast(dg,w(u,v,170),-Z,distance=40)
    row.append('%7.2f:%-12s'%(h[1].z,h[4].name[:12].replace(' ','_')) if h[0] else '-')
  print('INSP396E v%5.2f '%v+' '.join(row))
o=bpy.data.objects['WS324_Schmitt_CCIS_link_roof_membrane_white_ORTHO']; mw=o.matrix_world
for f in o.data.polygons: print('INSP396E ws324 f%d'%f.index,' '.join('(%.2f,%.2f,%.2f)'%uvz(mw@o.data.vertices[i].co) for i in f.vertices))
r=bpy.data.objects['Center for Computing and Information Science roof (LiDAR)']; mw=r.matrix_world
bm=bmesh.new(); bm.from_mesh(r.data)
for e in bm.edges:
  if len(e.link_faces)==1:
    a,b=[uvz(mw@v.co) for v in e.verts]
    if all(-1.5<p[0]<16 and 6.0<p[1]<10.5 and p[2]>146.5 for p in (a,b)): print('INSP396E bnd (%.2f,%.2f,%.2f)-(%.2f,%.2f,%.2f) mat%d'%(*a,*b,e.link_faces[0].material_index))
sys.stdout.flush(); os._exit(0)
