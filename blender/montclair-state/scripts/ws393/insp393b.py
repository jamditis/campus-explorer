# ws393 insp393b (read-only): loose parts of the CCIS downpipe object with u/v/z bounds, plus a ray up from each pipe top
# (what is above it: soffit/eave?), plus eave fascia/soffit verts of WS375/WS384 near each pipe.
import bpy, bmesh
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def W(u,v,z): return O+U*u+V*v+Vector((0,0,z))
o=bpy.data.objects['QG_CCIS_red_downpipes_photo_positions_UNVERIFIED']
mw=o.matrix_world; me=o.data
print('INSP393B verts',len(me.vertices),'faces',len(me.polygons),'mods',[m.type for m in o.modifiers],flush=True)
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
seen=set(); parts=[]
for v in bm.verts:
  if v.index in seen: continue
  st=[v]; comp=[]; seen.add(v.index)
  while st:
    x=st.pop(); comp.append(x)
    for e in x.link_edges:
      y=e.other_vert(x)
      if y.index not in seen: seen.add(y.index); st.append(y)
  pts=[uvz(mw@x.co) for x in comp]
  parts.append((len(comp),min(p[0] for p in pts),max(p[0] for p in pts),min(p[1] for p in pts),max(p[1] for p in pts),min(p[2] for p in pts),max(p[2] for p in pts)))
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
for i,p in enumerate(sorted(parts,key=lambda p:(p[3],p[1]))):
  n,u0,u1,v0,v1,z0,z1=p
  uc,vc=(u0+u1)/2,(v0+v1)/2
  h,loc,nn,fi,ob,m=sc.ray_cast(dg,W(uc,vc,z1+0.02),Vector((0,0,1)),distance=5)
  up=('%s @%.2f'%(ob.name[:40],loc.z)) if h else 'none'
  # horizontal ray inward: which wall is near
  print('INSP393B part %2d n%4d u %.2f..%.2f v %.2f..%.2f z %.2f..%.2f | above: %s'%(i,n,u0,u1,v0,v1,z0,z1,up),flush=True)
