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
for u in (15.0,15.8,16.6):
    for z in (138.75,138.85,138.95,139.05,139.15,139.25):
        ok,loc,n,i,ob,_=sc.ray_cast(dg,P(u,6.0,z),V)
        if ok:
            me=ob.evaluated_get(dg).data if hasattr(ob,'evaluated_get') else ob.data
            print('S u%.1f z%.2f %s v%.3f'%(u,z,ob.name[:50],uvof(loc)[1]))
        else: print('S',u,z,None)
