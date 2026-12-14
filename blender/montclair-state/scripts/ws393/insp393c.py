# ws393 insp393c (read-only): eave above / beside the five CCIS downpipe tops. For each pipe: ray toward the wall at z 154.0,
# rays up from points stepped outward from the wall (0..1.8 m) to find soffit/fascia, ray down from 160 to find the roof edge.
import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def uvz(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V),p.z
def W(u,v,z): return O+U*u+V*v+Vector((0,0,z))
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
pipes=[('SW',-0.41,0.42,-1),('W9',-0.40,9.21,-1),('E10',17.33,10.13,1),('W34',-3.84,34.60,-1),('NW55',-3.77,55.88,-1)]
for nm,u,v,s in pipes:
  # wall: ray from outside toward the building (direction -s*U)
  for z in (150.0,154.0,154.3,154.5):
    h,loc,n,i,ob,m=sc.ray_cast(dg,W(u+s*3,v,z),-s*U,distance=6)
    print('INSP393C %s wall z%.1f: %s'%(nm,z,('%s u%.2f'%(ob.name[:45],uvz(loc)[0])) if h else 'none'),flush=True)
  for k in range(0,10):
    du=k*0.2; uu=u+s*du
    h,loc,n,i,ob,m=sc.ray_cast(dg,W(uu,v,150.0),Vector((0,0,1)),distance=10)
    h2,loc2,n2,i2,ob2,m2=sc.ray_cast(dg,W(uu,v,165.0),Vector((0,0,-1)),distance=30)
    print('INSP393C %s out %.1f (u %.2f): up %s | down %s'%(nm,du,uu,('%s z%.2f'%(ob.name[:40],loc.z)) if h else 'none',('%s z%.2f'%(ob2.name[:40],loc2.z)) if h2 else 'none'),flush=True)
  # along v at z 154.3 just outside the wall: what is beside the pipe top
  for dv in (-1.0,1.0):
    h,loc,n,i,ob,m=sc.ray_cast(dg,W(u,v,154.30),V*dv,distance=3)
    print('INSP393C %s side dv%+.0f: %s'%(nm,dv,('%s v%.2f'%(ob.name[:45],uvz(loc)[1])) if h else 'none'),flush=True)
