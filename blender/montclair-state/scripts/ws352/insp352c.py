import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def P(u,v,z): return O+U*u+V*v+Vector((0,0,z))
def uvof(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V)
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
def ray(org,d):
    ok,loc,n,i,ob,_=sc.ray_cast(dg,org,d)
    if not ok: return None
    u,v=uvof(loc); return '%s u%.2f v%.2f z%.2f'%(ob.name[:42],u,v,loc.z)
for u in (15.0,15.8,16.6,17.0):
    for z in (138.8,139.2,139.6,140.5):
        print('S u%.1f z%.1f'%(u,z), ray(P(u,7.5,z),V))
for v in (9.8,10.5,12,13.5,15,16.5,18,19.5,21,22.5,23.3,24.5):
    for z in (138.8,139.2,139.6,140.5):
        print('E v%.1f z%.1f'%(v,z), ray(P(19.5,v,z),-U))
    ok,loc,n,i,ob,_=sc.ray_cast(dg,P(17.8,v,150),Vector((0,0,-1)))
    print('G v%.1f'%v, ob.name[:30] if ok else None, round(loc.z,2) if ok else None)
