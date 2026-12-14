# ws394 insp394a (read-only): top ends of the old QG CCIS pipes at W9 (u -0.40 v 9.21) and NW55 (u -3.77 v 55.88):
# QG vertices above z 152 near each pipe, then what lies above / around the pipe top (all objects except QG).
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0)); Z=Vector((0,0,1))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def W(u,v,z): return O+U*u+V*v+Vector((0,0,z))
qg=bpy.data.objects['QG_CCIS_red_downpipes_photo_positions_UNVERIFIED']
mw=qg.matrix_world
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
def ray(p,d,dist=10,skip=('QG_CCIS_red_downpipes',)):
  for _ in range(8):
    h,loc,n,i,ob,m=sc.ray_cast(dg,p,d,distance=dist)
    if not h: return None
    if not any(ob.name.startswith(s) for s in skip): return loc,ob.name
    p=loc+d*0.002
  return None
for nm,u0,v0 in (('W9',-0.40,9.21),('NW55',-3.77,55.88),('W34',-3.84,34.60)):
  vs=[uvz(mw@vt.co) for vt in qg.data.vertices]
  near=[p for p in vs if abs(p[0]-u0)<0.6 and abs(p[1]-v0)<0.6 and p[2]>151.5]
  zs=sorted(set(round(p[2],3) for p in near))
  print('INSP394A %s QG verts z>151.5: n=%d zlevels=%s'%(nm,len(near),zs[-8:]))
  if near:
    top=max(p[2] for p in near); tp=[p for p in near if abs(p[2]-top)<0.005]
    print('INSP394A %s top z%.3f u[%.3f,%.3f] v[%.3f,%.3f]'%(nm,top,min(p[0] for p in tp),max(p[0] for p in tp),min(p[1] for p in tp),max(p[1] for p in tp)))
  # what is above the pipe axis and around, every 4 cm in u, v
  for du in (-0.08,-0.04,0,0.04,0.08):
    for dv in (-0.06,0,0.06):
      h=ray(W(u0+du,v0+dv,150.0),Z,dist=8); h2=ray(W(u0+du,v0+dv,165.0),-Z,dist=30)
      print('INSP394A %s du%+.2f dv%+.2f: up %s | down %s'%(nm,du,dv,('%s z%.3f'%(h[1][:42],h[0].z)) if h else 'none',('%s z%.3f'%(h2[1][:42],h2[0].z)) if h2 else 'none'))
  for z in (153.8,154.0,154.2,154.3,154.4,154.5):
    s=1
    h=ray(W(u0-2.5,v0,z),U,dist=4)
    print('INSP394A %s wall toward +U at z%.1f: %s'%(nm,z,('%s u%.3f'%(h[1][:42],uvz(h[0])[0])) if h else 'none'))
