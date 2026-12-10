import bpy
from mathutils import Vector
O=Vector((5.04,191.07,0)); U=Vector((0.9188,-0.3947,0)); V=Vector((0.3947,0.9188,0))
def P(u,v,z): return O+U*u+V*v+Vector((0,0,z))
def uvof(p): d=Vector((p.x,p.y,0))-O; return d.dot(U),d.dot(V)
sc=bpy.context.scene
for o in bpy.data.objects:
    if o.type!='MESH' or not o.modifiers: continue
    bb=[o.matrix_world@Vector(c) for c in o.bound_box]
    if min(b.x for b in bb)<35 and max(b.x for b in bb)>15 and min(b.y for b in bb)<215 and max(b.y for b in bb)>185:
        for m in o.modifiers: m.show_viewport=True
dg=bpy.context.evaluated_depsgraph_get(); dg.update()
for v in (9.8,12,15,18,21,23.3,25):
    for z in (138.7,139.0,139.25,139.5,139.8):
        org=P(21,v,z); hits=[]
        for k in range(4):
            ok,loc,n,i,ob,_=sc.ray_cast(dg,org,-U)
            if not ok: break
            hits.append('%s u%.2f'%(ob.name[:34],uvof(loc)[0])); org=loc-U*0.002
        print('M v%.1f z%.2f'%(v,z),hits)
    ok,loc,n,i,ob,_=sc.ray_cast(dg,P(18.0,v,150),Vector((0,0,-1)))
    hs=[]; org=P(18.0,v,150)
    for k in range(5):
        ok,loc,n,i,ob,_=sc.ray_cast(dg,org,Vector((0,0,-1)))
        if not ok: break
        hs.append('%s %.2f'%(ob.name[:24],loc.z)); org=loc-Vector((0,0,0.002))
    print('G v%.1f'%v,hs)
