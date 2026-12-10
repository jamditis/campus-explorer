import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def P(u,v,z): return O+U*u+V*v+Vector((0,0,z))
dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
for v in range(8,46,2):
    hits=[]; org=P(17.35,v,160.0)
    for k in range(4):
        ok,loc,n,i,ob,_=sc.ray_cast(dg,org,Vector((0,0,-1)))
        if not ok: break
        hits.append('%s:%.2f'%(ob.name[:28],loc.z)); org=loc-Vector((0,0,0.002))
    print('G v=%d'%v,hits)
for o in bpy.data.objects:
    if o.type!='MESH' or not any(s in o.name for s in ('win','Win','glass','door','Door','sill')): continue
    mw=o.matrix_world
    for p in o.data.polygons:
        c=mw@p.center; d=c-O; u=d.dot(U); vv=d.dot(V)
        if 16.0<u<18.5 and 8<vv<45 and c.z<142.5:
            zs=[(mw@o.data.vertices[i].co).z for i in p.vertices]
            print('W',o.name[:50],'v%.1f zmin %.2f zmax %.2f'%(vv,min(zs),max(zs)))
